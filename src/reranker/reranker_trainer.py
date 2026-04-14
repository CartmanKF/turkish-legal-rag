import logging
import random
from pathlib import Path
from typing import List, Dict, Optional, Tuple

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from tqdm import tqdm
from sentence_transformers.cross_encoder import CrossEncoder

logger = logging.getLogger(__name__)


class RerankerDataset(Dataset):
    def __init__(self, samples: List[Dict]):
        self.samples = samples

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        s = self.samples[idx]
        return s['query'], s['passage'], s['label']


def build_reranker_samples(triplets: List[Dict], negatives_per_positive: int = 4) -> List[Dict]:
    samples = []
    for t in triplets:
        samples.append({'query': t['query'], 'passage': t['positive'], 'label': 1.0})
        for neg in t.get('negatives', [])[:negatives_per_positive]:
            samples.append({'query': t['query'], 'passage': neg, 'label': 0.0})
    random.shuffle(samples)
    logger.info(f"Reranker training samples: {len(samples)} (pos+neg)")
    return samples


class RerankerTrainer:
    def __init__(self, config: Dict):
        self.config = config
        self.rr_cfg = config['reranker']
        self.output_dir = self.rr_cfg['output_dir']
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.max_length = int(self.rr_cfg['max_seq_length'])

        self.tokenizer = AutoTokenizer.from_pretrained(self.rr_cfg['base_model'])
        self.model = AutoModelForSequenceClassification.from_pretrained(
            self.rr_cfg['base_model'],
            num_labels=1
        ).to(self.device)
        logger.info(f"Reranker model loaded on {self.device}")

    def _collate(self, batch: List[Tuple]) -> Dict:
        queries = [item[0] for item in batch]
        passages = [item[1] for item in batch]
        labels = torch.tensor([item[2] for item in batch], dtype=torch.float)
        enc = self.tokenizer(
            queries,
            passages,
            padding=True,
            truncation=True,
            max_length=self.max_length,
            return_tensors='pt'
        )
        enc = {k: v.to(self.device) for k, v in enc.items()}
        enc['labels'] = labels.to(self.device)
        return enc

    def train(self, triplets: List[Dict], val_records: Optional[List[Dict]] = None):
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

        samples = build_reranker_samples(triplets, negatives_per_positive=4)
        loader = DataLoader(
            RerankerDataset(samples),
            batch_size=int(self.rr_cfg['batch_size']),
            shuffle=True,
            num_workers=0,
            collate_fn=self._collate
        )

        optimizer = torch.optim.AdamW(
            self.model.parameters(),
            lr=float(self.rr_cfg['learning_rate']),
            weight_decay=0.01
        )

        total_steps = len(loader) * int(self.rr_cfg['num_epochs'])
        warmup_steps = max(1, int(total_steps * float(self.rr_cfg['warmup_ratio'])))

        scheduler = torch.optim.lr_scheduler.LinearLR(
            optimizer,
            start_factor=1e-3,
            end_factor=1.0,
            total_iters=warmup_steps
        )

        use_amp = self.device == 'cuda'
        scaler = torch.amp.GradScaler('cuda') if use_amp else None

        logger.info(f"Training reranker: {total_steps} steps, batch={int(self.rr_cfg['batch_size'])}")
        self.model.train()

        for epoch in range(int(self.rr_cfg['num_epochs'])):
            epoch_loss = 0.0
            pbar = tqdm(loader, desc=f"Reranker Epoch {epoch + 1}/{int(self.rr_cfg['num_epochs'])}")

            for batch in pbar:
                labels = batch.pop('labels')
                optimizer.zero_grad(set_to_none=True)

                if use_amp:
                    with torch.amp.autocast('cuda'):
                        logits = self.model(**batch).logits.squeeze(-1)
                        loss = F.binary_cross_entropy_with_logits(logits, labels)
                    scaler.scale(loss).backward()
                    scaler.unscale_(optimizer)
                    torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    logits = self.model(**batch).logits.squeeze(-1)
                    loss = F.binary_cross_entropy_with_logits(logits, labels)
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                    optimizer.step()

                if epoch == 0:
                    scheduler.step()

                epoch_loss += loss.item()
                pbar.set_postfix({'loss': f'{loss.item():.4f}'})

            logger.info(f"Reranker Epoch {epoch + 1} avg loss: {epoch_loss / max(len(loader), 1):.4f}")

        self.model.eval()
        self.model.save_pretrained(self.output_dir)
        self.tokenizer.save_pretrained(self.output_dir)
        logger.info(f"Reranker saved → {self.output_dir}")

    def get_model(self):
        return self.model


class RerankerInference:
    def __init__(self, model_path: str, device: str = 'cuda', max_length: int = 512):
        self.device = device if torch.cuda.is_available() else 'cpu'
        self.max_length = max_length
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_path).to(self.device)
        self.model.eval()

    @torch.inference_mode()
    def _score_batch(self, pairs: List[Tuple[str, str]]) -> List[float]:
        queries = [p[0] for p in pairs]
        passages = [p[1] for p in pairs]
        enc = self.tokenizer(
            queries, passages,
            padding=True, truncation=True,
            max_length=self.max_length,
            return_tensors='pt'
        )
        enc = {k: v.to(self.device) for k, v in enc.items()}
        logits = self.model(**enc).logits.squeeze(-1)
        scores = torch.sigmoid(logits).cpu().tolist()
        if isinstance(scores, float):
            scores = [scores]
        return scores

    def rerank(self, query: str, candidates: List[Dict], top_k: int = 5) -> List[Dict]:
        if not candidates:
            return []
        pairs = [(query, doc['text']) for doc in candidates]
        scores = self._score_batch(pairs)
        ranked = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)
        results = []
        for rank, (doc, score) in enumerate(ranked[:top_k], start=1):
            d = dict(doc)
            d['reranker_score'] = float(score)
            d['rank'] = rank
            results.append(d)
        return results

    def batch_rerank(self, queries: List[str], candidate_lists: List[List[Dict]], top_k: int = 5) -> List[List[Dict]]:
        return [
            self.rerank(q, cands, top_k)
            for q, cands in tqdm(zip(queries, candidate_lists), total=len(queries), desc="Reranking")
        ]

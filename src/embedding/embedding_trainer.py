import logging
import os
from pathlib import Path
from typing import List, Dict, Optional

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

logger = logging.getLogger(__name__)


class PairDataset(Dataset):
    def __init__(self, triplets: List[Dict]):
        self.pairs = [
            (t['query'], t['positive'])
            for t in triplets
            if t.get('query') and t.get('positive')
        ]

    def __len__(self):
        return len(self.pairs)

    def __getitem__(self, idx):
        return self.pairs[idx]


def mnr_loss(q: torch.Tensor, p: torch.Tensor, scale: float = 20.0) -> torch.Tensor:
    scores = scale * torch.mm(q, p.T)
    labels = torch.arange(len(scores), device=scores.device)
    return F.cross_entropy(scores, labels)


def mean_pooling(last_hidden: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
    mask = attention_mask.unsqueeze(-1).expand(last_hidden.size()).float()
    return torch.sum(last_hidden * mask, 1) / torch.clamp(mask.sum(1), min=1e-9)


class EmbeddingTrainer:
    def __init__(self, config: Dict):
        self.config = config
        self.emb_cfg = config['embedding']
        self.output_dir = self.emb_cfg['output_dir']
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.st_model = SentenceTransformer(self.emb_cfg['base_model'], device=self.device)
        self.st_model.max_seq_length = int(self.emb_cfg['max_seq_length'])
        logger.info(f"Embedding model loaded on {self.device}")

    def _get_backbone_and_tokenizer(self):
        transformer_module = self.st_model[0]
        backbone = transformer_module.auto_model
        tokenizer = transformer_module.tokenizer
        return backbone, tokenizer

    def _tokenize(self, texts: List[str], tokenizer, max_length: int) -> Dict[str, torch.Tensor]:
        enc = tokenizer(
            texts,
            padding=True,
            truncation=True,
            max_length=max_length,
            return_tensors='pt'
        )
        return {k: v.to(self.device) for k, v in enc.items()}

    def _encode(self, backbone, token_dict: Dict[str, torch.Tensor]) -> torch.Tensor:
        out = backbone(**{k: v for k, v in token_dict.items() if k in ('input_ids', 'attention_mask')})
        emb = mean_pooling(out.last_hidden_state, token_dict['attention_mask'])
        return F.normalize(emb, p=2, dim=1)

    def train(self, triplets: List[Dict], val_records: Optional[List[Dict]] = None, loss_type: str = 'mnr'):
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

        dataset = PairDataset(triplets)
        loader = DataLoader(
            dataset,
            batch_size=int(self.emb_cfg['batch_size']),
            shuffle=True,
            num_workers=0,
            collate_fn=lambda x: x
        )

        backbone, tokenizer = self._get_backbone_and_tokenizer()
        backbone.train()
        max_len = int(self.emb_cfg['max_seq_length'])

        optimizer = torch.optim.AdamW(
            backbone.parameters(),
            lr=float(self.emb_cfg['learning_rate']),
            weight_decay=0.01
        )

        total_steps = len(loader) * int(self.emb_cfg['num_epochs'])
        warmup_steps = max(1, int(total_steps * float(self.emb_cfg['warmup_ratio'])))

        def lr_lambda(current_step):
            if current_step < warmup_steps:
                return float(current_step) / float(max(1, warmup_steps))
            progress = float(current_step - warmup_steps) / float(max(1, total_steps - warmup_steps))
            return max(0.0, 0.5 * (1.0 + torch.cos(torch.tensor(3.14159 * progress)).item()))

        scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)

        use_amp = self.device == 'cuda'
        scaler = torch.amp.GradScaler('cuda') if use_amp else None

        logger.info(
            f"Training {int(self.emb_cfg['num_epochs'])} epoch(s), "
            f"{total_steps} total steps, batch_size={int(self.emb_cfg['batch_size'])}"
        )

        global_step = 0
        for epoch in range(int(self.emb_cfg['num_epochs'])):
            epoch_loss = 0.0
            pbar = tqdm(loader, desc=f"Embedding Epoch {epoch + 1}/{int(self.emb_cfg['num_epochs'])}")

            for batch in pbar:
                queries = [item[0] for item in batch]
                positives = [item[1] for item in batch]

                optimizer.zero_grad(set_to_none=True)

                if use_amp:
                    with torch.amp.autocast('cuda'):
                        q_tok = self._tokenize(queries, tokenizer, max_len)
                        p_tok = self._tokenize(positives, tokenizer, max_len)
                        q_emb = self._encode(backbone, q_tok)
                        p_emb = self._encode(backbone, p_tok)
                        loss = mnr_loss(q_emb, p_emb)
                    scaler.scale(loss).backward()
                    scaler.unscale_(optimizer)
                    torch.nn.utils.clip_grad_norm_(backbone.parameters(), 1.0)
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    q_tok = self._tokenize(queries, tokenizer, max_len)
                    p_tok = self._tokenize(positives, tokenizer, max_len)
                    q_emb = self._encode(backbone, q_tok)
                    p_emb = self._encode(backbone, p_tok)
                    loss = mnr_loss(q_emb, p_emb)
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(backbone.parameters(), 1.0)
                    optimizer.step()

                scheduler.step()
                global_step += 1
                epoch_loss += loss.item()
                pbar.set_postfix({'loss': f'{loss.item():.4f}', 'lr': f'{scheduler.get_last_lr()[0]:.2e}'})

            avg = epoch_loss / max(len(loader), 1)
            logger.info(f"Epoch {epoch + 1} avg loss: {avg:.4f}")

        backbone.eval()
        self.st_model.save(self.output_dir)
        logger.info(f"Embedding model saved → {self.output_dir}")

    def get_model(self) -> SentenceTransformer:
        return self.st_model

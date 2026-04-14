import logging
import random
from typing import List, Dict, Tuple

import numpy as np
import torch
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

logger = logging.getLogger(__name__)


class HardNegativeMiner:
    def __init__(
        self,
        model_name: str,
        device: str = 'cuda',
        batch_size: int = 256,
        n_negatives: int = 5,
        top_k: int = 50,
        similarity_threshold: float = 0.95
    ):
        self.model = SentenceTransformer(model_name, device=device)
        self.batch_size = batch_size
        self.n_negatives = n_negatives
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold
        self.device = device

    def encode(self, texts: List[str], show_progress: bool = True) -> np.ndarray:
        return self.model.encode(
            texts,
            batch_size=self.batch_size,
            show_progress_bar=show_progress,
            normalize_embeddings=True,
            convert_to_numpy=True
        )

    def mine(
        self,
        queries: List[str],
        positives: List[str],
        corpus: List[str]
    ) -> List[Dict]:
        logger.info(f"Encoding {len(corpus)} corpus documents")
        corpus_embs = self.encode(corpus)

        logger.info(f"Encoding {len(queries)} queries")
        query_embs = self.encode(queries)

        pos_set_per_query = {}
        for i, pos in enumerate(positives):
            pos_set_per_query[i] = {pos}

        triplets = []
        chunk_size = 512
        for start in tqdm(range(0, len(queries), chunk_size), desc="Mining hard negatives"):
            end = min(start + chunk_size, len(queries))
            q_batch = query_embs[start:end]
            scores = q_batch @ corpus_embs.T

            for local_idx, global_idx in enumerate(range(start, end)):
                sim_scores = scores[local_idx]
                ranked = np.argsort(-sim_scores)

                negatives = []
                pos_text = positives[global_idx]
                pos_emb = self.encode([pos_text], show_progress=False)[0]
                pos_score = float(pos_emb @ corpus_embs[ranked[0]])

                for rank_idx in ranked[:self.top_k]:
                    candidate = corpus[rank_idx]
                    if candidate in pos_set_per_query[global_idx]:
                        continue
                    cand_score = float(sim_scores[rank_idx])
                    if cand_score >= self.similarity_threshold:
                        continue
                    negatives.append(candidate)
                    if len(negatives) >= self.n_negatives:
                        break

                if len(negatives) == 0:
                    rand_idxs = random.sample(range(len(corpus)), min(self.n_negatives, len(corpus)))
                    negatives = [corpus[i] for i in rand_idxs if corpus[i] not in pos_set_per_query[global_idx]]

                triplets.append({
                    'query': queries[global_idx],
                    'positive': pos_text,
                    'negatives': negatives[:self.n_negatives]
                })

        logger.info(f"Mined {len(triplets)} triplets")
        return triplets


def prepare_embedding_training_data(
    records: List[Dict],
    corpus: List[Dict],
    miner: HardNegativeMiner
) -> List[Dict]:
    queries = []
    positives = []
    corpus_texts = [d['text'] for d in corpus]

    for rec in records:
        q = rec.get('question', '')
        a = rec.get('answer', '')
        c = rec.get('context', '')
        pos = c if len(c.split()) > 20 else a
        if q and pos:
            queries.append(q)
            positives.append(pos)

    if not queries:
        logger.warning("No valid query-positive pairs found")
        return []

    all_corpus = list(set(corpus_texts + positives))
    return miner.mine(queries, positives, all_corpus)

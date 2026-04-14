import logging
from typing import List, Dict, Optional

from .bm25_retriever import BM25Retriever
from .dense_retriever import DenseRetriever

logger = logging.getLogger(__name__)


def reciprocal_rank_fusion(
    result_lists: List[List[Dict]],
    k: int = 60,
    weights: Optional[List[float]] = None
) -> List[Dict]:
    if weights is None:
        weights = [1.0] * len(result_lists)

    doc_scores: Dict[str, float] = {}
    doc_map: Dict[str, Dict] = {}

    for result_list, weight in zip(result_lists, weights):
        for rank, doc in enumerate(result_list, start=1):
            doc_id = doc['doc_id']
            rr_score = weight * (1.0 / (k + rank))
            doc_scores[doc_id] = doc_scores.get(doc_id, 0.0) + rr_score
            if doc_id not in doc_map:
                doc_map[doc_id] = doc

    fused = sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)
    results = []
    for rank, (doc_id, score) in enumerate(fused, start=1):
        doc = doc_map[doc_id].copy()
        doc['score'] = score
        doc['rank'] = rank
        results.append(doc)
    return results


def linear_combination_fusion(
    bm25_results: List[Dict],
    dense_results: List[Dict],
    alpha: float = 0.6,
    top_k: int = 20
) -> List[Dict]:
    def normalize(results: List[Dict]) -> Dict[str, float]:
        if not results:
            return {}
        scores = [r['score'] for r in results]
        min_s, max_s = min(scores), max(scores)
        if max_s == min_s:
            return {r['doc_id']: 1.0 for r in results}
        return {r['doc_id']: (r['score'] - min_s) / (max_s - min_s) for r in results}

    bm25_norm = normalize(bm25_results)
    dense_norm = normalize(dense_results)

    all_ids = set(bm25_norm.keys()) | set(dense_norm.keys())
    doc_map = {r['doc_id']: r for r in bm25_results + dense_results}

    combined = {}
    for doc_id in all_ids:
        bm25_s = bm25_norm.get(doc_id, 0.0)
        dense_s = dense_norm.get(doc_id, 0.0)
        combined[doc_id] = (1 - alpha) * bm25_s + alpha * dense_s

    ranked = sorted(combined.items(), key=lambda x: x[1], reverse=True)[:top_k]
    results = []
    for rank, (doc_id, score) in enumerate(ranked, start=1):
        doc = doc_map[doc_id].copy()
        doc['score'] = score
        doc['rank'] = rank
        results.append(doc)
    return results


class HybridRetriever:
    def __init__(
        self,
        bm25: BM25Retriever,
        dense: DenseRetriever,
        alpha: float = 0.6,
        fusion_method: str = 'rrf',
        top_k_each: int = 50
    ):
        self.bm25 = bm25
        self.dense = dense
        self.alpha = alpha
        self.fusion_method = fusion_method
        self.top_k_each = top_k_each

    def retrieve(self, query: str, top_k: int = 20) -> List[Dict]:
        bm25_results = self.bm25.retrieve(query, top_k=self.top_k_each)
        dense_results = self.dense.retrieve(query, top_k=self.top_k_each)

        if self.fusion_method == 'rrf':
            fused = reciprocal_rank_fusion(
                [bm25_results, dense_results],
                weights=[1 - self.alpha, self.alpha]
            )
        else:
            fused = linear_combination_fusion(bm25_results, dense_results, self.alpha, top_k)

        return fused[:top_k]

    def batch_retrieve(self, queries: List[str], top_k: int = 20) -> List[List[Dict]]:
        return [self.retrieve(q, top_k) for q in queries]

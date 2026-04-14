import logging
import math
from typing import List, Dict, Set, Optional

import numpy as np

logger = logging.getLogger(__name__)


def recall_at_k(relevant_ids: Set[str], retrieved_ids: List[str], k: int) -> float:
    if not relevant_ids:
        return 0.0
    top_k = set(retrieved_ids[:k])
    return len(relevant_ids & top_k) / len(relevant_ids)


def precision_at_k(relevant_ids: Set[str], retrieved_ids: List[str], k: int) -> float:
    if k == 0:
        return 0.0
    top_k = retrieved_ids[:k]
    hits = sum(1 for doc_id in top_k if doc_id in relevant_ids)
    return hits / k


def average_precision(relevant_ids: Set[str], retrieved_ids: List[str]) -> float:
    if not relevant_ids:
        return 0.0
    hits = 0
    precisions = []
    for i, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_ids:
            hits += 1
            precisions.append(hits / i)
    if not precisions:
        return 0.0
    return sum(precisions) / len(relevant_ids)


def reciprocal_rank(relevant_ids: Set[str], retrieved_ids: List[str]) -> float:
    for rank, doc_id in enumerate(retrieved_ids, start=1):
        if doc_id in relevant_ids:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(relevant_ids: Set[str], retrieved_ids: List[str], k: int) -> float:
    dcg = 0.0
    for i, doc_id in enumerate(retrieved_ids[:k], start=1):
        if doc_id in relevant_ids:
            dcg += 1.0 / math.log2(i + 1)

    ideal_k = min(len(relevant_ids), k)
    idcg = sum(1.0 / math.log2(i + 1) for i in range(1, ideal_k + 1))

    if idcg == 0:
        return 0.0
    return dcg / idcg


def evaluate_retrieval(
    benchmark: List[Dict],
    retrieved_results: List[List[Dict]],
    k_values: List[int] = (5, 10)
) -> Dict[str, float]:
    assert len(benchmark) == len(retrieved_results), \
        f"Benchmark size {len(benchmark)} != results size {len(retrieved_results)}"

    recall = {k: [] for k in k_values}
    precision = {k: [] for k in k_values}
    rr_scores = []
    ap_scores = []
    ndcg = {k: [] for k in k_values}

    for item, results in zip(benchmark, retrieved_results):
        relevant = set(item.get('relevant_doc_ids', []))
        if not relevant:
            continue
        retrieved_ids = [r['doc_id'] for r in results]

        for k in k_values:
            recall[k].append(recall_at_k(relevant, retrieved_ids, k))
            precision[k].append(precision_at_k(relevant, retrieved_ids, k))
            ndcg[k].append(ndcg_at_k(relevant, retrieved_ids, k))

        rr_scores.append(reciprocal_rank(relevant, retrieved_ids))
        ap_scores.append(average_precision(relevant, retrieved_ids))

    metrics = {}
    for k in k_values:
        if recall[k]:
            metrics[f'Recall@{k}'] = float(np.mean(recall[k]))
            metrics[f'Precision@{k}'] = float(np.mean(precision[k]))
            metrics[f'nDCG@{k}'] = float(np.mean(ndcg[k]))

    metrics['MRR'] = float(np.mean(rr_scores)) if rr_scores else 0.0
    metrics['MAP'] = float(np.mean(ap_scores)) if ap_scores else 0.0

    return metrics


def log_retrieval_metrics(metrics: Dict[str, float], config_name: str = ""):
    prefix = f"[{config_name}] " if config_name else ""
    for k, v in sorted(metrics.items()):
        logger.info(f"{prefix}{k}: {v:.4f}")

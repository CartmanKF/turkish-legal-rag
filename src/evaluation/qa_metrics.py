import logging
import re
import string
from collections import Counter
from typing import List, Dict, Optional, Tuple

import numpy as np
from nltk.tokenize import word_tokenize
from nltk.translate.bleu_score import sentence_bleu, corpus_bleu, SmoothingFunction
from rouge_score import rouge_scorer

logger = logging.getLogger(__name__)


def normalize_answer(text: str) -> str:
    text = text.lower()
    text = re.sub(r'\s+', ' ', text).strip()
    text = text.translate(str.maketrans('', '', string.punctuation))
    return text


def tokenize(text: str) -> List[str]:
    try:
        return word_tokenize(text.lower(), language='turkish')
    except Exception:
        return text.lower().split()


def exact_match(prediction: str, reference: str) -> float:
    return float(normalize_answer(prediction) == normalize_answer(reference))


def token_f1(prediction: str, reference: str) -> float:
    pred_tokens = Counter(tokenize(normalize_answer(prediction)))
    ref_tokens = Counter(tokenize(normalize_answer(reference)))

    common = pred_tokens & ref_tokens
    num_common = sum(common.values())

    if num_common == 0:
        return 0.0

    precision = num_common / sum(pred_tokens.values())
    recall = num_common / sum(ref_tokens.values())
    f1 = (2 * precision * recall) / (precision + recall)
    return f1


def bleu_score(prediction: str, reference: str, n: int = 4) -> float:
    pred_tokens = tokenize(prediction)
    ref_tokens = tokenize(reference)
    if not pred_tokens or not ref_tokens:
        return 0.0
    smoothing = SmoothingFunction().method1
    weights = tuple([1.0 / n] * n)
    try:
        return sentence_bleu([ref_tokens], pred_tokens, weights=weights, smoothing_function=smoothing)
    except Exception:
        return 0.0


def rouge_scores(prediction: str, reference: str) -> Dict[str, float]:
    scorer = rouge_scorer.RougeScorer(['rouge1', 'rouge2', 'rougeL'], use_stemmer=False)
    try:
        scores = scorer.score(reference, prediction)
        return {
            'rouge1_f': scores['rouge1'].fmeasure,
            'rouge2_f': scores['rouge2'].fmeasure,
            'rougeL_f': scores['rougeL'].fmeasure
        }
    except Exception:
        return {'rouge1_f': 0.0, 'rouge2_f': 0.0, 'rougeL_f': 0.0}


def evaluate_qa(
    predictions: List[str],
    references: List[str]
) -> Dict[str, float]:
    assert len(predictions) == len(references), "Predictions and references must be the same length"

    em_scores = []
    f1_scores = []
    bleu_scores_list = []
    rouge1_scores = []
    rouge2_scores = []
    rougeL_scores = []

    for pred, ref in zip(predictions, references):
        em_scores.append(exact_match(pred, ref))
        f1_scores.append(token_f1(pred, ref))
        bleu_scores_list.append(bleu_score(pred, ref))
        r = rouge_scores(pred, ref)
        rouge1_scores.append(r['rouge1_f'])
        rouge2_scores.append(r['rouge2_f'])
        rougeL_scores.append(r['rougeL_f'])

    return {
        'ExactMatch': float(np.mean(em_scores)),
        'F1': float(np.mean(f1_scores)),
        'BLEU-4': float(np.mean(bleu_scores_list)),
        'ROUGE-1': float(np.mean(rouge1_scores)),
        'ROUGE-2': float(np.mean(rouge2_scores)),
        'ROUGE-L': float(np.mean(rougeL_scores)),
    }


def citation_accuracy(
    rag_results: List,
    benchmark: List[Dict]
) -> Dict[str, float]:
    precisions = []
    recalls = []
    f1s = []

    for result, item in zip(rag_results, benchmark):
        relevant = set(item.get('relevant_doc_ids', []))
        if not relevant:
            continue
        cited = set(result.cited_doc_ids)

        if not cited:
            precisions.append(0.0)
            recalls.append(0.0)
            f1s.append(0.0)
            continue

        tp = len(cited & relevant)
        precision = tp / len(cited) if cited else 0.0
        recall = tp / len(relevant) if relevant else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

        precisions.append(precision)
        recalls.append(recall)
        f1s.append(f1)

    return {
        'CitationPrecision': float(np.mean(precisions)) if precisions else 0.0,
        'CitationRecall': float(np.mean(recalls)) if recalls else 0.0,
        'CitationF1': float(np.mean(f1s)) if f1s else 0.0
    }


def log_qa_metrics(metrics: Dict[str, float], config_name: str = ""):
    prefix = f"[{config_name}] " if config_name else ""
    for k, v in sorted(metrics.items()):
        logger.info(f"{prefix}{k}: {v:.4f}")

import logging
import re
from typing import List, Dict, Optional, Tuple

import numpy as np
import torch
from sentence_transformers.cross_encoder import CrossEncoder

logger = logging.getLogger(__name__)


def tokenize_sentences(text: str) -> List[str]:
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if len(s.strip()) > 10]


def compute_nli_faithfulness(
    answer: str,
    context: str,
    nli_model,
    tokenizer,
    device: str = 'cuda',
    threshold: float = 0.5
) -> Dict[str, float]:
    sentences = tokenize_sentences(answer)
    if not sentences:
        return {'faithfulness': 0.0, 'n_sentences': 0, 'supported_ratio': 0.0}

    supported = 0
    for sent in sentences:
        inputs = tokenizer(
            context[:512],
            sent,
            return_tensors='pt',
            truncation=True,
            max_length=512,
            padding=True
        ).to(device)

        with torch.inference_mode():
            logits = nli_model(**inputs).logits

        probs = torch.softmax(logits, dim=-1).cpu().numpy()[0]
        entailment_prob = probs[2] if len(probs) > 2 else probs[-1]
        if entailment_prob >= threshold:
            supported += 1

    supported_ratio = supported / len(sentences)
    return {
        'faithfulness': supported_ratio,
        'n_sentences': len(sentences),
        'supported_ratio': supported_ratio
    }


class CrossEncoderFaithfulness:
    def __init__(self, model_path: str, device: str = 'cuda'):
        self.model = CrossEncoder(model_path, device=device)
        self.device = device

    def score(self, answer: str, context: str) -> float:
        sentences = tokenize_sentences(answer)
        if not sentences:
            return 0.0
        pairs = [(context[:512], s) for s in sentences]
        scores = self.model.predict(pairs, show_progress_bar=False)
        scores_normalized = 1 / (1 + np.exp(-scores))
        return float(np.mean(scores_normalized))

    def batch_score(
        self,
        answers: List[str],
        contexts: List[str]
    ) -> List[float]:
        return [self.score(a, c) for a, c in zip(answers, contexts)]


def compute_token_attribution(answer: str, context: str) -> Dict[str, float]:
    answer_tokens = set(answer.lower().split())
    context_tokens = set(context.lower().split())

    if not answer_tokens:
        return {'attribution_ratio': 0.0, 'unattributed_tokens': 0, 'total_tokens': 0}

    stopwords = {
        've', 'ile', 'bir', 'bu', 'da', 'de', 'ki', 'mi', 'mu', 'mü',
        'ne', 'ya', 'ama', 'için', 'gibi', 'kadar', 'göre', 'is', 'the',
        'a', 'an', 'of', 'to', 'in', 'on', 'at', 'by'
    }
    content_tokens = answer_tokens - stopwords

    if not content_tokens:
        return {'attribution_ratio': 1.0, 'unattributed_tokens': 0, 'total_tokens': 0}

    attributed = content_tokens & context_tokens
    ratio = len(attributed) / len(content_tokens)
    return {
        'attribution_ratio': ratio,
        'unattributed_tokens': len(content_tokens) - len(attributed),
        'total_tokens': len(content_tokens)
    }


def hallucination_analysis(
    rag_results: List,
    benchmark: List[Dict],
    faithfulness_scorer: Optional[CrossEncoderFaithfulness] = None
) -> Dict[str, float]:
    faithfulness_scores = []
    attribution_scores = []
    hallucination_flags = []

    for result, item in zip(rag_results, benchmark):
        answer = result.answer
        context = ' '.join(doc['text'] for doc in result.reranked_docs)
        reference = item.get('answer', '')

        attr = compute_token_attribution(answer, context)
        attribution_scores.append(attr['attribution_ratio'])

        if faithfulness_scorer and context:
            faith = faithfulness_scorer.score(answer, context)
            faithfulness_scores.append(faith)
        else:
            faithfulness_scores.append(attr['attribution_ratio'])

        is_hallucinated = faithfulness_scores[-1] < 0.4
        hallucination_flags.append(float(is_hallucinated))

    metrics = {
        'Faithfulness': float(np.mean(faithfulness_scores)) if faithfulness_scores else 0.0,
        'AttributionRatio': float(np.mean(attribution_scores)) if attribution_scores else 0.0,
        'HallucinationRate': float(np.mean(hallucination_flags)) if hallucination_flags else 0.0,
    }
    return metrics


def analyze_hallucination_examples(
    rag_results: List,
    benchmark: List[Dict],
    faithfulness_scores: List[float],
    n_examples: int = 10
) -> List[Dict]:
    items = sorted(
        zip(rag_results, benchmark, faithfulness_scores),
        key=lambda x: x[2]
    )

    examples = []
    for result, item, score in items[:n_examples]:
        examples.append({
            'question': item['question'],
            'reference_answer': item.get('answer', ''),
            'predicted_answer': result.answer,
            'faithfulness': score,
            'retrieved_context': ' '.join(d['text'][:200] for d in result.reranked_docs[:2])
        })
    return examples

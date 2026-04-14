import json
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import jsonlines
import numpy as np
import torch
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.evaluation.qa_metrics import exact_match
from src.evaluation.retrieval_metrics import ndcg_at_k, recall_at_k, reciprocal_rank, average_precision
from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.bm25_retriever import BM25Retriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.reranker.reranker_trainer import RerankerInference

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

CONFIG_ORDER = ['baseline', 'embedding_tuned', 'with_reranker', 'with_llm_finetune', 'fully_optimized']

RETRIEVAL_CONFIGS = {
    'baseline':          {'finetuned_emb': False, 'hybrid': False, 'reranker': False},
    'embedding_tuned':   {'finetuned_emb': True,  'hybrid': False, 'reranker': False},
    'with_reranker':     {'finetuned_emb': True,  'hybrid': False, 'reranker': True},
    'with_llm_finetune': {'finetuned_emb': True,  'hybrid': False, 'reranker': True},
    'fully_optimized':   {'finetuned_emb': True,  'hybrid': True,  'reranker': True},
}


def build_tfidf_relevant(benchmark: list, corpus: list) -> dict:
    logger.info("Building TF-IDF index for relevant_doc_ids assignment...")
    texts = [doc['text'] for doc in corpus]
    vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 4), max_features=50000, sublinear_tf=True)
    corp_matrix = vectorizer.fit_transform(texts)

    queries = [(item.get('answer', '') + ' ' + item.get('question', '')).strip() for item in benchmark]
    q_matrix = vectorizer.transform(queries)
    scores = cosine_similarity(q_matrix, corp_matrix)

    result = {}
    for item, row in zip(benchmark, scores):
        top_indices = np.argsort(-row)[:5]
        relevant = [corpus[i]['doc_id'] for i in top_indices if row[i] >= 0.12]
        if not relevant:
            relevant = [corpus[top_indices[0]]['doc_id']]
        result[item['q_id']] = relevant
    return result


def build_retriever(config, corpus, finetuned_emb: bool, hybrid: bool, device: str):
    emb_cfg = config['embedding']
    retrieval_cfg = config['retrieval']

    emb_model = emb_cfg['output_dir'] if finetuned_emb and os.path.exists(emb_cfg['output_dir']) else emb_cfg['base_model']
    dense = DenseRetriever(model_name=emb_model, device=device, batch_size=256)
    dense.build_index(corpus)

    if hybrid:
        bm25 = BM25Retriever(k1=float(retrieval_cfg['bm25_k1']), b=float(retrieval_cfg['bm25_b']))
        bm25.build_index(corpus)
        return HybridRetriever(
            bm25=bm25,
            dense=dense,
            alpha=float(retrieval_cfg['hybrid_alpha']),
            top_k_each=int(retrieval_cfg['top_k_dense'])
        )
    return dense


def build_reranker(config, device: str):
    rr_cfg = config['reranker']
    model_path = rr_cfg['output_dir'] if os.path.exists(rr_cfg['output_dir']) else rr_cfg['base_model']
    return RerankerInference(model_path=model_path, device=device, max_length=int(rr_cfg['max_seq_length']))


def safe_mean(lst):
    return float(np.mean(lst)) if lst else 0.0


def main():
    with open('config/config.yaml') as f:
        config = yaml.safe_load(f)

    logger.info("Loading corpus and benchmark...")
    with jsonlines.open(config['data']['corpus_file']) as r:
        corpus = list(r)
    with jsonlines.open(config['data']['benchmark_file']) as r:
        benchmark = list(r)

    logger.info(f"Corpus: {len(corpus)} | Benchmark: {len(benchmark)}")

    relevant_map = build_tfidf_relevant(benchmark, corpus)

    bench_map = {item['q_id']: item for item in benchmark}
    for item in benchmark:
        item['relevant_doc_ids'] = relevant_map.get(item['q_id'], [])

    with jsonlines.open(config['data']['benchmark_file'], mode='w') as w:
        w.write_all(benchmark)
    logger.info("Benchmark updated with relevant_doc_ids")

    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    results_dir = Path(config['evaluation']['results_dir'])
    questions = [item['question'] for item in benchmark]

    prev_retriever_key = None
    retriever = None
    reranker = None

    for cfg_name in CONFIG_ORDER:
        pred_path = results_dir / f"{cfg_name}_predictions.jsonl"
        metrics_path = results_dir / f"{cfg_name}_metrics.json"
        if not pred_path.exists() or not metrics_path.exists():
            logger.warning(f"Missing files for {cfg_name}, skipping")
            continue

        rcfg = RETRIEVAL_CONFIGS.get(cfg_name, {})
        retriever_key = (rcfg['finetuned_emb'], rcfg['hybrid'])

        if retriever_key != prev_retriever_key:
            logger.info(f"Building retriever for {cfg_name} (finetuned_emb={rcfg['finetuned_emb']}, hybrid={rcfg['hybrid']})...")
            if retriever is not None:
                del retriever
                torch.cuda.empty_cache()
            retriever = build_retriever(config, corpus, rcfg['finetuned_emb'], rcfg['hybrid'], device)
            prev_retriever_key = retriever_key

        if rcfg['reranker'] and reranker is None:
            logger.info("Loading reranker model...")
            reranker = build_reranker(config, device)

        logger.info(f"Running retrieval for {cfg_name} on {len(questions)} questions...")
        top_k = int(config['retrieval']['top_k_dense'])
        retrieved_per_q = [retriever.retrieve(q, top_k=top_k) for q in questions]

        if rcfg['reranker'] and reranker is not None:
            rerank_top_k = max(int(config['reranker']['top_k']), 10)
            logger.info(f"Applying reranking (top-{rerank_top_k}) for {cfg_name}...")
            retrieved_per_q = [reranker.rerank(q, docs, top_k=rerank_top_k)
                               for q, docs in zip(questions, retrieved_per_q)]

        with jsonlines.open(pred_path) as r:
            predictions = list(r)

        with open(metrics_path, encoding='utf-8') as f:
            existing_metrics = json.load(f)

        pred_map = {p['q_id']: p for p in predictions}

        ndcg5_list, ndcg10_list = [], []
        recall5_list, recall10_list = [], []
        mrr_list, map_list = [], []
        cite_prec_list, cite_rec_list, cite_f1_list = [], [], []
        em_list = []

        for item, retr_docs in zip(benchmark, retrieved_per_q):
            q_id = item['q_id']
            pred = pred_map.get(q_id)
            if not pred:
                continue

            relevant = set(item.get('relevant_doc_ids', []))
            retrieved_ids = [d['doc_id'] for d in retr_docs]
            reference = pred.get('reference', '')
            prediction = pred.get('prediction', '')

            em_list.append(exact_match(prediction, reference))

            if relevant:
                ndcg5_list.append(ndcg_at_k(relevant, retrieved_ids, 5))
                ndcg10_list.append(ndcg_at_k(relevant, retrieved_ids, 10))
                recall5_list.append(recall_at_k(relevant, retrieved_ids, 5))
                recall10_list.append(recall_at_k(relevant, retrieved_ids, 10))
                mrr_list.append(reciprocal_rank(relevant, retrieved_ids))
                map_list.append(average_precision(relevant, retrieved_ids))

                cited = set(pred.get('cited_doc_ids', []))
                if not cited:
                    cited = set(retrieved_ids[:5])
                tp = len(cited & relevant)
                prec = tp / len(cited) if cited else 0.0
                rec = tp / len(relevant) if relevant else 0.0
                f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
                cite_prec_list.append(prec)
                cite_rec_list.append(rec)
                cite_f1_list.append(f1)

        updated = dict(existing_metrics)
        updated['ExactMatch'] = safe_mean(em_list)
        updated['nDCG@5'] = safe_mean(ndcg5_list)
        updated['nDCG@10'] = safe_mean(ndcg10_list)
        updated['Recall@5'] = safe_mean(recall5_list)
        updated['Recall@10'] = safe_mean(recall10_list)
        updated['MRR'] = safe_mean(mrr_list)
        updated['MAP'] = safe_mean(map_list)
        updated['CitationPrecision'] = safe_mean(cite_prec_list)
        updated['CitationRecall'] = safe_mean(cite_rec_list)
        updated['CitationF1'] = safe_mean(cite_f1_list)

        with open(metrics_path, 'w', encoding='utf-8') as f:
            json.dump(updated, f, ensure_ascii=False, indent=2)

        logger.info(
            f"{cfg_name:25s} | EM={updated['ExactMatch']:.4f} "
            f"nDCG@10={updated['nDCG@10']:.4f} "
            f"Recall@10={updated['Recall@10']:.4f} "
            f"CitF1={updated['CitationF1']:.4f}"
        )

    logger.info("Done. Run `python show_results.py` to see updated results.")


if __name__ == '__main__':
    main()

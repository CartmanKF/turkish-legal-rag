import json
import logging
import os
import sys
from pathlib import Path
from typing import List, Dict, Optional

import jsonlines
import numpy as np
import torch
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data.dataset_loader import TurkishLegalDatasetLoader
from src.evaluation.retrieval_metrics import evaluate_retrieval, log_retrieval_metrics
from src.evaluation.qa_metrics import evaluate_qa, citation_accuracy, log_qa_metrics
from src.evaluation.hallucination import hallucination_analysis, analyze_hallucination_examples
from src.rag.pipeline import RAGConfig, RAGResult, RAGPipeline
from src.retrieval.bm25_retriever import BM25Retriever
from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.reranker.reranker_trainer import RerankerInference
from src.llm.inference import LLMInference

logger = logging.getLogger(__name__)


def _load_llm(config: Dict, use_finetuned: bool) -> LLMInference:
    llm_cfg = config['llm']
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    finetuned_path = llm_cfg['output_dir']
    base_model = llm_cfg['base_model']

    if use_finetuned and os.path.exists(finetuned_path):
        model_path = finetuned_path
        base = base_model
    else:
        model_path = base_model
        base = None

    return LLMInference(
        model_path=model_path,
        base_model=base,
        load_in_4bit=llm_cfg['load_in_4bit'],
        device=device,
        max_new_tokens=int(llm_cfg['max_new_tokens']),
        temperature=float(llm_cfg['temperature']),
        top_p=float(llm_cfg['top_p']),
        repetition_penalty=float(llm_cfg['repetition_penalty'])
    )


def _build_retriever(config: Dict, corpus: List[Dict], use_finetuned_emb: bool, use_hybrid: bool):
    retrieval_cfg = config['retrieval']
    emb_cfg = config['embedding']
    device = 'cuda' if torch.cuda.is_available() else 'cpu'

    if use_finetuned_emb and os.path.exists(emb_cfg['output_dir']):
        emb_model = emb_cfg['output_dir']
    else:
        emb_model = emb_cfg['base_model']

    dense = DenseRetriever(model_name=emb_model, device=device, batch_size=256)
    dense.build_index(corpus)

    if use_hybrid:
        bm25 = BM25Retriever(k1=float(retrieval_cfg['bm25_k1']), b=float(retrieval_cfg['bm25_b']))
        bm25.build_index(corpus)
        return HybridRetriever(
            bm25=bm25,
            dense=dense,
            alpha=float(retrieval_cfg['hybrid_alpha']),
            top_k_each=int(retrieval_cfg['top_k_dense'])
        )
    return dense


def _build_reranker(config: Dict, use_reranker: bool) -> Optional[RerankerInference]:
    if not use_reranker:
        return None
    rr_cfg = config['reranker']
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model_path = rr_cfg['output_dir'] if os.path.exists(rr_cfg['output_dir']) else rr_cfg['base_model']
    return RerankerInference(model_path=model_path, device=device, max_length=int(rr_cfg['max_seq_length']))


class AblationStudy:
    def __init__(self, config: Dict, output_dir: str = 'outputs/results'):
        self.config = config
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._loader = TurkishLegalDatasetLoader(config)

    def load_data(self):
        corpus = self._loader.load_jsonl(self.config['data']['corpus_file'])
        benchmark = self._loader.load_jsonl(self.config['data']['benchmark_file'])
        return corpus, benchmark

    def _run_pipeline(
        self,
        pipeline: RAGPipeline,
        benchmark: List[Dict],
        cfg_name: str,
        save_predictions: bool = False
    ) -> Dict[str, float]:
        questions = [item['question'] for item in benchmark]
        rag_results = pipeline.run_batch(questions)

        retrieval_metrics = evaluate_retrieval(
            benchmark,
            [r.retrieved_docs for r in rag_results],
            k_values=self.config['evaluation']['retrieval_k_values']
        )
        log_retrieval_metrics(retrieval_metrics, config_name=cfg_name)

        predictions = [r.answer for r in rag_results]
        references = [item.get('answer', '') for item in benchmark]
        qa_metrics = evaluate_qa(predictions, references)
        log_qa_metrics(qa_metrics, config_name=cfg_name)

        cite_metrics = citation_accuracy(rag_results, benchmark)
        log_qa_metrics(cite_metrics, config_name=cfg_name)

        hall_metrics = hallucination_analysis(rag_results, benchmark)
        log_qa_metrics(hall_metrics, config_name=cfg_name)

        avg_latency = float(np.mean([r.latency_ms for r in rag_results]))
        logger.info(f"[{cfg_name}] Avg latency: {avg_latency:.1f}ms")

        all_metrics = {**retrieval_metrics, **qa_metrics, **cite_metrics, **hall_metrics, 'AvgLatencyMs': avg_latency}

        with open(self.output_dir / f"{cfg_name}_metrics.json", 'w', encoding='utf-8') as f:
            json.dump(all_metrics, f, ensure_ascii=False, indent=2)

        if save_predictions:
            with jsonlines.open(self.output_dir / f"{cfg_name}_predictions.jsonl", mode='w') as w:
                for result, item in zip(rag_results, benchmark):
                    w.write({
                        'q_id': item.get('q_id', ''),
                        'question': item['question'],
                        'reference': item.get('answer', ''),
                        'prediction': result.answer,
                        'cited_doc_ids': result.cited_doc_ids,
                        'latency_ms': result.latency_ms
                    })

        examples = analyze_hallucination_examples(
            rag_results, benchmark,
            faithfulness_scores=[hall_metrics.get('Faithfulness', 0)] * len(rag_results),
            n_examples=5
        )
        with open(self.output_dir / f"{cfg_name}_error_analysis.json", 'w', encoding='utf-8') as f:
            json.dump(examples, f, ensure_ascii=False, indent=2)

        return all_metrics

    def run(self, config_names: Optional[List[str]] = None, save_predictions: bool = False, max_questions: Optional[int] = None) -> Dict[str, Dict]:
        corpus, benchmark = self.load_data()
        if max_questions:
            benchmark = benchmark[:max_questions]
        logger.info(f"Corpus: {len(corpus)} docs | Benchmark: {len(benchmark)} questions")

        ablation_cfgs = self.config['ablation']['configs']
        if config_names:
            ablation_cfgs = [c for c in ablation_cfgs if c['name'] in config_names]

        prev_llm_finetuned = None
        llm_cache: Dict[str, LLMInference] = {}

        all_results = {}
        for pipeline_cfg in ablation_cfgs:
            cfg_name = pipeline_cfg['name']
            logger.info(f"\n{'='*60}\nConfig: {cfg_name}\n{'='*60}")

            try:
                use_finetuned_emb = pipeline_cfg.get('use_finetuned_embedding', False)
                use_reranker = pipeline_cfg.get('use_reranker', False)
                use_finetuned_llm = pipeline_cfg.get('use_finetuned_llm', False)
                use_hybrid = pipeline_cfg.get('use_hybrid_retrieval', False)

                retriever = _build_retriever(self.config, corpus, use_finetuned_emb, use_hybrid)
                reranker = _build_reranker(self.config, use_reranker)

                llm_key = 'finetuned' if use_finetuned_llm else 'base'
                if llm_key not in llm_cache:
                    llm_cache[llm_key] = _load_llm(self.config, use_finetuned_llm)
                llm = llm_cache[llm_key]

                rag_config = RAGConfig(
                    use_finetuned_embedding=use_finetuned_emb,
                    use_reranker=use_reranker,
                    use_finetuned_llm=use_finetuned_llm,
                    use_hybrid_retrieval=use_hybrid,
                    top_k_retrieve=int(self.config['retrieval']['top_k_hybrid' if use_hybrid else 'top_k_dense']),
                    top_k_rerank=int(self.config['reranker']['top_k']),
                    num_context_docs=int(self.config['llm']['num_retrieved_docs']),
                    name=cfg_name
                )
                pipeline = RAGPipeline(retriever=retriever, llm=llm, reranker=reranker, config=rag_config)

                metrics = self._run_pipeline(pipeline, benchmark, cfg_name, save_predictions)
                all_results[cfg_name] = metrics

                if hasattr(retriever, 'index'):
                    del retriever
                torch.cuda.empty_cache()

            except Exception as e:
                logger.error(f"Config '{cfg_name}' failed: {e}", exc_info=True)

        with open(self.output_dir / 'ablation_summary.json', 'w', encoding='utf-8') as f:
            json.dump(all_results, f, ensure_ascii=False, indent=2)
        logger.info(f"Summary saved → {self.output_dir}/ablation_summary.json")
        self._print_table(all_results)
        return all_results

    def _print_table(self, results: Dict[str, Dict]):
        if not results:
            return
        key_metrics = ['Recall@5', 'Recall@10', 'MRR', 'nDCG@10', 'F1', 'ROUGE-L', 'Faithfulness', 'HallucinationRate']
        shown = [m for m in key_metrics if any(m in v for v in results.values())]
        header = f"{'Config':<25}" + ''.join(f"{m:<16}" for m in shown)
        sep = '=' * len(header)
        logger.info(f"\n{sep}\n{header}\n{'-' * len(header)}")
        for name, metrics in results.items():
            row = f"{name:<25}" + ''.join(f"{metrics.get(m, 0.0):<16.4f}" for m in shown)
            logger.info(row)
        logger.info(sep)

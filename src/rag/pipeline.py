import logging
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Any

logger = logging.getLogger(__name__)


@dataclass
class RAGConfig:
    use_finetuned_embedding: bool = False
    use_reranker: bool = False
    use_finetuned_llm: bool = False
    use_hybrid_retrieval: bool = False
    top_k_retrieve: int = 20
    top_k_rerank: int = 5
    num_context_docs: int = 5
    name: str = "baseline"


@dataclass
class RAGResult:
    question: str
    answer: str
    retrieved_docs: List[Dict]
    reranked_docs: List[Dict]
    cited_doc_ids: List[str]
    latency_ms: float
    config_name: str


class RAGPipeline:
    def __init__(
        self,
        retriever,
        llm,
        reranker=None,
        config: Optional[RAGConfig] = None
    ):
        self.retriever = retriever
        self.llm = llm
        self.reranker = reranker
        self.config = config or RAGConfig()

    def retrieve(self, question: str) -> List[Dict]:
        return self.retriever.retrieve(question, top_k=self.config.top_k_retrieve)

    def rerank(self, question: str, candidates: List[Dict]) -> List[Dict]:
        if self.reranker is None or not self.config.use_reranker:
            return candidates[:self.config.top_k_rerank]
        return self.reranker.rerank(question, candidates, top_k=self.config.top_k_rerank)

    def build_context(self, docs: List[Dict]) -> Tuple[str, List[str]]:
        context_parts = []
        doc_ids = []
        for i, doc in enumerate(docs[:self.config.num_context_docs], start=1):
            context_parts.append(f"[{i}] {doc['text']}")
            doc_ids.append(doc.get('doc_id', f'doc_{i}'))
        return '\n\n'.join(context_parts), doc_ids

    def answer(self, question: str, context: str) -> Tuple[str, List[str]]:
        if hasattr(self.llm, 'generate_with_citations'):
            docs_for_llm = [{'text': p.split('] ', 1)[-1], 'doc_id': f'doc_{i}'}
                            for i, p in enumerate(context.split('\n\n'))]
            return self.llm.generate_with_citations(
                question, docs_for_llm, max_docs=self.config.num_context_docs
            )
        answer_text = self.llm.generate(question, context)
        import re
        cited = list(set(re.findall(r'\[(\d+)\]', answer_text)))
        return answer_text, cited

    def run(self, question: str) -> RAGResult:
        t0 = time.time()

        retrieved = self.retrieve(question)
        reranked = self.rerank(question, retrieved)
        context, doc_ids = self.build_context(reranked)
        answer_text, cited = self.answer(question, context)

        latency = (time.time() - t0) * 1000
        return RAGResult(
            question=question,
            answer=answer_text,
            retrieved_docs=retrieved,
            reranked_docs=reranked,
            cited_doc_ids=cited,
            latency_ms=latency,
            config_name=self.config.name
        )

    def run_batch(self, questions: List[str]) -> List[RAGResult]:
        from tqdm import tqdm
        return [self.run(q) for q in tqdm(questions, desc=f"RAG [{self.config.name}]")]


def build_pipeline_from_config(
    pipeline_cfg: Dict,
    global_config: Dict,
    corpus: List[Dict]
) -> RAGPipeline:
    import os
    import torch
    from sentence_transformers import SentenceTransformer

    cfg = global_config
    rag_cfg = RAGConfig(
        use_finetuned_embedding=pipeline_cfg.get('use_finetuned_embedding', False),
        use_reranker=pipeline_cfg.get('use_reranker', False),
        use_finetuned_llm=pipeline_cfg.get('use_finetuned_llm', False),
        use_hybrid_retrieval=pipeline_cfg.get('use_hybrid_retrieval', False),
        top_k_retrieve=cfg['retrieval']['top_k_hybrid'] if pipeline_cfg.get('use_hybrid_retrieval') else cfg['retrieval']['top_k_dense'],
        top_k_rerank=cfg['reranker']['top_k'],
        num_context_docs=cfg['llm']['num_retrieved_docs'],
        name=pipeline_cfg.get('name', 'unnamed')
    )

    device = cfg['project']['device'] if torch.cuda.is_available() else 'cpu'

    from src.retrieval.bm25_retriever import BM25Retriever
    from src.retrieval.dense_retriever import DenseRetriever
    from src.retrieval.hybrid_retriever import HybridRetriever

    if rag_cfg.use_finetuned_embedding and os.path.exists(cfg['embedding']['output_dir']):
        emb_model = cfg['embedding']['output_dir']
    else:
        emb_model = cfg['embedding']['base_model']

    dense = DenseRetriever(
        model_name=emb_model,
        device=device,
        batch_size=cfg['retrieval'].get('batch_size', 256)
    )
    dense.build_index(corpus)

    if rag_cfg.use_hybrid_retrieval:
        bm25 = BM25Retriever(k1=cfg['retrieval']['bm25_k1'], b=cfg['retrieval']['bm25_b'])
        bm25.build_index(corpus)
        retriever = HybridRetriever(
            bm25=bm25,
            dense=dense,
            alpha=cfg['retrieval']['hybrid_alpha'],
            top_k_each=cfg['retrieval']['top_k_dense']
        )
    else:
        retriever = dense

    reranker = None
    if rag_cfg.use_reranker:
        from src.reranker.reranker_trainer import RerankerInference
        reranker_path = cfg['reranker']['output_dir']
        if not os.path.exists(reranker_path):
            reranker_path = cfg['reranker']['base_model']
        reranker = RerankerInference(
            model_path=reranker_path,
            device=device,
            max_length=cfg['reranker']['max_seq_length']
        )

    from src.llm.inference import LLMInference
    llm_path = cfg['llm']['output_dir'] if rag_cfg.use_finetuned_llm and os.path.exists(cfg['llm']['output_dir']) else cfg['llm']['base_model']
    llm = LLMInference(
        model_path=llm_path,
        base_model=cfg['llm']['base_model'] if rag_cfg.use_finetuned_llm else None,
        load_in_4bit=cfg['llm']['load_in_4bit'],
        device=device,
        max_new_tokens=cfg['llm']['max_new_tokens'],
        temperature=cfg['llm']['temperature'],
        top_p=cfg['llm']['top_p'],
        repetition_penalty=cfg['llm']['repetition_penalty']
    )

    return RAGPipeline(retriever=retriever, llm=llm, reranker=reranker, config=rag_cfg)

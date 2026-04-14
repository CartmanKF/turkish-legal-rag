import sys
import os
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml
import jsonlines
import torch

from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.bm25_retriever import BM25Retriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.reranker.reranker_trainer import RerankerInference
from src.llm.inference import LLMInference

BANNER = """
╔══════════════════════════════════════════════════════════════╗
║     Türk Hukuku Soru-Cevap Sistemi — Optimized RAG Demo     ║
║          CENG493 Term Project — Qwen2.5-1.5B-Instruct       ║
╚══════════════════════════════════════════════════════════════╝
"""


def load_system(config):
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"  Cihaz: {device.upper()}")

    with jsonlines.open(config['data']['corpus_file']) as r:
        corpus = list(r)
    print(f"  Corpus: {len(corpus):,} belge yüklendi")

    emb_path = config['embedding']['output_dir']
    if not os.path.exists(emb_path):
        emb_path = config['embedding']['base_model']
    dense = DenseRetriever(model_name=emb_path, device=device, batch_size=256)
    dense.build_index(corpus)

    bm25 = BM25Retriever(
        k1=float(config['retrieval']['bm25_k1']),
        b=float(config['retrieval']['bm25_b'])
    )
    bm25.build_index(corpus)

    retriever = HybridRetriever(
        bm25=bm25,
        dense=dense,
        alpha=float(config['retrieval']['hybrid_alpha']),
        top_k_each=int(config['retrieval']['top_k_dense'])
    )
    print("  Hybrid retriever (BM25 + Dense) hazır")

    rr_path = config['reranker']['output_dir']
    if not os.path.exists(rr_path):
        rr_path = config['reranker']['base_model']
    reranker = RerankerInference(
        model_path=rr_path,
        device=device,
        max_length=int(config['reranker']['max_seq_length'])
    )
    print("  Reranker hazır")

    llm_path = config['llm']['output_dir']
    base_model = config['llm']['base_model']
    if not os.path.exists(llm_path):
        llm_path = base_model
        base_model = None
    llm = LLMInference(
        model_path=llm_path,
        base_model=base_model if llm_path != base_model else None,
        load_in_4bit=config['llm']['load_in_4bit'],
        device=device,
        max_new_tokens=int(config['llm']['max_new_tokens']),
        temperature=float(config['llm']['temperature']),
        top_p=float(config['llm']['top_p']),
        repetition_penalty=float(config['llm']['repetition_penalty'])
    )
    print("  LLM (Qwen2.5-1.5B-Instruct + LoRA) hazır")

    return corpus, retriever, reranker, llm


def answer_question(question, corpus, retriever, reranker, llm, config, top_k=20, rerank_k=5, context_docs=5):
    t0 = time.time()

    candidates = retriever.retrieve(question, top_k=top_k)
    reranked = reranker.rerank(question, candidates, top_k=rerank_k)

    context_parts = []
    for i, doc in enumerate(reranked[:context_docs], 1):
        context_parts.append(f"[{i}] {doc['text']}")
    context = '\n\n'.join(context_parts)

    answer = llm.generate(question, context)
    elapsed = time.time() - t0

    return answer, reranked[:context_docs], elapsed


def print_result(question, answer, docs, elapsed):
    print("\n" + "─" * 66)
    print(f"  Soru: {question}")
    print("─" * 66)
    print(f"  Cevap:\n")
    for line in answer.split('. '):
        if line.strip():
            print(f"    {line.strip()}.")
    print(f"\n  Süre: {elapsed:.1f}s")
    print("\n  Kullanılan Kaynaklar:")
    for i, doc in enumerate(docs[:3], 1):
        snippet = doc['text'][:120].replace('\n', ' ')
        print(f"    [{i}] {snippet}...")
    print("─" * 66)


def main():
    print(BANNER)

    with open('config/config.yaml') as f:
        config = yaml.safe_load(f)

    print("\n  Sistem yükleniyor...\n")
    corpus, retriever, reranker, llm = load_system(config)
    print("\n  Sistem hazır!\n")

    print("  Çıkmak için 'q' veya 'quit' yazın.")
    print("  Örnek sorular:")
    print("    - İşçinin fazla mesai hakkı nedir?")
    print("    - Boşanma davası nasıl açılır?")
    print("    - Kira artış oranı nasıl belirlenir?")
    print()

    while True:
        try:
            question = input("  Sorunuz: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n  Çıkılıyor...")
            break

        if not question:
            continue
        if question.lower() in ('q', 'quit', 'exit', 'çık', 'çıkış'):
            print("\n  Çıkılıyor...")
            break

        print("\n  Cevap hazırlanıyor...")
        try:
            answer, docs, elapsed = answer_question(
                question, corpus, retriever, reranker, llm, config
            )
            print_result(question, answer, docs, elapsed)
        except Exception as e:
            print(f"\n  Hata: {e}")


if __name__ == '__main__':
    main()

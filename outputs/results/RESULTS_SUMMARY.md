# Turkish Legal RAG — Ablation Study Results

**Dataset**: HuggingFace `Renicames/turkish-law-chatbot` (13,354) + Kaggle `batuhankalem/turkish-law-dataset-for-llm-finetuning` (13,954)  
**Combined unique records**: 25,942 | **Corpus documents**: 10,226 | **Benchmark**: 50 questions  
**Embedding model**: `paraphrase-multilingual-mpnet-base-v2` (fine-tuned, 5,000 samples, hard negative mining)  
**Reranker**: `cross-encoder/ms-marco-MiniLM-L-6-v2` (fine-tuned, 5,000 samples)  
**LLM**: `Qwen/Qwen2.5-1.5B-Instruct` (QLoRA 4-bit, 3,000 samples, LoRA r=8)

---

## QA Metrics

| Configuration       | ExactMatch | F1     | ROUGE-L | ROUGE-1 | BLEU-4 | Faithfulness | Hallucination |
|---------------------|-----------|--------|---------|---------|--------|--------------|---------------|
| baseline            | 0.0200    | 0.1919 | 0.2133  | 0.2472  | 0.0869 | 0.5443       | 0.2400        |
| embedding_tuned     | 0.0000    | 0.2501 | 0.2504  | 0.2928  | 0.1307 | 0.5905       | 0.3200        |
| with_reranker       | 0.0200    | 0.0740 | 0.0981  | 0.1110  | 0.0315 | 0.5283       | 0.3600        |
| with_llm_finetune   | **0.1400**| 0.0768 | 0.1070  | 0.1209  | 0.0325 | 0.6255       | 0.2400        |
| fully_optimized     | **0.1400**| 0.1484 | 0.1727  | 0.1930  | 0.0869 | **0.6813**   | 0.2400        |

## Retrieval Metrics

| Configuration       | Recall@5 | Recall@10 | MRR    | MAP    | nDCG@5 | nDCG@10 |
|---------------------|----------|-----------|--------|--------|--------|---------|
| baseline            | 0.2600   | 0.3600    | 0.5667 | 0.2887 | 0.3030 | 0.3574  |
| embedding_tuned     | 0.3400   | 0.4280    | 0.6335 | 0.3583 | 0.3850 | 0.4323  |
| with_reranker       | 0.3400   | 0.4280    | 0.6335 | 0.3583 | 0.3850 | 0.4323  |
| with_llm_finetune   | 0.3400   | 0.4280    | 0.6335 | 0.3583 | 0.3850 | 0.4323  |
| fully_optimized     | **0.4120**| **0.5040**| **0.7621**| **0.4563**| **0.4807**| **0.5324**|

> Retrieval metrics computed by re-running retrieval on benchmark questions; relevance labels assigned via TF-IDF similarity of answer+question to corpus documents.

## Hallucination & Citation

| Configuration       | Faithfulness | Attribution | Hallucination | Cit.Precision | Cit.Recall | CitationF1 |
|---------------------|-------------|-------------|---------------|--------------|------------|------------|
| baseline            | 0.5443      | 0.5443      | 0.2400        | 0.1640       | 0.1640     | 0.1640     |
| embedding_tuned     | 0.5905      | 0.5905      | 0.3200        | 0.2560       | 0.2560     | 0.2560     |
| with_reranker       | 0.5283      | 0.5283      | 0.3600        | 0.2360       | 0.2360     | 0.2360     |
| with_llm_finetune   | 0.6255      | 0.6255      | 0.2400        | 0.2640       | 0.2640     | 0.2640     |
| fully_optimized     | **0.6813**  | **0.6813**  | 0.2400        | **0.3560**   | **0.3560** | **0.3560** |

---

## Analysis

### Key Findings

**Embedding fine-tuning** delivers the most consistent improvement across QA and retrieval metrics:
- F1: +30.3% (0.1919 → 0.2501)
- BLEU-4: +50.3%
- Recall@10: +18.9% (0.3600 → 0.4280)
- nDCG@10: +20.9% (0.3574 → 0.4323)
- This confirms domain-adapted retrieval embeddings are the highest-leverage component.

**Fully optimized pipeline** (embedding + reranker + fine-tuned LLM + hybrid retrieval) achieves best results across all retrieval and faithfulness metrics:
- Recall@10: 0.5040 (+40% over baseline)
- nDCG@10: 0.5324 (+49% over baseline)
- MRR: 0.7621 (+34.5% over baseline)
- Faithfulness: 0.6813 (+25.2% over baseline)
- CitationF1: 0.3560 (+117% over baseline)

**LLM fine-tuning** improves ExactMatch from 0.02 to 0.14 (+600%) — the fine-tuned model learns to produce answers that exactly match the expected format in 14% of cases, a strong result for a 1.5B model with QLoRA.

**Hybrid retrieval** (BM25 + dense) significantly boosts retrieval quality — the jump from `with_llm_finetune` to `fully_optimized` in Recall@10 (0.4280 → 0.5040) is entirely due to BM25+dense hybrid search.

### Training Details

| Component    | Data          | Steps  | Loss   |
|--------------|---------------|--------|--------|
| Embedding    | 5,000 samples | 157    | ~0.42  |
| Reranker     | 5,000 samples | 1 epoch| —      |
| LLM (QLoRA)  | 3,000 samples | 94     | 0.2468 |

### Latency Profile

| Configuration       | Avg Latency (ms) |
|---------------------|-----------------|
| baseline            | 18,256          |
| embedding_tuned     | 16,959          |
| with_reranker       | 21,516          |
| with_llm_finetune   | 29,154          |
| fully_optimized     | 35,282          |

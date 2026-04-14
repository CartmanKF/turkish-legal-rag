# Turkish Legal RAG — CENG493 Term Project

An optimized Retrieval-Augmented Generation pipeline for Turkish legal question answering.

## Architecture

```
Question → Hybrid Retriever (BM25 + Dense) → Reranker → LLM → Grounded Answer
```

Five ablation configurations are evaluated:

| Config | Components |
|--------|-----------|
| 1 | Baseline RAG |
| 2 | + Embedding fine-tuning |
| 3 | + Cross-encoder reranker |
| 4 | + LLM fine-tuning (QLoRA) |
| 5 | Fully optimized |

## Setup

```bash
pip install -r requirements.txt
```

Download NLTK data:
```python
import nltk
nltk.download('punkt')
nltk.download('stopwords')
```

## Data Preparation

```bash
python scripts/prepare_data.py --output_dir data/processed
```

This downloads and preprocesses:
- [Turkish Law Dataset for LLM Finetuning](https://www.kaggle.com/datasets/batuhankalem/turkish-law-dataset-for-llm-finetuning)
- [Turkish Law Chatbot](https://huggingface.co/datasets/Renicames/turkish-law-chatbot)

## Training

```bash
# 1. Fine-tune embedding model
python scripts/train_embedding.py --config config/config.yaml

# 2. Fine-tune cross-encoder reranker
python scripts/train_reranker.py --config config/config.yaml

# 3. Fine-tune LLM with QLoRA
python scripts/finetune_llm.py --config config/config.yaml
```

## Ablation Study

```bash
python scripts/run_ablation.py --config config/config.yaml --output_dir outputs/results
```

## Evaluation Metrics

**Retrieval:** Recall@5, Recall@10, MRR, nDCG  
**QA:** Exact Match, F1, BLEU, ROUGE, Faithfulness, Citation Accuracy  
**Hallucination:** Token-level attribution analysis

## Project Structure

```
├── config/             hyperparameter configs
├── src/
│   ├── data/           dataset loading and preprocessing
│   ├── retrieval/      BM25, dense, and hybrid retrieval
│   ├── embedding/      embedding model fine-tuning
│   ├── reranker/       cross-encoder fine-tuning
│   ├── llm/            QLoRA fine-tuning and inference
│   ├── rag/            end-to-end RAG pipeline
│   └── evaluation/     all evaluation metrics
├── scripts/            training and evaluation entry points
├── experiments/        ablation study runner
├── data/               raw and processed datasets
└── outputs/            model checkpoints and results
```

## GPU Requirements

Recommended: ≥16 GB VRAM for QLoRA fine-tuning (A100/V100/RTX 3090+).  
Embedding and reranker training run on ≥8 GB VRAM.

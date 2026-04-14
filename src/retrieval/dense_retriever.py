import logging
import os
from pathlib import Path
from typing import List, Dict, Optional

import faiss
import numpy as np
import torch
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

logger = logging.getLogger(__name__)


class DenseRetriever:
    def __init__(
        self,
        model_name: str,
        device: str = 'cuda',
        batch_size: int = 256,
        use_gpu_index: bool = False
    ):
        self.model_name = model_name
        self.device = device
        self.batch_size = batch_size
        self.use_gpu_index = use_gpu_index and faiss.get_num_gpus() > 0
        self.encoder = SentenceTransformer(model_name, device=device)
        self.index = None
        self.corpus_docs = []
        self.dim = self.encoder.get_sentence_embedding_dimension()

    def _build_faiss_index(self, embeddings: np.ndarray) -> faiss.Index:
        index = faiss.IndexFlatIP(self.dim)
        if self.use_gpu_index:
            res = faiss.StandardGpuResources()
            index = faiss.index_cpu_to_gpu(res, 0, index)
        index.add(embeddings)
        return index

    def encode(self, texts: List[str], show_progress: bool = True) -> np.ndarray:
        return self.encoder.encode(
            texts,
            batch_size=self.batch_size,
            show_progress_bar=show_progress,
            normalize_embeddings=True,
            convert_to_numpy=True
        )

    def build_index(self, corpus: List[Dict]):
        logger.info(f"Encoding {len(corpus)} documents with {self.model_name}")
        self.corpus_docs = corpus
        texts = [doc['text'] for doc in corpus]
        embeddings = self.encode(texts)
        self.index = self._build_faiss_index(embeddings.astype(np.float32))
        logger.info(f"FAISS index built with {self.index.ntotal} vectors (dim={self.dim})")

    def retrieve(self, query: str, top_k: int = 10) -> List[Dict]:
        if self.index is None:
            raise RuntimeError("Index not built. Call build_index() first.")
        q_emb = self.encode([query], show_progress=False).astype(np.float32)
        scores, indices = self.index.search(q_emb, top_k)
        results = []
        for rank, (score, idx) in enumerate(zip(scores[0], indices[0])):
            if idx < 0:
                continue
            doc = self.corpus_docs[idx].copy()
            doc['score'] = float(score)
            doc['rank'] = rank + 1
            results.append(doc)
        return results

    def batch_retrieve(self, queries: List[str], top_k: int = 10) -> List[List[Dict]]:
        logger.info(f"Dense batch retrieve for {len(queries)} queries")
        q_embs = self.encode(queries).astype(np.float32)
        scores, indices = self.index.search(q_embs, top_k)
        all_results = []
        for i in range(len(queries)):
            results = []
            for rank, (score, idx) in enumerate(zip(scores[i], indices[i])):
                if idx < 0:
                    continue
                doc = self.corpus_docs[idx].copy()
                doc['score'] = float(score)
                doc['rank'] = rank + 1
                results.append(doc)
            all_results.append(results)
        return all_results

    def save(self, index_dir: str):
        Path(index_dir).mkdir(parents=True, exist_ok=True)
        cpu_index = faiss.index_gpu_to_cpu(self.index) if self.use_gpu_index else self.index
        faiss.write_index(cpu_index, os.path.join(index_dir, 'faiss.index'))
        np.save(os.path.join(index_dir, 'corpus_docs.npy'),
                np.array(self.corpus_docs, dtype=object), allow_pickle=True)
        with open(os.path.join(index_dir, 'model_name.txt'), 'w') as f:
            f.write(self.model_name)
        logger.info(f"Dense index saved to {index_dir}")

    @classmethod
    def load(cls, index_dir: str, device: str = 'cuda', use_gpu_index: bool = False) -> 'DenseRetriever':
        with open(os.path.join(index_dir, 'model_name.txt')) as f:
            model_name = f.read().strip()
        retriever = cls(model_name, device=device, use_gpu_index=use_gpu_index)
        retriever.index = faiss.read_index(os.path.join(index_dir, 'faiss.index'))
        retriever.corpus_docs = np.load(
            os.path.join(index_dir, 'corpus_docs.npy'), allow_pickle=True
        ).tolist()
        if use_gpu_index and faiss.get_num_gpus() > 0:
            res = faiss.StandardGpuResources()
            retriever.index = faiss.index_cpu_to_gpu(res, 0, retriever.index)
        logger.info(f"Dense index loaded from {index_dir} ({retriever.index.ntotal} vectors)")
        return retriever

import logging
import pickle
import re
import string
from pathlib import Path
from typing import List, Dict, Optional

import nltk
from rank_bm25 import BM25Okapi
from tqdm import tqdm

logger = logging.getLogger(__name__)

TURKISH_STOPWORDS = {
    've', 'ile', 'bir', 'bu', 'da', 'de', 'ki', 'mi', 'mu', 'mü', 'mı',
    'ne', 'ya', 'ama', 'fakat', 'lakin', 'ancak', 'hem', 'veya', 'yahut',
    'ya', 'için', 'gibi', 'kadar', 'göre', 'daha', 'en', 'çok', 'az',
    'her', 'hiç', 'bütün', 'tüm', 'bazı', 'birçok', 'diğer', 'aynı',
    'şu', 'o', 'ben', 'sen', 'biz', 'siz', 'onlar', 'bunlar', 'şunlar',
    'olan', 'olarak', 'olup', 'olduğu', 'olan', 'ise', 'iken', 'iken',
    'değil', 'var', 'yok', 'olan', 'olması', 'edilmesi', 'yapılması',
}


def tokenize_turkish(text: str) -> List[str]:
    text = text.lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    tokens = text.split()
    tokens = [t for t in tokens if t not in TURKISH_STOPWORDS and len(t) > 1]
    return tokens


class BM25Retriever:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.bm25 = None
        self.corpus_docs = []

    def build_index(self, corpus: List[Dict]):
        logger.info(f"Building BM25 index over {len(corpus)} documents")
        self.corpus_docs = corpus
        tokenized = [tokenize_turkish(doc['text']) for doc in tqdm(corpus, desc="Tokenizing")]
        self.bm25 = BM25Okapi(tokenized, k1=self.k1, b=self.b)
        logger.info("BM25 index built")

    def retrieve(self, query: str, top_k: int = 10) -> List[Dict]:
        if self.bm25 is None:
            raise RuntimeError("Index not built. Call build_index() first.")
        tokens = tokenize_turkish(query)
        scores = self.bm25.get_scores(tokens)

        top_indices = scores.argsort()[::-1][:top_k]
        results = []
        for idx in top_indices:
            doc = self.corpus_docs[idx].copy()
            doc['score'] = float(scores[idx])
            doc['rank'] = len(results) + 1
            results.append(doc)
        return results

    def batch_retrieve(self, queries: List[str], top_k: int = 10) -> List[List[Dict]]:
        return [self.retrieve(q, top_k) for q in tqdm(queries, desc="BM25 batch retrieve")]

    def save(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump({'bm25': self.bm25, 'corpus_docs': self.corpus_docs}, f)
        logger.info(f"BM25 index saved to {path}")

    @classmethod
    def load(cls, path: str) -> 'BM25Retriever':
        with open(path, 'rb') as f:
            data = pickle.load(f)
        retriever = cls()
        retriever.bm25 = data['bm25']
        retriever.corpus_docs = data['corpus_docs']
        logger.info(f"BM25 index loaded from {path}")
        return retriever

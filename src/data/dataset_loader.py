import os
import json
import re
import logging
from pathlib import Path
from typing import List, Dict, Optional, Tuple

import jsonlines
import pandas as pd
from datasets import load_dataset
from tqdm import tqdm

logger = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'[^\w\s.,;:?!()\-\"\'\u00C0-\u024F\u0100-\u017E\u011E\u011F\u0130\u0131\u015E\u015F\u00D6\u00F6\u00DC\u00FC\u00C7\u00E7]', '', text)
    return text


def chunk_document(text: str, max_tokens: int = 512, overlap: int = 64) -> List[str]:
    tokens = text.split()
    if len(tokens) <= max_tokens:
        return [text]
    chunks = []
    start = 0
    while start < len(tokens):
        end = min(start + max_tokens, len(tokens))
        chunk = ' '.join(tokens[start:end])
        chunks.append(chunk)
        start += max_tokens - overlap
    return chunks


class TurkishLegalDatasetLoader:
    def __init__(self, config: Dict):
        self.config = config
        self.raw_dir = Path(config['data']['raw_dir'])
        self.processed_dir = Path(config['data']['processed_dir'])
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.max_doc_length = config['data']['max_doc_length']
        self.min_doc_length = config['data']['min_doc_length']

    def load_hf_dataset(self) -> List[Dict]:
        logger.info("Loading Renicames/turkish-law-chatbot from HuggingFace")
        ds = load_dataset("Renicames/turkish-law-chatbot", split="train")
        records = []
        for item in tqdm(ds, desc="Processing HF dataset"):
            instruction = (
                item.get('instruction') or item.get('question') or
                item.get('Soru') or item.get('soru') or ''
            )
            response = (
                item.get('response') or item.get('answer') or
                item.get('output') or item.get('Cevap') or
                item.get('cevap') or ''
            )
            context = item.get('context') or item.get('input') or item.get('baglam') or ''
            if not instruction or not response:
                continue
            records.append({
                'question': clean_text(instruction),
                'answer': clean_text(response),
                'context': clean_text(context),
                'source': 'turkish-law-chatbot'
            })
        logger.info(f"Loaded {len(records)} records from HuggingFace")
        return records

    def load_kaggle_dataset(self, kaggle_path: Optional[str] = None) -> List[Dict]:
        records = []
        search_dirs = [self.raw_dir] if kaggle_path is None else [Path(kaggle_path)]
        for d in search_dirs:
            for fpath in d.rglob('*.csv'):
                try:
                    df = pd.read_csv(fpath, encoding='utf-8-sig')
                    df.columns = [c.strip().lower() for c in df.columns]
                    col_map = {}
                    for col in df.columns:
                        base = col.replace(' ', '').replace('ü', 'u').replace('ö', 'o').replace('ı', 'i').replace('ç', 'c').replace('ş', 's').replace('ğ', 'g')
                        col_map[base] = col
                    q_col = col_map.get('soru') or col_map.get('question') or col_map.get('instruction')
                    a_col = col_map.get('cevap') or col_map.get('answer') or col_map.get('output')
                    c_col = col_map.get('context') or col_map.get('baglam') or col_map.get('input')
                    if q_col is None or a_col is None:
                        logger.warning(f"Could not map columns in {fpath}: {df.columns.tolist()}")
                        continue
                    for _, row in tqdm(df.iterrows(), total=len(df), desc=f"Processing {fpath.name}"):
                        q = str(row[q_col]) if pd.notna(row[q_col]) else ''
                        a = str(row[a_col]) if pd.notna(row[a_col]) else ''
                        c = str(row[c_col]) if c_col and pd.notna(row.get(c_col, '')) else ''
                        if q and a and q != 'nan' and a != 'nan':
                            records.append({
                                'question': clean_text(q),
                                'answer': clean_text(a),
                                'context': clean_text(c),
                                'source': 'kaggle-turkish-law'
                            })
                    logger.info(f"Loaded {len(records)} records from {fpath.name}")
                except Exception as e:
                    logger.warning(f"Skipping {fpath}: {e}")
            for fpath in d.rglob('*.json'):
                try:
                    with open(fpath, encoding='utf-8') as f:
                        data = json.load(f)
                    if isinstance(data, list):
                        for item in data:
                            q = item.get('instruction', item.get('question', item.get('soru', '')))
                            a = item.get('output', item.get('answer', item.get('cevap', '')))
                            c = item.get('input', item.get('context', item.get('baglam', '')))
                            if q and a:
                                records.append({
                                    'question': clean_text(q),
                                    'answer': clean_text(a),
                                    'context': clean_text(c),
                                    'source': 'kaggle-turkish-law'
                                })
                except Exception as e:
                    logger.warning(f"Skipping {fpath}: {e}")
            for fpath in d.rglob('*.jsonl'):
                try:
                    with jsonlines.open(fpath) as reader:
                        for item in reader:
                            q = item.get('instruction', item.get('question', ''))
                            a = item.get('output', item.get('answer', ''))
                            c = item.get('input', item.get('context', ''))
                            if q and a:
                                records.append({
                                    'question': clean_text(q),
                                    'answer': clean_text(a),
                                    'context': clean_text(c),
                                    'source': 'kaggle-turkish-law'
                                })
                except Exception as e:
                    logger.warning(f"Skipping {fpath}: {e}")
        logger.info(f"Loaded {len(records)} records from Kaggle dataset")
        return records

    def build_corpus(self, records: List[Dict]) -> List[Dict]:
        corpus = []
        doc_id = 0
        seen = set()
        for rec in records:
            for field in ['context', 'answer']:
                text = rec.get(field, '')
                if len(text.split()) < self.min_doc_length:
                    continue
                chunks = chunk_document(text, self.max_doc_length)
                for chunk in chunks:
                    key = chunk[:128]
                    if key in seen:
                        continue
                    seen.add(key)
                    corpus.append({
                        'doc_id': f"doc_{doc_id:06d}",
                        'text': chunk,
                        'source': rec['source']
                    })
                    doc_id += 1
        logger.info(f"Built corpus with {len(corpus)} documents")
        return corpus

    def split_dataset(self, records: List[Dict], val_ratio: float = 0.1) -> Tuple[List[Dict], List[Dict]]:
        import random
        random.seed(42)
        shuffled = records.copy()
        random.shuffle(shuffled)
        split_idx = int(len(shuffled) * (1 - val_ratio))
        return shuffled[:split_idx], shuffled[split_idx:]

    def save_jsonl(self, data: List[Dict], path: str):
        with jsonlines.open(path, mode='w') as writer:
            writer.write_all(data)
        logger.info(f"Saved {len(data)} records to {path}")

    def load_jsonl(self, path: str) -> List[Dict]:
        with jsonlines.open(path) as reader:
            return list(reader)

    def run(self) -> Dict[str, int]:
        all_records = []
        try:
            hf_records = self.load_hf_dataset()
            all_records.extend(hf_records)
        except Exception as e:
            logger.error(f"HuggingFace load failed: {e}")

        kaggle_records = self.load_kaggle_dataset()
        all_records.extend(kaggle_records)

        if not all_records:
            raise RuntimeError("No data loaded. Check dataset sources.")

        logger.info(f"Total records before dedup: {len(all_records)}")
        seen_q = set()
        deduped = []
        for r in all_records:
            k = r['question'][:100]
            if k not in seen_q:
                seen_q.add(k)
                deduped.append(r)
        logger.info(f"After dedup: {len(deduped)} records")

        corpus = self.build_corpus(deduped)
        train, val = self.split_dataset(deduped)

        self.save_jsonl(corpus, self.config['data']['corpus_file'])
        self.save_jsonl(train, self.config['data']['train_file'])
        self.save_jsonl(val, self.config['data']['val_file'])

        return {
            'total': len(deduped),
            'train': len(train),
            'val': len(val),
            'corpus': len(corpus)
        }

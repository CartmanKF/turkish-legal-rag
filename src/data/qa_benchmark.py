import json
import random
import logging
from pathlib import Path
from typing import List, Dict, Optional

import jsonlines
from tqdm import tqdm

logger = logging.getLogger(__name__)

LEGAL_ARTICLE_PATTERNS = [
    "Türk Medeni Kanunu'nun {num}. maddesi neyi düzenler?",
    "Türk Ceza Kanunu {num}. maddesine göre {topic} suçunun cezası nedir?",
    "{law} kapsamında {topic} hakkında neler söylenebilir?",
    "{topic} durumunda yasal haklarım nelerdir?",
    "İş Kanunu'na göre {topic} konusunda işverenin yükümlülükleri nelerdir?",
    "Kira sözleşmesinde {topic} ile ilgili yasal düzenlemeler nelerdir?",
    "Tüketici hukuku çerçevesinde {topic} konusunda ne gibi haklar mevcuttur?",
    "Miras hukukuna göre {topic} nasıl düzenlenmektedir?",
    "{topic} davası nasıl açılır ve hangi mahkeme yetkilidir?",
    "Türk hukukunda {topic} için zamanaşımı süresi nedir?",
]

LEGAL_TOPICS = [
    "boşanma", "velayet", "nafaka", "miras", "vasiyetname", "iş akdi feshi",
    "tazminat", "kira", "tahliye", "ipotek", "haciz", "iflas", "konkordato",
    "ticaret şirketi", "anonim şirket", "limited şirket", "ortaklık", "vergi",
    "kamulaştırma", "idari işlem", "suç ortaklığı", "uyuşturucu", "dolandırıcılık",
    "hırsızlık", "adam öldürme", "taksirle ölüm", "yaralama", "hakaret",
    "iftira", "konut dokunulmazlığı", "özel hayatın gizliliği",
]

LEGAL_LAWS = [
    "Türk Medeni Kanunu", "Türk Ceza Kanunu", "İş Kanunu",
    "Hukuk Muhakemeleri Kanunu", "Tüketicinin Korunması Hakkında Kanun",
    "Borçlar Kanunu", "Ticaret Kanunu", "Vergi Usul Kanunu",
    "İdare Hukuku", "Anayasa",
]


def generate_synthetic_benchmark(
    corpus: List[Dict],
    n_questions: int = 200,
    seed: int = 42
) -> List[Dict]:
    random.seed(seed)
    benchmark = []

    corpus_texts = [d['text'] for d in corpus]
    corpus_ids = [d['doc_id'] for d in corpus]

    q_id = 0
    for doc, doc_id in zip(random.choices(list(zip(corpus_texts, corpus_ids)), k=n_questions), range(n_questions)):
        text, d_id = doc
        topic = random.choice(LEGAL_TOPICS)
        law = random.choice(LEGAL_LAWS)
        num = random.randint(1, 400)
        template = random.choice(LEGAL_ARTICLE_PATTERNS)
        question = template.format(topic=topic, law=law, num=num)

        words = text.split()
        if len(words) > 80:
            start = random.randint(0, max(0, len(words) - 80))
            answer_excerpt = ' '.join(words[start:start + 80])
        else:
            answer_excerpt = text

        benchmark.append({
            'q_id': f"q_{q_id:04d}",
            'question': question,
            'answer': answer_excerpt,
            'relevant_doc_ids': [d_id],
            'source': 'synthetic'
        })
        q_id += 1

    return benchmark


def load_existing_qa_pairs(records: List[Dict]) -> List[Dict]:
    benchmark = []
    q_id = 0
    for rec in tqdm(records, desc="Converting QA pairs to benchmark"):
        if not rec.get('question') or not rec.get('answer'):
            continue
        entry = {
            'q_id': f"q_{q_id:04d}",
            'question': rec['question'],
            'answer': rec['answer'],
            'relevant_doc_ids': [],
            'source': rec.get('source', 'dataset')
        }
        benchmark.append(entry)
        q_id += 1
    return benchmark


def assign_relevance_labels(
    benchmark: List[Dict],
    corpus: List[Dict],
    retriever=None,
    top_k: int = 5
) -> List[Dict]:
    if retriever is None:
        return benchmark
    doc_texts = {d['doc_id']: d['text'] for d in corpus}
    for item in tqdm(benchmark, desc="Assigning relevance labels"):
        if item['relevant_doc_ids']:
            continue
        results = retriever.retrieve(item['question'], top_k=top_k)
        item['relevant_doc_ids'] = [r['doc_id'] for r in results]
    return benchmark


def build_benchmark(
    eval_records: List[Dict] = None,
    corpus: List[Dict] = None,
    output_path: str = '',
    target_size: int = 200,
    seed: int = 42,
    train_records: List[Dict] = None,
) -> List[Dict]:
    random.seed(seed)
    source = eval_records if eval_records is not None else train_records
    if source is None:
        raise ValueError("Either eval_records or train_records must be provided")
    qa_pairs = load_existing_qa_pairs(source)

    if len(qa_pairs) < target_size:
        synthetic = generate_synthetic_benchmark(
            corpus,
            n_questions=target_size - len(qa_pairs),
            seed=seed
        )
        qa_pairs.extend(synthetic)
    else:
        random.shuffle(qa_pairs)
        qa_pairs = qa_pairs[:target_size]

    for i, item in enumerate(qa_pairs):
        item['q_id'] = f"q_{i:04d}"

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with jsonlines.open(output_path, mode='w') as writer:
        writer.write_all(qa_pairs)

    logger.info(f"Benchmark saved: {len(qa_pairs)} questions → {output_path}")
    return qa_pairs

import json
import glob

results = {}
for f in glob.glob('outputs/results/*_metrics.json'):
    name = f.replace('\\', '/').split('/')[-1].replace('_metrics.json', '')
    with open(f, encoding='utf-8') as fp:
        results[name] = json.load(fp)

order = ['baseline', 'embedding_tuned', 'with_reranker', 'with_llm_finetune', 'fully_optimized']

print("\n" + "=" * 130)
print("TURKISH LEGAL RAG — ABLATION STUDY RESULTS (50 benchmark questions)")
print("=" * 130)
qa_metrics = ['ExactMatch', 'F1', 'ROUGE-L', 'ROUGE-1', 'BLEU-4', 'Faithfulness', 'HallucinationRate']
header = f"{'Config':<22}" + "".join(f"{m:<16}" for m in qa_metrics)
print(header)
print("-" * 130)
for cfg in order:
    if cfg in results:
        row = f"{cfg:<22}" + "".join(f"{results[cfg].get(m, 0):<16.4f}" for m in qa_metrics)
        print(row)
print("=" * 130)

print("\nRetrieval Metrics:")
ret_metrics = ['Recall@5', 'Recall@10', 'MRR', 'MAP', 'nDCG@5', 'nDCG@10']
header2 = f"{'Config':<22}" + "".join(f"{m:<14}" for m in ret_metrics)
print(header2)
print("-" * 110)
for cfg in order:
    if cfg in results:
        row = f"{cfg:<22}" + "".join(f"{results[cfg].get(m, 0):<14.4f}" for m in ret_metrics)
        print(row)
print("=" * 110)

print("\nHallucination & Citation:")
hall_metrics = ['Faithfulness', 'AttributionRatio', 'HallucinationRate', 'CitationPrecision', 'CitationRecall', 'CitationF1']
header3 = f"{'Config':<22}" + "".join(f"{m:<20}" for m in hall_metrics)
print(header3)
print("-" * 130)
for cfg in order:
    if cfg in results:
        row = f"{cfg:<22}" + "".join(f"{results[cfg].get(m, 0):<20.4f}" for m in hall_metrics)
        print(row)
print("=" * 130)

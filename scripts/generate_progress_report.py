from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

OUTPUT_PATH = "outputs/progress_report.pdf"
FONT_DIR = "C:/Windows/Fonts/"

pdfmetrics.registerFont(TTFont('Arial', FONT_DIR + 'arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Bold', FONT_DIR + 'arialbd.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Italic', FONT_DIR + 'ariali.ttf'))
pdfmetrics.registerFont(TTFont('Arial-BoldItalic', FONT_DIR + 'arialbi.ttf'))
pdfmetrics.registerFontFamily('Arial', normal='Arial', bold='Arial-Bold',
                               italic='Arial-Italic', boldItalic='Arial-BoldItalic')

PAGE_W = A4[0] - 4.4 * cm


def styles():
    return {
        'title':    ParagraphStyle('title',    fontName='Arial-Bold',   fontSize=18, spaceAfter=6,  textColor=colors.HexColor('#1a237e'), alignment=TA_CENTER),
        'subtitle': ParagraphStyle('subtitle', fontName='Arial',        fontSize=11, spaceAfter=8,  textColor=colors.HexColor('#455a64'), alignment=TA_CENTER),
        'authors':  ParagraphStyle('authors',  fontName='Arial-Bold',   fontSize=11, spaceAfter=4,  alignment=TA_CENTER),
        'h1':       ParagraphStyle('h1',       fontName='Arial-Bold',   fontSize=13, spaceBefore=14,spaceAfter=5, textColor=colors.HexColor('#1a237e')),
        'h2':       ParagraphStyle('h2',       fontName='Arial-Bold',   fontSize=11, spaceBefore=9, spaceAfter=4, textColor=colors.HexColor('#283593')),
        'body':     ParagraphStyle('body',     fontName='Arial',        fontSize=9.5,leading=14,    spaceAfter=5, alignment=TA_JUSTIFY),
        'bullet':   ParagraphStyle('bullet',   fontName='Arial',        fontSize=9.5,leading=14,    spaceAfter=3, leftIndent=14),
        'caption':  ParagraphStyle('caption',  fontName='Arial-Italic', fontSize=8.5,spaceAfter=6,  textColor=colors.grey, alignment=TA_CENTER),
        'code':     ParagraphStyle('code',     fontName='Arial',        fontSize=8,  leading=11,    spaceAfter=5, leftIndent=10, backColor=colors.HexColor('#f5f5f5')),
    }


def hr(color='#bdbdbd', space=6):
    return HRFlowable(width='100%', thickness=0.7, color=colors.HexColor(color), spaceAfter=space)


def make_table(data, widths, header=True):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    cmds = [
        ('FONTNAME',      (0, 0), (-1, -1), 'Arial'),
        ('FONTSIZE',      (0, 0), (-1, -1), 8.5),
        ('LEADING',       (0, 0), (-1, -1), 12),
        ('ROWBACKGROUNDS',(0, 1), (-1, -1), [colors.white, colors.HexColor('#f3f4f6')]),
        ('GRID',          (0, 0), (-1, -1), 0.35, colors.HexColor('#cccccc')),
        ('VALIGN',        (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING',    (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING',   (0, 0), (-1, -1), 6),
        ('RIGHTPADDING',  (0, 0), (-1, -1), 6),
        ('WORDWRAP',      (0, 0), (-1, -1), True),
    ]
    if header:
        cmds += [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
            ('TEXTCOLOR',  (0, 0), (-1, 0), colors.white),
            ('FONTNAME',   (0, 0), (-1, 0), 'Arial-Bold'),
        ]
    t.setStyle(TableStyle(cmds))
    return t


def P(text, s):
    return Paragraph(text, s)


def block(*items):
    return KeepTogether(list(items))


def main():
    Path("outputs").mkdir(exist_ok=True)
    S = styles()
    doc = SimpleDocTemplate(
        OUTPUT_PATH, pagesize=A4,
        leftMargin=2.2*cm, rightMargin=2.2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    story = []

    story.append(Spacer(1, 1*cm))
    story.append(P("CENG493 — Term Project Progress Report", S['subtitle']))
    story.append(P("Turkish Legal Question Answering<br/> with an Optimized RAG Pipeline", S['title']))
    story.append(Spacer(1, 0.4*cm))
    story.append(hr('#1a237e', 10))
    story.append(P("Kutalmis Alp Fidan &nbsp;&nbsp;|&nbsp;&nbsp; 202211401", S['authors']))
    story.append(P("Hasan Durmusoglu &nbsp;&nbsp;|&nbsp;&nbsp; 202111052", S['authors']))
    story.append(hr('#1a237e', 10))
    story.append(Spacer(1, 0.4*cm))
    story.append(make_table([
        ["Course",  "CENG493"],
        ["Project", "Improving Turkish Legal QA with an Optimized RAG Pipeline"],
        ["Model",   "Qwen/Qwen2.5-1.5B-Instruct (QLoRA 4-bit)"],
        ["Date",    "April 2026"],
    ], [3.2*cm, 12.8*cm], header=False))
    story.append(Spacer(1, 0.6*cm))

    # --- Section 1 ---
    story.append(block(
        P("1. LLM Selection: Names, Versions and Rationale", S['h1']),
        hr(),
        P("Selected Model", S['h2']),
        P("We selected <b>Qwen/Qwen2.5-1.5B-Instruct</b> (Alibaba, October 2024) as the primary "
          "language model for fine-tuning and RAG-based answer generation.", S['body']),
    ))

    story.append(block(
        P("Selection Criteria", S['h2']),
        make_table([
            ["Criterion",         "Justification"],
            ["Size (1.5B params)","Fits within 8 GB VRAM with 4-bit quantization; enables QLoRA fine-tuning on consumer hardware"],
            ["Instruction-tuned", "Already aligned for instruction following; reduces SFT data requirements"],
            ["Multilingual",      "Qwen2.5 series trained on multilingual corpora including Turkish text"],
            ["License",           "Apache 2.0 — permits fine-tuning and commercial use"],
            ["Chat template",     "Built-in im_start/im_end template compatible with our retrieval-aware prompt design"],
        ], [4*cm, 12*cm]),
        Spacer(1, 0.3*cm),
    ))

    story.append(block(
        P("Considered Alternatives", S['h2']),
        make_table([
            ["Model",                  "Reason Not Selected"],
            ["Mistral-7B-Instruct",    "7B parameters exceed 8 GB VRAM limit; caused system crash during testing"],
            ["Llama-3.2-3B-Instruct",  "Weaker multilingual coverage for Turkish legal domain"],
            ["mT5-base",               "Encoder-decoder; not suitable for open-ended generative QA"],
            ["TurkishBERT",            "Encoder-only; no generation capability"],
        ], [5*cm, 11*cm]),
        Spacer(1, 0.5*cm),
    ))

    # --- Section 2 ---
    story.append(block(
        P("2. Fine-tuning Strategy", S['h1']),
        hr(),
        P("2.1 LLM Fine-tuning (QLoRA)", S['h2']),
        P("We apply <b>Quantized LoRA (QLoRA)</b> with 4-bit NF4 quantization via BitsAndBytes. "
          "This reduces VRAM footprint from ~3 GB (full BF16) to ~900 MB while preserving model quality. "
          "LoRA adapter weights are injected into all attention projection layers "
          "(q_proj, k_proj, v_proj, o_proj). A single epoch is used to prevent overfitting on "
          "domain-specific patterns. The lower eval loss (0.1216) compared to train loss (0.2468) "
          "suggests no overfitting, although this may also be influenced by regularization and "
          "dataset characteristics.", S['body']),
    ))

    story.append(make_table([
        ["Hyperparameter",       "Value",                    "Rationale"],
        ["Quantization",         "4-bit NF4 + double quant", "Minimizes VRAM; NF4 preserves distribution better than INT4"],
        ["LoRA rank (r)",        "8",                        "Sufficient capacity for domain adaptation without overfitting"],
        ["LoRA alpha",           "16",                       "Standard 2x scaling factor"],
        ["LoRA dropout",         "0.05",                     "Light regularization"],
        ["Target modules",       "q/k/v/o_proj",             "Full attention fine-tuning"],
        ["Learning rate",        "2e-4 (cosine)",            "Standard for LoRA fine-tuning"],
        ["Batch size",           "1  (grad_accum = 32)",     "Effective batch 32 within VRAM constraints"],
        ["Max sequence length",  "512 tokens",               "Covers most Turkish legal Q&A pairs"],
        ["Training samples",     "3,000",                    "Balanced speed vs. coverage"],
        ["Epochs",               "1",                        "Eval loss < train loss suggests no overfitting"],
        ["Optimizer",            "paged_adamw_8bit",         "Memory-efficient 8-bit Adam"],
        ["Train loss",           "0.2468",                   "Converged within single epoch"],
        ["Eval loss",            "0.1216",                   "Lower than train loss = no overfitting"],
    ], [4*cm, 3.5*cm, 8.5*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(block(
        P("Retrieval-Aware Prompt Format", S['h2']),
        P("We use Qwen2.5's native chat template. The system message instructs the model to answer "
          "only from retrieved legal documents. The user turn contains numbered context passages "
          "followed by the question:", S['body']),
        P("&lt;|im_start|&gt;system<br/>"
          "You are a Turkish legal expert assistant...<br/>"
          "&lt;|im_end|&gt;<br/>"
          "&lt;|im_start|&gt;user<br/>"
          "[1] &lt;context_1&gt;  ...  Soru: &lt;question&gt;<br/>"
          "&lt;|im_end|&gt;<br/>"
          "&lt;|im_start|&gt;assistant<br/>"
          "&lt;answer&gt;&lt;|im_end|&gt;", S['code']),
        Spacer(1, 0.2*cm),
    ))

    story.append(block(
        P("2.2 Embedding Model Fine-tuning", S['h2']),
        P("The base model <b>paraphrase-multilingual-mpnet-base-v2</b> is fine-tuned with "
          "<b>Multiple Negatives Ranking (MNR) loss</b> and hard negative mining. "
          "A custom PyTorch loop with AMP (BF16) is used for efficient GPU utilization. "
          "Hard negatives are mined from top-50 most similar documents, excluding items with "
          "cosine similarity above 0.95 (near-duplicates likely to be true positives). "
          "The effective hard negative range is approximately 0.3 - 0.94 similarity.", S['body']),
        make_table([
            ["Hyperparameter",          "Value"],
            ["Base model",              "paraphrase-multilingual-mpnet-base-v2"],
            ["Loss function",           "Multiple Negatives Ranking (MNR)"],
            ["Hard negatives / positive","5  (top-k mining, upper exclusion threshold 0.95)"],
            ["Training samples",        "5,000  (sampled from 23,347 train pairs)"],
            ["Batch size",              "32"],
            ["Max sequence length",     "128 tokens"],
            ["Learning rate",           "2e-5  (cosine schedule)"],
            ["Epochs",                  "1  (contrastive loss converges fast with hard negatives)"],
        ], [7*cm, 9*cm]),
        Spacer(1, 0.3*cm),
    ))

    story.append(block(
        P("2.3 Reranker Fine-tuning", S['h2']),
        P("The cross-encoder model <b>cross-encoder/ms-marco-MiniLM-L-6-v2</b> is fine-tuned "
          "with binary relevance labels derived from training triplets using BCE loss.", S['body']),
        make_table([
            ["Hyperparameter",      "Value"],
            ["Base model",          "cross-encoder/ms-marco-MiniLM-L-6-v2"],
            ["Training samples",    "5,000 triplets"],
            ["Max sequence length", "256 tokens"],
            ["Learning rate",       "2e-5"],
            ["Batch size",          "32"],
            ["Epochs",              "1"],
        ], [7*cm, 9*cm]),
        Spacer(1, 0.5*cm),
    ))

    # --- Section 3 ---
    story.append(block(
        P("3. Dataset Preparation", S['h1']),
        hr(),
        P("3.1 Data Sources", S['h2']),
        make_table([
            ["Source",                    "Records", "Content"],
            [Paragraph("Kaggle: batuhankalem /<br/>turkish-law-dataset-for-llm-finetuning", S['body']),
             "13,954",
             "Turkish legal Q&A pairs with source context (Constitution, Criminal Code, Civil Code, etc.)"],
            [Paragraph("HuggingFace: Renicames /<br/>turkish-law-chatbot", S['body']),
             "13,354",
             "Turkish legal chatbot Q&A pairs"],
            ["Combined (after dedup)",
             "25,942",
             "Merged training corpus"],
        ], [5.5*cm, 1.8*cm, 8.7*cm]),
        Spacer(1, 0.3*cm),
    ))

    story.append(P("3.2 Preprocessing Pipeline", S['h2']))
    for step in [
        "<b>Text cleaning:</b> Unicode normalization, whitespace collapsing, removal of non-Turkish special characters.",
        "<b>Deduplication:</b> Question prefix matching (first 100 chars); 1,366 duplicates removed.",
        "<b>Corpus construction:</b> Context and answer fields chunked into 512-token segments with 64-token overlap; "
        "minimum length 32 tokens — resulting in 10,226 corpus documents.",
        "<b>Train / Val split:</b> 90/10 random split (seed = 42): 23,347 train, 2,595 validation records.",
        "<b>Hard negative mining:</b> Entire corpus encoded with base embedding model; "
        "for each query, 5 negatives selected from top-50 similar documents (excluding items with similarity > 0.95).",
        "<b>QA Benchmark:</b> 200 questions sampled from the validation set; "
        "relevant_doc_ids assigned via TF-IDF character n-gram similarity.",
    ]:
        story.append(P(f"• {step}", S['bullet']))
    story.append(Spacer(1, 0.3*cm))

    story.append(block(
        P("3.3 Data Statistics", S['h2']),
        make_table([
            ["Metric",              "Value"],
            ["Total unique Q&A pairs",  "25,942"],
            ["Training set",            "23,347 records"],
            ["Validation set",          "2,595 records"],
            ["Corpus documents",        "10,226 chunks"],
            ["QA Benchmark size",       "200 questions (from validation set)"],
            ["Legal domains covered",   "Constitution, Criminal, Civil, Labor, Commercial Law"],
        ], [7*cm, 9*cm]),
        Spacer(1, 0.5*cm),
    ))

    # --- Section 4 ---
    story.append(block(
        P("4. Metric Definitions", S['h1']),
        hr(),
        P("<b>Faithfulness</b> is measured as token-level attribution ratio: the fraction of content "
          "words (excluding stopwords) in the generated answer that also appear in the retrieved context. "
          "Higher values indicate the answer is more grounded in evidence.", S['body']),
        P("<b>Citation F1</b> measures precision, recall, and F1 between the set of cited document IDs "
          "and the set of relevant document IDs (assigned via TF-IDF similarity). When the LLM does not "
          "produce explicit citations, the top-5 retrieved documents are used as proxy cited set.", S['body']),
        P("<b>Hallucination Rate</b> is the fraction of answers where Faithfulness falls below 0.4, "
          "indicating substantial unsupported content.", S['body']),
        Spacer(1, 0.3*cm),
    ))

    # --- Section 5 ---
    story.append(block(
        P("5. Tests Conducted", S['h1']),
        hr(),
        P("A full ablation study was conducted comparing five pipeline configurations. Retrieval "
          "metrics are measured <b>after reranking</b> for configs that include the cross-encoder, "
          "reflecting actual document selection quality at the point of LLM context assembly.", S['body']),
    ))

    story.append(block(
        P("QA Metrics", S['h2']),
        make_table([
            ["Configuration",      "EM",    "F1",   "ROUGE-L","BLEU-4","Faithfulness"],
            ["Baseline RAG",       "0.010","0.229","0.244","0.113","0.589"],
            ["+ Embedding Tuning", "0.015","0.224","0.234","0.118","0.631"],
            ["+ Reranker",         "0.000","0.088","0.115","0.038","0.597"],
            ["+ LLM Fine-tuning",  "0.020","0.094","0.125","0.046","0.660"],
            ["Fully Optimized",    "0.040","0.162","0.189","0.093","0.723"],
        ], [5*cm, 1.8*cm, 1.8*cm, 2.2*cm, 2*cm, 3.2*cm]),
        Spacer(1, 0.25*cm),
    ))

    story.append(block(
        P("Retrieval Metrics (after reranking where applicable)", S['h2']),
        make_table([
            ["Configuration",      "Recall@5","Recall@10","MRR",  "nDCG@5","nDCG@10"],
            ["Baseline RAG",       "0.263","0.358","0.560","0.305","0.357"],
            ["+ Embedding Tuning", "0.312","0.429","0.619","0.357","0.422"],
            ["+ Reranker",         "0.150","0.292","0.246","0.138","0.216"],
            ["+ LLM Fine-tuning",  "0.150","0.292","0.246","0.138","0.216"],
            ["Fully Optimized",    "0.164","0.319","0.261","0.150","0.233"],
        ], [5*cm, 2*cm, 2.2*cm, 2*cm, 2.2*cm, 2.6*cm]),
        Spacer(1, 0.25*cm),
    ))

    story.append(block(
        P("Hallucination and Citation Metrics", S['h2']),
        make_table([
            ["Configuration",      "Faithfulness","Hallucination","Citation F1"],
            ["Baseline RAG",       "0.589","0.250","0.180"],
            ["+ Embedding Tuning", "0.631","0.190","0.236"],
            ["+ Reranker",         "0.597","0.225","0.139"],
            ["+ LLM Fine-tuning",  "0.660","0.205","0.145"],
            ["Fully Optimized",    "0.723","0.165","0.146"],
        ], [5*cm, 3.2*cm, 3.8*cm, 4*cm]),
        Spacer(1, 0.3*cm),
    ))

    story.append(P("Key Findings", S['h2']))
    for obs in [
        "Embedding fine-tuning yields the largest retrieval gain: Recall@10 +19.8%, nDCG@10 +18.2%.",
        "The reranker is included to evaluate its impact within the ablation framework. "
        "It reduces retrieval-stage Recall (0.429 to 0.292) because the MS-MARCO-based model "
        "does not generalize well to Turkish legal text after only 5K training triplets. "
        "This suggests the reranker requires either more training data or a domain-adapted model.",
        "The drop in Citation F1 after reranking (0.236 to 0.139) is consistent with the "
        "retrieval degradation, as fewer relevant documents are passed to the generation stage.",
        "Retrieval metrics remain unchanged after LLM fine-tuning since the retrieval pipeline "
        "(embedding model + reranker) is fixed and independent of the generator model.",
        "Despite worse retrieval metrics, LLM fine-tuning compensates: Faithfulness improves from 0.597 to 0.660, "
        "EM recovers to 0.020, and hallucination drops from 0.225 to 0.205.",
        "The fully optimized pipeline achieves the best generation quality: Faithfulness 0.723, "
        "EM 0.040, Hallucination Rate 0.165.",
        "Hybrid retrieval (BM25 + dense) partially recovers retrieval quality after reranking: "
        "Recall@10 improves from 0.292 to 0.319.",
    ]:
        story.append(P(f"• {obs}", S['bullet']))
    story.append(Spacer(1, 0.3*cm))

    story.append(block(
        P("GPU Usage Report", S['h2']),
        make_table([
            ["Component",                  "VRAM",    "Time",    "Notes"],
            ["Embedding fine-tuning",       "~1.2 GB", "~18 min", "AMP BF16, batch=32"],
            ["Reranker fine-tuning",        "~0.8 GB", "~3 min",  "AMP BF16, batch=32"],
            ["LLM fine-tuning (QLoRA)",     "~3.5 GB", "~33 min", "4-bit NF4, LoRA r=8, 3,000 samples"],
            ["Ablation inference (200 q.)", "~2.0 GB", "~285 min","5 configs x 200 q; ~17s/q avg generation"],
        ], [4.5*cm, 2*cm, 2*cm, 7.5*cm]),
        Spacer(1, 0.3*cm),
    ))

    story.append(P("Remaining Test Plan", S['h2']))
    for i, p in enumerate([
        "Re-run ablation with benchmark sampled from validation set (code already updated).",
        "Train reranker with more data and epochs to address the retrieval degradation.",
        "Qualitative error review: manually inspect cases where Faithfulness < 0.3.",
        "Per-component latency profiling: retrieval vs. reranking vs. LLM generation.",
        "LoRA rank ablation: r = 4 vs. 8 vs. 16 capacity-performance trade-off.",
    ], 1):
        story.append(P(f"{i}. {p}", S['bullet']))

    story.append(Spacer(1, 0.5*cm))
    story.append(hr('#1a237e', 6))
    story.append(P(
        "Full source code, configuration files, and results are maintained at "
        "https://github.com/CartmanKF/turkish-legal-rag. "
        "All hyperparameters are centralized in config/config.yaml for reproducibility.",
        S['caption']))

    doc.build(story)
    print(f"Saved: {OUTPUT_PATH}")


if __name__ == '__main__':
    main()

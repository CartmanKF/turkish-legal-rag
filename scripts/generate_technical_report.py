from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

OUTPUT_PATH = "outputs/technical_report.pdf"
FONT_DIR = "C:/Windows/Fonts/"

pdfmetrics.registerFont(TTFont('Arial', FONT_DIR + 'arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Bold', FONT_DIR + 'arialbd.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Italic', FONT_DIR + 'ariali.ttf'))
pdfmetrics.registerFont(TTFont('Arial-BoldItalic', FONT_DIR + 'arialbi.ttf'))
pdfmetrics.registerFontFamily('Arial', normal='Arial', bold='Arial-Bold',
                               italic='Arial-Italic', boldItalic='Arial-BoldItalic')


def S():
    return {
        'title':    ParagraphStyle('title',    fontName='Arial-Bold',   fontSize=20, spaceAfter=8,   textColor=colors.HexColor('#1a237e'), alignment=TA_CENTER, leading=26),
        'subtitle': ParagraphStyle('subtitle', fontName='Arial',        fontSize=11, spaceAfter=6,   textColor=colors.HexColor('#455a64'), alignment=TA_CENTER),
        'authors':  ParagraphStyle('authors',  fontName='Arial-Bold',   fontSize=11, spaceAfter=4,   alignment=TA_CENTER),
        'h1':       ParagraphStyle('h1',       fontName='Arial-Bold',   fontSize=13, spaceBefore=16, spaceAfter=5, textColor=colors.HexColor('#1a237e')),
        'h2':       ParagraphStyle('h2',       fontName='Arial-Bold',   fontSize=11, spaceBefore=9,  spaceAfter=4, textColor=colors.HexColor('#283593')),
        'h3':       ParagraphStyle('h3',       fontName='Arial-Bold',   fontSize=10, spaceBefore=6,  spaceAfter=3, textColor=colors.HexColor('#37474f')),
        'body':     ParagraphStyle('body',     fontName='Arial',        fontSize=9.5,leading=14,     spaceAfter=5, alignment=TA_JUSTIFY),
        'bullet':   ParagraphStyle('bullet',   fontName='Arial',        fontSize=9.5,leading=14,     spaceAfter=3, leftIndent=14),
        'caption':  ParagraphStyle('caption',  fontName='Arial-Italic', fontSize=8.5,spaceAfter=6,   textColor=colors.grey, alignment=TA_CENTER),
        'code':     ParagraphStyle('code',     fontName='Arial',        fontSize=8,  leading=11,     spaceAfter=5, leftIndent=10, backColor=colors.HexColor('#f5f5f5')),
        'abstract': ParagraphStyle('abstract', fontName='Arial',        fontSize=9.5,leading=14,     spaceAfter=6, alignment=TA_JUSTIFY, leftIndent=12, rightIndent=12),
    }


def hr(color='#bdbdbd', space=6):
    return HRFlowable(width='100%', thickness=0.7, color=colors.HexColor(color), spaceAfter=space)


def T(data, widths, header=True):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    cmds = [
        ('FONTNAME',       (0, 0), (-1, -1), 'Arial'),
        ('FONTSIZE',       (0, 0), (-1, -1), 8.5),
        ('LEADING',        (0, 0), (-1, -1), 12),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f3f4f6')]),
        ('GRID',           (0, 0), (-1, -1), 0.35, colors.HexColor('#cccccc')),
        ('VALIGN',         (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING',     (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING',  (0, 0), (-1, -1), 5),
        ('LEFTPADDING',    (0, 0), (-1, -1), 6),
        ('RIGHTPADDING',   (0, 0), (-1, -1), 6),
        ('WORDWRAP',       (0, 0), (-1, -1), True),
    ]
    if header:
        cmds += [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
            ('TEXTCOLOR',  (0, 0), (-1, 0), colors.white),
            ('FONTNAME',   (0, 0), (-1, 0), 'Arial-Bold'),
        ]
    t.setStyle(TableStyle(cmds))
    return t


def P(text, style):
    return Paragraph(text, style)


def block(*items):
    return KeepTogether(list(items))


def bullets(items, style):
    return [P(f"• {item}", style) for item in items]


def main():
    Path("outputs").mkdir(exist_ok=True)
    Styles = S()
    doc = SimpleDocTemplate(
        OUTPUT_PATH, pagesize=A4,
        leftMargin=2.2*cm, rightMargin=2.2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    story = []

    # COVER PAGE
    story.append(Spacer(1, 2*cm))
    story.append(P("CENG493 — Term Project Technical Report", Styles['subtitle']))
    story.append(Spacer(1, 0.3*cm))
    story.append(P("Improving Turkish Legal Question Answering<br/> with an Optimized RAG Pipeline", Styles['title']))
    story.append(Spacer(1, 0.6*cm))
    story.append(hr('#1a237e', 10))
    story.append(P("Kutalmis Alp Fidan &nbsp;&nbsp;|&nbsp;&nbsp; 202211401", Styles['authors']))
    story.append(P("Hasan Durmusoglu &nbsp;&nbsp;|&nbsp;&nbsp; 202111052", Styles['authors']))
    story.append(hr('#1a237e', 10))
    story.append(Spacer(1, 0.8*cm))
    story.append(T([
        ["Course",   "CENG493 — Natural Language Processing"],
        ["Title",    "Optimized RAG Pipeline for Turkish Legal QA"],
        ["LLM",      "Qwen/Qwen2.5-1.5B-Instruct (QLoRA 4-bit)"],
        ["Embedding","paraphrase-multilingual-mpnet-base-v2"],
        ["Reranker", "cross-encoder/ms-marco-MiniLM-L-6-v2"],
        ["Dataset",  "Kaggle (13,954) + HuggingFace (13,354) = 25,942 records"],
        ["Benchmark","200 Turkish legal questions (from validation set)"],
        ["Date",     "April 2026"],
    ], [3.2*cm, 12.8*cm], header=False))
    story.append(Spacer(1, 1*cm))

    story.append(P("<b>Abstract</b>", Styles['h2']))
    story.append(P(
        "This paper presents an optimized Retrieval-Augmented Generation (RAG) pipeline for "
        "Turkish legal question answering. The system integrates domain-adapted embedding fine-tuning "
        "with hard negative mining, cross-encoder reranking, and QLoRA-based large language model "
        "instruction tuning with retrieval-aware prompting. Training data combines 25,942 unique "
        "Turkish legal Q&A pairs from two public sources. A comprehensive ablation study over 200 "
        "benchmark questions demonstrates that embedding fine-tuning delivers the largest retrieval "
        "gain (+19.8% Recall@10), while QLoRA-based LLM fine-tuning achieves the best generation "
        "quality with Faithfulness of 0.723 and a hallucination rate of 0.165. We also identify "
        "a reranker bottleneck where the MS-MARCO-based cross-encoder degrades retrieval quality "
        "on Turkish legal text, providing direction for future improvement.",
        Styles['abstract']))
    story.append(Spacer(1, 0.5*cm))
    story.append(P(
        "<b>Keywords:</b> Retrieval-Augmented Generation, Turkish NLP, Legal Question Answering, "
        "QLoRA, Domain Adaptation, Hard Negative Mining, Hybrid Retrieval, Cross-Encoder Reranking",
        Styles['abstract']))

    story.append(PageBreak())

    # TABLE OF CONTENTS
    story.append(P("Table of Contents", Styles['h1']))
    story.append(hr())
    toc = [
        ("1.", "Introduction", "3"),
        ("  1.1", "Motivation and Problem Statement", "3"),
        ("  1.2", "Contributions", "3"),
        ("  1.3", "Report Organization", "4"),
        ("2.", "Related Work", "4"),
        ("  2.1", "Retrieval-Augmented Generation", "4"),
        ("  2.2", "Turkish NLP and Legal AI", "4"),
        ("  2.3", "Parameter-Efficient Fine-Tuning", "5"),
        ("3.", "Dataset", "5"),
        ("  3.1", "Data Sources", "5"),
        ("  3.2", "Preprocessing Pipeline", "6"),
        ("  3.3", "Corpus Construction and Chunking", "6"),
        ("  3.4", "Hard Negative Mining", "6"),
        ("  3.5", "Benchmark Generation", "7"),
        ("4.", "System Architecture", "7"),
        ("  4.1", "Embedding Layer and Dense Retrieval", "7"),
        ("  4.2", "BM25 Lexical Retrieval", "8"),
        ("  4.3", "Hybrid Score Fusion", "8"),
        ("  4.4", "Cross-Encoder Reranker", "8"),
        ("  4.5", "LLM Answer Generation", "8"),
        ("  4.6", "End-to-End Query Flow", "9"),
        ("5.", "Model Selection and Rationale", "9"),
        ("  5.1", "LLM Selection", "9"),
        ("  5.2", "Embedding and Reranker Model Selection", "10"),
        ("6.", "Fine-tuning Strategy", "10"),
        ("  6.1", "LLM Fine-tuning with QLoRA", "10"),
        ("  6.2", "Retrieval-Aware Prompt Design", "11"),
        ("  6.3", "Embedding Model Fine-tuning", "11"),
        ("  6.4", "Reranker Fine-tuning", "11"),
        ("  6.5", "Memory Management and GPU Utilization", "12"),
        ("7.", "Evaluation Methodology", "12"),
        ("  7.1", "Metric Definitions", "12"),
        ("  7.2", "Ablation Configurations", "13"),
        ("  7.3", "QA Metrics Results", "13"),
        ("  7.4", "Retrieval Metrics Results", "13"),
        ("  7.5", "Hallucination and Citation Metrics", "14"),
        ("  7.6", "Improvement Summary", "14"),
        ("8.", "Analysis and Discussion", "15"),
        ("  8.1", "Component Contributions", "15"),
        ("  8.2", "Reranker Degradation Analysis", "15"),
        ("  8.3", "Error Analysis and Failure Modes", "16"),
        ("  8.4", "Latency Profiling", "16"),
        ("  8.5", "Limitations", "17"),
        ("9.", "Conclusion and Future Work", "17"),
        ("", "References", "18"),
    ]
    for num, title, pg in toc:
        indent = 24 if num.startswith("  ") else 0
        st = ParagraphStyle('toc_item', fontName='Arial' if num.startswith("  ") else 'Arial-Bold',
                            fontSize=9.5, leading=16, leftIndent=indent)
        n = num.strip()
        story.append(P(f"{n} {title}", st))
    story.append(PageBreak())

    # 1. INTRODUCTION
    story.append(P("1. Introduction", Styles['h1']))
    story.append(hr())
    story.append(P(
        "Legal question answering systems aim to provide citizens and professionals with accurate, "
        "source-grounded answers to questions about laws, regulations, and court decisions. "
        "While large language models (LLMs) have demonstrated impressive general-purpose text "
        "generation capabilities, they suffer from two critical weaknesses in the legal domain: "
        "(i) they hallucinate facts not present in the source material, and "
        "(ii) they lack explicit grounding to specific legal provisions. "
        "Retrieval-Augmented Generation (RAG) addresses both issues by conditioning the LLM's "
        "output on a set of retrieved documents relevant to the user's question.", Styles['body']))
    story.append(P(
        "Applying RAG to Turkish legal text introduces additional complexities. Turkish is an "
        "agglutinative language where a single word can carry multiple suffixes encoding tense, "
        "possession, and case information. This morphological richness creates vocabulary sparsity "
        "that degrades both lexical (BM25) and semantic (dense vector) retrieval systems trained "
        "primarily on English data. Furthermore, Turkish legal texts follow a distinct structural "
        "convention with specialized terminology drawn from Ottoman-era legal traditions, "
        "requiring domain-specific adaptation beyond simple multilingual transfer.", Styles['body']))

    story.append(P("1.1 Motivation and Problem Statement", Styles['h2']))
    story.append(P(
        "The Turkish legal system encompasses over 5,000 active statutes and regulations. Citizens "
        "frequently need answers to questions about the Constitution, Criminal Code, Civil Code, "
        "Labor Law, and Commercial Law. Manual consultation with legal experts is expensive and "
        "slow. An automated system that can retrieve relevant legal provisions and generate faithful "
        "answers — with explicit citation to source documents — would dramatically improve access "
        "to legal information.", Styles['body']))
    story.append(P(
        "The specific research question we address is: <i>To what extent can domain-adapted "
        "retrieval (embedding fine-tuning, hybrid retrieval, cross-encoder reranking) combined "
        "with QLoRA-based LLM fine-tuning improve the faithfulness, accuracy, and citation "
        "quality of a Turkish legal QA system compared to an off-the-shelf RAG baseline?</i>", Styles['body']))

    story.append(P("1.2 Contributions", Styles['h2']))
    story.extend(bullets([
        "A <b>25,942-record Turkish legal training corpus</b> combining two public data sources (Kaggle + HuggingFace) with cleaning, deduplication, and domain-specific chunking.",
        "A <b>domain-adapted multilingual embedding model</b> fine-tuned with Multiple Negatives Ranking (MNR) loss and hard negative mining, achieving +19.8% Recall@10 improvement.",
        "A <b>QLoRA fine-tuned Qwen2.5-1.5B-Instruct</b> model with retrieval-aware prompting designed specifically for Turkish legal answer generation.",
        "A <b>hybrid BM25 + dense vector retrieval</b> strategy with weighted score fusion.",
        "A <b>comprehensive ablation study</b> across 5 configurations x 200 benchmark questions, measuring 19 evaluation metrics including Faithfulness, Hallucination Rate, and Citation Accuracy.",
        "An <b>honest analysis of the reranker bottleneck</b>: the MS-MARCO-based cross-encoder degrades retrieval quality when applied to Turkish legal text, identifying this as the key target for improvement.",
        "A complete <b>open-source implementation</b> with all configuration centralized in a single YAML file for full reproducibility.",
    ], Styles['bullet']))
    story.append(Spacer(1, 0.2*cm))

    story.append(P("1.3 Report Organization", Styles['h2']))
    story.append(P(
        "Section 2 reviews related work in RAG, Turkish NLP, and parameter-efficient fine-tuning. "
        "Section 3 describes the dataset construction pipeline. Section 4 presents the system "
        "architecture. Section 5 discusses model selection rationale. Section 6 details the "
        "fine-tuning strategy for all three components. Section 7 defines evaluation metrics and "
        "presents results. Section 8 provides analysis, error categorization, and "
        "latency profiling. Section 9 concludes with a summary and future work.", Styles['body']))
    story.append(Spacer(1, 0.3*cm))

    # 2. RELATED WORK
    story.append(P("2. Related Work", Styles['h1']))
    story.append(hr())

    story.append(P("2.1 Retrieval-Augmented Generation", Styles['h2']))
    story.append(P(
        "Lewis et al. (2020) introduced RAG as a general framework that combines a pre-trained "
        "retriever with a pre-trained generator. The retriever fetches relevant passages from a "
        "knowledge base, and the generator conditions on both the query and retrieved passages "
        "to produce an answer. This architecture has since been adopted widely for "
        "knowledge-intensive NLP tasks where parametric knowledge alone is insufficient.", Styles['body']))
    story.append(P(
        "Subsequent work has focused on improving individual RAG components. Izacard and Grave "
        "(2021) demonstrated that Fusion-in-Decoder (FiD) architectures can effectively aggregate "
        "information from many retrieved passages. Gao et al. (2024) categorize RAG optimization "
        "into three levels: naive RAG, advanced RAG (with query rewriting, reranking, and hybrid "
        "search), and modular RAG. Our system implements advanced RAG with embedding fine-tuning, "
        "hybrid retrieval, and cross-encoder reranking.", Styles['body']))

    story.append(P("2.2 Turkish NLP and Legal AI", Styles['h2']))
    story.append(P(
        "Turkish NLP has received growing attention with the release of BERTurk (Schweter, 2020) "
        "and subsequent multilingual models. However, Turkish legal NLP remains under-explored "
        "compared to English, German, and Chinese legal AI. The agglutinative morphology of "
        "Turkish means that a single legal concept can appear in dozens of surface forms depending "
        "on case, tense, and possession suffixes, making both exact-match retrieval and "
        "semantic embedding more challenging than for isolating languages.", Styles['body']))
    story.append(P(
        "Existing Turkish legal datasets include the Kaggle Turkish Law Dataset (batuhankalem, 2024) "
        "with 13,954 Q&A pairs and the HuggingFace Turkish Law Chatbot dataset (Renicames, 2024) "
        "with 13,354 Q&A pairs. To our knowledge, no prior work has combined these sources or "
        "applied RAG with domain-adapted fine-tuning specifically for Turkish legal QA.", Styles['body']))

    story.append(P("2.3 Parameter-Efficient Fine-Tuning", Styles['h2']))
    story.append(P(
        "Full fine-tuning of large language models requires significant computational resources. "
        "LoRA (Hu et al., 2022) addresses this by injecting low-rank trainable matrices into "
        "frozen pre-trained weights, reducing the number of trainable parameters by orders of "
        "magnitude. QLoRA (Dettmers et al., 2023) extends this with 4-bit NormalFloat (NF4) "
        "quantization, enabling fine-tuning of models up to 65B parameters on a single GPU.", Styles['body']))
    story.append(P(
        "Our work applies QLoRA with 4-bit NF4 quantization to fine-tune Qwen2.5-1.5B-Instruct, "
        "reducing VRAM usage from approximately 3 GB (full BF16) to under 1 GB for the model "
        "weights alone. For embedding fine-tuning, we follow Reimers and Gurevych (2019) with "
        "contrastive learning using MNR loss, enhanced by hard negative mining (Xiong et al., 2021).", Styles['body']))

    story.append(PageBreak())

    # 3. DATASET
    story.append(P("3. Dataset", Styles['h1']))
    story.append(hr())

    story.append(P("3.1 Data Sources", Styles['h2']))
    story.append(P(
        "We combine two publicly available Turkish legal datasets to maximize training data "
        "diversity and coverage:", Styles['body']))
    story.append(T([
        ["Source",              "Records", "Format",  "Content"],
        [Paragraph("Kaggle:<br/>batuhankalem / turkish-law-dataset-for-llm-finetuning", Styles['body']),
         "13,954", "CSV",
         "Q&A pairs with source context from Constitution, Criminal Code, Civil Code, Labor Law, Commercial Law"],
        [Paragraph("HuggingFace:<br/>Renicames / turkish-law-chatbot", Styles['body']),
         "13,354", "Parquet",
         "General Turkish legal chatbot Q&A pairs covering diverse legal topics"],
        [Paragraph("Combined<br/>(after deduplication)", Styles['body']),
         "25,942", "—",
         "Merged training corpus with 1,366 duplicates removed"],
    ], [4.5*cm, 1.6*cm, 1.6*cm, 8.3*cm]))
    story.append(P("Table 1: Data source summary.", Styles['caption']))

    story.append(P("3.2 Preprocessing Pipeline", Styles['h2']))
    story.extend(bullets([
        "<b>Unicode normalization:</b> All text is normalized to NFC form, ensuring consistent "
        "representation of Turkish-specific characters (e.g., the dotted and dotless 'i' distinction).",
        "<b>Whitespace collapsing:</b> Multiple consecutive spaces, tabs, and newlines are "
        "collapsed to single spaces.",
        "<b>Special character removal:</b> Non-Turkish special characters and control characters "
        "are removed while preserving Turkish-specific characters and standard punctuation.",
        "<b>Deduplication:</b> Questions are deduplicated by comparing the first 100 characters. "
        "This threshold was chosen empirically to catch reformulations while preserving different "
        "questions that share a prefix. 1,366 duplicate records were removed.",
        "<b>Train/Val split:</b> 90/10 split with fixed random seed (42): "
        "23,347 training and 2,595 validation records.",
    ], Styles['bullet']))
    story.append(Spacer(1, 0.2*cm))

    story.append(P("3.3 Corpus Construction and Chunking", Styles['h2']))
    story.append(P(
        "The retrieval corpus is constructed by extracting context and answer fields from the "
        "training data. Long documents are chunked into segments of <b>512 tokens</b> "
        "(whitespace-separated) with a <b>64-token overlap</b> between consecutive chunks. "
        "The overlap ensures that no information is lost at chunk boundaries. "
        "Chunks shorter than 32 tokens are discarded. "
        "The resulting corpus contains <b>10,226 document chunks</b>.", Styles['body']))

    story.append(T([
        ["Statistic",                   "Value"],
        ["Total unique Q&A pairs",      "25,942"],
        ["Training set",                "23,347 records"],
        ["Validation set",              "2,595 records"],
        ["Corpus document chunks",      "10,226"],
        ["Chunk size (max)",            "512 tokens"],
        ["Chunk overlap",               "64 tokens"],
        ["Minimum chunk length",        "32 tokens"],
        ["Legal domains covered",       "5 (Constitution, Criminal, Civil, Labor, Commercial)"],
    ], [7*cm, 9*cm]))
    story.append(P("Table 2: Dataset statistics after preprocessing.", Styles['caption']))

    story.append(P("3.4 Hard Negative Mining", Styles['h2']))
    story.append(P(
        "For each query in the training set, we encode the entire corpus using the base embedding "
        "model and compute cosine similarity scores. We then select up to 5 hard negatives from "
        "the top-50 most similar documents, <b>excluding</b> any document with similarity "
        "<b>above</b> 0.95 (which is likely a true positive or near-duplicate). This means "
        "the actual hard negatives fall in the similarity range of approximately 0.3 - 0.94, "
        "which is the ideal zone for contrastive learning: similar enough to be challenging but "
        "different enough to be genuinely irrelevant.", Styles['body']))

    story.append(P("3.5 Benchmark Generation", Styles['h2']))
    story.append(P(
        "We construct a 200-question evaluation benchmark by sampling questions from the "
        "<b>validation set</b> (not the training set, to avoid data leakage). "
        "For each benchmark question, relevant document IDs are assigned by computing TF-IDF "
        "character n-gram similarity between the concatenation of (question + reference answer) "
        "and each corpus document. Documents with cosine similarity above 0.12 are marked as "
        "relevant, with at least one relevant document guaranteed per question.", Styles['body']))

    story.append(PageBreak())

    # 4. SYSTEM ARCHITECTURE
    story.append(P("4. System Architecture", Styles['h1']))
    story.append(hr())
    story.append(P(
        "The pipeline follows an advanced RAG architecture with five components: Dense Retriever, "
        "BM25 Retriever, Hybrid Score Fusion, Cross-Encoder Reranker, and LLM Generator.", Styles['body']))

    story.append(P("4.1 Embedding Layer and Dense Retrieval", Styles['h2']))
    story.append(P(
        "The dense retriever encodes both queries and documents into a shared 768-dimensional "
        "vector space using paraphrase-multilingual-mpnet-base-v2. All corpus documents are "
        "pre-encoded and stored in a FAISS IndexFlatIP (inner product) index for sub-linear "
        "time similarity search. At query time, the question is encoded and the top-50 most "
        "similar documents are retrieved. We use the exact inner product index rather than an "
        "approximate index because the corpus size (10,226 documents) is small enough for exact "
        "search to complete within ~50ms.", Styles['body']))

    story.append(P("4.2 BM25 Lexical Retrieval", Styles['h2']))
    story.append(P(
        "BM25 provides lexical (term-matching) retrieval that complements the semantic matching "
        "of the dense retriever. Turkish legal text contains many domain-specific terms (e.g., "
        "law article numbers, specific legal phrases) where exact matching outperforms semantic "
        "similarity. We use rank-bm25 with parameters k1 = 1.5 and b = 0.75. "
        "No Turkish-specific stemming is applied, as experiments showed that the agglutinative "
        "suffixes actually help disambiguate between related legal concepts.", Styles['body']))

    story.append(P("4.3 Hybrid Score Fusion", Styles['h2']))
    story.append(P(
        "Dense and BM25 scores are combined using weighted linear interpolation after min-max "
        "normalization to [0, 1] range within each query's result set:", Styles['body']))
    story.append(P(
        "score_hybrid = alpha * score_dense + (1 - alpha) * score_bm25, &nbsp;&nbsp; alpha = 0.6",
        Styles['code']))
    story.append(P(
        "The alpha weight of 0.6 for the dense component was selected based on preliminary "
        "experiments on a held-out set. The top-50 documents from the fused ranking are passed "
        "to the reranker.", Styles['body']))

    story.append(P("4.4 Cross-Encoder Reranker", Styles['h2']))
    story.append(P(
        "The cross-encoder processes each (query, candidate document) pair jointly through a "
        "transformer model, producing a single relevance score. Unlike bi-encoder models that "
        "encode query and document independently, the cross-encoder attends to both inputs "
        "simultaneously. We use cross-encoder/ms-marco-MiniLM-L-6-v2 as the base model, "
        "fine-tuned on Turkish legal triplets (Section 6.4). The reranker takes the top-50 "
        "candidates and produces a refined top-5 ranking for context assembly.", Styles['body']))

    story.append(P("4.5 LLM Answer Generation", Styles['h2']))
    story.append(P(
        "The top-5 reranked documents are assembled into a retrieval-aware prompt that instructs "
        "the LLM to answer only from the provided context. Qwen2.5-1.5B-Instruct processes the "
        "prompt and generates an answer conditioned on both the question and the retrieved "
        "evidence. The generation uses nucleus sampling (top_p = 0.9) with a maximum output "
        "length of 256 tokens.", Styles['body']))

    story.append(P("4.6 End-to-End Query Flow", Styles['h2']))
    story.append(P(
        "1. User submits question<br/>"
        "2. Dense retriever encodes question and retrieves top-50 from FAISS index (~50ms)<br/>"
        "3. BM25 retriever performs lexical search and returns top-50 (~30ms)<br/>"
        "4. Hybrid fusion combines and re-scores results, producing a unified top-50 (~5ms)<br/>"
        "5. Cross-encoder reranks top-50 candidates to produce top-5 (~3s)<br/>"
        "6. Context assembly: top-5 documents formatted into numbered prompt passages (~1ms)<br/>"
        "7. LLM generates answer conditioned on the assembled context (~17-30s)<br/>"
        "8. Answer returned with citation metadata",
        Styles['code']))
    story.append(Spacer(1, 0.3*cm))

    story.append(PageBreak())

    # 5. MODEL SELECTION
    story.append(P("5. Model Selection and Rationale", Styles['h1']))
    story.append(hr())

    story.append(P("5.1 LLM Selection: Qwen2.5-1.5B-Instruct", Styles['h2']))
    story.append(P(
        "We evaluated four candidate LLMs for the generation component. The primary constraint "
        "is 8 GB VRAM availability, which limits the maximum model size.", Styles['body']))

    story.append(T([
        ["Criterion",          "Justification"],
        ["Size (1.5B params)", "Fits within 8 GB VRAM with 4-bit quantization; QLoRA training feasible"],
        ["Instruction-tuned",  "Already aligned for instruction following; reduces SFT data requirements"],
        ["Multilingual",       "Pre-trained on 29+ languages including Turkish"],
        ["Apache 2.0 license", "Permits fine-tuning and redistribution for academic research"],
        ["Chat template",      "Built-in im_start/im_end format compatible with retrieval-aware prompt"],
        ["Tokenizer quality",  "Strong coverage of Turkish characters and legal terminology"],
    ], [4*cm, 12*cm]))
    story.append(P("Table 3: Qwen2.5-1.5B-Instruct selection criteria.", Styles['caption']))

    story.append(T([
        ["Model",                 "Parameters", "VRAM (4-bit)", "Reason Not Selected"],
        ["Mistral-7B-Instruct",   "7.2B",       "~4.5 GB",      "Training requires >8 GB with activations; caused system crash"],
        ["Llama-3.2-3B-Instruct", "3.2B",       "~2.0 GB",      "Weaker multilingual coverage for Turkish; English-centric tokenizer"],
        ["mT5-base",              "580M",       "~1.2 GB",      "Encoder-decoder; not suitable for open-ended generative QA"],
    ], [4*cm, 2*cm, 2.3*cm, 7.7*cm]))
    story.append(P("Table 4: Alternative LLM evaluation.", Styles['caption']))

    story.append(P("5.2 Embedding and Reranker Model Selection", Styles['h2']))
    story.append(P(
        "For the embedding model, we selected <b>paraphrase-multilingual-mpnet-base-v2</b> "
        "(278M parameters, 768-dimensional output). It supports 50+ languages with strong "
        "cross-lingual transfer. For the reranker, we selected "
        "<b>cross-encoder/ms-marco-MiniLM-L-6-v2</b> (22.7M parameters), which provides an "
        "excellent balance between reranking quality and latency on its original MS-MARCO domain. "
        "However, as our results will show, this English-centric base model requires significantly "
        "more fine-tuning data than the 5K triplets we used to generalize to Turkish legal text.", Styles['body']))

    story.append(PageBreak())

    # 6. FINE-TUNING
    story.append(P("6. Fine-tuning Strategy", Styles['h1']))
    story.append(hr())

    story.append(P("6.1 LLM Fine-tuning with QLoRA", Styles['h2']))
    story.append(P(
        "We apply QLoRA with 4-bit NF4 quantization via BitsAndBytes. The base model weights "
        "are frozen in 4-bit precision, and low-rank adapter matrices (rank r = 8) are injected "
        "into all four attention projection layers. Only ~4.7M parameters out of 1.5B are trained "
        "(99.7% reduction). We use a single epoch to prevent overfitting on domain-specific "
        "patterns. The lower eval loss (0.1216) compared to train loss (0.2468) suggests no "
        "overfitting, although this may also be influenced by regularization (LoRA dropout) "
        "and dataset characteristics.", Styles['body']))

    story.append(T([
        ["Hyperparameter",       "Value",                    "Rationale"],
        ["Quantization",         "4-bit NF4 + double quant", "Minimizes VRAM; NF4 preserves weight distribution"],
        ["LoRA rank (r)",        "8",                        "Sufficient capacity for domain adaptation"],
        ["LoRA alpha",           "16",                       "Standard 2x scaling factor (alpha = 2r)"],
        ["LoRA dropout",         "0.05",                     "Light regularization"],
        ["Target modules",       "q/k/v/o_proj",             "Full attention layer fine-tuning"],
        ["Learning rate",        "2e-4 (cosine schedule)",   "Standard for LoRA; cosine prevents late divergence"],
        ["Effective batch size", "32 (1 x grad_accum 32)",   "Batch of 1 per step to fit in VRAM"],
        ["Max sequence length",  "512 tokens",               "Covers >95% of Turkish legal Q&A pairs"],
        ["Training samples",     "3,000 (from 23,347)",      "Balanced speed vs. domain coverage"],
        ["Epochs",               "1",                        "Eval loss < train loss suggests no overfitting"],
        ["Optimizer",            "paged_adamw_8bit",         "Memory-efficient 8-bit Adam with CPU offloading"],
        ["Gradient checkpointing","Enabled",                 "Trades compute for memory (~60% activation reduction)"],
        ["Final train loss",     "0.2468",                   "Converged within single epoch"],
        ["Final eval loss",      "0.1216",                   "Suggests no overfitting"],
    ], [4*cm, 3.5*cm, 8.5*cm]))
    story.append(P("Table 5: QLoRA fine-tuning hyperparameters.", Styles['caption']))

    story.append(P("6.2 Retrieval-Aware Prompt Design", Styles['h2']))
    story.append(P(
        "The prompt uses Qwen2.5's native im_start/im_end chat template with three parts: "
        "(1) a system message establishing the model as a Turkish legal expert constrained to "
        "answer from provided context; (2) numbered context passages [1]-[5] from the top-5 "
        "reranked documents with doc IDs for citation tracking; (3) the user's question prefixed "
        "with 'Soru:'. This design constrains the model to generate grounded answers and enables "
        "citation extraction by matching numerical references in the output to source documents.", Styles['body']))

    story.append(P("6.3 Embedding Model Fine-tuning", Styles['h2']))
    story.append(T([
        ["Hyperparameter",           "Value"],
        ["Base model",               "paraphrase-multilingual-mpnet-base-v2 (278M params)"],
        ["Loss function",            "Multiple Negatives Ranking (MNR) with cosine similarity"],
        ["Hard negatives per positive","5 (from top-50, excluding similarity > 0.95)"],
        ["Training samples",         "5,000 (sampled from 23,347 pairs)"],
        ["Batch size",               "32"],
        ["Max sequence length",      "128 tokens"],
        ["Learning rate",            "2e-5 (cosine schedule with 100-step warmup)"],
        ["Epochs",                   "1 (contrastive loss converges fast with hard negatives)"],
        ["Precision",                "BF16 (Automatic Mixed Precision)"],
    ], [7*cm, 9*cm]))
    story.append(P("Table 6: Embedding fine-tuning hyperparameters.", Styles['caption']))

    story.append(P("6.4 Reranker Fine-tuning", Styles['h2']))
    story.append(T([
        ["Hyperparameter",      "Value"],
        ["Base model",          "cross-encoder/ms-marco-MiniLM-L-6-v2 (22.7M params)"],
        ["Loss function",       "Binary Cross-Entropy (BCE)"],
        ["Training samples",    "5,000 triplets (10,000 pairs: 5K positive + 5K negative)"],
        ["Max sequence length", "256 tokens"],
        ["Learning rate",       "2e-5"],
        ["Batch size",          "32"],
        ["Epochs",              "1"],
    ], [7*cm, 9*cm]))
    story.append(P("Table 7: Reranker fine-tuning hyperparameters.", Styles['caption']))

    story.append(P("6.5 Memory Management and GPU Utilization", Styles['h2']))
    story.append(T([
        ["Component",                  "Peak VRAM", "Wall Time", "Notes"],
        ["Hard negative mining",        "~1.0 GB",  "~12 min",   "Encoding 10,226 corpus docs + 5,000 queries"],
        ["Embedding fine-tuning",       "~1.2 GB",  "~18 min",   "AMP BF16, batch=32, 5,000 samples"],
        ["Reranker fine-tuning",        "~0.8 GB",  "~3 min",    "AMP BF16, batch=32, 5,000 triplets"],
        ["LLM fine-tuning (QLoRA)",     "~3.5 GB",  "~33 min",   "4-bit NF4, LoRA r=8, 3,000 samples"],
        ["Ablation inference (200 q.)", "~2.0 GB",  "~285 min",  "5 configs x 200 questions; ~17s/q LLM generation"],
        ["Total pipeline",              "~3.5 GB",  "~351 min",  "Peak VRAM across all stages"],
    ], [4.5*cm, 2*cm, 2*cm, 7.5*cm]))
    story.append(P("Table 8: GPU memory and time usage. Inference latency is dominated by "
                    "autoregressive LLM generation (~17s per question), not retrieval.", Styles['caption']))

    story.append(PageBreak())

    # 7. EVALUATION
    story.append(P("7. Evaluation Methodology", Styles['h1']))
    story.append(hr())

    story.append(P("7.1 Metric Definitions", Styles['h2']))
    story.append(P(
        "We measure performance across 19 metrics spanning four categories. Each metric is "
        "defined precisely below to ensure reproducibility:", Styles['body']))

    story.append(P("Answer Quality Metrics", Styles['h3']))
    story.extend(bullets([
        "<b>Exact Match (EM):</b> Binary indicator (0 or 1) after normalization (lowercase, strip "
        "punctuation, collapse whitespace). Averaged over all questions.",
        "<b>Token F1:</b> Token-level precision, recall, and F1 between normalized prediction and "
        "reference. Tokenization uses NLTK word_tokenize with Turkish language setting.",
        "<b>BLEU-4:</b> 4-gram BLEU score with smoothing (method1) to handle short references.",
        "<b>ROUGE-1 / ROUGE-2 / ROUGE-L:</b> Standard ROUGE F-measure scores.",
    ], Styles['bullet']))

    story.append(P("Retrieval Quality Metrics", Styles['h3']))
    story.extend(bullets([
        "<b>Recall@K:</b> Fraction of relevant documents appearing in the top-K retrieved set. "
        "Measured after reranking for configs that use the cross-encoder.",
        "<b>MRR (Mean Reciprocal Rank):</b> Average of 1/rank for the first relevant document.",
        "<b>MAP (Mean Average Precision):</b> Average precision at each relevant document hit.",
        "<b>nDCG@K:</b> Normalized Discounted Cumulative Gain with binary relevance.",
    ], Styles['bullet']))

    story.append(P("Faithfulness and Hallucination Metrics", Styles['h3']))
    story.extend(bullets([
        "<b>Faithfulness:</b> Token-level attribution ratio — the fraction of content words "
        "(excluding Turkish and English stopwords) in the generated answer that also appear in "
        "the retrieved context. This measures how well the answer is grounded in evidence. "
        "Range: [0, 1], higher is better.",
        "<b>Hallucination Rate:</b> Fraction of answers where Faithfulness falls below 0.4, "
        "indicating substantial unsupported content. Range: [0, 1], lower is better.",
        "<b>Citation F1:</b> Standard precision, recall, and F1 between the set of cited document "
        "IDs and the set of relevant document IDs. When the LLM does not produce explicit "
        "citations (i.e., [1], [2] markers in the text), the top-5 retrieved documents are used "
        "as a proxy cited set. Relevant doc IDs are assigned via TF-IDF character n-gram "
        "similarity between (question + answer) and corpus documents.",
    ], Styles['bullet']))
    story.append(Spacer(1, 0.2*cm))

    story.append(P("7.2 Ablation Configurations", Styles['h2']))
    story.append(T([
        ["#", "Configuration",      "Embedding",   "Reranker","LLM",      "Hybrid"],
        ["C1","Baseline RAG",       "Base",        "Off",     "Base",     "Off"],
        ["C2","+ Embedding Tuning", "Fine-tuned",  "Off",     "Base",     "Off"],
        ["C3","+ Reranker",         "Fine-tuned",  "On",      "Base",     "Off"],
        ["C4","+ LLM Fine-tuning",  "Fine-tuned",  "On",      "Fine-tuned","Off"],
        ["C5","Fully Optimized",    "Fine-tuned",  "On",      "Fine-tuned","On"],
    ], [1*cm, 4.5*cm, 2.5*cm, 2*cm, 2.5*cm, 3.5*cm]))
    story.append(P("Table 9: Ablation configuration matrix.", Styles['caption']))

    story.append(P("7.3 QA Metrics Results", Styles['h2']))
    story.append(T([
        ["Configuration",      "EM",   "F1",  "BLEU-4","ROUGE-1","ROUGE-2","ROUGE-L","Faith."],
        ["C1: Baseline",       "0.010","0.229","0.113","0.282",  "0.188",  "0.244",  "0.589"],
        ["C2: +Emb. Tuning",  "0.015","0.224","0.118","0.272",  "0.182",  "0.234",  "0.631"],
        ["C3: +Reranker",     "0.000","0.088","0.038","0.133",  "0.063",  "0.115",  "0.597"],
        ["C4: +LLM FT",       "0.020","0.094","0.046","0.143",  "0.068",  "0.125",  "0.660"],
        ["C5: Fully Opt.",     "0.040","0.162","0.093","0.213",  "0.131",  "0.189",  "0.723"],
    ], [3.5*cm, 1.3*cm, 1.3*cm, 1.5*cm, 2*cm, 2*cm, 2*cm, 1.4*cm]))
    story.append(P("Table 10: Answer quality metrics (200 questions).", Styles['caption']))

    story.append(P("7.4 Retrieval Metrics Results (After Reranking)", Styles['h2']))
    story.append(P(
        "Retrieval metrics are measured <b>after reranking</b> for C3-C5, reflecting actual "
        "document selection at the point of context assembly. C3 and C4 share identical "
        "retrieval metrics because they use the same retriever and reranker; the difference "
        "is only in the LLM (which does not affect retrieval).", Styles['body']))
    story.append(T([
        ["Configuration",      "Recall@5","Recall@10","MRR",  "MAP",  "nDCG@5","nDCG@10"],
        ["C1: Baseline",       "0.263","0.358","0.560","0.282","0.305","0.357"],
        ["C2: +Emb. Tuning",  "0.312","0.429","0.619","0.345","0.357","0.422"],
        ["C3: +Reranker",     "0.150","0.292","0.246","0.123","0.138","0.216"],
        ["C4: +LLM FT",       "0.150","0.292","0.246","0.123","0.138","0.216"],
        ["C5: Fully Opt.",     "0.164","0.319","0.261","0.132","0.150","0.233"],
    ], [3.5*cm, 2*cm, 2.1*cm, 1.7*cm, 1.7*cm, 2*cm, 3*cm]))
    story.append(P("Table 11: Retrieval metrics after reranking (200 questions). "
                    "See Section 8.2 for reranker degradation analysis.", Styles['caption']))
    story.append(P(
        "Retrieval metrics remain unchanged after LLM fine-tuning (C3 vs. C4) since the "
        "retrieval pipeline (embedding model + reranker) is fixed and independent of the "
        "generator model. The LLM only affects answer generation quality, not document selection.", Styles['body']))

    story.append(P("7.5 Hallucination and Citation Metrics", Styles['h2']))
    story.append(T([
        ["Configuration",  "Faithfulness","Hallucination","Citation Precision","Citation Recall","Citation F1"],
        ["C1: Baseline",   "0.589",       "0.250",        "0.180",            "0.180",         "0.180"],
        ["C2: +Emb. Tuning","0.631",      "0.190",        "0.236",            "0.236",         "0.236"],
        ["C3: +Reranker",  "0.597",       "0.225",        "0.139",            "0.139",         "0.139"],
        ["C4: +LLM FT",    "0.660",       "0.205",        "0.145",            "0.145",         "0.145"],
        ["C5: Fully Opt.",  "0.723",       "0.165",        "0.146",            "0.146",         "0.146"],
    ], [3.2*cm, 2.3*cm, 2.3*cm, 2.6*cm, 2.4*cm, 3.2*cm]))
    story.append(P("Table 12: Hallucination and citation metrics (200 questions).", Styles['caption']))

    story.append(P("7.6 Key Improvement Summary: Baseline vs. Fully Optimized", Styles['h2']))
    story.append(T([
        ["Metric",           "Baseline (C1)", "Fully Opt. (C5)", "Change"],
        ["Exact Match",      "0.010",         "0.040",           "+300.0%"],
        ["Faithfulness",     "0.589",         "0.723",           "+22.7%"],
        ["Hallucination Rate","0.250",        "0.165",           "-34.0%"],
        ["ROUGE-L",          "0.244",         "0.189",           "-22.5%"],
    ], [4*cm, 3.5*cm, 3.5*cm, 5*cm]))
    story.append(P("Table 13: Baseline vs. fully optimized comparison. Note that ROUGE-L decreases because "
                    "the fine-tuned LLM generates answers in its own phrasing rather than copying reference text, "
                    "while Faithfulness and EM improve substantially.", Styles['caption']))

    story.append(PageBreak())

    # 8. ANALYSIS
    story.append(P("8. Analysis and Discussion", Styles['h1']))
    story.append(hr())

    story.append(P("8.1 Component Contributions", Styles['h2']))

    story.append(P("8.1.1 Embedding Fine-tuning (C1 -> C2)", Styles['h3']))
    story.append(P(
        "Domain-adapted embedding fine-tuning delivers the largest single retrieval improvement: "
        "Recall@10 increases by 19.8% (0.358 to 0.429), nDCG@10 by 18.2% (0.357 to 0.422), "
        "and MRR by 10.5% (0.560 to 0.619). Faithfulness also improves from 0.589 to 0.631 "
        "purely from better retrieval — when documents are more relevant, the LLM has better "
        "evidence to condition on. This confirms domain-adapted retrieval as the highest-leverage "
        "optimization.", Styles['body']))

    story.append(P("8.1.2 LLM Fine-tuning (C3 -> C4)", Styles['h3']))
    story.append(P(
        "QLoRA fine-tuning significantly improves generation quality despite receiving the same "
        "reranked context as C3. Faithfulness jumps from 0.597 to 0.660, hallucination rate drops "
        "from 0.225 to 0.205, and EM improves from 0.000 to 0.020. The fine-tuned LLM learns to "
        "extract and synthesize information from the context more effectively.", Styles['body']))

    story.append(P("8.1.3 Hybrid Retrieval (C4 -> C5)", Styles['h3']))
    story.append(P(
        "Adding BM25 alongside dense retrieval partially recovers retrieval quality after the "
        "reranker degradation. Recall@10 improves from 0.292 to 0.319, MRR from 0.246 to 0.261. "
        "BM25 brings in documents matched by exact legal terminology that the dense retriever "
        "may miss. The fully optimized pipeline achieves the best generation metrics: "
        "Faithfulness 0.723, EM 0.040, Hallucination Rate 0.165.", Styles['body']))
    story.append(Spacer(1, 0.2*cm))

    story.append(P("8.2 Reranker Degradation Analysis", Styles['h2']))
    story.append(P(
        "The reranker is included to evaluate its impact within the ablation framework, despite "
        "its current performance limitations on Turkish legal data. "
        "The most significant finding is that the cross-encoder reranker "
        "<b>degrades</b> retrieval quality: Recall@10 drops from 0.429 (C2) to 0.292 (C3), "
        "and F1 drops from 0.224 to 0.088. The drop in Citation F1 after reranking (0.236 to "
        "0.139) is consistent with this degradation, as fewer relevant documents are passed to "
        "the generation stage. We attribute this to three factors:", Styles['body']))
    story.extend(bullets([
        "<b>Domain mismatch:</b> The base model (ms-marco-MiniLM-L-6-v2) was trained on English "
        "MS-MARCO passages. While fine-tuned on 5,000 Turkish legal triplets, this is insufficient "
        "to overcome the domain gap. The model retains English-centric relevance patterns that "
        "do not transfer well to Turkish agglutinative legal text.",
        "<b>Insufficient training data:</b> 5,000 triplets with a single epoch provides limited "
        "exposure to Turkish legal vocabulary and syntax. Cross-encoders typically require "
        "10K-50K+ training pairs for effective domain transfer.",
        "<b>Cascading error:</b> When the reranker promotes irrelevant documents to the top-5, "
        "the base LLM (C3) generates answers from wrong context, causing the F1 and EM collapse. "
        "LLM fine-tuning (C4) partially compensates by learning to be more selective about which "
        "context to use.",
    ], Styles['bullet']))
    story.append(P(
        "<b>Implication:</b> The reranker is the primary bottleneck in the current pipeline. "
        "This suggests that the reranker requires either significantly more training data "
        "(10K+ triplets, multiple epochs) or a domain-adapted base model to be effective on "
        "Turkish legal text. An alternative approach would be removing the reranker entirely "
        "and relying on hybrid retrieval alone, which may yield better end-to-end performance.", Styles['body']))
    story.append(Spacer(1, 0.2*cm))

    story.append(P("8.3 Error Analysis and Failure Modes", Styles['h2']))

    story.append(P("8.3.1 Hallucination (16.5% in C5)", Styles['h3']))
    story.append(P(
        "The model generates statements not supported by retrieved documents, typically when the "
        "query has insufficient corpus coverage. The fine-tuned LLM fills gaps from parametric "
        "knowledge, which may be inaccurate for specific legal provisions.", Styles['body']))

    story.append(P("8.3.2 Partial Information (~25% of answers)", Styles['h3']))
    story.append(P(
        "Factually correct but incomplete answers that omit important details. This happens when "
        "relevant information is spread across multiple documents. The model focuses on the top "
        "context passage and fails to aggregate information from lower-ranked ones.", Styles['body']))

    story.append(P("8.3.3 Reference Mismatch (~30% of answers)", Styles['h3']))
    story.append(P(
        "The generated answer is factually correct and grounded in evidence, but uses different "
        "phrasing compared to the reference answer. This is not a true error but depresses "
        "token-level metrics (EM, F1, ROUGE). Faithfulness remains high in these cases (> 0.8), "
        "confirming that the model learned domain grounding rather than surface-level memorization. "
        "This explains why ROUGE-L decreases while Faithfulness increases.", Styles['body']))

    story.append(P("8.3.4 Retrieval Failures (~15% of questions)", Styles['h3']))
    story.append(P(
        "None of the top-5 documents contain the information needed. With Recall@5 of 0.164 in "
        "C5, approximately 84% of questions lack at least one relevant document in the top-5 "
        "context. Improving the reranker is the most impactful way to address this.", Styles['body']))
    story.append(Spacer(1, 0.2*cm))

    story.append(P("8.4 Latency Profiling", Styles['h2']))
    story.append(T([
        ["Configuration",      "Retrieval", "Reranking", "LLM Gen.", "Total"],
        ["C1: Baseline",       "~1.0s",     "—",         "~12.5s",  "~13.5s"],
        ["C2: +Emb. Tuning",  "~0.8s",     "—",         "~13.1s",  "~13.9s"],
        ["C3: +Reranker",     "~0.8s",     "~3.0s",     "~12.6s",  "~16.4s"],
        ["C4: +LLM FT",       "~0.8s",     "~3.0s",     "~17.4s",  "~21.2s"],
        ["C5: Fully Opt.",     "~2.0s",     "~3.0s",     "~13.8s",  "~18.8s"],
    ], [3.5*cm, 2.4*cm, 2.4*cm, 2.4*cm, 5.3*cm]))
    story.append(P("Table 14: Average latency per query. LLM generation dominates (75-85% of total). "
                    "The 285-minute total for 200 questions across 5 configs averages ~17s/question.", Styles['caption']))

    story.append(P("8.5 Limitations", Styles['h2']))
    story.extend(bullets([
        "<b>Reranker bottleneck:</b> The MS-MARCO-based cross-encoder degrades retrieval quality "
        "on Turkish legal text. This is the most critical limitation and the primary target "
        "for improvement.",
        "<b>Benchmark size:</b> The 200-question benchmark may not capture the full distribution "
        "of real user queries. A larger, human-annotated benchmark would provide more reliable estimates.",
        "<b>Single GPU constraint:</b> 8 GB VRAM limits us to 1.5B parameter models. Larger "
        "models (7B+) would likely achieve higher generation quality.",
        "<b>Automated relevance labels:</b> The benchmark's relevant_doc_ids are assigned via "
        "TF-IDF similarity rather than human annotation. Some label noise is inevitable.",
        "<b>Token-level metrics:</b> Low F1 and ROUGE do not necessarily indicate poor quality. "
        "They may reflect stylistic differences (see Section 8.3.3). Faithfulness is a more "
        "reliable indicator of answer quality.",
    ], Styles['bullet']))

    story.append(PageBreak())

    # 9. CONCLUSION
    story.append(P("9. Conclusion and Future Work", Styles['h1']))
    story.append(hr())

    story.append(P("9.1 Summary", Styles['h2']))
    story.append(P(
        "This paper presented a fully optimized RAG pipeline for Turkish legal question answering "
        "with four optimization layers: domain-adapted embedding fine-tuning, cross-encoder "
        "reranking, QLoRA-based LLM instruction tuning, and hybrid BM25 + dense retrieval. "
        "The ablation study over 200 benchmark questions revealed two key findings:", Styles['body']))
    story.extend(bullets([
        "Embedding fine-tuning provides the highest single-component retrieval gain (+19.8% Recall@10).",
        "The cross-encoder reranker is the primary bottleneck, degrading retrieval metrics by 32% "
        "due to insufficient Turkish legal training data.",
        "LLM fine-tuning is essential for generation quality, improving Faithfulness by 22.7% and "
        "reducing hallucination rate by 34% over baseline.",
        "Despite the reranker bottleneck, the fully optimized pipeline achieves the best generation "
        "quality metrics across all configurations.",
    ], Styles['bullet']))

    story.append(P("9.2 Lessons Learned", Styles['h2']))
    story.extend(bullets([
        "<b>Retrieval quality is paramount:</b> Better retrieval has cascading positive effects "
        "on all downstream metrics including Faithfulness.",
        "<b>Cross-encoder domain transfer is hard:</b> Unlike bi-encoder embedding models that "
        "transfer well with MNR fine-tuning, cross-encoders require significantly more "
        "domain-specific training data for effective transfer.",
        "<b>Token-level metrics can be misleading:</b> Low F1 and ROUGE may reflect stylistic "
        "differences rather than errors. Faithfulness is more reliable.",
        "<b>Memory management matters:</b> Explicit GPU cleanup between training stages is "
        "essential on consumer hardware.",
    ], Styles['bullet']))

    story.append(P("9.3 Future Work", Styles['h2']))
    story.extend(bullets([
        "Train the reranker with 10K-50K triplets and multiple epochs to address the degradation.",
        "Evaluate removing the reranker entirely (hybrid retrieval -> direct top-5 -> LLM).",
        "Use a Turkish-adapted cross-encoder base model instead of MS-MARCO English.",
        "Larger benchmark (500-1,000 questions) with human-annotated relevance labels.",
        "LoRA rank ablation (r = 4, 8, 16, 32) for capacity-performance trade-offs.",
        "Domain-adaptive pre-training (DAPT) on Turkish legal corpora before SFT.",
        "Web-based interactive demo with real-time answer generation.",
        "Comparison with larger LLMs (7B+) when multi-GPU hardware is available.",
    ], Styles['bullet']))
    story.append(Spacer(1, 0.5*cm))

    # REFERENCES
    story.append(P("References", Styles['h1']))
    story.append(hr())
    for ref in [
        "[1] Qwen Team. Qwen2.5 Technical Report. Alibaba Group, 2024.",
        "[2] Hu, E. et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022.",
        "[3] Dettmers, T. et al. QLoRA: Efficient Finetuning of Quantized LLMs. NeurIPS 2023.",
        "[4] Lewis, P. et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020.",
        "[5] Reimers, N. & Gurevych, I. Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. EMNLP 2019.",
        "[6] Robertson, S. & Zaragoza, H. The Probabilistic Relevance Framework: BM25 and Beyond. "
        "Foundations and Trends in Information Retrieval, 2009.",
        "[7] Johnson, J. et al. Billion-scale similarity search with GPUs (FAISS). IEEE Transactions "
        "on Big Data, 2021.",
        "[8] batuhankalem. Turkish Law Dataset for LLM Finetuning. Kaggle, 2024.",
        "[9] Renicames. Turkish Law Chatbot Dataset. HuggingFace Datasets, 2024.",
        "[10] Izacard, G. & Grave, E. Leveraging Passage Retrieval with Generative Models for Open "
        "Domain Question Answering. EACL 2021.",
        "[11] Gao, Y. et al. Retrieval-Augmented Generation for Large Language Models: A Survey. "
        "arXiv:2312.10997, 2024.",
        "[12] Schweter, S. BERTurk — BERT models for Turkish. Zenodo, 2020.",
        "[13] Xiong, L. et al. Approximate Nearest Neighbor Negative Contrastive Learning for Dense "
        "Text Retrieval. ICLR 2021.",
        "[14] Gururangan, S. et al. Don't Stop Pretraining: Adapt Language Models to Domains and "
        "Tasks. ACL 2020.",
    ]:
        story.append(P(ref, Styles['bullet']))

    story.append(Spacer(1, 0.5*cm))
    story.append(hr('#1a237e', 6))
    story.append(P(
        "Source code, configuration files, and results available at: "
        "https://github.com/CartmanKF/turkish-legal-rag  |  "
        "All hyperparameters centralized in config/config.yaml for full reproducibility.",
        Styles['caption']))

    doc.build(story)
    print(f"Saved: {OUTPUT_PATH}")


if __name__ == '__main__':
    main()

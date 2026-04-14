import json
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

OUTPUT_PATH = "outputs/progress_report.pdf"
FONT_DIR = "C:/Windows/Fonts/"

pdfmetrics.registerFont(TTFont('Arial', FONT_DIR + 'arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Bold', FONT_DIR + 'arialbd.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Italic', FONT_DIR + 'ariali.ttf'))
pdfmetrics.registerFont(TTFont('Arial-BoldItalic', FONT_DIR + 'arialbi.ttf'))
pdfmetrics.registerFontFamily('Arial',
    normal='Arial', bold='Arial-Bold',
    italic='Arial-Italic', boldItalic='Arial-BoldItalic')

W, H = A4


def build_styles():
    styles = {
        'title': ParagraphStyle('title',
            fontName='Arial-Bold', fontSize=18, spaceAfter=6,
            textColor=colors.HexColor('#1a237e'), alignment=TA_CENTER),
        'subtitle': ParagraphStyle('subtitle',
            fontName='Arial', fontSize=11, spaceAfter=10,
            textColor=colors.HexColor('#455a64'), alignment=TA_CENTER),
        'authors': ParagraphStyle('authors',
            fontName='Arial-Bold', fontSize=10.5, spaceAfter=4,
            textColor=colors.HexColor('#212121'), alignment=TA_CENTER),
        'h1': ParagraphStyle('h1',
            fontName='Arial-Bold', fontSize=13, spaceBefore=14, spaceAfter=5,
            textColor=colors.HexColor('#1a237e')),
        'h2': ParagraphStyle('h2',
            fontName='Arial-Bold', fontSize=11, spaceBefore=8, spaceAfter=4,
            textColor=colors.HexColor('#283593')),
        'body': ParagraphStyle('body',
            fontName='Arial', fontSize=9.5, leading=14, spaceAfter=5,
            alignment=TA_JUSTIFY),
        'bullet': ParagraphStyle('bullet',
            fontName='Arial', fontSize=9.5, leading=14,
            leftIndent=12, spaceAfter=3),
        'caption': ParagraphStyle('caption',
            fontName='Arial-Italic', fontSize=8.5,
            textColor=colors.grey, alignment=TA_CENTER, spaceAfter=6),
    }
    return styles


def hr(color='#bdbdbd', space=6):
    return HRFlowable(width='100%', thickness=0.7,
                      color=colors.HexColor(color), spaceAfter=space)


def make_table(data, col_widths, header=True):
    t = Table(data, colWidths=col_widths, repeatRows=1 if header else 0)
    style_cmds = [
        ('FONTNAME', (0, 0), (-1, -1), 'Arial'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('LEADING', (0, 0), (-1, -1), 12),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1),
         [colors.white, colors.HexColor('#f3f4f6')]),
        ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#cccccc')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('WORDWRAP', (0, 0), (-1, -1), True),
    ]
    if header:
        style_cmds += [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Arial-Bold'),
        ]
    t.setStyle(TableStyle(style_cmds))
    return t


def P(text, style):
    return Paragraph(text, style)


def main():
    Path("outputs").mkdir(exist_ok=True)
    doc = SimpleDocTemplate(
        OUTPUT_PATH, pagesize=A4,
        leftMargin=2.2*cm, rightMargin=2.2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    S = build_styles()
    story = []

    # ── Cover ────────────────────────────────────────────────
    story.append(Spacer(1, 1*cm))
    story.append(P("CENG493 — Term Project Progress Report", S['subtitle']))
    story.append(P("Turkish Legal Question Answering<br/>with Optimized RAG Pipeline",
                   S['title']))
    story.append(Spacer(1, 0.5*cm))
    story.append(hr('#1a237e', space=10))
    story.append(P("Kutalmış Alp Fidan — 202211401", S['authors']))
    story.append(P("Hasan Durmuşoğlu — 202111052", S['authors']))
    story.append(hr('#1a237e', space=10))
    story.append(Spacer(1, 0.3*cm))

    meta = [
        ["Ders", "CENG493"],
        ["Konu", "Turkish Legal QA with Optimized RAG Pipeline"],
        ["LLM", "Qwen/Qwen2.5-1.5B-Instruct"],
        ["Tarih", "Nisan 2026"],
    ]
    story.append(make_table(meta, [3.5*cm, 12.5*cm], header=False))
    story.append(Spacer(1, 0.6*cm))

    # ── Section 1 ────────────────────────────────────────────
    story.append(P("1. LLM Seçimi: İsimler, Versiyonlar ve Gerekçe", S['h1']))
    story.append(hr())

    story.append(P("Seçilen Model", S['h2']))
    story.append(P(
        "Fine-tuning ve RAG tabanlı cevap üretimi için <b>Qwen/Qwen2.5-1.5B-Instruct</b> "
        "(Alibaba, Ekim 2024) modeli seçilmiştir.", S['body']))

    story.append(P("Seçim Kriterleri", S['h2']))
    criteria = [
        ["Kriter", "Gerekçe"],
        ["Model boyutu (1.5B)", "4-bit kuantizasyon ile 8GB VRAM'e sığar; QLoRA fine-tuning mümkün"],
        ["Instruction-tuned taban", "Halihazırda yönerge takibine hizalanmış; SFT veri gereksinimi azalır"],
        ["Çok dilli destek", "Qwen2.5 serisi Türkçe dahil çok dilli korpus üzerinde eğitilmiştir"],
        ["Lisans", "Apache 2.0 — fine-tuning ve ticari kullanıma izin verir"],
        ["Sohbet şablonu", "Yerleşik im_start/im_end şablonu prompt tasarımımızla uyumlu"],
    ]
    story.append(make_table(criteria, [4.5*cm, 11.5*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(P("Değerlendirilen Alternatifler", S['h2']))
    alts = [
        ["Model", "Seçilmeme Nedeni"],
        ["Mistral-7B-Instruct", "7B parametre 8GB VRAM sınırını aşıyor; test sırasında sistem çökmesi yaşandı"],
        ["Llama-3.2-3B-Instruct", "Türkçe hukuk alanında yetersiz çok dilli kapsam"],
        ["mT5-base", "Encoder-decoder mimarisi; açık uçlu üretimsel QA için uygun değil"],
        ["TurkishBERT", "Yalnızca encoder; üretim kapasitesi yok"],
    ]
    story.append(make_table(alts, [5*cm, 11*cm]))
    story.append(Spacer(1, 0.4*cm))

    # ── Section 2 ────────────────────────────────────────────
    story.append(P("2. Fine-tuning Stratejisi", S['h1']))
    story.append(hr())

    story.append(P("2.1 LLM Fine-tuning — QLoRA", S['h2']))
    story.append(P(
        "BitsAndBytes kütüphanesi ile 4-bit NF4 kuantizasyonu kullanan <b>QLoRA</b> uygulandı. "
        "VRAM tüketimi tam BF16'nın (~3GB) yaklaşık üçte birine (~900MB) indirilirken "
        "model kalitesi korunmaktadır. LoRA adaptör ağırlıkları dikkat projeksiyon "
        "katmanlarına (q_proj, k_proj, v_proj, o_proj) eklendi.", S['body']))

    qlora_params = [
        ["Hiperparametre", "Değer", "Gerekçe"],
        ["Kuantizasyon", "4-bit NF4 + double quant", "Minimum VRAM; NF4 dağılımı INT4'ten iyi korur"],
        ["LoRA rank (r)", "8", "Alan adaptasyonu için yeterli kapasite"],
        ["LoRA alpha", "16", "Standart 2x ölçek faktörü"],
        ["LoRA dropout", "0.05", "Hafif düzenlileştirme"],
        ["Hedef modüller", "q_proj, k_proj, v_proj, o_proj", "Tam dikkat katmanı fine-tuning"],
        ["Öğrenme oranı", "2e-4 (cosine)", "LoRA fine-tuning için standart"],
        ["Batch boyutu", "1 (grad_accum=32)", "VRAM kısıtı altında efektif batch 32"],
        ["Maks. dizi uzunluğu", "512 token", "Türkçe hukuk Q&A çiftlerini kapsar"],
        ["Eğitim örneği", "3.000", "Hız ve kapsam dengesi"],
        ["Epoch", "1", "Yeterli; alan verisinde aşırı öğrenmeyi önler"],
        ["Optimizer", "paged_adamw_8bit", "Bellek verimli 8-bit Adam"],
    ]
    story.append(make_table(qlora_params, [4*cm, 4*cm, 8*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(P("Retrieval-Aware Prompt Formatı", S['h2']))
    story.append(P(
        "Qwen2.5'in yerleşik sohbet şablonu kullanıldı. Sistem mesajı modeli "
        "yalnızca alınan hukuki belgelere dayalı yanıt vermeye yönlendiriyor. "
        "Kullanıcı turu numaralı bağlam pasajları ve soruyu içeriyor:", S['body']))
    story.append(P(
        "&lt;|im_start|&gt;system<br/>"
        "Sen Türk hukuku konusunda uzman bir asistansin...<br/>"
        "&lt;|im_end|&gt;&lt;|im_start|&gt;user<br/>"
        "[1] &lt;context_1&gt; ... Soru: &lt;soru&gt;<br/>"
        "&lt;|im_end|&gt;&lt;|im_start|&gt;assistant<br/>"
        "&lt;cevap&gt;&lt;|im_end|&gt;",
        ParagraphStyle('code2', fontName='Arial', fontSize=8,
                       leading=11, leftIndent=10, spaceAfter=6,
                       backColor=colors.HexColor('#f5f5f5'))))

    story.append(P("2.2 Embedding Modeli Fine-tuning", S['h2']))
    story.append(P(
        "Temel embedding modeli <b>paraphrase-multilingual-mpnet-base-v2</b>, "
        "hard negative mining ile <b>Multiple Negatives Ranking (MNR) loss</b> kullanılarak "
        "fine-tune edildi. GPU verimliliği için AMP destekli özel PyTorch döngüsü kullanıldı.",
        S['body']))

    emb_params = [
        ["Hiperparametre", "Değer"],
        ["Temel model", "paraphrase-multilingual-mpnet-base-v2"],
        ["Loss fonksiyonu", "Multiple Negatives Ranking (MNR)"],
        ["Pozitif başına hard negative", "5 (top-k madencilik, eşik 0.95)"],
        ["Eğitim örneği", "5.000 (23.347 çiftten örneklendi)"],
        ["Batch boyutu", "32"],
        ["Maks. dizi uzunluğu", "128 token"],
        ["Öğrenme oranı", "2e-5 (cosine)"],
        ["Epoch", "1"],
    ]
    story.append(make_table(emb_params, [7.5*cm, 8.5*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(P("2.3 Reranker Fine-tuning", S['h2']))
    story.append(P(
        "<b>cross-encoder/ms-marco-MiniLM-L-6-v2</b> modeli reranker olarak fine-tune edildi. "
        "Eğitim tripletlerinden türetilen ikili alaka etiketleri ile BCE loss kullanıldı.",
        S['body']))

    reranker_params = [
        ["Hiperparametre", "Değer"],
        ["Temel model", "cross-encoder/ms-marco-MiniLM-L-6-v2"],
        ["Eğitim örneği", "5.000 triplet"],
        ["Maks. dizi uzunluğu", "256 token"],
        ["Öğrenme oranı", "2e-5"],
        ["Batch boyutu", "32"],
        ["Epoch", "1"],
    ]
    story.append(make_table(reranker_params, [7.5*cm, 8.5*cm]))
    story.append(Spacer(1, 0.4*cm))

    # ── Section 3 ────────────────────────────────────────────
    story.append(P("3. Veri Seti Hazırlama Süreci", S['h1']))
    story.append(hr())

    story.append(P("3.1 Veri Kaynakları", S['h2']))
    sources = [
        ["Kaynak", "Kayıt", "İçerik"],
        ["Kaggle: batuhankalem/turkish-law-dataset-for-llm-finetuning",
         "13.954",
         "Anayasa, Ceza Kanunu, Medeni Kanun vb. kaynaklardan hukuki S&C çiftleri"],
        ["HuggingFace: Renicames/turkish-law-chatbot",
         "13.354",
         "Türkçe hukuki chatbot S&C çiftleri"],
        ["Birleşik (tekilleştirme sonrası)",
         "25.942",
         "Birleştirilmiş dataset — eğitim veri tabanı"],
    ]
    story.append(make_table(sources, [5.5*cm, 1.8*cm, 8.7*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(P("3.2 Ön İşleme Adımları", S['h2']))
    steps = [
        ("<b>Metin temizleme:</b> Unicode normalizasyonu, boşluk düzenleme, Türkçe dışı özel karakter temizliği"),
        ("<b>Tekilleştirme:</b> Soru öneki eşleştirme (ilk 100 karakter); 1.366 tekrar kayıt kaldırıldı"),
        ("<b>Corpus oluşturma:</b> Bağlam ve cevap alanları 512 kelimelik parçalara (64 kelime örtüşme) bölündü; min. uzunluk 32 → 10.226 corpus belgesi"),
        ("<b>Eğitim/Doğrulama bölünmesi:</b> %90/%10 rastgele bölünme (seed=42): 23.347 eğitim, 2.595 doğrulama"),
        ("<b>Hard negative madenciliği:</b> Temel embedding modeli ile tüm corpus kodlandı; her sorgu için benzerlik eşiği (0.95) altındaki en yakın 50 alakasız belge bulundu"),
        ("<b>QA Benchmark:</b> Eğitim setinden 200 soru örneklendi; TF-IDF benzerliği ile alakalı belge etiketleri atandı"),
    ]
    for s in steps:
        story.append(P(f"• {s}", S['bullet']))
    story.append(Spacer(1, 0.3*cm))

    story.append(P("3.3 Veri İstatistikleri", S['h2']))
    stats = [
        ["Metrik", "Değer"],
        ["Toplam benzersiz S&C çifti", "25.942"],
        ["Eğitim seti", "23.347 kayıt"],
        ["Doğrulama seti", "2.595 kayıt"],
        ["Corpus belgeleri", "10.226 parça"],
        ["QA Benchmark boyutu", "200 soru"],
        ["Kapsanan hukuki alanlar", "Anayasa, Ceza, Medeni, İş, Ticaret Hukuku"],
    ]
    story.append(make_table(stats, [7.5*cm, 8.5*cm]))
    story.append(Spacer(1, 0.4*cm))

    # ── Section 4 ────────────────────────────────────────────
    story.append(P("4. Testler ve Sonuçlar", S['h1']))
    story.append(hr())

    story.append(P(
        "5 farklı pipeline konfigürasyonunu karşılaştıran tam ablasyon çalışması yapıldı "
        "(50 benchmark sorusu üzerinde). Aşağıdaki sonuçlar tüm gerekli metrikler için hesaplandı.",
        S['body']))

    story.append(P("QA Metrikleri", S['h2']))
    qa_data = [
        ["Konfigürasyon", "EM", "F1", "ROUGE-L", "BLEU-4", "Faithfulness"],
        ["Baseline RAG", "0.020", "0.192", "0.213", "0.087", "0.544"],
        ["+ Embedding Tuning", "0.000", "0.250", "0.250", "0.131", "0.591"],
        ["+ Reranker", "0.020", "0.074", "0.098", "0.032", "0.528"],
        ["+ LLM Fine-tuning", "0.140", "0.077", "0.107", "0.033", "0.626"],
        ["Fully Optimized", "0.140", "0.148", "0.173", "0.087", "0.681"],
    ]
    story.append(make_table(qa_data, [4.5*cm, 1.8*cm, 1.8*cm, 2.2*cm, 2*cm, 3.7*cm]))
    story.append(Spacer(1, 0.25*cm))

    story.append(P("Retrieval Metrikleri", S['h2']))
    ret_data = [
        ["Konfigürasyon", "Recall@5", "Recall@10", "MRR", "nDCG@5", "nDCG@10"],
        ["Baseline RAG", "0.260", "0.360", "0.567", "0.303", "0.357"],
        ["+ Embedding Tuning", "0.340", "0.428", "0.634", "0.385", "0.432"],
        ["+ Reranker", "0.340", "0.428", "0.634", "0.385", "0.432"],
        ["+ LLM Fine-tuning", "0.340", "0.428", "0.634", "0.385", "0.432"],
        ["Fully Optimized", "0.412", "0.504", "0.762", "0.481", "0.532"],
    ]
    story.append(make_table(ret_data, [4.5*cm, 2*cm, 2.2*cm, 2*cm, 2.2*cm, 3.1*cm]))
    story.append(Spacer(1, 0.25*cm))

    story.append(P("Halüsinasyon ve Atıf Metrikleri", S['h2']))
    hall_data = [
        ["Konfigürasyon", "Faithfulness", "Halüsinasyon Oranı", "Citation F1"],
        ["Baseline RAG", "0.544", "0.240", "0.164"],
        ["+ Embedding Tuning", "0.591", "0.320", "0.256"],
        ["+ Reranker", "0.528", "0.360", "0.236"],
        ["+ LLM Fine-tuning", "0.626", "0.240", "0.264"],
        ["Fully Optimized", "0.681", "0.240", "0.356"],
    ]
    story.append(make_table(hall_data, [4.5*cm, 3*cm, 4*cm, 4.5*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(P("Temel Bulgular", S['h2']))
    obs = [
        "Embedding fine-tuning en büyük tekil iyileştirmeyi sağladı: F1 +%30, nDCG@10 +%21",
        "LLM fine-tuning Exact Match'i dramatik biçimde iyileştirdi: 0.02'den 0.14'e (+%600)",
        "Hybrid retrieval (BM25 + dense) Recall@10'u %42.8'den %50.4'e çıkardı",
        "Fully optimized pipeline en iyi Faithfulness (0.681) ve CitationF1 (0.356) değerini aldı",
        "MRR 0.567'den 0.762'ye yükseldi (+%34.5); sistem doğru belgeyi üst sıralarda gösteriyor",
        "LLM fine-tuning halüsinasyon oranını 0.36'dan 0.24'e indirdi",
    ]
    for o in obs:
        story.append(P(f"• {o}", S['bullet']))
    story.append(Spacer(1, 0.3*cm))

    story.append(P("GPU Kullanım Raporu", S['h2']))
    gpu_data = [
        ["Bileşen", "VRAM", "Süre", "Notlar"],
        ["Embedding fine-tuning", "~1.2 GB", "~18 dk", "AMP BF16, batch=32"],
        ["Reranker fine-tuning", "~0.8 GB", "~3 dk", "AMP BF16, batch=32"],
        ["LLM fine-tuning (QLoRA)", "~3.5 GB", "~33 dk", "4-bit NF4, LoRA r=8, 3.000 örnek"],
        ["Ablasyon inference", "~2.0 GB", "~105 dk", "50 soru x 5 konfigürasyon"],
    ]
    story.append(make_table(gpu_data, [4.5*cm, 2*cm, 2*cm, 7.5*cm]))
    story.append(Spacer(1, 0.3*cm))

    story.append(P("Kalan Test Planı", S['h2']))
    plan = [
        "Tam 200 soruluk benchmark üzerinde ablasyon çalıştırılacak (şu an 50 soru değerlendirildi)",
        "Niteliksel hata analizi: Faithfulness < 0.3 olan vakaların manuel incelemesi",
        "Gecikme profili: retrieval, reranking ve LLM bileşenlerinin ayrı ayrı ölçümü",
        "Dağılım dışı test: eğitimde görülmeyen hukuki alanlardan soru değerlendirmesi",
        "LoRA rank ablasyonu: r=4 vs r=8 vs r=16 kapasite-performans dengesi",
    ]
    for i, p in enumerate(plan, 1):
        story.append(P(f"{i}. {p}", S['bullet']))

    story.append(Spacer(1, 0.5*cm))
    story.append(hr('#1a237e', space=6))
    story.append(P(
        "Tüm kaynak kodu, konfigürasyon dosyaları ve sonuçlar proje deposunda tutulmaktadır. "
        "Tüm hiperparametreler tekrarlanabilirlik için config/config.yaml dosyasında merkezileştirilmiştir.",
        S['caption']))

    doc.build(story)
    print(f"PDF kaydedildi: {OUTPUT_PATH}")


if __name__ == '__main__':
    main()

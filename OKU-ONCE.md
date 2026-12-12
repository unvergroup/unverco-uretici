# 🏭 UNVERCO ÜRETİCİ — Dijital Ürün Kusursuz Üretim Sistemi

**Versiyon:** v1 (12 Aralık 2026 — urun-01 Planner'da doğrulandı)
**Amaç:** Her yeni dijital ürün (planner, workbook, template, vb.) için tek komutla üreten, test eden, paketleyen eksiksiz sistem.
**Standart:** Hiçbir ürün 10-adım pipeline'ı geçmeden Etsy'ye yüklenmez.

---

## 📂 Bu klasör ne içeriyor?

```
UNVERCO-URETICI/
├── OKU-ONCE.md               ⬅️ Buradasınız. Başlangıç rehberi.
├── pipeline/                 Sistemin kalbi: 11 Python scripti
│   ├── release.py            🎯 TEK KOMUT WRAPPER (7 adım zinciri)
│   ├── build.py              1 PDF üretir
│   ├── build_all.py          Matris: tüm kombinasyonlar
│   ├── calendar_helper.py    Takvim matematiği (leap year, Sun-first)
│   ├── upgrade_pdf_version.py PDF 1.4 → 1.5 (Type3 font uyumu)
│   ├── post_process.py       Metadata UTF-8 + bookmark
│   ├── finalize_pdfs.py      XMP + /Lang + linearize
│   ├── qa_planner.py         🔍 11-kontrol iç QA
│   ├── independent_check.py  🏅 pdfcpu + veraPDF + qpdf (3 bağımsız)
│   ├── package_etsy.py       📦 ZIP + README + lisans
│   └── verify_zip.py         ✅ Manifest + 20 MB kontrol
│
├── template-ornek/           Şablon örnekleri (urun-01'den)
│   ├── template.html         Jinja2 ana şablon
│   ├── README.txt            Alıcı için 5 dilli kullanım + lisans
│   └── FONTS_LICENSE.txt     SIL OFL 1.1 tam metin + attribution
│
├── locales-ornek/            5 dil JSON (en/de/fr/es/tr)
│   ├── en.json               İngilizce
│   ├── de.json               Almanca (months_abbr: Jan/Feb/Mär/.../Dez)
│   ├── fr.json               Fransızca
│   ├── es.json               İspanyolca
│   └── tr.json               Türkçe (months_abbr: Oca/Şub/Mar/.../Ara)
│
├── themes-ornek/             4 tema CSS + gömülü fontlar
│   ├── 01-cream-gold.css
│   ├── 02-blush-rosegold.css
│   ├── 03-sage-gold.css
│   ├── 04-navy-silver.css
│   └── embedded_fonts.css    (1.4 MB base64 WOFF2 — Playfair/Cormorant/Inter)
│
├── araclar-ref/              (Boş — araçlar _tools/ içinde)
│
└── belgeler/
    ├── araclar-kurulum.md    pdfcpu + Java + veraPDF nasıl kurulur
    ├── nasil-kullanilir.md   Yeni ürün için adım adım rehber
    └── pipeline-detay.md     Her adımın ne yaptığı, çıktıları, FAIL durumları
```

---

## 🚀 Hızlı başlangıç (yeni ürün için)

### 1. Yeni ürün klasörü oluştur
```powershell
mkdir "C:/Users/hp/Desktop/UNVERCO/UNVERCO ARGE/urun-02-{isim}"
cd "C:/Users/hp/Desktop/UNVERCO/UNVERCO ARGE/urun-02-{isim}"
```

### 2. Pipeline scriptlerini kopyala
```powershell
Copy-Item "C:/Users/hp/Desktop/UNVERCO/UNVERCO-URETICI/pipeline/*" .
```

### 3. Şablonu uyarla
- `template.html` → yeni ürüne göre uyarla (header, bölümler)
- `locales-ornek/` → 5 dilin JSON'larını kopyala, çevirileri değiştir
- `themes-ornek/` → tema CSS'leri kopyala
- `calendar_helper.py` → takvim ürünü değilse kaldır/değiştir

### 4. Spec yaz
`spec.md` (ürün iddiası + Etsy limitleri + platform). Örnek içerik `belgeler/nasil-kullanilir.md` içinde.

### 5. Tek komut
```powershell
python release.py
```

Pipeline 7 adımı sırayla çalıştırır. İlk FAIL'de durur.

### 6. 20-ajan AI audit (YZ Kapısı)
Pipeline sonrası Claude Code oturumunda:
> "YZ Kapısı 5 tur × 4 ajan ile audit yap"

---

## 🏆 Doğrulama katmanları

```
1️⃣ Pre-build assert    İddia-kod uyumu (Python assert)
2️⃣ İç QA (11 kontrol)  structure/metadata/fonts/bookmarks/hyperlinks/
                        page_size/page_count/file_size/year_isolation/
                        lang_leak/tr_chars
3️⃣ pdfcpu              ISO 32000 strict/relaxed
4️⃣ veraPDF             PDF Association (EU arşiv) — parse mode
5️⃣ qpdf                Yapısal (pikepdf)
6️⃣ ZIP manifest        README + lisans + 4 PDF kontrol
7️⃣ 20-ajan AI audit    5 tur × 4 farklı AI model
8️⃣ Üçlü AI (fallback)  Sonnet + Nemotron + Opus tutarlılık
```

---

## 🧠 Kalıcı hafıza (Claude Code memory)

Bu sistem Claude'un hafızasında kalıcıdır:
- `kusursuz-dijital-urun-pipeline.md` — 10-adım zorunlu kural
- `uclu-ust-duzey-denetim-yontemi.md` — 3+ AI denetim
- `tek-seferde-hatasiz-yayin-kapisi.md` — Bulgu → kod → kapı

Yeni oturumda Claude otomatik bilir.

---

## 🎯 urun-01 Planner başarı metrikleri (12 Ara 2026)

```
✅ 240/240 PDF iç QA (11 kontrol)
✅ 240/240 pdfcpu (ISO 32000)
✅ 240/240 veraPDF (PDF Association)
✅ 240/240 qpdf (yapı)
✅ 60/60 ZIP manifest doğrulama
✅ 20 AI ajan audit — tüm bulgular elendi/uygulandı
✅ 5 dil × 4 tema × 4 format × 3 yıl = 240 PDF
✅ Etsy 20 MB sınırı altında (16-19 MB)
✅ GoodNotes/Notability/Xodo/Adobe/Preview/Web/Print/PWA uyumlu
```

---

## ⚠️ Kurallar (ihlal edilmez)

1. **Hiçbir ürün pipeline'ı geçmeden Etsy'ye yüklenmez.**
2. **FAIL noktasında durulur**, bir sonraki adım yok. Düzeltilip baştan.
3. **Üçlü AI denetimi template seviyesinde zorunlu** — iddia-kod tutarsızlığı önceden yakalanır.
4. **Her ürün spec.md ile başlar** — iddialar kod içinde assert ile pin'lenir.
5. **Bağımsız 3 araç (pdfcpu + veraPDF + qpdf)** teknik doğrulamanın son sözüdür.

---

## 📞 Destek
- E-posta: unvergrp@gmail.com (sadece UNVERCO projelerine özel)
- OmniRoute (YZ Kapısı): `C:/Users/hp/Desktop/unver group gpt/YZ_KAPISI_OmniRoute.md`
- CLAUDE.md kök: `C:/Users/hp/Desktop/UNVERCO/CLAUDE.md`

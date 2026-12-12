# ⚙️ Pipeline Detay — Her Adım Ne Yapar

`release.py` zincir halinde 7 adımı sırayla çalıştırır.
FAIL noktasında durur ve kullanıcıya hangi adım/hangi kontrol bildirir.

---

## Adım 1 — BUILD (`build_all.py`)

**Giriş:** `template.html`, `locales/*.json`, `themes/*.css`, `calendar_helper.py`
**Çıkış:** `output/UNVERCO-Planner-{theme}-{lang}-{year}-{format}.pdf` × N

Jinja2 template + Playwright chromium PDF export.
ProcessPoolExecutor 4 worker, paralel.
Tahmini süre: 240 PDF için ~14 dk.

**FAIL durumları:**
- Font dosyası bulunamadı → `themes/embedded_fonts.css` kontrol
- Locale key eksik → `KeyError`, ilgili JSON'a ekle
- Playwright chromium kurulu değil → `python -m playwright install chromium`

---

## Adım 2 — UPGRADE (`upgrade_pdf_version.py`)

**Giriş:** `output/*.pdf` (PDF 1.4)
**Çıkış:** Aynı dosyalar, PDF 1.5

Chromium default PDF 1.4 üretir. Type3 fontlar PDF 1.5 gerektirir.
pdfcpu strict mode geçmesi için bu adım şart.

pikepdf ile `pdf.save(path, min_version="1.5")`.
Tahmini süre: 2 dk.

**FAIL durumları:**
- `allow_overwriting_input=True` gerek → kod içinde var
- Disk full → yer aç

---

## Adım 3 — POST (`post_process.py`)

**Giriş:** PDF 1.5 dosyalar
**Çıkış:** Aynı dosyalar + UTF-8 metadata + 18 bookmark

Her PDF için:
- `/Title`: Lokalize (örn. "Hepsi Bir Arada Planlayıcı 2026")
- `/Author`: UNVERCO
- `/Creator`, `/Producer`: UNVERCO Planner Builder
- `/Subject`, `/Keywords`: SEO
- Outline: Cover, Year Overview, Monthly {year} + 12 ay, Habits, Budget, Focus

Tahmini süre: 3-5 dk.

**FAIL durumları:**
- "author missing UNVERCO; creator leaks Chromium" → script atlamış, tek tek çalıştır
- Encoding bozuk (`�`) → `pypdf` writer UTF-8 default, Python'un stdout cp1254 wrap'i gerek

---

## Adım 4 — FINALIZE (`finalize_pdfs.py`)

**Giriş:** Post-process'li PDF
**Çıkış:** Aynı dosyalar + XMP + /Lang + linearize

- XMP `dc:language`: en-US / de-DE / fr-FR / es-ES / tr-TR
- PDF root `/Lang`: aynı code (PDF 1.7 §10.9 — accessibility + search)
- Linearize: ilk sayfa hızlı açılır (`pdf.save(path, linearize=True)`)

Tahmini süre: 2-3 dk.

**FAIL durumları:**
- XMP namespace eksik → pikepdf `open_metadata()` otomatik halleder
- Linearize `qpdf` motor hata → PDF yapısı bozuk, upgrade adımına dön

---

## Adım 5 — QA (`qa_planner.py`)

**Giriş:** Finalize edilmiş PDF
**Çıkış:** `qa_report.json` + per-PDF skor (0-100)

11 kontrol:
```
1. structure       pikepdf.open → pdf_version, len(pages)
2. metadata        Title/Author/Creator/Subject/Keywords (UTF-8)
3. fonts           İlk 5 sayfa, unembedded font var mı
4. bookmarks       Outline items ≥ 12
5. hyperlinks      Annotation count ≥ 300
6. page_size       Format expected dims (A4=595×842pt, Letter=612×792pt, iPad=1215×1620pt, A5=420×595pt)
7. page_count      ≥ 400 sayfa
8. file_size       < 19 MB (Etsy 20 MB sınırının 1 MB altı)
9. year_isolation  Sample daily pages → başka yıl içerik yok
10. lang_leak      TR'de "Dec" yok, DE'de "May" yok (dil kirliliği)
11. tr_chars       TR PDF'de ş/ğ/ı/ö/ç/ü var
```

FAIL varsa sonraki adım çalıştırılmaz.

Tahmini süre: 2-3 dk (240 PDF).

---

## Adım 6 — INDEP (`independent_check.py`)

**Giriş:** QA'yı geçmiş PDF
**Çıkış:** `indep_report.json` — 3 bağımsız araç raporu

Üç farklı dünya-standart aracı:
- **pdfcpu** (Go) → `pdfcpu validate -m relaxed` (ISO 32000)
- **veraPDF** (Java, PDF Association) → `--off --format text` (parse-only)
- **qpdf** (C++, pikepdf) → yapı doğrulama

Her biri farklı amaçla test eder. Üçünden de OK = PDF kusursuz.

Tahmini süre: 3-5 dk.

**FAIL durumları:**
- pdfcpu "unsupported Type3 PDF 1.4" → upgrade adımı atlanmış
- veraPDF "parse error" → PDF yapısı bozuk, baştan build
- qpdf "incompatible xref" → linearize sonrası hata

---

## Adım 7 — PACKAGE (`package_etsy.py`)

**Giriş:** 240 PDF
**Çıkış:** `dist/UNVERCO-Planner-{theme}-{lang}-{year}.zip` × 60

Her ZIP:
- 4 format PDF (iPad, A4, A5, Letter)
- README.txt (5 dilli)
- FONTS_LICENSE.txt (OFL 1.1 tam metin)

ZIP boyutu kontrol: 20 MB üstü varsa OVER-ETSY sayılır.

Tahmini süre: 1-2 dk.

---

## Adım 8 — VERIFY (`verify_zip.py`)

**Giriş:** `dist/*.zip`
**Çıkış:** Terminal raporu

Her ZIP için:
- README var mı
- FONTS_LICENSE var mı
- En az 4 PDF var mı
- Toplam < 20 MB mı

60/60 OK = ÜRÜN YAYINA HAZIR.

---

## 🧯 FAIL anında ne yapılır

1. Pipeline duruyor — çıktıyı oku, hangi adım, hangi kontrol
2. Problemi çöz (kaynak kod, locale, template)
3. Sadece gereken adımdan baştan:
```powershell
python release.py --from qa      # QA'dan baştan
python release.py --from indep   # Bağımsız denetimden baştan
python release.py --skip-build   # Build atla, kalanı çalıştır
python release.py --only post    # Sadece 1 adım
```

4. Tüm adımlar OK → `dist/` → Etsy yükle.

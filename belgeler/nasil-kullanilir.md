# 📘 Yeni Dijital Ürün Nasıl Yapılır — Adım Adım

Her yeni ürün (urun-02, urun-03 …) için tekrarlanabilir rehber.

---

## 🎬 ADIM 0 — Spec yaz (`spec.md`)

Hiçbir kod yazmadan önce ürünün ne iddia ettiğini sabitle:

```markdown
# urun-02 — {Ürün Adı}

## İddialar
- Tema: 4 (Cream-Gold, Blush-RoseGold, Sage-Gold, Navy-Silver)
- Dil: 5 (EN, DE, FR, ES, TR)
- Format: 4 (iPad 1620×2160, A4, A5, Letter)
- Yıl/Varyant: X
- Toplam PDF: X
- Her PDF sayfa sayısı: X

## Etsy sınırları
- Max 20 MB/dosya
- Max 5 dosya/listing
- Varyant seçimi: X / Y

## Platform iddiaları
- iPad GoodNotes 6, Notability, Noteshelf
- Android Xodo, Flexcil
- Windows Adobe / Edge
- macOS Preview
- Yazdırılabilir (A4/A5/Letter)

## Rakip matrisi (phenixdigital vb.)
| Özellik | Rakip | Bizde | Durum |
|---|---|---|---|
| Hyperlinked | ✓ | ✓ | OK |
| ... | ... | ... | ... |
```

---

## 🎬 ADIM 1 — Klasör yapısı

```powershell
cd "C:/Users/hp/Desktop/UNVERCO/UNVERCO ARGE"
mkdir urun-02-{isim}
cd urun-02-{isim}
```

Pipeline dosyalarını kopyala:
```powershell
Copy-Item "../../UNVERCO-URETICI/pipeline/*.py" .
```

Örnek şablonları kopyala:
```powershell
Copy-Item "../../UNVERCO-URETICI/template-ornek/template.html" .
Copy-Item "../../UNVERCO-URETICI/template-ornek/README.txt" .
Copy-Item "../../UNVERCO-URETICI/template-ornek/FONTS_LICENSE.txt" .
mkdir locales; Copy-Item "../../UNVERCO-URETICI/locales-ornek/*.json" locales/
mkdir themes; Copy-Item "../../UNVERCO-URETICI/themes-ornek/*.css" themes/
mkdir output dist
```

---

## 🎬 ADIM 2 — Şablonu ürüne göre uyarla

### `template.html`
- Başlıklar → ürün adına göre
- Bölümler → ürün yapısına göre
- Hyperlink'ler internal (`href="#id"`)
- CSS format media rules korunur (`body.size-ipad`, `body.size-a4`, …)

### `locales/*.json`
Zorunlu anahtarlar:
```json
{
  "cover_title": "...",
  "whats_inside": "...",
  "months": ["...", ...],
  "months_abbr": ["Jan", ...],
  "days": ["Sunday", ...],
  "theme_label": "...",
  "theme_names": { "01-cream-gold": "...", ... }
}
```

### `themes/*.css`
- 4 tema (urun-01'den kopyala)
- `embedded_fonts.css` değişmez (zaten base64 embedded WOFF2)

---

## 🎬 ADIM 3 — Takvim matematiği (opsiyonel)

Ürün takvim tabanlı ise `calendar_helper.py` kullanılır.
Değilse → bu dosyayı sil, template'de `cal.*` referanslarını değiştir.

---

## 🎬 ADIM 4 — Pre-build assert

`build_all.py` başlangıcına ekle (iddia-kod pin):
```python
from calendar_helper import build_year_context

# Spec iddiası: 3 yıl, her yıl için beklenen gün sayısı
EXPECTED = {2026: 365, 2027: 365, 2028: 366}
for year, expected_days in EXPECTED.items():
    cal = build_year_context(year, {"months": [...], "days": [...], "months_abbr": [...]})
    assert cal["total_days"] == expected_days, \
        f"İddia-kod tutarsızlığı: {year} iddia {expected_days}, kod {cal['total_days']}"
```

---

## 🎬 ADIM 5 — Tek komut

```powershell
python release.py
```

Zincir:
```
build → upgrade → post → finalize → qa → indep → package → verify
```

FAIL'de durur. Hata mesajı gösterir. Düzelt, baştan çalıştır.

---

## 🎬 ADIM 6 — 20-ajan AI audit

Claude Code oturumunda:
> "YZ Kapısı 5 tur × 4 ajan ile urun-02'yi denetlet"

Claude otomatik:
1. 5 boyut × 4 farklı AI model (Nemotron, Sonnet, GPT-OSS, Haiku)
2. Toplam 20 bağımsız audit
3. Opus false positive'leri eler
4. Gerçek bulguları uygular

---

## 🎬 ADIM 7 — Etsy'ye yükle

`dist/*.zip` klasöründeki ZIP'ler hazır. Her ZIP:
- 4 PDF (iPad, A4, A5, Letter)
- README.txt (5 dil + platform + lisans)
- FONTS_LICENSE.txt (OFL)
- 16-19 MB (Etsy 20 MB sınırı altında)

---

## 🎬 ADIM 8 — Commit

```powershell
git add .
git commit -m "urun-02: {özet açıklama}

Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>"
git push
```

---

## ❓ SIK SORULAN HATALAR

### "pdfcpu strict FAIL: PDF 1.4 Type3 font"
→ `upgrade_pdf_version.py` çalışmamış veya atlanmış. Pipeline'ı baştan çalıştır.

### "lang_leak FAIL: TR PDF contains Dec"
→ Şablonda strftime İngilizce ay kullanmış. `calendar_helper.py` `months_abbr` kullanmalı.

### "veraPDF FAIL: PDF/A-1b"
→ veraPDF'i `--off` modunda kullan (parse-only), PDF/A flavor değil.

### "ZIP > 20 MB"
→ PDF'leri optimize et: `pdfcpu optimize`, görsel downsampling.

### "GoodNotes bookmarks görünmüyor"
→ Bookmarks `/Fit` + `/GoTo` olmalı. `post_process.py` doğru yapar.

### "iPad'de ZIP açılmıyor"
→ Etsy 5-file alternatif: ZIP yerine 4 PDF loose yükle, README'yi listing description'a koy.

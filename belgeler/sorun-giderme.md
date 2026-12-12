# 🧯 Sorun Giderme & Kayıtlı Çözümler

Oturum deneyimlerinden kazanılan sorunlar ve çözümleri.

## Build / Üretim

### Hata: Jinja2 datetime complexity
**Sebep:** Template içinde `dt - cal.days[0].date_iso|string|replace('-','')|int` gibi karmaşık ifadeler.
**Çözüm:** Tüm hesaplamaları `calendar_helper.py` içinde yap, template sadece dict okur.

### Hata: `AttributeError: 'dict' object has no attribute 'year'`
**Sebep:** calendar_helper doy_to_week lookup'ta dict vs obj karışık.
**Çözüm:** `wd["in_year"]` (dict) tutarlı erişim.

### Hata: Monthly grid cell→day link kopuk
**Çözüm:** `mo.first_doy` kullan, template `day_doy = mo.first_doy + cell - 1`.

## Encoding / Windows

### Hata: `UnicodeEncodeError: 'charmap' codec` (cp1254)
**Sebep:** Windows terminal `✓` (✓), `✗` (✗), `↑` (↑) karakterlerini encode edemez.
**Çözüm:** Script başına:
```python
import sys, io
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
```

## Metadata / Bookmark

### Hata: Metadata UTF-8 bozuk (`Ayl?k Planlay?c?`)
**Sebep:** Chromium `/Info` dict'ini Windows-1252 encode eder.
**Çözüm:** `post_process.py` ile pypdf kullanarak metadata yeniden yaz.

### Hata: Bookmark 0 items
**Sebep:** Chromium outline üretmez.
**Çözüm:** `post_process.py` ay sayfalarını text ile tarar + outline items ekler.

### Hata: pikepdf 10.18.4 `pdf.check()` yok
**Çözüm:** Yerine `pdf.pdf_version` ve `len(pdf.pages)` eriş (parse trigger).

### Hata: DE title case mismatch
**Sebep:** `"Monatsplaner 2026"` ⊄ `["Planner","Planer"]` (case-sensitive).
**Çözüm:** Her iki tarafı `.lower()`.

## Font / Render

### Hata: Font yarım embedded (iPad 1/2, A4 1/4)
**Sebep:** Chromium network fetch ettiği fontları her sayfaya tam embed etmiyor.
**Çözüm:** Google Fonts WOFF2'leri base64 inline embed et. `themes/embedded_fonts.css` + `template.html` link değişimi.

### Hata: Dil kirliliği (TR PDF'de "28 Dec")
**Sebep:** `strftime('%d %b')` İngilizce ay kısaltması.
**Çözüm:** Locale JSON'una `months_abbr` ekle, `calendar_helper.py`'de kullan.

## PDF Validation

### Hata: pdfcpu strict "Type3 FontDescriptor unsupported in version 1.4"
**Sebep:** Chromium PDF 1.4 üretiyor, Type3 font PDF 1.5 gerektirir.
**Çözüm:** `upgrade_pdf_version.py` ile PDF 1.4→1.5 (`pdf.save(path, min_version="1.5")`).

### Hata: veraPDF `FAIL 1b` (PDF/A-1b)
**Sebep:** Biz PDF/A üretmiyoruz, normal PDF.
**Çözüm:** `--off` modunda çalıştır (parse-only, uyum kontrolü değil).

### Hata: pdfcpu validate "relaxed needs extension .pdf"
**Sebep:** Flag yanlış. Doğrusu `-m relaxed`, `-mode relaxed` değil.
**Çözüm:** `-m strict` ya da `-m relaxed`.

## QA

### Hata: lang_leak 36 FAIL (DE PDF'de "April" vs)
**Sebep:** DE ile EN ortak ay adları: April, August, September, November.
**Çözüm:** `LEAK_MAP["DE"]` sadece farklı aylar: January, February, March, May, June, July, October, December.

## Paketleme / Etsy

### Hata: ZIP > 20 MB
**Çözüm 1:** PDF'leri pdfcpu optimize ile küçült.
**Çözüm 2:** ZIP yerine 4 PDF loose yükle (Etsy 5 file limit).

### Hata: iPad'de alıcı ZIP açamıyor
**Çözüm:** Etsy listing'de 4 PDF'yi loose yükle (ZIP yerine), README'yi description'a koy.

## OmniRoute (YZ Kapısı)

### Hata: `siliconflow credits exhausted`
**Çözüm:** `unver/kalite` combo kullan (groq/gpt-oss-120b).

### Hata: `pollinations Quest balance 0`
**Çözüm:** Farklı model dene (`auto/fast`, `kilocode/openrouter/free`).

### Hata: `auto/best-free timeout`
**Çözüm:** İstem kısalt (<300 token system prompt).

### Hata: `siliconflow/Qwen Model disabled`
**Çözüm:** Combo'yu kullan: `unver/derin`, `unver/kalite`.

## Git / Commit

### Attribution zorunlu
Her commit sonunda:
```
Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>
```

### Secret dosyalar
`.claude/settings.local.json`, `.env`, `credentials.json` commit ETME.

## Genel

### Kural: FAIL noktasında devam etme
Pipeline FAIL verdiğinde sonraki adım çalıştırılmaz. İlk FAIL'in kök sebebi bulunup düzeltilmeden geçilmez.

### Kural: Üçlü AI minimum
Kritik ürün adımlarında tek ajan yetmez. En az 3 farklı AI (ya da 5 tur × 4 ajan) denetim.

### Kural: Proje hesap izolasyonu
UNVERCO = `unvergrp@gmail.com` hesabı. Diğer proje hesaplarıyla karıştırma.

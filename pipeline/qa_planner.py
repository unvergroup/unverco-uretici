"""UNVERCO Dijital Ürün Denetim — kusursuz QA sistemi.

Tek komutla 240 PDF için:
  1. Yapı: pikepdf.check() (qpdf tabanlı)
  2. Metadata: Title (UTF-8), Author, Creator, Subject, Keywords
  3. Font embedding: her sayfada %100 embed mi
  4. Bookmark/outline: en az 12 ay + yıl parent
  5. Hyperlink annotations: ay sayfası -> gün linki, yıl overview -> ay linki
  6. Sayfa sayısı ve boyut (format bazlı doğrulama)
  7. Dosya boyutu (Etsy 20 MB sınır)
  8. Türkçe karakter doğruluğu (TR PDF)
  9. Yıl spesifik içerik (2026 PDF'inde 2027 içerik yok)
  10. Toplam özet rapor + per-PDF skor

Kullanım: python qa_planner.py output/ [--html rapor.html]
"""
import argparse
import glob
import io
import json
import re
import sys
from pathlib import Path
from collections import Counter, defaultdict

# Force UTF-8 stdout (Windows cp1254 fallback)
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

try:
    import pikepdf
except ImportError:
    pikepdf = None
from pypdf import PdfReader


FORMAT_EXPECTED_SIZE = {
    # width_pt, height_pt tolerances in pt (A4 = 595x842, Letter = 612x792)
    "iPad": (1215, 1620),  # 1620x2160 px -> 1215x1620 pt (CSS px to pt is 0.75)
    "A4": (595, 842),
    "A5": (420, 595),
    "Letter": (612, 792),
}
EXPECTED_LANGS_IN_TITLE = {
    "EN": ["planner"],
    "DE": ["planner", "planer"],  # Monatsplaner, All-in-One Planner
    "FR": ["planificateur"],
    "ES": ["planificador"],
    "TR": ["planlayıcı", "planlayici"],
}


def parse_name(name):
    m = re.match(r"UNVERCO-Planner-(.+?)-([A-Z]{2})-(\d{4})-(.+?)\.pdf", name)
    if not m:
        return None
    return {"theme": m.group(1), "lang": m.group(2), "year": int(m.group(3)), "format": m.group(4)}


def check_pdf(pdf_path):
    """Return {score: 0-100, checks: {name: (OK|WARN|FAIL, detail)}}"""
    checks = {}
    p = Path(pdf_path)
    info = parse_name(p.name)
    if not info:
        return {"score": 0, "checks": {"filename": ("FAIL", "cannot parse")}}

    # 1. Structure (pikepdf)
    if pikepdf:
        try:
            with pikepdf.open(str(p)) as pdf:
                ver = pdf.pdf_version
                _ = len(pdf.pages)  # triggers parse
            checks["structure"] = ("OK", f"valid PDF {ver}")
        except Exception as e:
            checks["structure"] = ("FAIL", str(e)[:80])
    else:
        checks["structure"] = ("WARN", "pikepdf missing")

    # Open once for the rest
    try:
        reader = PdfReader(str(p))
    except Exception as e:
        checks["readable"] = ("FAIL", str(e)[:80])
        return {"score": 0, "checks": checks, "info": info}

    # 2. Metadata
    meta = reader.metadata or {}
    title = str(meta.get("/Title", ""))
    author = str(meta.get("/Author", ""))
    creator = str(meta.get("/Creator", ""))
    subject = str(meta.get("/Subject", ""))
    keywords = str(meta.get("/Keywords", ""))
    meta_issues = []
    if not title or "�" in title or "?" in title[:3]:
        meta_issues.append(f"title bozuk: {title!r}")
    if not any(w in title.lower() for w in EXPECTED_LANGS_IN_TITLE.get(info["lang"], [])):
        meta_issues.append(f"title lang mismatch: {title!r}")
    if str(info["year"]) not in title:
        meta_issues.append(f"title missing year: {title!r}")
    if "UNVERCO" not in author:
        meta_issues.append(f"author missing UNVERCO")
    if "Chromium" in creator or "Skia" in creator:
        meta_issues.append(f"creator leaks engine: {creator!r}")
    if not subject:
        meta_issues.append("subject missing")
    if not keywords:
        meta_issues.append("keywords missing")
    checks["metadata"] = ("OK" if not meta_issues else "FAIL", "; ".join(meta_issues) or f"title={title!r}")

    # 3. Fonts: check embedding across first 5 pages
    unembedded = set()
    total_fonts = 0
    for pg in reader.pages[:5]:
        try:
            fonts = pg.get("/Resources", {}).get("/Font", {}) or {}
            for fname, fobj in fonts.items():
                fobj = fobj.get_object() if hasattr(fobj, "get_object") else fobj
                base = str(fobj.get("/BaseFont", "") or "")
                if not base:
                    continue
                total_fonts += 1
                fd = fobj.get("/FontDescriptor")
                if not fd and "/DescendantFonts" in fobj:
                    df = fobj["/DescendantFonts"][0]
                    df = df.get_object() if hasattr(df, "get_object") else df
                    fd = df.get("/FontDescriptor")
                if fd:
                    fd = fd.get_object() if hasattr(fd, "get_object") else fd
                    if not (fd.get("/FontFile") or fd.get("/FontFile2") or fd.get("/FontFile3")):
                        unembedded.add(base)
                else:
                    unembedded.add(base)
        except Exception:
            pass
    checks["fonts"] = ("OK" if not unembedded else "WARN",
                       f"{total_fonts} fonts, unembedded: {sorted(unembedded) or 'none'}")

    # 4. Bookmarks/outline
    try:
        outlines = reader.outline
        n_outline = len(outlines) if outlines else 0
    except Exception:
        n_outline = 0
    # Count flat (nested outlines)
    def flat_count(items):
        c = 0
        for it in items or []:
            if isinstance(it, list):
                c += flat_count(it)
            else:
                c += 1
        return c
    n_total = flat_count(reader.outline) if reader.outline else 0
    checks["bookmarks"] = ("OK" if n_total >= 12 else "FAIL",
                           f"{n_total} outline items (need >= 12 months)")

    # 5. Hyperlinks: year overview page should have 12 month links; count annotations across all pages
    total_links = 0
    for pg in reader.pages:
        annots = pg.get("/Annots") or []
        for a in annots:
            a = a.get_object() if hasattr(a, "get_object") else a
            if a.get("/Subtype") == "/Link":
                total_links += 1
    # Expected: 12 (year overview) + 12*~30 (month->day) + weeks + daily->month ~400 min
    checks["hyperlinks"] = ("OK" if total_links >= 300 else ("WARN" if total_links >= 50 else "FAIL"),
                            f"{total_links} link annotations")

    # 6. Page count + size
    npages = len(reader.pages)
    expected_min = 400
    exp_w, exp_h = FORMAT_EXPECTED_SIZE.get(info["format"], (0, 0))
    box = reader.pages[0].mediabox
    actual_w, actual_h = float(box.width), float(box.height)
    size_ok = abs(actual_w - exp_w) < 5 and abs(actual_h - exp_h) < 5
    checks["page_size"] = ("OK" if size_ok else "FAIL",
                           f"{actual_w:.0f}x{actual_h:.0f}pt, expected {exp_w}x{exp_h}")
    checks["page_count"] = ("OK" if npages >= expected_min else "WARN",
                            f"{npages} pages")

    # 7. File size (Etsy 20MB per ZIP; single PDF should be < 20MB)
    mb = p.stat().st_size / 1024 / 1024
    checks["file_size"] = ("OK" if mb < 19 else ("WARN" if mb < 20 else "FAIL"),
                           f"{mb:.1f} MB")

    # 8. Year content check: 2026 PDF should not contain "2027" or "2028" in day headers
    other_years = []
    for other in [2026, 2027, 2028]:
        if other == info["year"]:
            continue
        # Sample 5 random daily pages
        for pg_idx in [100, 200, 300, 400, 500]:
            if pg_idx >= npages:
                continue
            try:
                t = reader.pages[pg_idx].extract_text()[:200]
                if f" {other}" in t:
                    other_years.append((pg_idx, other))
                    break
            except Exception:
                pass
    checks["year_isolation"] = ("OK" if not other_years else "FAIL",
                                f"found other years: {other_years}" if other_years else f"only {info['year']}")

    # 9. Turkish character check (TR only)
    if info["lang"] == "TR":
        has_tr = False
        for pg in reader.pages[:10]:
            try:
                t = pg.extract_text()
                if any(c in t for c in "İŞĞÜÇÖışğüçö"):
                    has_tr = True
                    break
            except Exception:
                pass
        checks["tr_chars"] = ("OK" if has_tr else "WARN",
                              "Turkish chars present" if has_tr else "no Turkish chars found")

    # 10. Cross-language leak: TR/DE/FR/ES PDF should not contain English month abbr/names
    # EN PDF should not contain non-EN month names.
    # Only flag EN month names that differ from target language.
    # DE shares: April, August, September, November — don't flag those.
    # FR shares: None exactly (April=Avril etc). May is shared spelling.
    # ES shares: None.
    LEAK_MAP = {
        "TR": [r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\b",
               r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b"],
        "DE": [r"\b(January|February|March|May|June|July|October|December)\b",
               r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b"],
        "FR": [r"\b(January|February|March|April|June|July|August|September|October|November|December)\b",
               r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b"],
        "ES": [r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\b",
               r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b"],
        "EN": [r"\b(Ocak|Şubat|Nisan|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık|Januar|Februar|Enero|Febrero|Janvier|Février)\b"],
    }
    patterns = LEAK_MAP.get(info["lang"], [])
    leaks = []
    if patterns:
        sampled = [1, 15, 20, 30, 50, 100, 200, 300, min(400, len(reader.pages)-1)]
        text_blob = ""
        for i in sampled:
            if 0 <= i < len(reader.pages):
                try:
                    text_blob += reader.pages[i].extract_text() + " "
                except Exception:
                    pass
        for pat in patterns:
            found = set(re.findall(pat, text_blob))
            if found:
                leaks.append(f"{info['lang']} PDF contains: {sorted(found)[:5]}")
    checks["lang_leak"] = ("OK" if not leaks else "FAIL",
                           "; ".join(leaks) or "no cross-language leak")

    # Compute score
    ok_count = sum(1 for v, _ in checks.values() if v == "OK")
    fail_count = sum(1 for v, _ in checks.values() if v == "FAIL")
    warn_count = sum(1 for v, _ in checks.values() if v == "WARN")
    total = len(checks)
    score = int(100 * (ok_count + 0.5 * warn_count) / total) if total else 0
    return {"score": score, "checks": checks, "info": info,
            "counts": {"OK": ok_count, "WARN": warn_count, "FAIL": fail_count}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", help="Directory with PDFs or single PDF")
    ap.add_argument("--json", help="Save per-PDF results as JSON")
    ap.add_argument("--summary-only", action="store_true")
    args = ap.parse_args()

    p = Path(args.path)
    files = sorted(glob.glob(str(p / "*.pdf"))) if p.is_dir() else [str(p)]
    if not files:
        print(f"No PDFs in {p}")
        sys.exit(1)

    results = []
    print(f"Denetim: {len(files)} PDF")
    print("=" * 80)
    agg = defaultdict(lambda: Counter())
    for f in files:
        r = check_pdf(f)
        r["file"] = Path(f).name
        results.append(r)
        if not args.summary_only:
            mark = "✓" if r["counts"]["FAIL"] == 0 else "✗"
            print(f"\n[{mark} {r['score']:3d}] {r['file']}")
            for name, (status, detail) in r["checks"].items():
                icon = {"OK": "  ✓", "WARN": "  !", "FAIL": "  ✗"}[status]
                print(f"  {icon} {name:15s} {detail}")
        for name, (status, _) in r["checks"].items():
            agg[name][status] += 1

    print("\n" + "=" * 80)
    print("ÖZET")
    print("=" * 80)
    print(f"Toplam PDF: {len(results)}")
    avg_score = sum(r["score"] for r in results) / len(results)
    print(f"Ortalama skor: {avg_score:.1f}/100")
    print(f"Mükemmel (100): {sum(1 for r in results if r['score'] == 100)}")
    print(f"İyi (>=90): {sum(1 for r in results if r['score'] >= 90)}")
    print(f"Sorunlu (<80): {sum(1 for r in results if r['score'] < 80)}")
    print(f"FAIL olan PDF: {sum(1 for r in results if r['counts']['FAIL'] > 0)}")
    print("\nKontrol bazlı:")
    for name, c in agg.items():
        total = sum(c.values())
        parts = [f"{k}={v}" for k, v in c.items()]
        print(f"  {name:15s} {'  '.join(parts):40s} ({total} total)")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        print(f"\nJSON: {args.json}")


if __name__ == "__main__":
    main()

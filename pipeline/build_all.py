"""Parallel builder for all 80 PDFs (4 themes x 5 langs x 4 formats)."""
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
import time

from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

from calendar_helper import build_year_context

THEMES = ["01-cream-gold", "02-blush-rosegold", "03-sage-gold", "04-navy-silver"]
LANGS = ["en", "de", "fr", "es", "tr"]
FORMATS = ["ipad", "a4", "a5", "letter"]
YEARS = [2026, 2027, 2028]

THEME_PRETTY = {
    "01-cream-gold": "Cream-Gold",
    "02-blush-rosegold": "Blush-RoseGold",
    "03-sage-gold": "Sage-Gold",
    "04-navy-silver": "Navy-Silver",
}
FORMAT_PRETTY = {"ipad": "iPad", "a4": "A4", "a5": "A5", "letter": "Letter"}

ROOT = Path(__file__).parent.resolve()
OUTPUT = ROOT / "output"
OUTPUT.mkdir(exist_ok=True)


def build_one(args):
    theme, lang, fmt, year = args
    locale = json.loads((ROOT / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
    cal = build_year_context(year, locale)
    env = Environment(loader=FileSystemLoader(str(ROOT)), autoescape=select_autoescape(["html"]))
    tpl = env.get_template("template.html")
    html = tpl.render(theme=theme, lang=lang, format=fmt, year=year, L=locale, cal=cal)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".html", dir=str(ROOT), delete=False, encoding="utf-8") as tmp:
        tmp.write(html)
        tmp_path = Path(tmp.name).resolve()
    pdf_path = OUTPUT / f"UNVERCO-Planner-{THEME_PRETTY[theme]}-{lang.upper()}-{year}-{FORMAT_PRETTY[fmt]}.pdf"
    pdf_kwargs = {"path": str(pdf_path), "print_background": True, "prefer_css_page_size": True}
    if fmt == "ipad":
        pdf_kwargs["width"] = "1620px"; pdf_kwargs["height"] = "2160px"
    elif fmt == "a5":
        pdf_kwargs["width"] = "148mm"; pdf_kwargs["height"] = "210mm"
    elif fmt == "a4":
        pdf_kwargs["format"] = "A4"
    elif fmt == "letter":
        pdf_kwargs["format"] = "Letter"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(tmp_path.as_uri(), wait_until="networkidle")
            page.emulate_media(media="print")
            try:
                page.evaluate("document.fonts && document.fonts.ready")
            except Exception:
                pass
            page.pdf(**pdf_kwargs)
            browser.close()
    finally:
        try:
            tmp_path.unlink()
        except OSError:
            pass
    return pdf_path.name


def main():
    tasks = [(t, l, f, y) for t in THEMES for l in LANGS for f in FORMATS for y in YEARS]
    total = len(tasks)
    print(f"Building {total} PDFs with 4 parallel workers...")
    start = time.time()
    done = 0
    with ProcessPoolExecutor(max_workers=4) as ex:
        futures = {ex.submit(build_one, t): t for t in tasks}
        for fut in as_completed(futures):
            try:
                name = fut.result()
                done += 1
                print(f"[{done}/{total}] OK {name}")
            except Exception as e:
                t = futures[fut]
                print(f"[FAIL] {t}: {e}", file=sys.stderr)
    elapsed = time.time() - start
    print(f"\nTotal: {done}/{total} in {elapsed:.1f}s ({elapsed/60:.1f} min)")


if __name__ == "__main__":
    main()

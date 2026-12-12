"""Build a single planner PDF from template.html + locale + theme."""
import argparse
import json
import tempfile
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

from calendar_helper import build_year_context


def main() -> None:
    parser = argparse.ArgumentParser(description="Build planner PDF")
    parser.add_argument("--theme", choices=["01-cream-gold", "02-blush-rosegold", "03-sage-gold", "04-navy-silver"], required=True)
    parser.add_argument("--lang", choices=["en", "de", "fr", "es", "tr"], required=True)
    parser.add_argument("--format", choices=["ipad", "a4", "a5", "letter"], required=True)
    parser.add_argument("--year", type=int, choices=[2026, 2027, 2028], required=True)
    args = parser.parse_args()

    root = Path(__file__).parent.resolve()
    output_dir = root / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    locale = json.loads((root / "locales" / f"{args.lang}.json").read_text(encoding="utf-8"))

    env = Environment(loader=FileSystemLoader(str(root)), autoescape=select_autoescape(["html"]))
    template = env.get_template("template.html")
    cal = build_year_context(args.year, locale)
    html = template.render(theme=args.theme, lang=args.lang, format=args.format, year=args.year, L=locale, cal=cal)

    # Write rendered HTML to project root so themes/*.css relative paths resolve
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".html", dir=str(root), delete=False, encoding="utf-8"
    ) as tmp:
        tmp.write(html)
        tmp_path = Path(tmp.name).resolve()

    try:
        theme_pretty = {
            "01-cream-gold": "Cream-Gold",
            "02-blush-rosegold": "Blush-RoseGold",
            "03-sage-gold": "Sage-Gold",
            "04-navy-silver": "Navy-Silver",
        }[args.theme]
        format_pretty = {"ipad": "iPad", "a4": "A4", "a5": "A5", "letter": "Letter"}[args.format]
        pdf_path = output_dir / f"UNVERCO-Planner-{theme_pretty}-{args.lang.upper()}-{args.year}-{format_pretty}.pdf"
        pdf_kwargs = {
            "path": str(pdf_path),
            "print_background": True,
            "prefer_css_page_size": True,
        }
        if args.format == "ipad":
            pdf_kwargs["width"] = "1620px"
            pdf_kwargs["height"] = "2160px"
        elif args.format == "a5":
            pdf_kwargs["width"] = "148mm"
            pdf_kwargs["height"] = "210mm"
        elif args.format == "a4":
            pdf_kwargs["format"] = "A4"
        elif args.format == "letter":
            pdf_kwargs["format"] = "Letter"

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

        print(f"OK {pdf_path}")
    finally:
        try:
            tmp_path.unlink()
        except OSError:
            pass


if __name__ == "__main__":
    main()

"""Package 240 PDFs into Etsy-friendly ZIPs.

Strategy: per (theme, lang, year) ZIP, containing 4 formats = 4 PDFs + README.
Each ZIP is expected ~40 MB (4 x ~10 MB). Etsy's per-file limit is 20 MB,
so we rely on a cloud link for delivery (see CLOUD-LINK-GUIDE.txt in dist/).

If a ZIP is under 20 MB, Etsy direct delivery is OK.
If it is over, the seller uploads the ZIP to Google Drive / Dropbox and
puts the link inside a small PDF that goes onto Etsy.
"""
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
OUTPUT = ROOT / "output"
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)

THEMES_PRETTY = ["Cream-Gold", "Blush-RoseGold", "Sage-Gold", "Navy-Silver"]
LANGS = ["EN", "DE", "FR", "ES", "TR"]
FORMATS = ["iPad", "A4", "A5", "Letter"]
YEARS = [2026, 2027, 2028]


def main():
    readme = ROOT / "README.txt"
    fonts_license = ROOT / "FONTS_LICENSE.txt"
    total_zips = 0
    over_etsy = 0
    for theme in THEMES_PRETTY:
        for lang in LANGS:
            for year in YEARS:
                zip_path = DIST / f"UNVERCO-Planner-{theme}-{lang}-{year}.zip"
                pdfs = [OUTPUT / f"UNVERCO-Planner-{theme}-{lang}-{year}-{fmt}.pdf" for fmt in FORMATS]
                missing = [p for p in pdfs if not p.exists()]
                if missing:
                    print(f"SKIP {zip_path.name}: missing {len(missing)} PDF(s)")
                    continue
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
                    for pdf in pdfs:
                        z.write(pdf, arcname=pdf.name)
                    if readme.exists():
                        z.write(readme, arcname="README.txt")
                    if fonts_license.exists():
                        z.write(fonts_license, arcname="FONTS_LICENSE.txt")
                size_mb = zip_path.stat().st_size / 1024 / 1024
                marker = "OK" if size_mb < 20 else "OVER-ETSY"
                if size_mb >= 20:
                    over_etsy += 1
                print(f"[{marker}] {zip_path.name}: {size_mb:.1f} MB")
                total_zips += 1

    (DIST / "CLOUD-LINK-GUIDE.txt").write_text(
        "DELIVERY STRATEGY\n"
        "=================\n\n"
        f"Total ZIPs: {total_zips} (60 expected, each 1 theme x 1 lang x 1 year, 4 formats).\n"
        f"ZIPs over 20 MB Etsy limit: {over_etsy}\n\n"
        "For ZIPs over Etsy's 20 MB per-file limit:\n"
        "  1. Upload to Google Drive / Dropbox / WeTransfer.\n"
        "  2. Set share link to 'Anyone with the link can view'.\n"
        "  3. Paste the link inside a small 'DOWNLOAD.pdf' (under 20 MB) and upload THAT to Etsy.\n"
        "  4. In the listing description, mention: 'Download link included inside the file'.\n\n"
        "Etsy rule reminder: do NOT put the raw cloud URL in the listing text itself\n"
        "  (against Etsy TOS). It must be inside a file the buyer downloads.\n\n"
        "ALTERNATIVE: Sell each year as a separate listing variation, so buyers\n"
        "only get the year(s) they want.\n",
        encoding="utf-8",
    )
    if readme.exists():
        shutil.copy2(readme, DIST / "README.txt")
    print(f"\nTotal ZIPs: {total_zips}  Over Etsy limit: {over_etsy}")
    print(f"Output: {DIST}")


if __name__ == "__main__":
    main()

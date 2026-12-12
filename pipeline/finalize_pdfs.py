"""Finalize PDFs: XMP metadata (dc:language) + linearization for fast load.

Pipeline adım 11 (final): her PDF için
  - XMP dc:language = lang code (en-US / de-DE / fr-FR / es-ES / tr-TR)
  - Linearize: ilk sayfa hızlı yüklenir (qpdf --linearize)
"""
import glob
import io
import re
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import pikepdf

ROOT = Path(__file__).parent.resolve()
OUTPUT = ROOT / "output"

LANG_XMP = {
    "EN": "en-US",
    "DE": "de-DE",
    "FR": "fr-FR",
    "ES": "es-ES",
    "TR": "tr-TR",
}


def parse_lang(name):
    m = re.search(r"-([A-Z]{2})-\d{4}-", name)
    return m.group(1) if m else "EN"


def finalize(pdf_path_str):
    p = Path(pdf_path_str)
    lang_code = LANG_XMP.get(parse_lang(p.name), "en-US")
    try:
        with pikepdf.open(p, allow_overwriting_input=True) as pdf:
            # XMP metadata: dc:language + xmp:CreateDate
            with pdf.open_metadata() as meta:
                meta["dc:language"] = lang_code
                if "dc:title" not in meta and "/Title" in pdf.docinfo:
                    meta["dc:title"] = str(pdf.docinfo["/Title"])
                if "dc:creator" not in meta:
                    meta["dc:creator"] = ["UNVERCO"]
            # PDF 1.7 §10.9: /Lang root entry (accessibility + search indexing)
            pdf.Root["/Lang"] = pikepdf.String(lang_code)
            # Linearize for fast web/tablet loading
            pdf.save(p, linearize=True)
        return f"OK {p.name}: xmp lang={lang_code}, linearized"
    except Exception as e:
        return f"ERR {p.name}: {e}"


def main():
    files = sorted(glob.glob(str(OUTPUT / "*.pdf")))
    print(f"Finalize (XMP + linearize): {len(files)} files, 4 workers")
    done = 0
    errs = 0
    with ProcessPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(finalize, f): f for f in files}
        for fut in as_completed(futs):
            r = fut.result()
            if r.startswith("ERR"):
                errs += 1
                print(r)
            done += 1
            if done % 30 == 0:
                print(f"  [{done}/{len(files)}]")
    print(f"Done. {done} processed, {errs} errors.")


if __name__ == "__main__":
    main()

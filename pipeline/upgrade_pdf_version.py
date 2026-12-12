"""PDF 1.4 -> 1.5 upgrade (pdfcpu strict compatibility for Type3 fonts)."""
import glob
import io
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import pikepdf

ROOT = Path(__file__).parent.resolve()
OUTPUT = ROOT / "output"


def upgrade(path_str):
    p = Path(path_str)
    try:
        with pikepdf.open(p, allow_overwriting_input=True) as pdf:
            if pdf.pdf_version in ("1.4", "1.3"):
                pdf.save(p, min_version="1.5")
                return f"OK {p.name}: 1.4->1.5"
            return f"SKIP {p.name}: already {pdf.pdf_version}"
    except Exception as e:
        return f"ERR {p.name}: {e}"


def main():
    files = sorted(glob.glob(str(OUTPUT / "*.pdf")))
    print(f"PDF version upgrade: {len(files)} files, 4 workers")
    done = 0
    errs = 0
    with ProcessPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(upgrade, f): f for f in files}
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

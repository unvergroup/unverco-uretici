"""UNVERCO Kusursuz Dijital Ürün Pipeline — tek komut.

Adımlar:
  1. build_all.py            (240 PDF üret)
  2. upgrade_pdf_version.py  (PDF 1.4 -> 1.5)
  3. post_process.py         (metadata + bookmark)
  4. qa_planner.py           (11 kontrol, cross-lang leak dahil)
  5. independent_check.py    (pdfcpu + veraPDF + qpdf)
  6. package_etsy.py         (60 ZIP)
  7. verify_zip.py           (manifest + 20MB kontrol)

FAIL noktasında durur.

Kullanım:
  python release.py --skip-build         # Build atlanır, kalanlar çalışır
  python release.py --from <step>        # Belirli adımdan başlar
"""
import argparse
import io
import subprocess
import sys
import time
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).parent.resolve()

STEPS = [
    ("build",    "build_all.py",          ["python", "build_all.py"]),
    ("upgrade",  "upgrade_pdf_version.py", ["python", "upgrade_pdf_version.py"]),
    ("post",     "post_process.py",       ["python", "post_process.py"]),
    ("qa",       "qa_planner.py",         ["python", "qa_planner.py", "output/", "--summary-only", "--json", "qa_report.json"]),
    ("indep",    "independent_check.py",  ["python", "independent_check.py", "output/", "--json", "indep_report.json"]),
    ("package",  "package_etsy.py",       ["python", "package_etsy.py"]),
    ("verify",   "verify_zip.py",         ["python", "verify_zip.py"]),
]


def run_step(name, cmd):
    print(f"\n{'=' * 70}\n>>> {name.upper()}: {' '.join(cmd)}\n{'=' * 70}")
    t0 = time.time()
    r = subprocess.run(cmd, cwd=ROOT)
    dt = time.time() - t0
    if r.returncode != 0:
        print(f"\n✗ FAIL: {name} ({r.returncode}) in {dt:.1f}s")
        sys.exit(r.returncode)
    print(f"\n✓ OK: {name} in {dt:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--from", dest="start", default=None, help="Start from step name")
    ap.add_argument("--only", default=None, help="Comma list of step names to run")
    args = ap.parse_args()

    to_run = []
    for name, _, cmd in STEPS:
        if args.only:
            if name in args.only.split(","):
                to_run.append((name, cmd))
            continue
        if args.skip_build and name == "build":
            continue
        if args.start and name != args.start and not to_run:
            continue
        to_run.append((name, cmd))

    print(f"Çalıştırılacak: {[n for n, _ in to_run]}")
    for name, cmd in to_run:
        run_step(name, cmd)

    print(f"\n{'=' * 70}\nPIPELINE TAMAMLANDI\n{'=' * 70}")


if __name__ == "__main__":
    main()

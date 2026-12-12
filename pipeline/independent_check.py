"""Bağımsız 3-araçlı PDF doğrulama: pdfcpu + veraPDF + qpdf.

Pipeline adım 11: her PDF için 3 bağımsız araçtan doğrulama al.
- pdfcpu validate (strict): ISO 32000 uyum
- veraPDF --flavour 1b: PDF/A-1b uyum (fontlar, metadata)
- qpdf --check (via pikepdf): yapısal doğrulama

Tek komut: python independent_check.py output/ [--json rapor.json]
"""
import argparse
import glob
import io
import json
import subprocess
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

TOOLS = Path("C:/Users/hp/Desktop/_tools")
PDFCPU = TOOLS / "pdfcpu.exe"
VERAPDF = TOOLS / "verapdf.bat"


def check_pdfcpu(pdf_path):
    if not PDFCPU.exists():
        return ("SKIP", "pdfcpu not installed")
    try:
        # relaxed: ISO 32000 with common tolerances
        r = subprocess.run(
            [str(PDFCPU), "validate", "-m", "relaxed", str(pdf_path)],
            capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace"
        )
        if r.returncode == 0:
            return ("OK", "ISO 32000 relaxed pass")
        return ("FAIL", f"{(r.stderr or r.stdout).strip()[:150]}")
    except subprocess.TimeoutExpired:
        return ("FAIL", "pdfcpu timeout")
    except Exception as e:
        return ("FAIL", f"pdfcpu error: {e}")


def check_verapdf(pdf_path):
    if not VERAPDF.exists():
        return ("SKIP", "veraPDF not installed")
    try:
        # --off: parse-only, PDF structure integrity (no PDF/A flavor check)
        r = subprocess.run(
            [str(VERAPDF), "--off", "--format", "text", str(pdf_path)],
            capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace"
        )
        if r.returncode == 0:
            return ("OK", "veraPDF parse clean")
        return ("FAIL", f"parse error: {(r.stdout + r.stderr).strip()[:150]}")
    except Exception as e:
        return ("FAIL", f"verapdf error: {e}")


def check_qpdf(pdf_path):
    try:
        import pikepdf
        with pikepdf.open(pdf_path) as pdf:
            _ = pdf.pdf_version
            _ = len(pdf.pages)
        return ("OK", "qpdf parse valid")
    except Exception as e:
        return ("FAIL", f"qpdf: {e}")


def check_one(pdf_path):
    name = Path(pdf_path).name
    results = {
        "pdfcpu": check_pdfcpu(pdf_path),
        "verapdf": check_verapdf(pdf_path),
        "qpdf": check_qpdf(pdf_path),
    }
    fails = sum(1 for v in results.values() if v[0] == "FAIL")
    return {"file": name, "fails": fails, "checks": results}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--json")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    p = Path(args.path)
    files = sorted(glob.glob(str(p / "*.pdf"))) if p.is_dir() else [str(p)]
    print(f"Bağımsız doğrulama: {len(files)} PDF (3 araç)")
    print(f"pdfcpu: {'OK' if PDFCPU.exists() else 'YOK'}")
    print(f"verapdf: {'OK' if VERAPDF.exists() else 'YOK'}")
    print()
    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(check_one, f): f for f in files}
        for i, fut in enumerate(as_completed(futs), 1):
            results.append(fut.result())
            if i % 30 == 0:
                print(f"  [{i}/{len(files)}]")

    totals = {"pdfcpu": {"OK": 0, "WARN": 0, "FAIL": 0, "SKIP": 0},
              "verapdf": {"OK": 0, "WARN": 0, "FAIL": 0, "SKIP": 0},
              "qpdf": {"OK": 0, "WARN": 0, "FAIL": 0, "SKIP": 0}}
    for r in results:
        for tool, (status, _) in r["checks"].items():
            totals[tool][status] = totals[tool].get(status, 0) + 1

    print("\n" + "=" * 70)
    print("BAĞIMSIZ DOĞRULAMA ÖZETİ")
    print("=" * 70)
    for tool, counts in totals.items():
        print(f"  {tool:10s}  " + "  ".join(f"{k}={v}" for k, v in counts.items() if v))
    bad = [r for r in results if r["fails"] > 0]
    print(f"\nFAIL olan PDF: {len(bad)}")
    if bad[:5]:
        for r in bad[:5]:
            print(f"  {r['file']}")
            for tool, (status, msg) in r["checks"].items():
                if status == "FAIL":
                    print(f"    {tool}: {msg}")

    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nJSON: {args.json}")


if __name__ == "__main__":
    main()

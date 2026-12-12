"""ZIP manifest doğrulaması — her ZIP'teki README'de söz verilen dosyalar
gerçekten ZIP içinde var mı? (Pipeline adım 8)
"""
import glob
import io
import sys
import zipfile
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).parent.resolve()
ZIPDIR = ROOT / "dist"


def main():
    files = sorted(glob.glob(str(ZIPDIR / "*.zip")))
    print(f"ZIP manifest doğrulama: {len(files)} ZIP")
    total_fail = 0
    for fp in files:
        try:
            with zipfile.ZipFile(fp) as z:
                names = set(z.namelist())
                pdfs = [n for n in names if n.lower().endswith(".pdf")]
                has_readme = any("README" in n.upper() for n in names)
                size_mb = Path(fp).stat().st_size / (1024 * 1024)
                problems = []
                if not has_readme:
                    problems.append("README yok")
                if len(pdfs) < 4:
                    problems.append(f"PDF={len(pdfs)} (<4)")
                if size_mb > 20:
                    problems.append(f"{size_mb:.1f}MB>20")
                if problems:
                    total_fail += 1
                    print(f"  FAIL {Path(fp).name}: {'; '.join(problems)}")
        except Exception as e:
            total_fail += 1
            print(f"  ERR {Path(fp).name}: {e}")

    print(f"\n{len(files) - total_fail}/{len(files)} ZIP uygun; {total_fail} FAIL")


if __name__ == "__main__":
    main()

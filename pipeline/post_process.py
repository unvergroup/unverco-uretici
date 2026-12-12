"""Post-process 240 PDFs: add proper metadata (UTF-8) and month bookmarks."""
import glob
import re
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).parent.resolve()
OUTPUT = ROOT / "output"

THEME_PRETTY_REV = {
    "Cream-Gold": "Cream & Gold",
    "Blush-RoseGold": "Blush & Rose Gold",
    "Sage-Gold": "Sage & Gold",
    "Navy-Silver": "Navy & Silver",
}

LANG_MONTHS = {
    "EN": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "DE": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"],
    "FR": ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"],
    "ES": ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"],
    "TR": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"],
}

TITLES = {
    "EN": "All-in-One Planner",
    "DE": "All-in-One Planner",
    "FR": "Planificateur Tout-en-Un",
    "ES": "Planificador Todo-en-Uno",
    "TR": "Hepsi Bir Arada Planlayıcı",
}


def parse_filename(name):
    # UNVERCO-Planner-Cream-Gold-EN-2026-iPad.pdf
    m = re.match(r"UNVERCO-Planner-(.+?)-([A-Z]{2})-(\d{4})-(.+?)\.pdf", name)
    if not m:
        return None
    theme_pretty, lang, year, fmt = m.groups()
    return theme_pretty, lang, int(year), fmt


def find_month_pages(reader, months_locale, year):
    """Find the page index of each month page by searching for heading text."""
    page_map = {}  # month_num (1-12) -> page_idx
    for idx, page in enumerate(reader.pages):
        try:
            t = page.extract_text()[:200]
        except Exception:
            continue
        for m_idx, m_name in enumerate(months_locale, 1):
            # Match "January 2026" (full month name + year together)
            if f"{m_name} {year}" in t and m_idx not in page_map:
                # Avoid year-overview page: year-overview has multiple months listed
                month_count = sum(1 for mn in months_locale if mn in t)
                if month_count <= 2:  # Month page should have 1-2 month mentions max
                    page_map[m_idx] = idx
                    break
    return page_map


def process_one(pdf_path_str):
    pdf_path = Path(pdf_path_str)
    parts = parse_filename(pdf_path.name)
    if not parts:
        return f"SKIP {pdf_path.name}: name parse failed"
    theme_pretty, lang, year, fmt = parts
    try:
        reader = PdfReader(str(pdf_path))
        writer = PdfWriter(clone_from=reader)

        # Metadata (UTF-8, pypdf handles encoding)
        title = f"{TITLES[lang]} {year}"
        subject = f"{year} Digital Planner — {fmt} — {THEME_PRETTY_REV[theme_pretty]} — Hyperlinked iPad GoodNotes Notability PDF"
        keywords = "digital planner, 2026 planner, 2027 planner, 2028 planner, ipad planner, goodnotes, notability, hyperlinked"
        writer.add_metadata({
            "/Title": title,
            "/Author": "UNVERCO",
            "/Creator": "UNVERCO Planner Builder",
            "/Producer": "UNVERCO Planner Builder",
            "/Subject": subject,
            "/Keywords": keywords,
        })

        # Bookmarks: one per month + end sections
        months_locale = LANG_MONTHS[lang]
        page_map = find_month_pages(reader, months_locale, year)
        # Top-level bookmark for cover
        writer.add_outline_item("Cover", 0)
        writer.add_outline_item(f"Year Overview {year}", 2 if len(reader.pages) > 2 else 0)
        year_parent = writer.add_outline_item(f"Monthly {year}", page_map.get(1, 3))
        for m_num in range(1, 13):
            if m_num in page_map:
                writer.add_outline_item(f"{months_locale[m_num-1]} {year}", page_map[m_num], parent=year_parent)

        # End sections: habits/budget/focus - find them
        for idx in range(len(reader.pages) - 10, len(reader.pages)):
            if idx < 0:
                continue
            try:
                t = reader.pages[idx].extract_text()[:150]
            except Exception:
                continue
            tl = t.lower()
            if "habit" in tl or "gewohn" in tl or "habitud" in tl or "alışkan" in tl:
                writer.add_outline_item("Habits Tracker", idx)
                break
        for idx in range(len(reader.pages) - 10, len(reader.pages)):
            if idx < 0:
                continue
            try:
                t = reader.pages[idx].extract_text()[:150]
            except Exception:
                continue
            tl = t.lower()
            if "budget" in tl or "bütçe" in tl or "presupuesto" in tl:
                writer.add_outline_item("Budget", idx)
                break
        for idx in range(len(reader.pages) - 5, len(reader.pages)):
            if idx < 0:
                continue
            try:
                t = reader.pages[idx].extract_text()[:150]
            except Exception:
                continue
            tl = t.lower()
            if "focus" in tl or "fokus" in tl or "enfoque" in tl or "odak" in tl:
                writer.add_outline_item("Focus & Goals", idx)
                break

        # Write back
        tmp_path = pdf_path.with_suffix(".pdf.tmp")
        with open(tmp_path, "wb") as f:
            writer.write(f)
        tmp_path.replace(pdf_path)
        return f"OK {pdf_path.name}: {len(page_map)}/12 months"
    except Exception as e:
        return f"ERR {pdf_path.name}: {e}"


def main():
    files = sorted(glob.glob(str(OUTPUT / "*.pdf")))
    print(f"Processing {len(files)} PDFs with 4 workers...")
    done = 0
    errs = 0
    with ProcessPoolExecutor(max_workers=4) as ex:
        futures = {ex.submit(process_one, f): f for f in files}
        for fut in as_completed(futures):
            r = fut.result()
            if r.startswith("ERR"):
                errs += 1
                print(r)
            done += 1
            if done % 20 == 0:
                print(f"  [{done}/{len(files)}] processed")
    print(f"\nDone. {done} processed, {errs} errors.")


if __name__ == "__main__":
    main()

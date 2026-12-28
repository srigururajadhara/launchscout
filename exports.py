"""PDF and CSV versions of the verified report. All report text is written as plain text."""

import csv
import io
from pathlib import Path

from fpdf import FPDF

import evidence as e
import grounding as g

FONTS = Path(__file__).parent / "fonts"
COLUMNS = ["Competitor", "Price", "Price type", "Channel", "Strength", "Weakness", "Sources"]
HEADING_SIZES = {1: 18, 2: 14, 3: 12}


def safe_cell(text):
    """Stop a spreadsheet from running scraped text as a formula."""
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def _plain(text):
    return " ".join(g._strip_links(text).replace("\\|", "|").split())


def csv_bytes(report, records):
    out = io.StringIO()
    writer = csv.DictWriter(out, COLUMNS, extrasaction="ignore")
    writer.writeheader()
    for row in e.table(report):
        name = g._display_name(row.get("Competitor", ""))
        types = dict.fromkeys(r["type"] for r in records if r["competitor"] == name)
        urls = dict.fromkeys(u for cell in row.values() for u in g._links(cell))
        values = {column: _plain(text) for column, text in row.items()}
        values.update({"Price type": "; ".join(types), "Sources": " ".join(urls)})
        writer.writerow({k: safe_cell(v) for k, v in values.items()})
    return out.getvalue().encode("utf-8-sig")  # the BOM lets spreadsheets read ₹ and Tamil


def _document():
    pdf = FPDF()
    for style, weight in (("", "Regular"), ("B", "Bold")):
        pdf.add_font("noto", style, FONTS / f"NotoSans-{weight}.ttf")
        pdf.add_font("tamil", style, FONTS / f"NotoSansTamil-{weight}.ttf")
    pdf.set_fallback_fonts(["tamil"], exact_match=False)
    pdf.set_text_shaping(True)  # places Tamil vowel signs correctly
    pdf.add_page()
    return pdf


def pdf_bytes(report):
    """The report as a PDF. Citations become numbers that match the Sources list."""
    pdf = _document()
    numbers = {url: i for i, url in enumerate(e.sources(report), 1)}

    def cite(text):
        text = g._MD_LINK.sub(lambda m: f"[{numbers[m[2]]}]" if m[2] in numbers else "", text)
        return text.replace("**", "").replace("\\|", "|")

    def write(text, size=10, style="", link=""):
        pdf.set_font("noto", style, size)
        pdf.multi_cell(0, size * 0.55, text, align="L", link=link, new_x="LMARGIN", new_y="NEXT")

    rows, in_sources = [], False

    def table():
        if not rows:
            return
        pdf.set_font("noto", "", 8)
        with pdf.table(text_align="LEFT", line_height=4.5) as out:
            for cells in rows:
                row = out.row()
                for cell in cells:
                    row.cell(cell)
        rows.clear()
        pdf.ln(2)

    for line in [*report.splitlines(), ""]:
        stripped = line.strip()
        if stripped.startswith("|"):
            if not g._is_separator(stripped):
                rows.append([cite(c) for c in g._cells(stripped)])
            continue
        table()
        if stripped.startswith("#"):
            level = min(len(stripped) - len(stripped.lstrip("#")), 3)
            title = stripped.lstrip("#").strip()
            in_sources = title == "Sources"
            pdf.ln(2)
            write(cite(title), HEADING_SIZES[level], "B")
        elif in_sources and stripped.startswith("- "):
            url = stripped[2:]
            write(f"[{numbers.get(url, '-')}] {url}", 8, link=url)
        elif stripped.startswith("- "):
            write("• " + cite(stripped[2:]))
        elif stripped:
            write(cite(stripped))
    return bytes(pdf.output())

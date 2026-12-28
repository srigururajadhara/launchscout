"""PDF and CSV exports, and saving and reopening runs."""

import csv
import io
import json
import logging
from datetime import datetime

import pytest
from pypdf import PdfReader

import exports
import runs
from grounding import Ledger

URL = "https://a.example/menu"
TAMIL = "சிறுதானிய உணவு"
REPORT = f"""# Competitor report: {TAMIL}
Research depth: Quick.

## Key Competitors
| Competitor | Price | Channel | Strength | Weakness |
|---|---|---|---|---|
| {TAMIL} | ₹180 per meal [source]({URL}) | =HYPERLINK("x") [source]({URL}) | a \\| b [source]({URL}) | <b>bold</b> |

## Market Gap
- **Few** options <script>alert(1)</script>

## Sources

- {URL}
"""
INPUTS = {"idea": TAMIL, "city": "Coimbatore", "customer": "office workers"}


def pdf_text(data):
    return "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(data)).pages)


def record():
    ledger = Ledger()
    ledger.add(URL, "₹180 per meal")

    class Report(str):
        pass

    report = Report(REPORT)
    report.ledger, report.depth, report.price_search = ledger, "Quick", []
    return runs.build(report, INPUTS, [("Market Researcher", "found things")])


def test_pdf_has_the_rupee_and_tamil_fonts_with_no_missing_glyphs(caplog):
    with caplog.at_level(logging.WARNING):
        data = exports.pdf_bytes(REPORT)
    assert "missing" not in caplog.text.lower()
    fonts = {
        str(font.get_object()["/BaseFont"])
        for page in PdfReader(io.BytesIO(data)).pages
        for font in page["/Resources"]["/Font"].values()
    }
    assert any("NotoSansTamil" in f for f in fonts) and any(f.endswith("+NotoSans") for f in fonts)
    assert "₹180" in pdf_text(data)


def test_pdf_shows_markup_literally_and_numbers_the_sources():
    text = pdf_text(exports.pdf_bytes(REPORT))
    assert "<script>alert(1)</script>" in text and "<b>bold</b>" in text
    assert "**" not in text and "[source]" not in text
    assert "[1]" in text and URL in text


def test_csv_holds_the_table_and_disarms_formulas():
    data = record()["csv"]
    assert data.startswith(b"\xef\xbb\xbf")
    [row] = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    assert row["Competitor"] == TAMIL
    assert row["Price"] == "₹180 per meal" and row["Price type"] == "per meal"
    assert row["Channel"].startswith("'=HYPERLINK")
    assert row["Strength"] == "a | b"
    assert row["Sources"] == URL


@pytest.mark.parametrize("start", ["+1", "-1", "@x", "\tx"])
def test_every_formula_prefix_is_disarmed(start):
    assert exports.safe_cell(start) == "'" + start


def test_each_run_gets_its_own_folder_with_four_files(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret-123")
    now = datetime(2026, 12, 27, 20, 0, 0)
    first, second = runs.save(record(), now), runs.save(record(), now)
    assert (first, second) == ("20261227-200000", "20261227-200000-2")
    for name in (first, second):
        files = sorted(p.name for p in (runs.ROOT / name).iterdir())
        assert files == ["competitors.csv", "evidence.json", "report.md", "report.pdf"]
        for path in (runs.ROOT / name).iterdir():
            assert b"sk-secret-123" not in path.read_bytes()
    evidence = json.loads((runs.ROOT / first / "evidence.json").read_text())
    assert evidence["depth"] == "Quick" and evidence["prices"][0]["type"] == "per meal"


def test_a_saved_run_reopens_as_it_was():
    saved = record()
    name = runs.save(saved)
    loaded = runs.load(name)
    for key in ("report", "inputs", "depth", "stages", "proofs", "prices", "csv", "pdf"):
        assert loaded[key] == saved[key], key


def test_runs_are_listed_newest_first():
    early = runs.save(record(), datetime(2026, 1, 1))
    names = [runs.save(record(), datetime(2026, 2, 1)) for _ in range(10)]
    listed = [name for name, _ in runs.list_runs()]
    assert listed == names[::-1] + [early]
    assert TAMIL in runs.list_runs()[0][1]


@pytest.mark.parametrize("damage", ["missing", "garbage", "shape"])
def test_a_damaged_run_is_reported_not_crashed(damage):
    name = runs.save(record())
    path = runs.ROOT / name / "evidence.json"
    if damage == "missing":
        path.unlink()
    else:
        path.write_text("{" if damage == "garbage" else "[1]")
    with pytest.raises(runs.DamagedRun):
        runs.load(name)


@pytest.mark.parametrize("name", ["..", "../x", "/etc", "20261227-000000"])
def test_only_saved_run_names_can_be_opened(name):
    with pytest.raises(runs.DamagedRun):
        runs.load(name)


def test_a_pdf_failure_keeps_the_other_files(monkeypatch):
    def boom(report):
        raise RuntimeError("font trouble")

    monkeypatch.setattr(exports, "pdf_bytes", boom)
    saved = record()
    assert saved["pdf"] is None
    name = runs.save(saved)
    assert not (runs.ROOT / name / "report.pdf").exists()
    assert runs.load(name)["report"] == REPORT

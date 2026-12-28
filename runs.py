"""Saves each successful run to its own folder and reads it back."""

import json
import re
from datetime import datetime
from pathlib import Path

import evidence as e
import exports
import pricing

ROOT = Path(__file__).parent / "runs"
_NAME = re.compile(r"(\d{8}-\d{6})(?:-(\d+))?")
_SAVED = ("inputs", "depth", "price_search", "stages", "proofs", "prices")


class DamagedRun(Exception):
    pass


def build(report, inputs, stages):
    """Everything the page shows about a finished run."""
    ledger = getattr(report, "ledger", None)
    prices = pricing.price_records(str(report), ledger)
    try:
        pdf = exports.pdf_bytes(str(report))
    except Exception:  # a PDF problem must not lose the run
        pdf = None
    return {
        "report": str(report),
        "inputs": {k: str(v) for k, v in inputs.items()},
        "depth": getattr(report, "depth", inputs.get("depth", "Standard")),
        "price_search": list(getattr(report, "price_search", [])),
        "stages": [list(stage) for stage in stages],
        "proofs": e.proofs(str(report), ledger),
        "prices": prices,
        "csv": exports.csv_bytes(str(report), prices),
        "pdf": pdf,
    }


def save(record, now=None):
    """Write the run's four files to a new folder and return its name."""
    stamp = f"{now or datetime.now():%Y%m%d-%H%M%S}"
    ROOT.mkdir(parents=True, exist_ok=True)
    name, count = stamp, 1
    while True:
        try:
            (ROOT / name).mkdir()
            break
        except FileExistsError:
            count += 1
            name = f"{stamp}-{count}"
    folder = ROOT / name
    (folder / "report.md").write_text(record["report"], encoding="utf-8")
    (folder / "competitors.csv").write_bytes(record["csv"])
    if record["pdf"]:
        (folder / "report.pdf").write_bytes(record["pdf"])
    data = {key: record[key] for key in _SAVED}
    (folder / "evidence.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return name


def load(name):
    folder = ROOT / name
    try:
        if not _NAME.fullmatch(name):
            raise ValueError("not a run folder")
        data = json.loads((folder / "evidence.json").read_text(encoding="utf-8"))
        record = {key: data[key] for key in _SAVED}
        record["report"] = (folder / "report.md").read_text(encoding="utf-8")
        record["csv"] = (folder / "competitors.csv").read_bytes()
        pdf = folder / "report.pdf"
        record["pdf"] = pdf.read_bytes() if pdf.exists() else None
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise DamagedRun(f"This saved run cannot be opened ({type(error).__name__}).") from error
    return record


def list_runs():
    """(folder name, label) for each saved run, newest first."""
    if not ROOT.is_dir():
        return []
    found = []
    for folder in ROOT.iterdir():
        match = _NAME.fullmatch(folder.name)
        if not (match and folder.is_dir()):
            continue
        try:
            idea = json.loads((folder / "evidence.json").read_text(encoding="utf-8"))
            idea = str(idea["inputs"]["idea"])
        except (OSError, ValueError, KeyError, TypeError):
            idea = "unreadable run"
        when = datetime.strptime(match[1], "%Y%m%d-%H%M%S")
        order = (match[1], int(match[2] or 1))
        found.append((order, folder.name, f"{when:%d %b %Y %H:%M} · {idea[:40]}"))
    return [(name, label) for _, name, label in sorted(found, reverse=True)]

# Proposal

## Why

The report says what was found, but a reader cannot see why a fact was accepted, cannot tell whether two prices compare, and loses the run when the page closes. Runs also often end with too few verified prices to act on.

## What Changes

- A proof drawer showing, for each cited fact, the passage retrieved from its source and a link.
- Each verified price gets a type read from the source text. Only per-meal and subscription prices are charted; others are labelled not comparable; proposed prices are shown apart, labelled "Proposed".
- A trust panel: verified facts vs "not found", competitors with a verified price, sources used, and a list of what could not be verified. **BREAKING**: it replaces the current three summary tiles.
- One extra price search, once per run, when fewer than 3 competitors have a verified price.
- Competitor cards with source links and a bar chart of comparable verified prices.
- A Quick / Standard / Deep selector controlling competitors, searches and agent steps; the report states the settings.
- Markdown, PDF and CSV exports; each run saved to `runs/<timestamp>/` and reopenable from a sidebar.
- A new live run providing both `docs/screenshot.png` and `examples/sample_report.md`; README updated.

Out of scope: voice assistant, language switch, pitch deck, weekly scheduling, new paid services, translating the report. No code or layout is copied from other projects.

## Capabilities

### New Capabilities

- `price-comparison`: price types, comparability, the chart and proposed prices.
- `evidence-view`: the proof drawer and the trust panel.
- `report-export`: PDF and CSV exports, saved runs and reopening them.

### Modified Capabilities

These are defined by the completed but unarchived changes `add-launchscout-app` and `improve-launchscout-ui`, so `openspec/specs/` does not list them yet.

- `competitor-research`: competitor limit depends on depth; price backfill.
- `source-grounding`: extra rule for backfilled prices.
- `research-report`: states the depth settings and price-search outcome.
- `research-ui`: depth selector, new result views, trust panel in place of summary tiles, screenshot content.

## Impact

- Code: `crew.py`, `tools.py`, `app.py`, new `pricing.py`, `evidence.py`, `exports.py`, `runs.py`; `conftest.py`, `tests/`.
- Dependencies: `fpdf2`, `uharfbuzz` (PDF), `pypdf` (tests only). Font files for Latin, ₹ and Tamil are added to the repo.
- `.gitignore` gains `runs/`.
- Archive `add-launchscout-app`, then `improve-launchscout-ui`, before this change; its MODIFIED and REMOVED entries need their specs in place.
- The live run uses paid LLM and Serper calls, possibly several times.

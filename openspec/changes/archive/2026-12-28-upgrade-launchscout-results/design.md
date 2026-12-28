# Design

## Context

`crew.py` runs four agents; each stage's guardrail cleans output against a per-run `Ledger` (URL to retrieved text) from `grounding.py`. `run_research(inputs, on_stage_done, llm)` returns only the report string, so the ledger is lost. `app.py` renders one result from session state. See proposal.md for motivation.

## Goals / Non-Goals

**Goals:** every new view is derived by code from the verified report and the ledger; existing function signatures and test fakes keep working.

**Non-Goals:** judging whether a passage semantically supports a fact; currency conversion; price types beyond the five; scripts other than Latin and Tamil in the PDF.

## Decisions

**Layout.** New flat modules: `pricing.py` (types, price records), `evidence.py` (facts, passages, trust counts), `exports.py` (PDF, CSV), `runs.py` (save, list, load). All pure or file-only, so testable without Streamlit or a model.

**Keeping the evidence.** `run_research` returns a `str` subclass carrying the ledger, price-search log and settings. Existing callers and fakes that use plain strings still work; a plain string means no evidence. Depth travels in `inputs["depth"]`. Alternative: new parameters or a tuple, which would break every existing fake and caller.

**Passages.** For a fact with an amount, take about 300 characters around that amount in the cited page; otherwise the window sharing the most words; otherwise none. Shown with `st.text`, which interprets nothing. The UI calls it "retrieved text", not proof that the source supports the claim.

**Price types.** Keyword rules over a short window around each occurrence of the amount in the cited text: "for two"/"for 2"; "per month"/"monthly"/"weekly"/"subscription" (period kept); "per meal"/"a meal"/"per box"/"per tiffin"; "per dish"/"per plate"/"per item", or a menu-order page. Conflicting or absent cues give "other". Code rules are testable and cannot invent. Alternative: ask the model, which is the thing being checked. Charts use Altair (ships with Streamlit, so no new dependency; `st.bar_chart` cut off competitor names), one per type, currency and period; a range or "from" price is charted at its low end and labelled "from".

**Depth.** One table in `crew.py`: competitors 3/5/8, searches 6/15/30, iterations 12/20/30. `RecordingSearchTool` gets an optional maximum and counts attempts; each agent already has its own tool instance. Standard keeps today's competitor and iteration limits and adds a search cap.

**Price backfill.** Inside the market guardrail, after cleaning, guarded by a once-per-run flag because guardrails can be retried. For each competitor without a verified price: one search `"<name>" <city> price` through the recording search tool, read the top 2 result pages with the recording scrape tool, one model call to extract a `- Price: ... [source](url)` line, then `grounding.clean` plus the competitor-name check. The report guardrail writes the recovered price into the table if the writer left that cell "not found". Errors are caught and logged. Alternative: a fifth agent, which costs more and could search repeatedly.

**Report lines.** Depth and price-search lines are inserted after the title by code, after cleaning, so the checker cannot strip them and the model cannot write them.

**Run folders.** `runs/YYYYMMDD-HHMMSS`, with `-2`, `-3` on collision. `evidence.json` holds inputs, settings, stage findings, facts with passages, price records and the search log, not whole pages or keys. Reopening reads `report.md` and `evidence.json`; downloads for past runs come from the folder. The sidebar offers only folder names found under `runs/`. `runs.py` has one root setting that an autouse test fixture points at a temporary folder. Root `report.md` is still written, as the existing spec requires.

**PDF.** Built with `fpdf2` using plain-text calls only (no HTML or Markdown interpretation), with HarfBuzz shaping on. Fonts are bundled in `fonts/` so output does not depend on the machine. Task 1 proves shaping works with fallback fonts and tables, which the fpdf2 docs do not state; if it does not, switch fonts per text run and draw the table with `multi_cell`.

**CSV.** Standard library `csv`, UTF-8 with BOM so spreadsheets read ₹ and Tamil, with an apostrophe before cells starting `= + - @`, tab or return.

### New dependencies

| Dependency | Why | Why this one |
|---|---|---|
| `fpdf2==2.9.0` | Write the PDF | Small, pure Python, widely used, supports shaping; LGPL-3.0. WeasyPrint needs system libraries; ReportLab's Indic shaping is less established |
| `uharfbuzz==0.57.0` | Position Tamil glyphs correctly | The HarfBuzz binding fpdf2 uses; has a wheel for Intel macOS |
| `pypdf==7.4.2` (tests) | Read back the PDF in tests | Small, pure Python |
| Noto Sans and Noto Sans Tamil, Regular and Bold (font files) | ₹ and Tamil glyphs | Free under the SIL Open Font License, shipped with their licence |

### Existing tests that must change

Only tests of replaced behaviour in `tests/test_app.py`: the two tile tests, the three-tab test, and the success test's "no expanders" assertion (proof drawers are expanders). All other existing tests stay unmodified.

## Risks / Trade-offs

- [A passage can look relevant without supporting the claim] → label it as retrieved text; keep the README limitation.
- [Food-oriented price types give "other" for most other businesses] → safe default; document it.
- [The page lists several prices and a type cue belongs to another] → short window, conflicts become "other".
- [A recovered price is for a different product] → name check and type label; the reader can open the proof.
- [Extra searches and page reads add cost] → one pass, only for missing competitors, at most 2 pages each.
- [PDF text extraction cannot confirm Tamil shaping] → test for missing glyphs and embedded fonts, and inspect a rendered page by eye.
- [A live run meeting the screenshot conditions is not guaranteed] → never edit results. Three paid runs did not show the price search recovering a price (twice it found none, once it was not needed), so the user dropped that condition. Recovery is covered by offline tests only; the README says what happened in the sample run.

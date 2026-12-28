# Tasks

## 1. PDF foundation

- [x] 1.1 Add the pinned dependencies and verify the README install command succeeds and `python -m pytest` still passes
- [x] 1.2 Ask the user before downloading the four font files (name, source, size), add them with their licence, and verify a trial PDF with ₹ and Tamil, in paragraphs and a table, renders correctly by viewing it; record in design.md if the fallback approach is needed

## 2. Depth and price backfill

- [x] 2.1 Add depth limits and the search cap; verify with offline tests the three settings, that a capped search sends nothing, and that the default is Standard
- [x] 2.2 Add the one-pass price backfill with the competitor-name check; verify with a fake LLM and fake tools: recovered, still missing, not needed, error, another business's price, and no second pass on a guardrail retry
- [x] 2.3 Return the evidence with the report and add the settings and search lines; verify with crew tests and that existing crew tests pass unmodified

## 3. Evidence and prices

- [x] 3.1 Add `evidence.py` (facts, passages, trust counts, unverified list); verify with tests including a fact with no matching passage
- [x] 3.2 Add `pricing.py` (types, periods, comparability, proposed prices); verify with tests for each type, conflicting cues, ranges and model wording that disagrees with the source

## 4. Exports and saved runs

- [x] 4.1 Add PDF and CSV export; verify with tests for embedded fonts, no missing glyphs for ₹ and Tamil, literal markup, and formula-like cells
- [x] 4.2 Add `runs.py` and ignore `runs/`; verify with tests for four files, same-second runs, reopen, damaged folder, PDF failure and no key in any file

## 5. Interface

- [x] 5.1 Add the depth selector and trust panel, replacing the summary tiles; verify with AppTest and update only the tests listed in design.md
- [x] 5.2 Add the Competitors, Prices and Proof tabs and the three downloads; verify with AppTest, including that injected markup in a passage is not raw HTML
- [x] 5.3 Add the past-runs sidebar; verify with AppTest that reopening makes no research call
- [x] 5.4 Check the app at about 1024px and 390px wide and verify no sideways page scroll

## 6. Live run and documentation

- [x] 6.1 Run `python -m pytest` and verify the whole suite passes offline
- [x] 6.2 Make a real run in which the chart and "not comparable" list both have entries; verify against that run's `evidence.json` and view its PDF
- [x] 6.3 From that same run, replace `examples/sample_report.md` and retake `docs/screenshot.png`; verify they match and no key is visible
- [x] 6.4 Update the README (depth, backfill, price types, proof, exports, saved runs and what they contain, dependencies, sample input); verify each statement against the app and run the documented commands

## Workflow follow-up

- Archive `add-launchscout-app`, then `improve-launchscout-ui`, then this change.

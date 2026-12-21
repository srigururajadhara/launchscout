# Tasks

## 1. Setup

- [x] 1.1 Add `requirements.txt` with the pins from design decision 7, plus `streamlit`, `python-dotenv` and `pytest`; add `overrides.txt` for Intel Macs; verify `uv pip install --only-binary :all: --override overrides.txt -r requirements.txt` succeeds in the Python 3.12 `.venv` and `uv pip check` is clean apart from the Intel Mac `lancedb` mismatch
- [x] 1.2 Add `.gitignore` (`.env`, `.venv/`, `report.md`, caches) and `.env.example` (`MODEL`, provider key names, `SERPER_API_KEY`, no real values); verify with `git check-ignore .env .venv report.md`

## 2. Source grounding

- [x] 2.1 Write `grounding.py` (ledger, URL provenance, price matching, unsupported-fact replacement, recommendation labels, Sources rebuild) test-first; verify `pytest tests/test_grounding.py` covers every scenario in `specs/source-grounding/spec.md` and the Sources consistency scenario
- [x] 2.2 Write `tools.py` recording subclasses of the search and scrape tools with truncation and error handling, the scrape subclass overriding `_run` to fetch with `safe_get` and check the HTTP status before recording; verify mocked-HTTP tests show search links and 2xx pages are recorded, and error statuses, fetch exceptions and blocked URLs are not

## 3. Crew

- [x] 3.1 Write `crew.py` with the four agents (each with a distinct role, goal and backstory), four tasks with exact `expected_output` templates and earlier tasks as context, `Process.sequential`, guardrails, `output_file="report.md"`, stage callbacks and configuration check; verify fake-LLM tests show all roles, goals and backstories are non-empty and unique, task order and context, tools only on the first two agents, the 1-2 competitor and known-competitor instructions present, and missing settings named
- [x] 3.2 Verify with a fake-LLM end-to-end test that an invented URL and price injected by the first stage never reach later context or `report.md`, and that a missing report section or a wrong Key Competitors table triggers a retry

## 4. UI

- [x] 4.1 Write `app.py` with the form, input and configuration validation, per-agent status and findings, report display, download and error handling that redacts keys; verify with Streamlit `AppTest` (crew stubbed) covering blank fields, progress, mid-run failure and results surviving a rerun

## 5. Documentation and live check

- [x] 5.1 Write `README.md` with setup and run steps, limitations (source meaning is not checked), data sent to providers, sample input, and why `report.md` is saved with `output_file` instead of `FileWriterTool` (only verified text is saved); verify the run commands work as written from a fresh virtual environment
- [ ] 5.2 With real keys in `.env`, run the app on the sample input and confirm the Key Competitors table has at least 3 competitors, each with a price (not "not found") and a source link; open those links to confirm the prices, and spot-check at least five cited claims. If it fails, improve search and prompts and rerun; never invent data or relax source checks. Save the passing run's genuine report as `examples/sample_report.md`, linked from the README. If keys are unavailable or it still fails, leave this task open and say so
- [ ] 5.3 After the live run passes, capture a real screenshot of the app showing its results, with no API keys visible, save it as `docs/screenshot.png` and embed it in the README; verify the image renders in the README preview
- [ ] 5.4 Run a second, different idea and city with no code changes and confirm the report concerns only the new inputs, then run the full `pytest` suite and confirm it passes

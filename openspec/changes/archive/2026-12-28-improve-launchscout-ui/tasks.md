# Tasks

## 1. Theme and start screen

- [x] 1.1 Add `.streamlit/config.toml` and the static `STYLE` block in `app.py`; verify the app starts with no config warnings and that text, gray text and button label colors reach 4.5:1 by calculating contrast from the configured values
- [x] 1.2 Add the hero, subtitle, form card with idea and city side by side, and the "Try the millet example" button; verify with AppTest that clicking it fills the three fields, clears competitors and runs no research, and that blank-field and missing-setting tests still pass after selecting buttons by label or key

## 2. Progress tracker

- [x] 2.1 Replace `st.status` with the four-step tracker and per-step findings; verify with AppTest the mid-run states (done, working, waiting, waiting), the all-done state, and that a mid-run failure marks the failed step, keeps earlier findings and redacts both keys

## 3. Results

- [x] 3.1 Add the report-counting function and three summary tiles; verify with AppTest using a mixed table (sourced, unsourced, all "not found" rows) and an empty report
- [x] 3.2 Add the download button above the Report, Agent findings and Sources tabs and mute "not found" table cells; verify with AppTest the tab contents, that results survive a rerun without a new run, that `$` stays escaped, and that the download data is unchanged
- [x] 3.3 Add the injected-markup test from design.md; verify it passes, and that it fails when the report is temporarily rendered with `unsafe_allow_html=True`

## 4. Verification

- [x] 4.1 Run `python -m pytest` and verify the whole suite passes
- [x] 4.2 Run the app and check it at about 1024px and 390px wide: no sideways page scroll, stacked fields and tiles on the phone width, tables scroll in their own box, background and cards look as specified
- [x] 4.3 Run `git status` and verify only `app.py`, `.streamlit/config.toml`, `tests/`, `docs/screenshot.png`, `README.md` and this change's files differ, with `requirements.txt` untouched

## 5. Screenshot

- [x] 5.1 Retake `docs/screenshot.png` from a real run of the millet example, showing the filled form, tracker, summary tiles and start of the report table; verify by viewing the image that all four are visible and no API key appears
- [x] 5.2 Update the README paragraph describing the screenshot to match the new run (date, what the prices mean); verify every statement in it against the image and that run's `report.md`

## Workflow follow-up

- Archive `add-launchscout-app` first, then this change.

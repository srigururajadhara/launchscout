# Proposal

## Why

The page is a bare form followed by a long column of text: progress is hard to read while a run takes minutes, and the findings, report and sources are not separated. A clearer, friendlier layout makes a run easier to follow and its result easier to judge.

## What Changes

- Light theme in a new `.streamlit/config.toml` (warm off-white, white cards, deep teal primary, serif headings, rounded corners) plus one static CSS block for paper grain, card shadows, spacing and table styling.
- Start screen with a hero title and subtitle, the form in a card (idea and city side by side), and a "Try the millet example" button.
- Four-step progress tracker showing each agent as waiting, working or done (failed if the run stops there).
- Results with three summary tiles, a download button, and Report, Agent findings and Sources tabs. "not found" table cells are muted on screen.
- Layout works on a narrow laptop window and a phone-width window.
- Existing behavior is kept: validation errors, mid-run failure reporting, key redaction, results surviving reruns, literal `$` in prices.
- A test proves that markup in model, search or scraped text is never passed to the page as raw HTML.
- UI tests updated; `docs/screenshot.png` retaken from a real run, and the README paragraph that describes the screenshot updated to match it.

Out of scope: `crew.py`, `grounding.py`, `tools.py`, the report's content and the downloaded `report.md`, dark theme, new dependencies.

## Capabilities

### New Capabilities

- `research-ui`: adds requirements for theme and layout, example input, progress tracker, result views and safe rendering. The capability is defined by the not-yet-archived `add-launchscout-app` change, so `openspec/specs/` does not list it yet; this delta only adds requirements and replaces none.

### Modified Capabilities

None.

## Impact

- `app.py`, `.streamlit/config.toml` (new), `tests/test_app.py`, `docs/screenshot.png`, and the screenshot paragraph in `README.md`.
- No new dependencies. Streamlit stays at 1.68.0.
- Archive `add-launchscout-app` before this change so the `research-ui` spec is built in order.
- Retaking the screenshot needs a real run, which uses metered LLM and Serper calls.

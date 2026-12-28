# Design

## Context

`app.py` is one short script: a form, an `st.status` log while the crew runs, then expanders and the report, kept in `st.session_state.result`. The crew calls `on_stage_done(index, role, output)` after each agent, on the script thread, which is the only progress signal. Streamlit is pinned at 1.68.0. All model, search and scraped text currently goes through `st.markdown` without `unsafe_allow_html`.

## Goals / Non-Goals

**Goals:** meet the `research-ui` delta using built-in Streamlit widgets, keeping `app.py` a single readable script.

**Non-Goals:** changing the crew, the report or the download; dark theme; custom components; progress within a single agent's work.

## Decisions

**Theme in config, decoration in one CSS constant.** `config.toml` sets `base="light"`, `backgroundColor`, `secondaryBackgroundColor`, `primaryColor`, `textColor`, `grayTextColor`, `headingFont="serif"`, `baseRadius` and `showWidgetBorder`. A module constant `STYLE` holds what config cannot express: the SVG-noise background, card shadows, spacing and table rules. It is the only call with `unsafe_allow_html=True` and takes no interpolation. CSS targets `st-key-*` classes (from widget/container `key`s) where possible, and `data-testid` otherwise. Alternative: HTML cards and tracker built as strings; rejected because it puts dynamic text next to raw HTML.

**Tracker.** A row of four `st.columns`, each a bordered container with the role name and a state (waiting, working, done, failed) given in words plus an icon, so it does not rely on color. It is redrawn into one `st.empty` from `(number of finished stages, running or failed)`. While running and after a failure, one expander per finished stage sits under the row. After success the expanders are left out, because the Agent findings tab holds the same text. It replaces `st.status`, which has no waiting state. After `run_research` returns or fails, the app calls `st.rerun()` so the saved result is drawn on a clean page; redrawing the live slot in the same run left the live expanders behind in AppTest. Alternative: four stacked `st.status` boxes; rejected as too tall for the results to follow.

**Summary tiles.** A pure function in `app.py` reads the verified report: rows of the `## Key Competitors` table containing a link, Price cells containing a link, and `-` entries under `## Sources`. It reuses the table and link helpers in `grounding.py` (imported, not changed), so cells with `\|` split the same way the report was checked. Shown with `st.metric(border=True)`. Alternative: count from the crew's ledger; rejected because the tiles must describe the report and `crew.py` is not to change.

**Muting "not found".** For display only, a table cell that is `not found` (optionally after a `Price:`-style label) is wrapped in Streamlit's `:gray[...]` markdown directive. No HTML is needed. The download gets the original string. Muting happens before the existing `$` escaping in the shared `markdown()` helper, so findings and report behave alike.

**Example button.** A plain `st.button` above the form with an `on_click` callback that sets the four widget keys in session state, which Streamlit allows because callbacks run before widgets are drawn. It leaves any earlier result on screen.

**Safety test.** With the crew stubbed to return `<script>` and `<img onerror>` strings in findings, report and error, assert that the only element with `proto.allow_html` set is the `STYLE` block and that the page has no `st.html` element.

**Narrow windows.** `layout="centered"`; `st.columns` already stacks below 640px. CSS lets markdown tables scroll sideways inside their own box with a minimum cell width, and lets long URLs wrap.

## Risks / Trade-offs

- [`data-testid` selectors can change between Streamlit releases] → the version is pinned, and a broken selector only loses decoration.
- [AppTest cannot check appearance or width] → check contrast by calculation and look at the running app at laptop and phone widths.
- [A known competitor with nothing verified appears in the table but is not counted as found] → intended: the tile counts sourced rows.
- [A real run can fail on rate limits or return few competitors] → rerun before capturing; do not edit the output.
- [The screenshot could show a key] → the app never displays settings and redacts errors; still inspect the image before committing.

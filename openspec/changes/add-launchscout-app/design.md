# Design

## Context

Greenfield project; see proposal.md for motivation. The API notes below were read from the CrewAI 1.15.54 source (Python >=3.10,<3.14):

- A task runs its guardrail, then writes `output_file`, then fires callbacks.
- `SerperDevTool` returns a dict of results with links. `ScrapeWebsiteTool` returns page text and does not check the HTTP status.
- OpenAI, Anthropic and Gemini models have native providers (the latter two need extras); other providers go through LiteLLM.

## Goals / Non-Goals

**Goals:**
- Enforce source grounding in code.
- Keep the code small: a few flat modules, no framework of our own.

**Non-Goals:**
- Checking that a source's meaning supports a claim (only URL provenance and price amounts are checked).
- Accounts, persistence, run history, concurrent multi-user hosting.
- Hierarchical process, pitch deck agent, weekly re-runs.

## Decisions

**1. Layout.** `crew.py` (agents, tasks, crew, `run_research(inputs, on_stage_done)`), `tools.py` (recording tools), `grounding.py` (pure verification functions), `app.py` (Streamlit), `tests/`. `crew.py` stays free of Streamlit so it can run and be tested alone. Alternative: CrewAI's YAML/JSON scaffold, excluded by the request.

**2. Recording tools and a per-run ledger.** Thin subclasses of the two CrewAI tools record into a ledger (URL → retrieved text) created for each run. The search subclass records links with their title and snippet. The scrape subclass overrides `_run`: it fetches with `crewai_tools.security.safe_requests.safe_get` (keeping its URL and redirect checks), checks the HTTP status, and only on a 2xx response parses the page and records its visible text (elements marked hidden are dropped, so expired offers left in the HTML are not citable). The inherited `_run` cannot be reused because it discards the status. The agent receives page text truncated to about 8,000 characters to limit cost; the ledger keeps the full text. A tool error returns a short message to the agent instead of ending the run. Alternative: parsing agent message logs, which is brittle.

**3. Verification as a task guardrail.** Each of the four tasks has a guardrail that calls `grounding.py` and returns cleaned text, so unsupported facts never become context for the next agent, and `output_file` saves only verified text. Alternative: rely on prompts (cannot guarantee anything), or fail and retry on any bad citation (slow, costly, may never pass). Retries are used only for structural failures such as a missing report section.

**4. Agents.** Each agent gets its own role, goal and backstory written for its job (finding competitors, reading customer feedback, deciding strategy, writing the report). They are generic over idea and city, with run inputs interpolated.

**5. A checkable output format.** Each `expected_output` prescribes an exact Markdown template:
- A fact is one bullet or table cell ending in `[source](url)`, or the literal `not found`.
- Advice starts with `Recommendation:`; proposed amounts read `Proposed: …`.

The verifier treats every bullet, table data cell and prose sentence as a factual claim unless it is a heading, `not found`, or advice so labelled. Advice labels are honoured only in Market Gap, Recommended Positioning and 30-Day Launch Plan sections. A competitor's name cell is kept only if the row or its bullets retain a verified source. When fewer than three competitors survive, code adds the "no more were found" note, since a model-written sentence without a source would be removed. Price amounts (currency symbol or code plus number) are normalised for separators and matched against the ledger text of the cited URLs. In a `Price` bullet or price column, numbers without a currency are matched too; search rank and URL text are kept out of the ledger so they cannot satisfy that match. Alternative: structured Pydantic output, which is more rigid but handles guardrails, matrices and free-form plans less simply; revisit if Markdown parsing proves fragile.

**6. Report Writer saves the file.** The report task uses `output_file="report.md"`, not `FileWriterTool`: a tool call writes whatever the agent passes it before any guardrail runs, while `output_file` is written after, so only verified text is saved. The README explains this. Its guardrail checks the six sections and the Key Competitors table (columns Competitor | Price | Channel | Strength | Weakness, one row per researched competitor), and rebuilds Sources from the verified citations, so Sources is never model-written. The UI reads the report from the task result, not from disk.

**7. Progress through callbacks.** `run_research` passes a per-task callback. Because the process is sequential, the UI knows the next agent is working when one finishes, and writes findings into `st.status` from the same thread. Results go in `st.session_state` so the download button does not re-run research. Alternative: event bus or background thread, unnecessary here.

**8. Configuration.** `MODEL` (e.g. `anthropic/<model-id>` or `openai/<model-id>`), the matching provider key and `SERPER_API_KEY` come from `.env` via `python-dotenv`. No model is hard-coded. `requirements.txt` pins `crewai[tools,anthropic,google-genai,litellm]` and `crewai-tools` to 1.15.54. Setup uses `uv pip install --override overrides.txt`: CrewAI requires `lancedb>=0.33`, which has no Intel macOS build, so `overrides.txt` substitutes 0.25.3 on Intel Macs only. The app does not use CrewAI memory, the only feature that loads lancedb, and `pip check` reports that one mismatch there. Alternatives rejected: CrewAI 1.6.1, which installs cleanly but has no `safe_get`; building lancedb from source; Docker. `MAX_RPM` sets the crew's `max_rpm` (default 8) to reduce rate-limit failures; a value that is not a positive whole number is reported before a run. CrewAI tracing is disabled so runs do not prompt or upload traces.

**9. Testing.** pytest covers the verifier, tools (with mocked HTTP) and the crew wiring (with a fake LLM), all offline. One live run with real keys produces the sample output; it is never hand-written.

## Risks / Trade-offs

- [Fewer than 3 competitors end up with a sourced price] → The live check fails. Improve search queries, scraping of pricing pages and prompts, then rerun; never invent data or loosen the verifier.
- [Model ignores the format] → Unrecognised factual lines become "not found", which fails safe but can thin the report; templates include examples.
- [A real source is cited for a claim it does not support] → Not detected; the README says to spot-check sources.
- [A correct price written differently from the source, e.g. converted currency] → Becomes "not found"; prompts require prices exactly as written.
- [Review sites block scraping] → Search snippets are citable, so feedback can still be sourced; otherwise "not found".
- [Scraped pages carry prompt injection] → Agents only have search and read tools; the verifier still applies to all output.
- [Cost and duration of a run] → Page truncation and a per-agent iteration limit.
- [`report.md` shared between sessions] → Acceptable for a local single-user app; on-screen and downloaded content come from the session's own result.

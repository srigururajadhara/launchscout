# LaunchScout

Competitor research for a new business. Enter an idea, a city and a target customer, and four
CrewAI agents produce a short report in which every fact carries a source link or reads "not found".

![LaunchScout showing the filled form, the four finished agents, summary counts and the report table](docs/screenshot.png)

| Agent | Job | Tools |
|---|---|---|
| Market Researcher | 3-5 competitors with price, offers, channels | web search, page reader |
| Review Analyst | What customers like and complain about | web search, page reader |
| Strategy Analyst | Comparison matrix, market gap, price and positioning | none |
| Report Writer | Writes `report.md` | none |

They run one after another, each using the earlier findings.

## Setup

You need Python 3.12, an API key for an LLM provider, and a [Serper](https://serper.dev) key.
Both services are metered and may cost money.

```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install uv
uv pip install --only-binary :all: --override overrides.txt -r requirements.txt
cp .env.example .env               # then fill it in
streamlit run app.py
```

In `.env`, set `MODEL` as `provider/model-id` (for example `anthropic/...`, `openai/...` or
`gemini/...`), that provider's key, and `SERPER_API_KEY`.

`MAX_RPM` caps LLM requests per minute (default 8) to avoid rate-limit failures. A run pauses
when it reaches the cap, so raise it if your account allows more and you want faster runs.

**Why `uv` and `overrides.txt`:** CrewAI requires `lancedb` 0.33 or newer, which has no Intel
macOS build. On Intel Macs only, `overrides.txt` installs 0.25.3 instead. LaunchScout does not use
CrewAI memory, the only feature that needs it. `uv pip check` reports this one mismatch on Intel Macs.

Run the tests (no keys or network needed):

```bash
python -m pytest
```

## Sample input

| Field | Value |
|---|---|
| Business idea | Healthy millet meal box service |
| City | Coimbatore |
| Target customer | Working professionals |
| Known competitors | (leave blank) |

## Sample output

[examples/sample_report.md](examples/sample_report.md) is the unedited report from a real run of the
sample input with `openai/gpt-6-luna`, on 22 December 2026. Prices and pages change, so a new run
will differ.

Read it as a starting point, not as finished advice. The source check proves that each price appears
on the page it cites, not that the price is for a comparable product. In this report, Mummy's Cloud
Kitchen's "from ₹180 per meal" is a starting price for diet meals, and the two Swiggy prices are for
single dishes, not meal boxes. Weaknesses and complaints are "not found" for two of the three
competitors.

The screenshot at the top is a separate run, taken in the app on 23 December 2026 with the input from the **Try the millet example** button (healthy millet meal boxes delivered for lunch, Coimbatore, office workers aged 25 to 40). Search results vary, so it shows different competitors and prices from the sample report. Only Mummy's Cloud Kitchen's "from ₹180 per meal" is a price for diet meals, and it is a starting price; the other three prices in that run are for single dishes, not meal boxes.

## Report sections

Key Competitors (table: Competitor, Price, Channel, Strength, Weakness), Customer Complaints,
Market Gap, Recommended Positioning, 30-Day Launch Plan, Sources.

Offers and the full comparison matrix appear in the agents' findings on screen.

## How sources are checked

The code, not just the prompts, enforces these rules on every agent's output:

- A link counts only if a search returned it, or the page was read with an HTTP 2xx status, in this run.
- Text hidden on a page is ignored. Prices hidden only by a site's stylesheet rules can still slip through.
- A price must appear, with the same currency, in the text retrieved from the page it cites.
  In a `Price` bullet or column, a number without a currency must appear there too.
- Anything else reads "not found". The Sources section is built by the code.
- The app's own advice is labelled `Recommendation:` or `Proposed:`.

**Limitation:** the check cannot tell whether a real page actually supports a claim that is not a
price, or whether a price belongs to the product named. It also does not judge how good a source is,
and the summary may say "reviewers" where the page shows a single review. Open the sources before
acting on the report.

A run makes many searches: the sample input used roughly 60 to 100 Serper queries per run.

## Why `report.md` is saved with `output_file`, not `FileWriterTool`

`FileWriterTool` is called by the agent while it is still working, so it writes whatever the model
produced, before any check. The report task uses CrewAI's `output_file` instead, which is written
after the source check has cleaned the output. Only verified text is saved.

## What is sent where

- Your idea, city, target customer and known competitors go to your LLM provider, and appear in
  search queries sent to Serper.
- The app requests pages directly from the websites it reads.
- CrewAI collects anonymous telemetry. Set `CREWAI_DISABLE_TELEMETRY=true` in `.env` to turn it off.

`report.md` is overwritten by each run. The app is meant for one person running it locally.

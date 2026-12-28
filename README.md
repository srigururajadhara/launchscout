# LaunchScout

Competitor research for a new business. Enter an idea, a city and a target customer, and four
CrewAI agents produce a short report in which every fact carries a source link or reads "not found".

![LaunchScout showing the filled form, the four finished agents, the trust panel and the price chart](docs/screenshot.png)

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

Click **Try the millet example**, then choose **Quick**.

| Field | Value |
|---|---|
| Business idea | Healthy millet meal boxes delivered for lunch |
| City | Coimbatore |
| Target customer | Office workers, age 25 to 40 |
| Known competitors | (leave blank) |
| Research depth | Quick |

## Sample output

[examples/sample_report.md](examples/sample_report.md) is the unedited report from a real run of the
sample input with `openai/gpt-6-luna`, on 27 December 2026. The screenshot at the top is from the
same run, with the Prices tab open. Prices and pages change, so a new run will differ.

In that run the first pass found no price for Mealzy, so the app searched once more and recovered
₹15,120. Do not expect that every time: in the two earlier runs that searched again, it found nothing.

Read the report as a starting point, not as finished advice. The source check proves that each price
appears on the page it cites, not that the price is for a comparable product:

- Mealzy's ₹15,120 comes from a third-party directory, not Mealzy's own site, and is for a 26-day
  weight-loss meal plan. The app lists it as "other" and does not chart it.
- HIL Foods' ₹280 to ₹350 per meal is the only comparable price, charted at its low end.
- Neither price is stated to be for a millet lunch box.
- Only two competitors could be verified, and HIL Foods' complaint is a single review.

## Using the results

Pick **Quick**, **Standard** (the default) or **Deep** before you start. The report states which was used.

| Depth | Competitors | Searches per research agent | Steps per agent |
|---|---|---|---|
| Quick | up to 3 | 6 | 12 |
| Standard | up to 5 | 15 | 20 |
| Deep | up to 8 | 30 | 30 |

Competitors you name are always included, even beyond the limit. If fewer than 3 competitors have a
price after market research, the app searches once more for each one still missing a price (one
search and up to two pages each, on top of the limits). A price found this way is kept only if its
page also names that competitor. Otherwise it stays "not found" and the report says so.

A finished run shows a trust panel (verified facts, "not found", competitors with a price, sources
used, and what could not be verified), then these tabs:

- **Competitors:** one card each, with source links.
- **Prices:** charts of per-meal and subscription prices, kept apart by type, currency and period.
  Every other verified price is listed as "not comparable". The app's own proposal is shown
  separately and labelled "Proposed".
- **Proof:** for each cited fact, the text retrieved from its source and a link to it.
- **Report**, **Agent findings** and **Sources**.

A price's type (per meal, per dish, for two, subscription or other) is read from the words next to
the amount on the source page, not from the model. Unclear or conflicting wording gives "other". The
types suit food businesses; most other prices will read "other".

## Exports and past runs

You can download the report as Markdown or PDF and the competitor table as CSV. Each successful run
is also saved in `runs/<timestamp>/` as `report.md`, `report.pdf`, `competitors.csv` and
`evidence.json`, and can be reopened from the sidebar without researching again. `runs/` is not
committed to Git. `evidence.json` holds your inputs, the agents' findings and passages of retrieved
text, so check it before sharing. It does not hold API keys.

The PDF renders ₹ and Tamil using the Noto fonts in `fonts/` (SIL Open Font License). Other scripts
and emoji may be missing from it. The PDF uses `fpdf2` and `uharfbuzz`; `pypdf` is used by the tests.

## Report sections

Key Competitors (table: Competitor, Price, Channel, Strength, Weakness), Customer Complaints,
Market Gap, Recommended Positioning, 30-Day Launch Plan, Sources.

Lines under the title state the depth and whether an extra price search was made.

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

A run makes many searches. The depth setting caps them: see [Using the results](#using-the-results).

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

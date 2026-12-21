# Proposal

## Why

Someone planning a new business needs to know who the competitors are, what customers dislike about them and where the gap is. Doing this by hand takes days, and asking a chatbot yields unsourced and often invented prices and claims. LaunchScout produces a short, source-backed competitor report for any idea and city.

## What Changes

- New Streamlit app with a form: business idea, city, target customer, optional known competitors.
- Four CrewAI agents run sequentially (Market Researcher, Review Analyst, Strategy Analyst, Report Writer), each with a distinct role, goal and backstory, and each task with an exact expected output and using earlier output as context.
- Every factual price and claim carries a source URL that a research tool returned during the run; otherwise it reads "not found". This is checked in code, not only requested in prompts.
- The report's Key Competitors section is a table: Competitor | Price | Channel | Strength | Weakness.
- The UI shows which agent is working and what each one found, and offers `report.md` for download.
- Configuration (LLM model and API keys) comes from `.env`; no code changes are needed for a different idea or city.
- Project files: `requirements.txt`, `.env.example`, `.gitignore`, `README.md` with run steps, a real app screenshot (added after the live run), sample input and sample output.

Out of scope: hierarchical process, pitch deck agent, weekly re-runs, the CrewAI JSON scaffold.

## Capabilities

### New Capabilities

- `competitor-research`: the inputs accepted, the research sequence and what each stage delivers.
- `source-grounding`: how prices and claims are tied to sources retrieved during the run.
- `research-report`: the structure, saving and download of the final report.
- `research-ui`: the form, live progress, error display and project setup a user sees.

### Modified Capabilities

None. The project has no existing specs.

## Impact

- Greenfield: the repository holds only `openspec/` and an empty Python 3.12 `.venv`.
- New dependencies: `crewai`, `crewai-tools`, `streamlit`, `python-dotenv`, `pytest`.
- External services, both paid or metered: an LLM provider and Serper (search). Scraping requests go directly to third-party sites.
- The user's business idea, city and target customer are sent to the LLM provider and appear in search queries sent to Serper.

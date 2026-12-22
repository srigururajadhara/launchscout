"""The LaunchScout crew: four agents run in sequence, each checked against its sources."""

import os
import re

from crewai import LLM, Agent, Crew, Process, Task

import grounding as g
from grounding import Ledger
from tools import RecordingScrapeTool, RecordingSearchTool

ROLES = ["Market Researcher", "Review Analyst", "Strategy Analyst", "Report Writer"]
REPORT_PATH = "report.md"
DEFAULT_MAX_RPM = 8  # LLM requests per minute, low enough for most rate limits

RULES = """
Rules for every answer:
- A fact is one bullet or table cell ending in [source](URL), using a URL that your
  tools returned or that appears in the earlier findings.
- If you cannot find something, write exactly: not found. Never guess or invent.
- Copy prices exactly as the source writes them, with the same currency. Never convert.
- Use plain Markdown in the exact layout asked for, with no code fences.
- Inside a table cell, write any "|" character as "\\|".
"""

ADVICE_RULES = """
- Your own advice must start with "Recommendation:". Any amount you propose must be
  written as "Proposed: <amount>". Never present your advice as a fact.
"""


class SearchFailed(RuntimeError):
    pass


def missing_settings(env):
    """Names of the settings a run needs that are not set."""
    model = env.get("MODEL", "").strip()
    missing = [] if model else ["MODEL"]
    if model:
        provider = model.split("/")[0].lower() if "/" in model else "openai"
        keys = {
            "openai": ["OPENAI_API_KEY"],
            "anthropic": ["ANTHROPIC_API_KEY"],
            "gemini": ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
        }.get(provider)
        if keys and not any(env.get(k, "").strip() for k in keys):
            missing.append(keys[0])
    if not env.get("SERPER_API_KEY", "").strip():
        missing.append("SERPER_API_KEY")
    rpm = env.get("MAX_RPM", "").strip()
    if rpm and not (rpm.isdecimal() and int(rpm) > 0):
        missing.append("MAX_RPM (a positive whole number)")
    return missing


def parse_names(text):
    names = {}
    for name in re.split(r"[,\n;]", text or ""):
        if name.strip():
            names.setdefault(name.strip().casefold(), name.strip())
    return list(names.values())


def _checks(ledger, known):
    """One guardrail per stage, sharing what has been verified so far."""
    state = {"competitors": [], "sourced": 0, "searches_ok": 0, "search_errors": 0}

    def require_search():
        ok = ledger.searches_ok - state["searches_ok"]
        errors = len(ledger.search_errors) - state["search_errors"]
        state["searches_ok"], state["search_errors"] = ledger.searches_ok, len(ledger.search_errors)
        if errors and not ok:
            raise SearchFailed(
                f"Every web search failed ({ledger.search_errors[-1]}). "
                "Check SERPER_API_KEY and your Serper credits."
            )

    def market(output):
        require_search()
        raw = output.raw
        if "### " not in raw and g.NOT_FOUND not in raw.lower():
            return False, "Put each competitor under its own '### Name' heading."
        text = g.clean(raw, ledger, known)
        text = g.limit_blocks(text, max(5, len(known)))
        state["sourced"] = sum(
            any(url in ledger for url in g._links(block))
            for block in re.split(r"^### ", text, flags=re.M)[1:]
        )
        text = g.ensure_blocks(text, known, ["Price", "Offers", "Channels"])
        state["competitors"] = g.competitor_names(text)
        if not text.startswith("## Competitors"):
            text = f"## Competitors\n{text}"
        return True, g.add_shortfall_note(text, "Competitors", state["sourced"])

    def review(output):
        require_search()
        names = state["competitors"]
        text = g.clean(output.raw, ledger, [*known, *names])
        return True, g.ensure_blocks(text, names, ["Likes", "Complaints"])

    def strategy(output):
        names = state["competitors"]
        text = g.clean(output.raw, ledger, [*known, *names])
        problems = g.check_table(text, "Comparison Matrix", names)
        problems += [
            f"missing section '## {s}'"
            for s in ("Market Gap", "Recommended Positioning")
            if f"## {s}" not in text
        ]
        return (False, "; ".join(problems)) if problems else (True, text)

    def report(output):
        names = state["competitors"]
        text = g.clean(output.raw, ledger, [*known, *names])
        problems = g.check_report(text, names)
        if problems:
            return False, "; ".join(problems)
        text = g.add_shortfall_note(text, "Key Competitors", state["sourced"])
        return True, g.rebuild_sources(text)

    return [market, review, strategy, report]


def _agents(llm, ledger):
    def research_tools():
        return [RecordingSearchTool(ledger=ledger), RecordingScrapeTool(ledger=ledger)]

    def agent(role, goal, backstory, tools=()):
        return Agent(
            role=role, goal=goal, backstory=backstory, tools=list(tools),
            llm=llm, max_iter=20, allow_delegation=False, verbose=False,
        )

    return [
        agent(
            ROLES[0],
            "Find the real businesses in {city} competing for {customer} against this idea: "
            "{idea}, with their prices, offers and channels.",
            "You are a field researcher who has mapped local markets for years. You trust a "
            "business's own website over directories and would rather report a gap than guess.",
            research_tools(),
        ),
        agent(
            ROLES[1],
            "Find what customers like and complain about for each competitor in {city}.",
            "You read reviews, forums and local press for a living. You report recurring "
            "themes in customers' own terms and never turn one opinion into a trend.",
            research_tools(),
        ),
        agent(
            ROLES[2],
            "Find the gap in the {city} market for {idea} and decide how to price and "
            "position it for {customer}.",
            "You are a pricing strategist who has launched small businesses. You argue only "
            "from the evidence in front of you and keep facts and advice clearly apart.",
        ),
        agent(
            ROLES[3],
            "Write a short, accurate report a first-time founder of {idea} in {city} can act on.",
            "You are an editor who turns research into plain, practical documents. You add no "
            "facts of your own and you keep every source link next to what it supports.",
        ),
    ]


MARKET_TASK = """Research competitors for this business.
Idea: {idea}
City: {city}
Target customer: {customer}
Known competitors named by the user (research each one): {competitors}

Find 3 to 5 real competitors serving {city}. Search for competitors, then search for each
one's pricing (for example "<name> {city} price", "<name> fees", "<name> menu") and read
its pricing or services page. Prefer competitors that publish prices. If you can verify
only one or two, report only those. Do not pad the list."""

MARKET_OUTPUT = """Exactly this layout, one block per competitor:
## Competitors
### <Competitor name>
- Price: <price as the source writes it> [source](URL)
- Offers: <what they sell or include> [source](URL)
- Channels: <how they market or sell> [source](URL)
""" + RULES

REVIEW_TASK = """For every competitor in the earlier findings, search for reviews of it in
{city} (for example "<name> {city} reviews", "<name> complaints") and read useful pages."""

REVIEW_OUTPUT = """Exactly this layout, one block per competitor, same names as before:
## Customer Feedback
### <Competitor name>
- Likes: <one recurring like> [source](URL)
- Complaints: <one recurring complaint> [source](URL)
You may repeat the Likes and Complaints bullets. """ + RULES

STRATEGY_TASK = """Using only the earlier findings, compare the competitors, find the market
gap for {idea} and recommend a price and positioning for {customer}. You have no tools."""

STRATEGY_OUTPUT = """Exactly this layout, with one table row for every competitor in the
market research (none added, none left out):
## Comparison Matrix
| Competitor | Price | Offers | Channel | Strength | Weakness |
|---|---|---|---|---|---|
| <name> | <price> [source](URL) | ... [source](URL) | ... | ... | ... |
## Market Gap
- <evidence> [source](URL)
- Recommendation: <the gap to fill>
## Recommended Positioning
- Proposed: <price for the new business>
- Recommendation: <positioning>
""" + RULES + ADVICE_RULES

REPORT_TASK = """Write the final report for {idea} in {city}, aimed at {customer}, using only
the earlier findings. Keep every source link. You have no tools."""

REPORT_OUTPUT = """Exactly these '##' sections in this order, and no Sources section (it is
added automatically):
# Competitor report: <idea> in <city>
## Key Competitors
| Competitor | Price | Channel | Strength | Weakness |
|---|---|---|---|---|
| <name> | <price> [source](URL) | <channel> [source](URL) | <strength> [source](URL) | <weakness> [source](URL) |
(one row for every competitor in the market research; any unknown cell reads not found)
## Customer Complaints
### <Competitor name>
- <complaint> [source](URL)
## Market Gap
- <evidence> [source](URL)
- Recommendation: <the gap to fill>
## Recommended Positioning
- Proposed: <price>
- Recommendation: <positioning>
## 30-Day Launch Plan
### Week 1
- Recommendation: <action>
### Week 2
- Recommendation: <action>
### Week 3
- Recommendation: <action>
### Week 4
- Recommendation: <action>
""" + RULES + ADVICE_RULES


def build_crew(inputs, llm, ledger, on_stage_done=None):
    known = parse_names(inputs.get("competitors", ""))
    specs = [
        (MARKET_TASK, MARKET_OUTPUT),
        (REVIEW_TASK, REVIEW_OUTPUT),
        (STRATEGY_TASK, STRATEGY_OUTPUT),
        (REPORT_TASK, REPORT_OUTPUT),
    ]
    agents = _agents(llm, ledger)
    tasks = []
    for i, ((description, expected), check) in enumerate(zip(specs, _checks(ledger, known))):
        options = {}
        if i == len(specs) - 1:
            options["output_file"] = REPORT_PATH  # written after the guardrail has cleaned it
        if on_stage_done:
            options["callback"] = lambda out, i=i: on_stage_done(i, ROLES[i], out.raw)
        tasks.append(
            Task(
                description=description, expected_output=expected, agent=agents[i],
                context=list(tasks), guardrail=check, **options,
            )
        )
    return Crew(
        agents=agents, tasks=tasks, process=Process.sequential, tracing=False, verbose=False,
        max_rpm=int(os.environ.get("MAX_RPM", "").strip() or DEFAULT_MAX_RPM),
    )


def run_research(inputs, on_stage_done=None, llm=None):
    """Run the crew and return the verified report, which is also saved to report.md."""
    crew = build_crew(inputs, llm or LLM(model=os.environ["MODEL"]), Ledger(), on_stage_done)
    values = {k: str(inputs.get(k, "")).strip() for k in ("idea", "city", "customer")}
    values["competitors"] = ", ".join(parse_names(inputs.get("competitors", ""))) or "none"
    return crew.kickoff(inputs=values).raw

"""Research depth and the one-off price search, offline with fake tools and models."""

import pytest
from crewai.llms.base_llm import BaseLLM

import crew as c
import tools
from grounding import Ledger
from test_crew import INPUTS, MARKET, REPORT, REVIEW, STRATEGY, TABLE, s, script

PAGE = "https://zen.example/menu"
OTHER = "https://other.example/menu"


class Search:
    """Stands in for the recording search tool: records pages like the real one."""

    def __init__(self, ledger, pages, fail=False):
        self.ledger, self.pages, self.fail, self.queries = ledger, pages, fail, []

    def _run(self, search_query):
        self.queries.append(search_query)
        if self.fail:
            raise RuntimeError("serper down")
        for url, text in self.pages.items():
            self.ledger.add(url, text)
        return {"organic": [{"link": u, "title": "t", "snippet": t} for u, t in self.pages.items()]}


class Scrape:
    def __init__(self):
        self.urls = []

    def _run(self, website_url):
        self.urls.append(website_url)
        return f"Content of {website_url}"


class Extractor(BaseLLM):
    reply: str = ""
    calls: int = 0

    def call(self, messages, *args, **kwargs):
        self.calls += 1
        return self.reply


def extractor(line):
    return Extractor(model="extractor", reply=line)


BLOCKS = f"""## Competitors
### Acme Yoga
- Price: ₹1,499 per month {s()}
### Zen Studio
- Price: not found"""


def backfill(pages, line, fail=False, text=BLOCKS):
    ledger = Ledger()
    ledger.add("https://acme.example/pricing", "Acme Yoga ₹1,499 per month")
    search, llm = Search(ledger, pages, fail), extractor(line)
    record = {}
    market = c._checks(ledger, ["Zen Studio"], record=record,
                       price_tools=lambda: (search, Scrape()), llm=llm)[0]
    ok, out = market(type("Out", (), {"raw": text})())
    assert ok
    return out, record, search, llm, market


@pytest.mark.parametrize("name, limits", [
    ("Quick", (3, 6, 12)), ("Standard", (5, 15, 20)), ("Deep", (8, 30, 30)),
])
def test_depth_sets_competitors_searches_and_steps(monkeypatch, name, limits):
    monkeypatch.setenv("SERPER_API_KEY", "k")
    crew = c.build_crew({**INPUTS, "depth": name}, script(), Ledger())
    researcher = crew.agents[0]
    search = researcher.tools[0]
    assert (c.DEPTHS[name].competitors, search.limit, researcher.max_iter) == limits
    assert f"up to {limits[0]} real competitors" in crew.tasks[0].description


def test_standard_is_the_default(monkeypatch):
    monkeypatch.setenv("SERPER_API_KEY", "k")
    crew = c.build_crew(INPUTS, script(), Ledger())
    assert crew.agents[0].tools[0].limit == 15


def test_a_search_over_the_limit_sends_nothing(monkeypatch):
    sent = []
    monkeypatch.setattr(tools.SerperDevTool, "_run", lambda self, **kw: sent.append(kw) or {})
    tool = tools.RecordingSearchTool(ledger=Ledger(), limit=2)
    results = [tool._run(search_query=str(i)) for i in range(3)]
    assert len(sent) == 2 and "Search limit reached" in results[2]


def test_a_missing_price_is_searched_for_and_recovered():
    out, record, search, llm, _ = backfill(
        {PAGE: "Zen Studio classes ₹900 per month"}, f"- Price: ₹900 per month {s(PAGE)}"
    )
    assert search.queries == ['"Zen Studio" price']
    assert f"- Price: ₹900 per month {s(PAGE)}" in out
    assert record["price_search"] == [{"competitor": "Zen Studio", "found": True}]


@pytest.mark.parametrize("reply", [
    f"Price: ₹900 per month {s(PAGE)}",
    f"**Price:** ₹900 per month {s(PAGE)}",
])
def test_a_reply_without_the_bullet_dash_is_still_read(reply):
    out, *_ = backfill({PAGE: "Zen Studio classes ₹900 per month"}, reply)
    assert "- Price: ₹900 per month" in out


def test_a_price_still_missing_stays_not_found():
    out, record, *_ = backfill({PAGE: "Zen Studio timings"}, "- Price: not found")
    assert "### Zen Studio\n- Price: not found" in out
    assert record["price_search"] == [{"competitor": "Zen Studio", "found": False}]


@pytest.mark.parametrize("page", [
    "Another Place charges ₹900 per month",  # never names the competitor
    "Zen Studio is nearby",  # names it, but has no such amount
])
def test_a_price_the_source_does_not_tie_to_the_competitor_is_rejected(page):
    out, *_ = backfill({PAGE: page}, f"- Price: ₹900 {s(PAGE)}")
    assert "₹900" not in out


def test_an_amount_from_one_page_and_a_name_from_another_is_rejected():
    out, *_ = backfill(
        {PAGE: "Zen Studio is nearby", OTHER: "Another Place ₹900"},
        f"- Price: ₹900 {s(PAGE)} {s(OTHER)}",
    )
    assert "₹900" not in out


def test_a_failed_extra_search_does_not_stop_the_run():
    out, record, *_ = backfill({}, "", fail=True)
    assert "### Zen Studio\n- Price: not found" in out
    assert record["price_search"] == [{"competitor": "Zen Studio", "found": False}]


def test_the_search_happens_once_even_if_the_stage_runs_again():
    pages = {PAGE: "Zen Studio ₹900 per month"}
    out, _, search, llm, market = backfill(pages, f"- Price: ₹900 {s(PAGE)}")
    _, again = market(type("Out", (), {"raw": BLOCKS})())
    assert len(search.queries) == 1 and llm.calls == 1
    assert "₹900" in again  # the recovered price is kept


def test_no_search_when_three_competitors_have_prices():
    priced = "".join(f"\n### C{i}\n- Price: ₹1,499 {s()}" for i in range(3))
    _, record, search, *_ = backfill({}, "", text=BLOCKS + priced)
    assert not search.queries and record["price_search"] == []


def test_report_states_settings_and_carries_the_recovered_price(monkeypatch, tmp_path):
    monkeypatch.setenv("SERPER_API_KEY", "k")
    monkeypatch.chdir(tmp_path)
    ledger = Ledger()
    ledger.add("https://acme.example/pricing", "Acme Yoga ₹1,499 per month")
    monkeypatch.setattr(c, "Ledger", lambda: ledger)
    search = Search(ledger, {PAGE: "Zen Studio ₹900 per month"})
    monkeypatch.setattr(c, "price_search_tools", lambda ledger: (search, Scrape()))
    table = TABLE + "\n| Zen Studio | not found | not found | not found | not found |"
    llm = script(
        Strategy_Analyst=[STRATEGY.replace(TABLE, table)],
        Report_Writer=[REPORT.replace(TABLE, table)],
    )
    real_call = llm.call
    object.__setattr__(llm, "call", lambda m, *a, from_agent=None, **k: (
        real_call(m, from_agent=from_agent) if from_agent else f"- Price: ₹900 {s(PAGE)}"
    ))
    report = c.run_research(
        {**INPUTS, "depth": "Quick", "competitors": "Zen Studio"}, llm=llm
    )
    head = report.split("## Key Competitors")[0]
    assert "Research depth: Quick (up to 3 competitors, 6 searches and 12 steps" in head
    assert "Extra price search: made for Zen Studio." in head
    assert f"| Zen Studio | ₹900 {s(PAGE)} |" in report
    assert f"- {PAGE}" in report.split("## Sources")[1]
    assert report.depth == "Quick" and report.ledger is ledger
    assert report.price_search == [{"competitor": "Zen Studio", "found": True}]

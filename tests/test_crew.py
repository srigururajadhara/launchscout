"""Crew wiring and end-to-end grounding, with a scripted LLM and no network."""

from typing import Any

import pytest
from crewai import Process
from crewai.llms.base_llm import BaseLLM

import crew as c
from grounding import Ledger

REAL = "https://acme.example/pricing"
FAKE = "https://invented.example/x"
INPUTS = {"idea": "yoga studio", "city": "Pune", "customer": "office workers", "competitors": ""}


def s(url=REAL):
    return f"[source]({url})"


MARKET = f"""## Competitors
### Acme Yoga
- Price: ₹1,499 per month {s()}
- Offers: free trial {s()}
- Channels: Instagram {s()}
### Ghost Studio
- Price: ₹999 {s(FAKE)}"""

REVIEW = f"""## Customer Feedback
### Acme Yoga
- Likes: trainers {s()}
- Complaints: crowding {s()}"""

TABLE = (
    "| Competitor | Price | Channel | Strength | Weakness |\n|---|---|---|---|---|\n"
    f"| Acme Yoga | ₹1,499 {s()} | Instagram {s()} | trainers {s()} | crowding {s()} |"
)

STRATEGY = f"""## Comparison Matrix
{TABLE}
## Market Gap
- Recommendation: offer early classes
## Recommended Positioning
- Proposed: ₹1,200 per month"""

REPORT = f"""# Competitor report
## Key Competitors
{TABLE}
## Customer Complaints
### Acme Yoga
- Complaints: crowding {s()}
## Market Gap
- Recommendation: offer early classes
## Recommended Positioning
- Proposed: ₹1,200 per month
## 30-Day Launch Plan
### Week 1
- Recommendation: run a trial class"""


class ScriptedLLM(BaseLLM):
    replies: dict[str, list[str]] = {}
    prompts: dict[str, list[str]] = {}

    def call(self, messages: Any, *args: Any, from_agent: Any = None, **kwargs: Any) -> str:
        role = from_agent.role
        self.prompts.setdefault(role, []).append(str(messages))
        queue = self.replies[role]
        reply = queue.pop(0) if len(queue) > 1 else queue[0]
        return f"Thought: I now know the final answer\nFinal Answer: {reply}"


def script(**overrides):
    replies = {
        "Market Researcher": [MARKET],
        "Review Analyst": [REVIEW],
        "Strategy Analyst": [STRATEGY],
        "Report Writer": [REPORT],
    }
    for key, value in overrides.items():
        replies[key.replace("_", " ")] = value
    return ScriptedLLM(model="scripted", replies=replies, prompts={})


@pytest.fixture
def ledger(monkeypatch):
    monkeypatch.setenv("SERPER_API_KEY", "test-key")
    led = Ledger()
    led.add(REAL, "Acme Yoga ₹1,499 per month")
    monkeypatch.setattr(c, "Ledger", lambda: led)
    return led


def build(ledger, llm=None, **inputs):
    return c.build_crew({**INPUTS, **inputs}, llm or script(), ledger)


def test_agents_are_distinct_and_only_researchers_have_tools(ledger):
    agents = build(ledger).agents
    assert [a.role for a in agents] == c.ROLES
    for field in ("role", "goal", "backstory"):
        values = [getattr(a, field).strip() for a in agents]
        assert all(values) and len(set(values)) == 4
    assert [len(a.tools) for a in agents] == [2, 2, 0, 0]


def test_tasks_run_in_order_with_earlier_tasks_as_context(ledger, tmp_path):
    crew = build(ledger)
    assert crew.process == Process.sequential
    tasks = crew.tasks
    assert [t.agent.role for t in tasks] == c.ROLES
    for i, task in enumerate(tasks[1:], 1):
        assert task.context == tasks[:i]
    assert all(t.expected_output.strip() for t in tasks)
    assert tasks[-1].output_file == "report.md"
    assert not any(t.output_file for t in tasks[:-1])


def test_prompts_cover_shortfall_and_known_competitors(ledger):
    description = build(ledger).tasks[0].description
    assert "only one or two" in description
    assert "{competitors}" in description


def test_missing_settings_are_named():
    assert c.missing_settings({}) == ["MODEL", "SERPER_API_KEY"]
    env = {"MODEL": "anthropic/some-model", "SERPER_API_KEY": "k"}
    assert c.missing_settings(env) == ["ANTHROPIC_API_KEY"]
    assert c.missing_settings({**env, "ANTHROPIC_API_KEY": "k"}) == []
    assert c.missing_settings({"MODEL": "gpt-x", "SERPER_API_KEY": "k"}) == ["OPENAI_API_KEY"]
    gemini = {"MODEL": "gemini/x", "GOOGLE_API_KEY": "k", "SERPER_API_KEY": "k"}
    assert c.missing_settings(gemini) == []


def test_known_competitors_are_parsed():
    assert c.parse_names(" Acme, Zen Studio\nacme ,, ") == ["Acme", "Zen Studio"]


def run(llm, tmp_path, monkeypatch, **inputs):
    monkeypatch.chdir(tmp_path)
    done = []
    report = c.run_research(
        {**INPUTS, **inputs}, on_stage_done=lambda i, role, out: done.append((role, out)), llm=llm
    )
    return report, done


def test_invented_facts_never_reach_later_stages_or_the_file(ledger, tmp_path, monkeypatch):
    llm = script()
    report, done = run(llm, tmp_path, monkeypatch)
    assert [role for role, _ in done] == c.ROLES
    assert (tmp_path / "report.md").read_text() == report
    later = "".join(p for role in c.ROLES[1:] for p in llm.prompts[role])
    for invented in ("invented.example", "Ghost Studio", "₹999"):
        assert invented not in later and invented not in report
        assert all(invented not in out for _, out in done)
    assert "Only 1 competitor could be verified" in report
    assert report.rstrip().endswith(f"- {REAL}")


def test_known_competitor_without_sources_reads_not_found(ledger, tmp_path, monkeypatch):
    table = TABLE + "\n| Zen Studio | not found | not found | not found | not found |"
    llm = script(
        Strategy_Analyst=[STRATEGY.replace(TABLE, table)],
        Report_Writer=[REPORT.replace(TABLE, table)],
    )
    report, done = run(llm, tmp_path, monkeypatch, competitors="Zen Studio")
    assert "### Zen Studio\n- Price: not found" in done[0][1]
    assert "| Zen Studio | not found |" in report


@pytest.mark.parametrize(
    "bad",
    [REPORT.replace("## Market Gap", "## Gap"), REPORT.replace("Price | Channel", "Channel | Price")],
)
def test_wrong_report_structure_is_retried(ledger, tmp_path, monkeypatch, bad):
    llm = script(Report_Writer=[bad, REPORT])
    report, _ = run(llm, tmp_path, monkeypatch)
    assert len(llm.prompts["Report Writer"]) == 2
    assert "## Market Gap" in report and "Price | Channel" in report


def test_run_fails_when_every_search_failed(ledger, tmp_path, monkeypatch):
    ledger.search_errors.append("HTTPError")
    with pytest.raises(Exception, match="search"):
        run(script(), tmp_path, monkeypatch)
    assert not (tmp_path / "report.md").exists()


@pytest.mark.parametrize("value, expected", [(None, 8), ("", 8), ("20", 20)])
def test_max_rpm_comes_from_the_environment(ledger, monkeypatch, value, expected):
    monkeypatch.delenv("MAX_RPM", raising=False)
    if value is not None:
        monkeypatch.setenv("MAX_RPM", value)
    assert build(ledger).max_rpm == expected


@pytest.mark.parametrize("value", ["fast", "0", "-3", "2.5"])
def test_invalid_max_rpm_is_reported_before_a_run(value):
    env = {"MODEL": "gpt-x", "OPENAI_API_KEY": "k", "SERPER_API_KEY": "k", "MAX_RPM": value}
    assert c.missing_settings(env) == ["MAX_RPM (a positive whole number)"]

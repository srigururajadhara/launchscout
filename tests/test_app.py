"""The Streamlit UI with the crew stubbed out."""

from pathlib import Path

import dotenv
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import crew

APP = str(Path(__file__).parent.parent / "app.py")
REPORT = "# Report\nAcme charges $49, Zen charges $59.\n"


@pytest.fixture(autouse=True)
def env(monkeypatch):
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *a, **k: False)
    monkeypatch.setenv("MODEL", "openai/test-model")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret-123")
    monkeypatch.setenv("SERPER_API_KEY", "serper-secret-456")


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def fake(inputs, on_stage_done=None, llm=None):
        seen.append(inputs)
        for i, role in enumerate(crew.ROLES):
            on_stage_done(i, role, f"findings of {role}")
        return REPORT

    monkeypatch.setattr(crew, "run_research", fake)
    return seen


def button(at, label):
    return next(b for b in at.button if b.label == label)


def states(at):
    """Each tracker step's state, in agent order."""
    found = {}
    for m in at.markdown:
        for role in crew.ROLES:
            if m.value.startswith(f"**{role}**"):
                found[role] = m.value.split()[-1]
    return [found.get(role) for role in crew.ROLES]


def tiles(at):
    return {m.label: m.value for m in at.metric}


def stub(monkeypatch, report, finding="findings"):
    def fake(inputs, on_stage_done=None, llm=None):
        for i, role in enumerate(crew.ROLES):
            on_stage_done(i, role, f"{finding} of {role}")
        return report

    monkeypatch.setattr(crew, "run_research", fake)


def submit(idea="yoga studio", city="Pune", customer="office workers"):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="idea").input(idea)
    at.text_input(key="city").input(city)
    at.text_input(key="customer").input(customer)
    return button(at, "Research competitors").click().run()


def text(at):
    return "\n".join(m.value for m in at.markdown)


def test_blank_fields_are_named_and_nothing_runs(calls):
    at = submit(city="  ", customer="")
    assert "City" in at.error[0].value and "Target customer" in at.error[0].value
    assert not calls


def test_missing_setting_is_named(calls, monkeypatch):
    monkeypatch.delenv("SERPER_API_KEY")
    at = submit()
    assert "SERPER_API_KEY" in at.error[0].value and not calls


def test_findings_and_report_are_shown_and_downloadable(calls):
    at = submit()
    assert not at.exception and not at.error
    for role in crew.ROLES:
        assert f"findings of {role}" in text(at)
    assert "\\$49" in text(at)  # not rendered as LaTeX
    assert at.get("download_button")[0].proto.label == "Download report.md"


def test_results_survive_a_rerun_without_researching_again(calls):
    at = submit().run()
    assert "findings of Market Researcher" in text(at)
    assert at.get("download_button") and len(calls) == 1


def test_next_agent_is_shown_working_before_the_run_ends(monkeypatch):
    def fake(inputs, on_stage_done=None, llm=None):
        on_stage_done(0, crew.ROLES[0], "market findings")
        st.stop()  # freeze the screen mid-run

    monkeypatch.setattr(crew, "run_research", fake)
    at = submit()
    assert states(at) == ["Done", "Working", "Waiting", "Waiting"]
    assert [e.label for e in at.expander] == ["Market Researcher found"]
    assert "market findings" in text(at)


def test_failure_names_the_stage_keeps_findings_and_hides_keys(monkeypatch):
    def fake(inputs, on_stage_done=None, llm=None):
        on_stage_done(0, crew.ROLES[0], "market findings")
        raise RuntimeError("401 for key sk-secret-123 and serper-secret-456")

    monkeypatch.setattr(crew, "run_research", fake)
    at = submit()
    message = at.error[0].value
    assert "Review Analyst" in message and "401" in message
    assert "secret" not in message
    assert states(at) == ["Done", "Failed", "Waiting", "Waiting"]
    assert "market findings" in at.expander[0].markdown[0].value
    assert not at.get("download_button") and not at.metric and not at.tabs


MIXED = """# Competitor report
## Key Competitors
Only 3 competitors could be verified from sources.

| Competitor | Price | Channel | Strength | Weakness |
|---|---|---|---|---|
| A \\| B | $5 [source](https://a.example) | not found | not found | not found |
| C | ₹180 [source](https://c.example) | Web [source](https://c.example) | not found | not found |
| D | not found | App [source](https://d.example) | not found | not found |
| E | Price: not found | not found | not found | not found |

## Market Gap
- not found

## Sources

- https://a.example
- https://c.example
- https://d.example
- https://e.example
"""


def test_start_screen_has_no_progress_or_results():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert at.title[0].value == "LaunchScout"
    assert states(at) == [None] * 4
    assert not at.metric and not at.tabs


def test_example_button_fills_the_form_without_researching(calls):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_area(key="competitors").input("Acme")
    button(at, "Try the millet example").click().run()
    assert at.text_input(key="idea").value == "Healthy millet meal boxes delivered for lunch"
    assert at.text_input(key="city").value == "Coimbatore"
    assert at.text_input(key="customer").value == "Office workers, age 25 to 40"
    assert at.text_area(key="competitors").value == ""
    assert not calls and not at.exception


def test_successful_run_marks_every_step_done(calls):
    at = submit()
    assert states(at) == ["Done"] * 4
    assert not at.expander  # the findings are in their tab


def test_tabs_hold_report_findings_and_sources(monkeypatch):
    stub(monkeypatch, MIXED)
    at = submit()
    report, findings, sources = at.tabs
    assert [t.label for t in at.tabs] == ["Report", "Agent findings", "Sources"]
    assert "Key Competitors" in report.markdown[0].value
    for role in crew.ROLES:
        assert f"findings of {role}" in text(findings)
    assert "https://e.example" in text(sources) and "Market Gap" not in text(sources)


def test_tiles_count_what_the_report_sources(monkeypatch):
    stub(monkeypatch, MIXED)
    assert tiles(submit()) == {
        "Competitors found": "3",
        "Prices with sources": "2",
        "Distinct sources used": "4",
    }


def test_tiles_read_zero_when_nothing_was_verified(monkeypatch):
    stub(monkeypatch, "# Report\n## Key Competitors\n\n## Sources\n\nnot found\n")
    assert list(tiles(submit()).values()) == ["0", "0", "0"]


def test_not_found_cells_are_muted_on_screen_only(monkeypatch):
    stub(monkeypatch, MIXED)
    at = submit()
    shown = at.tabs[0].markdown[0].value
    assert "| :gray[not found] |" in shown and ":gray[Price: not found]" in shown
    assert "\\$5" in shown and "A \\| B" in shown
    assert "- not found" in shown  # only table cells are muted
    assert at.session_state["result"]["report"] == MIXED


INJECTED = '<script>alert(1)</script> <img src=x onerror="alert(2)">'


@pytest.mark.parametrize("fails", [False, True])
def test_injected_markup_is_never_passed_as_raw_html(monkeypatch, fails):
    report = f"# {INJECTED}\n## Key Competitors\n| Competitor | Price |\n|---|---|\n| {INJECTED} | {INJECTED} |\n## Sources\n- {INJECTED}\n"

    def fake(inputs, on_stage_done=None, llm=None):
        on_stage_done(0, crew.ROLES[0], INJECTED)
        if fails:
            raise RuntimeError(INJECTED)
        return report

    monkeypatch.setattr(crew, "run_research", fake)
    at = submit(idea=INJECTED)
    assert INJECTED in text(at)  # it is shown, as text
    raw = [m.value for m in at.markdown if m.proto.allow_html]
    assert len(raw) == 1 and raw[0].startswith("<style>") and "alert(" not in raw[0]
    assert not at.get("html")

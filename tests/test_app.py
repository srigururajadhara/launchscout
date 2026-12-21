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


def submit(idea="yoga studio", city="Pune", customer="office workers"):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="idea").input(idea)
    at.text_input(key="city").input(city)
    at.text_input(key="customer").input(customer)
    return at.button[0].click().run()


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
    assert at.status[0].label == "Review Analyst is working…"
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
    assert "market findings" in text(at)
    assert not at.get("download_button")

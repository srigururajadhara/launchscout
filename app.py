"""LaunchScout's Streamlit page."""

import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # before crewai is imported, so it sees the .env settings
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")

import crew  # noqa: E402

REQUIRED = {"idea": "Business idea", "city": "City", "customer": "Target customer"}


def markdown(text):
    st.markdown(text.replace("$", "\\$"))  # keep prices from being read as LaTeX


def redact(message):
    for name, value in os.environ.items():
        if value and any(part in name for part in ("KEY", "TOKEN", "SECRET")):
            message = message.replace(value, "***")
    return message


def working(i):
    return f"{crew.ROLES[i]} is working…"


def findings(stages):
    for role, output in stages:
        with st.expander(f"{role} found"):
            markdown(output)


def research(inputs):
    stages = []
    result = st.session_state.result = {"stages": stages, "report": None, "error": None}
    status = st.status(working(0), expanded=True)

    def on_stage_done(i, role, output):
        stages.append((role, output))
        with status:
            st.markdown(f"**{role}** finished")
            markdown(output)
        if i + 1 < len(crew.ROLES):
            status.update(label=working(i + 1))

    try:
        result["report"] = crew.run_research(inputs, on_stage_done=on_stage_done)
    except Exception as error:
        stage = crew.ROLES[min(len(stages), len(crew.ROLES) - 1)]
        result["error"] = redact(f"The {stage} stage failed: {type(error).__name__}: {error}")


st.set_page_config(page_title="LaunchScout", page_icon="🔎")
st.title("LaunchScout")
st.caption("Competitor research for a new business, with a source for every fact.")

with st.form("research"):
    inputs = {key: st.text_input(label, key=key) for key, label in REQUIRED.items()}
    inputs["competitors"] = st.text_area(
        "Known competitors (optional, one per line or comma separated)", key="competitors"
    )
    submitted = st.form_submit_button("Research competitors")

live = st.empty()
if submitted:
    st.session_state.pop("result", None)
    blank = [label for key, label in REQUIRED.items() if not inputs[key].strip()]
    unset = crew.missing_settings(os.environ)
    if blank:
        st.error(f"Please fill in: {', '.join(blank)}.")
    elif unset:
        st.error(f"Add to your .env file, then restart: {', '.join(unset)}.")
    else:
        with live.container():
            research(inputs)

if result := st.session_state.get("result"):
    live.empty()  # replace the live progress with the saved results
    if result["error"]:
        st.error(result["error"])
    findings(result["stages"])
    if result["report"]:
        st.divider()
        st.download_button(
            "Download report.md", result["report"], file_name="report.md",
            mime="text/markdown", on_click="ignore",
        )
        markdown(result["report"])

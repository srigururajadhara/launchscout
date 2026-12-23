"""LaunchScout's Streamlit page."""

import os
import re

import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # before crewai is imported, so it sees the .env settings
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")

import crew  # noqa: E402
import grounding as g  # noqa: E402

REQUIRED = {"idea": "Business idea", "city": "City", "customer": "Target customer"}
EXAMPLE = {
    "idea": "Healthy millet meal boxes delivered for lunch",
    "city": "Coimbatore",
    "customer": "Office workers, age 25 to 40",
    "competitors": "",
}
ICONS = {"Waiting": "⚪", "Working": "⏳", "Done": "✅", "Failed": "❌"}

# The only raw HTML on the page. Keep it constant: never put run or user text in it.
STYLE = """<style>
.stApp {
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='180' height='180' filter='url(%23n)' opacity='.06'/%3E%3C/svg%3E");
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] { padding-top: 3rem; }
[data-testid="stForm"], [data-testid="stMetric"], [data-testid="stExpander"] details,
[data-testid="stTabs"] [role="tabpanel"], .st-key-progress [data-testid="stColumn"] {
    background: #FFFFFF;
    border: 1px solid #DDD3C0;
    border-radius: 0.8rem;
    box-shadow: 0 1px 2px rgba(60, 48, 24, 0.06), 0 6px 18px rgba(60, 48, 24, 0.07);
}
[data-testid="stForm"] { padding: 1.5rem; }
.st-key-progress [data-testid="stColumn"] { padding: 0.75rem 0.9rem; }
[data-testid="stTabs"] [role="tabpanel"] { padding: 1rem 1.25rem; margin-top: 0.75rem; }
[data-testid="stTabs"] [role="tabpanel"] h1 { font-size: 1.7rem; }
[data-testid="stTabs"] [role="tabpanel"] h2 { font-size: 1.35rem; }
[data-testid="stTabs"] [role="tabpanel"] h3 { font-size: 1.1rem; }
[data-testid="stMarkdownContainer"] table { display: block; overflow-x: auto; }
[data-testid="stMarkdownContainer"] th { background: #EEF4F3; text-align: left; }
[data-testid="stMarkdownContainer"] th, [data-testid="stMarkdownContainer"] td {
    min-width: 7.5rem;
    padding: 0.55rem 0.7rem;
    vertical-align: top;
    line-height: 1.45;
}
[data-testid="stMarkdownContainer"] a { overflow-wrap: anywhere; }
</style>"""


def markdown(text):
    st.markdown(text.replace("$", "\\$"))  # keep prices from being read as LaTeX


def redact(message):
    for name, value in os.environ.items():
        if value and any(part in name for part in ("KEY", "TOKEN", "SECRET")):
            message = message.replace(value, "***")
    return message


def show_progress(stages, running=False, failed=None):
    for i, (column, role) in enumerate(zip(st.columns(len(crew.ROLES)), crew.ROLES)):
        if i == failed:
            state = "Failed"
        elif i < len(stages):
            state = "Done"
        else:
            state = "Working" if running and i == len(stages) else "Waiting"
        column.markdown(f"**{role}**\n\n{ICONS[state]} {state}")


def findings(stages):
    for role, output in stages:
        with st.expander(f"{role} found"):
            markdown(output)


def section(report, title):
    body = re.search(rf"^## {title}\s*$(.*?)(?=^## |\Z)", report, re.M | re.S)
    return body[1].strip() if body else ""


def summarize(report):
    """The three tile counts, read from the verified report."""
    table = [l for l in section(report, "Key Competitors").splitlines() if l.startswith("|")]
    rows = table[2:]  # after the header and separator
    price = g.TABLE_COLUMNS.index("Price")
    sources = section(report, "Sources").splitlines()
    return {
        "Competitors found": sum(bool(g._links(row)) for row in rows),
        "Prices with sources": sum(bool(g._links(g._cells(row)[price])) for row in rows),
        "Distinct sources used": sum(line.startswith("- ") for line in sources),
    }


def mute_not_found(text):
    """Grey out "not found" table cells, for display only."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("|") and not g._is_separator(line):
            lines[i] = g._row([
                re.sub(r"^((?:[A-Za-z ]+:\s*)?not found\.?)$", r":gray[\1]", cell, flags=re.I)
                for cell in g._cells(line)
            ])
    return "\n".join(lines)


def show_results(stages, report):
    for column, (label, count) in zip(st.columns(3), summarize(report).items()):
        column.metric(label, count, border=True)
    st.download_button(
        "Download report.md", report, file_name="report.md",
        mime="text/markdown", on_click="ignore", type="primary",
    )
    report_tab, findings_tab, sources_tab = st.tabs(["Report", "Agent findings", "Sources"])
    with report_tab:
        markdown(mute_not_found(report))
    with findings_tab:
        for role, output in stages:
            st.subheader(role)
            markdown(mute_not_found(output))
    with sources_tab:
        markdown(section(report, "Sources"))


def research(inputs, progress):
    stages = []
    result = st.session_state.result = {
        "stages": stages, "report": None, "error": None, "failed": None,
    }

    def draw():
        with progress.container():
            show_progress(stages, running=True)
            findings(stages)

    def on_stage_done(i, role, output):
        stages.append((role, output))
        draw()

    draw()
    try:
        result["report"] = crew.run_research(inputs, on_stage_done=on_stage_done)
    except Exception as error:
        result["failed"] = min(len(stages), len(crew.ROLES) - 1)
        stage = crew.ROLES[result["failed"]]
        result["error"] = redact(f"The {stage} stage failed: {type(error).__name__}: {error}")


def fill_example():
    st.session_state.update(EXAMPLE)


st.set_page_config(page_title="LaunchScout", page_icon="🔎")
st.markdown(STYLE, unsafe_allow_html=True)
st.title("LaunchScout")
st.markdown("Competitor research for a new business, with a source for every fact.")
st.button("Try the millet example", on_click=fill_example)

with st.form("research"):
    left, right = st.columns(2)
    inputs = {
        "idea": left.text_input(REQUIRED["idea"], key="idea"),
        "city": right.text_input(REQUIRED["city"], key="city"),
        "customer": st.text_input(REQUIRED["customer"], key="customer"),
        "competitors": st.text_area(
            "Known competitors (optional, one per line or comma separated)", key="competitors"
        ),
    }
    submitted = st.form_submit_button("Research competitors", type="primary")

progress = st.container(key="progress").empty()
if submitted:
    st.session_state.pop("result", None)
    blank = [label for key, label in REQUIRED.items() if not inputs[key].strip()]
    unset = crew.missing_settings(os.environ)
    if blank:
        st.error(f"Please fill in: {', '.join(blank)}.")
    elif unset:
        st.error(f"Add to your .env file, then restart: {', '.join(unset)}.")
    else:
        research(inputs, progress)
        st.rerun()  # redraw from the saved result, without the live elements

if result := st.session_state.get("result"):
    with progress.container():
        show_progress(result["stages"], failed=result["failed"])
        if not result["report"]:  # otherwise the findings are in their tab
            findings(result["stages"])
    if result["error"]:
        st.error(result["error"])
    if result["report"]:
        show_results(result["stages"], result["report"])

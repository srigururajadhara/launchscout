"""LaunchScout's Streamlit page."""

import os
import re

import altair as alt  # ships with Streamlit
import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # before crewai is imported, so it sees the .env settings
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")

import crew  # noqa: E402
import evidence as e  # noqa: E402
import grounding as g  # noqa: E402
import pricing  # noqa: E402
import runs  # noqa: E402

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


def label(text):
    """Text from a run made safe for a widget label, which reads Markdown."""
    return re.sub(r"([\\`*_\[\]()#!<>$:~|])", r"\\\1", text)


def findings(stages):
    for role, output in stages:
        with st.expander(f"{role} found"):
            markdown(output)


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


def trust_panel(report):
    trust = e.trust(report)
    tiles = {
        "Verified facts": trust["verified"],
        "Not found": trust["not_found"],
        "Competitors priced": f"{trust['priced']} of {trust['competitors']}",
        "Sources used": trust["sources"],
    }
    for column, (name, value) in zip(st.columns(len(tiles)), tiles.items()):
        column.metric(name, value, border=True)
    if not trust["unverified"]:
        st.markdown("Everything listed in the report was verified against a source.")
        return
    grouped = {}
    for item in trust["unverified"]:
        who, _, what = item.partition(": ")
        grouped.setdefault(who, []).append(what)
    st.markdown("**Could not be verified**")
    markdown("\n".join(
        f"- {who}: {', '.join(what)}" if what[0] else f"- {who}" for who, what in grouped.items()
    ))


def downloads(result):
    md, pdf, sheet = st.columns(3)
    md.download_button(
        "Download report.md", result["report"], file_name="report.md",
        mime="text/markdown", on_click="ignore", type="primary",
    )
    if result["pdf"]:
        pdf.download_button(
            "Download report.pdf", result["pdf"], file_name="report.pdf",
            mime="application/pdf", on_click="ignore",
        )
    else:
        pdf.markdown("The PDF is unavailable for this run.")
    sheet.download_button(
        "Download competitors.csv", result["csv"], file_name="competitors.csv",
        mime="text/csv", on_click="ignore",
    )


def competitor_cards(report, records):
    rows = e.table(report)
    if not rows:
        st.markdown("No competitors could be verified.")
    for row in rows:
        name = g._display_name(row.get("Competitor", ""))
        types = dict.fromkeys(r["type"] for r in records if r["competitor"] == name)
        with st.container(border=True):
            st.subheader(label(name), anchor=False)
            for field, value in row.items():
                if field == "Competitor":
                    continue
                if g._is_blank(value):
                    value = f":gray[{g.NOT_FOUND}]"
                elif field == "Price" and types:
                    value += f" · {', '.join(types)}"
                markdown(f"**{field}:** {value}")


def price_views(report, records):
    groups = pricing.charts(records)
    if not groups:
        st.markdown("No verified price is per meal or a subscription, so there is nothing to chart.")
    for title, bars in groups.items():
        starting = {r["competitor"] for r in records if r["from"]}
        st.markdown(f"**{title}**")
        names = [f"{n} (from)" if n in starting else n for n in bars]
        rows = [{"Competitor": n, "Price": v} for n, v in zip(names, bars.values())]
        chart = alt.Chart(alt.Data(values=rows)).mark_bar(color="#0F5E63").encode(
            x=alt.X("Price:Q"),
            # A wide label limit so competitor names are not cut off.
            y=alt.Y("Competitor:N", title=None, axis=alt.Axis(labelLimit=240)),
            tooltip=["Competitor:N", "Price:Q"],
        )
        st.altair_chart(chart, width="stretch")
    if records:
        st.markdown("**Verified prices**")
        markdown("\n".join(
            f"- {r['competitor']}: "
            + (r["text"] if r["amount"] is None else f"{r['currency']}{r['amount']:g}")
            + f" · {r['type']}"
            + ("" if r["comparable"] else " · not comparable")
            + " · " + " ".join(f"[source]({u})" for u in r["urls"])
            for r in records
        ))
    proposals = pricing.proposed(report)
    if proposals:
        st.markdown("**Proposed for your business** (advice, not a market price)")
        markdown("\n".join(f"- {p}" for p in proposals))


def proof_drawers(proofs):
    if not proofs:
        st.markdown("The report has no cited facts.")
        return
    st.markdown("Text retrieved from each cited source. Open the source to check it says so.")
    for fact in proofs:
        with st.expander(label(f"{fact['competitor'] or 'Market'} · {fact['field']}")):
            st.text(fact["text"])
            for proof in fact["proof"]:
                st.text(proof["passage"] or "No matching passage was found in the retrieved text.")
                st.link_button("Open source", proof["url"])


def show_results(result):
    report, stages = result["report"], result["stages"]
    trust_panel(report)
    downloads(result)
    names = ["Report", "Competitors", "Prices", "Proof", "Agent findings", "Sources"]
    report_tab, cards_tab, prices_tab, proof_tab, findings_tab, sources_tab = st.tabs(names)
    with report_tab:
        markdown(mute_not_found(report))
    with cards_tab:
        competitor_cards(report, result["prices"])
    with prices_tab:
        price_views(report, result["prices"])
    with proof_tab:
        proof_drawers(result["proofs"])
    with findings_tab:
        for role, output in stages:
            st.subheader(role)
            markdown(mute_not_found(output))
    with sources_tab:
        markdown(e.section(report, "Sources"))


def open_run(name):
    try:
        record = runs.load(name)
    except runs.DamagedRun as error:
        st.session_state.result = {
            "stages": [], "report": None, "error": str(error), "failed": None,
        }
        return
    st.session_state.result = {**record, "error": None, "failed": None, "saved_as": name}


def past_runs():
    with st.sidebar:
        st.subheader("Past runs", anchor=False)
        saved = runs.list_runs()
        if not saved:
            st.markdown("Finished runs will appear here.")
        for name, title in saved:
            st.button(label(title), key=f"run-{name}", on_click=open_run, args=(name,))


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
        report = crew.run_research(inputs, on_stage_done=on_stage_done)
        result.update(runs.build(report, inputs, stages), stages=stages)
    except Exception as error:
        result["failed"] = min(len(stages), len(crew.ROLES) - 1)
        stage = crew.ROLES[result["failed"]]
        result["error"] = redact(f"The {stage} stage failed: {type(error).__name__}: {error}")
        return
    try:
        runs.save(result)
    except OSError as error:
        result["save_error"] = redact(f"This run could not be saved: {type(error).__name__}.")


def fill_example():
    st.session_state.update(EXAMPLE)


st.set_page_config(page_title="LaunchScout", page_icon="🔎")
st.markdown(STYLE, unsafe_allow_html=True)
st.title("LaunchScout")
st.markdown("Competitor research for a new business, with a source for every fact.")
st.button("Try the millet example", on_click=fill_example)
past_runs()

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
    inputs["depth"] = st.radio(
        "Research depth", list(crew.DEPTHS), index=1, key="depth", horizontal=True
    )
    st.markdown("Quick searches least and costs least. Deep searches most, and takes longest.")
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
        if result.get("save_error"):
            st.warning(result["save_error"])
        show_results(result)

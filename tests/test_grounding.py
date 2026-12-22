"""Scenarios from specs/source-grounding/spec.md plus the Sources section."""

import pytest

import grounding as g

A = "https://acme.example/pricing"
B = "https://reviews.example/acme"
FAKE = "https://invented.example/x"


@pytest.fixture
def ledger():
    led = g.Ledger()
    led.add(A, "Acme Fitness. Membership $ 49 per month. Day pass €10. Plan ₹1,499.")
    led.add(B, "Members love the trainers. Complaints about crowding.")
    return led


def src(url):
    return f"[source]({url})"


def test_cited_fact_is_kept(ledger):
    line = f"- Price: $49 per month {src(A)}"
    assert g.clean(line, ledger) == line


def test_unsourced_statement_reads_not_found(ledger):
    assert g.clean("- Offers: free towels", ledger) == "- Offers: not found"
    assert g.clean("- Has a big pool", ledger) == "- not found"


def test_unsourced_sentence_in_prose_is_removed(ledger):
    out = g.clean(f"Trainers are popular {src(B)}. Acme has 900 members.", ledger)
    assert "Trainers are popular" in out
    assert "900" not in out


def test_abbreviation_does_not_split_a_sentence(ledger):
    line = f"Acme is busy in St. Louis {src(B)}."
    assert g.clean(line, ledger) == line


def test_invented_url_is_removed_and_claim_reads_not_found(ledger):
    out = g.clean(f"- Offers: free towels {src(FAKE)}", ledger)
    assert out == "- Offers: not found"


def test_invented_url_dropped_when_another_source_is_real(ledger):
    out = g.clean(f"- Likes: trainers {src(B)} {src(FAKE)}", ledger)
    assert B in out and FAKE not in out and "trainers" in out


def test_bare_invented_url_does_not_count(ledger):
    assert g.clean(f"- Likes: trainers {FAKE}", ledger) == "- Likes: not found"


def test_url_matching_ignores_trailing_slash_and_fragment(ledger):
    line = f"- Likes: trainers {src(A + '/#plans')}"
    assert g.clean(line, ledger) == line


def test_url_matching_treats_www_and_bare_host_as_the_same_site():
    led = g.Ledger()
    led.add("https://www.example.com/plans", "Monthly plan $49")
    bare = "https://example.com/plans"
    assert bare in led
    assert "$49" in led.text(bare)
    line = f"- Price: $49 {src(bare)}"
    assert g.clean(line, led) == line


def test_www_match_does_not_make_other_hosts_or_paths_match():
    led = g.Ledger()
    led.add("https://www.example.com/plans", "Monthly plan $49")
    assert "https://example.com/other" not in led
    assert "https://shop.example.com/plans" not in led


def test_failed_read_is_not_citable():
    led = g.Ledger()  # nothing recorded for a failed read
    assert g.clean(f"- Likes: trainers {src(A)}", led) == "- Likes: not found"


@pytest.mark.parametrize("price", ["$49", "USD 49", "49 USD", "€10", "₹1499", "Rs. 1,499", "$49.00"])
def test_price_present_in_source_is_kept(ledger, price):
    line = f"- Price: {price} {src(A)}"
    assert g.clean(line, ledger) == line


@pytest.mark.parametrize("price", ["$59", "€49", "$10", "$49-79", "$4.9", "£49"])
def test_price_absent_from_source_reads_not_found(ledger, price):
    assert g.clean(f"- Price: {price} {src(A)}", ledger) == "- Price: not found"


def test_table_cells_are_checked_individually(ledger):
    table = (
        "| Competitor | Price | Channel |\n"
        "|---|---|---|\n"
        f"| Acme | $49 {src(A)} | Instagram |"
    )
    assert g.clean(table, ledger).splitlines()[-1] == f"| Acme | $49 {src(A)} | not found |"


def test_row_for_unsourced_name_is_dropped_unless_known(ledger):
    table = "| Competitor | Price |\n|---|---|\n| Ghost Gym | $5 |"
    assert "Ghost Gym" not in g.clean(table, ledger)
    assert "| Ghost Gym | not found |" in g.clean(table, ledger, known=["ghost gym"])


def test_competitor_block_without_any_source_is_dropped(ledger):
    text = f"## Competitors\n### Ghost Gym\n- Price: $5\n### Acme\n- Price: $49 {src(A)}"
    out = g.clean(text, ledger)
    assert "Ghost Gym" not in out and "### Acme" in out


def test_price_in_heading_is_not_trusted(ledger):
    out = g.clean(f"### Acme $999\n- Likes: trainers {src(B)}", ledger)
    assert "999" not in out


def test_recommendation_is_kept_only_in_advice_sections(ledger):
    advice = "## Market Gap\n- Recommendation: open early"
    assert g.clean(advice, ledger) == advice
    fact = "## Key Competitors\n- Recommendation: Acme is closing"
    assert g.clean(fact, ledger).endswith("- not found")


def test_proposed_price_is_labelled_and_kept(ledger):
    text = "## Recommended Positioning\n- Recommendation: charge Proposed: $39-$45 per month."
    assert g.clean(text, ledger) == text


def test_unlabelled_amount_in_advice_needs_a_source(ledger):
    text = "## Recommended Positioning\n- Recommendation: undercut Acme at $99. Proposed: $39"
    assert "$99" not in g.clean(text, ledger)
    text = "## 30-Day Launch Plan\n- Recommendation: spend $200 on flyers"
    assert "$200" not in g.clean(text, ledger)


def test_code_fences_are_removed(ledger):
    assert "```" not in g.clean(f"```markdown\n- Likes: a {src(B)}\n```", ledger)


def test_sources_lists_each_cited_url_exactly_once(ledger):
    report = (
        f"## Key Competitors\n- a {src(A)}\n- b {src(A)}\n- c {src(B)}\n"
        f"## Sources\n- {FAKE}\n- https://never-cited.example"
    )
    out = g.rebuild_sources(g.clean(report, ledger))
    body, sources = out.split("## Sources")
    assert sources.split() == ["-", A, "-", B]
    assert FAKE not in out and "never-cited" not in out


def test_competitor_names_and_missing_blocks(ledger):
    text = f"## Competitors\n### Acme {src(A)}\n- Price: $49 {src(A)}"
    assert g.competitor_names(text) == ["Acme"]
    out = g.ensure_blocks(text, ["Acme", "Zen Studio"], ["Price", "Offers"])
    assert out.count("### Acme") == 1
    assert "### Zen Studio\n- Price: not found\n- Offers: not found" in out


def test_extra_competitor_blocks_are_cut():
    text = "\n".join(f"### C{i}\n- x" for i in range(7))
    assert g.competitor_names(g.limit_blocks(text, 5)) == ["C0", "C1", "C2", "C3", "C4"]


GOOD = (
    "## Key Competitors\n| Competitor | Price | Channel | Strength | Weakness |\n|---|---|---|---|---|\n"
    "| Acme | not found | not found | not found | not found |\n"
    "## Customer Complaints\nx\n## Market Gap\nx\n## Recommended Positioning\nx\n## 30-Day Launch Plan\nx"
)


def test_complete_report_has_no_problems():
    assert g.check_report(GOOD, ["Acme"]) == []


@pytest.mark.parametrize(
    "broken",
    [
        GOOD.replace("## Market Gap\n", ""),
        GOOD.replace("Price | Channel", "Channel | Price"),
        GOOD.replace("| Acme |", "| Other |"),
    ],
)
def test_broken_report_is_reported(broken):
    assert g.check_report(broken, ["Acme"])


def test_fewer_than_three_note_is_added_under_key_competitors():
    out = g.add_shortfall_note(GOOD, "Key Competitors", 1)
    assert "Only 1 competitor could be verified" in out.split("## Customer Complaints")[0]
    assert g.add_shortfall_note(GOOD, "Key Competitors", 3) == GOOD


def test_brackets_in_a_competitor_name_survive():
    text = f"### Acme (Downtown) {src(A)}"
    assert g.competitor_names(text) == ["Acme (Downtown)"]


def test_advice_subheadings_are_not_treated_as_competitors(ledger):
    text = "## Recommended Positioning\n### Pricing\n- Proposed: $39 per month"
    assert g.clean(text, ledger) == text


@pytest.fixture
def meals():
    led = g.Ledger()
    led.add(A, "Tiffin House. Rs 150 per meal. 30 meals Rs 4,000.")
    return led


def test_bare_amount_in_a_price_bullet_must_be_in_the_source(meals):
    assert g.clean(f"- Price: 999 per meal {src(A)}", meals) == "- Price: not found"
    for good in (f"- Price: 150 per meal {src(A)}", f"- **Price**: 4000 for 30 meals {src(A)}"):
        assert g.clean(good, meals) == good


def test_bare_amount_under_a_price_heading_bullet_is_checked(meals):
    out = g.clean(f"- Price:\n  - 999 per meal {src(A)}\n- Offers: 2 free {src(A)}", meals)
    assert "999" not in out and "2 free" in out


@pytest.mark.parametrize("section", ["Key Competitors", "Comparison Matrix"])
def test_bare_amount_in_a_price_column_must_be_in_the_source(meals, section):
    table = (
        f"## {section}\n| Competitor | Price | Channel |\n|---|---|---|\n"
        f"| Tiffin House | 999 per meal {src(A)} | 2 outlets {src(A)} |"
    )
    row = g.clean(table, meals).splitlines()[-1]
    assert row == f"| Tiffin House | not found | 2 outlets {src(A)} |"


def test_escaped_pipe_stays_inside_its_table_cell(ledger):
    table = (
        "| Competitor | Price | Channel |\n|---|---|---|\n"
        f"| Acme | $49 \\| mo {src(A)} | Instagram {src(A)} |"
    )
    assert g.clean(table, ledger) == table


def test_row_with_the_wrong_number_of_cells_is_reported():
    broken = GOOD.replace("| Acme | not found |", "| Acme | $120 | mo | not found |")
    assert g.check_report(broken, ["Acme"])

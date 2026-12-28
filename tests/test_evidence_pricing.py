"""Facts, passages, trust counts and price types, all from a report and a ledger."""

import pytest

import evidence as e
import pricing as p
from grounding import Ledger

A, B, C = "https://a.example/x", "https://b.example/x", "https://c.example/x"


def s(url=A):
    return f"[source]({url})"


REPORT = f"""# Competitor report
Research depth: Quick (up to 3 competitors).

## Key Competitors
| Competitor | Price | Channel | Strength | Weakness |
|---|---|---|---|---|
| Acme | ₹180 per meal {s(A)} | Website {s(A)} | not found | not found |
| Zen | ₹200 for two {s(B)} | not found | not found | not found |
| Nil | not found | not found | not found | not found |

## Customer Complaints
### Acme
- Late delivery {s(C)}
### Zen
- not found

## Market Gap
- Few millet lunch boxes {s(A)}
- Recommendation: fill it

## Recommended Positioning
- Proposed: ₹180 per box

## 30-Day Launch Plan
### Week 1
- Recommendation: start

## Sources

- {A}
- {B}
- {C}
"""


def ledger(a="Acme tiffin ₹180 per meal. Website orders. Few millet lunch boxes here.",
           b="Zen cost ₹200 for two", c="Customers report late delivery often"):
    led = Ledger()
    led.add(A, a)
    led.add(B, b)
    led.add(C, c)
    return led


def test_facts_cover_cells_complaints_and_gap_but_not_advice():
    facts = e.facts(REPORT)
    assert sum(f["found"] for f in facts) == 5
    assert len(facts) == 3 * 4 + 2 + 1
    assert not any("Recommendation" in f["text"] or "Proposed" in f["text"] for f in facts)


def test_trust_counts_and_unverified_list():
    trust = e.trust(REPORT)
    assert (trust["verified"], trust["not_found"]) == (5, 10)
    assert (trust["priced"], trust["competitors"], trust["sources"]) == (2, 3, 3)
    assert "Acme: Weakness" in trust["unverified"]
    assert "Zen: customer complaints" in trust["unverified"]


def test_each_cited_fact_has_the_passage_holding_it():
    long = "intro " * 200 + "Acme lunch is ₹180 per meal today " + "outro " * 200
    proofs = e.proofs(REPORT, ledger(a=long))
    price = next(f for f in proofs if f["competitor"] == "Acme" and f["field"] == "Price")
    [proof] = price["proof"]
    assert proof["url"] == A and "₹180 per meal" in proof["passage"]
    assert len(proof["passage"]) <= 320
    assert all(f["found"] for f in proofs)


def test_a_fact_with_no_matching_passage_keeps_its_link():
    proofs = e.proofs(REPORT, ledger(c="Completely unrelated words"))
    complaint = next(f for f in proofs if f["field"] == "complaint")
    assert complaint["proof"] == [{"url": C, "passage": None}]


@pytest.mark.parametrize("page, expected", [
    ("Meals at ₹180 per meal", ("per meal", None)),
    ("₹180 per box delivered", ("per meal", None)),
    ("Cost ₹180 for two", ("for two", None)),
    ("Monthly plan ₹180", ("subscription", "month")),
    ("₹180 per week", ("subscription", "week")),
    ("Subscription ₹180", ("subscription", None)),
    ("₹180 per plate", ("per dish", None)),
    ("Millet dosa ₹180", ("other", None)),
    ("₹180 / meal. 10-Day & Monthly plans", ("per meal", None)),  # the next sentence is separate
    ("Single ₹180per meal", ("per meal", None)),  # scraped text can lose the space
    ("Pasta box ₹180", ("other", None)),  # "a box" inside a word is not a cue
    ("Tapa plate ₹180", ("other", None)),
    ("₹180 per meal, monthly", ("other", None)),  # conflicting
    ("₹90 per meal | Dosa ₹180", ("other", None)),  # the cue belongs to another price
    ("₹180 per meal | ₹180 for two", ("other", None)),
])
def test_price_type_comes_from_the_source_text(page, expected):
    led = Ledger()
    led.add(A, page)
    assert p.price_type(("₹", 180.0), [A], led) == expected


def test_a_menu_order_page_means_per_dish():
    led = Ledger()
    led.add("https://z.example/city/order", "Millet dosa ₹180")
    assert p.price_type(("₹", 180.0), ["https://z.example/city/order"], led)[0] == "per dish"


def test_the_models_wording_does_not_set_the_type():
    report = REPORT.replace("₹180 per meal [", "₹180 per meal [", 1)
    records = p.price_records(report, ledger(a="Acme ₹180 for two"))
    assert records[0]["type"] == "for two" and not records[0]["comparable"]


def test_ranges_and_from_prices_use_the_low_end():
    report = REPORT.replace("₹180 per meal [", "₹150 - ₹180 per meal [")
    record = p.price_records(report, ledger(a="₹150 - ₹180 per meal"))[0]
    assert record["amount"] == 150 and record["from"]


def test_only_comparable_prices_are_charted_in_separate_groups():
    report = REPORT.replace("₹200 for two", "₹3,000 monthly")
    records = p.price_records(report, ledger(b="Zen ₹3,000 per month"))
    assert p.charts(records) == {
        "Per meal (₹)": {"Acme": 180.0},
        "Subscription, per month (₹)": {"Zen": 3000.0},
    }
    others = p.price_records(REPORT, ledger())
    assert p.charts(others) == {"Per meal (₹)": {"Acme": 180.0}}
    assert [r["competitor"] for r in others if not r["comparable"]] == ["Zen"]


def test_proposed_prices_are_listed_apart():
    assert p.proposed(REPORT) == ["Proposed: ₹180 per box"]
    assert all(r["competitor"] != "Proposed" for r in p.price_records(REPORT, ledger()))


def test_a_verified_price_without_a_currency_is_listed_as_not_comparable():
    report = REPORT.replace("₹200 for two", "Rice bowl 535")
    [record] = [r for r in p.price_records(report, ledger(b="Rice bowl 535")) if r["competitor"] == "Zen"]
    assert record["amount"] is None and record["type"] == "other" and not record["comparable"]
    assert record["text"] == "Rice bowl 535"

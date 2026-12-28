"""What each verified price buys, read from the source text, and which ones compare."""

import re
from urllib.parse import urlsplit

import evidence as e
import grounding as g

COMPARABLE = ("per meal", "subscription")
REACH = 30  # characters either side of an amount that can say what it buys

_CUES = {
    "for two": r"\bfor\s+(?:two|2)\b",
    "subscription": r"(?:\bper|\ba|/)\s?(?:month|week)\b|\bmonthly\b|\bweekly\b|\bsubscription\b",
    "per meal": r"(?:\bper|\ba|/)\s?(?:meal|box|tiffin)\b",
    "per dish": r"(?:\bper|\ba|/)\s?(?:dish|plate|item)\b",
}
_BREAK = r"[|•;\n]|\.\s+(?=[A-Z0-9])"


def _around(page, match, previous_end, next_start):
    """Text belonging to one amount: it stops at list breaks and at neighbouring amounts."""
    before = page[max(previous_end, match.start() - REACH) : match.start()]
    after = page[match.end() : min(next_start, match.end() + REACH)]
    return f"{re.split(_BREAK, before)[-1]} {match[0]} {re.split(_BREAK, after)[0]}"


def price_type(amount, urls, ledger):
    """(type, subscription period) for a (currency, number) amount in the cited pages."""
    types, periods, menu = set(), set(), False
    for url in urls:
        page = ledger.text(url)
        matches = list(g._AMOUNT.finditer(page))
        for i, match in enumerate(matches):
            if amount not in g._amounts(match[0]):
                continue
            previous_end = matches[i - 1].end() if i else 0
            next_start = matches[i + 1].start() if i + 1 < len(matches) else len(page)
            text = _around(page, match, previous_end, next_start).casefold()
            types |= {kind for kind, cue in _CUES.items() if re.search(cue, text)}
            periods |= {p for p in ("month", "week") if re.search(rf"{p}(?:ly)?\b", text)}
            menu = menu or bool(re.search(r"/(order|menu)\b", urlsplit(url).path))
    if not types and menu:
        types = {"per dish"}
    if len(types) != 1:
        return "other", None
    kind = types.pop()
    period = periods.pop() if kind == "subscription" and len(periods) == 1 else None
    return kind, period


def price_records(report, ledger):
    """One record per distinct amount in each competitor's verified Price cell."""
    records = []
    for row in e.table(report):
        name = g._display_name(row.get("Competitor", ""))
        cell = row.get("Price", "")
        urls = g._links(cell)
        if not urls:
            continue
        claim = " ".join(g._strip_links(cell).split())
        seen = set()
        for match in g._AMOUNT.finditer(claim):
            currency = g._currency(match["cur"] or match["scur"])
            number = g._number(match["num"] or match["snum"])
            kind, period = price_type((currency, number), urls, ledger) if ledger else ("other", None)
            if (number, currency, kind) in seen:
                continue
            seen.add((number, currency, kind))
            records.append({
                "competitor": name,
                "text": claim,
                "amount": number,
                "currency": currency,
                "from": bool(match["num2"]) or bool(re.search(r"\b(from|starting)\b", claim, re.I)),
                "type": kind,
                "period": period,
                "comparable": kind in COMPARABLE,
                "urls": urls,
            })
        if not seen and re.search(r"\d", claim):  # a number with no currency is still a price
            records.append({
                "competitor": name, "text": claim, "amount": None, "currency": "",
                "from": False, "type": "other", "period": None, "comparable": False, "urls": urls,
            })
    return records


def _group(record):
    if record["type"] == "per meal":
        return f"Per meal ({record['currency']})"
    period = f"per {record['period']}" if record["period"] else "period not stated"
    return f"Subscription, {period} ({record['currency']})"


def charts(records):
    """Chart title to each competitor's lowest comparable price of that kind."""
    groups = {}
    for record in records:
        if record["comparable"]:
            bars = groups.setdefault(_group(record), {})
            name = record["competitor"]
            bars[name] = min(record["amount"], bars.get(name, record["amount"]))
    return groups


def proposed(report):
    """The report's own price proposals, which are never market prices."""
    lines = e.section(report, "Recommended Positioning").splitlines()
    return [
        line.lstrip("- ").replace("Recommendation: ", "", 1).replace("**", "")
        for line in lines
        if "Proposed" in line
    ]

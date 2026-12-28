"""What the verified report states, what supports it and what is still unknown."""

import re

import grounding as g

PASSAGE = 300  # characters of retrieved text shown as proof


def section(report, title):
    body = re.search(rf"^## {title}\s*$(.*?)(?=^## |\Z)", report, re.M | re.S)
    return body[1].strip() if body else ""


def table(report):
    """The Key Competitors rows as dictionaries keyed by column."""
    rows = [l for l in section(report, "Key Competitors").splitlines() if l.startswith("|")]
    if len(rows) < 3:
        return []
    header = g._cells(rows[0])
    return [dict(zip(header, g._cells(row))) for row in rows[2:]]


def sources(report):
    return [l[2:] for l in section(report, "Sources").splitlines() if l.startswith("- ")]


def _fact(competitor, field, text):
    urls = list(dict.fromkeys(g._links(text)))
    return {
        "competitor": competitor,
        "field": field,
        "text": " ".join(g._strip_links(text).split()),
        "urls": urls,
        "found": bool(urls),
    }


def facts(report):
    """Table cells, customer complaints and market gap evidence. Advice is not a fact."""
    found = []
    for row in table(report):
        name = g._display_name(row.get("Competitor", ""))
        found += [_fact(name, field, text) for field, text in row.items() if field != "Competitor"]
    name = ""
    for line in section(report, "Customer Complaints").splitlines():
        if line.startswith("### "):
            name = g._display_name(line[4:])
        elif line.lstrip().startswith("- "):
            found.append(_fact(name, "complaint", line.lstrip()[2:]))
    for line in section(report, "Market Gap").splitlines():
        if line.lstrip().startswith("- ") and not g._ADVICE.match(line.lstrip()[2:]):
            found.append(_fact("", "market gap", line.lstrip()[2:]))
    return found


def passage(page, claim):
    """The part of the retrieved text that shares the claim's amount or wording."""
    amounts = g._amounts(claim)
    for match in g._AMOUNT.finditer(page):
        if amounts & g._amounts(match[0]):
            start = max(0, match.start() - PASSAGE // 2)
            return page[start : start + PASSAGE].strip()
    words = set(re.findall(r"\w{4,}", claim.casefold()))
    best, score = None, 0
    for start in range(0, max(len(page), 1), PASSAGE // 2):
        window = page[start : start + PASSAGE]
        hits = len(words & set(re.findall(r"\w{4,}", window.casefold())))
        if hits > score:
            best, score = window.strip(), hits
    return best if score >= min(2, len(words)) and score else None


def proofs(report, ledger):
    """Every cited fact with the retrieved passage and link for each of its sources."""
    cited = [f for f in facts(report) if f["found"]]
    for fact in cited:
        fact["proof"] = [
            {"url": url, "passage": passage(ledger.text(url), fact["text"]) if ledger else None}
            for url in fact["urls"]
        ]
    return cited


def trust(report):
    """The trust panel's counts and the list of what could not be verified."""
    all_facts = facts(report)
    rows = table(report)
    unverified = []
    for f in all_facts:
        if f["found"]:
            continue
        if f["field"] == "complaint":
            label = f"{f['competitor']}: customer complaints"
        elif f["field"] == "market gap":
            label = "Market gap evidence"
        else:
            label = f"{f['competitor']}: {f['field']}"
        unverified.append(label)
    return {
        "verified": sum(f["found"] for f in all_facts),
        "not_found": sum(not f["found"] for f in all_facts),
        "priced": sum(
            bool(g._links(r.get("Price", ""))) and bool(re.search(r"\d", g._strip_links(r["Price"])))
            for r in rows
        ),
        "competitors": len(rows),
        "sources": len(sources(report)),
        "unverified": list(dict.fromkeys(unverified)),
    }

"""Keeps model output tied to what the research tools actually retrieved.

Pure functions over Markdown text. A claim survives only if it cites a URL in
the run's ledger (and, for prices, the amount is in that URL's text), or is
advice labelled as such in an advice section.
"""

import re
from urllib.parse import urlsplit, urlunsplit

NOT_FOUND = "not found"
SECTIONS = [
    "Key Competitors",
    "Customer Complaints",
    "Market Gap",
    "Recommended Positioning",
    "30-Day Launch Plan",
    "Sources",
]
ADVICE_SECTIONS = {"market gap", "recommended positioning", "30-day launch plan"}
TABLE_COLUMNS = ["Competitor", "Price", "Channel", "Strength", "Weakness"]

_LABELS = (
    "Price|Offers|Channels?|Likes|Complaints|Strength|Weakness|Gap|Positioning|Target|Competitor"
)
_LABEL = re.compile(rf"^(\*\*)?(?:{_LABELS})(\*\*)?:(\*\*)?\s*", re.I)
_ADVICE = re.compile(
    rf"^(?:\*\*)?(?:(?:{_LABELS}|Price point|Week \d+|Days? [\d–-]+)(?:\*\*)?:\s*)?"
    r"(?:\*\*)?(?:Recommendation|Proposed)(?:\*\*)?:",
    re.I,
)

_PRICE_LABEL = re.compile(r"^(?:\*\*)?(?:price|prices|pricing)\b[^:\n]{0,20}:", re.I)

_MD_LINK = re.compile(r"\[([^\]]*)\]\((https?://(?:[^()\s]|\([^()\s]*\))+)\)")
_URL = re.compile(r"https?://[^\s<>\[\]|\"')]+(?:\([^()\s]*\))?")

_CUR = r"(?:[$€£₹¥]|\b(?:USD|EUR|GBP|INR|AUD|CAD|SGD|AED|JPY)\b|\bRs\b\.?)"
_NUM = r"\d+(?:,\d+)*(?:\.\d+)?(?:\s?[kK]\b)?"
_RANGE = r"\s*(?:-|–|—|to)\s*"
_WORDS = r"(?:dollars|euros|pounds|rupees)"
_AMOUNT = re.compile(
    rf"(?P<cur>{_CUR})\s*(?P<num>{_NUM})(?:{_RANGE}(?:{_CUR}\s*)?(?P<num2>{_NUM}))?"
    rf"|(?P<snum>{_NUM})\s*(?P<scur>{_CUR}|\b{_WORDS}\b)",
    re.I,
)
_PROPOSED = re.compile(
    rf"Proposed(?:\*\*)?:(?:\*\*)?\s*(?:about\s+|approx\.?\s+)?{_CUR}?\s*{_NUM}(?:\s*{_WORDS})?"
    rf"(?:{_RANGE}{_CUR}?\s*{_NUM})?",
    re.I,
)

_SENTENCE_END = re.compile(
    r"(?<!\bSt\.)(?<!\bMt\.)(?<!\bDr\.)(?<!\bMr\.)(?<!\bFt\.)(?<!\bCo\.)(?<!\bRs\.)"
    r"(?<!\bvs\.)(?<!\bInc\.)(?<!\be\.g\.)(?<!\bi\.e\.)(?<=[.!?])\s+(?=[A-Z0-9])"
)


def _normalise_url(url):
    parts = urlsplit(url.rstrip(".,;:!?"))
    host = parts.netloc.lower()
    if host.startswith("www."):  # www.x.com and x.com are the same site
        host = host[4:]
    return urlunsplit((parts.scheme.lower(), host, parts.path.rstrip("/"), parts.query, ""))


class Ledger:
    """URLs the tools returned during one run, with the text retrieved for each."""

    def __init__(self):
        self._pages = {}
        self.searches_ok = 0
        self.search_errors = []

    def add(self, url, text):
        key = _normalise_url(url)
        self._pages[key] = f"{self._pages.get(key, '')}\n{text}"

    def __contains__(self, url):
        return _normalise_url(url) in self._pages

    def text(self, url):
        return self._pages.get(_normalise_url(url), "")


def _number(raw):
    raw = raw.strip().lower()
    factor = 1000 if raw.endswith("k") else 1
    raw = raw.rstrip("k").strip()
    if re.fullmatch(r"\d+,\d{2}", raw):  # European decimal comma
        raw = raw.replace(",", ".")
    return float(raw.replace(",", "")) * factor


def _currency(raw):
    raw = raw.lower().rstrip(".")
    names = {
        "usd": "$", "dollars": "$", "eur": "€", "euros": "€", "gbp": "£", "pounds": "£",
        "inr": "₹", "rs": "₹", "rupees": "₹", "jpy": "¥",
    }
    return names.get(raw, raw)


def _amounts(text):
    found = set()
    for m in _AMOUNT.finditer(text):
        cur = _currency(m["cur"] or m["scur"])
        for num in (m["num"], m["num2"], m["snum"]):
            if num:
                found.add((cur, _number(num)))
    return found


def _bare_numbers(text):
    return {_number(n) for n in re.findall(_NUM, text)}


def _links(text):
    urls = [m[2] for m in _MD_LINK.finditer(text)]
    return urls + _URL.findall(_MD_LINK.sub("", text))


def _strip_links(text):
    return _URL.sub("", _MD_LINK.sub("", text))


def _drop_unverified(text, ledger):
    text = _MD_LINK.sub(lambda m: m[0] if m[2] in ledger else "", text)
    # Bare URLs, leaving those inside surviving Markdown links alone.
    return re.sub(
        rf"(?<!\]\()(?:{_URL.pattern})",
        lambda m: m[0] if m[0] in ledger else "",
        text,
    ).rstrip()


def _is_blank(text):
    bare = _LABEL.sub("", _strip_links(text).strip())
    return bare.strip(" .*_-—()").lower() in ("", NOT_FOUND)


def _clean_unit(text, ledger, advice, price=False):
    """Return a bullet, cell or sentence if it is supported, else 'not found'."""
    text = text.strip()
    if not text:
        return NOT_FOUND
    label = _LABEL.match(text)
    if label and label.end() == len(text):
        return text  # a bare "Likes:" introducing nested bullets
    fallback = (label[0] if label else "") + NOT_FOUND
    if _is_blank(text):
        return fallback

    cited = [u for u in _links(text) if u in ledger]
    claim = _strip_links(text)
    is_advice = advice and bool(_ADVICE.match(text))
    if is_advice:
        claim = _PROPOSED.sub("", claim)
    elif not cited:
        return fallback

    pages = "\n".join(ledger.text(u) for u in cited)
    if not _amounts(claim) <= _amounts(pages):
        return fallback
    # In a price, a number without a currency is still an amount.
    if (price or _PRICE_LABEL.match(text)) and not (
        _bare_numbers(_AMOUNT.sub(" ", claim)) <= _bare_numbers(pages)
    ):
        return fallback
    return _drop_unverified(text, ledger)


def _cells(line):
    inner = re.sub(r"^\||(?<!\\)\|$", "", line.strip())
    return [c.strip() for c in re.split(r"(?<!\\)\|", inner)]


def _row(cells):
    return "| " + " | ".join(cells) + " |"


def _is_separator(line):
    return bool(re.fullmatch(r"\s*\|?[\s:|-]*-[\s:|-]*\|?\s*", line)) and "|" in line


def _plain_name(text):
    return _display_name(text).casefold()


def _clean_row(line, ledger, advice, known, price_columns):
    name, *rest = _cells(line)
    cleaned = [
        _clean_unit(c, ledger, advice, price=i in price_columns) for i, c in enumerate(rest, 1)
    ]
    sourced = any(u in ledger for u in _links(line)) and any(
        not _is_blank(c) for c in [*cleaned, name]
    )
    if not sourced and _plain_name(name) not in known:
        return None
    return _row([_drop_unverified(name, ledger), *cleaned])


def _clean_heading(line, ledger):
    line = _drop_unverified(line, ledger)
    return _AMOUNT.sub(NOT_FOUND, line)


def _drop_unsourced_blocks(lines, ledger, known):
    """Remove `### Name` blocks that name something no source vouches for."""
    out, block = [], []
    advice = False

    def flush():
        if not block:
            return
        name = _plain_name(block[0])
        structural = re.match(r"(week|days?)\b", name)
        if structural or name in known or any(u in ledger for u in _links("\n".join(block))):
            out.extend(block)
        block.clear()

    for line in lines:
        if line.startswith("### ") and not advice:
            flush()
            block.append(line)
        elif line.startswith("## ") or line.startswith("# "):
            advice = line.lstrip("# ").casefold() in ADVICE_SECTIONS
            flush()
            out.append(line)
        elif block:
            block.append(line)
        else:
            out.append(line)
    flush()
    return out


def clean(markdown, ledger, known=()):
    """Remove or blank every claim the ledger does not support.

    `known` holds names that may appear without a source: competitors the user
    listed or that an earlier stage already verified.
    """
    known = {_plain_name(k) for k in known}
    lines = [l for l in markdown.strip().splitlines() if not l.strip().startswith("```")]
    out = []
    advice = False
    price_columns = set()
    price_indent = None  # set while inside the bullets nested under a bare "Price:"
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("#"):
            if stripped.startswith("## "):
                advice = stripped[3:].strip().casefold() in ADVICE_SECTIONS
            out.append(_clean_heading(stripped, ledger))
        elif not stripped or re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
            out.append(stripped)
        elif stripped.startswith("|"):
            if _is_separator(stripped):
                out.append(stripped)
            elif i + 1 < len(lines) and _is_separator(lines[i + 1]):
                out.append(_clean_heading(stripped, ledger))  # header row
                price_columns = {
                    n for n, cell in enumerate(_cells(stripped)) if "pric" in cell.casefold()
                }
            else:
                row = _clean_row(stripped, ledger, advice, known, price_columns)
                if row:
                    out.append(row)
        elif bullet := re.match(r"(\s*(?:[-*+]|\d+[.)])\s+)(.*)", line):
            indent = len(line) - len(line.lstrip())
            if price_indent is not None and indent <= price_indent:
                price_indent = None
            out.append(
                bullet[1]
                + _clean_unit(bullet[2], ledger, advice, price=price_indent is not None)
            )
            label = _PRICE_LABEL.match(bullet[2].strip())
            if label and not bullet[2].strip()[label.end() :].strip(" *"):
                price_indent = indent
        elif advice and _ADVICE.match(stripped):
            out.append(_clean_unit(stripped, ledger, advice))
        else:
            kept = [_clean_unit(s, ledger, advice) for s in _SENTENCE_END.split(stripped)]
            kept = [s for s in kept if not _is_blank(s) or s.endswith(":")]
            out.append(" ".join(kept) or NOT_FOUND)
    return "\n".join(_drop_unsourced_blocks(out, ledger, known))


def _display_name(heading):
    name = re.sub(r"\(\s*\)|\[\s*\]", "", _strip_links(heading))
    return name.strip(" *_#:-—")


def competitor_names(markdown):
    return [_display_name(l[4:]) for l in markdown.splitlines() if l.startswith("### ")]


def ensure_blocks(markdown, names, fields):
    """Add an all-'not found' block for each name the model left out."""
    present = {n.casefold() for n in competitor_names(markdown)}
    for name in names:
        if name.casefold() not in present:
            body = "\n".join(f"- {f}: {NOT_FOUND}" for f in fields)
            markdown += f"\n\n### {name}\n{body}"
    return markdown


def limit_blocks(markdown, maximum):
    starts = [m.start() for m in re.finditer(r"^### ", markdown, re.M)]
    return markdown[: starts[maximum]].rstrip() if len(starts) > maximum else markdown


def add_shortfall_note(markdown, section, count):
    if count >= 3:
        return markdown
    if count == 0:
        note = "No competitors could be verified from sources."
    else:
        noun = "competitor" if count == 1 else "competitors"
        note = f"Only {count} {noun} could be verified from sources; no more were found."
    return markdown.replace(f"## {section}\n", f"## {section}\n{note}\n\n", 1)


def check_table(markdown, section, names, columns=None):
    """Problems with the competitor table under `## section`."""
    body = re.search(rf"^## {re.escape(section)}\s*$(.*?)(?=^## |\Z)", markdown, re.M | re.S)
    if not body:
        return [f"missing section '## {section}'"]
    rows = [l for l in body[1].splitlines() if l.strip().startswith("|")]
    if len(rows) < 2 or not _is_separator(rows[1]):
        return [f"'## {section}' needs a Markdown table"]
    header = _cells(rows[0])
    if columns and header != columns:
        return [f"'## {section}' table columns must be exactly: {' | '.join(columns)}"]
    if any(len(_cells(r)) != len(header) for r in rows[2:]):
        return [f"'## {section}' rows need {len(header)} cells; write any '|' inside a cell as '\\|'"]
    listed = [_plain_name(_cells(r)[0]) for r in rows[2:]]
    wanted = [_plain_name(n) for n in names]
    if sorted(listed) != sorted(wanted):
        return [f"'## {section}' table needs exactly one row for each of: {', '.join(names) or 'none'}"]
    return []


def check_report(markdown, names):
    """Structural problems in a report (Sources is added afterwards by code)."""
    headings = [l[3:].strip() for l in markdown.splitlines() if l.startswith("## ")]
    wanted = SECTIONS[:-1]
    if [h for h in headings if h != "Sources"] != wanted:
        return [f"the '##' sections must be exactly, in order: {', '.join(wanted)}"]
    return check_table(markdown, "Key Competitors", names, TABLE_COLUMNS)


def rebuild_sources(markdown):
    """Replace any Sources section with the URLs actually cited in the body."""
    body = re.split(r"^## Sources\s*$", markdown, flags=re.M)[0].rstrip()
    urls = {}
    for url in _links(body):
        urls.setdefault(_normalise_url(url), url.rstrip(".,;:!?"))
    listing = "\n".join(f"- {u}" for u in urls.values()) or NOT_FOUND
    return f"{body}\n\n## Sources\n\n{listing}\n"

"""The recording tools, with HTTP mocked."""

from types import SimpleNamespace

import pytest
import requests

import tools
from grounding import Ledger


class Reply:
    def __init__(self, status=200, payload=None, html=""):
        self.status_code = status
        self._payload = payload
        self.text = html
        self.content = html.encode()
        self.apparent_encoding = "utf-8"
        self.encoding = None

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("SERPER_API_KEY", "test-key")


def test_search_records_returned_links_with_their_text(monkeypatch):
    payload = {
        "organic": [{"title": "Acme", "link": "https://acme.example", "snippet": "$49 a month"}],
        "knowledgeGraph": {"title": "Acme", "website": "https://kg.example"},
    }
    monkeypatch.setattr(requests, "post", lambda *a, **k: Reply(payload=payload))
    ledger = Ledger()
    result = tools.RecordingSearchTool(ledger=ledger)._run(search_query="gyms")
    assert "https://acme.example" in str(result)
    assert "$49 a month" in ledger.text("https://acme.example")
    assert "https://kg.example" in ledger
    assert ledger.searches_ok == 1


def test_failed_search_returns_a_message_and_records_nothing(monkeypatch):
    monkeypatch.setattr(requests, "post", lambda *a, **k: Reply(status=403))
    ledger = Ledger()
    result = tools.RecordingSearchTool(ledger=ledger)._run(search_query="gyms")
    assert result.startswith("Search failed")
    assert ledger.searches_ok == 0 and ledger.search_errors


def test_successful_page_is_recorded_in_full_but_truncated_for_the_agent(monkeypatch):
    html = "<p>" + "word " * 4000 + "Price $49</p>"
    monkeypatch.setattr(tools, "safe_get", lambda *a, **k: Reply(html=html))
    ledger = Ledger()
    result = tools.RecordingScrapeTool(ledger=ledger)._run(website_url="https://acme.example/p")
    assert len(result) <= tools.MAX_CHARS + 200 and "$49" not in result
    assert "$49" in ledger.text("https://acme.example/p")


@pytest.mark.parametrize("status", [301, 403, 404, 500])
def test_error_status_is_not_recorded(monkeypatch, status):
    monkeypatch.setattr(tools, "safe_get", lambda *a, **k: Reply(status=status, html="$49"))
    ledger = Ledger()
    result = tools.RecordingScrapeTool(ledger=ledger)._run(website_url="https://acme.example")
    assert str(status) in result
    assert "https://acme.example" not in ledger


def test_fetch_exception_is_not_recorded(monkeypatch):
    def boom(*a, **k):
        raise requests.Timeout("slow")

    monkeypatch.setattr(tools, "safe_get", boom)
    ledger = Ledger()
    result = tools.RecordingScrapeTool(ledger=ledger)._run(website_url="https://acme.example")
    assert result.startswith("Could not read page")
    assert "https://acme.example" not in ledger


def test_private_address_is_blocked_by_safe_get():
    ledger = Ledger()
    result = tools.RecordingScrapeTool(ledger=ledger)._run(website_url="http://127.0.0.1/x")
    assert result.startswith("Could not read page")
    assert "http://127.0.0.1/x" not in ledger


def test_each_run_has_its_own_ledger():
    one, two = Ledger(), Ledger()
    assert tools.RecordingScrapeTool(ledger=one).ledger is one
    assert tools.RecordingSearchTool(ledger=two).ledger is two


def test_rank_and_url_numbers_are_not_recorded_as_source_text(monkeypatch):
    link = "https://acme.example/item/999"
    payload = {"organic": [{"title": "Acme", "link": link, "snippet": "Rs 150", "position": 3}]}
    monkeypatch.setattr(requests, "post", lambda *a, **k: Reply(payload=payload))
    ledger = Ledger()
    tools.RecordingSearchTool(ledger=ledger)._run(search_query="meals")
    assert ledger.text(link).split() == ["Acme", "Rs", "150"]


@pytest.mark.parametrize(
    "hidden",
    [
        '<div class="trusted-item hide">$10</div>',
        '<div class="w-condition-invisible">$10</div>',
        '<div class="hidden">$10</div>',
        "<div hidden>$10</div>",
        '<div style="display: none">$10</div>',
        '<div style="visibility:hidden"><p>$10</p></div>',
        '<div class="hide"><div class="hide">$10</div></div>',
        "<template>$10</template><script>var p='$10'</script><style>a:after{content:'$10'}</style>",
    ],
)
def test_text_a_visitor_cannot_see_is_not_recorded(monkeypatch, hidden):
    html = f"<body>{hidden}<p>$98 per month</p></body>"
    monkeypatch.setattr(tools, "safe_get", lambda *a, **k: Reply(html=html))
    ledger = Ledger()
    tools.RecordingScrapeTool(ledger=ledger)._run(website_url="https://acme.example")
    assert ledger.text("https://acme.example").split() == ["$98", "per", "month"]


def test_responsive_classes_that_show_on_desktop_are_kept(monkeypatch):
    html = '<div class="hidden md:block">$98</div>'
    monkeypatch.setattr(tools, "safe_get", lambda *a, **k: Reply(html=html))
    ledger = Ledger()
    tools.RecordingScrapeTool(ledger=ledger)._run(website_url="https://acme.example")
    assert "$98" in ledger.text("https://acme.example")

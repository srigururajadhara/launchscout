"""Search and scrape tools that record what they retrieved, for source checking."""

from typing import Any

from bs4 import BeautifulSoup
from crewai_tools import ScrapeWebsiteTool, SerperDevTool
from crewai_tools.security.safe_requests import safe_get
from pydantic import Field

from grounding import Ledger

MAX_CHARS = 8000  # page text handed to the agent; the ledger keeps all of it


class RecordingSearchTool(SerperDevTool):
    ledger: Ledger = Field(exclude=True)
    model_config = {"arbitrary_types_allowed": True}

    def _run(self, **kwargs: Any) -> Any:
        try:
            results = super()._run(**kwargs)
        except Exception as error:
            self.ledger.search_errors.append(type(error).__name__)
            return f"Search failed: {type(error).__name__}. Try a different query."
        self.ledger.searches_ok += 1
        self._record(results)
        return results

    def _record(self, node: Any) -> None:
        """Record every link in the results with the text that came with it."""
        if isinstance(node, list):
            for item in node:
                self._record(item)
        elif isinstance(node, dict):
            # Ranks and URLs hold numbers that no page states, so leave them out.
            text = " ".join(
                str(v)
                for k, v in node.items()
                if k != "position"
                and isinstance(v, (str, int, float))
                and not str(v).startswith("http")
            )
            for key in ("link", "website", "descriptionLink"):
                url = node.get(key)
                if isinstance(url, str) and url.startswith("http"):
                    self.ledger.add(url, text)
            for value in node.values():
                self._record(value)


class RecordingScrapeTool(ScrapeWebsiteTool):
    ledger: Ledger = Field(exclude=True)
    model_config = {"arbitrary_types_allowed": True}

    def _run(self, **kwargs: Any) -> str:
        url = kwargs.get("website_url", self.website_url)
        if not url:
            return "Could not read page: no URL given."
        try:
            page = safe_get(url, timeout=15, headers=self.headers, cookies={})
            if not 200 <= page.status_code < 300:
                return f"Could not read page: HTTP {page.status_code}."
            page.encoding = page.apparent_encoding
            text = " ".join(BeautifulSoup(page.text, "html.parser").get_text(" ").split())
        except Exception as error:
            return f"Could not read page: {type(error).__name__}."
        self.ledger.add(url, text)
        return f"Content of {url}:\n{text[:MAX_CHARS]}"

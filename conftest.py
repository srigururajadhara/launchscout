
import pytest


@pytest.fixture(autouse=True)
def no_price_search(monkeypatch):
    """Keep tests offline: the extra price search finds nothing unless a test replaces this."""
    import crew

    class Nothing:
        def _run(self, **kwargs):
            return {}

    monkeypatch.setattr(crew, "price_search_tools", lambda ledger: (Nothing(), Nothing()))


@pytest.fixture(autouse=True)
def runs_folder(monkeypatch, tmp_path):
    """Saved runs go to a temporary folder, never the project's runs/."""
    import runs

    monkeypatch.setattr(runs, "ROOT", tmp_path / "runs")

from datetime import datetime, timezone

import httpx
import pytest

from app.agents.news import NewsAgent


def test_parses_gdelt_seendate_as_utc():
    parsed = NewsAgent()._parse_gdelt_datetime("20251225T123000Z")
    assert parsed == datetime(2025, 12, 25, 12, 30, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("bad", [None, "", "not a date", "20251325T123000Z"])
def test_bad_dates_return_none(bad):
    assert NewsAgent()._parse_gdelt_datetime(bad) is None


def test_article_without_a_valid_date_is_skipped(monkeypatch):
    articles = [
        {"title": "Good", "url": "https://example.com/1", "seendate": "20251225T123000Z"},
        {"title": "Bad", "url": "https://example.com/2", "seendate": "garbage"},
    ]
    real_client = httpx.Client
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"articles": articles}))
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: real_client(transport=transport))

    news = NewsAgent().fetch_from_gdelt("AAPL")

    assert [n.title for n in news] == ["Good"]
    assert news[0].published_at == datetime(2025, 12, 25, 12, 30, 0, tzinfo=timezone.utc)
    
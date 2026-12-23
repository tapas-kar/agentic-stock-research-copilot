from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import List
from urllib.parse import quote
from app.schemas.models import NewsItem
from app.utils.config import settings
from app.utils.logging import get_logger

import httpx
import time
import random


log = get_logger("NewsAgent")

class NewsAgent:
    """
    Fetches recent news using GDELT 2.1 DOC API (no key).
    We query by ticker + 'stock' to reduce noise.
    """

    def __init__(self, timeout_s: float = 10.0):
        self.timeout_s = timeout_s

    def fetch_from_gdelt(self, ticker: str, limit: int = 10) -> List[NewsItem]:
        t = ticker.upper().strip()
        query = quote(f"{t} stock")
        url = (
            "https://api.gdeltproject.org/api/v2/doc/doc"
            f"?query={query}"
            f"&mode=artlist"
            f"&format=json"
            f"&sort=hybridrel"
            f"&maxrecords={limit}"
        )

        log.info(f"fetch_news ticker={t} url={url}")

        data = None
        max_attempts = 4

        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
            for attempt in range(1, max_attempts + 1):
                try:

                    r = client.get(url)

                    if r.status_code == 429:
                        sleep_s = (2 ** (attempt - 1)) + random.uniform(0, 0.5)
                        log.info(f"gdelt_rate_limited attempt={attempt}/{max_attempts} sleep_s={sleep_s:.2f}")
                        time.sleep(sleep_s)
                        continue

                    r.raise_for_status()
                    data = r.json()
                    break
                except httpx.ReadTimeout:
                    sleep_s = (2 ** (attempt - 1)) + random.uniform(0, 0.5)
                    log.info(f"gdelt_timeout attempt={attempt}/{max_attempts} sleep_s={sleep_s:.2f}")
                    time.sleep(sleep_s)

        if data is None:
            log.info("gdelt_unavailable returning_empty_news")
            return []

        articles = data.get("articles", []) or []
        news: List[NewsItem] = []

        for a in articles:
            title = (a.get("title") or "").strip()
            source = (a.get("sourceCountry") or a.get("sourceCollection") or "GDELT").strip()
            url = a.get("url")

            # GDELT dates look like "20251225T123000Z" (UTC)
            raw_dt = a.get("seendate") or a.get("datetime") or a.get("sourceDate")
            published_at = self._parse_gdelt_datetime(raw_dt)

            if not title or not url:
                continue

            # Never guess a timestamp: a wrong time is worse than a missing article.
            if published_at is None:
                log.info(f"gdelt_bad_date skipping_article raw_dt={raw_dt!r}")
                continue

            try:
                news.append(
                    NewsItem(
                        title=title,
                        source=source,
                        published_at=published_at,
                        url=url,
                        summary=None,
                    )
                )
            except Exception:
                # If URL invalid for HttpUrl or any schema issue, skip
                continue

        return news
    
    def fetch_from_finnhub(self, ticker: str, limit: int = 10) -> List[NewsItem]:
        t = ticker.upper().strip()

        log.info(f"fetch_from_finnhub ticker={t}")

        if not settings.finnhub_api_key:
            log.info("missing_finnhub_api_key")
            return []

        today = datetime.now(timezone.utc).date()
        week_ago = today - timedelta(days=7)

        url = (
            f"https://finnhub.io/api/v1/company-news"
            f"?symbol={t}"
            f"&from={week_ago}"
            f"&to={today}"
        )

        headers = {"X-Finnhub-Token": settings.finnhub_api_key}

        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
            r = client.get(url, headers=headers)
            r.raise_for_status()

            data = r.json()

        news: List[NewsItem] = []

        for article in data[:limit]:
            try:
                news.append(
                    NewsItem(
                        title=article.get("headline", "").strip(),
                        source=article.get("source", "Finnhub"),
                        published_at=datetime.fromtimestamp(
                            article.get("datetime", 0),
                            tz=timezone.utc,
                        ),
                        url=article.get("url"),
                        summary=article.get("summary"),
                    )
                )
            except Exception:
                continue

        return news
    
    def fetch_news(self, ticker: str, limit: int = 10) -> List[NewsItem]:
        try:
            news = self.fetch_from_gdelt(ticker, limit)
            if news:
                return news
            log.info("gdelt_returned_empty trying_finnhub")
            # raise RuntimeError("forcing_finnhub_for_testing")
        except Exception as e:
            log.info(f"gdelt_failed error={e} trying_finnhub")

        try:
            return self.fetch_from_finnhub(ticker, limit)
        except Exception as e:
            log.info(f"finnhub_failed error={e}")

        return []

    def _parse_gdelt_datetime(self, s: str | None) -> datetime | None:
        if not s:
            return None
        try:
            dt = datetime.strptime(s, "%Y%m%dT%H%M%SZ")
        except ValueError:
            return None
        return dt.replace(tzinfo=timezone.utc)

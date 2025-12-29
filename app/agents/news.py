from __future__ import annotations
from datetime import datetime, timezone
from typing import List
from urllib.parse import quote

import httpx

from app.schemas.models import NewsItem
from app.utils.logging import get_logger

log = get_logger("NewsAgent")

class NewsAgent:
    """
    Fetches recent news using GDELT 2.1 DOC API (no key).
    We query by ticker + 'stock' to reduce noise.
    """

    def __init__(self, timeout_s: float = 10.0):
        self.timeout_s = timeout_s

    def fetch_news(self, ticker: str, limit: int = 10) -> List[NewsItem]:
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

        with httpx.Client(timeout=self.timeout_s, follow_redirects=True) as client:
            r = client.get(url)
            r.raise_for_status()
            data = r.json()

        articles = data.get("articles", []) or []
        news: List[NewsItem] = []

        for a in articles:
            title = (a.get("title") or "").strip()
            source = (a.get("sourceCountry") or a.get("sourceCollection") or "GDELT").strip()
            url = a.get("url")

            # GDELT dates often look like "20251225123000"
            raw_dt = a.get("seendate") or a.get("datetime") or a.get("sourceDate")
            published_at = self._parse_gdelt_datetime(raw_dt) or datetime.now(timezone.utc)

            if not title or not url:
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

    def _parse_gdelt_datetime(self, s: str | None) -> datetime | None:
        if not s:
            return None
        try:
            # Expected format: YYYYMMDDHHMMSS
            if len(s) >= 14 and s[:14].isdigit():
                dt = datetime.strptime(s[:14], "%Y%m%d%H%M%S")
                return dt.replace(tzinfo=timezone.utc)
        except Exception:
            return None
        return None

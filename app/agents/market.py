from __future__ import annotations
from datetime import datetime, timezone

import yfinance as yf

from app.schemas.models import MarketSnapshot
from app.utils.logging import get_logger

log = get_logger("MarketDataAgent")

class MarketDataAgent:
    """
    Fetches basic snapshot using yfinance.
    Keep it small + reliable for MVP.
    """

    def fetch_snapshot(self, ticker: str) -> MarketSnapshot:
        t = ticker.upper().strip()
        log.info(f"fetch_snapshot ticker={t}")

        yf_ticker = yf.Ticker(t)
        info = yf_ticker.info or {}

        # yfinance field availability varies by ticker; be defensive.
        price = info.get("regularMarketPrice") or info.get("currentPrice")
        prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
        volume = info.get("regularMarketVolume")

        if price is None or prev_close is None:
            # Fallback: try 5d history
            hist = yf_ticker.history(period="5d")
            if hist is None or hist.empty:
                raise RuntimeError(f"Could not fetch price data for {t}")
            price = float(hist["Close"].iloc[-1])
            prev_close = float(hist["Close"].iloc[-2]) if len(hist) >= 2 else price

        price = float(price)
        prev_close = float(prev_close)
        pct_change = round((price - prev_close) / prev_close * 100, 2) if prev_close != 0 else 0.0

        currency = info.get("currency") or "USD"

        return MarketSnapshot(
            ticker=t,
            as_of=datetime.now(timezone.utc),
            currency=currency,
            price=price,
            prev_close=prev_close,
            pct_change=pct_change,
            volume=int(volume) if volume is not None else None,
            source="yfinance",
        )

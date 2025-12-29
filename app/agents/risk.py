from __future__ import annotations
from typing import List

from app.schemas.models import MarketSnapshot, NewsItem, RiskFlags
from app.utils.logging import get_logger

log = get_logger("RiskAgent")

class RiskAgent:
    """
    Deterministic, interview-friendly risk flags.
    No LLM yet (keeps it testable).
    """

    def compute(self, market: MarketSnapshot, news: List[NewsItem]) -> RiskFlags:
        flags: List[str] = []
        notes: List[str] = []

        abs_move = abs(market.pct_change)

        # Price volatility heuristics
        if abs_move >= 3.0:
            flags.append("high_volatility")
            notes.append(f"Large daily move detected: {market.pct_change}% vs prev close.")
        elif abs_move >= 1.0:
            flags.append("potential_volatility")
            notes.append(f"Moderate daily move: {market.pct_change}% vs prev close.")
        else:
            notes.append(f"Low daily move: {market.pct_change}% vs prev close.")

        # Liquidity heuristic
        if market.volume is not None and market.volume < 2_000_000:
            flags.append("low_liquidity")
            notes.append(f"Lower volume observed: {market.volume:,}.")

        # News volume heuristic
        if len(news) == 0:
            flags.append("no_recent_news")
            notes.append("No recent news returned; results may be incomplete.")
        elif len(news) >= 8:
            flags.append("news_heavy")
            notes.append(f"High news volume returned: {len(news)} articles (top feed).")

        log.info(f"computed_risk flags={flags}")
        return RiskFlags(flags=flags, notes=notes)

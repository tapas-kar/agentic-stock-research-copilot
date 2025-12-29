import argparse
import json
import time
from datetime import datetime, timezone, timedelta

from app.schemas.models import (
    InputRequest,
    MarketSnapshot,
    NewsItem,
    RiskFlags,
    MemoSection,
    Citation,
    ResearchMemo,
)
from app.utils.logging import get_logger

from app.agents.market import MarketDataAgent
from app.agents.news import NewsAgent
from app.agents.risk import RiskAgent
from app.agents.synth import SynthesisAgent
from app.services.postprocess import enforce_citations


log = get_logger("stock_copilot")

def build_memo(req: InputRequest) -> ResearchMemo:
    t0 = time.time()
    now = datetime.now(timezone.utc)

    # market = MarketSnapshot(
    #     ticker=req.ticker.upper(),
    #     as_of=now,
    #     price=195.23,
    #     prev_close=193.10,
    #     pct_change=round((195.23 - 193.10) / 193.10 * 100, 2),
    #     volume=52_000_000,
    #     source="stub_market",
    # )

    # news = [
    #     NewsItem(
    #         title=f"{req.ticker.upper()} announces product updates",
    #         source="Stub News",
    #         published_at=now - timedelta(hours=6),
    #         url="https://example.com/news/1",
    #         summary="Stub summary. Replace with real news later.",
    #     ),
    #     NewsItem(
    #         title=f"Analysts discuss {req.ticker.upper()} outlook",
    #         source="Stub News",
    #         published_at=now - timedelta(days=1),
    #         url="https://example.com/news/2",
    #         summary="Stub summary. Replace with real news later.",
    #     ),
    # ]

    market_agent = MarketDataAgent()
    news_agent = NewsAgent()

    market = market_agent.fetch_snapshot(req.ticker)
    news = news_agent.fetch_news(req.ticker, limit=10)

    risk_agent = RiskAgent()
    risk = risk_agent.compute(market, news)

    synth = SynthesisAgent()
    sections = synth.synthesize(market=market, news=news, risk=risk, user_question=req.user_question)

    try:
        enforce_citations(sections, news)
    except Exception as e:
        log.info(f"citation_enforcement_failed error={e}")
        raise

    # risk = RiskFlags(
    #     flags=["potential_volatility"],
    #     notes=["Price moved >1% vs previous close (stub rule)."],
    # )

    # news_bullets = (
    #     [f"{n.title} (source: {n.source})" for n in news[:5]]
    #     if news
    #     else ["No recent news found from source (GDELT)."]
    # )

    # sections = [
    #     MemoSection(
    #         heading="Business & Context",
    #         bullets=[
    #             "This is a stub memo to validate contracts and plumbing.",
    #             "Week 1 will replace stubs with real agents.",
    #         ],
    #     ),
    #     MemoSection(
    #         heading="Recent Price Action",
    #         bullets=[
    #             f"Last price: {market.price} {market.currency} ({market.pct_change}% vs prev close).",
    #             f"Volume: {market.volume:,} (if available).",
    #         ],
    #     ),
    #     MemoSection(
    #         heading="Key News Drivers",
    #         bullets=news_bullets,
    #     ),
    #     MemoSection(
    #         heading="Risks & Watchouts",
    #         bullets=risk.flags + risk.notes,
    #     ),
    # ]

    # citations = [
    #     Citation(kind="market", source=market.source),
    #     Citation(kind="news", source=news[0].source, url=news[0].url),
    #     Citation(kind="news", source=news[1].source, url=news[1].url),
    # ]

    citations = [Citation(kind="market", source=market.source)]
    for n in news[:5]:
        citations.append(Citation(kind="news", source=n.source, url=n.url))

    return ResearchMemo(
        ticker=req.ticker.upper(),
        as_of=market.as_of,
        market_snapshot=market,
        news=news,
        risk=risk,
        sections=sections,
        citations=citations,
        generation_latency_ms=int((time.time() - t0) * 1000),
    )

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", required=True)
    parser.add_argument("--horizon", default="1m")
    parser.add_argument("--question", default=None)
    args = parser.parse_args()

    req = InputRequest(ticker=args.ticker, horizon=args.horizon, user_question=args.question)
    memo = build_memo(req)

    log.info(f"generated_memo ticker={memo.ticker} latency_ms={memo.generation_latency_ms}")
    print(json.dumps(memo.model_dump(mode="json"), indent=2))

if __name__ == "__main__":
    main()

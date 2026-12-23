import argparse
import json
import time

from app.schemas.models import (
    InputRequest,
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

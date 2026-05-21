from __future__ import annotations
from typing import List
from datetime import datetime

from openai import OpenAI

from app.schemas.models import MarketSnapshot, NewsItem, RiskFlags, MemoSection
from app.utils.config import settings
from app.utils.logging import get_logger

log = get_logger("SynthesisAgent")

class SynthesisAgent:
    """
    Produces memo sections from structured inputs.
    Forces citations by requiring each news bullet to include [n] markers.
    """

    def __init__(self, model: str | None = None):
        self.client = OpenAI(api_key=settings.openai_api_key)
        # self.model = model or (getattr(settings, "openai_model", None) or "gpt-4o-mini")
        self.model = model or settings.openai_model

    def synthesize(
        self,
        market: MarketSnapshot,
        news: List[NewsItem],
        risk: RiskFlags,
        user_question: str | None = None,
    ) -> List[MemoSection]:
        numbered_news = "\n".join(
            [f"[{i+1}] {n.title} ({n.url})" for i, n in enumerate(news[:8])]
        ) or "No news articles."

        prompt = f"""
You are an equity research assistant. Create a concise research memo.
Rules:
- Do NOT give buy/sell recommendations.
- Every bullet under "Key News Drivers" MUST include at least one citation marker like [1], [2], etc.
- If there are news articles, do not write any Key News Drivers bullet without a citation marker.
- Every bullet under "Risks & Watchouts" that references news MUST include a citation marker.
- Keep it factual and grounded in the inputs.
- Use short bullet points, no long paragraphs.

Inputs:
MARKET:
- Ticker: {market.ticker}
- Price: {market.price} {market.currency}
- Prev close: {market.prev_close}
- Pct change: {market.pct_change}%
- Volume: {market.volume}

NEWS (use citations):
{numbered_news}

RISK FLAGS:
- {", ".join(risk.flags) if risk.flags else "none"}
RISK NOTES:
- {" | ".join(risk.notes) if risk.notes else "none"}

User question (optional):
{user_question or "None"}

Output EXACTLY in this JSON format (no extra keys, no prose outside JSON):
{{
  "sections": [
    {{"heading": "Business & Context", "bullets": ["..."]}},
    {{"heading": "Recent Price Action", "bullets": ["..."]}},
    {{"heading": "Key News Drivers", "bullets": ["..."]}},
    {{"heading": "Risks & Watchouts", "bullets": ["..."]}}
  ]
}}
""".strip()

        log.info("synthesize start")
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a careful assistant that follows formatting rules exactly."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )

        content = resp.choices[0].message.content or ""
        # Minimal JSON parsing without extra deps:
        import json
        data = json.loads(content)
        sections_raw = data["sections"]

        sections: List[MemoSection] = []
        for s in sections_raw:
            sections.append(MemoSection(heading=s["heading"], bullets=s["bullets"]))
        return sections

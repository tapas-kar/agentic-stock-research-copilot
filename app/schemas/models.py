from __future__ import annotations
from datetime import datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, HttpUrl

Horizon = Literal["1d", "1w", "1m", "3m", "6m", "1y"]

class InputRequest(BaseModel):
    ticker: str = Field(..., min_length=1, description="Ticker symbol, e.g., AAPL")
    horizon: Horizon = Field(default="1m")
    user_question: Optional[str] = Field(default=None)

class MarketSnapshot(BaseModel):
    ticker: str
    as_of: datetime
    currency: str = "USD"
    price: float
    prev_close: float
    pct_change: float
    volume: Optional[int] = None
    source: str = Field(default="stub_market")

class NewsItem(BaseModel):
    title: str
    source: str
    published_at: datetime
    url: HttpUrl
    summary: Optional[str] = None

class RiskFlags(BaseModel):
    flags: List[str] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)

class Citation(BaseModel):
    kind: Literal["news", "market"]
    source: str
    url: Optional[HttpUrl] = None

class MemoSection(BaseModel):
    heading: str
    bullets: List[str]

class ResearchMemo(BaseModel):
    ticker: str
    as_of: datetime
    market_snapshot: MarketSnapshot
    news: List[NewsItem]
    risk: RiskFlags
    sections: List[MemoSection]
    citations: List[Citation]
    generation_latency_ms: Optional[int] = None

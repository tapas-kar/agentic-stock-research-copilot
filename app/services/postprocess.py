from __future__ import annotations
import re
from typing import List

from app.schemas.models import MemoSection, NewsItem
from app.utils.logging import get_logger

log = get_logger("PostProcess")

CITE_RE = re.compile(r"\[\d+\]")

def enforce_citations(sections: List[MemoSection], news: List[NewsItem]) -> None:
    if not news:
        return

    for s in sections:
        if s.heading.strip().lower() == "key news drivers":
            for b in s.bullets:
                if not CITE_RE.search(b):
                    raise ValueError(
                        "Citation enforcement failed: a Key News Drivers bullet has no [n] marker."
                    )
    log.info("citation_enforcement passed")

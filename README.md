# Agentic Stock Research Copilot

A command-line tool that turns market data and recent news for a stock into a short, structured research memo with citations.

It is a multi-stage pipeline with an LLM synthesis step. It summarises and flags; it does not predict prices, generate trading signals or give buy/sell recommendations.

## How it works

```
ticker -> market data -> news -> risk rules -> LLM synthesis -> citation check -> JSON memo
```

| Stage          | File                          | What it does                                                                                                 |
| -------------- | ----------------------------- | ------------------------------------------------------------------------------------------------------------ |
| Market data    | `app/agents/market.py`        | Gets price, previous close and volume from yfinance; falls back to 5-day history if price fields are missing |
| News           | `app/agents/news.py`          | Gets articles from GDELT, and from Finnhub if GDELT fails or returns nothing                                 |
| Risk           | `app/agents/risk.py`          | Applies fixed rules for large price moves, low volume and news flow                                          |
| Synthesis      | `app/agents/synth.py`         | Asks an OpenAI model to write the memo from those inputs only                                                |
| Citation check | `app/services/postprocess.py` | Rejects the memo if a Key News Drivers bullet has no `[n]` marker                                            |

## Design decisions

- **Fixed order of steps.** The LLM is called once, at the end, so data collection and risk flags stay predictable.
- **Typed data between stages.** Stages exchange Pydantic models (`app/schemas/models.py`), so each can be changed or tested on its own.
- **Rules for risk, not the LLM.** The same inputs always give the same flags.
- **Retries for news.** GDELT rate limits and timeouts are retried with exponential backoff and jitter.
- **Structured logs.** Every stage logs JSON.

## Quickstart (Windows / PowerShell)

Requires Python 3.11 or later.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env

# Fill OPENAI_API_KEY in .env (FINNHUB_API_KEY is optional)
python -m app.cli --ticker AAPL
python -m app.cli --ticker AAPL --question "What moved the stock this week?"
```

## Tests

```powershell
python -m pip install pytest
python -m pytest
```

The tests cover news timestamps and need no network access or API keys.

## Sample memo

Illustrative output for a made-up company, shortened to the main fields:

```json
{
  "ticker": "EXMP",
  "market_snapshot": {
    "price": 103.5,
    "prev_close": 100.0,
    "pct_change": 3.5,
    "volume": 1500000
  },
  "risk": {
    "flags": ["high_volatility", "low_liquidity"]
  },
  "sections": [
    {
      "heading": "Recent Price Action",
      "bullets": ["Up 3.5% to 103.50 USD from a previous close of 100.00."]
    },
    {
      "heading": "Key News Drivers",
      "bullets": [
        "Full-year revenue guidance was raised [1].",
        "The new product line launch was delayed [2]."
      ]
    }
  ]
}
```

## Limitations

- The citation check confirms that a marker is present, not that it points to a real article or that the claim is correct.
- `--horizon` is accepted but does not affect the memo yet.
- For GDELT articles, `published_at` is when GDELT first saw the article, which can be later than publication.
- yfinance is an unofficial data source, and its fields vary by ticker.

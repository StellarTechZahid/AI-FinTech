# FinSight — Multi-Agent Investment Research System

FinSight is an intermediate-level Python OOP and Streamlit project that helps beginners understand listed companies through source-backed market data and six specialist AI agents.

## Six-agent architecture

1. **Company Research Agent** — resolves the Yahoo Finance symbol, checks the returned company/security identity, and gathers available company facts, statements and daily price history.
2. **Fundamental Analysis Agent** — explains profitability, revenue, debt, cash flow, valuation and dividends in beginner-friendly language.
3. **Market Analysis Agent** — measures historical price performance, moving averages, returns and volatility.
4. **Technical Analysis Agent** — calculates RSI, MACD, EMA/SMA, Bollinger Bands and ATR from price history using Python.
5. **Risk Assessment Agent** — separates evidence-backed business/financial/market risks from unknowns and data-quality limitations.
6. **FinSight Report Agent** — combines the verified source data and specialist findings into one coherent report for a reader who is new to investing.

The optional **FinSight Chat Assistant** answers follow-up questions and explains financial concepts.

## What a FinSight report includes

- A one-minute research summary and an evidence-based research stance.
- Company identity and a plain-language business overview, only when supported by source data.
- Financial health: revenue, profit, EPS, assets, debt, equity and cash flow when available.
- Valuation explanation and explicit warnings when the data is insufficient.
- Historical share-price performance and a separate technical-analysis section.
- Evidence-backed risks, unknowns, a beginner glossary and a due-diligence checklist.
- Clear distinction between "not enough evidence" and "the company is fundamentally weak".

The report's research stance is educational (for example, "Worth further research", "Wait — important information is missing", or "Avoid relying on this analysis"). It is not a personalized buy/sell instruction.

## Ticker resolution and data quality

- Yahoo Finance search is used to discover exchange-qualified symbols when a user enters an unsuffixed ticker.
- Ambiguous matches require the full symbol; the app should not silently choose a different company.
- The app never infers exchange, country, currency or company activity from a ticker suffix.
- Company identity, security type, exchange and currency are surfaced only when returned by the connected source.
- Missing statement fields remain unavailable; they are never filled with zero or AI guesses.
- Statement periods and quote dates are distinguished. Values from different periods must not be compared as if they were contemporaneous.
- Yahoo Finance coverage varies by exchange and listing. FinSight cannot guarantee coverage of every global market.

## Python OOP concepts

- **Abstraction:** `BaseAgent` defines the common abstract `execute()` interface.
- **Inheritance:** each specialist agent inherits from `BaseAgent`.
- **Polymorphism:** each agent implements its own `execute()` behaviour.
- **Encapsulation:** `GroqService` encapsulates the API client.
- **Composition:** `Orchestrator` coordinates specialist agent objects.
- **Separation of concerns:** Python calculates numerical indicators; AI explains the results in plain language.

## How the Python OOP design works

- **Class and object:** each agent is a class; the orchestrator creates and uses agent objects.
- **Abstraction:** `BaseAgent` is an abstract parent class. It requires every agent to implement `execute()`.
- **Inheritance:** the six agents inherit common behaviour from `BaseAgent`.
- **Polymorphism:** each agent has its own `execute()` method for its own task.
- **Encapsulation:** `GroqService` keeps API communication in one place, so agents do not repeat API code.
- **Composition:** `Orchestrator` contains the agent objects and runs them in order.

### Simple project flow

1. The user enters a ticker in Streamlit.
2. Company Research collects available company and price data.
3. Fundamental, Market and Technical agents study separate parts of the data.
4. Risk Assessment explains possible risks and missing information.
5. Report Agent combines the findings into one simple report.
6. Streamlit displays the report and offers a PDF download.

Each class has one clear responsibility. The workflow is managed by our own Python classes, without a large agent framework.

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your Groq API key and a supported model ID to `.env`:

```env
GROQ_API_KEY=your_gemini_api_key
GROQ_MODEL=openai/gpt-oss-120b
GROQ_TIMEOUT_SECONDS=45
GROQ_MAX_RETRIES=2
```

Run from the repository root:

```powershell
python -m streamlit run frontend/app.py
```

## AI provider and capacity

FinSight uses Groq's GPT-OSS 120B model through one shared service. All agents share the same configured client and model. The SDK uses bounded retries and a request timeout; temporary provider failures are surfaced as component warnings where possible.

Set the model and retry behaviour with GROQ_MODEL, GROQ_TIMEOUT_SECONDS and GROQ_MAX_RETRIES. Keep GROQ_API_KEY in your local .env file or deployment secret manager. Never commit .env or paste API keys into issues, source files or screenshots. Multiple API keys in one Groq organization do not multiply organization-level rate limits; use provider-supported plan capacity for higher throughput.

## Limitations and responsible use

- Yahoo Finance is a third-party data source. Market data can be delayed, incomplete or incorrect.
- Some markets and instruments have limited or no coverage; a valid exchange ticker may not have usable history or financial statements.
- Financial statement availability, period and accounting labels vary by issuer.
- Technical indicators are historical calculations, can produce false signals and do not predict future returns.
- FinSight is an educational prototype, not personalized financial advice or a professional investment service. Verify important facts against official exchange disclosures and company filings. Investing involves risk, including loss of principal.

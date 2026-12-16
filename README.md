# AI FinTech — Multi-Agent Investment Intelligence System

An intermediate-level university project demonstrating Python OOP, a Streamlit dashboard, a conversational assistant, market-data retrieval and five specialist investment-analysis agents.

## What the application does

1. **Analyse a stock:** enter a ticker, select a holding period and risk comfort, and run the five-agent research workflow.
2. **Review the evidence:** inspect company identity, market data, available financial-statement figures, historical indicators and risk commentary.
3. **Download a report:** export a structured Markdown report or a formatted PDF.
4. **Ask follow-up questions:** use the chat assistant to understand the findings in plain language.

## Agent workflow

1. **Company Research Agent** — resolves a Yahoo Finance ticker, collects company metadata, available financial statements and daily price history.
2. **Fundamental Analysis Agent** — explains available revenue, profit, assets, debt, equity, cash-flow, valuation and dividend figures.
3. **Market Analysis Agent** — calculates moving averages, RSI, historical return and volatility in Python.
4. **Risk Assessment Agent** — distinguishes evidence-backed risks from unknowns and data limitations.
5. **Final Investment Report Agent** — produces one structured report based on source data and the specialist findings.

The optional **Chat Assistant Agent** supports general investing education and questions about a completed analysis.

## Ticker resolution and data quality

- The application uses Yahoo Finance search results to discover exchange-qualified symbols when the user enters an unsuffixed ticker.
- If a ticker matches multiple exchange-qualified listings, the app asks the user to provide the full symbol instead of silently choosing one.
- An explicitly entered suffix is respected as the user's intended Yahoo Finance symbol.
- The app does not infer a company's exchange, country, currency or business activity from a ticker suffix.
- Company name, exchange and currency are shown only when returned by the data source. Missing identity information triggers a warning.
- Available income statement, balance sheet and cash-flow fields are collected where Yahoo Finance exposes them. Missing fields remain unavailable; they are never replaced with zero.
- The report labels unavailable facts and does not allow AI agents to invent company descriptions, financial figures, events or price targets.

## OOP concepts

- **Abstraction:** `BaseAgent` defines the common abstract `execute()` method.
- **Inheritance:** each specialist agent inherits from `BaseAgent`.
- **Polymorphism:** each agent implements its own `execute()` behaviour.
- **Encapsulation:** `GroqService` keeps the API client private.
- **Composition:** `Orchestrator` owns and coordinates the agent objects.
- **Dependency injection:** one shared Groq service is passed into the agents.

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your Groq API key and a supported chat model ID to `.env`:

```env
GROQ_API_KEY=your_real_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Run from the project root:

```powershell
python -m streamlit run frontend/app.py
```

Optional command-line analysis:

```powershell
python main.py
```

## Data-source limitations

- Yahoo Finance is a third-party source. Data may be delayed, incomplete, unavailable or incorrect.
- Coverage differs by exchange and listing. A valid exchange ticker may not have usable Yahoo Finance history or fundamentals.
- Some financial statement fields and ratios are not available for every company or market.
- Financial statement reporting periods can differ; check the company's official filings before comparing values.
- A ticker alone can be ambiguous across exchanges. Include the Yahoo Finance suffix when the app reports multiple matches.
- The application is an educational research prototype, not a professional investment service, personalized financial advice or a trading system. It cannot know a user's full financial circumstances or guarantee returns.

## Groq request-size limits

The agents use bounded completion-token budgets. If Groq returns HTTP 413 or a tokens-per-minute error, wait for the quota window to reset and retry. Do not increase output-token limits unless your Groq account has sufficient capacity.

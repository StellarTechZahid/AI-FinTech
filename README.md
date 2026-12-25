# FinSight — Multi-Agent Investment Research System

FinSight is a Python OOP and Streamlit research prototype combining market data, deterministic financial calculations and specialist AI agents. It explains listed companies while keeping missing data and source limitations visible.

## Specialist agents
1. **Company Research** — resolves Yahoo Finance symbols and collects available company facts, statements and prices.
2. **Fundamental Analysis** — explains profitability, revenue, debt, cash flow, valuation and dividends.
3. **Market Analysis** — measures historical performance, returns, moving averages and volatility.
4. **Technical Analysis** — calculates RSI, MACD, EMA/SMA, Bollinger Bands and ATR in Python.
5. **Risk Assessment** — separates evidence-backed risks from information that could not be verified.
6. **FinSight Report** — consolidates findings into a readable report.

The optional **FinSight Chat Assistant** answers follow-up questions. The workflow uses custom Python classes rather than a heavyweight agent framework.

## Multi-provider AI architecture
FinSight now supports a configurable text-provider fallback chain:
- **Groq / GPT-OSS 120B** — primary text reasoning provider by default.
- **Gemini** — optional secondary text provider if Groq is unavailable or a request fails.

Set **AI_PROVIDER_ORDER=groq,gemini** to use Groq first and Gemini as fallback. Reverse the order to prioritize Gemini. Each request is handled by the first provider that succeeds. Provider context windows and token quotas are not combined or added together. The router records provider failures without exposing API keys.

This routing layer currently handles compatible text-generation tasks. Multimodal document/image analysis and web-source collection are separate capabilities and should use dedicated services rather than being forced through the text-only agent interface.

## Data quality
- Yahoo Finance search discovers exchange-qualified symbols; ambiguous symbols require the full listing.
- Company identity, exchange, country, currency and security type are surfaced only when returned by the source.
- Missing statement fields remain unavailable; they are never filled with zero or AI guesses.
- Statement periods and quote dates are distinguished.
- Historical indicators describe past prices and are not forecasts.
- Yahoo Finance coverage varies by exchange and instrument.

## Financial calculations
Python should remain responsible for numeric calculations (ratios, returns, volatility and technical indicators). AI should explain calculated values, not invent or silently recalculate them. Future DCF and comparable-company valuation must expose assumptions, source dates, currency, diluted share count and sensitivity ranges.

## Setup (Windows PowerShell)
```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your own provider keys to the local .env file:
```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
AI_PROVIDER_ORDER=groq,gemini
```

Run:
```powershell
python -m streamlit run frontend/app.py
```

## Security
Keep .env local and use deployment secret settings in hosted environments. Never commit API keys, paste them into issues, or include them in screenshots. If a key has ever been committed, revoke/rotate it even if the commit was later removed.

## Validation
```powershell
python -m compileall -q agents core frontend reports services
python -m unittest discover -s tests -v
```

## Limitations
FinSight is an educational research prototype, not a licensed investment service or personalized financial advice. Market data can be delayed, incomplete or incorrect. Verify important facts against official company and exchange disclosures. Investing involves risk, including loss of principal.

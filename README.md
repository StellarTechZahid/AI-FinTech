# FinSight — Multi-Agent Investment Research System

FinSight is a Python OOP and Streamlit equity-research prototype combining market data, deterministic calculations, source-backed web research and specialist AI agents. It separates source facts, Python calculations, AI interpretation and unavailable evidence.

## Specialist workflow
1. **Company Research** — resolves the requested listing and collects company facts, reported statements and historical prices.
2. **Web Research (Olostep)** — searches for company filings, investor-relations material, exchange disclosures and industry context; stores source URLs and scraped evidence excerpts.
3. **Gemini Document Analysis** — optionally reads uploaded annual/quarterly report PDFs and scanned statement images, extracting line items with page references.
4. **Fundamental Analysis** — explains profitability, revenue, debt, cash flow, valuation and missing statement data.
5. **Market Analysis** — measures historical performance, returns, moving averages and volatility.
6. **Technical Analysis** — calculates RSI, MACD, EMA/SMA, Bollinger Bands and ATR in Python.
7. **Risk Assessment** — separates evidence-backed risks from items that cannot be assessed.
8. **FinSight Report** — produces a detailed, 15-section research document with a source register, limitations and qualitative scenarios.

The optional FinSight Chat Assistant answers follow-up questions. The workflow uses custom Python classes rather than LangChain, CrewAI, LangGraph or AutoGen.

## Python OOP backend design (teacher walkthrough)

The backend uses object-oriented programming to separate responsibilities and make the workflow testable:

| OOP concept | Where it is demonstrated | How to explain it |
|---|---|---|
| Class and object | `Orchestrator`, `BaseAgent`, specialist agents and service classes` | A class defines behaviour; the application creates objects from those classes. |
| Encapsulation | `BaseAgent._ai_service`, `AIProviderRouter._instances`, `GeminiService` and provider services` | Internal state and API details stay inside an object and are accessed through methods. |
| Abstraction | `BaseAgent(ABC)` and its abstract `execute()` method` | The parent class defines the required interface without prescribing every agent's implementation. |
| Inheritance | `ResearchAgent`, `FundamentalAgent`, `MarketAgent`, `TechnicalAnalysisAgent`, `RiskAgent`, `ReportAgent` and `ChatAgent` inherit `BaseAgent` | Specialist agents reuse shared behaviour rather than duplicating it. |
| Polymorphism | Each specialist class implements its own `execute()` | The orchestrator calls the same method name while each agent performs its own specialised task. |
| Composition | `Orchestrator` contains agent, AI, research, document and metrics-calculator objects | A larger workflow is assembled from smaller collaborating objects. |
| Dependency injection | `Orchestrator.__init__` accepts replaceable AI, web-research and document services | Tests can supply mock objects without changing the orchestrator's logic. |

The deterministic statement calculations are exposed through `FinancialMetricsCalculator` and PDF export through `PDFReportGenerator`. Small pure helper functions remain functions where a stateful object would add no value; OOP does not require turning every line of Python into a class. Comments in the backend identify the relevant OOP concepts beside their implementations.

## AI provider architecture
- **Groq / GPT-OSS 120B** — primary text reasoning provider by default.
- **Gemini** — fallback text provider when Groq fails.
- **Olostep** — web search and page extraction; it is a research/data source, not another LLM.
- **Gemini multimodal document analysis** — optional extraction from user-uploaded PDFs and statement images. Files are uploaded to the Gemini API for processing; FinSight requests deletion after extraction.

Set `AI_PROVIDER_ORDER=groq,gemini` to use Groq first. Each request is handled by the first provider that succeeds. Provider context windows and token quotas are not combined. API keys from separate accounts must not be used to bypass provider limits or terms.

## Detailed report design
The report includes executive summary; company and industry overview; financial performance; balance sheet; cash flow; profitability; valuation; market performance; technical analysis; risk; competitive position; growth outlook; bull/base/bear framework; investment thesis; methodology, limitations and source register. It does not invent a DCF, fair value, forecasts or multi-year trends when required inputs are missing.

## Data quality and research rules
- Yahoo Finance search discovers exchange-qualified symbols; ambiguous symbols require the full listing.
- Company identity, exchange, country, currency and security type are surfaced only when returned by the source.
- Missing statement fields remain unavailable; they are never filled with zero or AI guesses.
- Statement periods and quote dates are distinguished.
- Historical indicators describe past prices and are not forecasts.
- Olostep search results are treated as untrusted evidence. Prefer official company, exchange and regulator sources; cite source URLs and disclose source/date limitations.
- Yahoo Finance coverage varies by exchange and instrument. For PSX listings, verify key figures against PSX disclosures and issuer annual/quarterly reports.

## Financial calculations
Python remains responsible for numeric calculations. AI explains supplied values; it must not silently recalculate or invent them. DCF and peer valuation require defensible cash-flow forecasts, WACC inputs, terminal assumptions, net debt, diluted shares and comparable-company data. If these are missing, the report states that intrinsic value was not calculated.

## Setup (Windows PowerShell)
```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your own keys to the local `.env` file:
```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
AI_PROVIDER_ORDER=groq,gemini
OLOSTEP_API_KEY=your_olostep_api_key
OLOSTEP_ENABLED=true
GEMINI_DOCUMENT_MODEL=gemini-2.5-flash
```

Run:
```powershell
python -m streamlit run frontend/app.py
```

## Validation
```powershell
python -m compileall -q agents core frontend reports services
python -m unittest discover -s tests -v
```

## Security and limitations
Keep `.env` local and use deployment secrets in hosted environments. Never commit API keys. If a key has ever been committed, revoke/rotate it. FinSight is an educational research prototype, not a licensed investment service or personalized financial advice. Market data can be delayed, incomplete or incorrect. Verify important facts against official company and exchange disclosures. Investing involves risk, including loss of principal.

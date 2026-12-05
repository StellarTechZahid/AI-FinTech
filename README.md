# AI FinTech — Multi-Agent Investment Intelligence System

An intermediate-level university project demonstrating Python OOP, a Streamlit interface, a conversational assistant, and five clearly separated investment-analysis agents.

## Two ways to use the application

1. **Analyse a stock:** enter a ticker, choose an investment time horizon and choose how comfortable you are with price ups and downs. The agents run in sequence and produce a detailed plain-English report with a downloadable PDF.
2. **Just chat:** leave the ticker blank and use the chat box. You can ask general questions about investing without running a stock analysis. After an analysis, ask follow-up questions about its findings.

## Agent workflow

1. **Company Research Agent** — finds the company, gathers available company facts and price history. It tries PSX Yahoo suffix variants such as `.KA` when a plain PSX symbol is entered.
2. **Fundamental Analysis Agent** — explains the available business and financial figures.
3. **Market Analysis Agent** — calculates moving averages, RSI, historical return and volatility in Python, then explains them.
4. **Risk Assessment Agent** — examines potential risks and missing evidence.
5. **Final Investment Report Agent** — separately combines the findings into a detailed beginner-friendly report.

An optional **Chat Assistant Agent** supports conversation before or after a stock analysis; it is not a substitute for the five-agent analysis chain.

## OOP concepts

- Abstraction: `BaseAgent` defines the common abstract `execute()` method.
- Inheritance: every agent inherits from `BaseAgent`.
- Polymorphism: each agent implements its own `execute()` behaviour.
- Encapsulation: `GroqService` keeps its API client private.
- Composition: `Orchestrator` owns and coordinates agent objects.
- Dependency injection: a shared Groq service is passed into each agent.

## Setup (Windows PowerShell)

```powershell
python -m venv venv
venv\\Scripts\\Activate.ps1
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

## Important limitations

- Yahoo Finance data can be delayed, incomplete, unavailable or incorrect. It is not an official exchange feed.
- Some PSX symbols may not be covered by Yahoo Finance. The app tries common symbol formats but cannot guarantee coverage.
- Financial figures vary by sector. Some bank-specific measures may not be available from the free data source.
- Missing data is not zero. The report should lower its confidence when important facts are absent.
- This is an educational research prototype, not personalized financial advice or a trading system. It cannot know the user's full financial circumstances or guarantee returns.

### Windows PowerShell note

If PowerShell says `streamlit` is not recognized even though it is installed in your virtual environment, run it through Python:

```powershell
python -m streamlit run frontend/app.py
```

### Groq request-size limits

The app uses bounded completion-token budgets for each agent (with a larger budget for the final report) to reduce the chance of exceeding the Groq on-demand token-per-minute limit. If Groq still returns HTTP 413 or a tokens-per-minute error, wait for the quota window to reset and try again. Do not increase the output-token limit unless your Groq account has sufficient capacity.

from agents.base_agent import BaseAgent


class ReportAgent(BaseAgent):
    """Produces one concise, evidence-led report instead of repeating every agent."""

    def execute(self, task):
        prompt = f"""
Create a polished, decision-useful investment research report in Markdown.
Audience: a university student who is learning investing. Use simple language,
short paragraphs, clear headings and compact bullet lists. Avoid repetition.

NON-NEGOTIABLE DATA RULES
- Treat SOURCE DATA as the only authority for numeric facts.
- Never invent company identity, business activity, exchange, currency, prices,
  financial ratios, news, targets, forecasts or dates.
- Never infer an exchange or country from a ticker suffix.
- If a value is absent, write "Not available from the connected data source".
- Do not mix currencies or compare values from different reporting periods.
- Distinguish reported financial-statement figures from Yahoo quote statistics.
- Mention the source and as-of date beside the data.
- The specialist summaries are commentary, not additional verified data.
- If company name or exchange is unverified, prominently warn the reader.
- Never tell the user to buy or sell.

Use these sections, in this order:
# Investment Research: [verified company name or ticker]
## 1. Executive snapshot
Give company name (or explicitly unverified), ticker, exchange (or unavailable),
currency (or unavailable), latest price, price date, source and identity warning.
## 2. What the company does
Only describe what the supplied evidence supports. Otherwise say it could not be verified.
## 3. Financial health
Use a compact table with available revenue, gross profit, operating income, net income,
EPS, assets, debt, equity, operating cash flow, P/E, dividend yield and margins.
For each, show value, reporting period/source if known, and one-line meaning.
Do not invent a period if not supplied. Explain important missing items.
## 4. Share-price performance
Summarize latest close, SMA20, SMA50, RSI, period return and volatility.
Explain these are historical indicators, not forecasts.
## 5. Key risks and data limitations
Separate observed risks from unknowns. Flag missing fundamentals and source limitations.
## 6. Specialist findings
Summarize the company, fundamental, market and risk agents in at most 2 bullets each.
Do not repeat tables or numbers already explained.
## 7. Overall research assessment
Choose exactly one: Favourable for further research / Wait and gather more information /
Unfavourable on current evidence / Not enough reliable information.
Give a confidence level (Low, Medium or High) and explain why. This is a research
assessment, not a personalized suitability judgement or a buy/sell instruction.
## 8. Before making an investment decision
Give a short checklist of primary filings, latest results, valuation, dividend history,
liquidity, currency and risk checks.
## 9. Bottom line
Exactly 3 concise sentences.

USER SETTINGS
Ticker: {task['ticker']}
Holding period: {task.get('horizon', 'Not provided')}
Risk comfort: {task.get('risk_profile', 'Not provided')}

SOURCE DATA (missing fields are not zero):
{task.get('financial_data', {})}
{task.get('market_metrics', {})}

COMPANY RESEARCH COMMENTARY:
{task.get('research_summary', '')}

FUNDAMENTAL COMMENTARY:
{task.get('fundamental_analysis', '')}

MARKET COMMENTARY:
{task.get('market_analysis', '')}

RISK COMMENTARY:
{task.get('risk_analysis', '')}

End with a brief educational disclaimer: not financial advice, data may be delayed or
incomplete, verify against official filings, and investment losses are possible.
"""
        report = self.ask_ai(
            "You are a disciplined equity research editor. Accuracy and traceability "
            "matter more than sounding confident. Never fill data gaps with guesses.",
            prompt,
            max_completion_tokens=2500,
        )
        return {"report": report}

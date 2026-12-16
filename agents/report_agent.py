from agents.base_agent import BaseAgent


class ReportAgent(BaseAgent):
    """Combines the agents' findings into one simple report."""

    def execute(self, task):
        prompt = f"""
Write a clear stock research report for someone who is new to investing.
Use simple English, short paragraphs and bullet points. Keep it useful, not long.
Do not repeat the same point. Do not create large tables.

Follow these sections in this exact order:

# FinSight Stock Report
Show the ticker, verified company name, exchange, currency and price-data date.
If any detail is missing, write "Not available".

## 1. The simple answer
Start with one research result:
- Worth learning more about
- Wait — important information is missing
- Do not rely on this report yet

Explain the result in 3 to 5 simple sentences. This is a research view, not a personal buy or sell instruction.

## 2. What does this company do?
Explain the business in everyday language, only if the supplied facts support it.
If the business is not verified, say so.

## 3. How is the company doing financially?
Explain the available revenue, profit, debt, cash flow, EPS and valuation figures.
For each important figure, say what it means in one simple sentence.
Mention the reporting period and currency when available.
Clearly list the most important missing figures. Never treat missing data as zero.

## 4. How has the share price behaved?
Explain the historical price return, moving averages and volatility in plain language.
Say the dates covered. Past performance is not a prediction.

## 5. Technical analysis
Explain only the available RSI, MACD, moving averages, Bollinger Bands and ATR results.
Briefly explain what each means. Indicators describe past price behaviour; they do not predict prices or decide whether a company is good.

## 6. Main risks and missing information
List the most important risks supported by the data.
Separate confirmed concerns from things that could not be checked.
Do not invent company events or risks.

## 7. What each agent contributed
Give one short bullet for each:
- Company Research
- Fundamental Analysis
- Market Analysis
- Technical Analysis
- Risk Assessment
- Report Agent

## 8. Final takeaway
In 3 short sentences, explain what the data tells us, what is still unknown, and repeat the research result.

Rules:
- Use only the source data and findings supplied below.
- Never invent a company name, business, exchange, country, currency, number, date, news, forecast or price target.
- Never guess a ticker's exchange from its suffix.
- If the source data is incomplete or identity is uncertain, make that clear near the beginning.
- Do not call a share cheap or expensive without enough evidence and comparison.
- Do not give a personal buy, sell or hold instruction.
- Explain financial words simply the first time they appear.
- Keep the complete report concise and readable.

Ticker: {task['ticker']}
Security warning: {task.get('financial_data', {}).get('security_type_warning') or 'None returned'}
Financial data: {task.get('financial_data', {})}
Market measures: {task.get('market_metrics', {})}
Technical measures: {task.get('technical_metrics', {})}
Company research: {task.get('research_summary', '')}
Fundamental findings: {task.get('fundamental_analysis', '')}
Market findings: {task.get('market_analysis', '')}
Technical findings: {task.get('technical_analysis', '')}
Risk findings: {task.get('risk_analysis', '')}

End with this short note:
"FinSight is an educational project, not personal financial advice. Market data can be delayed or incomplete. Check official company and exchange information before making financial decisions. Investing involves risk."
"""
        report = self.ask_ai(
            "You are FinSight's report writer. Explain the evidence clearly to a beginner. "
            "Be brief, accurate and honest about missing information.",
            prompt,
            max_completion_tokens=3000,
        )
        return {"report": report}

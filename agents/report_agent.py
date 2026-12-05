from agents.base_agent import BaseAgent


class ReportAgent(BaseAgent):
    """Final, separate agent that turns all specialist work into a plain-English report."""

    def execute(self, task):
        prompt = f"""
Write a VERY DETAILED, beginner-friendly investment research report. Imagine the reader
has little or no knowledge of investing. Use short sentences, everyday words, clear
headings, examples where useful, and explain every technical term the first time it
appears. Avoid unexplained jargon, acronyms, dense paragraphs, and unsupported claims.
Do not fabricate facts, figures, news, valuation targets, or forecasts. If data is missing,
say exactly that and explain why it matters.

Include these sections in this exact order:
1. Simple answer first: what company is this and what is the overall research view?
2. The company in everyday language: what it does and how it may make money (only if supported).
3. What the numbers tell us: explain each available important number and why an ordinary investor should care.
4. Is the share price expensive or reasonable? Explain available valuation measures and what cannot be concluded.
5. Is the business financially healthy? Explain profitability, growth, cash generation, debt and sector-specific measures.
6. What the share price has been doing: explain trend, SMA20, SMA50, RSI, return and volatility in simple terms. Past performance is not a promise.
7. Risk review: business, financial, market, valuation, data-quality and horizon-related risks.
8. How well does this match the user's selected risk comfort and time horizon? Explain trade-offs; do not assume suitability.
9. Final research decision with ONE label: Favourable for further research / Wait and gather more information / Unfavourable on current evidence / Not enough reliable information.
10. Why this is the conclusion: strongest positive points, strongest negative points, and missing facts.
11. What an investor should check before making a decision: practical checklist.
12. What could improve the view and what could make it worse: measurable evidence to monitor, not invented price targets.
13. Beginner's glossary: define every technical term used in this report.
14. Bottom line in five simple sentences.

The final decision is a research assessment, not a command to buy or sell. Be decisive
about what the evidence supports, but use "Not enough reliable information" when key data
is missing. Confidence must be Low, Medium or High with a reason. Do not present an AI
opinion as a professional guarantee. Mention data date and source. Explain that the user
can lose money and that personal financial circumstances are not known.

USER INPUT
Ticker: {task['ticker']}
Investment horizon: {task.get('horizon', 'Not provided')}
Risk comfort: {task.get('risk_profile', 'Not provided')}

SOURCE DATA (do not treat missing fields as zero):
{task.get('financial_data', {})}
{task.get('market_metrics', {})}

RESEARCH AGENT:
{task.get('research_summary', '')}

FUNDAMENTAL AGENT:
{task.get('fundamental_analysis', '')}

MARKET AGENT:
{task.get('market_analysis', '')}

RISK AGENT:
{task.get('risk_analysis', '')}
"""
        report = self.ask_ai(
            "You are the final lead analyst and report writer. Your highest priority is clarity, completeness, evidence, and beginner-friendly explanations. Never invent data.",
            prompt,
            max_completion_tokens=2000,
        )
        return {"report": report}

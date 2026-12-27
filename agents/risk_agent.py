from agents.base_agent import BaseAgent


class RiskAgent(BaseAgent):
    """Explains evidence-backed investment risks in accessible language.

    OOP: this subclass inherits BaseAgent's shared behaviour and implements
    its own execute() method, demonstrating POLYMORPHISM.
    """

    def execute(self, task):
        prompt = f"""
Assess the main ways an investor could lose money in this company.
Use simple language and separate:
1. Risks supported by the supplied evidence.
2. Risks that cannot be assessed because information is missing.

Consider business/industry, financial, market, valuation, liquidity, currency,
regulatory and data-quality risks only when relevant evidence exists. For each
important risk explain what it means, why it matters, evidence available and
what remains unknown.

Use the supplied RSI correctly: above 70 is commonly considered overbought,
below 30 oversold; a value between 30 and 70 is not automatically overbought.
Do not describe volatility as "higher than the market" unless a market benchmark
is included in the supplied data. Do not infer country, exchange, business activity,
regulatory exposure or currency from a ticker suffix.

Choose an overall research risk label: Low, Moderate, High, or Not enough information.
Explain the label and confidence. Discuss the trade-off with the user's selected
risk comfort and holding period, but do not claim the stock is suitable for them.
Never invent events, losses, forecasts, or buy/sell instructions.

Company data: {task['financial_data']}
Uploaded-report metrics and extraction limitations: {task.get('document_metrics', {})}
Market indicators: {task['market_metrics']}
Technical indicators: {task.get('technical_metrics', {})}
User risk comfort: {task['risk_profile']}
Holding period: {task['horizon']}
"""
        analysis = self.ask_ai(
            "You are a careful risk analyst. Be balanced, evidence-led, precise about "
            "technical thresholds and transparent about uncertainty. Do not overstate risk.",
            prompt,
            max_completion_tokens=800,
        )
        return {"analysis": analysis}

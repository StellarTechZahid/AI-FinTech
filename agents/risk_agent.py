from agents.base_agent import BaseAgent


class RiskAgent(BaseAgent):
    """Explains possible investment risks in accessible language."""

    def execute(self, task):
        prompt = f"""
Explain the main ways an investor could lose money in this company, using simple
language for a beginner. Consider business and industry risks, financial weakness,
price swings, valuation uncertainty, market conditions, currency/regulatory exposure
only when supported, and missing or unreliable data. For each risk explain: what it
means, why it matters, evidence available, and what remains unknown.

Give an overall risk label: Low, Moderate, High, or Not enough information.
Explain that the label is a research estimate, not a guarantee. Discuss whether the
risks appear aligned with the user's stated comfort level and holding period, without
assuming the investment is suitable for them. Do not invent events or give a personal
buy/sell instruction.

Company data: {task['financial_data']}
Market indicators: {task['market_metrics']}
User risk comfort: {task['risk_profile']}
Holding period: {task['horizon']}
"""
        analysis = self.ask_ai(
            "You are a careful risk analyst who explains risks to ordinary people. Be balanced, evidence-led and clear about uncertainty.",
            prompt,
        )
        return {"analysis": analysis}

from agents.base_agent import BaseAgent


class FundamentalAgent(BaseAgent):
    """Explains company financial information in beginner-friendly language.

    OOP: this subclass inherits the common BaseAgent interface and overrides
    execute() with its own fundamental-analysis behaviour (POLYMORPHISM).
    """

    def execute(self, task):
        prompt = f"""
Explain the company's financial health in very simple everyday language for a reader
who may be new to investing. Define each finance term before using it. Discuss only
figures actually supplied. Explain what each number may mean, why it matters, and
what it cannot prove by itself. Use the supplied income-statement, balance-sheet
and cash-flow reporting-period fields; never imply that figures from different
periods are directly comparable. Distinguish annual statement values from quote
statistics such as trailing P/E and dividend yield. Cover valuation, profits, growth,
cash generation, financial obligations and dividends when relevant data exists.
Clearly list important missing information and why it matters. Do not invent data
or call a company cheap/expensive based on one number.

If the company is a bank, use banking measures when available: return on equity,
price-to-book, net interest/financing margin, deposit mix, non-performing loans or
financing, coverage, capital strength and cost-to-income. Explain these simply.
Do not apply an industrial company's debt-to-equity interpretation blindly to a bank.
If these bank-specific figures are missing, say so clearly.

Company data from market-data provider: {task['financial_data']}
Uploaded-report line items and Python-calculated ratios (keep periods/currencies separate; flag extraction caveats): {task.get('document_metrics', {})}
User's holding period: {task['horizon']}
User's comfort with price ups and downs: {task['risk_profile']}
"""
        analysis = self.ask_ai(
            "You are a cautious fundamental analyst and teacher. Be accurate, beginner-friendly, transparent about missing figures, and never fabricate.",
            prompt,
            max_completion_tokens=850,
        )
        return {"analysis": analysis}

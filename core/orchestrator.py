from datetime import datetime
from services.groq_service import GroqService
from agents.research_agent import ResearchAgent
from agents.fundamental_agent import FundamentalAgent
from agents.market_agent import MarketAgent
from agents.risk_agent import RiskAgent
from agents.report_agent import ReportAgent
from agents.chat_agent import ChatAgent


class Orchestrator:
    """Composes specialist agents and controls their order of work."""

    def __init__(self, groq_service=None):
        self.groq_service = groq_service or GroqService()
        self.research_agent = ResearchAgent("Company Research Agent", self.groq_service)
        self.fundamental_agent = FundamentalAgent("Fundamental Analysis Agent", self.groq_service)
        self.market_agent = MarketAgent("Market Analysis Agent", self.groq_service)
        self.risk_agent = RiskAgent("Risk Assessment Agent", self.groq_service)
        self.report_agent = ReportAgent("Final Investment Report Agent", self.groq_service)
        self.chat_agent = ChatAgent("Optional Chat Assistant", self.groq_service)

    def analyze(self, ticker, horizon="Long term", risk_profile="Moderate", progress_callback=None):
        ticker = ticker.strip().upper()
        if not ticker:
            raise ValueError("Ticker cannot be empty.")

        def update(step, title, detail, status="running"):
            if progress_callback:
                progress_callback({"step": step, "title": title, "detail": detail, "status": status})

        update(1, "Company Research Agent", f"Looking up {ticker}, collecting company details and downloading historical prices.")
        research = self.research_agent.execute({"ticker": ticker})
        context = {"financial_data": research["financial_data"], "horizon": horizon, "risk_profile": risk_profile}

        update(2, "Fundamental Analysis Agent", "Reading the available financial figures to understand business strength, profitability and valuation.")
        fundamental = self.fundamental_agent.execute(context)

        update(3, "Market Analysis Agent", "Calculating price trend, moving averages, momentum and historical ups and downs.")
        market = self.market_agent.execute({"history": research["history"], "horizon": horizon, "risk_profile": risk_profile})

        update(4, "Risk Assessment Agent", "Checking possible business, financial, market and data-related risks.")
        risk = self.risk_agent.execute({**context, "market_metrics": market["metrics"]})

        update(5, "Final Investment Report Agent", "Comparing the other agents' findings and writing the complete plain-English report.")
        report = self.report_agent.execute({
            "ticker": research["ticker"], "financial_data": research["financial_data"],
            "market_metrics": market["metrics"], "horizon": horizon, "risk_profile": risk_profile,
            "research_summary": research["research_summary"], "fundamental_analysis": fundamental["analysis"],
            "market_analysis": market["analysis"], "risk_analysis": risk["analysis"],
        })
        update(5, "Final Investment Report Agent", "The final report is ready. All specialist findings have been combined.", "complete")
        return {
            "ticker": research["ticker"], "financial_data": research["financial_data"],
            "research_summary": research["research_summary"], "fundamental_analysis": fundamental["analysis"],
            "market_metrics": market["metrics"], "market_analysis": market["analysis"],
            "price_history": market["price_history"], "risk_analysis": risk["analysis"],
            "final_report": report["report"], "report_generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }

    def chat(self, message, chat_history=None, analysis_context=None):
        return self.chat_agent.execute({"message": message, "chat_history": chat_history or [], "analysis_context": analysis_context})["reply"]

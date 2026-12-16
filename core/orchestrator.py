from datetime import datetime

from services.groq_service import GroqService
from agents.research_agent import ResearchAgent
from agents.fundamental_agent import FundamentalAgent
from agents.market_agent import MarketAgent
from agents.technical_analysis_agent import TechnicalAnalysisAgent
from agents.risk_agent import RiskAgent
from agents.report_agent import ReportAgent
from agents.chat_agent import ChatAgent


class Orchestrator:
    """Coordinates six specialist agents and the optional chat assistant."""

    def __init__(self, groq_service=None):
        self.groq_service = groq_service or GroqService()
        self.research_agent = ResearchAgent("Company Research Agent", self.groq_service)
        self.fundamental_agent = FundamentalAgent("Fundamental Analysis Agent", self.groq_service)
        self.market_agent = MarketAgent("Market Analysis Agent", self.groq_service)
        self.technical_agent = TechnicalAnalysisAgent("Technical Analysis Agent", self.groq_service)
        self.risk_agent = RiskAgent("Risk Assessment Agent", self.groq_service)
        self.report_agent = ReportAgent("Final Report Agent", self.groq_service)
        self.chat_agent = ChatAgent("FinSight Assistant", self.groq_service)

    def analyze(self, ticker, horizon="Long term", risk_profile="Moderate", progress_callback=None):
        ticker = ticker.strip().upper()
        if not ticker:
            raise ValueError("Ticker cannot be empty.")

        def update(step, title, detail, status="running"):
            if progress_callback:
                progress_callback({"step": step, "title": title, "detail": detail, "status": status})

        update(1, "Company Research Agent", f"Verifying {ticker} and collecting company facts, financial statements and price history.")
        research = self.research_agent.execute({"ticker": ticker})
        context = {
            "ticker": research["ticker"],
            "financial_data": research["financial_data"],
            "horizon": horizon,
            "risk_profile": risk_profile,
        }

        update(2, "Fundamental Analysis Agent", "Explaining profitability, debt, cash flow, valuation and missing financial information.")
        fundamental = self.fundamental_agent.execute(context)

        update(3, "Market Analysis Agent", "Measuring historical price performance, trend, returns and volatility.")
        market = self.market_agent.execute({
            "history": research["history"], "horizon": horizon, "risk_profile": risk_profile
        })

        update(4, "Technical Analysis Agent", "Calculating RSI, MACD, moving averages, Bollinger Bands and ATR.")
        technical = self.technical_agent.execute({
            "ticker": research["ticker"], "history": research["history"]
        })

        update(5, "Risk Assessment Agent", "Combining business, financial, market and technical risks with data-quality limitations.")
        risk = self.risk_agent.execute({
            **context,
            "market_metrics": market["metrics"],
            "technical_metrics": technical["metrics"],
        })

        update(6, "FinSight Report Agent", "Turning the verified evidence and specialist findings into one beginner-friendly investment research report.")
        report = self.report_agent.execute({
            **context,
            "market_metrics": market["metrics"],
            "technical_metrics": technical["metrics"],
            "research_summary": research["research_summary"],
            "fundamental_analysis": fundamental["analysis"],
            "market_analysis": market["analysis"],
            "technical_analysis": technical["analysis"],
            "technical_interpretation": technical["interpretation"],
            "risk_analysis": risk["analysis"],
        })
        update(6, "FinSight Report Agent", "The complete FinSight report is ready.", "complete")

        return {
            "ticker": research["ticker"],
            "financial_data": research["financial_data"],
            "research_summary": research["research_summary"],
            "fundamental_analysis": fundamental["analysis"],
            "market_metrics": market["metrics"],
            "market_analysis": market["analysis"],
            "technical_metrics": technical["metrics"],
            "technical_analysis": technical["analysis"],
            "technical_interpretation": technical["interpretation"],
            "price_history": market["price_history"],
            "risk_analysis": risk["analysis"],
            "final_report": report["report"],
            "report_generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }

    def chat(self, message, chat_history=None, analysis_context=None):
        return self.chat_agent.execute({
            "message": message,
            "chat_history": chat_history or [],
            "analysis_context": analysis_context,
        })["reply"]

from datetime import datetime

from services.ai_router import AIProviderRouter
from agents.research_agent import ResearchAgent
from agents.fundamental_agent import FundamentalAgent
from agents.market_agent import MarketAgent
from agents.technical_analysis_agent import TechnicalAnalysisAgent
from agents.risk_agent import RiskAgent
from agents.report_agent import ReportAgent
from agents.chat_agent import ChatAgent


class Orchestrator:
    """Coordinates specialist agents and preserves partial results on AI failures."""

    def __init__(self, ai_service=None):
        self.ai_service = ai_service if ai_service is not None else AIProviderRouter()
        self.research_agent = ResearchAgent("Company Research Agent", self.ai_service)
        self.fundamental_agent = FundamentalAgent("Fundamental Analysis Agent", self.ai_service)
        self.market_agent = MarketAgent("Market Analysis Agent", self.ai_service)
        self.technical_agent = TechnicalAnalysisAgent("Technical Analysis Agent", self.ai_service)
        self.risk_agent = RiskAgent("Risk Assessment Agent", self.ai_service)
        self.report_agent = ReportAgent("Final Report Agent", self.ai_service)
        self.chat_agent = ChatAgent("FinSight Assistant", self.ai_service)

    def analyze(self, ticker, horizon="Long term", risk_profile="Moderate", progress_callback=None):
        ticker = ticker.strip().upper()
        if not ticker:
            raise ValueError("Ticker cannot be empty.")

        errors = []

        def update(step, title, detail, status="running"):
            if progress_callback:
                progress_callback({"step": step, "title": title, "detail": detail, "status": status})

        def run_optional(step, title, detail, operation, fallback):
            update(step, title, detail)
            try:
                result = operation()
                update(step, title, f"{title} completed.", "complete")
                return result
            except Exception as exc:
                message = f"{title} could not complete: {exc.__class__.__name__}: {exc}"
                errors.append(message)
                update(step, title, message, "error")
                return fallback

        # Data collection is foundational: without verified price history there is no
        # defensible analysis. ResearchAgent itself degrades gracefully if only its
        # optional AI-written company summary fails.
        update(1, "Company Research Agent", f"Verifying {ticker} and collecting company facts, financial statements and price history.")
        research = self.research_agent.execute({"ticker": ticker})
        context = {
            "ticker": research["ticker"],
            "financial_data": research["financial_data"],
            "horizon": horizon,
            "risk_profile": risk_profile,
        }

        fundamental = run_optional(
            2, "Fundamental Analysis Agent",
            "Explaining profitability, debt, cash flow, valuation and missing financial information.",
            lambda: self.fundamental_agent.execute(context),
            {"analysis": "Fundamental AI commentary is unavailable. Review the raw financial figures and reporting periods; missing data must not be interpreted as zero."},
        )

        market_fallback = {
            "metrics": {},
            "analysis": "AI market analysis is unavailable. Historical price data is included for independent review.",
            "price_history": research["history"][["Close"]].dropna().copy(),
        }
        market = run_optional(
            3, "Market Analysis Agent",
            "Measuring historical price performance, trend, returns and volatility.",
            lambda: self.market_agent.execute({
                "history": research["history"], "horizon": horizon, "risk_profile": risk_profile
            }),
            market_fallback,
        )

        technical = run_optional(
            4, "Technical Analysis Agent",
            "Calculating RSI, MACD, moving averages, Bollinger Bands and ATR.",
            lambda: self.technical_agent.execute({
                "ticker": research["ticker"], "history": research["history"]
            }),
            {"metrics": {}, "analysis": "Technical analysis could not be completed. Do not infer technical signals from missing indicators.", "interpretation": ["Technical indicators unavailable."]},
        )

        risk = run_optional(
            5, "Risk Assessment Agent",
            "Combining business, financial, market and technical risks with data-quality limitations.",
            lambda: self.risk_agent.execute({
                **context,
                "market_metrics": market.get("metrics", {}),
                "technical_metrics": technical.get("metrics", {}),
            }),
            {"analysis": "AI risk commentary is unavailable. Treat the investment risks as not fully assessed and independently verify company disclosures, liquidity, valuation and market conditions."},
        )

        report = run_optional(
            6, "FinSight Report Agent",
            "Turning the verified evidence and specialist findings into one beginner-friendly investment research report.",
            lambda: self.report_agent.execute({
                **context,
                "market_metrics": market.get("metrics", {}),
                "technical_metrics": technical.get("metrics", {}),
                "research_summary": research.get("research_summary", ""),
                "fundamental_analysis": fundamental["analysis"],
                "market_analysis": market["analysis"],
                "technical_analysis": technical["analysis"],
                "technical_interpretation": technical.get("interpretation", []),
                "risk_analysis": risk["analysis"],
            }),
            {"report": self._fallback_report(research, fundamental, market, technical, risk)},
        )

        if errors:
            update(6, "FinSight Report Agent", f"Report ready with {len(errors)} component warning(s). Review the limitations below.", "complete")
        else:
            update(6, "FinSight Report Agent", "The complete FinSight report is ready.", "complete")

        return {
            "ticker": research["ticker"],
            "financial_data": research["financial_data"],
            "research_summary": research.get("research_summary", "Company summary unavailable."),
            "fundamental_analysis": fundamental["analysis"],
            "market_metrics": market.get("metrics", {}),
            "market_analysis": market["analysis"],
            "technical_metrics": technical.get("metrics", {}),
            "technical_analysis": technical["analysis"],
            "technical_interpretation": technical.get("interpretation", []),
            "price_history": market.get("price_history", research["history"][["Close"]].dropna().copy()),
            "risk_analysis": risk["analysis"],
            "final_report": report["report"],
            "agent_errors": errors,
            "analysis_status": "partial" if errors else "complete",
            "report_generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }

    @staticmethod
    def _fallback_report(research, fundamental, market, technical, risk):
        data = research.get("financial_data", {})
        return (
            f"# FinSight Stock Report — {research.get('ticker', 'Unknown')}\n\n"
            "## Research status\n"
            "The automated report writer was unavailable. The sections below preserve the specialist "
            "outputs that completed. This is an incomplete educational research report, not a buy/sell instruction.\n\n"
            f"## Company and source data\n"
            f"- Company: {data.get('company_name') or 'Not verified'}\n"
            f"- Exchange: {data.get('exchange') or 'Not verified'}\n"
            f"- Currency: {data.get('currency') or 'Not available'}\n"
            f"- Historical data date: {data.get('data_as_of') or 'Not available'}\n"
            f"- Data source: {data.get('data_source') or 'Not identified'}\n\n"
            f"## Company research\n{research.get('research_summary', 'Unavailable')}\n\n"
            f"## Fundamental analysis\n{fundamental.get('analysis', 'Unavailable')}\n\n"
            f"## Market analysis\n{market.get('analysis', 'Unavailable')}\n\n"
            f"## Technical analysis\n{technical.get('analysis', 'Unavailable')}\n\n"
            f"## Risk assessment\n{risk.get('analysis', 'Unavailable')}\n\n"
            "## Important limitation\n"
            "One or more AI components did not complete. Verify all figures against official company "
            "and exchange disclosures. Historical data does not predict future returns. Investing involves risk."
        )

    def chat(self, message, chat_history=None, analysis_context=None):
        return self.chat_agent.execute({
            "message": message,
            "chat_history": chat_history or [],
            "analysis_context": analysis_context,
        })["reply"]

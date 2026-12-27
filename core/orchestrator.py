from datetime import datetime

from services.ai_router import AIProviderRouter
from services.olostep_research_service import OlostepResearchService
from services.gemini_document_service import GeminiDocumentService
from services.financial_metrics import calculate_document_metrics
from agents.research_agent import ResearchAgent
from agents.fundamental_agent import FundamentalAgent
from agents.market_agent import MarketAgent
from agents.technical_analysis_agent import TechnicalAnalysisAgent
from agents.risk_agent import RiskAgent
from agents.report_agent import ReportAgent
from agents.chat_agent import ChatAgent


class Orchestrator:
    """Coordinates specialist agents and preserves partial results on AI failures."""

    def __init__(self, ai_service=None, web_research_service=None, document_service=None):
        self.ai_service = ai_service if ai_service is not None else AIProviderRouter()
        self.web_research_service = (
            web_research_service if web_research_service is not None
            else OlostepResearchService()
        )
        self.document_service = (
            document_service if document_service is not None
            else GeminiDocumentService()
        )
        self.research_agent = ResearchAgent("Company Research Agent", self.ai_service)
        self.fundamental_agent = FundamentalAgent("Fundamental Analysis Agent", self.ai_service)
        self.market_agent = MarketAgent("Market Analysis Agent", self.ai_service)
        self.technical_agent = TechnicalAnalysisAgent("Technical Analysis Agent", self.ai_service)
        self.risk_agent = RiskAgent("Risk Assessment Agent", self.ai_service)
        self.report_agent = ReportAgent("Final Report Agent", self.ai_service)
        self.chat_agent = ChatAgent("FinSight Assistant", self.ai_service)

    def analyze(
        self, ticker, horizon="Long term", risk_profile="Moderate",
        progress_callback=None, uploaded_documents=None,
    ):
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

        update(1, "Company Research Agent", f"Verifying {ticker} and collecting company facts, financial statements and price history.")
        research = self.research_agent.execute({"ticker": ticker})
        financial_data = research["financial_data"]
        context = {
            "ticker": research["ticker"],
            "financial_data": financial_data,
            "horizon": horizon,
            "risk_profile": risk_profile,
        }

        web_research = run_optional(
            1, "Olostep Web Research",
            "Searching company filings, investor relations, exchange disclosures and industry sources.",
            lambda: self.web_research_service.search_company(
                financial_data.get("company_name") or research["ticker"],
                research["ticker"],
                financial_data.get("exchange"),
                financial_data.get("country"),
            ),
            {"enabled": False, "status": "unavailable", "sources": [], "message": "Olostep research failed."},
        )

        document_result = run_optional(
            1, "Gemini Document Analysis",
            "Reading uploaded annual reports, financial statements and scanned pages with Gemini.",
            lambda: self.document_service.analyze_documents(uploaded_documents or []),
            {"status": "unavailable", "documents": [], "message": "Gemini document analysis failed."},
        ) if uploaded_documents else {
            "status": "skipped", "documents": [], "message": "No documents uploaded."
        }

        research_sources = web_research.get("sources", [])
        document_evidence = document_result.get("documents", [])
        if uploaded_documents and document_result.get("status") in ("disabled", "unavailable", "partial"):
            errors.append("Gemini document analysis was incomplete; uploaded document evidence must be checked.")
        if web_research.get("enabled") and web_research.get("status") in ("unavailable", "partial"):
            errors.append("Olostep web research was incomplete; external source coverage is limited.")
        document_metrics = calculate_document_metrics(document_evidence)
        context["document_metrics"] = document_metrics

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
                "analysis_date": datetime.now().strftime("%Y-%m-%d"),
                "market_metrics": market.get("metrics", {}),
                "technical_metrics": technical.get("metrics", {}),
            }),
            {"analysis": "AI risk commentary is unavailable. Treat the investment risks as not fully assessed and independently verify company disclosures, liquidity, valuation and market conditions."},
        )

        report = run_optional(
            6, "FinSight Report Agent",
            "Preparing the detailed 15-section equity research report with source evidence, scenarios and limitations.",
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
                "research_sources": research_sources,
                "document_evidence": document_evidence,
                "document_metrics": document_metrics,
                "web_research_status": web_research.get("status"),
                "web_research_errors": web_research.get("errors", []),
                "document_analysis_status": document_result.get("status"),
                "document_errors": document_result.get("errors", []),
            }),
            {"report": self._fallback_report(research, fundamental, market, technical, risk, web_research, document_result)},
        )

        if report.get("missing_sections"):
            errors.append(
                "The final report is missing required section(s): "
                + ", ".join(str(number) for number in report["missing_sections"])
            )
        if report.get("generation_errors"):
            errors.extend(
                "Report generation warning: " + message
                for message in report["generation_errors"]
            )

        if errors:
            update(6, "FinSight Report Agent", f"Report ready with {len(errors)} component warning(s). Review the limitations below.", "complete")
        else:
            update(6, "FinSight Report Agent", "The detailed research report is ready.", "complete")

        return {
            "ticker": research["ticker"],
            "financial_data": financial_data,
            "research_summary": research.get("research_summary", "Company summary unavailable."),
            "research_sources": research_sources,
            "web_research_status": web_research.get("status"),
            "web_research_errors": web_research.get("errors", []),
            "document_evidence": document_evidence,
            "document_metrics": document_metrics,
            "document_analysis_status": document_result.get("status"),
            "document_errors": document_result.get("errors", []),
            "fundamental_analysis": fundamental["analysis"],
            "market_metrics": market.get("metrics", {}),
            "market_analysis": market["analysis"],
            "technical_metrics": technical.get("metrics", {}),
            "technical_analysis": technical["analysis"],
            "technical_interpretation": technical.get("interpretation", []),
            "price_history": market.get("price_history", research["history"][["Close"]].dropna().copy()),
            "risk_analysis": risk["analysis"],
            "final_report": report["report"],
            "report_provider": report.get("provider_used"),
            "report_missing_sections": report.get("missing_sections", []),
            "report_generation_errors": report.get("generation_errors", []),
            "agent_errors": errors,
            "analysis_status": "partial" if errors else "complete",
            "report_generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }

    @staticmethod
    def _fallback_report(research, fundamental, market, technical, risk, web_research, document_result):
        data = research.get("financial_data", {})
        source_lines = "\n".join(
            f"- {item.get('title', 'Source')}: {item.get('url', 'URL unavailable')}"
            for item in web_research.get("sources", [])
        ) or "No external web sources were collected."
        document_lines = "\n".join(
            f"- {item.get('file_name', 'Uploaded document')}: extraction captured."
            for item in document_result.get("documents", [])
        ) or "No uploaded documents were analysed."
        return (
            f"# FinSight Stock Report — {research.get('ticker', 'Unknown')}\n\n"
            "## Research status\n"
            "The automated report writer was unavailable. This is an incomplete educational research report.\n\n"
            f"## Company and source data\n"
            f"- Company: {data.get('company_name') or 'Not verified'}\n"
            f"- Exchange: {data.get('exchange') or 'Not verified'}\n"
            f"- Currency: {data.get('currency') or 'Not available'}\n"
            f"- Historical data date: {data.get('data_as_of') or 'Not available'}\n"
            f"- Data source: {data.get('data_source') or 'Not identified'}\n"
            f"- Olostep status: {web_research.get('status', 'unavailable')}\n"
            f"- Gemini document status: {document_result.get('status', 'unavailable')}\n\n"
            f"## Company research\n{research.get('research_summary', 'Unavailable')}\n\n"
            f"## Fundamental analysis\n{fundamental.get('analysis', 'Unavailable')}\n\n"
            f"## Market analysis\n{market.get('analysis', 'Unavailable')}\n\n"
            f"## Technical analysis\n{technical.get('analysis', 'Unavailable')}\n\n"
            f"## Risk assessment\n{risk.get('analysis', 'Unavailable')}\n\n"
            f"## Sources collected\n{source_lines}\n\n"
            f"## Uploaded documents\n{document_lines}\n\n"
            "## Important limitation\n"
            "One or more components did not complete. Verify all figures against official company and exchange disclosures. "
            "Historical data does not predict future returns. Investing involves risk."
        )

    def chat(self, message, chat_history=None, analysis_context=None):
        return self.chat_agent.execute({
            "message": message,
            "chat_history": chat_history or [],
            "analysis_context": analysis_context,
        })["reply"]

from datetime import datetime

from services.ai_router import AIProviderRouter
from services.olostep_research_service import OlostepResearchService
from services.gemini_document_service import GeminiDocumentService
from services.financial_metrics import FinancialMetricsCalculator
from agents.research_agent import ResearchAgent
from agents.fundamental_agent import FundamentalAgent
from agents.market_agent import MarketAgent
from agents.technical_analysis_agent import TechnicalAnalysisAgent
from agents.risk_agent import RiskAgent
from agents.report_agent import ReportAgent
from agents.chat_agent import ChatAgent


class Orchestrator:
    """Coordinates specialist agents and preserves partial results on AI failures.

    OOP: COMPOSITION is used because this object owns and coordinates agent and
    service objects. Constructor injection also supports POLYMORPHISM: compatible
    service objects can be substituted in tests without changing this workflow.
    """

    def __init__(self, ai_service=None, web_research_service=None, document_service=None):
        self.ai_service = ai_service if ai_service is not None else AIProviderRouter()
        self.web_research_service = (
            web_research_service if web_research_service is not None
            else OlostepResearchService()
        )
        # OOP COMPOSITION: the orchestrator owns reusable backend service objects.
        self.metrics_calculator = FinancialMetricsCalculator()
        self.document_service = (
            document_service if document_service is not None
            else GeminiDocumentService()
        )
        # COMPOSITION: the orchestrator creates specialist agent objects and injects
        # the same AI service dependency into each one.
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
        # POLYMORPHISM: specialist objects share the execute() interface, but Python
        # dispatches to each subclass implementation for its specific task.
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
        document_metrics = self.metrics_calculator.calculate_document_metrics(document_evidence)
        context["document_metrics"] = document_metrics

        # The following calls use the same execute() interface on different agent
        # classes; each class supplies its own implementation (method overriding).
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
            "Preparing the detailed 15-section equity research report with source evidence, scenarios and limitations.",
            lambda: self.report_agent.execute({
                **context,
                "analysis_date": datetime.now().strftime("%Y-%m-%d"),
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
        """Evidence-preserving structured report used only if the report agent itself crashes."""
        data = research.get("financial_data", {})
        ticker = research.get("ticker", "Unknown")
        sources = web_research.get("sources", [])
        source_lines = "\n".join(
            f"- [S{index}] {item.get('title') or 'Source'} — {item.get('url') or 'URL unavailable'}"
            for index, item in enumerate(sources, start=1)
        ) or "- No external web sources were collected."
        financial_rows = [
            ("Revenue", data.get("total_revenue"), data.get("income_statement_period")),
            ("Gross profit", data.get("gross_profit"), data.get("income_statement_period")),
            ("Operating income", data.get("operating_income"), data.get("income_statement_period")),
            ("Net income", data.get("net_income"), data.get("income_statement_period")),
            ("Basic EPS", data.get("basic_eps"), data.get("income_statement_period")),
            ("Total assets", data.get("total_assets"), data.get("balance_sheet_period")),
            ("Total debt", data.get("total_debt"), data.get("balance_sheet_period")),
            ("Shareholders' equity", data.get("stockholders_equity"), data.get("balance_sheet_period")),
            ("Operating cash flow", data.get("operating_cashflow"), data.get("cash_flow_period")),
            ("Capital expenditure", data.get("capital_expenditure"), data.get("cash_flow_period")),
        ]
        rows = ["| Metric | Reported value | Period |", "|---|---:|---|"]
        rows.extend(
            f"| {label} | {value if value is not None else 'Not available'} | {period or 'Not available'} |"
            for label, value, period in financial_rows
        )
        financial_table = "\n".join(rows)
        return (
            f"# FinSight — Equity Research Report\n\n"
            f"**{data.get('company_name') or 'Company identity not verified'}** | **{ticker}** | "
            f"**{data.get('exchange') or 'Exchange not verified'}** | **{data.get('currency') or 'Currency unavailable'}**\n\n"
            f"**Price data date:** {data.get('data_as_of') or 'Not available'}\n\n"
            "## 1. Executive Summary\n"
            "The automated report writer encountered an error. This evidence-preserving report contains the available "
            "specialist findings, but it is not a complete analyst conclusion. Research stance: **Insufficient evidence — "
            "wait for better data**. Verify the security identity, financial periods and source disclosures before relying on it.\n\n"
            "## 2. Company Overview\n"
            f"{research.get('research_summary') or 'A verified company description was not returned.'}\n\n"
            "## 3. Business Model, Industry and Competitive Context\n"
            "The business model, competitive position, industry structure and market share cannot be independently "
            "established from the available structured fields alone. Consult the issuer's official filings.\n\n"
            "## 4. Financial Performance and Historical Trends\n"
            f"{financial_table}\n\n"
            f"{fundamental.get('analysis') or 'Fundamental commentary unavailable.'}\n\n"
            "## 5. Balance Sheet and Financial Position\n"
            "Use the reported balance-sheet figures above only with their stated period. Debt maturity, restricted cash, "
            "liability composition and covenant details were not established by this fallback process.\n\n"
            "## 6. Cash Flow and Capital Allocation\n"
            "Operating cash flow and capital expenditure are shown only when supplied. Free cash flow, dividend policy, "
            "buybacks and acquisition strategy are not inferred when source inputs are missing.\n\n"
            "## 7. Profitability, Returns and Operating Efficiency\n"
            f"{fundamental.get('analysis') or 'Profitability and operating-efficiency analysis is unavailable.'}\n\n"
            "## 8. Valuation Assessment\n"
            "No intrinsic value or price target is calculated by this fallback report. Peer multiples, normalized earnings, "
            "forward estimates and a defensible discounted-cash-flow model require additional verified inputs.\n\n"
            "## 9. Market Performance and Share-Price Behaviour\n"
            f"{market.get('analysis') or 'Market commentary unavailable.'}\n\n"
            "## 10. Technical Analysis\n"
            f"{technical.get('analysis') or 'Technical indicators are unavailable; do not infer technical signals.'}\n\n"
            "## 11. Comprehensive Risk Assessment\n"
            f"{risk.get('analysis') or 'Risk commentary unavailable. Treat the risk assessment as incomplete.'}\n\n"
            "## 12. Competitive Position and Moat\n"
            "No competitive moat or market leadership claim is made without independently supported peer, customer, "
            "market-share or industry evidence.\n\n"
            "## 13. Growth Outlook and Key Catalysts\n"
            "No numerical forecast or catalyst is asserted without source-backed company guidance or documented events.\n\n"
            "## 14. Bull, Base and Bear Case Framework\n"
            "- **Bull case:** stronger results or improved cash generation could improve the outlook if confirmed by filings.\n"
            "- **Base case:** the available data supports only a cautious, incomplete assessment.\n"
            "- **Bear case:** weaker operating performance, funding pressure or valuation compression could impair returns; "
            "these are risk scenarios, not predictions.\n\n"
            "## 15. Investment Thesis, Due-Diligence Checklist and Conclusion\n"
            "Verify the exact listing, latest audited statements, cash-flow quality, debt maturities, share count, "
            "management guidance, peer valuation and official exchange disclosures. No personal buy/sell/hold instruction "
            "is provided.\n\n"
            "## Data Limitations and Methodology\n"
            f"- Market data source: {data.get('data_source') or 'Not identified'}\n"
            f"- Income statement period: {data.get('income_statement_period') or 'Not available'}\n"
            f"- Balance-sheet period: {data.get('balance_sheet_period') or 'Not available'}\n"
            f"- Cash-flow period: {data.get('cash_flow_period') or 'Not available'}\n"
            f"- Web research status: {web_research.get('status') or 'Unavailable'}\n"
            f"- Uploaded-document analysis status: {document_result.get('status') or 'Unavailable'}\n"
            "Missing values are not zero. Historical data describes only the observed period. Uploaded-document "
            "extraction, if any, requires verification against the original pages.\n\n"
            "## Sources and Evidence Register\n"
            f"{source_lines}\n\n"
            "## Important Disclaimer\n"
            "FinSight is an educational research project, not personalized financial advice. Market data may be delayed, "
            "incomplete or incorrect. Verify figures against official company and exchange disclosures. Investing involves risk."
        )

    def chat(self, message, chat_history=None, analysis_context=None):
        return self.chat_agent.execute({
            "message": message,
            "chat_history": chat_history or [],
            "analysis_context": analysis_context,
        })["reply"]

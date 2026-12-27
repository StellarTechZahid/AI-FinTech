import unittest
from unittest.mock import MagicMock

from agents.report_agent import ReportAgent


class ReportAgentTests(unittest.TestCase):
    def test_generates_report_with_independent_chapters(self):
        service = MagicMock()
        service.last_provider = "groq"
        agent = ReportAgent("FinSight Report Agent", service)
        responses = [
            "## 1. Executive Summary\nSummary\n## 2. Company Overview\nOverview\n## 3. Business Model\nModel",
            "## 4. Financial Performance\nFinancial analysis.",
            "## 5. Balance Sheet\nBalance-sheet analysis.",
            "## 6. Cash Flow\nCash-flow analysis.",
            "## 7. Profitability\nProfitability analysis.",
            "## 8. Valuation\nValuation analysis.",
            "## 9. Market Performance and Share-Price Behaviour\nMarket evidence.",
            "## 10. Technical Analysis\nIndicator interpretation.",
            "## 11. Comprehensive Risk Assessment\nRisk evidence.",
            "## 12. Competitive Position and Moat\nCompetitive analysis.",
            "## 13. Growth Outlook and Key Catalysts\nGrowth evidence.",
            "## 14. Bull, Base and Bear Case Framework\nScenarios.\n## 15. Investment Thesis, Due-Diligence Checklist and Conclusion\nConclusion.",
        ]
        agent.ask_ai = MagicMock(side_effect=responses)
        result = agent.execute({
            "ticker": "TEST",
            "financial_data": {"company_name": "Test Company", "currency": "USD", "data_as_of": "2026-12-24"},
            "market_metrics": {"period_price_return_percent": 12.5},
            "technical_metrics": {"rsi_14": 55.0},
            "research_sources": [{"title": "Annual report", "url": "https://example.com/report"}],
        })
        self.assertEqual(result["missing_sections"], [])
        self.assertEqual(result["generation_errors"], [])
        self.assertEqual(len(agent.ask_ai.call_args_list), 12)
        self.assertEqual(
            [call.kwargs["max_completion_tokens"] for call in agent.ask_ai.call_args_list],
            [4200, 1600, 1500, 1500, 1700, 1700, 1700, 1700, 1800, 1700, 1700, 3200],
        )
        self.assertIn("market_metrics_calculated_by_python", agent.ask_ai.call_args_list[6].args[1])
        self.assertIn("technical_metrics_calculated_by_python", agent.ask_ai.call_args_list[7].args[1])

    def test_failed_chapter_uses_evidence_fallback_instead_of_empty_heading(self):
        agent = ReportAgent("FinSight Report Agent", MagicMock())
        agent.ask_ai = MagicMock(side_effect=[
            "## 1. Executive Summary\nSummary\n## 2. Company Overview\nOverview\n## 3. Business Model\nModel",
            "## 4. Financial Performance\nFinancials.",
            "## 5. Balance Sheet\nBalance.",
            "## 6. Cash Flow\nCash.",
            "## 7. Profitability\nMargins.",
            "## 8. Valuation\nValuation.",
            RuntimeError("market request failed"),
            "## 10. Technical Analysis\nIndicators.",
            "## 11. Comprehensive Risk Assessment\nRisk.",
            "## 12. Competitive Position and Moat\nMoat.",
            "## 13. Growth Outlook and Key Catalysts\nGrowth.",
            "## 14. Scenarios\nCases.\n## 15. Conclusion\nConclusion.",
        ])
        result = agent.execute({
            "ticker": "TEST",
            "financial_data": {"revenue_growth": 0.12},
            "market_metrics": {"period_price_return_percent": 14.2, "observations": 250},
        })
        self.assertTrue(result["generation_errors"])
        self.assertIn("Historical market evidence", result["report"])
        self.assertIn("14.2", result["report"])
        self.assertEqual(result["missing_sections"], [])

    def test_empty_section_body_is_marked_missing(self):
        report = "## 9. Market Performance and Share-Price Behaviour\n\n## 10. Technical Analysis\nSome content."
        self.assertIn(9, ReportAgent._missing_sections(report))


    def test_all_provider_failures_still_produce_all_fifteen_evidence_chapters(self):
        agent = ReportAgent("FinSight Report Agent", MagicMock())
        agent.ask_ai = MagicMock(side_effect=RuntimeError("All configured AI providers failed"))
        result = agent.execute({
            "ticker": "TEST",
            "financial_data": {
                "company_name": "Test Company", "exchange": "Test Exchange", "currency": "USD",
                "sector": "Technology", "industry": "Software", "total_revenue": 1250000,
                "income_statement_period": "FY2026", "total_assets": 900000,
                "balance_sheet_period": "FY2026", "operating_cashflow": 180000,
                "cash_flow_period": "FY2026", "data_as_of": "2026-12-24",
            },
            "research_summary": "Test company research evidence.",
            "fundamental_analysis": "Fundamental agent evidence.",
            "market_analysis": "Market agent evidence.",
            "technical_analysis": "Technical agent evidence.",
            "risk_analysis": "Risk agent evidence.",
            "market_metrics": {"latest_close": 125.5, "observations": 250},
            "technical_metrics": {"rsi_14": 54.2},
        })
        self.assertEqual(result["missing_sections"], [])
        self.assertEqual(len(result["generation_errors"]), 12)
        for number in range(1, 16):
            self.assertTrue(ReportAgent._section_has_content(result["report"], number), number)
        self.assertNotIn("could not complete this section", result["report"].lower())


if __name__ == "__main__":
    unittest.main()

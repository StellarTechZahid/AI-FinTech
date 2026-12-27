import unittest
from unittest.mock import MagicMock

from agents.report_agent import ReportAgent


class ReportAgentTests(unittest.TestCase):
    def test_generates_detailed_report_in_bounded_section_batches(self):
        service = MagicMock()
        service.last_provider = "groq"
        agent = ReportAgent("FinSight Report Agent", service)
        responses = [
            "\n".join(f"## {n}. Section {n}" for n in range(1, 4)),
            "\n".join(f"## {n}. Section {n}" for n in range(4, 9)),
            "\n".join(f"## {n}. Section {n}" for n in range(9, 14)),
            "\n".join(f"## {n}. Section {n}" for n in range(14, 16)),
        ]
        agent.ask_ai = MagicMock(side_effect=responses)

        result = agent.execute({
            "ticker": "TEST",
            "financial_data": {
                "company_name": "Test Company",
                "currency": "USD",
                "data_as_of": "2026-12-24",
                "income_statement_period": "2025-12-31",
            },
            "market_metrics": {"period_price_return_percent": 12.5},
            "technical_metrics": {},
            "research_sources": [
                {"title": "Annual report", "url": "https://example.com/report"}
            ],
        })

        self.assertIn("Equity Research Report", result["report"])
        self.assertEqual(result["missing_sections"], [])
        self.assertEqual(result["generation_errors"], [])
        self.assertEqual(
            [call.kwargs["max_completion_tokens"] for call in agent.ask_ai.call_args_list],
            [2200, 2600, 2600, 1800],
        )
        self.assertEqual(len(agent.ask_ai.call_args_list), 4)
        self.assertIn("https://example.com/report", agent.ask_ai.call_args_list[0].args[1])
        self.assertIn("financial_data", agent.ask_ai.call_args_list[1].args[1])\n        self.assertIn("market_metrics_calculated_by_python", agent.ask_ai.call_args_list[2].args[1])

    def test_failed_section_is_reported_without_discarding_other_sections(self):
        agent = ReportAgent("FinSight Report Agent", MagicMock())
        agent.ask_ai = MagicMock(side_effect=[
            "## 1. Executive Summary\n## 2. Company Overview\n## 3. Business Model",
            RuntimeError("provider unavailable"),
            "## 9. Market Performance\n## 10. Technical Analysis\n## 11. Risk\n## 12. Moat\n## 13. Growth",
            "## 14. Scenarios\n## 15. Conclusion",
        ])
        result = agent.execute({"ticker": "TEST", "financial_data": {}})
        self.assertTrue(result["generation_errors"])
        self.assertIn("## 4.", result["report"])
        self.assertIn("## 14.", result["report"])


if __name__ == "__main__":
    unittest.main()

import unittest
from unittest.mock import MagicMock

from agents.report_agent import ReportAgent


class ReportAgentTests(unittest.TestCase):
    def test_generates_full_report_with_extended_token_budget_and_completion_check(self):
        service = MagicMock()
        agent = ReportAgent("FinSight Report Agent", service)
        first_draft = "# FinSight — Equity Research Report\n\n## 1. Executive Summary"
        completed_report = first_draft + "\n\n" + "\n".join(
            f"## {number}. Section {number}" for number in range(2, 16)
        )
        agent.ask_ai = MagicMock(side_effect=[first_draft, completed_report])

        result = agent.execute({
            "ticker": "TEST",
            "financial_data": {"company_name": "Test Company", "currency": "USD"},
            "market_metrics": {"period_price_return_percent": 12.5},
            "technical_metrics": {},
            "research_sources": [{"title": "Annual report", "url": "https://example.com/report"}],
        })

        self.assertIn("Equity Research Report", result["report"])
        self.assertEqual(result["missing_sections"], [])
        calls = agent.ask_ai.call_args_list
        self.assertEqual(calls[0].kwargs["max_completion_tokens"], 7000)
        self.assertEqual(calls[1].kwargs["max_completion_tokens"], 4000)
        prompt = calls[0].args[1]
        for heading in (
            "## 1. Executive Summary",
            "## 8. Valuation Assessment",
            "## 14. Bull, Base and Bear Case Framework",
            "## Sources and Evidence Register",
        ):
            self.assertIn(heading, prompt)
        self.assertIn("https://example.com/report", prompt)


if __name__ == "__main__":
    unittest.main()

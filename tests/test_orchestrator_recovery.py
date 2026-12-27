import unittest
from unittest.mock import MagicMock, patch

import pandas as pd

from core.orchestrator import Orchestrator


class OrchestratorRecoveryTests(unittest.TestCase):
    @patch("core.orchestrator.ReportAgent")
    @patch("core.orchestrator.RiskAgent")
    @patch("core.orchestrator.TechnicalAnalysisAgent")
    @patch("core.orchestrator.MarketAgent")
    @patch("core.orchestrator.FundamentalAgent")
    @patch("core.orchestrator.ResearchAgent")
    def test_optional_agent_failures_preserve_partial_report(
        self, research_cls, fundamental_cls, market_cls, technical_cls, risk_cls, report_cls
    ):
        history = pd.DataFrame(
            {"Close": [100.0, 101.0]}, index=pd.to_datetime(["2026-01-01", "2026-01-02"])
        )
        research_cls.return_value.execute.return_value = {
            "ticker": "TEST",
            "financial_data": {"company_name": "Test Company", "data_as_of": "2026-01-02"},
            "history": history,
            "research_summary": "Verified test fixture.",
        }
        fundamental_cls.return_value.execute.side_effect = RuntimeError("provider unavailable")
        market_cls.return_value.execute.return_value = {
            "metrics": {"latest_close": 101.0},
            "analysis": "Local market metrics available.",
            "price_history": history[["Close"]],
        }
        technical_cls.return_value.execute.return_value = {
            "metrics": {}, "analysis": "Technical commentary unavailable.", "interpretation": []
        }
        risk_cls.return_value.execute.side_effect = RuntimeError("temporary rate limit")
        report_cls.return_value.execute.side_effect = RuntimeError("report model unavailable")

        result = Orchestrator(ai_service=MagicMock()).analyze("test")

        self.assertEqual(result["ticker"], "TEST")
        self.assertEqual(result["analysis_status"], "partial")
        self.assertEqual(len(result["agent_errors"]), 3)
        self.assertIn("Fundamental AI commentary is unavailable", result["fundamental_analysis"])
        self.assertIn("## 9. Market Performance", result["final_report"])\n        self.assertIn("## 15. Investment Thesis", result["final_report"])
        self.assertEqual(result["market_metrics"]["latest_close"], 101.0)


if __name__ == "__main__":
    unittest.main()

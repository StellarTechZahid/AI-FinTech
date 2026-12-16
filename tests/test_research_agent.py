import unittest
from unittest.mock import patch

import pandas as pd

from agents.research_agent import ResearchAgent


class ResearchAgentTests(unittest.TestCase):
    def test_clean_history_handles_yfinance_multiindex_columns(self):
        columns = pd.MultiIndex.from_product(
            [["Close", "Open"], ["FFC.KA"]]
        )
        frame = pd.DataFrame(
            [[100.0, 99.0], [102.0, 100.0]],
            index=pd.to_datetime(["2026-12-14", "2026-12-15"]),
            columns=columns,
        )

        cleaned = ResearchAgent._clean_history(frame)

        self.assertIsNotNone(cleaned)
        self.assertIn("Close", cleaned.columns)
        self.assertEqual(cleaned["Close"].tolist(), [100.0, 102.0])

    def test_latest_statement_value_uses_latest_available_period(self):
        statement = pd.DataFrame(
            [[300.0, 250.0]],
            index=["Total Revenue"],
            columns=pd.to_datetime(["2026-12-31", "2025-12-31"]),
        )

        value = ResearchAgent._latest_statement_value(
            statement, ["Total Revenue"]
        )
        period = ResearchAgent._latest_statement_period(statement)

        self.assertEqual(value, 300.0)
        self.assertEqual(period, "2026-12-31")

    @patch("agents.research_agent.yf.Search")
    def test_symbol_search_keeps_exact_exchange_qualified_ticker(self, search):
        search.return_value.quotes = [
            {
                "symbol": "FFC.KA",
                "quoteType": "EQUITY",
                "longname": "Fauji Fertilizer Company Limited",
            },
            {
                "symbol": "UNRELATED",
                "quoteType": "EQUITY",
                "longname": "Unrelated Company",
            },
        ]

        results = ResearchAgent._search_symbols("FFC")

        self.assertEqual([item["symbol"] for item in results], ["FFC.KA"])

    def test_technical_agent_calculates_indicators_without_ai_inventing_values(self):
        import numpy as np
        from agents.technical_analysis_agent import TechnicalAnalysisAgent

        class FakeGroq:
            def generate_response(self, **kwargs):
                return "Indicators are historical and can be wrong."

        index = pd.date_range("2025-01-01", periods=100, freq="B")
        close = pd.Series(
            np.linspace(100, 150, 100) + np.sin(np.arange(100)) * 2,
            index=index,
        )
        history = pd.DataFrame({
            "Close": close,
            "High": close + 1.5,
            "Low": close - 1.5,
        }, index=index)

        agent = TechnicalAnalysisAgent("Technical Analysis Agent", FakeGroq())
        result = agent.execute({"ticker": "TEST", "history": history})

        self.assertIn("rsi_14", result["metrics"])
        self.assertIn("macd", result["metrics"])
        self.assertIn("bollinger_upper_20", result["metrics"])
        self.assertIn("atr_14", result["metrics"])
        self.assertEqual(result["metrics"]["observations"], 100)

    def test_finsight_pdf_generator_returns_pdf_bytes(self):
        from reports.pdf_generator import build_pdf_report

        pdf = build_pdf_report(
            {
                "ticker": "TEST",
                "financial_data": {
                    "company_name": "Example Company",
                    "exchange": "Test Exchange",
                    "currency": "USD",
                    "data_as_of": "2026-12-15",
                },
                "report_generated_at": "2026-12-16 09:00",
                "final_report": (
                    "# FinSight Investment Research Report\n"
                    "## 1. The answer in 60 seconds\n"
                    "| Question | Finding |\n|---|---|\n| Business | Unknown |\n"
                    "## 2. Know the company\nNo verified business description."
                ),
            },
            {"ticker": "TEST"},
        )

        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertGreater(len(pdf), 1000)


if __name__ == "__main__":
    unittest.main()

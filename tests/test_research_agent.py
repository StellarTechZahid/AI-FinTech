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


if __name__ == "__main__":
    unittest.main()

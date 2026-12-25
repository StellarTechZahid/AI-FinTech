import unittest
from unittest.mock import MagicMock

import numpy as np
import pandas as pd

from agents.market_agent import MarketAgent


class MarketAgentTests(unittest.TestCase):
    def test_calculates_multi_year_returns_and_maximum_drawdown(self):
        dates = pd.date_range(end="2026-01-01", periods=6 * 252, freq="B")
        prices = np.linspace(100.0, 220.0, len(dates))
        history = pd.DataFrame({"Close": prices}, index=dates)
        ai = MagicMock()
        ai.generate_response.return_value = "Historical market explanation."

        result = MarketAgent("Market Analysis Agent", ai).execute({
            "history": history,
            "horizon": "Long term",
            "risk_profile": "Moderate",
        })

        metrics = result["metrics"]
        self.assertIsNotNone(metrics["one_year_price_return_percent"])
        self.assertIsNotNone(metrics["three_year_price_return_percent"])
        self.assertIsNotNone(metrics["five_year_price_return_percent"])
        self.assertAlmostEqual(metrics["maximum_drawdown_percent"], 0.0, places=4)
        self.assertEqual(metrics["observations"], len(history))


if __name__ == "__main__":
    unittest.main()

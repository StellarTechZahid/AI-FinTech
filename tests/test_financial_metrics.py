import unittest

from services.financial_metrics import calculate_document_metrics, FinancialMetricsCalculator


class FinancialMetricsTests(unittest.TestCase):
    def test_calculates_ratios_growth_and_cash_flow_from_matching_periods(self):
        def item(label, value, period, unit="millions"):
            return {
                "line_item": label,
                "value": str(value),
                "period": period,
                "unit_or_scale": unit,
                "currency": "USD",
                "page": "10",
            }

        document = {
            "file_name": "annual-report.pdf",
            "extraction": {
                "currency": "USD",
                "financial_line_items": [
                    item("Revenue", 100, "FY 2024"),
                    item("Gross profit", 40, "FY 2024"),
                    item("Operating income", 20, "FY 2024"),
                    item("Net income", 10, "FY 2024"),
                    item("Total assets", 200, "FY 2024"),
                    item("Total equity", 100, "FY 2024"),
                    item("Total debt", 50, "FY 2024"),
                    item("Current assets", 60, "FY 2024"),
                    item("Current liabilities", 30, "FY 2024"),
                    item("Operating cash flow", 25, "FY 2024"),
                    item("Capital expenditure", -5, "FY 2024"),
                    item("Revenue", 120, "FY 2025"),
                    item("Gross profit", 54, "FY 2025"),
                    item("Operating income", 30, "FY 2025"),
                    item("Net income", 18, "FY 2025"),
                    item("Total assets", 240, "FY 2025"),
                    item("Total equity", 120, "FY 2025"),
                    item("Total debt", 48, "FY 2025"),
                    item("Current assets", 72, "FY 2025"),
                    item("Current liabilities", 36, "FY 2025"),
                    item("Operating cash flow", 32, "FY 2025"),
                    item("Capital expenditure", 8, "FY 2025"),
                ],
            },
        }

        result = calculate_document_metrics([document])
        by_period = {row["period"]: row for row in result["periods"]}
        fy25 = by_period["FY 2025"]

        self.assertEqual(fy25["calculated_metrics"]["revenue_growth_percent"], 20.0)
        self.assertEqual(fy25["calculated_metrics"]["gross_margin_percent"], 45.0)
        self.assertEqual(fy25["calculated_metrics"]["operating_margin_percent"], 25.0)
        self.assertEqual(fy25["calculated_metrics"]["net_margin_percent"], 15.0)
        self.assertEqual(fy25["calculated_metrics"]["current_ratio"], 2.0)
        self.assertEqual(fy25["calculated_metrics"]["debt_to_equity"], 0.4)
        self.assertEqual(fy25["calculated_metrics"]["free_cash_flow"], 24_000_000.0)
        self.assertIn("return_on_equity_percent", fy25["calculated_metrics"])

    def test_missing_values_are_not_replaced_with_zero(self):
        result = calculate_document_metrics([{
            "file_name": "partial.pdf",
            "extraction": {
                "financial_line_items": [{
                    "line_item": "Revenue",
                    "value": "-",
                    "period": "FY 2025",
                    "unit_or_scale": "millions",
                }],
            },
        }])
        self.assertEqual(result["periods"], [])
        self.assertTrue(result["limitations"])


class FinancialMetricsCalculatorOOPTests(unittest.TestCase):
    def test_calculator_object_uses_same_deterministic_calculation_contract(self):
        calculator = FinancialMetricsCalculator()
        result = calculator.calculate_document_metrics([])
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["periods"], [])


if __name__ == "__main__":
    unittest.main()

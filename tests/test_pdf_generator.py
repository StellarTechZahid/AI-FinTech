import unittest

from reports.pdf_generator import (
    _column_widths,
    _pdf_safe_text,
    build_pdf_report,
    PDFReportGenerator,
)


class PDFGeneratorTests(unittest.TestCase):
    def test_normalizes_punctuation_for_builtin_pdf_fonts(self):
        cleaned = _pdf_safe_text("Beginner■Friendly – report • risk")
        self.assertNotIn("■", cleaned)
        self.assertNotIn("–", cleaned)
        self.assertNotIn("•", cleaned)
        self.assertIn("Beginner-Friendly", cleaned)

    def test_table_column_widths_fill_available_width(self):
        widths = _column_widths(5, 500)
        self.assertEqual(len(widths), 5)
        self.assertAlmostEqual(sum(widths), 500)

    def test_pdf_generator_class_exposes_generate_method(self):
        generator = PDFReportGenerator()
        pdf = generator.generate({
            "ticker": "TEST",
            "financial_data": {},
            "final_report": "## 1. Executive Summary\nA small OOP service test.",
        }, {})
        self.assertTrue(pdf.startswith(b"%PDF"))

    def test_builds_pdf_with_markdown_tables_and_sections(self):
        results = {
            "ticker": "TEST",
            "financial_data": {
                "company_name": "Test Company",
                "exchange": "NASDAQ",
                "currency": "USD",
                "data_as_of": "2026-12-24",
            },
            "report_generated_at": "2026-12-27 10:00",
            "analysis_status": "complete",
            "final_report": (
                "# FinSight — Equity Research Report\n\n"
                "## 1. Executive Summary\n"
                "A professional test report with **bold** text.\n\n"
                "| Metric | Value | Period |\n"
                "|---|---:|---|\n"
                "| Revenue | 100 | FY2025 |\n"
                "| Net income | 10 | FY2025 |\n"
            ),
        }
        pdf = build_pdf_report(results, {})
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertGreater(len(pdf), 1000)


if __name__ == "__main__":
    unittest.main()

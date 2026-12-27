import unittest
from unittest.mock import MagicMock, patch

from services.olostep_research_service import OlostepResearchService


class OlostepResearchServiceTests(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    @patch("services.olostep_research_service.load_dotenv")
    def test_missing_key_disables_optional_research(self, _load_dotenv):
        service = OlostepResearchService()
        result = service.search_company("Example Co", "EXM")
        self.assertEqual(result["status"], "disabled")
        self.assertEqual(result["sources"], [])

    @patch.dict("os.environ", {"OLOSTEP_API_KEY": "test-key", "OLOSTEP_ENABLED": "true"})
    @patch("services.olostep_research_service.requests.post")
    def test_search_returns_source_url_and_scraped_excerpt(self, post):
        response = MagicMock()
        response.json.return_value = {
            "id": "search_test",
            "result": {
                "links": [{
                    "url": "https://example.com/investors/report",
                    "title": "Annual Report",
                    "description": "Issuer financial report",
                    "markdown_content": "Revenue and earnings evidence",
                    "page_metadata": {"published_date": "2026-03-01"},
                }]
            },
        }
        post.return_value = response
        service = OlostepResearchService()

        result = service.search_company("Example Co", "EXM", "Example Exchange", "Exampleland")

        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["sources"][0]["url"], "https://example.com/investors/report")
        self.assertEqual(result["sources"][0]["content_excerpt"], "Revenue and earnings evidence")
        self.assertEqual(result["sources"][0]["publication_date"], "2026-03-01")
        self.assertEqual(post.call_count, 3)


if __name__ == "__main__":
    unittest.main()

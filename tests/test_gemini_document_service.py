import json
import unittest
from unittest.mock import MagicMock, patch

from services.gemini_document_service import GeminiDocumentService


class GeminiDocumentServiceTests(unittest.TestCase):
    @patch.dict("os.environ", {}, clear=True)
    @patch("services.gemini_document_service.load_dotenv")
    def test_no_api_key_disables_document_analysis(self, _load_dotenv):
        service = GeminiDocumentService()
        result = service.analyze_documents([{"name": "annual.pdf", "content": b"%PDF"}])
        self.assertEqual(result["status"], "disabled")
        self.assertEqual(result["documents"], [])

    @patch.dict(
    "os.environ",
    {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"},
    clear=True,
)
    @patch("services.gemini_document_service.load_dotenv")
    @patch("services.gemini_document_service.genai.Client")
    def test_extracts_json_and_deletes_uploaded_file(
    self, client_factory, _load_dotenv
):
        client = MagicMock()
        client_factory.return_value = client
        uploaded = MagicMock()
        uploaded.name = "files/test-upload"
        client.files.upload.return_value = uploaded
        client.models.generate_content.return_value.text = json.dumps({
            "company_name": "Example Company",
            "financial_line_items": [{
                "line_item": "Revenue",
                "value": "125000",
                "period": "FY2026",
                "page": "42",
            }],
        })

        service = GeminiDocumentService()
        result = service._analyze_one({
            "name": "annual.pdf",
            "mime_type": "application/pdf",
            "content": b"%PDF-1.7 test fixture",
        })

        self.assertEqual(result["extraction"]["company_name"], "Example Company")
        self.assertEqual(result["extraction"]["financial_line_items"][0]["page"], "42")
        client.files.upload.assert_called_once()
        client.files.delete.assert_called_once_with(name="files/test-upload")
        self.assertEqual(client.models.generate_content.call_args.kwargs["model"], "test-model")


if __name__ == "__main__":
    unittest.main()

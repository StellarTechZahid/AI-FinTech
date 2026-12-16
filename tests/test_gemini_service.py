import unittest
from unittest.mock import MagicMock, patch

from services.gemini_service import GeminiService


class GeminiServiceTests(unittest.TestCase):
    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"})
    @patch("services.gemini_service.genai.Client")
    def test_generate_response_uses_gemini_and_returns_text(self, client_class):
        client = MagicMock()
        client_class.return_value = client
        client.models.generate_content.return_value.text = "  Hello from Gemini  "

        service = GeminiService()
        answer = service.generate_response("Be helpful", "Say hello", 300)

        self.assertEqual(answer, "Hello from Gemini")
        client.models.generate_content.assert_called_once()
        kwargs = client.models.generate_content.call_args.kwargs
        self.assertEqual(kwargs["model"], "test-model")
        self.assertEqual(kwargs["contents"], "Say hello")
        self.assertEqual(kwargs["config"].system_instruction, "Be helpful")
        self.assertEqual(kwargs["config"].max_output_tokens, 300)

        client_class.assert_called_once()
        retry_options = client_class.call_args.kwargs["http_options"].retry_options
        self.assertEqual(retry_options.attempts, 8)
        self.assertIn(503, retry_options.http_status_codes)
        self.assertIn(529, retry_options.http_status_codes)

    @patch.dict("os.environ", {}, clear=True)
    @patch("services.gemini_service.load_dotenv")
    @patch("services.gemini_service.genai.Client")
    def test_missing_api_key_shows_clear_error(self, client_class, load_dotenv):
        with self.assertRaisesRegex(ValueError, "GEMINI_API_KEY is missing"):
            GeminiService()
        client_class.assert_not_called()


if __name__ == "__main__":
    unittest.main()

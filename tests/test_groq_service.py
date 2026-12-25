import unittest
from unittest.mock import MagicMock, patch

from services.groq_service import GroqService


class GroqServiceTests(unittest.TestCase):
    @patch.dict("os.environ", {"GROQ_API_KEY": "test-key", "GROQ_MODEL": "openai/gpt-oss-120b"})
    @patch("services.groq_service.Groq")
    def test_generate_response_uses_groq_chat_completions(self, groq_class):
        client = MagicMock()
        groq_class.return_value = client
        client.chat.completions.create.return_value.choices = [
            MagicMock(message=MagicMock(content="  FinSight test response  "))
        ]

        service = GroqService()
        answer = service.generate_response("Be accurate", "Explain ROE", 350)

        self.assertEqual(answer, "FinSight test response")
        kwargs = client.chat.completions.create.call_args.kwargs
        self.assertEqual(kwargs["model"], "openai/gpt-oss-120b")
        self.assertEqual(kwargs["messages"][0], {"role": "system", "content": "Be accurate"})
        self.assertEqual(kwargs["messages"][1], {"role": "user", "content": "Explain ROE"})
        self.assertEqual(kwargs["max_completion_tokens"], 350)
        groq_class.assert_called_once()

    @patch.dict("os.environ", {}, clear=True)
    @patch("services.groq_service.load_dotenv")
    @patch("services.groq_service.Groq")
    def test_missing_api_key_has_actionable_error(self, groq_class, load_dotenv):
        with self.assertRaisesRegex(ValueError, "GROQ_API_KEY is missing"):
            GroqService()
        groq_class.assert_not_called()

    @patch.dict("os.environ", {"GROQ_API_KEY": "test-key"})
    @patch("services.groq_service.Groq")
    def test_empty_provider_response_is_rejected(self, groq_class):
        client = MagicMock()
        groq_class.return_value = client
        client.chat.completions.create.return_value.choices = [
            MagicMock(message=MagicMock(content="  "))
        ]
        service = GroqService()
        with self.assertRaisesRegex(RuntimeError, "Groq request failed"):
            service.generate_response("system", "user")


if __name__ == "__main__":
    unittest.main()

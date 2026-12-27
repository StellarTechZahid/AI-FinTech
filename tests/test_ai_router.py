import unittest
from unittest.mock import MagicMock
from services.ai_router import AIProviderRouter


class AIRouterTests(unittest.TestCase):
    def test_primary_provider_is_used(self):
        groq = MagicMock()
        groq.generate_response.return_value = "Primary answer"
        router = AIProviderRouter(providers={"groq": lambda: groq})
        self.assertEqual(router.generate_response("system", "question", 500), "Primary answer")
        self.assertEqual(router.last_provider, "groq")

    def test_falls_back_to_gemini(self):
        groq = MagicMock()
        groq.generate_response.side_effect = RuntimeError("quota exceeded")
        gemini = MagicMock()
        gemini.generate_response.return_value = "Fallback answer"
        router = AIProviderRouter(providers={"groq": lambda: groq, "gemini": lambda: gemini})
        self.assertEqual(router.generate_response("system", "question", 500), "Fallback answer")
        self.assertEqual(router.last_provider, "gemini")
        self.assertEqual(router.last_errors, ["groq: RuntimeError: quota exceeded"])

    def test_fails_when_no_provider_succeeds(self):
        groq = MagicMock()
        groq.generate_response.side_effect = RuntimeError("unavailable")
        router = AIProviderRouter(providers={"groq": lambda: groq})
        with self.assertRaisesRegex(RuntimeError, "All configured AI providers failed"):
            router.generate_response("system", "question")
        self.assertIsNone(router.last_provider)


    def test_rate_limited_provider_is_skipped_for_remaining_requests(self):
        groq = MagicMock()
        groq.generate_response.side_effect = RuntimeError("Groq request failed (HTTP 429): tokens per day limit")
        gemini = MagicMock()
        gemini.generate_response.return_value = "Fallback answer"
        router = AIProviderRouter(providers={"groq": lambda: groq, "gemini": lambda: gemini})

        self.assertEqual(router.generate_response("system", "first"), "Fallback answer")
        self.assertEqual(router.generate_response("system", "second"), "Fallback answer")
        self.assertEqual(groq.generate_response.call_count, 1)
        self.assertEqual(gemini.generate_response.call_count, 2)


if __name__ == "__main__":
    unittest.main()

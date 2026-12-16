import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


class GeminiService:
    """One shared connection to the Gemini API for all FinSight agents."""

    def __init__(self):
        load_dotenv()
        api_key = os.getenv("GEMINI_API_KEY")
        self.model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY is missing. Add it to your local .env file "
                "or your deployment secrets."
            )
        if not self.model:
            raise ValueError("GEMINI_MODEL is empty. Set a valid Gemini model name.")

        # Retry temporary capacity, rate-limit and server errors with backoff.
        # The SDK counts the initial request as one of these attempts.
        self.__client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                retry_options=types.HttpRetryOptions(
                    attempts=8,
                    initial_delay=2.0,
                    max_delay=30.0,
                    exp_base=2.0,
                    jitter=1.0,
                    http_status_codes=[408, 429, 500, 502, 503, 504, 529],
                )
            ),
        )

    def generate_response(self, system_prompt, user_prompt, max_completion_tokens=1200):
        """Send one prompt to Gemini and return its text response."""
        try:
            response = self.__client.models.generate_content(
                model=self.model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.2,
                    max_output_tokens=max_completion_tokens,
                ),
            )
            answer = response.text
            if not answer:
                raise RuntimeError("Gemini returned an empty response.")
            return answer.strip()
        except Exception as exc:
            raise RuntimeError(f"Gemini API request failed: {exc}") from exc

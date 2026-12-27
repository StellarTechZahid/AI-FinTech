import os
from dotenv import load_dotenv
from google import genai
from google.genai import types


class GeminiService:
    """Gemini text-generation adapter.

    OOP: ENCAPSULATION keeps client configuration and API calls inside this
    service object, exposing a stable generate_response() method.
    """

    DEFAULT_MODEL = "gemini-3.5-flash-lite"

    # CONSTRUCTOR: each GeminiService instance owns its model configuration and client.
    def __init__(self):
        load_dotenv()
        api_key = os.getenv("GEMINI_API_KEY")
        self.model = (os.getenv("GEMINI_MODEL") or self.DEFAULT_MODEL).strip()
        if not api_key:
            raise ValueError("GEMINI_API_KEY is missing.")
        if not self.model:
            raise ValueError("GEMINI_MODEL is empty.")
        # ENCAPSULATION: callers use generate_response(), not the SDK client directly.
        self._client = genai.Client(api_key=api_key)

    def generate_response(self, system_prompt, user_prompt, max_completion_tokens=1200):
        try:
            response = self._client.models.generate_content(
                model=self.model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.2,
                    max_output_tokens=max_completion_tokens,
                ),
            )
            answer = response.text
            if not answer or not answer.strip():
                raise RuntimeError("Gemini returned an empty response.")
            return answer.strip()
        except Exception as exc:
            status = getattr(exc, "code", None) or getattr(exc, "status_code", None)
            category = f" (status {status})" if status else ""
            raise RuntimeError(
                f"Gemini request failed{category}: {exc.__class__.__name__}: {str(exc)[:500]}. "
                "Check the model, API key, account limits and network."
            ) from exc

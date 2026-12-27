import os

from dotenv import load_dotenv
from groq import Groq


class GroqService:
    """Groq text-generation adapter.

    OOP: ENCAPSULATION keeps API configuration and request handling inside
    this object, exposing a stable generate_response() method.
    """

    DEFAULT_MODEL = "openai/gpt-oss-120b"

    # CONSTRUCTOR: initializes model configuration and this object's API client.
    def __init__(self):
        # Do not override environment variables already injected by the host.
        load_dotenv()
        api_key = os.getenv("GROQ_API_KEY")
        self.model = (os.getenv("GROQ_MODEL") or self.DEFAULT_MODEL).strip()

        if not api_key:
            raise ValueError(
                "GROQ_API_KEY is missing. Add it to your local .env file "
                "or your deployment secrets."
            )
        if not self.model:
            raise ValueError("GROQ_MODEL is empty. Set a valid Groq model ID.")

        # ENCAPSULATION: double underscore triggers name-mangling for this internal client.
        self.__client = Groq(
            api_key=api_key,
            timeout=float(os.getenv("GROQ_TIMEOUT_SECONDS", "45")),
            max_retries=int(os.getenv("GROQ_MAX_RETRIES", "0")),
        )

    def generate_response(self, system_prompt, user_prompt, max_completion_tokens=1200):
        """Generate one response. Retries are bounded by the SDK configuration."""
        try:
            response = self.__client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_completion_tokens=max_completion_tokens,
            )
            answer = response.choices[0].message.content
            if not answer or not answer.strip():
                raise RuntimeError("Groq returned an empty response.")
            return answer.strip()
        except Exception as exc:
            # Keep provider details useful without ever logging or exposing credentials.
            status = getattr(exc, "status_code", None)
            category = f" (HTTP {status})" if status else ""
            raise RuntimeError(
                f"Groq request failed{category}: {exc.__class__.__name__}: {str(exc)[:500]}. "
                "Check the Groq model availability, API key, account limits and network."
            ) from exc

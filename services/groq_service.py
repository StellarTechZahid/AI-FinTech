import os
from dotenv import load_dotenv
from groq import Groq


class GroqService:
    """Reusable, encapsulated connection to Groq chat completions."""

    def __init__(self):
        load_dotenv(override=True)
        api_key = os.getenv("GROQ_API_KEY")
        self.model = (os.getenv("GROQ_MODEL") or "").strip()
        if not api_key:
            raise ValueError("GROQ_API_KEY is missing. Add your real key to the .env file.")
        if not self.model:
            raise ValueError("GROQ_MODEL is missing. Add a supported chat model ID to .env.")
        self.__client = Groq(api_key=api_key)

    def generate_response(self, system_prompt, user_prompt, max_completion_tokens=1200):
        try:
            response = self.__client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_completion_tokens=max_completion_tokens,
            )
            content = response.choices[0].message.content
            if not content:
                raise RuntimeError("The AI service returned an empty response.")
            return content.strip()
        except Exception as exc:
            raise RuntimeError(f"Groq API request failed: {exc}") from exc

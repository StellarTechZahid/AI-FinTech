import os
from dotenv import load_dotenv
from services.groq_service import GroqService
from services.gemini_service import GeminiService


class AIProviderRouter:
    """Fallback router for compatible text-generation requests.

    OOP: ENCAPSULATION keeps provider instances and failover state inside this
    router. Each provider implements the same generate_response() contract,
    allowing POLYMORPHISM when the router switches between Groq and Gemini.
    """
    PROVIDERS = {"groq": GroqService, "gemini": GeminiService}

    def __init__(self, providers=None):
        load_dotenv()
        self._provider_factories = providers or self.PROVIDERS
        if providers is not None:
            self.provider_names = list(providers.keys())
        else:
            configured = os.getenv("AI_PROVIDER_ORDER", "groq,gemini")
            self.provider_names = [p.strip().lower() for p in configured.split(",") if p.strip()]
        self._instances = {}
        self.last_provider = None
        self.last_errors = []
        unknown = [p for p in self.provider_names if p not in self._provider_factories]
        if unknown:
            raise ValueError(f"Unknown AI provider(s): {', '.join(unknown)}")
        if not self.provider_names:
            raise ValueError("AI_PROVIDER_ORDER must contain at least one provider.")

    def _get_provider(self, name):
        if name not in self._instances:
            self._instances[name] = self._provider_factories[name]()
        return self._instances[name]

    def generate_response(self, system_prompt, user_prompt, max_completion_tokens=1200):
        errors = []
        for name in self.provider_names:
            try:
                answer = self._get_provider(name).generate_response(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    max_completion_tokens=max_completion_tokens,
                )
                if not answer or not answer.strip():
                    raise RuntimeError("Provider returned an empty response.")
                self.last_provider = name
                self.last_errors = errors
                return answer.strip()
            except Exception as exc:
                errors.append(f"{name}: {exc.__class__.__name__}: {str(exc)[:500]}")
        self.last_provider = None
        self.last_errors = errors
        raise RuntimeError(
            "All configured AI providers failed. Attempt summary: "
            + "; ".join(errors)
            + ". Check provider keys, model access and quotas."
        )

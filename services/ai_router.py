import os
import time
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

    # CONSTRUCTOR: creates per-instance provider state; _attributes are internal details.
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
        self._unavailable_until = {}
        self._unavailable_reason = {}
        self._rate_limit_cooldown = max(60, int(os.getenv('AI_PROVIDER_RATE_LIMIT_COOLDOWN_SECONDS', '2700')))
        self._model_error_cooldown = max(300, int(os.getenv('AI_PROVIDER_MODEL_ERROR_COOLDOWN_SECONDS', '86400')))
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
        now = time.monotonic()
        for name in self.provider_names:
            unavailable_until = self._unavailable_until.get(name, 0)
            if unavailable_until > now:
                remaining = int(unavailable_until - now)
                reason = self._unavailable_reason.get(name, "temporarily unavailable")
                errors.append(f"{name}: skipped during cooldown ({reason}; about {remaining}s remaining)")
                continue
            if unavailable_until:
                self._unavailable_until.pop(name, None)
                self._unavailable_reason.pop(name, None)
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
                message = str(exc)
                lowered = message.lower()
                errors.append(f"{name}: {exc.__class__.__name__}: {message[:500]}")
                if "429" in lowered or "rate limit" in lowered or "tokens per day" in lowered:
                    self._unavailable_until[name] = time.monotonic() + self._rate_limit_cooldown
                    self._unavailable_reason[name] = "rate limit/quota"
                elif "404" in lowered or "not_found" in lowered or "model not found" in lowered or "no longer available" in lowered:
                    self._unavailable_until[name] = time.monotonic() + self._model_error_cooldown
                    self._unavailable_reason[name] = "model unavailable"
        self.last_provider = None
        self.last_errors = errors
        raise RuntimeError(
            "All configured AI providers failed. Attempt summary: "
            + "; ".join(errors)
            + ". Check provider keys, model access and quotas."
        )

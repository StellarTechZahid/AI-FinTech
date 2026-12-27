from abc import ABC, abstractmethod


class BaseAgent(ABC):
    """Common interface and shared AI access for every specialist agent.

    OOP: this abstract base class demonstrates ABSTRACTION. Subclasses must
    implement execute(), while shared AI access is kept in one place.
    The leading underscore in _ai_service demonstrates ENCAPSULATION: callers
    use ask_ai() rather than depending directly on provider internals.
    """

    def __init__(self, name, ai_service):
        self.name = name
        self._ai_service = ai_service

    @abstractmethod
    def execute(self, task):
        """Run this agent's assigned task."""
        raise NotImplementedError

    def ask_ai(self, system_prompt, user_prompt, max_completion_tokens=1200):
        return self._ai_service.generate_response(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_completion_tokens=max_completion_tokens,
        )

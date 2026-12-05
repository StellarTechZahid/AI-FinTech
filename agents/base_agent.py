from abc import ABC, abstractmethod


class BaseAgent(ABC):
    """Common interface and shared AI access for every specialist agent."""

    def __init__(self, name, groq_service):
        self.name = name
        self._groq_service = groq_service

    @abstractmethod
    def execute(self, task):
        """Run this agent's assigned task."""
        raise NotImplementedError

    def ask_ai(self, system_prompt, user_prompt, max_completion_tokens=1200):
        return self._groq_service.generate_response(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_completion_tokens=max_completion_tokens,
        )

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMResponse:
    """Standardised response wrapper so application code never
    couples to a particular LLM provider's response shape."""

    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int


class LLMService(ABC):
    """Abstraction over large-language-model providers.

    Phase 1: local Ollama.
    Phase 2: OpenAI / Anthropic / self-hosted vLLM.
    """

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.3,
    ) -> LLMResponse: ...

    @abstractmethod
    async def generate_structured(
        self,
        prompt: str,
        response_schema: dict,
        *,
        system_prompt: str | None = None,
        max_tokens: int = 512,
    ) -> dict:
        """Generate a response that conforms to the given JSON schema."""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str: ...

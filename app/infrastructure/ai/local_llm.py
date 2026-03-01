from __future__ import annotations

import json
import logging

import httpx

from app.core.interfaces.llm import LLMResponse, LLMService

logger = logging.getLogger(__name__)


class OllamaLLMService(LLMService):
    """LLM service backed by a local Ollama instance.

    Communicates via the Ollama HTTP API.  Swap this implementation for
    ``OpenAILLMService`` or ``AnthropicLLMService`` in Phase 2 with
    zero changes to application or domain code.
    """

    def __init__(self, base_url: str, model_name: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model_name

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.3,
    ) -> LLMResponse:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self._model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self._base_url}/api/chat", json=payload
            )
            response.raise_for_status()
            data = response.json()

        content = data.get("message", {}).get("content", "")
        prompt_tokens = data.get("prompt_eval_count", 0)
        completion_tokens = data.get("eval_count", 0)

        return LLMResponse(
            content=content,
            model=self._model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )

    async def generate_structured(
        self,
        prompt: str,
        response_schema: dict,
        *,
        system_prompt: str | None = None,
        max_tokens: int = 512,
    ) -> dict:
        schema_instruction = (
            "You MUST respond with valid JSON that conforms to this schema:\n"
            f"{json.dumps(response_schema, indent=2)}\n"
            "Respond ONLY with the JSON object, no additional text."
        )
        full_system = f"{system_prompt}\n\n{schema_instruction}" if system_prompt else schema_instruction

        response = await self.generate(
            prompt, system_prompt=full_system, max_tokens=max_tokens, temperature=0.1
        )

        try:
            return json.loads(response.content)
        except json.JSONDecodeError:
            logger.warning("LLM returned non-JSON response, attempting extraction")
            start = response.content.find("{")
            end = response.content.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(response.content[start:end])
            raise

    @property
    def model_name(self) -> str:
        return self._model

from __future__ import annotations

from typing import Any

from .llm_client import BaseLLMClient, MockLLMClient, OpenAICompatibleLLMClient


def get_llm_client(profile: dict[str, Any], force_mock: bool = False) -> BaseLLMClient:
    provider = profile.get("provider")
    if force_mock or provider == "mock":
        return MockLLMClient(profile.get("model", "mock-reviewer"))
    if provider in {"openai_compatible", "anthropic_compatible"}:
        return OpenAICompatibleLLMClient(profile)
    raise KeyError(f"Unsupported model provider: {provider}")


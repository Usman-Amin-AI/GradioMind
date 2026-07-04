from typing import Type
from config import LLM_PROVIDER
from .base import LLMProvider
from .openai_provider import OpenAIProvider
from .ollama_provider import OllamaProvider

_PROVIDER_MAP: dict[str, Type[LLMProvider]] = {
    "openai": OpenAIProvider,
    "ollama": OllamaProvider,
    "local": OllamaProvider,
}


def get_provider() -> LLMProvider:
    provider_cls = _PROVIDER_MAP.get(LLM_PROVIDER)
    if provider_cls is None:
        raise ValueError(
            f"Unsupported LLM_PROVIDER '{LLM_PROVIDER}'. Supported providers: {', '.join(_PROVIDER_MAP)}"
        )
    return provider_cls()

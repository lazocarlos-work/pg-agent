import os
import re
from llama_index.core.llms import ChatMessage, LLM, MessageRole
from llama_index.core.workflow import (
    Context,
    Event,
    StartEvent,
    StopEvent,
    Workflow,
    step,
)
from llama_index.llms.ollama import Ollama
from llama_index.llms.openai_like import OpenAILike

from src.db_inspector import PostgresInspector


def _build_llm(
    model_name: str | None = None,
    provider: str | None = None,
    api_key: str | None = None,
    api_base: str | None = None,
    base_url: str | None = None,
) -> LLM:
    resolved_provider = (provider or os.getenv("LLM_PROVIDER", "ollama")).strip().lower()
    resolved_model = (
        model_name
        or os.getenv("LLM_MODEL")
        or os.getenv("OLLAMA_MODEL")
        or "qwen2.5-coder:3b"
    )

    if resolved_provider == "ollama":
        return Ollama(
            model=resolved_model,
            base_url=base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            request_timeout=300.0,
            temperature=0.1,
            context_window=3072,
            additional_kwargs={"num_predict": 700},
        )

    resolved_key = api_key or os.getenv("LLM_API_KEY")
    if not resolved_key:
        raise ValueError("Se requiere definir LLM_API_KEY cuando LLM_PROVIDER es distinto de 'ollama'.")

    resolved_base = api_base or os.getenv("LLM_API_BASE", "https://api.openai.com/v1")
    return OpenAILike(
        model=resolved_model,
        api_key=resolved_key,
        api_base=resolved_base,
        is_chat_model=True,
        temperature=0.1,
        max_tokens=1024,
        timeout=120.0,
    )
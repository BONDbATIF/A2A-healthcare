from __future__ import annotations

import json
import os
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_openai import ChatOpenAI


class FakeChatModel(BaseChatModel):
    """Deterministic LangChain chat model used when real LLM config is absent."""

    model_name: str = "fake-deterministic"

    @property
    def _llm_type(self) -> str:
        return "fake-chat-model"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        last_message = messages[-1].content if messages else ""
        if isinstance(last_message, list):
            last_message = " ".join(str(x) for x in last_message)

        text = (
            "[FAKE_LLM_RESPONSE] Deterministic response based on prompt: "
            f"{str(last_message)[:400]}"
        )

        generation = ChatGeneration(message=AIMessage(content=text))
        return ChatResult(generations=[generation])


def is_real_llm_configured() -> bool:
    """Check whether env vars are present for an OpenAI-compatible endpoint."""
    return bool(os.getenv("OPENAI_BASE_URL") and os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL"))


def get_chat_model() -> BaseChatModel:
    """Return ChatOpenAI when configured, otherwise FakeChatModel."""
    if is_real_llm_configured():
        return ChatOpenAI(
            model=os.environ["OPENAI_MODEL"],
            api_key=os.environ["OPENAI_API_KEY"],
            base_url=os.environ["OPENAI_BASE_URL"],
            temperature=0,
        )
    return FakeChatModel()


def as_json_text(payload: dict[str, Any]) -> str:
    """Stable JSON encoding for prompts."""
    return json.dumps(payload, sort_keys=True, ensure_ascii=True)

"""Builds the chat model Nova talks to."""

import httpx
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama

from nova.settings import Settings

# ChatOllama reports "Ollama is not running" as httpx.ConnectError; the
# ollama library itself may raise the built-in ConnectionError.
OFFLINE = (ConnectionError, httpx.ConnectError)


def make_llm(settings: Settings) -> BaseChatModel:
    """Return a ChatOllama client. No connection is made until it is invoked.

    `reasoning` is sent to Ollama as `think`. False stops thinking models from
    reasoning silently before they answer.
    """
    return ChatOllama(
        model=settings.model,
        base_url=settings.ollama_url,
        reasoning=settings.think,
    )

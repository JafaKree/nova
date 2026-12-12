"""Shared test fakes. Nothing here talks to Ollama."""

from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field


class RecordingChatModel(BaseChatModel):
    """Fake chat model: replies from a script and records every prompt it got."""

    replies: list[str]
    calls: list[list[BaseMessage]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "recording-fake"

    def _generate(self, messages: list[BaseMessage], stop: Any = None, run_manager: Any = None, **kwargs: Any) -> ChatResult:
        self.calls.append(list(messages))
        text = self.replies[(len(self.calls) - 1) % len(self.replies)]
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])


@pytest.fixture(autouse=True)
def memory_in_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("NOVA_DB", str(tmp_path / "nova.db"))


@pytest.fixture
def fake_llm() -> RecordingChatModel:
    return RecordingChatModel(replies=["Hi Alex!", "Still here."], calls=[])


@pytest.fixture
def scripted_llm():
    def make(*replies: str) -> RecordingChatModel:
        return RecordingChatModel(replies=list(replies), calls=[])

    return make

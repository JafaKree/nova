import io

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from nova.graph import build_graph
from nova.voice import NO_OLLAMA, run_voice, sentences


class ScriptedEars:
    def __init__(self, *heard: str) -> None:
        self.queue = list(heard)

    def listen(self) -> str | None:
        return self.queue.pop(0) if self.queue else None


class RecordingMouth:
    def __init__(self) -> None:
        self.said: list[str] = []

    def speak(self, text: str) -> None:
        self.said.append(text)


def talk(graph, *heard: str) -> tuple[RecordingMouth, str]:
    mouth, out = RecordingMouth(), io.StringIO()
    run_voice(graph, ScriptedEars(*heard), mouth, out=out, thread_id="test")
    return mouth, out.getvalue()


def test_sentences_split_at_sentence_ends():
    pieces = ["Lights are ", "on. Anything", " else? Yes", "!"]

    assert list(sentences(pieces)) == ["Lights are on.", "Anything else?", "Yes!"]


def test_sentences_keep_decimals_and_flush_the_tail():
    assert list(sentences(["It is 3.5 metres", "\n\nDone"])) == ["It is 3.5 metres", "Done"]


def test_sentences_skip_empty_input():
    assert list(sentences(["", "  "])) == []


def test_each_sentence_is_spoken_as_it_arrives():
    llm = GenericFakeChatModel(messages=iter([AIMessage("On it. Kitchen lights are on.")]))

    mouth, output = talk(build_graph(llm=llm, persona="Be kind."), "lights on")

    assert mouth.said == ["On it.", "Kitchen lights are on."]
    assert "You: lights on" in output
    assert "Nova: Kitchen lights are on." in output


def test_one_conversation_across_turns(fake_llm):
    mouth, _ = talk(build_graph(llm=fake_llm, persona="Be kind."), "hello", "again")

    assert mouth.said == ["Hi Alex!", "Still here."]
    assert [m.content for m in fake_llm.calls[1]] == ["Be kind.", "hello", "Hi Alex!", "again"]


def test_silence_is_ignored(fake_llm):
    mouth, _ = talk(build_graph(llm=fake_llm, persona="Be kind."), "", "  ")

    assert mouth.said == []
    assert fake_llm.calls == []


def test_ollama_down_is_said_out_loud(monkeypatch):
    monkeypatch.setenv("NOVA_OLLAMA_URL", "http://127.0.0.1:9")

    mouth, _ = talk(build_graph(persona="Be kind."), "hello")

    assert mouth.said == [NO_OLLAMA]

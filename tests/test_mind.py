import httpx
from conftest import RecordingChatModel

from nova import events
from nova.events import Event, EventBus
from nova.gate import Gate
from nova.graph import build_graph
from nova.mind import Mind, context_for, is_stop
from nova.world import World


class FakeArbiter:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def set_behavior(self, name, goal=""):
        self.calls.append(("set", name, goal))
        return True

    def halt(self):
        self.calls.append(("halt",))


def make_mind(replies, arbiter=None, bus=None):
    llm = RecordingChatModel(replies=replies, calls=[])
    spoken: list[str] = []
    world = World()
    graph = build_graph(llm=llm, persona="Be kind.", context=lambda: context_for(world, arbiter is not None))
    mind = Mind(graph=graph, bus=bus or EventBus(), world=world, say=spoken.append, arbiter=arbiter, gate=Gate(min_gap=0))
    return mind, llm, spoken


def speech(text, at=0.0):
    return Event(events.SPEECH, "keyboard", {"text": text}, at)


def test_speech_is_answered_sentence_by_sentence():
    mind, llm, spoken = make_mind(["Hello Alex. Nice to see you!"])

    mind.handle(speech("hi"))

    assert spoken == ["Hello Alex.", "Nice to see you!"]
    assert llm.calls[0][-1].content == "hi"


def test_directives_go_to_the_arbiter_and_are_not_spoken():
    arbiter = FakeArbiter()
    mind, _, spoken = make_mind(["On my way. [do: follow Alex]"], arbiter)

    mind.handle(speech("follow me"))

    assert spoken == ["On my way."]
    assert arbiter.calls == [("set", "follow", "Alex")]


def test_actions_are_offered_only_when_there_is_a_body():
    without, llm, _ = make_mind(["Hi."])
    without.handle(speech("hi"))
    assert "[do:" not in " ".join(m.content for m in llm.calls[0])

    with_body, llm, _ = make_mind(["Hi."], FakeArbiter())
    with_body.handle(speech("hi"))
    assert "[do:" in llm.calls[0][1].content


def test_a_stimulus_can_be_answered_with_silence():
    mind, llm, spoken = make_mind(["[quiet]"])

    mind.handle(Event(events.PERSON_SEEN, "camera", {"name": "Jordan", "x": 0.0}, 0.0))

    assert spoken == []
    assert "Jordan just came into view." in llm.calls[0][-1].content


def test_events_the_gate_drops_still_update_the_world():
    mind, llm, _ = make_mind(["Hi."])

    mind.handle(Event(events.SOUND, "mic", {"direction": 30, "loud": False}, 0.0))

    assert llm.calls == []
    assert mind.world.snapshot().sound.direction == 30


def test_stop_halts_the_body_as_soon_as_it_is_put_on_the_bus():
    arbiter = FakeArbiter()
    bus = EventBus()
    make_mind(["Stopping."], arbiter, bus=bus)

    bus.put(speech("Stop!"))
    bus.put(Event(events.STOP))

    assert arbiter.calls == [("halt",), ("halt",)]


def test_stop_during_a_reply_halts_before_the_reply_ends():
    arbiter = FakeArbiter()
    bus = EventBus()
    mind, _, spoken = make_mind(["One. Two."], arbiter, bus=bus)
    mind.say = lambda text: (spoken.append((text, list(arbiter.calls))), bus.put(speech("stop")))

    mind.handle(speech("count"))

    assert spoken == [("One.", [])]
    assert arbiter.calls == [("halt",)]


def test_new_speech_interrupts_after_the_current_sentence():
    bus = EventBus()
    mind, _, spoken = make_mind(["One. Two. Three."], bus=bus)
    mind.say = lambda text: (spoken.append(text), bus.put(speech("wait")))

    mind.handle(speech("count"))

    assert spoken == ["One."]


def test_no_ollama_is_said_out_loud():
    mind, _, spoken = make_mind(["unused"])

    def broken(*args, **kwargs):
        raise httpx.ConnectError("down")

    mind.graph.stream = broken
    mind.handle(speech("hi"))

    assert spoken == ["I can't reach my language model right now."]


def test_run_stops_on_quit():
    bus = EventBus()
    mind, _, spoken = make_mind(["Hi."], bus=bus)
    bus.put(speech("hello"))
    bus.put(Event(events.QUIT))

    mind.run()

    assert spoken == ["Hi."]


def test_is_stop():
    assert is_stop(speech("stop"))
    assert is_stop(speech("Nova, stop."))
    assert is_stop(Event(events.STOP))
    assert not is_stop(speech("don't stop the music"))



def test_a_stop_directive_halts_the_body():
    arbiter = FakeArbiter()
    mind, _, spoken = make_mind(["Stopping. [do: stop]"], arbiter)

    mind.handle(speech("that's enough"))

    assert spoken == ["Stopping."]
    assert arbiter.calls == [("halt",)]

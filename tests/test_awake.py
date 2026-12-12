import io
import time

from conftest import RecordingChatModel

from nova import awake
from nova.body import FakeBody
from nova.events import EventBus
from nova.graph import build_graph
from nova.settings import Settings
from nova.world import World


def scripted(lines, pause=0.05):
    it = iter(lines)

    def read(_):
        time.sleep(pause)
        return next(it)

    return read


def factory(replies):
    llm = RecordingChatModel(replies=replies, calls=[])
    return lambda context: build_graph(llm=llm, persona="Be kind.", context=context)


def test_talk_only_session():
    out = io.StringIO()

    awake.run(scripted(["hello", "/quit"]), out, Settings(body="none"), factory(["Hi Alex."]))

    text = out.getvalue()
    assert "Nova: Hi Alex." in text and text.rstrip().endswith("Bye for now.")


def test_fake_body_prints_moves():
    out = io.StringIO()

    awake.run(scripted(["look around", "/quit"], pause=0.5), out, Settings(body="fake"), factory(["Sure. [do: look_around]"]))

    text = out.getvalue()
    assert "Nova: Sure." in text
    assert "(look pan" in text and "(stop)" in text


def test_wire_gives_the_mind_an_arbiter_only_with_a_body():
    bus, world, out = EventBus(), World(), io.StringIO()
    assert awake.wire(factory(["Hi."]), None, bus, world, out).arbiter is None
    assert awake.wire(factory(["Hi."]), FakeBody(), bus, world, out).arbiter is not None


def test_listening_session_speaks_through_the_mouth():
    spoken = []

    class Mouth:
        def speak(self, text):
            spoken.append(text)

    class Parts:
        make_body = staticmethod(lambda *args: None)
        make_ears = staticmethod(lambda *args: Ears())
        make_mouth = staticmethod(lambda *args: Mouth())
        start_direction = staticmethod(lambda *args: False)

    class Ears:
        def listen(self):
            time.sleep(5)

    out = io.StringIO()

    awake.run(scripted(["hello", "/quit"]), out, Settings(body="none", listen=True), factory(["Hi Alex."]), Parts)

    assert spoken == ["Hi Alex."]
    assert "Nova: Hi Alex." in out.getvalue()

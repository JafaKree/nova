from nova import events
from nova.events import Event, EventBus, is_stop


def test_events_come_off_in_order():
    bus = EventBus()
    bus.put(Event(events.TICK))
    bus.put(Event(events.SOUND, data={"direction": 10}))

    assert bus.get(timeout=0).kind == events.TICK
    assert bus.get(timeout=0).kind == events.SOUND
    assert bus.get(timeout=0) is None


def test_urgent_is_set_while_speech_is_waiting():
    bus = EventBus()
    bus.put(Event(events.TICK))
    assert not bus.urgent.is_set()

    bus.put(Event(events.SPEECH, data={"text": "hi"}))
    assert bus.urgent.is_set()

    bus.get(timeout=0)
    assert bus.urgent.is_set()
    bus.get(timeout=0)
    assert not bus.urgent.is_set()


def test_events_carry_a_time():
    assert Event(events.TICK, at=5.0).at == 5.0
    assert Event(events.TICK).at > 0


def test_watchers_see_each_event_as_it_is_put():
    bus = EventBus()
    seen = []
    bus.watch(seen.append)

    bus.put(Event(events.STOP))

    assert [e.kind for e in seen] == [events.STOP]


def test_is_stop():
    assert is_stop(Event(events.SPEECH, data={"text": "stop"}))
    assert is_stop(Event(events.SPEECH, data={"text": "Nova, stop."}))
    assert is_stop(Event(events.STOP))
    assert not is_stop(Event(events.SPEECH, data={"text": "don't stop the music"}))

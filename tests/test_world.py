from nova import events
from nova.events import Event
from nova.world import World


class Clock:
    def __init__(self, now: float = 100.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def test_speech_is_remembered_as_last_heard():
    world = World(Clock())
    world.apply(Event(events.SPEECH, data={"text": "hello"}, at=99.0))

    s = world.snapshot()
    assert s.last_heard == "hello"
    assert s.age(s.last_heard_at) == 1.0


def test_people_come_and_go():
    world = World(Clock())
    world.apply(Event(events.PERSON_SEEN, data={"name": "Alex", "x": 0.1, "size": 0.2}, at=100.0))
    assert world.snapshot().people_present == {"Alex"}
    assert "Alex" in world.summary()

    world.apply(Event(events.PERSON_LOST, data={"name": "Alex"}, at=101.0))
    assert world.snapshot().people_present == frozenset()
    assert world.snapshot().person is None


def test_unknown_person_is_mentioned_without_a_name():
    world = World(Clock())
    world.apply(Event(events.PERSON_SEEN, data={"name": None, "x": 0.0}, at=100.0))

    assert "don't know" in world.summary()


def test_sound_obstacle_and_battery():
    world = World(Clock())
    world.apply(Event(events.SOUND, data={"direction": -45, "loud": True}, at=100.0))
    world.apply(Event(events.OBSTACLE, data={"distance": 0.2}, at=100.0))
    world.apply(Event(events.BATTERY, data={"volts": 11.8}, at=100.0))

    s = world.snapshot()
    assert s.sound.direction == -45 and s.sound.loud
    assert s.obstacle_m == 0.2
    assert "11.8 V" in world.summary()


def test_summary_is_empty_when_nothing_is_known():
    assert World(Clock()).summary() == ""


def test_summary_mentions_a_running_behavior():
    world = World(Clock())
    world.set(behavior="follow", goal="Jordan")

    assert "follow Jordan" in world.summary()


def test_reserved_vision_and_place_lines_show_up_when_set():
    world = World(Clock())
    world.set(seen="A mug is on the desk.", place="You are in the kitchen.")

    assert "mug" in world.summary() and "kitchen" in world.summary()

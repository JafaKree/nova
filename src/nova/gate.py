"""The salience gate: which events are worth waking the mind for.

Fixed rules with cooldowns. Being spoken to always gets through. Other events
pass only if their kind (and subject) hasn't come through recently, and not
more often than `min_gap` seconds overall, so Nova doesn't chatter.
Everything else still updates the world state and can still drive reflexes;
the gate only decides what the language model hears about.
"""

from dataclasses import dataclass

from nova import events
from nova.events import Event

LOW_BATTERY_V = 10.5


@dataclass(frozen=True)
class Attention:
    priority: int
    stimulus: str | None


@dataclass(frozen=True)
class Rule:
    priority: int
    cooldown: float


RULES = {
    events.SPEECH: Rule(100, 0),
    events.BATTERY: Rule(70, 900),
    events.PERSON_SEEN: Rule(60, 600),
    events.SOUND: Rule(40, 60),
    events.BEHAVIOR_DONE: Rule(30, 0),
    events.TICK: Rule(10, 0),
}


class Gate:
    def __init__(self, min_gap: float = 20.0) -> None:
        self.min_gap = min_gap
        self._last: dict[tuple[str, str], float] = {}
        self._last_spontaneous: float | None = None

    def check(self, event: Event) -> Attention | None:
        rule = RULES.get(event.kind)
        if rule is None:
            return None
        if event.kind == events.SPEECH:
            text = event.data.get("text", "").strip()
            return Attention(rule.priority, None) if text else None
        stimulus = describe(event)
        if stimulus is None:
            return None
        key = (event.kind, str(event.data.get("name", "")))
        last = self._last.get(key)
        if last is not None and event.at - last < rule.cooldown:
            return None
        if self._last_spontaneous is not None and event.at - self._last_spontaneous < self.min_gap:
            return None
        self._last[key] = event.at
        self._last_spontaneous = event.at
        return Attention(rule.priority, stimulus)


def describe(event: Event) -> str | None:
    """Put an event into words for the mind, or None if it isn't worth a thought."""
    d = event.data
    if event.kind == events.PERSON_SEEN:
        name = d.get("name")
        return f"{name} just came into view." if name else "Someone you don't recognise just came into view."
    if event.kind == events.SOUND:
        return f"A sudden loud noise came from {side(d['direction'])}." if d.get("loud") else None
    if event.kind == events.BATTERY:
        volts = float(d["volts"])
        return f"Your battery is low ({volts:.1f} V)." if volts < LOW_BATTERY_V else None
    if event.kind == events.BEHAVIOR_DONE:
        return f"You finished '{d['behavior']}': {d.get('result', 'done')}."
    if event.kind == events.TICK:
        minutes = round(float(d.get("quiet_s", 0)) / 60)
        return f"It has been quiet for about {minutes} minutes. You may do something, or nothing."
    return None


def side(direction: float) -> str:
    """Words for a direction in degrees: 0 is straight ahead, positive is to the right."""
    d = (direction + 180) % 360 - 180
    if abs(d) <= 30:
        return "straight ahead"
    if abs(d) >= 135:
        return "behind you"
    return "your right" if d > 0 else "your left"

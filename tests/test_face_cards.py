from datetime import datetime

from nova.face.cards import (
    BatteryCard,
    ClockCard,
    NoteCard,
    OfflineCard,
    TimerCard,
    VolumeCard,
)
from nova.face.shapes import Arc, Label


def texts(shapes):
    return [s.text for s in shapes if isinstance(s, Label)]


def test_clock_shows_time_and_date():
    shown = texts(ClockCard(datetime(2026, 3, 4, 7, 5)).shapes(0))

    assert "07:05" in shown
    assert "Wednesday 04 March" in shown


def test_timer_counts_down_and_finishes():
    card = TimerCard(ends_at=100, total=300, label="Tea")

    assert "1:35" in texts(card.shapes(5))
    assert "Done" in texts(card.shapes(120))
    assert sum(isinstance(s, Arc) for s in card.shapes(120)) == 1


def test_note_wraps_long_text_into_at_most_four_lines():
    card = NoteCard("Alex said the parcel from Acme will arrive after lunch, so keep the door clear today please", "Note")
    lines = texts(card.shapes(0))

    assert lines[0] == "Note"
    assert 2 <= len(lines) - 1 <= 4


def test_battery_turns_red_when_low():
    low = [s.color for s in BatteryCard(10).shapes(0) if isinstance(s, Label) and s.text == "10%"]
    ok = [s.color for s in BatteryCard(80).shapes(0) if isinstance(s, Label) and s.text == "80%"]

    assert low != ok


def test_meter_clamps_out_of_range_values():
    assert "100%" in texts(VolumeCard(140).shapes(0))
    assert "0%" in texts(VolumeCard(-5).shapes(0))


def test_offline_card_explains_itself():
    assert "Can't reach my brain" in texts(OfflineCard().shapes(0))

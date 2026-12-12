"""Spots "remember that ..." and "forget ..." and splits a fact into subject and detail."""

import re
from dataclasses import dataclass

FLAGS = re.IGNORECASE | re.DOTALL
_LEAD = r"^\s*(?:(?:hey|ok|okay)\s+)?(?:nova[\s,]+)?(?:please\s+)?"
REMEMBER = re.compile(_LEAD + r"remember\s+(?:that\s+)?(?P<text>.+)$", FLAGS)
FORGET = re.compile(_LEAD + r"forget\s+(?:that\s+|about\s+)?(?P<text>.+)$", FLAGS)
LINKING_WORDS = re.compile(
    r"\b(?:is|are|was|were|has|have|had|likes?|loves?|hates?|lives?|works?|needs?|"
    r"prefers?|wants?|keeps?|goes|go|belongs?|owns?|uses?|drinks?|eats?|takes?|gets?|"
    r"comes?|sleeps?|should|will|can|must)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Command:
    action: str
    text: str


def parse_command(said: str) -> Command | None:
    for action, pattern in (("remember", REMEMBER), ("forget", FORGET)):
        match = pattern.match(said)
        if match:
            text = " ".join(match["text"].split()).rstrip(".!? ")
            if action == "remember" and text.lower().startswith("to "):
                return None
            return Command(action, text)
    return None


def split_fact(text: str) -> tuple[str, str] | None:
    link = next((m for m in LINKING_WORDS.finditer(text) if m.start() > 0), None)
    if link:
        subject, detail = text[: link.start()], text[link.start() :]
    else:
        subject, _, detail = text.partition(" ")
    subject, detail = subject.strip(" ,"), detail.strip(" ,")
    return (subject, detail) if subject and detail else None

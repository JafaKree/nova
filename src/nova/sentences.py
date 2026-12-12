"""Regroups streamed text into whole sentences, so speech can start early."""

import re
from collections.abc import Iterable, Iterator

SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")


def sentences(pieces: Iterable[str]) -> Iterator[str]:
    """Regroup streamed text pieces into whole sentences, so speech can start early."""
    buffer = ""
    for piece in pieces:
        buffer += piece
        *done, buffer = SENTENCE_END.split(buffer)
        yield from (s.strip() for s in done if s.strip())
    if buffer.strip():
        yield buffer.strip()

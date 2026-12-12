"""How Nova weighs her memories: match, freshness and use for recall; when learned ones expire."""

import math
from datetime import datetime

FRESH_DAYS = 90
EXPIRE_DAYS = 90


def score(match: float, last_touched: str, uses: int, now: datetime) -> float:
    """Higher is better. `match` is the full-text match strength (positive).

    A fact's weight halves over its first FRESH_DAYS untouched, never below
    half, and grows gently with every time it was useful.
    """
    days = max((now - datetime.fromisoformat(last_touched)).days, 0)
    freshness = 0.5 + 0.5 / (1 + days / FRESH_DAYS)
    return match * freshness * (1 + 0.1 * math.log1p(uses))


def replaces(old_subject: str, old_detail: str, subject: str, detail: str) -> bool:
    """A new fact replaces an old one about the same subject saying the same kind of thing.

    "Alex's mug | is red" replaces "Alex's mug | is the blue one";
    "Jordan | likes coffee" does not replace "Jordan | is the user's sister".
    """
    if old_subject.casefold() != subject.casefold() or old_detail == detail:
        return False
    return old_detail.split()[0].casefold() == detail.split()[0].casefold()

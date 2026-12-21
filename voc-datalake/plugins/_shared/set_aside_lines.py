"""The lines a run row gives the items SQS refused and the base set aside or dropped (base_ingestor.py
``_send_or_set_aside``), within the cap the row keeps.

An ingestor that keeps its own run errors (web reviews) or carries warnings across parts (app reviews) lists them with
its other lines, up to its cap. A set-aside line that does not fit is counted, never left out unseen: the last line
kept says how many, in the base's own words (``more_set_aside``, as ``BaseIngestor._set_aside_lines``); each is in the
run's log. Other lines past the cap are left out as before.
"""
import re
from collections.abc import Sequence

#: A set-aside or dropped item's line, as the base words it (``<id>: set aside, SQS refused it (<code>)...``).
_SET_ASIDE_LINE = re.compile(r": (?:set aside|dropped), SQS refused it \(")


def is_set_aside_line(line: str) -> bool:
    """Whether *line* is the base's line of an item set aside or dropped."""
    return _SET_ASIDE_LINE.search(line) is not None


def set_aside_left_out(lines: Sequence[str]) -> int:
    """How many of *lines* are set-aside lines (the ones a cap leaves out are counted)."""
    return sum(1 for line in lines if is_set_aside_line(line))


def more_set_aside(count: int) -> str:
    """The last line of a row that left *count* set-aside lines out."""
    return f"and {count} more set aside (in the run's log)"


def listed(lines: Sequence[str], cap: int, unlisted: int = 0) -> list[str]:
    """*lines* as a row of at most *cap* lines keeps them. When set-aside lines are left out (*unlisted* already, or
    cut here), the last line kept says how many (``more_set_aside``); otherwise the first *cap*, as before."""
    if len(lines) <= cap and not unlisted:
        return list(lines)
    left_out = unlisted + set_aside_left_out(lines[cap - 1:])
    if not left_out:
        return list(lines[:cap])
    return [*lines[:cap - 1], more_set_aside(left_out)]

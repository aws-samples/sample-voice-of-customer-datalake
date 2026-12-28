"""voc-retention: the engineering actors walk's late pass, for runs that race an erasure (8.00.00, G71; TENETS.md D5).

The actors walk (engineering_actors.py) reads each scope's runs month by month, each run once. Two races were left
(7.500.00): a run under way read clean on which the person then acts on a prefix the walk had passed, and a run started
after the walk had listed its month. Either could keep the person past a job that read complete. So each scope's walk
now ends with a late pass, read-only, before the next scope:

- the walk notes when it began in the scope (``since``, the clock to the second, as a runs list row's sort key keeps a
  run's start: ``RUN#<started_at>#<run>``);
- each run under way it read to its end naming nobody, started before ``since``, is noted for the late pass
  (``recheck``, their list rows' sort keys, at most ``MAX_RECHECK``; past that ``recheck_over``);
- once its months are read, the late pass reads again each noted run, then every run its runs lists hold that started
  at or after ``since`` (the months from ``since``'s to the clock's, each listing's Query held to sort keys after
  ``RUN#<since>``), each as a run under way is read: its META, then its walked prefixes, never written; the first that
  names the person (or cites one of their erased reviews) counts it in ``engineering_runs_under_way``, so the job reads
  not complete (``engineering_runs_complete: false``) and the erasure is submitted again once those runs have ended,
  which then reaches them as any ended run. A run under way the main pass finds naming the person, started after
  ``since``, is counted by the late pass alone, so it counts once. More than ``MAX_RECHECK`` runs under way read clean
  in one scope count one run under way on their own (the job asks for a rerun rather than leave them unread).

What is left: a run read clean by the late pass itself on which the person acts before the job ends (its window is the
late pass's own length, a page of META and prefix reads per run, not the whole walk's), and a run started after the
late pass listed its last month. A part carried from before 8.00.00 has no ``since``: that scope's late pass is skipped
(once, across the deploy).
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any, Final

from jobs.retention.item_walk import RECHECK
from shared.timestamps import UTC_SECOND_FORMAT

__all__ = ['KEYS', 'LATE', 'MAX_RECHECK', 'RECHECK', 'RECHECK_OVER', 'SINCE', 'after_since', 'checked',
           'listing_condition', 'noted_clean', 'stamp', 'start']

#: The part's late-pass keys (the module docstring).
SINCE: Final = 'since'
LATE: Final = 'late'
RECHECK_OVER: Final = 'recheck_over'
KEYS: Final = frozenset({SINCE, LATE, RECHECK, RECHECK_OVER})
#: The most runs under way read clean one scope's late pass reads again (a page of the walk's own).
MAX_RECHECK: Final = 100
#: A walk's start as a runs list row's sort key spells a run's (engineering/runtime/runs.py ``runlist_key``).
_STAMP: Final = re.compile(r'\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z')
_STAMP_FORMAT: Final = UTC_SECOND_FORMAT


def stamp(clock: Callable[[], datetime]) -> str:
    """Now, as a runs list row's sort key spells a run's start."""
    return clock().strftime(_STAMP_FORMAT)


def _floor(part: Mapping[str, Any]) -> str:
    return f'RUN#{part[SINCE]}'


def after_since(part: Mapping[str, Any]) -> bool:
    """Whether the part's first listed run started at or after the walk began in its scope (the late pass reads it)."""
    return SINCE in part and bool(part['runs']) and str(part['runs'][0]) > _floor(part)


def noted_clean(part: Mapping[str, Any]) -> dict[str, Any]:
    """The part with its first listed run (under way, read to its end naming nobody) noted for the late pass: unless
    the late pass reads it anyway (one started after ``since``, or the late pass itself), or the scope has no
    ``since``; past ``MAX_RECHECK``, marked over."""
    if SINCE not in part or part.get(LATE) or after_since(part):
        return dict(part)
    noted = list(part.get(RECHECK, []))
    if len(noted) >= MAX_RECHECK:
        return {**part, RECHECK_OVER: True}
    return {**part, RECHECK: [*noted, part['runs'][0]]}


def start(part: Mapping[str, Any]) -> tuple[dict[str, Any] | None, bool]:
    """Once a scope's months are read: the part that starts its late pass (the noted runs first, then ``since``'s
    month's runs list) and whether runs under way read clean were past ``MAX_RECHECK``; ``(None, False)`` when there is
    none (the late pass is done, or the scope has no ``since``)."""
    if SINCE not in part or part.get(LATE):
        return None, False
    rest = {name: value for name, value in part.items() if name not in (RECHECK, RECHECK_OVER)}
    # ``since``'s month, never past the month the main pass ended in (the clock's: one clock reads both).
    month = min(str(part[SINCE])[:7], str(part['month']))
    late = {**rest, LATE: True, 'runs': list(part.get(RECHECK, [])), 'month': month, 'from': None, 'listed': False,
            'stage': 0, 'at': None}
    return late, part.get(RECHECK_OVER) is True


def listing_condition(part: Mapping[str, Any]) -> tuple[str | None, dict[str, str]]:
    """The runs list Query's sort-key condition: in the late pass, the rows after ``RUN#<since>``; else none."""
    if not part.get(LATE):
        return None, {}
    return '#sk > :sk', {':sk': _floor(part)}


def checked(carried: Mapping[str, Any], listed: re.Pattern[str], error: str) -> dict[str, Any]:
    """The late-pass keys of a carried part, checked (ValueError(``error``) otherwise): ``since`` a stamp, ``late`` and
    ``recheck_over`` true only, ``late`` only with ``since``, ``recheck`` at most ``MAX_RECHECK`` list rows' sort keys
    (``listed``)."""
    out: dict[str, Any] = {}
    if SINCE in carried:
        since = carried[SINCE]
        if not isinstance(since, str) or not _STAMP.fullmatch(since):
            raise ValueError(error)
        out[SINCE] = since
    for flag in (LATE, RECHECK_OVER):
        if flag in carried:
            if carried[flag] is not True:
                raise ValueError(error)
            out[flag] = True
    if LATE in out and SINCE not in out:
        raise ValueError(error)
    if RECHECK in carried:
        noted = carried[RECHECK]
        if not isinstance(noted, list) or len(noted) > MAX_RECHECK or not all(
                isinstance(sk, str) and listed.fullmatch(sk) for sk in noted):
            raise ValueError(error)
        out[RECHECK] = list(noted)
    return out

"""A key's Kiro models listing as the runtime reads it back (7.615.00, slice D2b-2): what ``harness.py kiro-models``
printed in the listing's VM, read again in the runtime Lambda (engineering/runtime/kiro_models_run.py). Out of
harness/kiro_listing.py, which runs only in the image, so each module is read where it runs: this one by the
runtime, that one in the MicroVM. Standard library only.

A name is kept only in Kiro's shape (kiro_pin's spelling: lower case, digits, dots and dashes), since names reach the
agents table and the Registry; a reason only in kiro_listing.py's own words (voc-eval2's 10:52: never a text that
merely fits a character class), and the output itself is never kept.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Final

__all__ = ['NAME', 'Listing', 'printed_listing', 'unread']

#: A Kiro model's name (the cards' schema holds their defaults to the same).
NAME: Final = re.compile(r'[a-z0-9][a-z0-9.-]{0,63}')

#: The reasons ``kiro-models`` may print: exactly kiro_listing.py's own (``read_listing``, ``list_models``), the
#: numbers and the pin's version their only variable parts.
_UNREAD: Final = re.compile(
    r'not JSON|not a list of models|a model with no name|no model listed|a name off its shape|'
    r'the key could not be read|kiro-cli took too long|kiro-cli exited -?[0-9]{1,4}|'
    r'not the pinned kiro-cli [0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}')


@dataclass(frozen=True)
class Listing:
    """The models a key lists, in its order, or none and why (``unread``: '' when read)."""

    models: tuple[str, ...]
    unread: str


def unread(why: str) -> Listing:
    """A listing of nothing, and why."""
    return Listing(models=(), unread=why)


def printed_listing(exit_code: int, output: str, *, timed_out: bool = False) -> Listing:
    """What ``harness.py kiro-models`` printed (its last line, ``{models, unread}``): the names in Kiro's shape only,
    the reason in kiro_listing.py's own words only; anything else is unread."""
    if timed_out:
        return unread('the listing took too long')
    if exit_code != 0:
        return unread(f'the listing exited {exit_code}')
    lines = [line for line in str(output).splitlines() if line.strip()]
    try:
        printed = json.loads(lines[-1]) if lines else None
    except ValueError:
        printed = None
    if not isinstance(printed, dict) or not isinstance(printed.get('models'), list):
        return unread('the listing printed no answer')
    reason = printed.get('unread')
    if reason:
        return unread(reason if isinstance(reason, str) and _UNREAD.fullmatch(reason) else 'not read')
    names = printed['models']
    if not names or not all(isinstance(name, str) and NAME.fullmatch(name) for name in names):
        return unread('a name off its shape' if names else 'no model listed')
    return Listing(models=tuple(dict.fromkeys(names)), unread='')

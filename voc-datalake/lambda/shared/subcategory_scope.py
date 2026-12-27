"""A feedback selection's subcategory pairs (8.00.00): an agent's ``scope.subcategories`` carried to the persona,
research and document jobs, so a step reads what the agent's scope declares, never the whole category.

A selection names its ``categories`` (each read whole) and, beside them, ``subcategories``: ``[{category, name}]``.
A category a pair names is read only for the subcategories its pairs list; a category no pair names stays whole
(shared/item_filters.py ``ItemFilters.subcategory_pairs``, which every job read applies to each row). The pairs'
categories are among the selection's ``categories`` (the partitions the read walks): a pair alone names nothing to
read.

No import of shared/api.py (which imports shared/feedback.py, a reader of this module): its caps are restated here and
held equal by test_subcategory_scope.py.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from shared.exceptions import ValidationError

#: The most pairs a selection holds (= shared/api.py ``MAX_SELECTION_ENTRIES``).
MAX_PAIRS: Final = 100
#: The longest category or subcategory name a pair holds (= shared/api.py ``MAX_SELECTION_ENTRY_CHARS``).
MAX_PAIR_TEXT_CHARS: Final = 256
#: A pair's two keys.
PAIR_KEYS: Final = frozenset({'category', 'name'})


def _pair(entry: object) -> tuple[str, str] | None:
    """``(category, name)`` of a well-formed pair: exactly those two keys, each a non-empty string within the cap."""
    if not isinstance(entry, Mapping) or frozenset(entry) != PAIR_KEYS:
        return None
    category, name = entry.get('category'), entry.get('name')
    if not isinstance(category, str) or not isinstance(name, str):
        return None
    if not (0 < len(category) <= MAX_PAIR_TEXT_CHARS and 0 < len(name) <= MAX_PAIR_TEXT_CHARS):
        return None
    return category, name


def validate_subcategory_pairs(value: object, field: str) -> list[dict[str, str]]:
    """The pairs a request or an execution input carries, de-duplicated in order; absent or null is ``[]`` (no
    subcategory narrows the categories).

    Raises:
        ValidationError: for a value that is no list, more than ``MAX_PAIRS`` entries, or an entry that is not
            ``{category, name}`` of non-empty strings within ``MAX_PAIR_TEXT_CHARS`` characters.
    """
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValidationError(f'{field} must be a list of {{category, name}} objects, got {type(value).__name__}')
    if len(value) > MAX_PAIRS:
        raise ValidationError(f'{field} must hold at most {MAX_PAIRS} entries')
    pairs: list[dict[str, str]] = []
    for entry in value:
        pair = _pair(entry)
        if pair is None:
            raise ValidationError(f'{field} entries must be {{category, name}}, each a non-empty string of at most '
                                  f'{MAX_PAIR_TEXT_CHARS} characters')
        as_dict = {'category': pair[0], 'name': pair[1]}
        if as_dict not in pairs:
            pairs.append(as_dict)
    return pairs


def subcategory_selection(body: Mapping[str, object]) -> dict[str, list[dict[str, str]]]:
    """``{'subcategories': pairs}`` of a persona or research request (or a research's execution input), checked by
    ``validate_subcategory_pairs``; ``{}`` when it names none, so a request that names none keeps the shape it had."""
    pairs = validate_subcategory_pairs(body.get('subcategories'), 'subcategories')
    return {'subcategories': pairs} if pairs else {}


def stored_subcategory_pairs(value: object) -> tuple[tuple[str, str], ...]:
    """The pairs a stored selection holds (validated when it was stored: ``validate_subcategory_pairs``), as
    ``ItemFilters.subcategory_pairs``; a value that is no list holds none, and an entry that is no pair is skipped."""
    if not isinstance(value, list):
        return ()
    pairs: list[tuple[str, str]] = []
    for entry in value:
        pair = _pair(entry)
        if pair is not None and pair not in pairs:
            pairs.append(pair)
    return tuple(pairs)

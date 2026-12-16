"""DynamoDB values as JSON-safe Python.

``plain`` turns what boto3 reads (Decimal numbers, string/number sets) into
values ``json.dumps`` and the Lambda runtime accept: a whole Decimal becomes an
int, any other a float; a set becomes a sorted list; every mapping key a str.
``shared.api.decimal_default`` (Decimal → always float) is a different rule on
purpose and stays separate.
"""
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from typing import Any, TypeGuard


def _sorted_members(members: list[Any]) -> list[Any]:
    """A set's members in a stable order (natural order; insertion order when not comparable)."""
    try:
        return sorted(members)
    except TypeError:
        return members


def item_key(item: Mapping[str, Any]) -> dict[str, str]:
    """The ``{pk, sk}`` key of a stored item (as strings)."""
    return {'pk': str(item['pk']), 'sk': str(item['sk'])}


def is_whole(value: object) -> TypeGuard[int]:
    """Whether ``value`` is a whole number as a JSON body or ``plain`` gives it: an int, never a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def as_count(value: object) -> int:
    """A stored counter as an int (DynamoDB hands back a Decimal); 0 for anything that is not a number."""
    return int(value) if isinstance(value, int | Decimal) and not isinstance(value, bool) else 0


def finite_number_in(value: object) -> Decimal | None:
    """The finite number a stored TEXT value spells (``' 0.6 '`` is 0.6), or None for anything else: a non-string, or
    text that is not a finite number (``'n/a'``, ``'NaN'``, ``'Infinity'``, ``''``).

    The one rule for a number a replay stored as text (#600): the aggregator's ``_image_score`` and Problem Analysis
    (``shared/problem_aggregation.py``) read a text ``sentiment_score`` through it."""
    if not isinstance(value, str):
        return None
    try:
        parsed = Decimal(value.strip())
    except InvalidOperation:
        return None
    return parsed if parsed.is_finite() else None


def plain(value: Any) -> Any:
    """``value`` with every Decimal, set, tuple and mapping made JSON-safe, recursively."""
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, Mapping):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [plain(v) for v in value]
    if isinstance(value, set | frozenset):
        return _sorted_members([plain(v) for v in value])
    return value

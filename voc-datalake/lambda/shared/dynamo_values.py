"""DynamoDB values as JSON-safe Python.

``plain`` turns what boto3 reads (Decimal numbers, string/number sets) into
values ``json.dumps`` and the Lambda runtime accept: a whole Decimal becomes an
int, any other a float; a set becomes a sorted list; every mapping key a str.
``shared.api.decimal_default`` (Decimal → always float) is a different rule on
purpose and stays separate.

The small readers below take one stored (or JSON) value as its type, or a neutral value when it is not: a count, a
text, a trimmed text, a non-empty text, a text among a set, a mapping, a list of strings, a list of mappings, a
pattern's match.
"""
import re
from collections.abc import Collection, Mapping
from decimal import Decimal
from typing import Any, Final, TypeGuard

from boto3.dynamodb.types import DYNAMODB_CONTEXT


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


def json_count(value: object) -> int:
    """A count as JSON holds it: a non-negative int (never a bool); 0 for anything else."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0


def value_at(row: Mapping[str, Any], path: tuple[str, ...]) -> object:
    """The value at ``path`` of ``row`` (None where a step is missing or not a map)."""
    value: object = row
    for name in path:
        value = value.get(name) if isinstance(value, Mapping) else None
    return value


def as_text(item: Mapping[str, Any], field: str) -> str:
    """A stored item's string attribute; '' when it is missing or not a string."""
    value = item.get(field)
    return value if isinstance(value, str) else ''


def text_field(item: Mapping[str, Any], field: str) -> str | None:
    """A stored item's string attribute (an empty one too); None when it is missing or not a string."""
    value = item.get(field)
    return value if isinstance(value, str) else None


def mapping_or_empty(value: object) -> Mapping[str, Any]:
    """A stored value as a mapping; {} when it is not one."""
    return value if isinstance(value, Mapping) else {}


def string_list(value: object) -> list[str]:
    """A stored list's string members, in order; [] when it is not a list."""
    return [member for member in value if isinstance(member, str)] if isinstance(value, list) else []


def dict_entries(value: object) -> list:
    """The dict members of a stored list (anything else, or a non-list, is dropped)."""
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def mapping_list(value: object) -> list[Mapping[str, Any]]:
    """A stored list's mapping members, in order; [] when it is not a list."""
    return [member for member in value if isinstance(member, Mapping)] if isinstance(value, list) else []


def matches_text(value: object, pattern: re.Pattern[str]) -> bool:
    """Whether a stored value is a string that ``pattern`` matches at its start (``re.match``)."""
    return isinstance(value, str) and pattern.match(value) is not None


def text_in(value: object, allowed: Collection[str]) -> TypeGuard[str]:
    """Whether a stored (or model-given) value is a string among ``allowed``: text only, so an unhashable list or
    object is never looked up in a set."""
    return isinstance(value, str) and value in allowed


def text_or_none(value: object) -> str | None:
    """A stored value as a non-empty string; None when it is missing, empty or not a string."""
    return value if isinstance(value, str) and value else None


def trimmed_text(item: Mapping[str, Any], field: str) -> str:
    """A mapping's string ``field``, trimmed; '' when it is missing or not a string."""
    value = item.get(field)
    return value.strip() if isinstance(value, str) else ''


#: The sizes a DynamoDB N number can hold: 0, or from 1E-130 up to 9.99...E+125 (38 nines), either sign.
N_SMALLEST: Final = Decimal('1E-130')
N_LARGEST: Final = Decimal('9.9999999999999999999999999999999999999E+125')


def finite_number_in(value: object) -> Decimal | None:
    """The number a stored TEXT value spells (``' 0.6 '`` is 0.6) when a DynamoDB N could hold it, or None for anything
    else: a non-string, text that is no number (``'n/a'``, ``'NaN'``, ``'Infinity'``, ``''``), a number past N's
    range (``'1E200'``, ``'1E400'``, ``'1E-400'``), or one boto3 would refuse to send (more than 38 significant digits,
    or a zero with an exponent past N's, ``'0E-200'``).

    The one rule for a number a replay stored as text (#600): the aggregator's ``image_score`` (shared/counter_dimensions.py) and Problem Analysis
    (``shared/problem_aggregation.py``) read a text ``sentiment_score`` through it. It parses with boto3's own
    ``DYNAMODB_CONTEXT`` (which refuses a rounded, clamped, overflowing or underflowing value) and holds the result to
    N's documented sizes. That is the bound both readers need: DynamoDB refuses an operand outside it, and inside it a
    float sum of scores stays finite for any count a table could hold (it would take more than 10**182 of the largest;
    two of ``'1E308'``, inside float's range, sum to infinity)."""
    if not isinstance(value, str):
        return None
    try:
        parsed = DYNAMODB_CONTEXT.create_decimal(value.strip())
    except ArithmeticError:   # the context's traps: Clamped, Overflow, Inexact, Rounded, Underflow
        return None
    if not parsed.is_finite() or (not parsed.is_zero() and not N_SMALLEST <= parsed.copy_abs() <= N_LARGEST):
        return None
    return parsed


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

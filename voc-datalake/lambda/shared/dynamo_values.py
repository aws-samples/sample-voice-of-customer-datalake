"""DynamoDB values as JSON-safe Python.

``plain`` turns what boto3 reads (Decimal numbers, string/number sets) into
values ``json.dumps`` and the Lambda runtime accept: a whole Decimal becomes an
int, any other a float; a set becomes a sorted list; every mapping key a str.
``shared.api.decimal_default`` (Decimal → always float) is a different rule on
purpose and stays separate.
"""
from collections.abc import Mapping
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


#: The sizes a DynamoDB N number can hold: 0, or from 1E-130 up to 9.99...E+125 (38 nines), either sign.
N_SMALLEST: Final = Decimal('1E-130')
N_LARGEST: Final = Decimal('9.9999999999999999999999999999999999999E+125')


def finite_number_in(value: object) -> Decimal | None:
    """The number a stored TEXT value spells (``' 0.6 '`` is 0.6) when a DynamoDB N could hold it, or None for anything
    else: a non-string, text that is no number (``'n/a'``, ``'NaN'``, ``'Infinity'``, ``''``), a number past N's
    range (``'1E200'``, ``'1E400'``, ``'1E-400'``), or one boto3 would refuse to send (more than 38 significant digits,
    or a zero with an exponent past N's, ``'0E-200'``).

    The one rule for a number a replay stored as text (#600): the aggregator's ``_image_score`` and Problem Analysis
    (``shared/problem_aggregation.py``) read a text ``sentiment_score`` through it. It parses with boto3's own
    ``DYNAMODB_CONTEXT`` (which refuses a rounded, clamped, overflowing or underflowing value) and holds the result to
    N's documented sizes. That is the bound both readers need: DynamoDB refuses an operand outside it, and inside it a
    float sum of any number of scores stays finite (two of ``'1E308'``, inside float's range, would sum to infinity)."""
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

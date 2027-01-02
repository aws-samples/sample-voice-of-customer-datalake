"""A ``CategoryScope`` as a DynamoDB ``FilterExpression``, for scoped item walks.

The metrics API's item path walks ``gsi1-by-date`` day by day under a soft cap on
the rows it keeps. Filtering the caller's scope only AFTER the walk made that cap
count every category: a viewer restricted to one category of a 17,000-review
workspace had the walk stop after 5,000 rows of mostly other categories, so their
all-time total was a third of the truth. Pushing the scope into the query keeps
the cap (and ``max_matched``) counting only rows the caller may see.

The expression is an optimisation of what is READ, never the policy: every caller
still runs ``category_access.filter_items`` on the result, so a row the expression
lets through (or a scope too large to express) is dropped there. It admits at least
what the policy admits, never less. An explicit source grant also admits a source by
its name's key, so it is pushed down only with the stored names that key to a granted
id (``source_names``: the scope's counted sources, ``shared.source_erasure.counted_sources``);
without them, or past ``MAX_IN_OPERANDS``, it is not pushed down (``_source_condition``).
"""

from __future__ import annotations

from collections.abc import Iterable

from boto3.dynamodb.conditions import Attr, ConditionBase

from shared.category_access import FALLBACK_CATEGORY, CategoryScope
from shared.source_keys import source_key_or_name

# DynamoDB accepts at most 100 operands in one IN comparison; a larger list is
# left to the in-memory filter rather than split into OR'd INs.
MAX_IN_OPERANDS = 100


def admits_nothing(scope: CategoryScope) -> bool:
    """True when no item can pass ``scope`` (no category, or an empty source grant)."""
    no_category = not scope.categories_all and not scope.categories
    no_source = scope.source_allow is not None and not scope.source_allow
    return no_category or no_source


def _category_condition(scope: CategoryScope) -> ConditionBase | None:
    # One operand is kept free for the '' an uncategorised 'other' item may carry.
    if scope.categories_all or not scope.categories or len(scope.categories) >= MAX_IN_OPERANDS:
        return None
    names = sorted(scope.categories)
    if FALLBACK_CATEGORY not in scope.categories:
        return Attr('category').is_in(names)
    # An item with no (or an empty) category reads as 'other' (`item_category`).
    return Attr('category').is_in([*names, '']) | Attr('category').not_exists()


def _granted_forms(allow: frozenset[str], source_names: Iterable[str]) -> list[str]:
    """The ``source_platform`` values a grant admits among ``source_names``, with the granted ids: each id, and each
    stored name that is a granted id or keys to one (shared/source_keys.py, ``admits_source``'s rule), sorted."""
    keyed = {name for name in source_names if name in allow or source_key_or_name(name) in allow}
    return sorted(allow | keyed)


def _source_condition(scope: CategoryScope, source_names: Iterable[str] | None) -> ConditionBase | None:
    # An explicit grant admits a source by its name's key as well (shared/source_keys.py, a scraper's `Shop Reviews`
    # under the grant `shop_reviews`), which no IN of the granted ids alone can name. It is pushed down only with the
    # scope's stored names (`source_names`), as the ids plus every name keying to one; without them (None: the read
    # failed or was not made) it is not pushed, and past DynamoDB's 100 IN operands it is left to `filter_items` too.
    # A name first stored after `source_names` was read is not read until they are read again (the accepted cost).
    # A restriction is pushed: what its IN lets through under another form of a restricted name, `filter_items` drops.
    if scope.source_allow is not None:
        if source_names is None or not scope.source_allow:
            return None
        forms = _granted_forms(scope.source_allow, source_names)
        return Attr('source_platform').is_in(forms) if len(forms) <= MAX_IN_OPERANDS else None
    deny = sorted(scope.source_deny)
    return ~Attr('source_platform').is_in(deny) if 0 < len(deny) <= MAX_IN_OPERANDS else None


def scope_filter(scope: CategoryScope | None, source_names: Iterable[str] | None = None) -> ConditionBase | None:
    """The condition admitting only rows ``scope`` may see; None when nothing is pushed down.

    ``source_names`` (the scope's stored ``source_platform`` values) lets an explicit source grant be pushed down;
    without it only the category rule and a source restriction are."""
    if scope is None or scope.all:
        return None
    return combine(_category_condition(scope), _source_condition(scope, source_names))


def combine(*conditions: ConditionBase | None) -> ConditionBase | None:
    """AND the given conditions, skipping None; None when all are None."""
    present = [condition for condition in conditions if condition is not None]
    if not present:
        return None
    combined = present[0]
    for condition in present[1:]:
        combined = combined & condition
    return combined

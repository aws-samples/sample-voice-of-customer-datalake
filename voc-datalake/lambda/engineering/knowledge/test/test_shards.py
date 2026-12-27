"""A map step's budget holds at least one item, for at least one second."""
from __future__ import annotations

import pytest

from engineering.knowledge.shards import Budget


@pytest.mark.parametrize('budget', [{'history_window': 0}, {'pr_page': 0}, {'max_seconds': 0}])
def test_a_budget_holds_at_least_one_item(budget: dict[str, int]) -> None:
    with pytest.raises(ValueError, match='at least one item'):
        Budget(**budget)


def test_the_default_budget_is_the_documented_one() -> None:
    assert Budget() == Budget(history_window=50, pr_page=20, max_seconds=20 * 60)

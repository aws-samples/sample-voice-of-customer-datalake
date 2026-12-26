"""The administrators' reads' pure rules: a page's events ranges and the scorecards' store versions and labels."""
from __future__ import annotations

from engineering.skills.store import MAX_PAGE
from engineering.skills.views import event_spans, store_label, store_versions


def test_a_pages_numbers_are_read_in_ranges_of_at_most_a_page_each() -> None:
    assert event_spans([20, 3, 1, 2]) == [(1, 20)]
    assert event_spans([1, 2, 152, 302, 400]) == [(1, 2), (152, 152), (302, 400)]
    assert event_spans([1, MAX_PAGE, MAX_PAGE + 1]) == [(1, MAX_PAGE), (MAX_PAGE + 1, MAX_PAGE + 1)]
    assert event_spans([]) == []


def test_a_scorecards_label_is_the_one_a_session_records_for_that_store_version() -> None:
    """8.00.00: a launch resolves a store version (skills/resolve.py), so a card reads its label, never a shipped one."""
    assert (store_label('fixer', '', 3), store_label('fixer', 'conn-harbor', 3)) == ('fixer@3', 'fixer@conn-harbor/3')


def test_the_default_scorecards_are_the_version_the_scope_runs_and_those_before_it() -> None:
    assert (store_versions(7), store_versions(2), store_versions(0)) == ([7, 6, 5, 4, 3], [2, 1], [])

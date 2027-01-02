"""shared/project_scope.py: the projects' switch row and whether it is current (7.100.00, 3h-S0).

A row is current only when it is complete, the review registries' backfill marker is complete, and the row names that
marker (``marker_at`` equal to the marker's ``completed_at``). No row, a malformed row, a row of an older check
version, no marker (an ``--unmark``, the marker's reset on a rollback, a restore that brought the row back without
it), an incomplete marker, or a re-backfilled marker the row does not name is not current. The row's Lambda reader,
``projects_switched``, was removed in 8.00.00 (G277: no Lambda reads the row); the operator's scripts read the two
rows themselves (scripts/projects/switch_projects.py).
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

import pytest

from shared import project_scope
from shared.test.moto_tables import REVIEW_REGISTRIES_MARKER

ROW: dict[str, Any] = {**project_scope.SWITCH_KEY, 'switched_at': '2026-11-27T12:00:00+00:00', 'release': '7.99.0',
                       'projects_checked': 12, 'steps': 1, 'marker_at': REVIEW_REGISTRIES_MARKER['completed_at'],
                       'check': 1, 'applied_by': 'arn:aws:iam::111122223333:role/Operator'}


def test_the_row_for_the_current_marker_is_current():
    assert project_scope.switch_row_current(dict(ROW), dict(REVIEW_REGISTRIES_MARKER)) is True


def test_the_row_has_exactly_these_attributes():
    assert sorted(project_scope.SWITCH_ATTRIBUTES) == sorted(ROW)
    assert project_scope.switch_row('2026-11-27T12:00:00+00:00', '7.99.0', 12, 1, ROW['marker_at'],
                                    ROW['applied_by']) == ROW


def test_no_row_is_not_current():
    assert project_scope.switch_row_current(None, dict(REVIEW_REGISTRIES_MARKER)) is False


@pytest.mark.parametrize('marker', [None, {}, 'marked'])
def test_a_row_without_the_marker_is_not_current(marker):
    """An --unmark, the marker's reset on a rollback below 7.48.00, or a restore that brought the row back alone."""
    assert project_scope.switch_row_current(dict(ROW), marker) is False


def test_a_row_for_an_older_marker_is_not_current():
    """A re-backfill (an unmark, then --apply) writes a new marker: the row is stale until the check runs again."""
    marker = {**REVIEW_REGISTRIES_MARKER, 'completed_at': '2026-12-01T00:00:00+00:00'}
    assert project_scope.switch_row_current(dict(ROW), marker) is False


@pytest.mark.parametrize('broken', [{'release': '7.47.0'}, {'completed_at': None}, {'projects_found': None}])
def test_a_row_with_an_incomplete_marker_is_not_current(broken):
    marker = {name: value for name, value in {**REVIEW_REGISTRIES_MARKER, **broken}.items() if value is not None}
    assert project_scope.switch_row_current(dict(ROW), marker) is False


@pytest.mark.parametrize('broken', [
    {'switched_at': None}, {'switched_at': 'yesterday'}, {'switched_at': '2026-11-27T12:00:00'},
    {'release': None}, {'release': '7.100'}, {'release': '7.47.9'},
    {'projects_checked': None}, {'projects_checked': -1}, {'projects_checked': '12'}, {'projects_checked': True},
    {'projects_checked': Decimal('1.5')},
    {'steps': None}, {'steps': 0}, {'steps': False},
    {'marker_at': None}, {'marker_at': 'yesterday'},
    {'check': None}, {'check': 0}, {'check': '1'}, {'check': True},
    {'applied_by': None}, {'applied_by': ''}, {'applied_by': 7},
    {'note': 'by hand'},
])
def test_a_malformed_row_is_not_current(broken):
    item = {name: value for name, value in {**ROW, **broken}.items() if value is not None}
    assert project_scope.switch_row_complete(item) is False
    assert project_scope.switch_row_current(item, dict(REVIEW_REGISTRIES_MARKER)) is False


def test_a_later_check_version_is_accepted():
    assert project_scope.switch_row_complete({**ROW, 'check': project_scope.CHECK_VERSION + 1}) is True


@pytest.mark.parametrize('key', [{'pk': 'DOCSHARE_IDS'}, {'sk': 'META'}, {'pk': 'WS#ws_x#PROJECTS_SWITCH'}])
def test_a_row_under_another_key_is_not_a_switch_row(key):
    assert project_scope.switch_row_complete({**ROW, **key}) is False


def test_numbers_as_dynamodb_answers_them_are_counts():
    assert project_scope.switch_row_complete(
        {**ROW, 'projects_checked': Decimal(12), 'steps': Decimal(1), 'check': Decimal(1)}) is True


@pytest.mark.parametrize('row', [None, 'switched', [ROW], {}])
def test_what_is_not_a_row_is_not_complete(row):
    assert project_scope.switch_row_complete(row) is False


def test_no_lambda_reader_is_left():
    """G277 (8.00.00): the row's Lambda reader is gone; the module exports the row and its two checks only."""
    assert not hasattr(project_scope, 'projects_switched')
    assert set(project_scope.__all__) == {'MARKER_AT', 'SWITCH_KEY', 'switch_row', 'switch_row_complete',
                                          'switch_row_current'}

"""The brief's dated launches (8.00.00, G231; briefing/launches.py): the scope's public projects' decisions launched in
the window reach the release watch (``ctx.extra['launches']``), never a private project's, another scope's, an
undated decision or another document type (moto-backed)."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from typing import Any, Final

import pytest
from moto import mock_aws

from briefing.launches import scope_launches
from shared.release_watch import CARD_RECENT_DAYS, release_window
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

TODAY: Final = date(2026, 12, 20)
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def _project(table: Any, project_id: str, *, visibility: str | None = 'public', prefix: str = '') -> None:
    """A live project: its registry row (the scope's ``PROJECT_IDS``) and its ``META``."""
    table.put_item(Item={'pk': f'{prefix}PROJECT_IDS', 'sk': project_id})
    meta = {'pk': f'{prefix}PROJECT#{project_id}', 'sk': 'META', 'project_id': project_id}
    table.put_item(Item=meta if visibility is None else {**meta, 'visibility': visibility})


def _decision(table: Any, project_id: str, doc_id: str, launched_at: str | None, *, prefix: str = '',
              document_type: str = 'decision') -> None:
    decision = {'verdict': 'pursue', **({'launched_at': launched_at} if launched_at else {})}
    table.put_item(Item={'pk': f'{prefix}PROJECT#{project_id}', 'sk': f'DOC#{doc_id}', 'document_id': doc_id,
                         'document_type': document_type, 'title': f'Launch {doc_id}', 'decision': decision})


@pytest.fixture
def projects() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('projects')


def test_a_public_projects_launch_in_the_window_is_one(projects):
    _project(projects, 'p1')
    _decision(projects, 'p1', 'd1', '2026-12-15')
    assert scope_launches(projects, workspace=None, today=TODAY, days=CARD_RECENT_DAYS) == [
        {'id': 'd1', 'label': 'Launch d1', 'day': '2026-12-15'}]


def test_an_unowned_legacy_project_reads_public(projects):
    _project(projects, 'p1', visibility=None)
    _decision(projects, 'p1', 'd1', '2026-12-15')
    assert [launch['id'] for launch in scope_launches(projects, workspace=None, today=TODAY, days=14)] == ['d1']


def test_a_private_projects_launch_never_reaches_the_shared_brief(projects):
    _project(projects, 'p1', visibility='private')
    _decision(projects, 'p1', 'd1', '2026-12-15')
    assert scope_launches(projects, workspace=None, today=TODAY, days=14) == []


def test_an_old_an_undated_and_a_non_decision_document_are_not_launches(projects):
    _project(projects, 'p1')
    _decision(projects, 'p1', 'old', '2026-11-01')
    _decision(projects, 'p1', 'undated', None)
    _decision(projects, 'p1', 'custom', '2026-12-15', document_type='custom')
    _decision(projects, 'p1', 'future', '2026-12-25')
    assert scope_launches(projects, workspace=None, today=TODAY, days=14) == []


def test_a_workspace_reads_its_own_projects_only(projects):
    _project(projects, 'p1')
    _decision(projects, 'p1', 'deployment', '2026-12-15')
    _project(projects, 'p2', prefix=f'WS#{WS}#')
    _decision(projects, 'p2', 'mine', '2026-12-16', prefix=f'WS#{WS}#')
    launches = scope_launches(projects, workspace=WorkspaceScope(WS), today=TODAY, days=14)
    assert [launch['id'] for launch in launches] == ['mine']


def test_without_a_projects_table_there_are_none():
    assert scope_launches(None, workspace=None, today=TODAY, days=14) == []


def test_a_cards_window_is_the_days_its_watch_reads():
    assert release_window('2026-12-10', 14, 6) == {'window_from': '2026-11-26', 'window_to': '2026-12-15'}
    assert release_window('2026-12-20', 14, 0) == {'window_from': '2026-12-06', 'window_to': '2026-12-20'}

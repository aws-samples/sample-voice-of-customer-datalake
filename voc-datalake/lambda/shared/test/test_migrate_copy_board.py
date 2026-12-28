"""``scripts/workspaces/migrate_copy.py board``: M2's copy of the deployment's prioritization board into default
(docs/multi-workspace.md, the row families' "Prioritization"), against moto (DynamoDB and KMS).

The family ``board`` in voc-aggregates, one partition (``PRIORITIZATION``): each row (``ROW#{row}``: a project's
documents), each ballot (``BALLOT#{row}#user:{sub}`` signed in, ``#anon:{id}`` a room's), the scoring setup
(``CONFIG``) and the legacy scores (``SCORES``). Each moves to ``WS#{d}#PRIORITIZATION`` with every attribute as it is
(a row keeps its project and document ids, as the projects step keeps them; ``config_version`` stays the next
edit's base). Default's hard delete sweeps that partition whole and the erasure by email walks default's board, so
no row is listed. A row form the partition does not have refuses the step. The script is loaded by path."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from types import SimpleNamespace
from typing import Any, cast

import pytest

from shared.test.migrate_scripts import (
    copied,
    copy_deployment,
    defaults_rows_to_m1,
    migrate_copy_script,
    rows_by_key,
    step_runner,
)

HOLDER = 'migration-m2-board1'
STEP = 'board'
BOARD = 'PRIORITIZATION'
PROJECT = 'proj_1'
ROWS = [
    {'pk': BOARD, 'sk': 'ROW#row_proj_1_default', 'row_id': 'row_proj_1_default', 'project_id': 'proj_1',
     'document_ids': ['doc_1'], 'is_default': True, 'first_ballot_at': '2026-11-01T09:00:00+00:00', 'ballot_writes': 3},
    {'pk': BOARD, 'sk': 'BALLOT#row_proj_1_default#user:sub-ada', 'row_id': 'row_proj_1_default',
     'reviewer': 'user:sub-ada', 'impact': 4, 'notes': 'worth it'},
    {'pk': BOARD, 'sk': 'BALLOT#row_proj_1_default#anon:b0a1', 'row_id': 'row_proj_1_default', 'reviewer': 'anon:b0a1',
     'voting_session': 'vs_1', 'impact': 3},
    {'pk': BOARD, 'sk': 'CONFIG', 'axes': [{'id': 'impact', 'weight': 1}], 'config_version': 4,
     'updated_by': 'ada', 'updated_by_sub': 'sub-ada'},
    {'pk': BOARD, 'sk': 'SCORES', 'scores': {'doc_9': 3}},
]
#: Not this step's: a room vote's session (voting_sessions, TTL) and another aggregates family's row.
LEFT = [
    {'pk': 'VOTING_SESSION', 'sk': 'SESSION#vs_1', 'ttl': 1767225600},
    {'pk': 'SETTINGS#brand', 'sk': 'config', 'name': 'Acme'},
]


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _claimed_deployment(script, rows: list[dict[str, Any]]) -> Iterator[SimpleNamespace]:
    """A fixture's body (``yield from``): voc-aggregates holding ``rows``, default holding the board's project (the
    projects step ran: its claim names default)."""
    deployments = copy_deployment(script, rows)
    dep = next(deployments)
    dep.store = replace(dep.store, project_claim=lambda project: dep.ws if project == PROJECT else None)
    yield dep
    next(deployments, None)


@pytest.fixture
def deployment(script):
    """voc-aggregates holding the board and two rows of other families, its project claimed by default."""
    yield from _claimed_deployment(script, [*ROWS, *LEFT])


_run = step_runner(STEP, HOLDER)


def _copies(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return {key: row for key, row in rows_by_key(dep.aggregates).items() if key[0] == f'WS#{dep.ws}#{BOARD}'}


def test_a_dry_run_counts_the_family_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.aggregates)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report.get('outcome'), report.get('families')) == ('ready', 'would_copy',
                                                                                 {'board': len(ROWS)})
    assert rows_by_key(deployment.aggregates) == before


def test_every_row_ballot_and_the_setup_move_to_defaults_board_as_they_are(script, deployment):
    copied(_run(script, deployment.store))
    copies = _copies(deployment)
    assert set(copies) == {(f'WS#{deployment.ws}#{BOARD}', row['sk']) for row in ROWS}
    config = copies[f'WS#{deployment.ws}#{BOARD}', 'CONFIG']
    assert (config['config_version'], config['axes']) == (4, [{'id': 'impact', 'weight': 1}])
    row = copies[f'WS#{deployment.ws}#{BOARD}', 'ROW#row_proj_1_default']
    assert (row['project_id'], row['document_ids'], row['ballot_writes']) == ('proj_1', ['doc_1'], 3)
    room = copies[f'WS#{deployment.ws}#{BOARD}', 'BALLOT#row_proj_1_default#anon:b0a1']
    assert (room['voting_session'], room['impact']) == ('vs_1', 3)  # a room's ballot keeps the board's scores whole
    assert all((row['pk'], row['sk']) in rows_by_key(deployment.aggregates) for row in [*ROWS, *LEFT])


def test_a_rerun_writes_nothing_twice(script, deployment):
    _run(script, deployment.store)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': f'MIGRATION#voc-aggregates#{STEP}'})
    families = _run(script, deployment.store)['families']
    assert (families['board']['copied'], families['board']['already']) == (0, len(ROWS))


def test_default_s_hard_delete_sweeps_and_the_erasure_walks_the_one_partition_of_every_copy(script, deployment):
    """jobs/workspace_delete/sweeps.py ``PARTITION_FAMILIES['board']`` sweeps ``WS#{d}#PRIORITIZATION`` whole, and the
    erasure by email (jobs/retention/board_ballots.py ``_board_page``) queries a workspace's board at
    ``scoped_pk(scope, PRIORITIZATION_PK)``: every copy is in that one partition. The erasure's own tests run it on a
    workspace's board; a room's ``display_name`` it reaches in neither scope (the CHANGELOG's D5 gap)."""
    from jobs.workspace_delete.sweeps import PARTITION_FAMILIES
    from shared.prioritization_keys import PRIORITIZATION_PK
    from shared.scoped_keys import scoped_pk
    from shared.ws_repo import WorkspaceScope

    _run(script, deployment.store)
    scope = WorkspaceScope(deployment.ws)
    swept = set(PARTITION_FAMILIES['board'](cast(Any, type('Ctx', (), {'scope': scope})())))
    pks = {pk for pk, _sk in _copies(deployment)}
    assert pks <= swept
    assert pks == {scoped_pk(scope, PRIORITIZATION_PK)}


@pytest.mark.parametrize(('sk', 'reason'), [
    ('OTHER', 'unknown_board_row'),
    ('ROW#', 'unknown_board_row'),
    ('ROW#row_9', 'unknown_board_row'),  # a row naming no project (every row is a project's)
    ('BALLOT#row_1', 'malformed_ballot'),
    ('BALLOT#row_1#member:sub-ada', 'malformed_ballot'),
    ('BALLOT#row#1#user:sub-ada', 'malformed_ballot'),  # a row id with '#', as ROW#row#1 is refused
])
@pytest.mark.parametrize('apply', [True, False])
def test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write(script, deployment, sk, reason, apply):
    deployment.aggregates.put_item(Item={'pk': BOARD, 'sk': sk})
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'board'), report
    assert _copies(deployment) == {}


@pytest.mark.parametrize('apply', [True, False])
def test_a_board_row_holding_an_index_attribute_refuses_the_step(script, deployment, apply):
    """No board writer sets a ``gsi*`` attribute (voc-aggregates has no such index): a row holding one was not the
    board's."""
    deployment.aggregates.put_item(Item={'pk': BOARD, 'sk': 'ROW#row_2', 'gsi1pk': 'SOMETHING'})
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'index_not_placed'), report
    assert _copies(deployment) == {}


@pytest.mark.parametrize('fixture', [
    {'verification_fixture_id': 'vf_1'},  # the fixture provider's marker (shared/project_writes.py)
    {'project_id': 'proj_vf_0123456789abcdef01234567'},  # a fixture project's id, as the projects step refuses
])
@pytest.mark.parametrize('apply', [True, False])
def test_a_verification_fixtures_board_row_refuses_the_step_as_the_projects_step_does(script, deployment, fixture,
                                                                                     apply):
    deployment.aggregates.put_item(Item={'pk': BOARD, 'sk': 'ROW#row_vf', **fixture})
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'verification_fixture_project'), report
    assert _copies(deployment) == {}


def test_the_copies_are_defaults_rows_to_m1(script, deployment):
    _run(script, deployment.store)
    assert defaults_rows_to_m1(script, 'voc-aggregates', _copies(deployment))


@pytest.mark.parametrize('claim', [None, 'ws_another', ''],
                         ids=['no-claim', 'another-workspace', 'a-claim-naming-none'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_row_whose_project_default_does_not_hold_refuses_the_step_before_any_write(script, deployment, claim,
                                                                                      apply):
    """A row is a project's: one naming a project whose claim does not name default (the projects step not run for
    it, or the project another workspace's) refuses, named, rather than copy a row default's board would not show."""
    deployment.aggregates.put_item(Item={'pk': BOARD, 'sk': 'ROW#row_proj_2_default', 'row_id': 'row_proj_2_default',
                                         'project_id': 'proj_2', 'document_ids': []})
    claims = {PROJECT: deployment.ws, 'proj_2': claim}
    report = _run(script, replace(deployment.store, project_claim=claims.get), apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'row_project_missing'), report
    assert _copies(deployment) == {}


def test_the_step_run_before_the_projects_step_refuses(script, deployment):
    """No project of the board claimed by default yet: the step refuses on its first row, nothing written."""
    report = _run(script, replace(deployment.store, project_claim=lambda _project: None))
    assert (report['status'], report.get('reason')) == ('refused', 'row_project_missing'), report
    assert _copies(deployment) == {}


def test_the_real_store_reads_the_claim_the_projects_step_puts(script, monkeypatch):
    """No stub: migrate_copy.py's store over moto with voc-projects named, as a deployment holding projects has it
    (no projects table in the environment, as in the operator's shell). With no claim the step refuses; once the
    store's own ``put_claim`` (the projects step's) claims the board's project for default, it copies."""
    monkeypatch.delenv('PROJECTS_TABLE', raising=False)
    deployments = copy_deployment(script, ROWS, tables={'voc-projects': []})
    dep = next(deployments)
    try:
        refused = _run(script, dep.store)
        assert (refused['status'], refused.get('reason')) == ('refused', 'row_project_missing'), refused
        assert dep.store.put_claim(PROJECT, dep.ws, '2026-12-07T09:00:00+00:00')
        copied(_run(script, dep.store))
        assert len(_copies(dep)) == len(ROWS)
    finally:
        next(deployments, None)


# ── (8.00.00, G164) The ballots' own partition moves with the board ────────────────────────────────────────────────

BALLOTS = 'PRIORITIZATION_BALLOTS'
OWN_BALLOTS = [
    {'pk': BALLOTS, 'sk': 'BALLOT#row_proj_1_default#user:sub-bo', 'row_id': 'row_proj_1_default',
     'reviewer': 'user:sub-bo', 'impact': 2},
    {'pk': BALLOTS, 'sk': 'MOVED', 'moved_at': '2026-12-28T09:00:00+00:00'},
]


@pytest.fixture
def moved_deployment(script):
    """The board as an 8.00.00 deployment holds it once its ballots moved: rows and setup in ``PRIORITIZATION``, the
    ballots and the done marker in ``PRIORITIZATION_BALLOTS``."""
    board = [row for row in ROWS if not str(row['sk']).startswith('BALLOT#')]
    yield from _claimed_deployment(script, [*board, *OWN_BALLOTS, *LEFT])


def test_the_ballots_partition_and_its_marker_move_to_defaults_as_they_are(script, moved_deployment):
    copied(_run(script, moved_deployment.store))
    copies = {key: row for key, row in rows_by_key(moved_deployment.aggregates).items()
              if key[0] == f'WS#{moved_deployment.ws}#{BALLOTS}'}
    assert set(copies) == {(f'WS#{moved_deployment.ws}#{BALLOTS}', row['sk']) for row in OWN_BALLOTS}
    assert copies[f'WS#{moved_deployment.ws}#{BALLOTS}', 'MOVED']['moved_at'] == '2026-12-28T09:00:00+00:00'


@pytest.mark.parametrize('sk', ['ROW#row_proj_1_default', 'CONFIG', 'OTHER'])
def test_a_row_the_ballots_partition_does_not_hold_refuses_the_step(script, moved_deployment, sk):
    moved_deployment.aggregates.put_item(Item={'pk': BALLOTS, 'sk': sk, 'project_id': PROJECT})
    report = _run(script, moved_deployment.store, apply=False)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'unknown_board_row',
                                                                              'board'), report

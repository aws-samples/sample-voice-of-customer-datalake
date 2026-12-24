"""A workspace's Radar reviews under voc-retention (Radar's brand claims, R2; docs/multi-workspace.md).

Since R1 (7.336.00) a workspace's review of one of its own Radar brands can be stored in its own Radar
(``WS#{ws}#RADAR#{brand}#ITEMS#{month}``, its dedupe marker ``WS#{ws}#RADARID#{brand}`` and an inline raw copy under
``ws/{ws}/raw/``). R2 lets the erasures and the windows reach them as they reach a workspace's feedback:

* the deployment's erasure of a person (by email) reaches every workspace's Radar reviews of that person, and the
  deployment's own; an erasure by author stays the deployment's (a display name is no person across scopes);
* a job that names a workspace reaches that workspace's Radar reviews only, never another's or the deployment's of
  the same review id;
* each deleted review goes with its own marker (never the deployment's of the same review) and its own raw copy;
* each workspace whose Radar review went gets its own Radar version bumped; a workspace's job never bumps the
  deployment's.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import ConditionExpressionBuilder

from jobs.retention import handler, lineage, radar_walk, runs
from jobs.retention.test.conftest import BUCKET, days_ago, erasure_job
from jobs.retention.test.test_named_workspace_erasure import _job as _workspace_job
from jobs.retention.test.test_project_erasure import STAMP, _list_workspace, projects_env  # noqa: F401 - a fixture
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, WS_TWO
from shared import radar_store, retention
from shared.data_version import radar_version_key
from shared.project_keys import project_pk, project_type_pk
from shared.project_writes import create_workspace_project
from shared.test.source_profile_fixtures import put_moved_windows
from shared.ws_repo import WorkspaceScope, WorkspaceTable

JANE_EMAIL: Final = 'jane@example.com'
JANE: Final = 'Jane Doe'
BRAND: Final = 'rival'
FEEDBACK_ID: Final = 'r1'


def _store(aws: dict[str, Any], ws: str | None, *, email: str = JANE_EMAIL, author: str = JANE,
           feedback_id: str = FEEDBACK_ID, date: str | None = None) -> dict[str, Any]:
    """One Radar review (by default the same id in every scope) in ``ws``'s Radar (the deployment's with None),
    stored by the processor's own writer, with an inline raw copy under that scope's raw root; the stored row."""
    scope = None if ws is None else WorkspaceScope(ws)
    root = 'raw' if ws is None else f'ws/{ws}/raw'
    raw = f'{root}/web/2026/01/01/{feedback_id}/0123456789abcdef.json'
    aws['s3'].put_object(Bucket=BUCKET, Key=raw, Body=b'{"author": "Jane"}')
    date = date or days_ago(1)
    review = {'feedback_id': feedback_id, 'source_id': feedback_id, 'source_platform': 'web', 'date': date,
              'source_created_at': date, 'author': author, 'metadata': {'email': email},
              's3_raw_uri': f's3://{BUCKET}/{raw}', 'category': 'delivery', 'sentiment_label': 'negative'}
    stored = radar_store.radar_item(review, BRAND, 'Rival', workspace=scope)
    assert radar_store.store_item(aws['radar'], BRAND, stored, workspace=scope)
    return stored


def _present(aws: dict[str, Any], stored: dict[str, Any]) -> bool:
    return 'Item' in aws['radar'].get_item(Key={'pk': stored['pk'], 'sk': stored['sk']})


def _marker(aws: dict[str, Any], ws: str | None) -> bool:
    pk = f'RADARID#{BRAND}' if ws is None else f'WS#{ws}#RADARID#{BRAND}'
    return 'Item' in aws['radar'].get_item(Key={'pk': pk, 'sk': FEEDBACK_ID})


def _raw(aws: dict[str, Any], stored: dict[str, Any]) -> bool:
    """Whether any version of the review's raw copy is left."""
    key = str(stored['s3_raw_uri']).removeprefix(f's3://{BUCKET}/')
    return bool(aws['s3'].list_object_versions(Bucket=BUCKET, Prefix=key).get('Versions'))


def _version(aws: dict[str, Any], ws: str | None) -> bool:
    return 'Item' in aws['radar'].get_item(Key=radar_version_key(None if ws is None else WorkspaceScope(ws)))


# ── The deployment's erasure of a person ─────────────────────────────────────────────────────────────────────────

def test_the_deployments_erasure_by_email_reaches_every_scopes_radar_review_and_marker(aws, worker_context):
    reviews = {ws: _store(aws, ws) for ws in (None, WS, WS_TWO)}
    result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', JANE_EMAIL, legal_basis=BASIS), worker_context)
    assert (result['status'], result['deleted_radar_items']) == ('completed', 3)
    assert [ws for ws, stored in reviews.items() if _present(aws, stored) or _marker(aws, ws)] == []


def test_the_deployments_erasure_by_email_takes_a_workspace_reviews_raw_copy(aws, worker_context):
    stored = _store(aws, WS)
    handler.handle_event(erasure_job(aws, JOB_ID, 'email', JANE_EMAIL, legal_basis=BASIS), worker_context)
    assert _raw(aws, stored) is False


def test_the_deployments_erasure_by_author_leaves_the_workspaces_radar_reviews(aws, worker_context):
    deployment, workspace = _store(aws, None), _store(aws, WS)
    result = handler.handle_event(erasure_job(aws, JOB_ID, 'author', JANE, legal_basis=BASIS), worker_context)
    assert result['deleted_radar_items'] == 1
    assert (_present(aws, deployment), _present(aws, workspace), _marker(aws, WS)) == (False, True, True)


def test_the_deployments_erasure_bumps_each_reached_workspaces_radar_version(aws, worker_context):
    _store(aws, WS)
    handler.handle_event(erasure_job(aws, JOB_ID, 'email', JANE_EMAIL, legal_basis=BASIS), worker_context)
    assert (_version(aws, WS), _version(aws, WS_TWO)) == (True, False)


def test_the_deployments_erasure_of_a_workspaces_review_only_leaves_the_deployments_radar_version(aws, worker_context):
    _store(aws, WS)
    handler.handle_event(erasure_job(aws, JOB_ID, 'email', JANE_EMAIL, legal_basis=BASIS), worker_context)
    assert _version(aws, None) is False


def test_the_job_counts_the_workspaces_radar_reviews_apart(aws, worker_context):
    for ws in (None, WS, WS_TWO):
        _store(aws, ws)
    result = handler.handle_event(erasure_job(aws, JOB_ID, 'email', JANE_EMAIL, legal_basis=BASIS), worker_context)
    assert (result['deleted_radar_items'], result[retention.WORKSPACE_RADAR_COUNTER]) == (3, 2)


def _erase_watching_lineage(aws: dict[str, Any], context: Any) -> tuple[Any, Any]:
    """Erase Jane by email with a deployment persona citing the review id; the deployment's and the workspaces'
    lineage steps, watched."""
    aws['projects'].put_item(Item={'pk': 'PROJECT_IDS', 'sk': 'p1', 'created_at': 'x'})
    aws['projects'].put_item(Item={'pk': 'PROJECT#p1', 'sk': 'META', 'gsi1pk': 'TYPE#PROJECT', 'gsi1sk': 'x'})
    aws['projects'].put_item(Item={'pk': 'PROJECT#p1', 'sk': 'PERSONA#a', 'input_feedback_ids': [FEEDBACK_ID]})
    with patch.object(lineage, 'deployment_step', wraps=lineage.deployment_step) as deployment, \
            patch.object(lineage, 'workspace_step', wraps=lineage.workspace_step) as workspaces:
        handler.handle_event(erasure_job(aws, JOB_ID, 'email', JANE_EMAIL, legal_basis=BASIS), context)
    return deployment, workspaces


def _workspace_persona(aws: dict[str, Any], ws: str) -> dict[str, str]:
    """A listed workspace's project, as its create writes it, with a persona citing the review id; the persona's key."""
    scope, project_id = WorkspaceScope(ws), f'proj_{ws[-6:]}'
    _list_workspace(aws, ws, f'Team {ws[-4:]}')
    create_workspace_project(aws['projects'], {
        'pk': project_pk(project_id, workspace=scope), 'sk': 'META', 'project_id': project_id,
        'name': 'Checkout', 'gsi1pk': project_type_pk(workspace=scope), 'gsi1sk': STAMP, 'created_at': STAMP},
        workspace=scope)
    key = {'pk': project_pk(project_id, workspace=scope), 'sk': 'PERSONA#per_1'}
    aws['projects'].put_item(Item={**key, 'persona_id': 'per_1', 'input_feedback_ids': [FEEDBACK_ID]})
    return key


@pytest.mark.usefixtures('projects_env')
def test_a_workspaces_radar_review_is_looked_up_in_its_own_workspaces_projects_only(aws, worker_context):
    _store(aws, WS)
    own, other = _workspace_persona(aws, WS), _workspace_persona(aws, WS_TWO)
    deployment, workspaces = _erase_watching_lineage(aws, worker_context)
    deployment.assert_not_called()
    workspaces.assert_called()
    cited = {name: aws['projects'].get_item(Key=key)['Item']['input_feedback_ids']
             for name, key in (('own', own), ('other', other), ('deployment', {'pk': 'PROJECT#p1', 'sk': 'PERSONA#a'}))}
    assert cited == {'own': [], 'other': [FEEDBACK_ID], 'deployment': [FEEDBACK_ID]}


# ── A retention window ───────────────────────────────────────────────────────────────────────────────────────────

def test_a_window_deletes_a_workspaces_old_radar_review_with_its_marker_and_raw_copy(aws, worker_context):
    old, recent = _store(aws, WS, date=days_ago(400)), _store(aws, WS, feedback_id='r2')
    put_moved_windows(aws['aggregates'], [{'id': 'web', 'retention_days': 30}])
    result = handler.handle_event({'mode': 'retention'}, worker_context)
    assert (result['status'], result['deleted_radar_items'], result[retention.WORKSPACE_RADAR_COUNTER]) == (
        'completed', 1, 1)
    assert (_present(aws, old), _raw(aws, old), _present(aws, recent)) == (False, False, True)
    assert 'Item' not in aws['radar'].get_item(Key={'pk': f'WS#{WS}#RADARID#{BRAND}', 'sk': FEEDBACK_ID})
    assert (_version(aws, WS), _version(aws, None)) == (True, False)


# ── Across a hand-over ───────────────────────────────────────────────────────────────────────────────────────────

def test_an_invocation_after_a_hand_over_bumps_only_what_it_deleted_and_the_counts_carry(aws, worker_context):
    """A hand-over carrying one workspace Radar review deleted already; this invocation deletes the deployment's."""
    _store(aws, None)
    bumps: list[str | None] = []
    real = handler.bump_radar_version

    def bump(table: Any, scope: WorkspaceScope | None = None) -> bool:
        bumps.append(None if scope is None else scope.ws)
        return real(table, scope)

    run = {**runs.new_run({}, 'erase'), 'deleted_radar_items': 1, retention.WORKSPACE_RADAR_COUNTER: 1}
    event = {**erasure_job(aws, JOB_ID, 'email', JANE_EMAIL, legal_basis=BASIS), 'run': runs.carried_state(run)}
    with patch.object(handler, 'bump_radar_version', side_effect=bump):
        second = handler.handle_event(event, worker_context)
    assert (second['deleted_radar_items'], second[retention.WORKSPACE_RADAR_COUNTER]) == (2, 1)
    # Only the deployment's review went in this invocation: its version alone, never the workspace's again.
    assert bumps == [None]
    assert handler._deleted_anything(second) is True


@pytest.mark.parametrize(('deleted', 'of_workspaces', 'owed'), [(1, 1, False), (2, 1, True), (1, 0, True)])
def test_only_the_deployments_radar_reviews_owe_the_deployments_lineage(deleted, of_workspaces, owed):
    run = {'deleted_items': 0, 'deleted_radar_items': deleted, retention.WORKSPACE_RADAR_COUNTER: of_workspaces}
    assert handler._deleted_anything(run) is owed


# ── A job that names a workspace ─────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(('field', 'value'), [('author', JANE), ('email', JANE_EMAIL)])
def test_a_workspaces_job_reaches_its_own_radar_review_only(aws, worker_context, field, value):
    reviews = {ws: _store(aws, ws) for ws in (None, WS, WS_TWO)}
    result = handler.handle_event(_workspace_job(aws, field, value), worker_context)
    assert (result['status'], result['deleted_radar_items']) == ('completed', 1)
    assert {ws: _present(aws, stored) for ws, stored in reviews.items()} == {None: True, WS: False, WS_TWO: True}
    assert {ws: _marker(aws, ws) for ws in reviews} == {None: True, WS: False, WS_TWO: True}
    assert (_raw(aws, reviews[WS]), _raw(aws, reviews[None]), _raw(aws, reviews[WS_TWO])) == (False, True, True)


def test_a_workspaces_job_bumps_its_own_radar_version_and_never_the_deployments(aws, worker_context):
    _store(aws, WS)
    handler.handle_event(_workspace_job(aws, 'author', JANE), worker_context)
    assert (_version(aws, WS), _version(aws, None), _version(aws, WS_TWO)) == (True, False, False)


def test_a_workspaces_job_never_scans_voc_radar(aws, worker_context):
    _store(aws, None)
    _store(aws, WS)
    real = handler._scan_page

    def scan(table: Any, condition: Any, cursor: Any) -> dict:
        # (its feedback may fall back to a Scan: this workspace's META names no created_at, item_walk.py)
        if table.name == handler.RADAR_TABLE:
            raise AssertionError('a workspace job scanned voc-radar')
        return real(table, condition, cursor)

    with patch.object(handler, '_scan_page', side_effect=scan):
        result = handler.handle_event(_workspace_job(aws, 'author', JANE), worker_context)
    assert (result['status'], result['deleted_radar_items']) == ('completed', 1)


# ── The owner walk (radar_walk.py) ───────────────────────────────────────────────────────────────────────────────

def _walk_all(aws: dict[str, Any], ws: str, page_size: int) -> tuple[list[dict[str, Any]], int]:
    """Every page of ``ws``'s owner walk for Jane, each read from the last one's cursor; the reviews, the pages."""
    page = radar_walk.owned_review_pages(aws['radar'], WorkspaceScope(ws), retention.erase_filter(
        'author', JANE, None, retention.STORE_RADAR, WorkspaceScope(ws)), page_size)
    found, cursor = [], None
    for pages in range(1, 50):
        answer = page(cursor)
        found.extend(answer['Items'])
        cursor = answer.get('LastEvaluatedKey')
        if cursor is None:
            return found, pages
    raise AssertionError('the walk did not end')


def test_the_walk_reads_each_own_review_partition_page_by_page_and_nothing_else(aws):
    mine = [_store(aws, WS, feedback_id=feedback_id, date=date)
            for feedback_id, date in (('r1', days_ago(1)), ('r2', days_ago(1)), ('r3', days_ago(45)))]
    _store(aws, WS, feedback_id='r4', author='John Roe')
    _store(aws, WS_TWO)
    _store(aws, None)
    found, pages = _walk_all(aws, WS, page_size=1)
    assert sorted((row['pk'], row['sk']) for row in found) == sorted((row['pk'], row['sk']) for row in mine)
    # Two month partitions: every row after the first resumed from its own row key or its partition's start.
    assert len({row['pk'] for row in mine}) == 2
    assert pages >= 4


def test_the_owner_list_is_read_for_review_partitions_only(aws):
    """7.339.00's final review: the walk's owner-list reads end at the last review partition, never reading the rows
    named after it (the markers', the scans', other kinds'), however many there are."""
    _store(aws, WS)
    owned = f'WS#{WS}#RADAR_OWNED'
    for n in range(30):
        aws['radar'].put_item(Item={'pk': owned, 'sk': f'WS#{WS}#RADARSCAN#run{n:02d}'})
        aws['radar'].put_item(Item={'pk': owned, 'sk': f'WS#{WS}#RADARID#brand{n:02d}'})
    read: list[str] = []
    real = WorkspaceTable.iter_query

    def spy(self: Any, attribute: str, partition: str, **kwargs: Any) -> Any:
        for row in real(self, attribute, partition, **kwargs):
            if partition == owned:
                read.append(str(row['sk']))
            yield row

    with patch.object(WorkspaceTable, 'iter_query', spy):
        found, _ = _walk_all(aws, WS, page_size=10)
    assert len(found) == 1
    assert read
    assert [sk for sk in read if f'WS#{WS}#RADAR#' not in sk] == []


def test_a_workspace_without_radar_reviews_reads_one_empty_page(aws):
    _store(aws, WS_TWO)
    assert _walk_all(aws, WS, page_size=10) == ([], 1)


@pytest.mark.parametrize('cursor', [
    {'pk': f'WS#{WS_TWO}#RADAR#{BRAND}#ITEMS#2026-01'},
    {'pk': f'WS#{WS}#RADARID#{BRAND}', 'sk': FEEDBACK_ID},
    {'pk': f'RADAR#{BRAND}#ITEMS#2026-01', 'sk': 'x'},
    {'pk': f'WS#{WS}#RADAR#{BRAND}#ITEMS#2026-01', 'sk': 'x', 'gsi': 'y'},
    # 7.339.00 (7.337.00's landing note): a partition-only cursor with any other key.
    {'pk': f'WS#{WS}#RADAR#{BRAND}#ITEMS#2026-01', 'gsi': 'y'},
    {'pk': f'WS#{WS}#RADAR#{BRAND}#ITEMS#2026-01', 'sk': None},
])
def test_a_carried_cursor_outside_the_workspaces_review_partitions_fails(aws, cursor):
    page = radar_walk.owned_review_pages(aws['radar'], WorkspaceScope(WS), retention.erase_filter(
        'author', JANE, None, retention.STORE_RADAR, WorkspaceScope(WS)), 10)
    with pytest.raises(ValueError, match='Radar cursor'):
        page(cursor)


# ── The filters ──────────────────────────────────────────────────────────────────────────────────────────────────

def _values(condition: Any) -> set[object]:
    return set(ConditionExpressionBuilder().build_expression(condition).attribute_value_placeholders.values())


def test_a_workspaces_radar_filter_names_no_key_so_it_can_be_a_querys():
    condition = retention.erase_filter('author', JANE, None, retention.STORE_RADAR, WorkspaceScope(WS))
    names = ConditionExpressionBuilder().build_expression(condition).attribute_name_placeholders.values()
    assert not {'pk', 'sk'} & set(names)


def test_a_whole_source_erasure_never_reaches_a_workspaces_radar():
    values = _values(retention.erase_filter(retention.SOURCE_FIELD, 'web', 'web', retention.STORE_RADAR))
    assert 'WS#' not in values

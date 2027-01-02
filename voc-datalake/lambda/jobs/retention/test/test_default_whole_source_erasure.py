"""voc-retention: default's own whole-source erasure (7.475.00).

A job in default's own partition (``WS#{d}#JOB#erasure``) naming default, by ``field = 'source'``, erases default's
items of that source (their objects with them), then sweeps what is left under default's own folders of it
(``ws/{d}/raw/{s}/``, ``ws/{d}/silver/{s}/``). It never touches the deployment's items or folders, nor another
workspace's. Only the migration's own default may run one (the workspace M2's create-default recorded making,
``MIGRATION#runs``), and only while it is ``active``: while it migrates, the deployment's whole-source job reaches its
copies already; a whole-source job named for any other workspace, one that took the ``default`` slug before 7.110.00
included, fails before anything is read (docs/source-policies.md, "Workspace items")."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from boto3.dynamodb.conditions import Key

from jobs.retention import handler, runs
from jobs.retention.test.conftest import BUCKET, put_feedback
from jobs.retention.test.test_form_tests import _left, _row
from jobs.retention.test.test_workspace_erasure import (
    BASIS,
    JOB_ID,
    WS,
    WS_TWO,
    _items,
    _versions,
    put_workspace_feedback,
)
from shared import migration_lock
from shared.digests import sha256_hex
from shared.ws_repo import WorkspaceScope

DEFAULT = WS  # default's id in these tests (the ``default`` slug's guard names it)
SOURCE = 'web_trustpilot_example_air'


def _default(aws, status: str = 'active', *, migrations: bool = True) -> None:
    """The ``default`` slug's guard naming ``DEFAULT``, and default's META at ``status``; ``WS_TWO`` active too.
    ``migrations``: M2's create-default run record naming ``DEFAULT`` (without it, a workspace that took the slug)."""
    if migrations:
        aws['aggregates'].put_item(Item={'pk': 'MIGRATION#runs', 'sk': '2026-12-01T00:00:00+00:00#m2-holder',
                                         'step': 'create-default', 'status': 'ready', 'outcome': 'created',
                                         'workspace_id': DEFAULT})
    aws['workspaces'].put_item(Item={'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': DEFAULT})
    aws['workspaces'].put_item(Item={'pk': f'WS#{DEFAULT}', 'sk': 'META', 'status': status, 'slug': 'default'})
    aws['workspaces'].put_item(Item={'pk': f'WS#{WS_TWO}', 'sk': 'META', 'status': 'active', 'slug': 'acme'})


def _job(aws, ws: str = DEFAULT, source: str = SOURCE) -> dict[str, Any]:
    """The job row in ``ws``'s own partition, as the settings API writes it, and its invoke event."""
    aws['aggregates'].put_item(Item={
        'pk': f'WS#{ws}#JOB#erasure', 'sk': JOB_ID, 'job_id': JOB_ID, 'status': 'queued', 'field': 'source',
        'source': source, 'value_hash': sha256_hex(source), 'legal_basis': BASIS, 'workspace_id': ws})
    return {'mode': 'erase', 'job_id': JOB_ID, 'value': source, 'workspace_id': ws}


def _job_row(aws, ws: str = DEFAULT) -> dict:
    return aws['aggregates'].get_item(Key={'pk': f'WS#{ws}#JOB#erasure', 'sk': JOB_ID})['Item']


def _put(aws, key: str) -> str:
    aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=b'x')
    return key


def _world(aws) -> dict[str, str]:
    """Default's two reviews (the source's and another's), the deployment's and the other workspace's review of the
    source, and one object no item names under each scope's folder of the source; their keys by name."""
    put_workspace_feedback(aws, DEFAULT, 'own', SOURCE)
    put_workspace_feedback(aws, DEFAULT, 'other-source', 'tickets')
    put_workspace_feedback(aws, WS_TWO, 'theirs', SOURCE)
    put_feedback(aws, 'deployments', SOURCE)
    return {
        'default_raw': _put(aws, f'ws/{DEFAULT}/raw/{SOURCE}/2025/12/31/orphan.json'),
        'default_silver': _put(aws, f'ws/{DEFAULT}/silver/{SOURCE}/orphan/20251231T000000000000Z-00000000.json'),
        'two_raw': _put(aws, f'ws/{WS_TWO}/raw/{SOURCE}/2025/12/31/orphan.json'),
        'deployment_raw': _put(aws, f'raw/{SOURCE}/2025/12/31/orphan.json'),
    }


def test_defaults_job_erases_its_items_of_the_source_and_its_own_folders_only(aws, worker_context):
    _default(aws)
    keys = _world(aws)
    result = handler.handle_event(_job(aws), worker_context)
    assert (result['status'], result['deleted_items']) == ('completed', 1)
    assert _items(aws) == {
        (f'WS#{DEFAULT}#SOURCE#tickets', 'FEEDBACK#other-source'),
        (f'WS#{WS_TWO}#SOURCE#{SOURCE}', 'FEEDBACK#theirs'),
        (f'SOURCE#{SOURCE}', 'FEEDBACK#deployments'),
    }
    # Default's folders of the source are empty; every other scope's, and default's other source, are as they were.
    assert _versions(aws, f'ws/{DEFAULT}/raw/{SOURCE}/') == []
    assert _versions(aws, f'ws/{DEFAULT}/silver/{SOURCE}/') == []
    assert _versions(aws, f'ws/{DEFAULT}/raw/tickets/') != []
    for name in ('two_raw', 'deployment_raw'):
        assert keys[name] in _versions(aws, keys[name])
    row = _job_row(aws)
    assert (row['status'], row['deleted_items'], row['workspace_id']) == ('completed', 1, DEFAULT)


def test_defaults_job_runs_past_the_move(aws, worker_context):
    """After M3's mark, with writes open (the freeze row gone), the deployment's whole-source job is refused
    (7.461.00, ``DeploymentMoved``); default's own names default, so it runs."""
    _default(aws)
    aws['workspaces'].put_item(Item={'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': DEFAULT})
    _world(aws)
    result = handler.handle_event(_job(aws), worker_context)
    assert (result['status'], result['deleted_items']) == ('completed', 1)


def test_past_the_mark_defaults_whole_source_job_keeps_its_own_walk(aws, worker_context):
    """7.469.00's reverse reach runs a job naming the marked default as the deployment's scope for author,
    ``source_id`` and ``csv_row_id`` alone (``REVERSE_REACH_FIELDS``): a whole source keeps default's own walk, so the
    deployment's original of the source stays and the audit names no ``as_deployment_of`` (the flip would break
    both)."""
    _default(aws)
    aws['workspaces'].put_item(Item={'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': DEFAULT})
    _world(aws)
    assert handler.handle_event(_job(aws), worker_context)['status'] == 'completed'
    assert (f'SOURCE#{SOURCE}', 'FEEDBACK#deployments') in _items(aws)
    [audit] = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(runs.AUDIT_PK))['Items']
    assert (audit.get('as_deployment_of'), _job_row(aws)['workspace_id']) == (None, DEFAULT)
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None


def test_defaults_job_fails_inside_the_cut_over(aws, worker_context):
    """From M3's mark to the freeze's lift default is active while the deployment's whole-source job still reaches its
    copies (``migrating_default``) and M3's delta still writes them: default's own job, holding none of their locks,
    must not run beside them."""
    _cut_over_world(aws)
    _refused_inside_the_cut_over(aws, worker_context)


def test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark(aws, worker_context):
    """Default active, no mark, the freeze row there: the worker refuses it, as every state with the freeze row
    standing (the route leaves the cut-over to this check)."""
    _default(aws)
    aws['workspaces'].put_item(Item={'pk': 'MIGRATION#freeze', 'sk': 'freeze'})
    _world(aws)
    _refused_inside_the_cut_over(aws, worker_context)


def test_another_workspaces_job_clears_its_own_source_and_leaves_defaults_and_the_deployments(aws, worker_context):
    """7.615.00 (the owner: "yes only in the workspace not in default"): acme's whole-source job erases acme's items of
    the source and its own folders of it; default's items and folders of the same source, and the deployment's, stay."""
    _default(aws)
    keys = _world(aws)
    result = handler.handle_event(_job(aws, ws=WS_TWO), worker_context)
    assert (result['status'], result['deleted_items']) == ('completed', 1)
    assert _items(aws) == {
        (f'WS#{DEFAULT}#SOURCE#{SOURCE}', 'FEEDBACK#own'),
        (f'WS#{DEFAULT}#SOURCE#tickets', 'FEEDBACK#other-source'),
        (f'SOURCE#{SOURCE}', 'FEEDBACK#deployments'),
    }
    assert _versions(aws, f'ws/{WS_TWO}/raw/{SOURCE}/') == []
    for name in ('default_raw', 'default_silver', 'deployment_raw'):
        assert keys[name] in _versions(aws, keys[name])
    row = _job_row(aws, WS_TWO)
    assert (row['status'], row['deleted_items'], row['workspace_id']) == ('completed', 1, WS_TWO)


def test_a_job_of_a_workspace_m2_names_without_its_slug_fails_and_deletes_nothing(aws, worker_context):
    """The route takes acme's job by acme's slug; M2's record naming acme marks it default to the worker, whose
    7.475.00 checks fail it (not the slug's active holder): the one state where the two disagree fails safe."""
    _default(aws)
    aws['aggregates'].put_item(Item={'pk': 'MIGRATION#runs', 'sk': '2026-12-02T00:00:00+00:00#m2-holder',
                                     'step': 'create-default', 'status': 'ready', 'outcome': 'created',
                                     'workspace_id': WS_TWO})
    _world(aws)
    _fails_untouched(aws, worker_context, _job(aws, ws=WS_TWO))


def test_another_workspaces_job_runs_while_default_is_cut_over(aws, worker_context):
    """The cut-over (M3's mark and freeze) moves the deployment into default: it never reaches acme's keys, so acme's
    own job runs, and default's stays refused there (``test_defaults_job_fails_inside_the_cut_over``)."""
    _cut_over_world(aws)
    assert handler.handle_event(_job(aws, ws=WS_TWO), worker_context)['status'] == 'completed'
    assert (f'WS#{WS_TWO}#SOURCE#{SOURCE}', 'FEEDBACK#theirs') not in _items(aws)


def _cut_over_world(aws) -> None:
    """Default active inside the cut-over (M3's mark naming it and the freeze row), and the source's items and
    folders (``_world``)."""
    _default(aws)
    aws['workspaces'].put_item(Item={'pk': 'MIGRATION#mark', 'sk': 'mark', 'migrated_to': DEFAULT})
    aws['workspaces'].put_item(Item={'pk': 'MIGRATION#freeze', 'sk': 'freeze'})
    _world(aws)


def _held(aws) -> None:
    """Default's one-live-erasure lock held by the job, as the settings API takes it (shared/erasure_jobs.py)."""
    aws['aggregates'].put_item(Item={'pk': f'WS#{DEFAULT}#JOB#erasure', 'sk': 'LOCK', 'job_id': JOB_ID,
                                     'locked_at': datetime.now(UTC).isoformat()})


def _refused_inside_the_cut_over(aws, worker_context) -> None:
    """Default's job fails, named (``CutOverUnderway``, what to do on its row): every item kept, its lock freed."""
    _held(aws)
    _fails_untouched(aws, worker_context, _job(aws))
    assert handler.CutOverUnderway.what_to_do in _job_row(aws)['error']
    lock = aws['aggregates'].get_item(Key={'pk': f'WS#{DEFAULT}#JOB#erasure', 'sk': 'LOCK'})['Item']
    assert 'released_at' in lock


def _fails_untouched(aws, worker_context, event: dict[str, Any]) -> None:
    """The job fails, and every item is still there."""
    kept = _items(aws)
    assert (handler.handle_event(event, worker_context)['status'], _items(aws)) == ('failed', kept)


def test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default(aws, worker_context):
    """A workspace made before 7.110.00 may hold the ``default`` slug, active, with no create-default record."""
    _default(aws, migrations=False)
    _world(aws)
    _fails_untouched(aws, worker_context, _job(aws))


@pytest.mark.parametrize('ws', [DEFAULT, WS_TWO], ids=['default', 'another-workspace'])
def test_a_workspaces_own_csv_upload_of_the_source_is_deleted_not_listed(aws, worker_context, ws):
    """An import's whole file under the workspace's own ``ws/{ws}/raw/csv_upload/``, as the deployment's job deletes
    its own: default's (7.475.00) and any other workspace's (7.615.00)."""
    _default(aws)
    upload = _put(aws, f'ws/{ws}/raw/csv_upload/2026/01/01/import.csv')
    aws['feedback'].put_item(Item={'pk': f'WS#{ws}#SOURCE#{SOURCE}', 'sk': 'FEEDBACK#row-1',
                                   'feedback_id': 'row-1',
                                   'source_platform': SOURCE, 's3_raw_uri': f's3://{BUCKET}/{upload}'})
    result = handler.handle_event(_job(aws, ws=ws), worker_context)
    assert (result['status'], result['deleted_items']) == ('completed', 1)
    assert _versions(aws, upload) == []
    assert 'files_needing_review' not in _job_row(aws, ws)


def test_defaults_job_fails_once_default_is_no_longer_active(aws, worker_context):
    """Default being deleted (no mark, no freeze, its create-default record kept): the slug's active holder is none."""
    _default(aws, 'deleting')
    _world(aws)
    _fails_untouched(aws, worker_context, _job(aws))


def test_defaults_feedback_form_job_deletes_its_own_test_rows_only(aws, worker_context):
    _default(aws)
    for ws in (DEFAULT, WS_TWO, None):
        _row(aws, f'r-{ws}', ws=ws)
    result = handler.handle_event(_job(aws, source='feedback_form'), worker_context)
    assert result['status'] == 'completed'
    assert (_left(aws, DEFAULT), _left(aws, WS_TWO), _left(aws)) == (set(), {f'r-{WS_TWO}'}, {'r-None'})


def test_another_workspaces_feedback_form_job_deletes_its_own_test_rows_only(aws, worker_context):
    """7.615.00: acme's whole-source job of the forms' source: acme's test rows go; default's and the deployment's
    stay."""
    _default(aws)
    for ws in (DEFAULT, WS_TWO, None):
        _row(aws, f'r-{ws}', ws=ws)
    result = handler.handle_event(_job(aws, ws=WS_TWO, source='feedback_form'), worker_context)
    assert result['status'] == 'completed'
    assert (_left(aws, DEFAULT), _left(aws, WS_TWO), _left(aws)) == ({f'r-{DEFAULT}'}, set(), {'r-None'})


def test_defaults_job_fails_while_default_migrates(aws, worker_context):
    """While M2 copies into default the deployment's whole-source job reaches default's copies already."""
    _default(aws, status='migrating')
    _world(aws)
    _fails_untouched(aws, worker_context, _job(aws))


def test_the_whole_source_targets_are_defaults_own_folders():
    """The seam the reverse reach extends (handler.py ``whole_source_targets``): a job named for default
    sweeps its own folders of the source; the deployment's job its own, as before."""
    named = {'field': 'source', 'source': SOURCE, 'workspace_id': DEFAULT}
    targets = handler.whole_source_targets(named, None)
    assert len(targets) == 1
    target = targets[0]
    assert (target.scope, target.prefixes) == (
        WorkspaceScope(DEFAULT), (f'ws/{DEFAULT}/raw/{SOURCE}/', f'ws/{DEFAULT}/silver/{SOURCE}/'))
    deployments = handler.whole_source_targets({'field': 'source', 'source': SOURCE}, None)
    assert len(deployments) == 1
    deployment = deployments[0]
    assert (deployment.scope, deployment.prefixes) == (None, (f'raw/{SOURCE}/', f'silver/{SOURCE}/'))
    # Default's S3 import originals: listed for review, never deleted (IAM keeps them).
    import_targets = handler.whole_source_targets({**named, 'source': 's3_import'}, None)
    assert len(import_targets) == 1
    imports = import_targets[0]
    assert (imports.prefixes, imports.listed) == (
        (f'ws/{DEFAULT}/silver/s3_import/',), (f'ws/{DEFAULT}/raw/s3_import/',))


def test_m2s_record_keys_are_the_ones_the_check_reads():
    """LOCKSTEP: shared/platform_workspaces.py reads what scripts/workspaces/migrate_copy.py writes."""
    from shared import platform_workspaces
    from shared.test.migrate_scripts import migrate_copy_script
    for script in migrate_copy_script():
        assert (script.MIGRATION_RUNS_PARTITION, script.CREATE_DEFAULT, script.CREATED) == (
            platform_workspaces.MIGRATION_RUNS_PARTITION, platform_workspaces.CREATE_DEFAULT_STEP,
            platform_workspaces.CREATED_OUTCOME)

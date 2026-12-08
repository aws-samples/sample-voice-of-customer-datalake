"""voc-retention reaches the migration's copies of the deployment's feedback items (3h-M2h1; TENETS.md D5).

While the migration copies into ``default`` (``migrating``: shared/platform_workspaces.py ``migrating_default``), M2's
feedback copy holds the deployment's items again under ``WS#{d}#SOURCE#…``, their objects under ``ws/{d}/`` (M2g2).
An erasure by email and a retention window walk every workspace, default included; an erasure by author,
``source_id`` or ``csv_row_id``, or of a whole source, stays the deployment's and so must reach default's copies of
its items too. A copied item's whole file goes as its source's does (docs/multi-workspace.md, M2h1).
"""
from __future__ import annotations

from typing import Any, Final

import pytest
from boto3.dynamodb.conditions import Key

from jobs.retention import handler
from jobs.retention.test.conftest import days_ago
from jobs.retention.test.test_migration_object_copies import (
    BASIS,
    DAY,
    DIGEST,
    JANE,
    JOB_ID,
    UPLOAD_JOB,
    _activate,
    _default,
    _gone_none_listed,
    _job,
    _keys,
    _review,
    _whole_source,
)
from jobs.retention.test.test_whole_file_review import _put, _uri
from jobs.retention.test.test_workspace_erasure import WS, WS_TWO
from shared import retention
from shared.digests import sha256_hex
from shared.ws_repo import WorkspaceScope


def _item(aws: dict[str, Any], ws: str | None, feedback_id: str, source: str = 'web', **extra: Any) -> dict[str, Any]:
    """A review by Jane, the deployment's (``ws`` None) or a workspace's (default's copy is one), as stored."""
    prefix = '' if ws is None else f'WS#{ws}#'
    item = {'pk': f'{prefix}SOURCE#{source}', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
            'source_id': feedback_id, 'source_platform': source, 'date': days_ago(1), 'author': 'Jane',
            'csv_row_id': f'row-{feedback_id}', 'metadata': {'email': JANE},
            **({'gsi1pk': f'WS#{ws}#DATE#{days_ago(1)}'} if ws else {}), **extra}
    aws['feedback'].put_item(Item=item)
    return item


def _left(aws: dict[str, Any]) -> set[tuple[str, str]]:
    return {(row['pk'], row['sk']) for row in aws['feedback'].scan()['Items']}


def _tombstones(aws: dict[str, Any], source: str = 'web') -> set[str]:
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(f'AUDIT#tombstone#{source}'))['Items']
    return {row['sk'] for row in rows}


@pytest.mark.parametrize(('field', 'value'), [('author', 'Jane'), ('source_id', 'f1'), ('csv_row_id', 'row-f1')])
def test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_items(aws, worker_context, field, value):
    default = _default(aws)
    _item(aws, None, 'f1')
    _item(aws, default, 'f1')
    others = [_item(aws, WS, 'f1'), _item(aws, None, 'f2', author='John', csv_row_id='row-f2')]

    result = handler.handle_event(_job(aws, field, value), worker_context)

    assert (result['status'], result['deleted_items']) == ('completed', 2)
    assert _left(aws) == {(row['pk'], row['sk']) for row in others}  # another workspace's Jane is not this Jane
    assert _tombstones(aws) == {'f1', f'{default}#f1'}


def test_a_reached_copy_goes_as_a_workspaces_item_counted_and_noted_for_defaults_lineage(aws, worker_context,
                                                                                      monkeypatch):
    """One person's review, stored twice while the migration copies (the deployment's and default's): both counted
    in ``deleted_items``, default's in ``deleted_workspace_items`` too, and default noted for its lineage pass."""
    from jobs.retention import copies

    default = _default(aws)
    _item(aws, None, 'f1')
    _item(aws, default, 'f1')
    noted = []
    monkeypatch.setattr(copies, 'note_lineage_workspace', lambda _run, ws: noted.append(ws))

    result = handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert (result['deleted_items'], result.get(retention.WORKSPACE_ITEM_COUNTER)) == (2, 1)
    assert noted == [default]


def test_a_whole_source_erasure_reaches_defaults_copies_of_that_source_only(aws, worker_context):
    default = _default(aws)
    _item(aws, None, 'f1')
    _item(aws, default, 'f1')
    kept = [_item(aws, default, 's1', 'web_shop'), _item(aws, WS, 'w1')]

    result = handler.handle_event(_job(aws, 'source', 'web', source='web'), worker_context)

    assert (result['status'], result['deleted_items']) == ('completed', 2)
    assert _left(aws) == {(row['pk'], row['sk']) for row in kept}


def test_an_erasure_by_email_reaches_the_copy_as_before(aws, worker_context):
    default = _default(aws)
    _item(aws, None, 'f1')
    _item(aws, default, 'f1')
    result = handler.handle_event(_job(aws, 'email', JANE), worker_context)
    assert result['deleted_items'] == 2
    assert _left(aws) == set()


def test_a_default_no_longer_migrating_is_not_reached_by_name(aws, worker_context):
    """M2's window, default ``migrating``: M3 extends the reach past the mark before it writes ``active``."""
    default = _default(aws)
    copied = _item(aws, default, 'f1')
    _activate(aws, default)
    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)
    assert _left(aws) == {(copied['pk'], copied['sk'])}


def test_a_job_that_names_a_workspace_never_reaches_default(aws, worker_context):
    default = _default(aws)
    copied = _item(aws, default, 'f1')
    _item(aws, WS_TWO, 'w2')
    aws['aggregates'].put_item(Item={
        'pk': f'WS#{WS_TWO}#JOB#erasure', 'sk': JOB_ID, 'job_id': JOB_ID, 'status': 'queued', 'field': 'author',
        'value_hash': sha256_hex('Jane'), 'legal_basis': BASIS, 'workspace_id': WS_TWO})
    handler.handle_event({'mode': 'erase', 'job_id': JOB_ID, 'value': 'Jane', 'workspace_id': WS_TWO}, worker_context)
    assert (copied['pk'], copied['sk']) in _left(aws)


def test_a_copied_items_own_objects_go_with_it(aws, worker_context):
    default = _default(aws)
    own = _put(aws, f'ws/{default}/raw/web/{DAY}/f1/{DIGEST}.json')
    silver = _put(aws, f'ws/{default}/silver/web/f1/20260101T000000000000Z-0a0b0c0d.json')
    _item(aws, default, 'f1', s3_raw_uri=_uri(own))

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert {own, silver} & _keys(aws) == set()


def test_a_copied_items_whole_file_is_listed_as_its_sources_with_its_copy(aws, worker_context):
    default = _default(aws)
    upload = _put(aws, f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv')
    copy = _put(aws, f'ws/{default}/{upload}')
    _item(aws, None, 'c1', 'tickets', s3_raw_uri=_uri(upload))
    _item(aws, default, 'c1', 'tickets', s3_raw_uri=_uri(copy))

    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert _review(aws) == [upload, copy]  # each named once, the copy's key never as a stray workspace file
    assert {upload, copy} <= _keys(aws)


@pytest.mark.parametrize('run', ['email', 'retention'])
def test_a_copied_items_whole_file_is_listed_as_its_sources_by_every_run(aws, worker_context, run):
    """An erasure by email and a retention window walk default as a listed workspace: its copy's file is still listed
    under the deployment's key with its copy, never as a stray workspace key."""
    from shared.test.source_profile_fixtures import put_moved_windows

    default = _default(aws)
    upload = _put(aws, f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv')
    copy = _put(aws, f'ws/{default}/{upload}')
    _item(aws, default, 'c1', 'tickets', s3_raw_uri=_uri(copy), date=days_ago(400))
    if run == 'email':
        handler.handle_event(_job(aws, 'email', JANE), worker_context)
        listed = _review(aws)
    else:
        put_moved_windows(aws['aggregates'], [{'id': 'tickets', 'retention_days': 30, 'retention_legal_basis': BASIS}])
        handler.handle_event({'mode': 'retention'}, worker_context)
        [audit] = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#retention'))['Items']
        listed = list(audit.get('files_needing_review', {}).get('keys', []))
    assert listed == [upload, copy]


def test_the_scan_filter_and_its_python_twin_agree_on_defaults_copies(aws):
    """On moto, as shared/test/test_erase_matches.py holds the rule without a copy: every field, with and without the
    migrating default, over the deployment's, default's and another workspace's rows and a row that is no item."""
    default = WorkspaceScope(_default(aws))
    rows = [_item(aws, None, 'd1'), _item(aws, default.ws, 'c1'), _item(aws, WS, 'w1'),
            _item(aws, default.ws, 'c2', 'web_shop'),
            {'pk': f'WS#{default.ws}#SOURCE#web', 'sk': 'STATE#cursor', 'author': 'Jane', 'source_platform': 'web',
             'source_id': 'c1', 'csv_row_id': 'row-c1', 'metadata': {'email': JANE}}]
    aws['feedback'].put_item(Item=rows[-1])
    values = {'author': 'Jane', 'source_id': 'c1', 'csv_row_id': 'row-c1', 'email': JANE, 'source': 'web'}
    for field, value in values.items():
        for copy in (None, default):
            scanned = {(row['pk'], row['sk']) for row in aws['feedback'].scan(
                FilterExpression=retention.erase_filter(field, value, None, copy=copy))['Items']}
            twin = {(row['pk'], row['sk']) for row in rows if retention.erase_matches(row, field, value, None, None, copy)}
            assert scanned == twin, (field, copy)


def test_a_whole_source_erasure_deletes_a_copied_items_upload_and_its_copy(aws, worker_context):
    default = _default(aws)
    upload = _put(aws, f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv')
    copy = _put(aws, f'ws/{default}/{upload}')
    _item(aws, default, 'c1', 'tickets', s3_raw_uri=_uri(copy))  # only the copy: the deployment's item went earlier

    result = _whole_source(aws, worker_context, 'tickets')

    assert _gone_none_listed(aws, upload, copy)
    assert result['deleted_objects'] == 2


def test_a_copied_paste_file_is_left_to_the_sweep_of_its_folders_copy(aws, worker_context):
    default = _default(aws)
    paste = _put(aws, f'raw/manual_import/{DAY}/{UPLOAD_JOB}.json')
    copy = _put(aws, f'ws/{default}/{paste}')
    _item(aws, default, 'p0', 'manual_import', source_id=f'manual-{UPLOAD_JOB}-0', s3_raw_uri=_uri(copy))

    _whole_source(aws, worker_context, 'manual_import')

    assert _gone_none_listed(aws, paste, copy)


def test_only_defaults_feedback_items_are_reached_never_another_row_of_its_partition(aws, worker_context):
    default = _default(aws)
    other = {'pk': f'WS#{default}#SOURCE#web', 'sk': 'STATE#cursor', 'author': 'Jane', 'source_platform': 'web'}
    aws['feedback'].put_item(Item=other)
    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)
    assert (other['pk'], other['sk']) in _left(aws)


def test_another_workspaces_link_into_defaults_copies_is_listed_as_it_is(aws, worker_context):
    """Only default's own items are the migration's copies: a key of default's that another workspace's item names is
    an unknown copy of that item's, listed as it is, never read as a deployment file."""
    default = _default(aws)
    upload = _put(aws, f'raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv')
    linked = _put(aws, f'ws/{default}/{upload}')
    _item(aws, WS, 'w1', 'tickets', s3_raw_uri=_uri(linked))
    handler.handle_event(_job(aws, 'email', JANE), worker_context)
    assert _review(aws) == [linked]


def test_a_copied_items_key_outside_the_copied_prefixes_is_listed_as_it_is(aws, worker_context):
    default = _default(aws)
    elsewhere = _put(aws, f'ws/{default}/exports/{UPLOAD_JOB}.csv')
    _item(aws, default, 'c1', 'tickets', s3_raw_uri=_uri(elsewhere))
    handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)
    assert _review(aws) == [elsewhere]


def test_a_workspace_items_file_is_never_read_as_a_copy(aws, worker_context):
    """Only default's items are the migration's copies: another workspace's whole file stays its own, listed."""
    _default(aws)
    upload = _put(aws, f'ws/{WS}/raw/csv_upload/{DAY}/{UPLOAD_JOB}.csv')
    _item(aws, WS, 'w1', 'tickets', s3_raw_uri=_uri(upload))
    handler.handle_event(_job(aws, 'email', JANE), worker_context)
    assert _review(aws) == [upload]


# ── The filter and its Python twin (shared/retention.py) ─────────────────────

COPY: Final = WorkspaceScope(WS_TWO)


@pytest.mark.parametrize(('field', 'pk', 'copy', 'matched'), [
    ('author', f'WS#{WS_TWO}#SOURCE#web', COPY, True),        # default's copy, while it migrates
    ('author', f'WS#{WS_TWO}#SOURCE#web', None, False),       # no default migrating: the deployment's only
    ('author', f'WS#{WS}#SOURCE#web', COPY, False),           # another workspace's item
    ('author', 'SOURCE#web', COPY, True),                     # the deployment's own
    ('source_id', f'WS#{WS_TWO}#SOURCE#web', COPY, True),
    ('email', f'WS#{WS}#SOURCE#web', None, True),             # an erasure by email reaches every workspace already
])
def test_erase_matches_reaches_the_copy_only(field, pk, copy, matched):
    item = {'pk': pk, 'sk': 'FEEDBACK#f1', 'author': 'Jane', 'source_id': 'f1', 'source_platform': 'web',
            'metadata': {'email': JANE}}
    value = {'author': 'Jane', 'source_id': 'f1', 'email': JANE}[field]
    assert retention.erase_matches(item, field, value, None, None, copy) is matched


def test_a_named_jobs_filter_never_reads_the_copy():
    named = retention.erase_filter('author', 'Jane', None, retention.STORE_FEEDBACK, WorkspaceScope(WS), COPY)
    assert named == retention.erase_filter('author', 'Jane', None, retention.STORE_FEEDBACK, WorkspaceScope(WS))


def test_radars_filter_takes_defaults_copied_reviews_with_a_copy():
    """M2's radar-reviews step copies the deployment's Radar reviews into the migrating default: an erasure that stays
    the deployment's reaches them as it reaches the feedback items' copies; by email it walks every workspace already."""
    radar = retention.STORE_RADAR
    assert retention.erase_filter('author', 'Jane', None, radar, None, COPY) != (
        retention.erase_filter('author', 'Jane', None, radar))
    assert retention.erase_filter('email', JANE, None, radar, None, COPY) == (
        retention.erase_filter('email', JANE, None, radar))


def _radar_review(aws: dict[str, Any], ws: str | None, feedback_id: str, author: str = 'Jane') -> dict[str, str]:
    """A Radar review by ``author`` and its dedupe marker, the deployment's (``ws`` None) or default's copy of it."""
    prefix = '' if ws is None else f'WS#{ws}#'
    review = {'pk': f'{prefix}RADAR#rival#ITEMS#2026-01', 'sk': f'2026-01-01#{feedback_id}',
              'feedback_id': feedback_id, 'source_id': feedback_id, 'source_platform': 'web_rival',
              'radar_brand': 'rival', 'date': days_ago(1), 'author': author}
    aws['radar'].put_item(Item=review)
    aws['radar'].put_item(Item={'pk': f'{prefix}RADARID#rival', 'sk': feedback_id,
                                'item_pk': review['pk'], 'item_sk': review['sk']})
    return {'pk': review['pk'], 'sk': review['sk']}


def test_an_erasure_that_stays_the_deployments_reaches_defaults_copy_of_its_radar_reviews(aws, worker_context):
    """TENETS.md D5: with default migrating, an erasure by author removes the deployment's Radar review and default's
    copy of it, each with its own marker; another person's review and another workspace's stay."""
    default = _default(aws)
    erased = [_radar_review(aws, None, 'r1'), _radar_review(aws, default, 'r1')]
    kept = [_radar_review(aws, None, 'r2', author='John'), _radar_review(aws, WS, 'r1')]

    result = handler.handle_event(_job(aws, 'author', 'Jane'), worker_context)

    assert result['status'] == 'completed'
    left = {(row['pk'], row['sk']) for row in aws['radar'].scan()['Items']}
    assert not {(key['pk'], key['sk']) for key in erased} & left
    assert {(key['pk'], key['sk']) for key in kept} <= left
    assert ('RADARID#rival', 'r1') not in left
    assert (f'WS#{default}#RADARID#rival', 'r1') not in left
    assert (f'WS#{WS}#RADARID#rival', 'r1') in left


def test_the_filter_takes_defaults_items_only_with_a_copy():
    without = retention.erase_filter('author', 'Jane', None)
    assert retention.erase_filter('author', 'Jane', None, copy=COPY) != without
    assert retention.erase_filter('email', JANE, None, copy=COPY) == retention.erase_filter('email', JANE, None)

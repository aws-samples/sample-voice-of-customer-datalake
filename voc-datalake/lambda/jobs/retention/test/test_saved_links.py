"""voc-retention's erasure by email of default's saved review link rows (7.539.00, jobs/retention/saved_links.py):
while M3's freeze stands and its mark names default, each ``WS#{d}`` / ``MIGRATION#docshare#{id}`` row's saved link is
de-identified as a live link is (the address out of its audience, a name that is the address "Team member", an
audience left admitting nobody revoked), the row kept, recorded before and after with no address; no freeze or no
mark, nothing walked; a page a step; a row that keeps changing fails the job; one deleted meanwhile is skipped."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from jobs.retention import handler, saved_links
from jobs.retention.deidentify import RowKeptChanging
from jobs.retention.email_senders import STORE_WATERMARKS
from jobs.retention.members import STORE_MEMBERS
from jobs.retention.participants import STORE_PARTICIPANTS
from jobs.retention.runs import new_run
from jobs.retention.test.test_form_tests import _job
from jobs.retention.test.test_form_tests_past_the_mark import _active_default
from shared.ingest_tables import table_view
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO, MalformedMark
from shared.project_keys import review_link_registry_pk
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope

DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
JANE = 'jane@example.com'
SHARE = 'shr_' + 'a' * 32


def _run() -> dict[str, Any]:
    return {**new_run({'mode': 'erase', 'field': 'email', 'value': JANE, 'legal_basis': 'GDPR'}, 'erase'),
            'field': 'email'}


def _frozen_and_marked(aws: dict[str, Any], *, frozen: bool = True, marked: bool = True) -> None:
    if frozen:
        aws['workspaces'].put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run555'})
    if marked:
        aws['workspaces'].put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT})


def _listed(aws: dict[str, Any], share: str, ws: str = DEFAULT) -> None:
    """The link in default's link registry (voc-projects), as M2's copy left it and the route walks it."""
    scope = WorkspaceScope(ws)
    table_view(scope, aws['projects']).put_item({'pk': review_link_registry_pk(workspace=scope), 'sk': share})


def _saved(aws: dict[str, Any], share: str = SHARE, **link: Any) -> dict[str, str]:
    _listed(aws, share)
    key = {'pk': f'WS#{DEFAULT}', 'sk': f'MIGRATION#docshare#{share}'}
    aws['workspaces'].put_item(Item={**key, 'saved_at': '2026-12-07T19:00:00+00:00', 'link': {
        'pk': f'DOCSHARE#{share}', 'sk': 'META', 'project_id': 'p1', 'created_by_name': 'Sam',
        'audience': {'mode': 'list', 'emails': [JANE, 'sam@example.com'], 'domains': []}, 'ttl': 1900000000, **link}})
    return key


def _link(aws: dict[str, Any], key: dict[str, str]) -> dict[str, Any]:
    return aws['workspaces'].get_item(Key=key)['Item']['link']


def _tables(aws: dict[str, Any]) -> dict[str, Any]:
    """The worker's tables by their stores' names (handler.py ``_tables``)."""
    return {STORE_MEMBERS: aws['workspaces'], 'aggregates': aws['aggregates'], 'projects': aws['projects']}


def _walk(aws: dict[str, Any], run: dict[str, Any] | None = None) -> dict[str, Any]:
    run = run or _run()
    eraser = saved_links.SavedLinkEraser(run, _tables(aws), JANE)
    cursor = eraser.step(None)
    for _ in range(10):
        if cursor is None:
            break
        cursor = eraser.step(cursor)
    return run


def _records(aws: dict[str, Any]) -> list[dict[str, Any]]:
    return aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#migration_saved_links'))['Items']


def test_while_the_freeze_stands_a_saved_link_loses_the_address_and_is_recorded(aws):
    _frozen_and_marked(aws)
    key = _saved(aws, created_by_name=JANE)
    run = _walk(aws)
    link = _link(aws, key)
    assert (link['audience']['emails'], link['created_by_name']) == (['sam@example.com'], 'Team member')
    assert link['project_id'] == 'p1'   # the rest of the link as it was: the rollback writes it back
    assert run['project_rows_deidentified'] == 1
    records = _records(aws)
    assert sorted(record['action'] for record in records) == ['deidentified', 'deidentifying']
    assert JANE not in str(records)   # contentless: never the address


def test_a_list_audience_left_admitting_nobody_is_revoked(aws):
    _frozen_and_marked(aws)
    key = _saved(aws, audience={'mode': 'list', 'emails': [JANE], 'domains': []})
    _walk(aws)
    link = _link(aws, key)
    assert (link['audience']['emails'], link['revoked'], link['revoked_by']) == ([], True, 'erasure')


def test_without_the_freeze_nothing_is_walked(aws):
    _frozen_and_marked(aws, frozen=False)
    key = _saved(aws)
    _walk(aws)
    assert JANE in _link(aws, key)['audience']['emails']


def test_without_the_mark_nothing_is_walked(aws):
    """Under the freeze, default's slug guard names the migrating default, but no mark: nothing is walked (default is
    the mark's, never the guard's; 7.540.00, the evaluators' shape)."""
    _frozen_and_marked(aws, marked=False)
    aws['workspaces'].put_item(Item={'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': DEFAULT})
    aws['workspaces'].put_item(Item={'pk': f'WS#{DEFAULT}', 'sk': 'META', 'status': 'migrating', 'slug': 'default'})
    key = _saved(aws)
    _walk(aws)
    assert JANE in _link(aws, key)['audience']['emails']


def test_a_mark_naming_no_workspace_under_the_freeze_stops_the_walk(aws):
    """The strict reader (7.546.00): a mark row naming no workspace id is a fault the job stops on, never read as no
    mark, whatever phase ran before; the saved row is left as it was and nothing is recorded."""
    _frozen_and_marked(aws, marked=False)
    aws['workspaces'].put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    key = _saved(aws)
    before = _link(aws, key)
    with pytest.raises(MalformedMark):
        saved_links.SavedLinkEraser(_run(), _tables(aws), JANE).step(None)
    assert (_link(aws, key), _records(aws)) == (before, [])


def test_a_saved_link_that_does_not_name_the_address_is_left_and_unrecorded(aws):
    _frozen_and_marked(aws)
    key = _saved(aws, audience={'mode': 'list', 'emails': ['sam@example.com'], 'domains': []})
    before = _link(aws, key)
    _walk(aws)
    assert (_link(aws, key), _records(aws)) == (before, [])


def test_a_page_a_step_the_cursor_carrying_the_rest(aws):
    _frozen_and_marked(aws)
    keys = [_saved(aws, share='shr_' + letter * 32) for letter in 'ab']
    with patch.object(saved_links, 'PAGE_SIZE', 1):
        eraser = saved_links.SavedLinkEraser(_run(), _tables(aws), JANE)
        cursor = eraser.step(None)
        assert cursor is not None
        assert cursor['ws'] == DEFAULT
        while cursor is not None:
            cursor = eraser.step(cursor)
    assert all(JANE not in _link(aws, key)['audience']['emails'] for key in keys)


def test_a_row_that_keeps_changing_fails_the_job():
    table = MagicMock()
    row = {'pk': f'WS#{DEFAULT}', 'sk': f'MIGRATION#docshare#{SHARE}',
           'link': {'audience': {'mode': 'list', 'emails': [JANE, 'sam@example.com'], 'domains': []}}}
    table.get_item.side_effect = lambda **_kwargs: {'Item': row}
    table.update_item.side_effect = ClientError({'Error': {'Code': 'ConditionalCheckFailedException'}}, 'UpdateItem')
    tables = {STORE_MEMBERS: table, 'aggregates': MagicMock(), 'projects': MagicMock()}
    eraser = saved_links.SavedLinkEraser(_run(), tables, JANE)
    with patch.object(saved_links, 'deployment_frozen', return_value=True), \
            patch.object(saved_links, 'mark_names', return_value=DEFAULT), \
            patch.object(saved_links, 'query_page', return_value=([{'sk': SHARE}], None)), pytest.raises(RowKeptChanging):
        eraser.step(None)


def test_a_row_deleted_meanwhile_is_skipped():
    table = MagicMock()
    row = {'pk': f'WS#{DEFAULT}', 'sk': f'MIGRATION#docshare#{SHARE}',
           'link': {'audience': {'mode': 'list', 'emails': [JANE], 'domains': []}}}
    table.get_item.side_effect = [{'Item': row}, {}]   # read, then gone meanwhile
    table.update_item.side_effect = ClientError({'Error': {'Code': 'ConditionalCheckFailedException'}}, 'UpdateItem')
    tables = {STORE_MEMBERS: table, 'aggregates': MagicMock(), 'projects': MagicMock()}
    with patch.object(saved_links, 'deployment_frozen', return_value=True), \
            patch.object(saved_links, 'mark_names', return_value=DEFAULT), \
            patch.object(saved_links, 'query_page', return_value=([{'sk': SHARE}], None)):
        assert saved_links.SavedLinkEraser(_run(), tables, JANE).step(None) is None


def _walk_of(aws: dict[str, Any], run: dict[str, Any]) -> handler.Walk:
    """The handler's own walk of ``run`` over the worker's tables (as test_retention_properties.py builds it)."""
    return handler.Walk(tables=_tables(aws), context=MagicMock(), event={}, run=run, filters=MagicMock(), s3=MagicMock(),
                        time_left=MagicMock())


def test_the_deployments_erasure_by_email_walks_them_after_its_projects_a_workspaces_job_never(aws):
    """After every people phase that walks the live links (the projects, the participants, the inbox's senders), on
    the worker's tables with all of them (7.546.00: the carry's nit), before the ballots, the exports and lineage."""
    tables = {**_tables(aws), STORE_PARTICIPANTS: MagicMock(), STORE_WATERMARKS: MagicMock()}
    walk = handler.Walk(tables=tables, context=MagicMock(), event={}, run=_run(), filters=MagicMock(), s3=MagicMock(),
                        time_left=MagicMock())
    with patch.object(handler, 'USER_POOL_ID', 'us-east-1_TestPool1'):
        phases = handler._phases(walk)
    at = phases.index(handler.PHASE_SAVED_LINKS)
    assert phases[at - 3:at + 2] == [handler.PHASE_WORKSPACE_PROJECTS, handler.PHASE_PARTICIPANTS,
                                     handler.PHASE_EMAIL_SENDERS, handler.PHASE_SAVED_LINKS,
                                     handler.PHASE_BOARD_BALLOTS]
    assert {handler.PHASE_EXPORTS, handler.PHASE_LINEAGE} <= set(phases[at + 1:])
    assert handler.PHASE_SAVED_LINKS not in handler._phases(_walk_of(aws, {**_run(), 'workspace_id': DEFAULT}))
    assert handler.PHASE_SAVED_LINKS not in handler._phases(_walk_of(aws, {**_run(), 'field': 'author'}))


def test_the_saved_rows_and_the_grant_are_lockstep():
    routes = (repo_root() / 'scripts' / 'workspaces' / 'migration_routes.py').read_text()
    assert f"SAVED_LINK_SK_PREFIX: Final = '{saved_links.SAVED_LINK_SK_PREFIX}'" in routes
    assert f"SAVED_LINK_ATTRIBUTE: Final = '{saved_links.SAVED_LINK_ATTRIBUTE}'" in routes
    grants = (repo_root() / 'lib' / 'utils' / 'workspace-resolution-grants.ts').read_text()
    names = ', '.join(f"'{name}'" for name in saved_links.SAVED_LINK_ATTRIBUTES)
    assert f'SAVED_LINK_ATTRIBUTES = [{names}] as const;' in grants


def test_the_deployments_erasure_by_email_under_the_freeze_reaches_defaults_saved_link(aws, worker_context):
    """Through the handler: the whole erasure, its saved links phase among its people phases."""
    default = _active_default(aws, marked=True)
    _listed(aws, SHARE, default)
    key = {'pk': f'WS#{default}', 'sk': f'MIGRATION#docshare#{SHARE}'}
    aws['workspaces'].put_item(Item={**key, 'link': {'pk': f'DOCSHARE#{SHARE}', 'sk': 'META', 'audience': {
        'mode': 'list', 'emails': [JANE, 'sam@example.com'], 'domains': []}}})
    result = handler.handle_event(_job(aws, 'email', JANE), worker_context)
    assert result['status'] == 'completed'
    assert _link(aws, key)['audience']['emails'] == ['sam@example.com']


def test_a_listed_link_with_no_saved_row_and_a_registry_row_naming_no_link_are_passed_by(aws):
    """The route saves only the links it routes (an expired one has no row); the registry's other rows name no link."""
    _frozen_and_marked(aws)
    _listed(aws, 'shr_' + 'b' * 32)
    _listed(aws, 'MIGRATION#marker')
    key = _saved(aws)
    _walk(aws)
    assert _link(aws, key)['audience']['emails'] == ['sam@example.com']


def test_a_registry_row_naming_no_link_reads_no_saved_row():
    table = MagicMock()
    tables = {STORE_MEMBERS: table, 'aggregates': MagicMock(), 'projects': MagicMock()}
    with patch.object(saved_links, 'deployment_frozen', return_value=True), \
            patch.object(saved_links, 'mark_names', return_value=DEFAULT), \
            patch.object(saved_links, 'query_page', return_value=([{'sk': 'MIGRATION#marker'}], None)):
        assert saved_links.SavedLinkEraser(_run(), tables, JANE).step(None) is None
    table.get_item.assert_not_called()


def test_the_write_refuses_a_saved_link_changed_since_its_read(aws):
    key = _saved(aws)
    stale = {**_link(aws, key), 'created_by_name': 'Someone else'}
    eraser = saved_links.SavedLinkEraser(_run(), _tables(aws), JANE)
    assert eraser._write(key, stale, {'audience': {}}) is False
    assert JANE in _link(aws, key)['audience']['emails']


def test_only_the_deployments_erasure_by_email_applies():
    tables = {STORE_MEMBERS: object(), 'projects': object()}
    assert saved_links.applies(_run(), tables) is True
    assert saved_links.applies({**_run(), 'workspace_id': DEFAULT}, tables) is False
    assert saved_links.applies({**_run(), 'source': 'web'}, tables) is False
    assert saved_links.applies(_run(), {STORE_MEMBERS: object()}) is False


def _changing_table(reads: list[dict[str, Any]], writes: list[bool]) -> MagicMock:
    """voc-workspaces whose saved row reads come in turn and whose writes answer in turn (False: the condition failed)."""
    table = MagicMock()
    table.get_item.side_effect = [{'Item': row} if row else {} for row in reads]
    refused = ClientError({'Error': {'Code': 'ConditionalCheckFailedException'}}, 'UpdateItem')
    table.update_item.side_effect = [None if ok else refused for ok in writes]
    return table


def _row(*emails: str) -> dict[str, Any]:
    return {'pk': f'WS#{DEFAULT}', 'sk': f'MIGRATION#docshare#{SHARE}',
            'link': {'audience': {'mode': 'list', 'emails': list(emails), 'domains': ['example.org']}}}


def _step_once(table: MagicMock, run: dict[str, Any]) -> None:
    tables = {STORE_MEMBERS: table, 'aggregates': MagicMock(), 'projects': MagicMock()}
    with patch.object(saved_links, 'deployment_frozen', return_value=True), \
            patch.object(saved_links, 'mark_names', return_value=DEFAULT), \
            patch.object(saved_links, 'query_page', return_value=([{'sk': SHARE}], None)):
        saved_links.SavedLinkEraser(run, tables, JANE).step(None)


def test_a_row_changed_meanwhile_is_written_again_on_its_new_read():
    changed = _row(JANE, 'kim@example.com')
    table = _changing_table([_row(JANE), changed], [False, True])
    run = _run()
    _step_once(table, run)
    second = table.update_item.call_args_list[1].kwargs['ExpressionAttributeValues']
    assert second[':old'] == changed['link']   # conditioned on the new read
    assert second[':new']['audience']['emails'] == ['kim@example.com']
    assert run['project_rows_deidentified'] == 1


def test_a_row_that_stopped_naming_the_address_after_the_last_try_fails_nothing():
    table = _changing_table([_row(JANE), _row(JANE), _row(JANE), _row('kim@example.com')], [False, False, False])
    run = _run()
    _step_once(table, run)   # no RowKeptChanging: the row no longer names the address
    assert (table.update_item.call_count, run.get('project_rows_deidentified')) == (3, None)

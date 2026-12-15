"""``scripts/workspaces/migration_routes.py``, step 5's route ``participant-tokens`` (7.603.00, piece 5d-2b-1;
voc-lead's 18:06 of 12-15), and its undo by M4's rollback (``migration_unroute.py``), against moto DynamoDB.

A participant token's rows (voc-participants ``TOKEN#{sha}`` / ``RESPONSE`` or ``UNSUB``) are deployment-wide by
design: the emailed link carries the token alone. After the mark each one naming no workspace is listed in default's
index (``WS#{d}#PARTICIPANTS`` / ``TOKEN#{sha}``) and then stamped ``workspace_id`` = default, so a one-click
unsubscribe after the move reaches default's copy of its person, not the deployment's row for good. A workspace's own
token is left. M4's undo removes the stamp by the route's record. The modules are loaded by path."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from types import ModuleType
from typing import Any

import boto3
import pytest

from shared.digests import sha256_hex
from shared.participants_asks import UNSUBSCRIBE_SK, resolve_token, token_workspace
from shared.participants_store import mark_unsubscribed
from shared.test.migrate_scripts import loaded_script, rows_by_key
from shared.test.repo_paths import repo_root
from shared.test.routes_fixtures import DEFAULT_WS as WS
from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    FAMILY_TABLES,
    OTHER_WS,
    PARTICIPANTS,
    routes,
    routes_store,
    serving_records,
    store,
    tables,
)
from shared.test.routes_fixtures import MIGRATION_KEY as KEY
from shared.ws_repo import WorkspaceScope

#: The links' raw tokens (what an email carries) and their stored hashes.
OPT_OUT, SENT, THEIRS, ROUTED = ('u' * 43, 'r' * 43, 't' * 43, 'd' * 43)
OPT_OUT_HASH, SENT_HASH, THEIRS_HASH, ROUTED_HASH = (sha256_hex(token) for token in (OPT_OUT, SENT, THEIRS, ROUTED))
ROWS: list[dict[str, Any]] = []
PARTICIPANT_ROWS = [
    {'pk': f'TOKEN#{OPT_OUT_HASH}', 'sk': UNSUBSCRIBE_SK, 'person_id': 'per1'},
    {'pk': f'TOKEN#{SENT_HASH}', 'sk': 'RESPONSE', 'ask_id': 'ask1', 'person_id': 'per1', 'project_id': 'p1'},
    {'pk': f'TOKEN#{THEIRS_HASH}', 'sk': UNSUBSCRIBE_SK, 'person_id': 'per2', 'workspace_id': OTHER_WS},
    {'pk': f'TOKEN#{ROUTED_HASH}', 'sk': UNSUBSCRIBE_SK, 'person_id': 'per3', 'workspace_id': WS},
    # the person, the deployment's and default's copy (M2's participants step), both subscribed
    {'pk': 'PERSON#per1', 'sk': 'META', 'status': 'active'},
    {'pk': f'WS#{WS}#PERSON#per1', 'sk': 'META', 'status': 'active'},
]


@pytest.fixture(scope='module')
def unroute() -> Iterator[ModuleType]:
    yield from loaded_script('migration_unroute', repo_root() / 'scripts' / 'workspaces' / 'migration_unroute.py',
                             ('migration_unroute', 'migration_routes', 'migration_copy', 'migration_people',
                              'migration_quiet'))


def _participants() -> Any:
    return boto3.resource('dynamodb', region_name='us-east-1').Table(PARTICIPANTS)


def _token_rows() -> dict[tuple[str, str], dict[str, Any]]:
    return {key: row for key, row in rows_by_key(_participants()).items() if key[0].startswith('TOKEN#')}


def _index_rows() -> set[str]:
    return {key[1] for key in rows_by_key(_participants()) if key[0] == f'WS#{WS}#PARTICIPANTS'}


@pytest.mark.usefixtures('tables')
def test_the_route_stamps_and_lists_only_a_token_naming_no_workspace(routes, store):
    before = _token_rows()

    answer = routes.route_participant_tokens(store, WS, KEY, apply=True)

    assert {name: answer.get(name) for name in ('status', 'read', 'routed', 'already', 'elsewhere')} == {
        'status': 'ready', 'read': 4, 'routed': 2, 'already': 1, 'elsewhere': 1}
    after = _token_rows()
    stamped = {key for key, row in after.items() if row != before[key]}
    assert stamped == {(f'TOKEN#{OPT_OUT_HASH}', UNSUBSCRIBE_SK), (f'TOKEN#{SENT_HASH}', 'RESPONSE')}
    assert all(after[key] == {**before[key], 'workspace_id': WS} for key in stamped)
    assert _index_rows() == {f'TOKEN#{OPT_OUT_HASH}', f'TOKEN#{SENT_HASH}'}   # each listed, the routed one already


def test_the_route_records_every_token_serving_default(routes, tables, store):
    routes.route_participant_tokens(store, WS, KEY, apply=True)

    _projects, workspaces = tables
    records = serving_records(workspaces, 'participant-tokens')
    digests = {digest for record in records.values() if 'digests' in record for digest in routes.unpacked_digests(record)}
    serving = [row for row in _token_rows().values() if row.get('workspace_id') == WS]
    assert digests == {routes.serving_digest(KEY, row, routes.PARTICIPANT_TOKEN_ROUTING_FIELDS) for row in serving}
    assert len(digests) == 3
    assert (records.get('MIGRATION#serving#participant-tokens#end') or {}).get('done') is True


def test_a_dry_run_counts_and_writes_nothing(routes, tables, store):
    before = rows_by_key(_participants()), rows_by_key(tables[1])

    answer = routes.route_participant_tokens(store, WS, KEY, apply=False)

    assert (answer.get('outcome'), answer.get('routed')) == ('would_route', 2)
    assert (rows_by_key(_participants()), rows_by_key(tables[1])) == before


@pytest.mark.usefixtures('tables')
def test_after_the_route_an_unsubscribe_by_a_deployment_token_reaches_defaults_copy(routes, store):
    """The unsubscribe route's own steps (shared/participants_ask_routes.py ``unsubscribe``): the token's row, the
    workspace it names, the person's status in that scope. Before the route it was the deployment's row."""
    routes.route_participant_tokens(store, WS, KEY, apply=True)
    table = _participants()

    row = resolve_token(table, OPT_OUT, UNSUBSCRIBE_SK) or {}
    scope = token_workspace(row)
    assert scope == WorkspaceScope(WS)
    assert mark_unsubscribed(table, str(row.get('person_id')), workspace=scope)

    people = rows_by_key(table)
    assert people[(f'WS#{WS}#PERSON#per1', 'META')].get('status') == 'unsubscribed'
    assert people[('PERSON#per1', 'META')].get('status') == 'active'


@pytest.mark.usefixtures('tables')
def test_a_token_row_no_index_could_name_stops_the_route_named(routes, store):
    _participants().put_item(Item={'pk': 'TOKEN#not-a-hash', 'sk': UNSUBSCRIBE_SK, 'person_id': 'per9'})

    answer = routes.route_participant_tokens(store, WS, KEY, apply=True)

    assert (answer.get('status'), answer.get('reason')) == ('stopped', 'participant_token_malformed')


@pytest.mark.usefixtures('tables')
def test_a_token_changed_between_its_read_and_its_stamp_stops_the_route_named(routes, store):
    answer = routes.route_participant_tokens(replace(store, set_if_missing=lambda *_args: False), WS, KEY,
                                             apply=True)

    assert (answer.get('status'), answer.get('reason')) == ('stopped', 'participant_token_changed')
    assert len(_index_rows()) == 1   # the first token's index row put before its stamp was refused


def test_the_rollbacks_undo_removes_the_stamp_by_the_routes_record(routes, unroute, tables, store):
    before = _token_rows()
    routes.route_participant_tokens(store, WS, KEY, apply=True)
    undo_store = unroute.dynamodb_store(boto3.resource('dynamodb', region_name='us-east-1'),
                                        {**FAMILY_TABLES, 'voc-projects': tables[0].name}, tables[1].name)
    walk = unroute.Walk(undo_store, WS, KEY, True, lambda: None, routes.MAX_PAGES)

    answer = unroute.unroute_one(walk, 'participant-tokens')

    assert {name: answer.get(name) for name in ('status', 'read', 'unrouted')} == {
        'status': 'ready', 'read': 4, 'unrouted': 3}
    after = _token_rows()
    assert {key: row for key, row in after.items() if key != (f'TOKEN#{ROUTED_HASH}', UNSUBSCRIBE_SK)} == {
        key: row for key, row in before.items() if key != (f'TOKEN#{ROUTED_HASH}', UNSUBSCRIBE_SK)}
    assert 'workspace_id' not in after[(f'TOKEN#{ROUTED_HASH}', UNSUBSCRIBE_SK)]   # recorded serving: undone too


def test_the_undo_refuses_a_token_naming_default_the_route_never_recorded(routes, unroute, tables, store):
    routes.route_participant_tokens(store, WS, KEY, apply=True)
    _participants().put_item(Item={'pk': f"TOKEN#{'e' * 64}", 'sk': UNSUBSCRIBE_SK, 'person_id': 'per4',
                                   'workspace_id': WS})
    undo_store = unroute.dynamodb_store(boto3.resource('dynamodb', region_name='us-east-1'),
                                        {**FAMILY_TABLES, 'voc-projects': tables[0].name}, tables[1].name)
    walk = unroute.Walk(undo_store, WS, KEY, False, lambda: None, routes.MAX_PAGES)

    answer = unroute.unroute_one(walk, 'participant-tokens')

    assert (answer.get('status'), answer.get('reason')) == ('stopped', 'serving_row_not_recorded')


@pytest.mark.parametrize('field', ['person_id', 'ask_id', 'project_id'])
def test_the_undo_refuses_a_stamped_token_whose_person_ask_or_project_changed_since(routes, unroute, tables, store,
                                                                                    field):
    """The record digests every field that decides what a token does (its person, its ask, its project), so a stamped
    token changed in any of them since the route is no row the route recorded."""
    routes.route_participant_tokens(store, WS, KEY, apply=True)
    _participants().update_item(Key={'pk': f'TOKEN#{SENT_HASH}', 'sk': 'RESPONSE'}, UpdateExpression='SET #f = :v',
                                ExpressionAttributeNames={'#f': field}, ExpressionAttributeValues={':v': 'changed'})
    undo_store = unroute.dynamodb_store(boto3.resource('dynamodb', region_name='us-east-1'),
                                        {**FAMILY_TABLES, 'voc-projects': tables[0].name}, tables[1].name)
    walk = unroute.Walk(undo_store, WS, KEY, False, lambda: None, routes.MAX_PAGES)

    answer = unroute.unroute_one(walk, 'participant-tokens')

    assert (answer.get('status'), answer.get('reason')) == ('stopped', 'serving_row_not_recorded')


@pytest.mark.usefixtures('tables')
def test_a_token_stored_with_a_null_workspace_is_left_as_it_fails_closed(routes, store):
    """``token_workspace`` refuses a stored null (such a token unsubscribes nobody today): a stamp would bring it back,
    so the route counts it ``elsewhere`` and writes nothing for it, neither the stamp nor an index row."""
    dead = 'TOKEN#' + 'f' * 64
    _participants().put_item(Item={'pk': dead, 'sk': UNSUBSCRIBE_SK, 'person_id': 'per5', 'workspace_id': None})

    answer = routes.route_participant_tokens(store, WS, KEY, apply=True)

    assert (answer.get('routed'), answer.get('elsewhere')) == (2, 2)
    assert rows_by_key(_participants())[(dead, UNSUBSCRIBE_SK)].get('workspace_id', 'absent') is None
    assert dead not in _index_rows()


@pytest.mark.usefixtures('tables')
def test_each_tokens_index_row_is_put_before_its_stamp(routes, store):
    """Default's hard delete releases only the tokens its index lists, so a stamp never lands before its row."""
    log: list[tuple[str, str]] = []

    def put_row(table: str, item: Any) -> None:
        log.append(('index', str(item['sk']).removeprefix('TOKEN#')))
        store.put_row(table, item)

    def set_if_missing(table: str, key: dict[str, str], attribute: str, value: str) -> bool:
        log.append(('stamp', key['pk'].removeprefix('TOKEN#')))
        return store.set_if_missing(table, key, attribute, value)

    routes.route_participant_tokens(replace(store, put_row=put_row, set_if_missing=set_if_missing), WS, KEY, apply=True)

    assert sorted(log) == sorted([(kind, token) for token in (OPT_OUT_HASH, SENT_HASH) for kind in ('index', 'stamp')])
    assert all(log.index(('index', token)) < log.index(('stamp', token)) for token in (OPT_OUT_HASH, SENT_HASH))


def test_a_rerun_over_shifted_pages_keeps_every_stamped_token_recorded(routes, unroute, tables):
    """The Scan's pages need not fall alike on a rerun (the table changes under the freeze). A rerun whose first page
    now holds other rows (here none of the tokens: an opt-out's or an index row's place) and that then stops leaves
    every token an earlier walk stamped in the record, so the undo still accepts them."""
    whole = routes_store(routes, tables)   # one page: every token recorded under page 0
    assert routes.route_participant_tokens(whole, WS, KEY, apply=True).get('status') == 'ready'
    shifted = replace(whole, scan_page=lambda _table, _head, _fields, _cursor: ([], {'pk': 'PERSON#x', 'sk': 'META'}))
    pages: list[int] = []

    def lost_after_one() -> None:
        pages.append(1)
        if len(pages) > 1:
            raise routes.RouteStopped('lock_lost')

    rerun = routes.route_participant_tokens(shifted, WS, KEY, apply=True, guard=lost_after_one)
    undo_store = unroute.dynamodb_store(boto3.resource('dynamodb', region_name='us-east-1'),
                                        {**FAMILY_TABLES, 'voc-projects': tables[0].name}, tables[1].name)
    walk = unroute.Walk(undo_store, WS, KEY, False, lambda: None, routes.MAX_PAGES)

    answer = unroute.unroute_one(walk, 'participant-tokens')

    assert rerun.get('reason') == 'lock_lost'
    assert (answer.get('status'), answer.get('unrouted')) == ('ready', 3), answer


@pytest.mark.usefixtures('tables')
def test_the_stores_stamp_refuses_a_row_whose_workspace_is_stored_null(store):
    """``set_if_missing`` itself, at DynamoDB: a stored null is no missing attribute (``set_if_absent`` would take it)."""
    dead = {'pk': 'TOKEN#' + 'f' * 64, 'sk': UNSUBSCRIBE_SK}
    _participants().put_item(Item={**dead, 'person_id': 'per5', 'workspace_id': None})

    assert store.set_if_missing(PARTICIPANTS, dead, 'workspace_id', WS) is False
    assert rows_by_key(_participants())[(dead['pk'], dead['sk'])].get('workspace_id', 'absent') is None


@pytest.mark.usefixtures('tables')
def test_a_token_row_of_another_kind_stops_the_route_named(routes, store):
    _participants().put_item(Item={'pk': 'TOKEN#' + 'a' * 64, 'sk': 'OTHER', 'person_id': 'per9'})

    answer = routes.route_participant_tokens(store, WS, KEY, apply=True)

    assert (answer.get('status'), answer.get('reason')) == ('stopped', 'participant_token_malformed')


def test_a_rerun_over_the_same_pages_records_each_token_once(routes, tables, store):
    """The cumulative record keeps each digest once, its count the digests it holds."""
    routes.route_participant_tokens(store, WS, KEY, apply=True)
    routes.route_participant_tokens(store, WS, KEY, apply=True)

    record = serving_records(tables[1], 'participant-tokens').get('MIGRATION#serving#participant-tokens#000000') or {}
    digests = routes.unpacked_digests(record) if 'digests' in record else []
    assert (record.get('count'), len(digests), len(set(digests))) == (3, 3, 3)


def test_the_undos_participant_tokens_scan_takes_its_own_page_cap(routes, unroute, tables):
    """(7.603.00, 5d-3a) A page a row: the undo's Scan stops at its own cap (``scan_pages``), never at M1's
    ``max_pages``, which the other routes keep."""
    one_a_page = routes_store(routes, tables, page_rows=1)
    assert routes.route_participant_tokens(one_a_page, WS, KEY, apply=True).get('status') == 'ready'
    undo_store = unroute.dynamodb_store(boto3.resource('dynamodb', region_name='us-east-1'),
                                        {**FAMILY_TABLES, 'voc-projects': tables[0].name}, tables[1].name, page_rows=1)

    capped = unroute.unroute_one(unroute.Walk(undo_store, WS, KEY, False, lambda: None, 100, scan_pages=2),
                                 'participant-tokens')
    sized = unroute.unroute_one(unroute.Walk(undo_store, WS, KEY, False, lambda: None, 2, scan_pages=100),
                                'participant-tokens')

    assert (capped.get('status'), capped.get('reason')) == ('stopped', 'page_cap_reached')
    assert (sized.get('status'), sized.get('unrouted')) == ('ready', 3)


@pytest.mark.usefixtures('tables')
def test_a_dry_run_stops_on_a_token_row_of_another_kind_too_and_writes_nothing(routes, store):
    _participants().put_item(Item={'pk': 'TOKEN#' + 'a' * 64, 'sk': 'OTHER', 'person_id': 'per9'})
    before = rows_by_key(_participants())

    answer = routes.route_participant_tokens(store, WS, KEY, apply=False)

    assert (answer.get('status'), answer.get('reason')) == ('stopped', 'participant_token_malformed')
    assert rows_by_key(_participants()) == before

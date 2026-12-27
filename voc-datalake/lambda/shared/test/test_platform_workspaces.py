"""shared/platform_workspaces.py: creating and listing workspaces (docs/multi-workspace.md, Control plane)."""
import ast
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.exceptions import ConflictError, ValidationError
from shared.platform_workspaces import (
    DEFAULT_GUARD_ATTRIBUTES,
    LISTING_PK,
    SLUG_TAKEN,
    WORKSPACE_CREATED,
    NewWorkspace,
    create_default,
    create_workspace,
    list_workspaces,
    migrating_default,
    new_workspace_id,
    parse_new_workspace,
)
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace import is_workspace_id
from shared.workspace_ids import RESERVED_WORKSPACE_SLUGS

LAMBDA_DIR = Path(__file__).resolve().parents[2]
AT = '2026-11-12T09:00:00+00:00'
CREATOR = 'sub-pat'
ACME = NewWorkspace(name='Acme Outfitters', slug='acme')


@pytest.fixture
def table() -> Iterator:
    with mock_aws():
        yield create_pk_sk_table('workspaces')


def _partition(table, pk):
    return table.query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': pk})['Items']


def _create(table, new=ACME, creator=CREATOR):
    with patch('shared.platform_workspaces.now_iso', return_value=AT):
        return create_workspace(table, new, creator)


# ── Validation ───────────────────────────────────────────────────────────────

def test_a_valid_body_is_trimmed_and_kept():
    assert parse_new_workspace({'name': '  Acme Outfitters ', 'slug': 'acme-2'}) == NewWorkspace('Acme Outfitters',
                                                                                                    'acme-2')


@pytest.mark.parametrize(('body', 'message'), [
    ({'slug': 'acme'}, 'name is required'),
    ({'name': '   ', 'slug': 'acme'}, 'name is required'),
    ({'name': 'x' * 81, 'slug': 'acme'}, 'at most 80'),
    ({'name': 7, 'slug': 'acme'}, 'name must be a string'),
    ({'name': 'Acme\x07', 'slug': 'acme'}, 'control characters'),
    ({'name': 'Acme'}, 'slug must be'),
    ({'name': 'Acme', 'slug': 'ac'}, 'slug must be'),
    ({'name': 'Acme', 'slug': 'a' * 41}, 'slug must be'),
    ({'name': 'Acme', 'slug': 'Acme'}, 'slug must be'),
    ({'name': 'Acme', 'slug': 'acme_co'}, 'slug must be'),
    ({'name': 'Acme', 'slug': '-acme'}, 'slug must be'),
    ({'name': 'Acme', 'slug': 'acme-'}, 'slug must be'),
    ({'name': 'Acme', 'slug': ' acme'}, 'slug must be'),
    ({'name': 'Acme', 'slug': 'platform'}, 'reserved'),
    ({'name': 'Acme', 'slug': 'acme', 'status': 'deleting'}, 'Unknown field'),
], ids=['no-name', 'blank-name', 'long-name', 'name-type', 'control', 'no-slug', 'short-slug', 'long-slug',
        'upper-slug', 'underscore', 'leading-dash', 'trailing-dash', 'space', 'reserved', 'unknown-field'])
def test_a_bad_body_is_a_400_that_says_what_to_fix(body, message):
    with pytest.raises(ValidationError, match=message):
        parse_new_workspace(body)


@pytest.mark.parametrize('slug', sorted(RESERVED_WORKSPACE_SLUGS))
def test_every_reserved_slug_is_refused(slug):
    with pytest.raises(ValidationError, match='reserved'):
        parse_new_workspace({'name': 'Acme', 'slug': slug})


def test_the_slug_limits_are_3_and_40_characters():
    assert [parse_new_workspace({'name': 'A', 'slug': slug}).slug for slug in ('a1b', 'a' * 40)] == ['a1b', 'a' * 40]


# ── The id ───────────────────────────────────────────────────────────────────

def test_a_new_id_is_ws_and_a_ulid():
    ids = {new_workspace_id() for _ in range(200)}
    assert len(ids) == 200
    assert all(is_workspace_id(ws) for ws in ids)


def test_the_id_starts_with_the_time_so_ids_sort_by_creation():
    with patch('shared.platform_workspaces.secrets.randbits', return_value=0):
        assert new_workspace_id(0) == 'ws_' + '0' * 26
        assert new_workspace_id(1) == 'ws_' + '0' * 9 + '1' + '0' * 16
        assert new_workspace_id((1 << 48) - 1) == 'ws_7' + 'Z' * 9 + '0' * 16
        assert new_workspace_id(1) < new_workspace_id(2)


def test_the_random_part_uses_crockford_base32():
    with patch('shared.platform_workspaces.secrets.randbits', return_value=(1 << 80) - 1):
        assert new_workspace_id(0) == 'ws_' + '0' * 10 + 'Z' * 16


# ── Create: one transaction ──────────────────────────────────────────────────

def test_create_writes_every_row_in_one_transaction(table):
    with patch.object(table.meta.client, 'transact_write_items', wraps=table.meta.client.transact_write_items) as tx:
        ws = _create(table)
    [call] = tx.call_args_list
    items = call.kwargs['TransactItems']
    assert [item['Put']['Item']['pk'] for item in items] == [
        'SLUG#acme', f'WS#{ws}', f'WS#{ws}', f'USER#{CREATOR}', LISTING_PK, f'AUDIT#WS#{ws}']
    assert {item['Put']['ConditionExpression'] for item in items} == {'attribute_not_exists(pk)'}
    assert {item['Put']['TableName'] for item in items} == {'workspaces'}
    # A retried create whose first attempt landed is idempotent, not a false 409 on its own slug.
    assert call.kwargs['ClientRequestToken'] == ws


def test_create_stores_the_workspace_its_admin_and_its_audit_row(table):
    ws = _create(table)
    assert _partition(table, 'SLUG#acme') == [{'pk': 'SLUG#acme', 'sk': 'META', 'workspace_id': ws, 'created_at': AT}]
    assert sorted(_partition(table, f'WS#{ws}'), key=lambda row: row['sk']) == [
        {'pk': f'WS#{ws}', 'sk': f'MEMBER#{CREATOR}', 'role': 'admin', 'invited_by': CREATOR, 'joined_at': AT},
        {'pk': f'WS#{ws}', 'sk': 'META', 'name': 'Acme Outfitters', 'slug': 'acme', 'status': 'active',
         'created_by': CREATOR, 'created_at': AT},
    ]
    assert _partition(table, f'USER#{CREATOR}') == [
        {'pk': f'USER#{CREATOR}', 'sk': f'WS#{ws}', 'name': 'Acme Outfitters', 'slug': 'acme', 'role': 'admin'}]
    [audit] = _partition(table, f'AUDIT#WS#{ws}')
    assert audit['sk'].startswith(f'{AT}#')
    assert {k: audit[k] for k in ('kind', 'actor', 'at', 'slug')} == {
        'kind': WORKSPACE_CREATED, 'actor': CREATOR, 'at': AT, 'slug': 'acme'}


def test_no_row_the_create_writes_carries_a_ttl(table):
    _create(table)
    rows = table.scan()['Items']
    assert len(rows) == 6
    assert [row['pk'] for row in rows if 'ttl' in row] == []


# voc-workspaces holds primary data (members, audit) beside invites, and its TTL attribute is `ttl`: only an
# `INVITE#` row may carry one, and the one exception, the member notice's `NOTICE#{sub}` guard (below; 7.92.00, for
# the owner to agree: docs/multi-workspace.md, Tenet questions, settled). No writer here writes invites (adding a
# member is immediate, shared/workspace_members.py), so none of these modules may name the attribute at all.
VOC_WORKSPACES_WRITERS = ('shared/workspace.py', 'shared/platform_workspaces.py', 'shared/workspace_members.py',
                          'api/workspaces_handler.py')


@pytest.mark.parametrize('module', VOC_WORKSPACES_WRITERS)
def test_only_invite_rows_may_carry_a_ttl_and_no_writer_writes_one(module):
    tree = ast.parse((LAMBDA_DIR / module).read_text(encoding='utf-8'))
    named = [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and node.value == 'ttl']
    assert named == [], (f'{module} names the TTL attribute; only an INVITE# row may carry it, and a NOTICE# row '
                         'from shared/member_notice.py')


# The one exception (docs/multi-workspace.md, Control plane): the member notice's daily guard, `WS#{ws}` /
# `NOTICE#{sub}`, a row that holds no address or name and must expire. Its module is the one other writer that names
# the attribute, and every row it writes is a NOTICE# row.
TTL_WRITERS = {'shared/member_notice.py': 'NOTICE#'}


def _names_ttl(module: str) -> bool:
    tree = ast.parse((LAMBDA_DIR / module).read_text(encoding='utf-8'))
    return any(isinstance(node, ast.Constant) and node.value == 'ttl' for node in ast.walk(tree))


def test_the_notice_guard_is_the_one_writer_that_names_the_ttl():
    writers = (*VOC_WORKSPACES_WRITERS, *TTL_WRITERS)
    assert [module for module in writers if _names_ttl(module)] == list(TTL_WRITERS)
    # It is not one of the members' or creation's modules: those stay without the attribute (above).
    assert not set(TTL_WRITERS) & set(VOC_WORKSPACES_WRITERS)


def test_the_notice_guard_writes_ttl_only_on_its_notice_rows():
    from unittest.mock import MagicMock

    from shared.member_notice import notify_added_member
    from shared.workspace import WorkspaceContext
    from shared.workspace_members import Account

    table, ses = MagicMock(), MagicMock()
    context = WorkspaceContext(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', role='admin', name='Acme', slug='acme',
                               platform_admin=False)
    with patch('shared.outbound_mail.get_sesv2_client', return_value=ses):
        assert notify_added_member(table, context, Account('sub-nia', 'nia@example.com', '', False), 'viewer',
                                   env={'EMAIL_FROM': 'n@voc.example.com', 'FRONTEND_URL': 'https://voc.example.com'})
    [put] = table.put_item.call_args_list
    item = put.kwargs['Item']
    assert (item['pk'], item['sk']) == (f'WS#{context.ws}', 'NOTICE#sub-nia')
    assert item['sk'].startswith(TTL_WRITERS['shared/member_notice.py'])
    assert set(item) == {'pk', 'sk', 'ttl', 'sent_at'}
    assert [name for name, *_ in table.method_calls] == ['put_item']  # no other write


def test_a_slug_that_is_taken_is_a_409_and_writes_nothing(table):
    _create(table)
    before = table.scan()['Items']
    with pytest.raises(ConflictError, match=SLUG_TAKEN):
        _create(table, NewWorkspace(name='Another Acme', slug='acme'), creator='sub-other')
    assert table.scan()['Items'] == before


def test_a_transaction_that_fails_otherwise_propagates(table):
    fault = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}},
                        'TransactWriteItems')
    with patch.object(table.meta.client, 'transact_write_items', side_effect=fault), \
            pytest.raises(ClientError, match='ProvisionedThroughput'):
        _create(table)


def test_a_collision_on_another_row_is_not_a_slug_conflict(table):
    reasons: list = [{'Code': 'None'}, {'Code': 'ConditionalCheckFailed'}]
    fault = ClientError({'Error': {'Code': 'TransactionCanceledException', 'Message': 'x'},
                         'CancellationReasons': reasons}, 'TransactWriteItems')
    with patch.object(table.meta.client, 'transact_write_items', side_effect=fault), \
            pytest.raises(ClientError, match='TransactionCanceled'):
        _create(table)


def test_a_new_workspace_is_ready_at_once_in_one_transaction(table):
    """Decision 19: nothing is made after the transaction (no secret), the one write; nothing updates the rows later.
    Since 8.00.00 (G170) neither META nor the listing row carries ``secret_status``, and the list answers none."""
    with patch.object(table.meta.client, 'transact_write_items', wraps=table.meta.client.transact_write_items) as tx:
        ws = _create(table)

    [_call] = tx.call_args_list
    assert 'secret_status' not in table.get_item(Key={'pk': f'WS#{ws}', 'sk': 'META'})['Item']
    assert [row for row in _partition(table, LISTING_PK) if 'secret_status' in row] == []
    assert ['secret_status' in w for w in list_workspaces(table, limit=10, cursor=None)[0]] == [False]


def test_a_listing_row_written_before_8_00_keeps_its_secret_status_but_the_list_never_answers_it(table):
    """Stored rows stay as they were (never rewritten for it); nothing reads the field."""
    ws = _create(table)
    [row] = _partition(table, LISTING_PK)
    table.put_item(Item={**row, 'secret_status': 'ready'})
    [listed] = list_workspaces(table, limit=10, cursor=None)[0]
    assert (listed['id'], 'secret_status' in listed) == (ws, False)


# ── List ─────────────────────────────────────────────────────────────────────

def _seed(table, names):
    with patch('shared.platform_workspaces.now_iso', return_value=AT):
        return {name: create_workspace(table, NewWorkspace(name=name, slug=f'slug-{n}'), CREATOR)
                for n, name in enumerate(names)}


def test_the_list_is_every_workspace_by_name(table):
    ids = _seed(table, ['zephyr', 'Acme', 'birch'])
    workspaces, cursor = list_workspaces(table, limit=25, cursor=None)
    assert workspaces == [
        {'id': ids['Acme'], 'name': 'Acme', 'slug': 'slug-1', 'status': 'active', 'created_at': AT, 'trial': None},
        {'id': ids['birch'], 'name': 'birch', 'slug': 'slug-2', 'status': 'active', 'created_at': AT, 'trial': None},
        {'id': ids['zephyr'], 'name': 'zephyr', 'slug': 'slug-0', 'status': 'active', 'created_at': AT, 'trial': None},
    ]
    assert cursor is None


def test_the_list_pages_with_an_opaque_cursor(table):
    _seed(table, ['a1', 'b2', 'c3', 'd4', 'e5'])
    pages, cursor = [], None
    while True:
        page, cursor = list_workspaces(table, limit=2, cursor=cursor)
        pages.append([w['name'] for w in page])
        if cursor is None:
            break
    assert [name for page in pages for name in page] == ['a1', 'b2', 'c3', 'd4', 'e5']
    assert all(len(page) <= 2 for page in pages)


def test_the_list_is_one_query_of_the_listing_partition_never_a_scan(table):
    _seed(table, ['Acme'])
    with patch.object(table, 'scan', side_effect=AssertionError('no scan')), \
            patch.object(table, 'query', wraps=table.query) as query:
        list_workspaces(table, limit=25, cursor=None)
    [call] = query.call_args_list
    assert call.kwargs['ExpressionAttributeValues'] == {':pk': LISTING_PK}
    assert (call.kwargs['Limit'], call.kwargs['ConsistentRead']) == (25, True)


@pytest.mark.parametrize('cursor', ['not-base64-json', 'eyJwayI6IlVTRVIjc3ViLXBhdCIsInNrIjoiV1MjeCJ9'],
                         ids=['garbage', 'other-partition'])
def test_a_cursor_from_elsewhere_is_refused(table, cursor):
    with pytest.raises(ValueError, match='not valid'):
        list_workspaces(table, limit=25, cursor=cursor)


def test_a_malformed_listing_row_is_left_out_and_counted(table):
    _seed(table, ['Acme'])
    table.put_item(Item={'pk': LISTING_PK, 'sk': 'broken#ws_bad', 'workspace_id': 'ws_bad', 'name': 'Broken'})
    with patch('shared.platform_workspaces.logger') as logger:
        workspaces, _ = list_workspaces(table, limit=25, cursor=None)
    assert [w['name'] for w in workspaces] == ['Acme']
    logger.warning.assert_called_once_with('Left out malformed workspace listing rows', extra={'count': 1})


# ── 7.345.00: the migration's default while it copies ────────────────────────

def test_the_migrations_default_is_found_only_while_it_is_migrating(table):
    assert migrating_default(table) is None  # no default yet
    ws = create_default(table, AT)
    assert migrating_default(table) == ws
    table.update_item(Key={'pk': f'WS#{ws}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                      ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':a': 'active'})
    assert migrating_default(table) is None  # after the mark it is a workspace of its own


def test_a_default_slug_held_by_an_admins_workspace_is_no_migration_copy(table):
    """An admin's workspace may hold the slug (M1 refuses the migration then): its status is never ``migrating``."""
    ws = create_workspace(table, NewWorkspace(name='Default', slug='default'), CREATOR)
    assert (ws, migrating_default(table)) == (ws, None)


@pytest.mark.parametrize('guard', [{}, {'workspace_id': 'not-a-workspace'}, {'workspace_id': 7}])
def test_a_guard_naming_no_workspace_is_no_default(guard):
    from unittest.mock import MagicMock
    table = MagicMock()
    answers = iter([{'Item': {'pk': 'SLUG#default', 'sk': 'META', **guard}}])
    table.get_item.side_effect = lambda **_request: next(answers, {})   # the guard row; nothing else stands
    assert migrating_default(table) is None
    # no status read for no workspace; 7.496.00: the freeze is read (a guard naming no workspace while the freeze and
    # a mark stand is a fault), and with no freeze nothing more
    assert table.get_item.call_count == 2
    assert table.get_item.call_args_list[1].kwargs['Key'] == {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}   # the freeze


def test_the_reads_are_strongly_consistent_and_project_what_the_grant_allows():
    """LOCKSTEP with lib/stacks/retention-worker.ts: the guard read names its workspace only, the status read the
    status only (the worker's GetItem grants hold each to those attributes)."""
    from unittest.mock import MagicMock
    ws = new_workspace_id()
    table = MagicMock()
    table.get_item.side_effect = [{'Item': {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': ws}},
                                  {'Item': {'pk': f'WS#{ws}', 'sk': 'META', 'status': 'migrating'}}]
    assert migrating_default(table) == ws
    guard, status = (call.kwargs for call in table.get_item.call_args_list)
    assert (guard['Key'], guard['ConsistentRead']) == ({'pk': 'SLUG#default', 'sk': 'META'}, True)
    assert tuple(guard['ExpressionAttributeNames'].values()) == DEFAULT_GUARD_ATTRIBUTES == ('pk', 'sk', 'workspace_id')
    assert (status['Key'], status['ConsistentRead']) == ({'pk': f'WS#{ws}', 'sk': 'META'}, True)
    assert tuple(status['ExpressionAttributeNames'].values()) == ('pk', 'sk', 'status')


def test_a_failed_read_raises_never_read_as_no_default():
    from unittest.mock import MagicMock
    table = MagicMock()
    table.get_item.side_effect = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    with pytest.raises(ClientError):
        migrating_default(table)

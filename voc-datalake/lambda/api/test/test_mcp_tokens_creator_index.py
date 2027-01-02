"""``GET /connect/tokens`` reads a user's tokens through the creator index (moto).

The pointer rows (``CREATOR#{sub}#TOKEN#{id}``, shared/mcp_global_tokens.py) turn
"my tokens" into a key-condition Query on the caller's prefix plus a consistent
BatchGetItem — no Scan and no read of the whole ``MCPGTOKEN`` partition once the
index's mark exists. Before it exists the list completes the index itself (8.00.00,
G113: shared/mcp_creator_index.py) and keeps the caller's pre-index tokens listed, so
none vanishes. The manual backfill script (scripts/mcp_tokens/backfill_creator_index.py)
is exercised against the same table.
"""
from __future__ import annotations

import sys
from collections.abc import Iterator
from contextlib import nullcontext
from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key
from global_mcp_world import World, global_mcp_world

import mcp_tokens_handler
from shared import mcp_creator_index, mcp_oauth_grants
from shared import mcp_global_tokens as gt
from shared.test.repo_paths import load_module_from_path, repo_root

NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)

_SCRIPT = repo_root() / 'scripts' / 'mcp_tokens' / 'backfill_creator_index.py'


@pytest.fixture
def world(lambda_context) -> Iterator[World]:
    with global_mcp_world(lambda_context) as built:
        yield built


@pytest.fixture(scope='module')
def backfill():
    module = load_module_from_path('backfill_creator_index', _SCRIPT)
    try:
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


class _QuerySpy:
    """Records every Query on the projects table; optionally forces 1-item pages."""

    def __init__(self, table: Any, page_size: int | None = None):
        self.page_size = page_size
        self.calls: list[dict] = []
        self._query = table.query

    def __call__(self, **kwargs: Any) -> dict:
        self.calls.append(kwargs)
        if self.page_size:
            kwargs = {**kwargs, 'Limit': self.page_size}
        return self._query(**kwargs)

    def sort_key_prefixes(self) -> list[str]:
        prefixes = []
        for call in self.calls:
            _, sk_condition = call['KeyConditionExpression']._values
            assert sk_condition.expression_operator == 'begins_with'
            prefixes.append(sk_condition._values[1])
        return prefixes


def _list(world: World, username: str, spy: _QuerySpy | None = None) -> list[dict]:
    with patch.object(world.projects, 'query', spy) if spy else nullcontext(), \
            patch.object(world.projects, 'scan', side_effect=AssertionError('no Scan')):
        status, body = world.tokens_api(username, 'GET', '/connect/tokens')
    assert status == 200, body
    return body['tokens']


def _legacy_token(world: World, username: str, token_id: str) -> None:
    """A row as minted BEFORE the index: the token row with no pointer."""
    world.projects.put_item(Item={
        'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.token_sk(token_id), 'token_id': token_id, 'name': 'old',
        'secret_hash': 'x', 'scope': 'read', 'created_by': world.subs[username],
        'created_at': '2026-01-01T00:00:00+00:00', 'expires_at': '2099-01-01T00:00:00+00:00',
    })


def _grant(world: World, username: str) -> str:
    """An OAuth grant of ``username`` (shared/mcp_oauth_grants.py), as the consent writes it; its id."""
    item = mcp_oauth_grants.grant_item(subject=world.subs[username], username=username, is_admin=False,
                                       client_id='client-1', client_kind='kiro', scope='read', project_id=None,
                                       code_challenge='c' * 43, now=NOW, workspace=None)
    world.projects.put_item(Item=item)
    return str(item['token_id'])


def _mark_backfilled(world: World) -> None:
    world.projects.put_item(Item={'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.CREATOR_INDEX_MARKER_SK})


class TestTheIndexedList:
    def test_a_mint_writes_the_pointer_beside_the_token(self, world):
        minted = world.mint('alice', scope='read')
        pointer = world.projects.get_item(
            Key={'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.creator_index_sk(world.subs['alice'], minted['token_id'])},
        )['Item']
        assert pointer['token_id'] == minted['token_id']
        assert 'secret_hash' not in pointer

    def test_once_backfilled_only_the_callers_prefix_is_queried(self, world):
        mine = {world.mint('alice', scope='read')['token_id'] for _ in range(3)}
        for _ in range(4):
            world.mint('bob', scope='read')
        _mark_backfilled(world)
        spy = _QuerySpy(world.projects)

        listed = _list(world, 'alice', spy)

        assert {t['token_id'] for t in listed} == mine
        assert set(spy.sort_key_prefixes()) == {gt.creator_index_prefix(world.subs['alice'])}
        assert all('FilterExpression' not in call for call in spy.calls)

    def test_pointer_pages_are_followed_to_the_end(self, world):
        mine = {world.mint('alice', scope='read')['token_id'] for _ in range(5)}
        _mark_backfilled(world)
        spy = _QuerySpy(world.projects, page_size=1)

        assert {t['token_id'] for t in _list(world, 'alice', spy)} == mine
        assert len(spy.calls) >= 5  # one item per page: pagination, not one big read

    def test_other_users_tokens_are_never_returned(self, world):
        bobs = world.mint('bob', scope='write')
        # A stray pointer under alice's prefix naming bob's token must not leak it.
        world.projects.put_item(Item=gt.creator_index_item(world.subs['alice'], bobs['token_id'], 'x'))
        _mark_backfilled(world)

        assert _list(world, 'alice') == []
        assert [t['token_id'] for t in _list(world, 'bob')] == [bobs['token_id']]

    def test_revoke_and_the_cap_work_through_the_index(self, world):
        with patch.object(gt, 'MAX_ACTIVE_TOKENS_PER_USER', 1):
            first = world.mint('alice', scope='read')
            assert world.tokens_api('alice', 'POST', '/connect/tokens', {'name': 'x', 'scope': 'read'})[0] == 409
            world.tokens_api('alice', 'DELETE', f"/connect/tokens/{first['token_id']}")
            assert world.tokens_api('alice', 'POST', '/connect/tokens', {'name': 'x', 'scope': 'read'})[0] == 200


class TestTheOldLayoutUntilBackfilled:
    def test_a_pre_index_token_is_still_listed_without_the_marker(self, world):
        _legacy_token(world, 'alice', 'tok_legacy0000000001')
        _legacy_token(world, 'bob', 'tok_legacy0000000002')
        new = world.mint('alice', scope='read')

        listed = {t['token_id'] for t in _list(world, 'alice')}

        assert listed == {'tok_legacy0000000001', new['token_id']}

    def test_the_marker_stops_the_partition_read(self, world):
        _legacy_token(world, 'alice', 'tok_legacy0000000001')
        _mark_backfilled(world)
        spy = _QuerySpy(world.projects)

        assert _list(world, 'alice', spy) == []  # marked, so the partition is never read again
        assert gt.token_sk('') not in spy.sort_key_prefixes()


def _pointer(world: World, username: str, token_id: str) -> dict | None:
    return world.projects.get_item(Key={'pk': gt.GLOBAL_TOKEN_PK,
                                        'sk': gt.creator_index_sk(world.subs[username], token_id)}).get('Item')


def _mark(world: World) -> dict | None:
    return world.projects.get_item(Key=dict(mcp_creator_index.MARK_KEY)).get('Item')


class TestTheListCompletesTheIndex:
    """(8.00.00, G113) No operator step: the first list without the mark indexes every pre-index token, of every
    minter, then marks; from then on the list reads the index alone."""

    def test_one_list_indexes_every_minters_old_tokens_and_marks(self, world):
        _legacy_token(world, 'alice', 'tok_legacy0000000001')
        _legacy_token(world, 'bob', 'tok_legacy0000000002')

        assert {t['token_id'] for t in _list(world, 'alice')} == {'tok_legacy0000000001'}

        assert _pointer(world, 'alice', 'tok_legacy0000000001') is not None
        assert _pointer(world, 'bob', 'tok_legacy0000000002') is not None
        mark = _mark(world)
        assert mark is not None
        assert (mark['token_rows'], mark['skipped_malformed'], mark['by']) == (2, 0, 'voc-mcp-tokens-api')

    def test_once_marked_the_next_list_reads_the_callers_prefix_alone(self, world):
        _legacy_token(world, 'alice', 'tok_legacy0000000001')
        _list(world, 'alice')
        with patch.dict(mcp_tokens_handler._index_state, {'complete': False}):   # a cold container
            spy = _QuerySpy(world.projects)
            listed = _list(world, 'bob', spy) + _list(world, 'alice', spy)
        assert [t['token_id'] for t in listed] == ['tok_legacy0000000001']
        assert gt.token_sk('') not in spy.sort_key_prefixes()

    def test_a_pass_over_its_cap_leaves_the_rest_and_the_mark_to_the_next_list(self, world):
        _legacy_token(world, 'alice', 'tok_legacy0000000001')
        _legacy_token(world, 'alice', 'tok_legacy0000000002')
        with patch.object(mcp_creator_index, 'MAX_POINTERS_PER_PASS', 1):
            first = {t['token_id'] for t in _list(world, 'alice')}
            assert _mark(world) is None
            second = {t['token_id'] for t in _list(world, 'alice')}
        assert first == second == {'tok_legacy0000000001', 'tok_legacy0000000002'}
        assert _pointer(world, 'alice', 'tok_legacy0000000002') is not None
        assert _mark(world) is not None

    def test_a_pointer_already_there_is_kept_byte_for_byte(self, world):
        _legacy_token(world, 'alice', 'tok_legacy0000000001')
        world.projects.put_item(Item=gt.creator_index_item(world.subs['alice'], 'tok_legacy0000000001', 'concurrent'))
        _list(world, 'alice')
        pointer = _pointer(world, 'alice', 'tok_legacy0000000001')
        assert pointer is not None
        assert pointer['created_at'] == 'concurrent'

    def test_a_row_no_pointer_can_key_is_counted_on_the_mark_never_indexed(self, world):
        world.projects.put_item(Item={'pk': gt.GLOBAL_TOKEN_PK, 'sk': 'TOKEN#tok_x', 'token_id': 'tok_x'})
        _list(world, 'alice')
        mark = _mark(world)
        assert mark is not None
        assert mark['skipped_malformed'] == 1
        pointers = world.projects.query(KeyConditionExpression=Key('pk').eq(gt.GLOBAL_TOKEN_PK)
                                        & Key('sk').begins_with(gt.CREATOR_INDEX_SK_PREFIX))['Items']
        assert pointers == []

    def test_an_oauth_grant_is_never_indexed_nor_listed_as_a_token(self, world):
        # review 8.00.00 mcp-auth-02: a grant shares the tokens' layout (oag_…); the pass indexed and listed it, its
        # revoke a 404 and its row spending the person's token cap.
        grant = _grant(world, 'alice')
        _list(world, 'alice')
        assert _pointer(world, 'alice', grant) is None
        assert (_mark(world) or {}).get('skipped_grants') == 1
        assert [token['token_id'] for token in _list(world, 'alice')] == []

    def test_a_grant_pointer_an_earlier_pass_wrote_is_ignored(self, world):
        grant = _grant(world, 'alice')
        world.projects.put_item(Item=gt.creator_index_item(world.subs['alice'], grant, '2026-01-01T00:00:00+00:00'))
        _mark_backfilled(world)
        assert [token['token_id'] for token in _list(world, 'alice')] == []

    def test_a_marked_deployment_writes_no_second_mark(self, world):
        _mark_backfilled(world)
        _legacy_token(world, 'alice', 'tok_legacy0000000001')
        with patch.dict(mcp_tokens_handler._index_state, {'complete': False}):
            _list(world, 'alice')
        assert _mark(world) == {'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.CREATOR_INDEX_MARKER_SK}


class TestTheBackfillScript:
    def test_the_dry_run_writes_nothing(self, world, backfill):
        _legacy_token(world, 'alice', 'tok_legacy0000000001')
        before = world.projects.scan()['Items']

        report = backfill.run(world.projects, apply=False)

        assert (report.token_rows, report.pointers_missing, report.pointers_written) == (1, 1, 0)
        assert report.marker_written is False
        assert world.projects.scan()['Items'] == before

    def test_dry_run_is_the_default_cli_mode(self, backfill):
        assert backfill.parse_args([]).apply is False
        assert backfill.parse_args(['--dry-run']).apply is False
        assert backfill.parse_args(['--apply']).apply is True

    def test_apply_indexes_old_rows_writes_the_marker_and_is_idempotent(self, world, backfill):
        minted = world.mint('alice', scope='read')
        # (8.00.00) The mint's own pass marked the index: a deployment the script runs on before any list has none.
        world.projects.delete_item(Key={'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.CREATOR_INDEX_MARKER_SK})
        _legacy_token(world, 'alice', 'tok_legacy0000000001')

        first = backfill.run(world.projects, apply=True)
        second = backfill.run(world.projects, apply=True)

        assert (first.token_rows, first.already_indexed, first.pointers_written, first.marker_written) == (
            2, 1, 1, True)
        assert (second.already_indexed, second.pointers_written, second.marker_present, second.marker_written) == (
            2, 0, True, False)
        assert {t['token_id'] for t in _list(world, 'alice')} == {'tok_legacy0000000001', minted['token_id']}

    def test_a_malformed_row_withholds_the_marker(self, world, backfill):
        world.projects.put_item(Item={'pk': gt.GLOBAL_TOKEN_PK, 'sk': 'TOKEN#tok_x', 'token_id': 'tok_x'})

        report = backfill.run(world.projects, apply=True)

        assert (report.skipped_malformed, report.marker_written) == (1, False)

    def test_an_oauth_grant_is_skipped_apart_and_never_withholds_the_marker(self, world, backfill):
        _grant(world, 'alice')
        report = backfill.run(world.projects, apply=True)
        assert (report.skipped_grants, report.skipped_malformed, report.pointers_missing, report.marker_written) == (
            1, 0, 0, True)

    def test_a_pointer_written_meanwhile_is_not_overwritten(self, world, backfill):
        _legacy_token(world, 'alice', 'tok_legacy0000000001')
        pointer = gt.creator_index_item(world.subs['alice'], 'tok_legacy0000000001', 'concurrent')
        real_get = world.projects.get_item

        def get_then_race(**kwargs: Any) -> dict:
            response = real_get(**kwargs)
            if kwargs['Key']['sk'] == pointer['sk']:
                world.projects.put_item(Item=pointer)  # a concurrent writer wins the race
            return response

        with patch.object(world.projects, 'get_item', side_effect=get_then_race):
            report = backfill.run(world.projects, apply=True)

        assert (report.pointers_written, report.pointers_raced, report.marker_written) == (0, 1, True)
        assert real_get(Key={'pk': pointer['pk'], 'sk': pointer['sk']})['Item']['created_at'] == 'concurrent'

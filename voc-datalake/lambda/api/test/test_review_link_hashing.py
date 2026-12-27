"""Review link ids stored only as a hash (8.00.00, G78; docs/document-review.md -> Storage), through projects_handler.

The id a reviewer presents is the link's secret. The public routes (``GET /review/{share_id}``, ``POST
/review/{share_id}/comments``, the board authorizer's) hash it before any read: the table is only ever asked for
``DOCSHARE#{hash}`` first, then, for a link made before 8.00.00, ``DOCSHARE#{id}``. No row keeps the id but the series'
``SHARE`` pointer while the link is active, so the team's ``GET …/share`` still answers its path. A wrong id answers
the one gone message. A link made before keeps working (the legacy window).
"""
import json
from collections.abc import Iterator
from contextlib import ExitStack
from typing import Any
from unittest.mock import patch

import pytest
from handler_events_fixtures import call_route
from moto import mock_aws

from shared import document_share
from shared.project_keys import comments_pk
from shared.review_share_audience import share_key, share_key_id
from shared.test.moto_tables import create_pk_sk_table

BOARD_POOL = 'us-east-1_boardpool'
APP_POOL = 'us-east-1_testpool'
OWNER = {'sub': 'owner-sub', 'email': 'owner@corp.example', 'name': 'Olive Owner'}
DOC = {'pk': 'PROJECT#p1', 'sk': 'PRFAQ#d1', 'document_id': 'd1', 'document_type': 'prfaq', 'version': 1,
       'title': 'Launch (v1)', 'base_title': 'Launch', 'content': 'First draft of the launch.',
       'created_at': '2026-10-01T00:00:00+00:00'}
SHARE = '/projects/p1/documents/d1/share'
LEGACY_ID = 'shr_' + '7' * 32


def _reviewer(email: str = 'rev@partner.example') -> dict[str, str]:
    return {'sub': f'board-{email}', 'email': email, 'email_verified': 'true', 'name': 'Rev Iewer',
            'iss': f'https://cognito-idp.us-east-1.amazonaws.com/{BOARD_POOL}'}


class _Reads:
    """The projects table, recording the key of every GetItem it is sent (everything else passed straight on)."""

    def __init__(self, table: Any) -> None:
        self._table, self.keys = table, []

    def get_item(self, **request: Any) -> Any:
        self.keys.append(dict(request['Key']))
        return self._table.get_item(**request)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._table, name)


@pytest.fixture
def table(monkeypatch) -> Iterator[Any]:
    monkeypatch.setenv('BOARD_USER_POOL_ID', BOARD_POOL)
    monkeypatch.setenv('APP_USER_POOL_ID', APP_POOL)
    with mock_aws():
        projects = create_pk_sk_table('projects')
        projects.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1', 'name': 'P',
                                'owner_sub': 'owner-sub', 'visibility': 'private', 'members': {}})
        projects.put_item(Item=DOC)
        yield projects


@pytest.fixture
def reads(table) -> _Reads:
    return _Reads(table)


@pytest.fixture
def call(table, reads, api_gateway_event, lambda_context):
    """One request through projects_handler; the reviewer routes read the table through ``reads``."""
    from projects_handler import lambda_handler

    def _call(method: str, path: str, claims: dict[str, str], body: dict[str, Any] | None = None):
        with ExitStack() as stack:
            stack.enter_context(patch('projects_handler.get_projects_table', return_value=table))
            stack.enter_context(patch('shared.document_review_routes.get_projects_table', return_value=reads))
            return call_route(lambda_handler, api_gateway_event, lambda_context, method=method, path=path,
                              body=body, claims=claims)
    return _call


def _share(call) -> dict[str, Any]:
    response, body = call('POST', SHARE, OWNER, {'expires_in_days': 30})
    assert response['statusCode'] == 200, body
    return body['share']


def _holding(table: Any, text: str) -> list[tuple[str, str]]:
    """The keys of every row whose key or attributes hold ``text``."""
    return [(row['pk'], row['sk']) for row in table.scan()['Items'] if text in str(row)]


def _pointer(share: dict[str, Any]) -> tuple[str, str]:
    """The series' ``SHARE`` pointer's key: the one row that keeps an active link's id."""
    return comments_pk('p1', share['series_id'], workspace=None), document_share.SHARE_INDEX_SK


def test_the_team_still_gets_the_links_path_and_only_the_pointer_holds_its_id(call, table):
    share = _share(call)
    assert share['path'] == f"/review/{share['share_id']}"
    assert call('GET', SHARE, OWNER)[1]['share']['path'] == share['path']
    assert _holding(table, share['share_id']) == [_pointer(share)]


def test_the_public_read_hashes_the_id_before_any_read(call, reads):
    share = _share(call)
    reads.keys.clear()
    response, body = call('GET', f"/review/{share['share_id']}", _reviewer())
    assert response['statusCode'] == 200, body
    assert reads.keys[0] == share_key(share_key_id(share['share_id']))
    assert not any(share['share_id'] in str(key) for key in reads.keys), 'no read names the id itself'


def test_the_public_comment_hashes_the_id_and_stores_none_of_it(call, reads, table):
    share = _share(call)
    reads.keys.clear()
    response, body = call('POST', f"/review/{share['share_id']}/comments", _reviewer(), {'text': 'From a reviewer'})
    assert response['statusCode'] == 200, body
    assert body['thread']['from_review_link'] is True
    assert reads.keys[0] == share_key(share_key_id(share['share_id']))
    assert not any(share['share_id'] in str(key) for key in reads.keys)
    assert _holding(table, share['share_id']) == [_pointer(share)]
    [thread] = [row for row in table.scan()['Items'] if str(row['sk']).startswith('C#')]
    assert thread['share_id'] == share_key_id(share['share_id'])
    assert any(str(row['pk']).startswith(f"DCRATE#{share_key_id(share['share_id'])}#") for row in table.scan()['Items'])


def test_a_wrong_id_gets_the_one_gone_message_after_the_same_two_point_reads(call, reads):
    wrong = 'shr_' + '9' * 32
    response, body = call('GET', f'/review/{wrong}', _reviewer())
    assert response['statusCode'] == 404
    assert document_share.LINK_GONE in json.dumps(body)
    assert reads.keys == [share_key(share_key_id(wrong)), share_key(wrong)]


def test_a_stored_hash_presented_as_an_id_opens_nothing(call, reads, table):
    share = _share(call)
    reads.keys.clear()
    stored = share_key_id(share['share_id'])
    assert 'Item' in table.get_item(Key=share_key(stored))
    response, _ = call('GET', f'/review/{stored}', _reviewer())
    assert response['statusCode'] == 404
    assert reads.keys == []


def test_turning_the_link_off_leaves_its_id_in_no_row(call, table):
    share = _share(call)
    assert call('DELETE', SHARE, OWNER)[0]['statusCode'] == 200
    assert call('GET', SHARE, OWNER)[1]['share'] is None
    assert _holding(table, share['share_id']) == []


def test_a_legacy_link_keyed_by_its_id_keeps_working_through_the_routes(call, table):
    """A link made before 8.00.00: its rows keyed by its id, its pointer naming it (no migration)."""
    made = _share(call)  # a link made and turned off first: its series id is the routes' own
    call('DELETE', SHARE, OWNER)
    table.put_item(Item={**share_key(LEGACY_ID), 'share_id': LEGACY_ID, 'project_id': 'p1', 'document_id': 'd1',
                         'series_id': made['series_id'], 'document_type': 'prfaq', 'base_title': 'Launch',
                         'revoked': False, 'audience': {'mode': 'anyone', 'domains': [], 'emails': []},
                         'expires_at_epoch': 4_000_000_000, 'expires_at': '2096-10-02T07:06:40+00:00'})
    pk, sk = _pointer(made)
    table.put_item(Item={'pk': pk, 'sk': sk, 'share_id': LEGACY_ID})
    assert call('GET', SHARE, OWNER)[1]['share']['path'] == f'/review/{LEGACY_ID}'
    assert call('GET', f'/review/{LEGACY_ID}', _reviewer())[0]['statusCode'] == 200
    response, body = call('POST', f'/review/{LEGACY_ID}/comments', _reviewer(), {'text': 'Still works'})
    assert response['statusCode'] == 200, body
    rates = [row['pk'] for row in table.scan()['Items'] if str(row['pk']).startswith('DCRATE#')]
    assert rates
    assert all(str(pk).startswith(f'DCRATE#{share_key_id(LEGACY_ID)}#') for pk in rates)

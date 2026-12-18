"""(7.615.00, slice D2b-2; voc-lead's 09:47, its six conditions) A Kiro key's models listing, the agents API's half
(shared/engineering_kiro_listing.py, engineering_kiro_key.py ``ask_listing``): Refresh models and a key's store ask
the start function's ``list_kiro_models``, one listing at a time per deployment, held by a conditional write on
``KIRO_MODELS``' ``listing`` (two racing: one start); a second while one is under way is 409; each ask is audited
(who, when, how it went); a start refused or out of reach gives the lock back. What the Registry and the card show is
the result row the lock names, and only for the key stored now: never one listed before the key was replaced or
removed."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import boto3
import pytest
from agents_handler_fixtures import USER
from agents_handler_fixtures import call as _call
from botocore.exceptions import EndpointConnectionError, ReadTimeoutError
from engineering_skills_fixtures import DELEGATED_ADMIN, engineering_skills

from engineering.connectors.connections import PARAMETER_KEY_ENV
from engineering.runtime.harness_switch import KEY_PARAMETER_ENV
from shared import agents_store as store
from shared import engineering_agent_runs as eng_runs
from shared import engineering_kiro_key as kiro_key
from shared import engineering_kiro_listing as listing
from shared.exceptions import ConflictError, ServiceUnavailableError

KEY_ROUTE = '/agents/engineering/kiro-key'
STATE_ROUTE = '/agents/engineering/kiro'
REFRESH = '/agents/engineering/kiro/refresh'
PARAMETER = '/test-voc/engineering-kiro/api-key'
CANARY = 'kiro-canary-7Qw2Lp9ZxV4tR8mN3bH6'
OTHER = 'kiro-second-Hy5Jk2Ws8Pd3Nc6Rf9'
WORKSPACE_ADMIN = {'sub': 'ws-admin-sub', 'cognito:username': 'wendy'}
OPUS = 'claude-opus-5.5'


@pytest.fixture
def stack(monkeypatch: pytest.MonkeyPatch) -> Iterator[dict[str, Any]]:
    """The tables and the module on, the key's store configured, a start function named; its asks recorded and
    answered ``started`` (or as a test sets ``answer``: a fault to raise)."""
    with engineering_skills(monkeypatch):
        cmk = boto3.client('kms', region_name='us-east-1').create_key()['KeyMetadata']['Arn']
        monkeypatch.setenv(KEY_PARAMETER_ENV, PARAMETER)
        monkeypatch.setenv(PARAMETER_KEY_ENV, cmk)
        monkeypatch.setenv(eng_runs.START_FUNCTION_ENV, 'voc-engineering-start')
        asked: dict[str, Any] = {'requests': [], 'answer': None}

        def ask_start(client: Any, function: str, request: dict[str, Any], **_kwargs: Any) -> dict[str, Any]:
            del client
            asked['requests'].append((function, request))
            if asked['answer'] is not None:
                raise asked['answer']
            return {'status': 'started'}

        monkeypatch.setattr(eng_runs, 'ask_start', ask_start)
        monkeypatch.setattr(eng_runs, 'start_client', object)
        yield asked


def _table() -> Any:
    return store.get_agents_table()


def _lock() -> dict[str, Any]:
    return _table().get_item(Key={'pk': listing.SETTINGS_PK, 'sk': listing.MODELS_SK}).get('Item') or {}


def _audits(kind: str) -> list[tuple[str, str, str]]:
    rows = _table().query(KeyConditionExpression='pk = :pk',
                          ExpressionAttributeValues={':pk': kiro_key.AUDIT_PK})['Items']
    return sorted((row['kind'], row['status'], row['actor']) for row in rows if row['kind'] == kind)


def _listed(models: list[str], unread: str = '') -> None:
    """The runtime's result for the listing the lock names, as it writes it."""
    _table().put_item(Item={'pk': listing.LISTING_PK, 'sk': _lock()['listing']['id'], 'models': models,
                            'listed_at': '2026-12-18T10:00:00+00:00', 'cli_version': '3.12.0', 'unread': unread})


def _store_key(lambda_context: Any, key: str = CANARY) -> dict[str, Any]:
    status, body = _call(lambda_context, 'PUT', KEY_ROUTE, body={'key': key})
    assert status == 200, body
    return body


def test_a_refresh_takes_the_lock_asks_the_start_function_and_is_audited(lambda_context: Any,
                                                                          stack: dict[str, Any]) -> None:
    stored = _store_key(lambda_context)
    _listed([OPUS])
    status, body = _call(lambda_context, 'POST', REFRESH, body={})
    lock = _lock()['listing']
    function, request = stack['requests'][-1]
    assert (status, body, function, request['action'], request['actor'], request['listing'],
            lock['by'], lock['key_at'], _audits('kiro_models.refresh')) == (
        202, {'listing': {'status': 'started'}}, 'voc-engineering-start', 'list_kiro_models', 'alice',
        {'id': lock['id'], 'started_at': lock['started_at']}, 'alice', stored['stored_at'],
        [('kiro_models.refresh', 'started', 'alice')])


def test_a_keys_store_asks_for_its_listing_and_says_so(lambda_context: Any, stack: dict[str, Any]) -> None:
    body = _store_key(lambda_context)
    assert (body['listing'], [request['action'] for _function, request in stack['requests']],
            _audits('kiro_models.store')) == (
        {'status': 'started'}, ['list_kiro_models'], [('kiro_models.store', 'started', 'alice')])


def test_a_second_refresh_while_one_is_under_way_is_409_and_starts_nothing(lambda_context: Any,
                                                                           stack: dict[str, Any]) -> None:
    _store_key(lambda_context)
    status, body = _call(lambda_context, 'POST', REFRESH, body={})
    shown = _call(lambda_context, 'GET', STATE_ROUTE)[1]
    assert (status, 'a listing is under way' in str(body), len(stack['requests']), shown['under_way'],
            _audits('kiro_models.refresh')) == (409, True, 1, True, [('kiro_models.refresh', 'under_way', 'alice')])


def test_two_starts_racing_take_one_lock(stack: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    """Both read the row before either writes (the read stale for the second): the conditional put lets one stand."""
    del stack
    table = _table()
    seen = listing._lock(table)
    listing.begin(table, listing_id='01KDK3Q8Z6W9R4T2Y7V5N3M1BC', by='alice', now=1000, key_at='k')
    monkeypatch.setattr(listing, '_lock', lambda _table: seen)
    with pytest.raises(listing.ListingUnderWay):
        listing.begin(table, listing_id='01KDK3Q8Z6W9R4T2Y7V5N3M1BD', by='bob', now=1000, key_at='k')
    assert _lock()['listing']['id'] == '01KDK3Q8Z6W9R4T2Y7V5N3M1BC'


def test_two_starts_racing_over_an_ended_listing_take_one_lock(stack: dict[str, Any],
                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    del stack
    table = _table()
    listing.begin(table, listing_id='01KDK3Q8Z6W9R4T2Y7V5N3M1B0', by='alice', now=1000, key_at='k')
    _listed([OPUS])
    seen = listing._lock(table)
    listing.begin(table, listing_id='01KDK3Q8Z6W9R4T2Y7V5N3M1BC', by='alice', now=2000, key_at='k')
    monkeypatch.setattr(listing, '_lock', lambda _table: seen)
    with pytest.raises(listing.ListingUnderWay):
        listing.begin(table, listing_id='01KDK3Q8Z6W9R4T2Y7V5N3M1BD', by='bob', now=2000, key_at='k')
    assert (_lock()['listing']['id'], _lock()['done']['id']) == (
        '01KDK3Q8Z6W9R4T2Y7V5N3M1BC', '01KDK3Q8Z6W9R4T2Y7V5N3M1B0')


def test_once_the_listing_ended_a_refresh_starts_and_the_last_listing_shows_meanwhile(lambda_context: Any,
                                                                                    stack: dict[str, Any]) -> None:
    _store_key(lambda_context)
    _listed([OPUS])
    status, _body = _call(lambda_context, 'POST', REFRESH, body={})
    shown = _call(lambda_context, 'GET', STATE_ROUTE)[1]
    assert (status, len(stack['requests']), shown['models'], shown['listed_at'], shown['under_way']) == (
        202, 2, [OPUS], '2026-12-18T10:00:00+00:00', True)


def test_a_listing_past_its_cap_with_no_result_no_longer_holds_the_lock(lambda_context: Any,
                                                                         stack: dict[str, Any]) -> None:
    _store_key(lambda_context)
    item = _lock()
    item['listing']['started_at'] = int(datetime.now(UTC).timestamp()) - listing.CAP_SECONDS - 1
    _table().put_item(Item=item)
    assert (_call(lambda_context, 'GET', STATE_ROUTE)[1]['under_way'],
            _call(lambda_context, 'POST', REFRESH, body={})[0], len(stack['requests'])) == (False, 202, 2)


def test_a_refused_start_gives_the_lock_back_answers_409_with_its_reason_and_is_audited(
        lambda_context: Any, stack: dict[str, Any]) -> None:
    _store_key(lambda_context)
    _listed([OPUS])
    before = _lock()
    stack['answer'] = ConflictError('no role runs on Kiro in this deployment')
    status, body = _call(lambda_context, 'POST', REFRESH, body={})
    after = _lock()
    assert (status, 'no role runs on Kiro' in str(body), 'listing' in after, after.get('done', {}).get('id'),
            _audits('kiro_models.refresh')) == (
        409, True, False, before['listing']['id'], [('kiro_models.refresh', 'failed', 'alice')])


def _unreached(cause: Exception) -> ServiceUnavailableError:
    """ask_start's 503, raised from the client's error as it does."""
    error = ServiceUnavailableError('the engineering runtime could not be reached: refresh the models again')
    error.__cause__ = cause
    return error


def test_a_start_never_sent_gives_the_lock_back_and_answers_503(lambda_context: Any, stack: dict[str, Any]) -> None:
    _store_key(lambda_context)
    _listed([OPUS])
    stack['answer'] = _unreached(EndpointConnectionError(endpoint_url='https://lambda.us-east-1.amazonaws.com'))
    status, _body = _call(lambda_context, 'POST', REFRESH, body={})
    shown = _call(lambda_context, 'GET', STATE_ROUTE)[1]
    assert (status, 'listing' in _lock(), shown['models'], shown['under_way']) == (503, False, [OPUS], False)


def test_a_start_whose_answer_timed_out_keeps_the_lock_and_the_next_refresh_is_409(lambda_context: Any,
                                                                                    stack: dict[str, Any]) -> None:
    """voc-eval2's 10:52: the ask may have gone out and been handed on, so its listing may run: the lock stays (its cap
    ends it), the answer says it may be under way, and the audit row says unknown; never a second VM."""
    _store_key(lambda_context)
    _listed([OPUS])
    stack['answer'] = _unreached(ReadTimeoutError(endpoint_url='https://lambda.us-east-1.amazonaws.com'))
    status, body = _call(lambda_context, 'POST', REFRESH, body={})
    stack['answer'] = None
    again = _call(lambda_context, 'POST', REFRESH, body={})[0]
    assert (status, 'may be under way' in str(body), 'listing' in _lock(), again,
            [audit[1] for audit in _audits('kiro_models.refresh')]) == (
        503, True, True, 409, ['under_way', 'unknown'])


def test_a_store_whose_listing_cannot_start_is_still_stored_and_says_why(lambda_context: Any,
                                                                         stack: dict[str, Any]) -> None:
    stack['answer'] = ConflictError('no role runs on Kiro in this deployment')
    body = _store_key(lambda_context)
    assert (body['set'], body['listing']['status'], 'no role runs on Kiro' in body['listing']['reason']) == (
        True, 'not_started', True)


def test_with_no_key_stored_a_refresh_is_409_and_asks_nothing(lambda_context: Any, stack: dict[str, Any]) -> None:
    status, body = _call(lambda_context, 'POST', REFRESH, body={})
    assert (status, 'no Kiro key is stored' in str(body), stack['requests'], _lock()) == (409, True, [], {})


def test_the_listing_shown_is_only_the_key_stored_nows(lambda_context: Any, stack: dict[str, Any]) -> None:
    """Replaced: the old key's listing is not this key's (and its own is under way); removed: nothing is listed."""
    _store_key(lambda_context)
    _listed([OPUS])
    first = _call(lambda_context, 'GET', STATE_ROUTE)[1]['models']
    _store_key(lambda_context, OTHER)  # (its listing asked for: the first one ended)
    replaced = _call(lambda_context, 'GET', STATE_ROUTE)[1]
    _listed(['claude-haiku-5.5'])
    relisted = _call(lambda_context, 'GET', STATE_ROUTE)[1]['models']
    _call(lambda_context, 'DELETE', KEY_ROUTE)
    removed = _call(lambda_context, 'GET', STATE_ROUTE)[1]
    assert (first, replaced['models'], replaced['under_way'], relisted, removed['models'], removed['under_way'],
            len(stack['requests'])) == ([OPUS], [], True, ['claude-haiku-5.5'], [], False, 2)


def test_a_result_row_the_lock_does_not_name_is_ignored(lambda_context: Any, stack: dict[str, Any]) -> None:
    """voc-lead's 09:52: a late VM of a listing past its cap writes its row after a newer listing took the lock; its
    list is never shown, neither while the newer one runs nor once it has ended."""
    _store_key(lambda_context)
    item = _lock()
    late = item['listing']['id']
    item['listing']['started_at'] = int(datetime.now(UTC).timestamp()) - listing.CAP_SECONDS - 1
    _table().put_item(Item=item)
    assert _call(lambda_context, 'POST', REFRESH, body={})[0] == 202   # (the capped one's lock taken over)
    _table().put_item(Item={'pk': listing.LISTING_PK, 'sk': late, 'models': ['claude-late-1.0'],
                            'listed_at': '2026-12-18T09:00:00+00:00', 'cli_version': '3.12.0', 'unread': ''})
    while_running = _call(lambda_context, 'GET', STATE_ROUTE)[1]
    _listed([OPUS])
    ended = _call(lambda_context, 'GET', STATE_ROUTE)[1]
    assert ((while_running['models'], while_running['under_way']), (ended['models'], ended['under_way']),
            _lock().get('done'), len(stack['requests'])) == (([], True), ([OPUS], False), None, 2)


def test_an_unread_listing_says_why(lambda_context: Any, stack: dict[str, Any]) -> None:
    del stack
    _store_key(lambda_context)
    _listed([], 'kiro-cli exited 1')
    shown = _call(lambda_context, 'GET', STATE_ROUTE)[1]
    assert (shown['models'], shown['unread'], shown['under_way']) == ([], 'kiro-cli exited 1', False)


def test_a_refresh_takes_an_empty_body_only(lambda_context: Any, stack: dict[str, Any]) -> None:
    _store_key(lambda_context)
    assert (_call(lambda_context, 'POST', REFRESH, body={'role': 'fixer'})[0], len(stack['requests'])) == (400, 1)


@pytest.mark.parametrize('claims', [WORKSPACE_ADMIN, DELEGATED_ADMIN, USER], ids=['workspace-admin', 'delegated', 'user'])
def test_only_a_deployment_administrator_refreshes(lambda_context: Any, stack: dict[str, Any],
                                                   claims: dict[str, Any]) -> None:
    status, _body = _call(lambda_context, 'POST', REFRESH, body={}, claims=claims)
    assert (status, stack['requests'], _lock()) == (403, [], {})


def test_no_part_of_the_key_reaches_the_start_function_a_row_or_an_answer(lambda_context: Any,
                                                                          stack: dict[str, Any]) -> None:
    stored = _store_key(lambda_context)
    refreshed = _call(lambda_context, 'POST', REFRESH, body={})
    rows = _table().scan()['Items']
    blob = repr((stack['requests'], [row for row in rows if row['sk'] != kiro_key.KEY_SK], stored, refreshed))
    assert [CANARY[start:start + 5] for start in range(len(CANARY) - 4) if CANARY[start:start + 5] in blob] == []


def test_removing_the_key_during_a_listing_keeps_its_lock_so_a_new_key_starts_no_second_listing(
        lambda_context: Any, stack: dict[str, Any]) -> None:
    """voc-lead's 20:58 (7.615.00's commit review): removing the key while a listing is under way left the lock row
    empty, so a key stored at once took a fresh lock and a second VM. The removal leaves the lock as it is: the new
    key's store is told a listing is under way, and one listing runs, not two."""
    _store_key(lambda_context)
    under_way = _lock()['listing']['id']
    _call(lambda_context, 'DELETE', KEY_ROUTE)
    stored = _store_key(lambda_context, OTHER)
    refreshed = _call(lambda_context, 'POST', REFRESH, body={})[0]
    assert (_lock()['listing']['id'], stored['listing']['status'], refreshed, len(stack['requests'])) == (
        under_way, 'under_way', 409, 1)


def test_the_listing_the_removed_key_started_is_never_shown_for_the_next_key(lambda_context: Any,
                                                                            stack: dict[str, Any]) -> None:
    """Its late result row, named by the lock it kept, listed the removed key: the next key's card shows none of it,
    and the next key's own listing starts once the old one has ended."""
    _store_key(lambda_context)
    _call(lambda_context, 'DELETE', KEY_ROUTE)
    _store_key(lambda_context, OTHER)
    _listed(['claude-late-1.0'])   # (the old VM's row, under the lock's id)
    shown = _call(lambda_context, 'GET', STATE_ROUTE)[1]
    status = _call(lambda_context, 'POST', REFRESH, body={})[0]
    assert ((shown['models'], shown['under_way']), status, len(stack['requests'])) == (([], False), 202, 2)


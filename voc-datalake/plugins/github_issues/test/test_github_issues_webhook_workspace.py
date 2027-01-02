"""``POST /webhooks/github_issues/{ws}``: a workspace's own webhook (docs/multi-workspace.md, "Public and non-user entry
points"; plugins/_shared/base_webhook.py).

The ``{ws}`` path value is only the key of the workspace's stored ``META``: the HMAC is checked with the webhook secret
of THAT workspace's own parameter of this plugin (``/voc/ws/{ws}/credentials/{plugin}``, decision 19), never the
shared secret, and a verified delivery is queued with that workspace and archived under its prefix. A malformed or
unknown id, a ``deleting`` workspace, a parameter missing or without a webhook secret, A's secret on B's endpoint and
an unsigned delivery all get the same 401 as a bad signature, after the body checks; ``/webhooks/github_issues`` is
unchanged.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Generator, Iterator
from contextlib import contextmanager
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from github_fixtures import REPO, issue

from _shared import base_webhook, plugin_secrets
from _shared.test.scoped_secret import scoped_secret
from _shared.test.sqs_response_fixtures import echo_batch_success
from _shared.test.webhook_fixtures import webhook_event

#: The real read of the mark, taken before this folder's conftest.py stands in for it in each test.
REAL_MARKED_DELIVERY = base_webhook._marked_delivery

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
#: A workspace whose META still carries an old ``secret_status: pending``: nothing reads it any more.
WS_OLD_PENDING = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
WS_GONE = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DB'
WS_UNKNOWN = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DC'
WS_NO_HOOK = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DD'
#: An active workspace with its own webhook secret that has not enabled the plugin (no ``PLUGIN#`` row).
WS_NOT_ENABLED = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DE'
SECRET_A = 'secret-of-a'
SECRET_B = 'secret-of-b'
SHARED = 'shared-secret'
SHARED_ARN = 'arn:aws:secretsmanager:us-east-1:111111111111:secret:voc-api-credentials'
BAD_SIGNATURE = (401, {'error': 'Invalid signature'})
PREFIX = '/voc/ws'
META = {
    WS_A: {'status': 'active'},
    WS_B: {'status': 'active'},
    WS_OLD_PENDING: {'status': 'active', 'secret_status': 'pending'},
    WS_GONE: {'status': 'deleting'},
    WS_NO_HOOK: {'status': 'active'},
    WS_NOT_ENABLED: {'status': 'active'},
}


def _parameter(ws: str, plugin: str = base_webhook.SOURCE_PLATFORM) -> str:
    """The plugin's credentials parameter in ``ws`` (this test session's plugin, ``SOURCE_PLATFORM``)."""
    return f'{PREFIX}/{ws}/credentials/{plugin}'


SECRETS = {
    _parameter(WS_A): {'webhook_secret': SECRET_A, 'repos': REPO},
    _parameter(WS_B): {'webhook_secret': SECRET_B, 'repos': REPO},
    _parameter(WS_OLD_PENDING): {'webhook_secret': SECRET_A, 'repos': REPO},
    _parameter(WS_GONE): {'webhook_secret': SECRET_A, 'repos': REPO},
    _parameter(WS_NOT_ENABLED): {'webhook_secret': SECRET_A, 'repos': REPO},
    # Another plugin's parameter only: none of this plugin's.
    _parameter(WS_NO_HOOK, 'webscraper'): {'webhook_secret': SECRET_A},
    SHARED_ARN: scoped_secret(webhook_secret=SHARED, repos=REPO),
}


class _Workspaces:
    """voc-workspaces' META rows and this plugin's ``PLUGIN#`` rows (a GetItem by key, as the routing reads them):
    every workspace of ``META`` enabled the plugin but ``WS_NOT_ENABLED`` (``enabled`` can change it)."""

    def __init__(self) -> None:
        self.reads: list[dict] = []
        self.enabled = set(META) - {WS_NOT_ENABLED}
        #: M3's mark (``migrated_to``) and freeze row (shared/migration_mark.py, migration_freeze.py): none by default.
        self.marked: str | None = None
        self.frozen = False

    def get_item(self, Key: dict, **kwargs: Any) -> dict:
        self.reads.append(Key)
        if Key == {'pk': 'MIGRATION#mark', 'sk': 'mark'}:
            assert kwargs.get('ConsistentRead') is True  # strongly consistent, a stale "no mark" never read
            return {'Item': {**Key, 'migrated_to': self.marked}} if self.marked else {}
        if Key == {'pk': 'MIGRATION#freeze', 'sk': 'freeze'}:
            return {'Item': dict(Key)} if self.frozen else {}
        if Key['pk'] == f'PLUGIN#{base_webhook.SOURCE_PLATFORM}':
            # The webhook role reads the key alone (IAM: dynamodb:Attributes pk, a projection required).
            assert kwargs.get('ProjectionExpression') == 'pk'
            ws = Key['sk'].removeprefix('WS#')
            return {'Item': {'pk': Key['pk']}} if ws in self.enabled else {}
        ws = Key['pk'].removeprefix('WS#')
        row = META.get(ws)
        return {'Item': {'pk': Key['pk'], 'sk': 'META', **row}} if row and Key['sk'] == 'META' else {}


@pytest.fixture
def workspaces(monkeypatch) -> _Workspaces:
    """The fake voc-workspaces, behind the real read of M3's mark (conftest.py's stand-in undone): this file's old
    address's cases need it, and the earlier ones read no mark from it."""
    monkeypatch.setattr(base_webhook, '_marked_delivery', REAL_MARKED_DELIVERY)
    return _Workspaces()


@pytest.fixture
def hook(workspaces: _Workspaces) -> Iterator[tuple[Any, MagicMock, MagicMock, MagicMock]]:
    sqs = MagicMock()
    sqs.send_message_batch.side_effect = echo_batch_success
    # One double for both reads, by name: the shared secret's (`get_secret`) and a workspace parameter's
    # (`_read_credentials`, behind the TTL cache, emptied around each test: it is module state).
    secrets = MagicMock(side_effect=lambda name: SECRETS.get(name, {}))
    base_webhook.WORKSPACE_SECRETS.clear()
    with (
        patch.object(base_webhook, 'get_sqs_client', return_value=sqs),
        patch.object(plugin_secrets, 'get_secret', secrets),
        patch.object(base_webhook, '_read_credentials', lambda ws, plugin: secrets(_parameter(ws, plugin))),
        patch.object(base_webhook, 'get_s3_client'),
        patch.object(base_webhook, 'archive_raw_item', return_value=None) as archive,
        patch.object(base_webhook, 'get_workspaces_table', return_value=workspaces),
        patch.object(plugin_secrets, 'SECRETS_ARN', SHARED_ARN),
        patch.object(base_webhook, 'WORKSPACE_PARAMETER_PREFIX', PREFIX),
        patch('github_issues.webhook.handler.emit_audit_event'),
    ):
        from github_issues.webhook.handler import lambda_handler

        yield lambda_handler, sqs, secrets, archive
    base_webhook.WORKSPACE_SECRETS.clear()


def _delivery(ws: str | None, secret: str | None, *, body: bytes | None = None) -> dict:
    raw = body if body is not None else json.dumps(
        {'action': 'opened', 'issue': issue(7), 'repository': {'full_name': REPO}}).encode()
    headers = {'X-GitHub-Event': 'issues'}
    if secret is not None:
        headers['X-Hub-Signature-256'] = 'sha256=' + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    event = webhook_event(body=raw.decode(), headers=headers)
    if ws is not None:
        event['pathParameters'] = {'ws': ws}
    return event


def _call(handler: Any, event: dict) -> tuple[int, dict]:
    response = handler(event, MagicMock())
    return response['statusCode'], json.loads(response['body'])


def _queued(sqs: MagicMock) -> list[dict]:
    return [json.loads(e['MessageBody']) for c in sqs.send_message_batch.call_args_list for e in c.kwargs['Entries']]


def test_a_delivery_signed_with_the_workspaces_own_secret_lands_in_it(hook):
    handler, sqs, secrets, archive = hook

    status, body = _call(handler, _delivery(WS_A, SECRET_A))

    assert (status, body['items_processed']) == (200, 1)
    [message] = _queued(sqs)
    assert message['workspace_id'] == WS_A
    assert list(message)[-1] == 'workspace_id'
    assert archive.call_args.kwargs['scope'].ws == WS_A  # ws/{ws}/raw/github_issues/…
    # Its own plugin's parameter only: never the shared secret, never another plugin's parameter.
    assert [call.args[0] for call in secrets.call_args_list] == [_parameter(WS_A)]


def test_an_old_pending_meta_no_longer_refuses_the_delivery(hook):
    """Decision 19: nothing is made with a workspace, so ``secret_status`` is not read; its parameter decides."""
    handler, sqs, _secrets, _archive = hook

    assert _call(handler, _delivery(WS_OLD_PENDING, SECRET_A))[0] == 200
    assert _queued(sqs)[0]['workspace_id'] == WS_OLD_PENDING


@pytest.mark.parametrize(('ws', 'secret'), [
    (WS_B, SECRET_A),  # A's secret on B's endpoint
    (WS_B, None),  # unsigned
    (WS_B, SHARED),  # the deployment's shared secret
    (WS_NO_HOOK, None),  # a workspace without the plugin's parameter
    (WS_NO_HOOK, ''),
    (WS_NO_HOOK, SECRET_A),  # another plugin's parameter holds this secret: never read
    (WS_GONE, SECRET_A),  # being deleted
    (WS_UNKNOWN, SECRET_A),
    ('ws_not-an-id', SECRET_A),
    ('', SECRET_A),
    (f'{WS_A}#x', SECRET_A),
])
def test_anything_else_gets_the_bad_signatures_answer_and_queues_nothing(hook, ws, secret):
    handler, sqs, _secrets, archive = hook

    assert _call(handler, _delivery(ws, secret)) == BAD_SIGNATURE
    sqs.send_message_batch.assert_not_called()
    archive.assert_not_called()


@pytest.mark.parametrize('ws', [WS_UNKNOWN, WS_GONE, 'ws_not-an-id'])
def test_a_workspace_that_routes_nowhere_costs_no_secret_read(hook, ws):
    handler, _sqs, secrets, _archive = hook

    _call(handler, _delivery(ws, SECRET_A))

    secrets.assert_not_called()


def _hmac_keys_over_the_body(handler: Any, event: dict) -> list[bytes]:
    """Answer ``event`` (the bad signature's 401) and return the key of every HMAC computed over its body."""
    body = event['body'].encode()
    with patch.object(hmac, 'new', wraps=hmac.new) as computed:
        assert _call(handler, event) == BAD_SIGNATURE
    return [c.args[0] for c in computed.call_args_list if c.args[1:2] == (body,)]


@pytest.mark.parametrize('ws', [WS_UNKNOWN, WS_GONE, WS_NOT_ENABLED, WS_NO_HOOK])
def test_a_workspace_that_routes_nowhere_still_computes_the_hmac_over_the_body(hook, ws):
    """8.00.00 (G11): a refused workspace has no secret, yet the HMAC over the body is computed (with a key no
    secret is), so the answer's time does not say whether the workspace routes anywhere; the answer is the same 401."""
    handler, _sqs, _secrets, _archive = hook

    [key] = _hmac_keys_over_the_body(handler, _delivery(ws, SECRET_A))

    assert key not in (b'', SECRET_A.encode(), SECRET_B.encode())


def test_a_routed_workspace_computes_the_one_hmac_too(hook):
    """The same work on the routed path: one HMAC over the body, with the workspace's own secret."""
    handler, _sqs, _secrets, _archive = hook

    assert _hmac_keys_over_the_body(handler, _delivery(WS_B, SECRET_A)) == [SECRET_B.encode()]


@pytest.mark.parametrize('ws', [WS_A, WS_UNKNOWN, WS_NO_HOOK])
def test_the_body_checks_come_first_so_they_confirm_no_workspace(hook, ws):
    handler, _sqs, _secrets, _archive = hook
    big = b'{"x": "' + b'a' * 1_000_001 + b'"}'

    assert _call(handler, _delivery(ws, SECRET_A, body=big)) == (413, {'error': 'Payload too large'})


def test_the_deployment_wide_route_is_unchanged(hook):
    handler, sqs, secrets, archive = hook

    status, _ = _call(handler, _delivery(None, SHARED))

    assert status == 200
    assert 'workspace_id' not in _queued(sqs)[0]
    assert [call.args[0] for call in secrets.call_args_list] == [SHARED_ARN]
    assert 'scope' not in archive.call_args.kwargs
    # A workspace's secret is not the deployment's: it does not open the shared route.
    sqs.reset_mock()
    assert _call(handler, _delivery(None, SECRET_A)) == BAD_SIGNATURE


def test_a_workspace_read_fault_is_a_500_and_reads_no_secret(hook):
    handler, sqs, secrets, _archive = hook
    table = MagicMock()
    table.get_item.side_effect = ClientError({'Error': {'Code': 'InternalServerError'}}, 'GetItem')

    with patch.object(base_webhook, 'get_workspaces_table', return_value=table):
        status, _ = _call(handler, _delivery(WS_A, SECRET_A))

    assert status == 500
    secrets.assert_not_called()
    sqs.send_message_batch.assert_not_called()


@contextmanager
def _no_workspaces_table() -> Generator[None]:
    with patch.object(base_webhook, 'get_workspaces_table', return_value=None):
        yield


def test_without_the_workspaces_table_a_workspace_route_is_refused(hook):
    handler, sqs, _secrets, _archive = hook

    with _no_workspaces_table():
        assert _call(handler, _delivery(WS_A, SECRET_A)) == BAD_SIGNATURE
    sqs.send_message_batch.assert_not_called()


def test_without_the_parameter_prefix_a_workspace_route_is_refused(hook):
    handler, sqs, secrets, _archive = hook

    with patch.object(base_webhook, 'WORKSPACE_PARAMETER_PREFIX', ''):
        assert _call(handler, _delivery(WS_A, SECRET_A)) == BAD_SIGNATURE
    secrets.assert_not_called()
    sqs.send_message_batch.assert_not_called()


#: The real uncached read, taken before the `hook` fixture replaces it.
_UNCACHED_READ = base_webhook._read_credentials


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _not_found(name: str) -> ClientError:
    return ClientError({'Error': {'Code': 'ParameterNotFound', 'Message': name}}, 'GetParameter')


@contextmanager
def _parameter_store(store: dict[str, dict]) -> Generator[tuple[MagicMock, _Clock]]:
    """The real TTL cache (a fake clock) over an SSM double answering from ``store`` at call time
    (``ParameterNotFound`` for a name it does not hold)."""
    client = MagicMock()

    def get_parameter(Name: str, WithDecryption: bool) -> dict:
        assert WithDecryption is True
        if Name not in store:
            raise _not_found(Name)
        return {'Parameter': {'Name': Name, 'Value': json.dumps(store[Name])}}

    client.get_parameter.side_effect = get_parameter
    clock = _Clock()
    with (patch.object(base_webhook, '_read_credentials', _UNCACHED_READ),
          patch.object(base_webhook, 'get_ssm_client', return_value=client),
          patch.object(base_webhook, 'WORKSPACE_SECRETS', base_webhook.WorkspaceSecrets(clock=clock))):
        yield client, clock


def test_a_rotated_workspace_secret_takes_effect_within_the_ttl(hook):
    handler, sqs, _secrets, _archive = hook
    name = _parameter(WS_A)
    store = {name: {'webhook_secret': SECRET_A, 'repos': REPO}}
    with _parameter_store(store) as (client, clock):
        assert _call(handler, _delivery(WS_A, SECRET_A))[0] == 200  # the old secret, now kept
        store[name] = {'webhook_secret': 'rotated', 'repos': REPO}
        assert _call(handler, _delivery(WS_A, 'rotated')) == BAD_SIGNATURE  # inside the TTL: the kept one

        clock.now += base_webhook.WORKSPACE_SECRET_TTL_SECONDS
        assert _call(handler, _delivery(WS_A, 'rotated'))[0] == 200
        assert _call(handler, _delivery(WS_A, SECRET_A)) == BAD_SIGNATURE  # the old one no longer opens it
    assert len(_queued(sqs)) == 2
    assert client.get_parameter.call_count == 2


def test_a_flood_of_bad_signatures_reads_the_parameter_once_per_ttl(hook):
    """A missing parameter (``ParameterNotFound``: nothing saved) and an empty one are kept for the TTL like any
    other value, so forged deliveries cost one read per workspace per TTL."""
    handler, sqs, _secrets, _archive = hook
    store = {_parameter(WS_A): {'webhook_secret': SECRET_A, 'repos': REPO},
             _parameter(WS_B): {}}  # saved, but without a webhook secret
    with _parameter_store(store) as (client, _clock):
        for _ in range(20):
            assert _call(handler, _delivery(WS_A, 'forged')) == BAD_SIGNATURE
            assert _call(handler, _delivery(WS_NO_HOOK, 'forged')) == BAD_SIGNATURE  # not found, kept too
            assert _call(handler, _delivery(WS_B, 'forged')) == BAD_SIGNATURE  # `{}`, kept too
    assert client.get_parameter.call_count == 3
    assert {call.kwargs['Name'] for call in client.get_parameter.call_args_list} == {
        _parameter(WS_A), _parameter(WS_NO_HOOK), _parameter(WS_B)}
    sqs.send_message_batch.assert_not_called()


def test_the_cache_is_bounded_and_starts_again_empty_when_full():
    reads: list[str] = []

    def read(ws: str, _plugin: str) -> dict:
        reads.append(ws)
        return {}

    cache = base_webhook.WorkspaceSecrets(clock=_Clock())
    with patch.object(base_webhook, '_read_credentials', read):
        for index in range(base_webhook.MAX_CACHED_WORKSPACE_SECRETS):
            cache.get(f'ws-{index}', 'p')
        assert len(cache) == base_webhook.MAX_CACHED_WORKSPACE_SECRETS
        cache.get('ws-0', 'p')  # still kept
        assert len(reads) == base_webhook.MAX_CACHED_WORKSPACE_SECRETS

        cache.get('one-more', 'p')  # a miss on a full cache: it starts again empty
        assert len(cache) == 1
        cache.get('ws-0', 'p')
    assert reads[-1] == 'ws-0'


def test_a_failed_read_is_not_kept(hook):
    handler, _sqs, _secrets, _archive = hook
    with _parameter_store({}) as (client, _clock):
        client.get_parameter.side_effect = ClientError({'Error': {'Code': 'ThrottlingException'}}, 'GetParameter')
        assert _call(handler, _delivery(WS_A, SECRET_A)) == BAD_SIGNATURE
        client.get_parameter.side_effect = None
        client.get_parameter.return_value = {
            'Parameter': {'Value': json.dumps({'webhook_secret': SECRET_A, 'repos': REPO})}}
        assert _call(handler, _delivery(WS_A, SECRET_A))[0] == 200
    assert client.get_parameter.call_count == 2


def test_a_parameter_that_is_not_a_json_object_reads_as_empty():
    client = MagicMock()
    client.get_parameter.return_value = {'Parameter': {'Value': '["a"]'}}
    with patch.object(base_webhook, 'get_ssm_client', return_value=client):
        assert _UNCACHED_READ(WS_A, base_webhook.SOURCE_PLATFORM) == {}
    assert client.get_parameter.call_args.kwargs['Name'] == f'{base_webhook.WORKSPACE_PARAMETER_PREFIX}/{WS_A}/credentials/{base_webhook.SOURCE_PLATFORM}'


@pytest.mark.parametrize(('refused', 'path_parameters'), [
    (True, None),  # refused by delivery_workspace, whatever the plugin then skipped
    (False, {'ws': WS_A}),  # a `{ws}` delivery the plugin built without delivery_workspace
])
def test_a_workspace_delivery_that_was_not_routed_is_never_handled(refused, path_parameters):
    """`BaseWebhook.handle` fails closed: never deployment-wide for a `{ws}` delivery, never for a refused one."""
    with (patch.object(base_webhook, 'get_sqs_client') as sqs, patch.object(base_webhook, 'get_s3_client'),
          patch.object(plugin_secrets, 'get_secret', return_value=scoped_secret())):
        from _shared.test.webhook_fixtures import webhook_parsing

        hook = webhook_parsing([{'id': 'a', 'text': 't'}])
        hook.refused = refused
        event = {**webhook_event(), 'pathParameters': path_parameters}
        assert hook.handle(event, MagicMock()) == {'statusCode': 401, 'body': json.dumps({'error': 'Invalid signature'})}
    sqs.return_value.send_message_batch.assert_not_called()


def test_two_workspaces_deliveries_each_land_in_their_own(hook):
    """Since 7.14.00 (no hold): a verified delivery on each workspace's endpoint is queued and archived in that
    workspace only, each signed with its own secret."""
    handler, sqs, _secrets, archive = hook

    status_a, _ = _call(handler, _delivery(WS_A, SECRET_A))
    status_b, _ = _call(handler, _delivery(WS_B, SECRET_B))

    assert (status_a, status_b) == (200, 200)
    assert [message['workspace_id'] for message in _queued(sqs)] == [WS_A, WS_B]
    assert [call.kwargs['scope'].ws for call in archive.call_args_list] == [WS_A, WS_B]


def test_a_workspace_that_has_not_enabled_the_plugin_gets_the_bad_signatures_401(hook):
    """A validly signed delivery to a workspace without its ``PLUGIN#{plugin}`` row is refused as an unverified one
    is, before any secret is read or anything parsed, archived or queued: the answer reveals nothing."""
    handler, sqs, secrets, archive = hook

    answer = _call(handler, _delivery(WS_NOT_ENABLED, SECRET_A))

    assert answer == BAD_SIGNATURE
    assert _queued(sqs) == []
    archive.assert_not_called()
    assert _parameter(WS_NOT_ENABLED) not in [call.args[0] for call in secrets.call_args_list]


def test_disabling_the_plugin_stops_the_workspaces_deliveries_at_once(hook, workspaces):
    handler, sqs, _secrets, _archive = hook

    before, _ = _call(handler, _delivery(WS_A, SECRET_A))
    workspaces.enabled.discard(WS_A)
    after = _call(handler, _delivery(WS_A, SECRET_A))

    assert before == 200
    assert after == BAD_SIGNATURE
    assert [message['workspace_id'] for message in _queued(sqs)] == [WS_A]


def test_the_plugin_row_read_is_the_routed_workspaces_key_only(hook, workspaces):
    handler, _sqs, _secrets, _archive = hook

    _call(handler, _delivery(WS_A, SECRET_A))

    assert {'pk': f'PLUGIN#{base_webhook.SOURCE_PLATFORM}', 'sk': f'WS#{WS_A}'} in workspaces.reads


# The old address's route (docs/multi-workspace.md, "The cut-over mark", step 5: "the old webhook address its route to
# default"): once M3's mark names default and writes are open (no freeze row), a delivery on the deployment's
# /webhooks/github_issues is default's, through the same checks as default's own route.


def test_with_no_mark_the_deployments_address_is_the_deployments_as_before(hook, workspaces):
    handler, sqs, _secrets, archive = hook

    assert _call(handler, _delivery(None, SHARED))[0] == 200
    assert 'workspace_id' not in _queued(sqs)[0]
    assert archive.call_args.kwargs.get('scope') is None  # raw/github_issues/…
    assert {'pk': 'MIGRATION#mark', 'sk': 'mark'} in workspaces.reads


def test_once_writes_open_the_old_address_delivers_into_the_marked_default(hook, workspaces):
    """M2's plugins step copied the deployment's settings into default's parameter, so the old sender signs with
    default's secret; the delivery is default's, archived under its prefix, never the deployment's."""
    handler, sqs, secrets, archive = hook
    workspaces.marked = WS_A

    status, body = _call(handler, _delivery(None, SECRET_A))

    assert (status, body.get('items_processed')) == (200, 1)
    assert _queued(sqs)[0].get('workspace_id') == WS_A
    assert archive.call_args.kwargs['scope'].ws == WS_A
    assert [call.args[0] for call in secrets.call_args_list] == [_parameter(WS_A)]  # never the shared secret


def test_after_the_close_with_the_route_split_the_old_address_still_lands_in_default(hook, workspaces, monkeypatch):
    """The route split (slice A, 7.566.00): the freeze's cache knows the move (a mark, no freeze), and the handler's
    entry (``delivery_workspace``) still routes the deployment's address into default, so the delivery lands there and
    nothing reaches the deployment's old keys; the split refuses nothing on this path."""
    from shared import deployment_freeze
    from shared.deployment_freeze import FreezeCache

    handler, sqs, _secrets, archive = hook
    workspaces.marked = WS_A
    monkeypatch.setattr(deployment_freeze, 'FREEZE', FreezeCache(lambda: False, read_mark=lambda: WS_A,
                                                                 read_guard=lambda: WS_A))
    assert deployment_freeze.deployment_moved() is True

    status, body = _call(handler, _delivery(None, SECRET_A))

    assert (status, body.get('items_processed')) == (200, 1)
    assert [message.get('workspace_id') for message in _queued(sqs)] == [WS_A]
    assert archive.call_args.kwargs['scope'].ws == WS_A


def test_once_writes_open_the_shared_secret_no_longer_opens_the_old_address(hook, workspaces):
    handler, sqs, _secrets, archive = hook
    workspaces.marked = WS_A

    assert _call(handler, _delivery(None, SHARED)) == BAD_SIGNATURE
    sqs.send_message_batch.assert_not_called()
    archive.assert_not_called()


def test_while_the_freeze_stands_the_old_address_is_still_the_deployments(hook, workspaces):
    """Between the mark and the opening of writes default is read-only: the delivery is never routed into it. The 200
    here is the deployment's address as it is today; M3-2's 503 for the deployment's writes under the freeze (voc-mp-d)
    turns it into that 503, and flips this case with it (migrate_cutover.py refuses ``run --apply`` until then)."""
    handler, sqs, _secrets, _archive = hook
    workspaces.marked, workspaces.frozen = WS_A, True

    assert _call(handler, _delivery(None, SHARED))[0] == 200
    assert 'workspace_id' not in _queued(sqs)[0]


@pytest.mark.parametrize('marked', [WS_GONE, WS_UNKNOWN, WS_NOT_ENABLED])
def test_a_mark_naming_a_workspace_that_routes_nowhere_gets_the_bad_signatures_answer(hook, workspaces, marked):
    """The marked workspace meets default's own route's checks (active, the plugin enabled): one that fails them is
    refused like a bad signature, never served deployment-wide."""
    handler, sqs, secrets, _archive = hook
    workspaces.marked = marked

    assert _call(handler, _delivery(None, SHARED)) == BAD_SIGNATURE
    sqs.send_message_batch.assert_not_called()
    secrets.assert_not_called()


def test_a_failed_read_of_the_mark_fails_the_delivery_never_served_deployment_wide(hook, workspaces):
    handler, sqs, _secrets, _archive = hook

    def failing(Key: dict, **_read: Any) -> dict:
        if Key.get('pk') == 'MIGRATION#mark':
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
        return {}

    workspaces.get_item = failing
    status, _body = _call(handler, _delivery(None, SHARED))
    assert status == 500
    sqs.send_message_batch.assert_not_called()


def test_once_writes_open_the_apps_delivery_on_the_old_address_still_checks_the_apps_own_secret(hook, workspaces,
                                                                                               monkeypatch):
    """The source's GitHub App signs with its own secret (handler.py ``_app_delivery``): routed into default by the
    mark, its delivery on the old address is still checked against that App's secret (the path, not the routing,
    decides how: on the old address with no ownership read; on ``/webhooks/github_issues/{ws}`` only for the
    workspace's own App, the cases below) and lands in default."""
    from github_issues.webhook import handler as webhook_handler

    handler, sqs, _secrets, _archive = hook
    monkeypatch.setitem(SECRETS, _parameter(WS_A), {**SECRETS[_parameter(WS_A)], 'github_app_id': '4242'})
    # the deployment's address: the deployment's App's secret (no workspace segment, W5b)
    monkeypatch.setattr(webhook_handler, 'app_webhook_secret',
                        lambda app_id, workspace_id=None: 'the-apps-secret' if (app_id, workspace_id) == ('4242', None)
                        else '')
    workspaces.marked = WS_A
    event = _delivery(None, 'the-apps-secret')
    event['headers'].update({'X-GitHub-Hook-Installation-Target-Type': 'integration',
                             'X-GitHub-Hook-Installation-Target-ID': '4242'})

    status, _body = _call(handler, event)

    assert status == 200
    assert _queued(sqs)[0].get('workspace_id') == WS_A


APP_ID = '4242'
APP_SECRET = 'the-apps-secret'


@pytest.fixture
def owned_app(hook, monkeypatch) -> tuple[Any, MagicMock, list]:
    """WS_A configured with GitHub App ``APP_ID`` (its own: its row in WS_A's connections), the App's secret readable;
    yields the handler, the queue and the ownership questions asked."""
    from github_issues.webhook import handler as webhook_handler

    handler, sqs, _secrets, _archive = hook
    asked: list = []
    monkeypatch.setitem(SECRETS, _parameter(WS_A), {**SECRETS[_parameter(WS_A)], 'github_app_id': APP_ID})
    # the workspace's own address: its App's secret from WS_A's own parameters (W5b), never the deployment's
    monkeypatch.setattr(webhook_handler, 'app_webhook_secret',
                        lambda app_id, workspace_id=None: APP_SECRET if (app_id, workspace_id) == (APP_ID, WS_A) else '')
    monkeypatch.setattr(webhook_handler, 'workspace_owns_app',
                        lambda ws, app_id: asked.append((ws, app_id)) or (ws, app_id) == (WS_A, APP_ID))
    return handler, sqs, asked


def _app_delivery(ws: str, secret: str | None, *, app_id: str = APP_ID, body: bytes | None = None) -> dict:
    event = _delivery(ws, secret, body=body)
    event['headers'].update({'X-GitHub-Hook-Installation-Target-Type': 'integration',
                             'X-GitHub-Hook-Installation-Target-ID': app_id})
    return event


def test_the_workspaces_own_apps_delivery_on_its_address_is_checked_with_the_apps_secret(owned_app):
    """8.00.00: an App made in a workspace has its hook on ``/webhooks/github_issues/{ws}``
    (engineering/connectors/github_apps.py ``hook_url``)."""
    handler, sqs, asked = owned_app

    status, body = _call(handler, _app_delivery(WS_A, APP_SECRET))

    assert (status, body['items_processed']) == (200, 1)
    assert _queued(sqs)[0]['workspace_id'] == WS_A
    assert asked == [(WS_A, APP_ID)]


def test_the_apps_delivery_signed_with_the_workspaces_secret_is_refused(owned_app):
    """The headers choose the secret: once they name the workspace's own App, only the App's secret opens it."""
    handler, sqs, _asked = owned_app

    assert _call(handler, _app_delivery(WS_A, SECRET_A)) == BAD_SIGNATURE
    sqs.send_message_batch.assert_not_called()


@pytest.mark.parametrize('secret', [None, 'a-guess', SHARED])
def test_forged_app_headers_with_a_wrong_signature_are_the_bad_signatures_401(owned_app, secret):
    handler, sqs, _asked = owned_app

    assert _call(handler, _app_delivery(WS_A, secret)) == BAD_SIGNATURE
    sqs.send_message_batch.assert_not_called()


def test_another_apps_id_on_the_workspaces_route_is_checked_with_the_workspaces_secret(owned_app):
    handler, sqs, asked = owned_app

    assert _call(handler, _app_delivery(WS_A, APP_SECRET, app_id='9999')) == BAD_SIGNATURE
    assert _call(handler, _app_delivery(WS_A, SECRET_A, app_id='9999'))[0] == 200
    assert asked == []
    assert _queued(sqs)[0]['workspace_id'] == WS_A


def test_an_app_that_is_not_the_workspaces_own_opens_nothing_with_its_secret(owned_app, monkeypatch):
    """A workspace admin typed another workspace's App id into the config: its secret is never used here."""
    handler, sqs, _asked = owned_app
    monkeypatch.setitem(SECRETS, _parameter(WS_B), {**SECRETS[_parameter(WS_B)], 'github_app_id': APP_ID})

    assert _call(handler, _app_delivery(WS_B, APP_SECRET)) == BAD_SIGNATURE
    sqs.send_message_batch.assert_not_called()
    assert _call(handler, _app_delivery(WS_B, SECRET_B))[0] == 200


def test_an_unreadable_app_secret_is_the_bad_signatures_401_never_the_workspaces(owned_app, monkeypatch):
    from github_issues.webhook import handler as webhook_handler

    handler, sqs, _asked = owned_app
    monkeypatch.setattr(webhook_handler, 'app_webhook_secret', lambda _app_id, _workspace_id=None: '')

    assert _call(handler, _app_delivery(WS_A, APP_SECRET)) == BAD_SIGNATURE
    assert _call(handler, _app_delivery(WS_A, SECRET_A)) == BAD_SIGNATURE
    sqs.send_message_batch.assert_not_called()


def test_the_owner_is_asked_only_after_the_body_checks(owned_app):
    """The answers still depend on the body first (413 here), and an oversized forgery costs no read."""
    from github_issues.webhook import handler as webhook_handler

    handler, _sqs, asked = owned_app
    big = b'x' * (webhook_handler.MAX_BODY_BYTES + 1)

    assert _call(handler, _app_delivery(WS_A, APP_SECRET, body=big))[0] == 413
    assert asked == []


def test_a_workspace_that_routes_nowhere_never_asks_the_owner(owned_app):
    handler, _sqs, asked = owned_app

    assert _call(handler, _app_delivery(WS_UNKNOWN, APP_SECRET)) == BAD_SIGNATURE
    assert asked == []

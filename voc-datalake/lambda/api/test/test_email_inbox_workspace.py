"""The email inbox's settings per workspace (E1; docs/multi-workspace.md, "Email intake per workspace"), behind the
projects seam.

The three routes of api/settings_handler.py ``INBOX_ROUTES`` take their scope from the projects seam. With it on, a
request naming a workspace acts on that workspace's own inbox rows (its caps at ``WS#{ws}#SETTINGS#email_intake``, its
counters at ``WS#{ws}#EMAIL_INTAKE#stats``), for its admins only; it answers one address, ``{slug}@<domain>``, which
``address_enabled`` turns on by claiming the slug in voc-aggregates (``EMAIL_INBOX#{slug}`` / ``META``, naming the
workspace and nothing else, as a room vote's route): never one another workspace holds, never a reserved local part,
never while the inbox is not deployed. Turning it off releases the claim. The settings API never writes voc-workspaces.
Without a header, or with the seam off (until the flip), the deployment's inbox, as before.

The world is the cross-workspace suite's settings world: workspaces A (slug ``acme``; Ada its admin, Vic its viewer)
and B (Bea its admin).
"""
from __future__ import annotations

from collections.abc import Generator
from typing import Any, Final

import pytest
from cross_workspace_pending import PHASE_3
from cross_workspace_worlds import ADA, BEA, WS_A, WS_B, World, settings_world

import settings_handler
from shared import email_intake_settings as inbox
from shared import project_request_scope
from shared.workspace_routing import inbox_claim_key
from shared.ws_repo import WorkspaceScope

DOMAIN: Final = 'inbox.example.com'
A_SCOPE: Final = WorkspaceScope(WS_A)
VIC: Final = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': 'users'}
CAPS: Final = {'daily_cap': 50, 'sender_daily_cap': 5, 'daily_model_calls': 100}
DEPLOYMENT_CAPS: Final = {'daily_cap': 300, 'sender_daily_cap': 30, 'daily_model_calls': 500}


def _aggregates() -> Any:
    return settings_handler.aggregates_table


def _claim(local: str) -> dict | None:
    return _aggregates().get_item(Key=inbox_claim_key(local), ConsistentRead=True).get('Item')


@pytest.fixture
def world(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> Generator[World]:
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    monkeypatch.setattr(settings_handler, 'INBOUND_EMAIL_DOMAIN', DOMAIN)
    # (the table accessors cache one resource per env var: one built inside this moto must not serve a later test,
    # and the entries modules bound at import come back after, as shared/test/conftest.py does for its own tests)
    from shared import tables
    saved = dict(tables._cache)
    tables._cache.clear()
    try:
        with settings_world(lambda_context) as built:
            _aggregates().put_item(Item={**inbox.CONFIG_KEY, **DEPLOYMENT_CAPS})
            _aggregates().put_item(Item={**inbox.stats_key(inbox.today()), 'received': 9})
            yield built
    finally:
        tables._cache.clear()
        tables._cache.update(saved)


def test_every_inbox_route_is_listed_and_waits_for_the_flip():
    """The inbox's routes are ``INBOX_ROUTES``, each still pending in the cross-workspace suite until the flip turns
    the seam on (their two-workspace cases are this file's)."""
    pending = {r for r in PHASE_3['settings_handler.py'] if r.split(' ', 1)[1].startswith('/settings/email-inbox')}
    assert {f'{method} {path}' for method, path in settings_handler.INBOX_ROUTES} == pending


def test_a_route_not_listed_may_not_take_the_inboxs_scope(world: World, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings_handler, 'INBOX_ROUTES', frozenset())
    status, body = world.call('GET', '/settings/email-inbox', ws=WS_A, caller=ADA)
    assert status == 500
    assert 'is not one of the email inbox routes' in str(body)


def test_a_workspaces_admin_reads_its_own_inbox(world: World):
    _aggregates().put_item(Item={**inbox.workspace_config_key(WS_A), **CAPS})
    _aggregates().put_item(Item={**inbox.workspace_stats_key(WS_A, inbox.today()), 'received': 3})
    status, body = world.call('GET', '/settings/email-inbox', ws=WS_A, caller=ADA)
    assert status == 200, body
    assert body['caps'] == CAPS
    assert body['today']['received'] == 3
    assert body['address'] == f'acme@{DOMAIN}'
    assert (body['address_enabled'], body['addresses'], body['rule_set']) == (False, [], None)


def test_a_workspace_with_no_row_reads_the_defaults_not_the_deployments(world: World):
    status, body = world.call('GET', '/settings/email-inbox', ws=WS_A, caller=ADA)
    assert status == 200, body
    assert body['caps'] == inbox.DEFAULT_CAPS
    assert body['today']['received'] == 0


def test_a_workspaces_caps_save_writes_its_own_row_only(world: World):
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA, body=CAPS)
    assert status == 200, body
    assert _aggregates().get_item(Key=inbox.workspace_config_key(WS_A))['Item']['daily_cap'] == 50
    assert _aggregates().get_item(Key=inbox.CONFIG_KEY)['Item']['daily_cap'] == DEPLOYMENT_CAPS['daily_cap']
    assert 'Item' not in _aggregates().get_item(Key=inbox.workspace_config_key(WS_B))


def test_turning_the_address_on_claims_the_slug_and_off_releases_it(world: World):
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA,
                              body={**CAPS, 'address_enabled': True})
    assert status == 200, body
    assert (body['address_enabled'], body['addresses']) == (True, [f'acme@{DOMAIN}'])
    assert (_claim('acme') or {}).get('workspace_id') == WS_A
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA,
                              body={**CAPS, 'address_enabled': False})
    assert status == 200, body
    assert (body['address_enabled'], body['addresses']) == (False, [])
    assert _claim('acme') is None


def test_the_claim_names_its_workspace_and_nothing_else_and_voc_workspaces_is_never_written(world: World):
    from shared.tables import get_workspaces_table
    before = get_workspaces_table().scan(ConsistentRead=True)['Items']
    world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA, body={**CAPS, 'address_enabled': True})
    assert _claim('acme') == {**inbox_claim_key('acme'), 'workspace_id': WS_A}
    assert inbox_claim_key('acme')['pk'] == 'EMAIL_INBOX#acme'
    assert get_workspaces_table().scan(ConsistentRead=True)['Items'] == before


def test_a_caps_save_that_leaves_the_address_out_keeps_it_as_it_was(world: World):
    world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA, body={**CAPS, 'address_enabled': True})
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA, body=CAPS)
    assert status == 200, body
    assert body['address_enabled'] is True
    assert (_claim('acme') or {}).get('workspace_id') == WS_A


def test_a_save_with_the_address_off_releases_a_claim_this_workspace_left_behind(world: World):
    # (a claim left by a failed write or a concurrent save: the row says off, the claim is still held)
    _aggregates().put_item(Item={**inbox_claim_key('acme'), 'workspace_id': WS_A})
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA, body=CAPS)
    assert status == 200, body
    assert _claim('acme') is None


def test_a_save_with_the_address_off_leaves_another_workspaces_claim(world: World):
    _aggregates().put_item(Item={**inbox_claim_key('acme'), 'workspace_id': WS_B})
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA, body=CAPS)
    assert status == 200, body
    assert (_claim('acme') or {}).get('workspace_id') == WS_B


def _only_claims_can_be_put(monkeypatch: pytest.MonkeyPatch) -> None:
    """The settings table refuses every put (throttled) but an inbox claim's, which it writes."""
    table = settings_handler._configured_table()

    class Failing:
        def __getattr__(self, name: str) -> Any:
            return getattr(table, name)

        @staticmethod
        def put_item(**kwargs: Any) -> None:
            if kwargs.get('Item', {}).get('pk', '').startswith('EMAIL_INBOX#'):
                table.put_item(**kwargs)
                return
            raise RuntimeError('throttled')

    monkeypatch.setattr(settings_handler, '_configured_table', Failing)


def test_a_row_that_cannot_be_written_after_the_claim_releases_it(world: World, monkeypatch: pytest.MonkeyPatch):
    _only_claims_can_be_put(monkeypatch)
    with pytest.raises(RuntimeError, match='throttled'):
        world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA, body={**CAPS, 'address_enabled': True})
    assert _claim('acme') is None


def test_a_failed_caps_save_keeps_the_claim_of_an_address_already_on(world: World, monkeypatch: pytest.MonkeyPatch):
    world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA, body={**CAPS, 'address_enabled': True})
    _only_claims_can_be_put(monkeypatch)
    with pytest.raises(RuntimeError, match='throttled'):
        world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA, body=CAPS)
    assert (_claim('acme') or {}).get('workspace_id') == WS_A


def test_the_address_reads_on_only_while_the_claim_names_the_workspace(world: World):
    _aggregates().put_item(Item={**inbox.workspace_config_key(WS_A), **CAPS, 'address_enabled': True})
    status, body = world.call('GET', '/settings/email-inbox', ws=WS_A, caller=ADA)
    assert status == 200, body
    assert (body['address_enabled'], body['addresses']) == (False, [])
    _aggregates().put_item(Item={**inbox_claim_key('acme'), 'workspace_id': WS_B})
    assert world.call('GET', '/settings/email-inbox', ws=WS_A, caller=ADA)[1]['address_enabled'] is False
    _aggregates().put_item(Item={**inbox_claim_key('acme'), 'workspace_id': WS_A})
    assert world.call('GET', '/settings/email-inbox', ws=WS_A, caller=ADA)[1]['addresses'] == [f'acme@{DOMAIN}']


def test_a_caps_save_keeps_off_an_address_whose_row_says_on_without_its_claim(world: World):
    # (the page shows it off: a save that leaves address_enabled out never claims it again)
    _aggregates().put_item(Item={**inbox.workspace_config_key(WS_A), **CAPS, 'address_enabled': True})
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA, body=CAPS)
    assert status == 200, body
    assert (body['address_enabled'], body['addresses']) == (False, [])
    assert _claim('acme') is None
    assert _aggregates().get_item(Key=inbox.workspace_config_key(WS_A))['Item']['address_enabled'] is False


def test_a_workspaces_own_pii_policy_and_dimensions_are_read(world: World):
    # (A's own email profile allows PII; the deployment has none, so its built-in redact applies there)
    from shared.workspace_settings import settings_key
    _aggregates().put_item(Item={**settings_key(WS_A, settings_handler.SOURCES_KIND), 'sources': [
        {'id': inbox.EMAIL_INTAKE_SOURCE, 'label': 'Acme inbox', 'pii': 'allow', 'restricted': False}]})
    status, body = world.call('GET', '/settings/email-inbox', ws=WS_A, caller=ADA)
    assert status == 200, body
    assert (body['pii'], body['profile_configured']) == ('allow', True)
    status, deployment = world.call('GET', '/settings/email-inbox', ws=None, caller=ADA)
    assert status == 200, deployment
    assert (deployment['pii'], deployment['profile_configured']) == ('redact', False)
    status, dims = world.call('POST', '/settings/email-inbox/feedback-type-dimension', ws=WS_A, caller=ADA)
    assert status == 200, dims
    assert dims['dimensions'] == settings_handler._stored_dimensions_or_500(A_SCOPE)
    assert dims['dimensions'] != settings_handler._stored_dimensions_or_500(None)


def test_an_address_another_workspace_holds_is_refused_and_nothing_is_written(world: World):
    _aggregates().put_item(Item={**inbox_claim_key('acme'), 'workspace_id': WS_B})
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA,
                              body={**CAPS, 'address_enabled': True})
    assert status == 409
    assert body.get('code') == 'inbox_address_taken', body
    assert (_claim('acme') or {}).get('workspace_id') == WS_B
    assert 'Item' not in _aggregates().get_item(Key=inbox.workspace_config_key(WS_A))


def test_a_reserved_slug_is_refused(world: World, monkeypatch: pytest.MonkeyPatch):
    # (A's slug, acme, taken as reserved: a slug that is one of the reserved local parts is never a workspace's)
    monkeypatch.setattr(inbox, 'RESERVED_LOCAL_PARTS', frozenset({*inbox.RESERVED_LOCAL_PARTS, 'acme'}))
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA,
                              body={**CAPS, 'address_enabled': True})
    assert status == 409
    assert body.get('code') == 'inbox_address_reserved', body
    assert 'never changes' in str(body)
    assert _claim('acme') is None


def test_no_address_turns_on_while_the_inbox_is_not_deployed(world: World, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings_handler, 'INBOUND_EMAIL_DOMAIN', '')
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA,
                              body={**CAPS, 'address_enabled': True})
    assert status == 409
    assert body.get('code') == 'inbox_not_deployed', body
    assert _claim('acme') is None


def test_address_enabled_must_be_a_boolean(world: World):
    status, _body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA,
                               body={**CAPS, 'address_enabled': 'yes'})
    assert status == 400
    assert _claim('acme') is None


@pytest.mark.parametrize(('method', 'body'), [('GET', None), ('PUT', CAPS),
                                               ('POST', None)], ids=['get', 'put', 'feedback-type'])
def test_a_viewer_is_refused_and_another_workspaces_admin_reaches_nothing(world: World, method: str, body: Any):
    path = ('/settings/email-inbox/feedback-type-dimension' if method == 'POST' else '/settings/email-inbox')
    status, _ = world.call(method, path, ws=WS_A, caller=VIC, body=body)
    assert status == 403
    status, _ = world.call(method, path, ws=WS_A, caller=BEA, body=body)
    assert status == 404
    assert 'Item' not in _aggregates().get_item(Key=inbox.workspace_config_key(WS_A))


def test_without_a_header_the_deployments_inbox_as_before(world: World):
    status, body = world.call('GET', '/settings/email-inbox', ws=None, caller=ADA)
    assert status == 200, body
    assert body['caps'] == DEPLOYMENT_CAPS
    assert body['addresses'] == inbox.inbox_addresses(DOMAIN)
    assert 'address_enabled' not in body


def test_with_the_seam_off_a_header_is_the_deployments_inbox(world: World, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, body = world.call('PUT', '/settings/email-inbox', ws=WS_A, caller=ADA,
                              body={**CAPS, 'address_enabled': True})
    assert status == 200, body
    assert _aggregates().get_item(Key=inbox.CONFIG_KEY)['Item']['daily_cap'] == 50
    assert 'Item' not in _aggregates().get_item(Key=inbox.workspace_config_key(WS_A))
    assert _claim('acme') is None


def test_the_reserved_local_parts_hold_the_deployments_aliases():
    assert set(inbox.ALIASES) <= inbox.RESERVED_LOCAL_PARTS
    assert inbox.is_reserved_local_part('PostMaster')
    assert not inbox.is_reserved_local_part('acme')

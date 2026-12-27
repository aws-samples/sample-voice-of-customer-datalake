"""An email addressed to a workspace's inbox is that workspace's (E2; docs/multi-workspace.md, "Email intake per
workspace").

A recipient local part that a workspace claims (``EMAIL_INBOX#{local}`` in voc-aggregates, E1; its workspace's status
in voc-workspaces) is that workspace's while the
workspace is active and its settings row reads ``address_enabled``: the email is decided on the workspace's own state
(its ``WS#{ws}#email_intake#…`` dedupe rows, each listed in ``WS#{ws}#WATERMARK_KEYS`` for its hard delete, its caps
and counters), queued stamped with the workspace (``workspace_payload``), its raw copy under its ``ws/{ws}/raw/``.
The deployment's aliases, and a local part no workspace claims, are the deployment's, as before; an email naming both
is decided for each, on its own. A claimed address that is off or a workspace that is not active decides nothing, and
never sends the email to the deployment.
"""
from __future__ import annotations

from dataclasses import replace
from email import message_from_bytes
from email.utils import getaddresses
from typing import Any

import pytest

from email_intake import intake
from email_intake.intake import MAX_WORKSPACES_PER_EMAIL, targets
from email_intake.test.conftest import DAY, DOMAIN, WS_A, WS_B, mail, put_email, queued
from shared import email_intake_settings as inbox
from shared.workspace_routing import inbox_claim_key
from shared.ws_repo import SENDER_DIRECTORY, WATERMARK_DIRECTORY, WorkspaceScope

#: The raw lake of the raw-copy cases (``raw_copies``).
RAW_LAKE = 'test-raw-lake'


def _process(aws, ctx, raw: bytes) -> Any:
    """Decide ``raw`` as SES delivered it to its visible To (E3: the envelope routes; test_envelope_routing.py)."""
    key = put_email(aws, 'new.eml', raw=raw)
    envelope = [address for _name, address in getaddresses(message_from_bytes(raw).get_all('To', []))]
    return intake.process_email(raw, key, ctx, envelope=envelope)


def test_an_email_to_a_workspaces_address_is_queued_for_that_workspace_only(aws, routed_ctx):
    outcome = _process(aws, routed_ctx, mail(f'acme@{DOMAIN}'))
    assert outcome.status == 'accepted'
    assert [(m.get('workspace_id'), m.get('source_channel')) for m in queued(aws)] == [(WS_A, 'acme')]


def test_an_email_to_the_deployments_alias_is_the_deployments_as_before(aws, routed_ctx):
    _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}'))
    [message] = queued(aws)
    assert 'workspace_id' not in message
    assert message['source_channel'] == 'feedback'


def test_an_unclaimed_local_part_is_the_deployments_as_before(aws, routed_ctx):
    _process(aws, routed_ctx, mail(f'someone@{DOMAIN}'))
    assert ['workspace_id' in m for m in queued(aws)] == [False]


def test_an_email_to_a_workspace_and_the_deployment_is_decided_for_each(aws, routed_ctx):
    _process(aws, routed_ctx, mail(f'acme@{DOMAIN}, feedback@{DOMAIN}'))
    assert sorted(m.get('workspace_id', '') for m in queued(aws)) == ['', WS_A]


def test_an_address_that_is_off_decides_nothing_and_never_reaches_the_deployment(aws, routed_ctx):
    aws['aggregates'].put_item(Item={**inbox.workspace_config_key(WS_A), inbox.ADDRESS_ENABLED: False})
    outcome = _process(aws, routed_ctx, mail(f'acme@{DOMAIN}'))
    assert (outcome.status, outcome.reason) == ('dropped', 'no_inbox')
    assert queued(aws) == []


def test_a_workspace_that_is_not_active_decides_nothing(aws, routed_ctx, workspaces):
    workspaces.put_item(Item={'pk': f'WS#{WS_A}', 'sk': 'META', 'slug': 'acme', 'status': 'deleting'})
    outcome = _process(aws, routed_ctx, mail(f'acme@{DOMAIN}'))
    assert outcome.reason == 'no_inbox'
    assert queued(aws) == []


def test_a_workspaces_dedupe_rows_are_its_own_and_listed_for_its_delete(aws, routed_ctx):
    _process(aws, routed_ctx, mail(f'acme@{DOMAIN}'))
    sources = {item['source'] for item in aws['watermarks'].scan()['Items']}
    assert sources
    assert all(source.startswith(f'WS#{WS_A}#email_intake#') for source in sources)
    listed = [row for listing in (WATERMARK_DIRECTORY, SENDER_DIRECTORY) for row in aws['aggregates'].query(
        KeyConditionExpression='pk = :p', ExpressionAttributeValues={':p': f'WS#{WS_A}#{listing}'})['Items']]
    assert {f'WS#{WS_A}#{row["sk"]}' for row in listed} == sources
    # (8.00.00, G164) The sender's counter row is listed in the senders' own partition, and only there.
    assert {row['pk'] for row in listed if row['sk'].startswith('email_intake#sender#')} == \
        {f'WS#{WS_A}#{SENDER_DIRECTORY}'}
    assert any(row['pk'] == f'WS#{WS_A}#{WATERMARK_DIRECTORY}' for row in listed)
    # (each directory row outlives its dedupe row by the margin, so the hard delete reaches every live one)
    rows = {item['source']: int(item['ttl']) for item in aws['watermarks'].scan()['Items']}
    from email_intake.state import DIRECTORY_MARGIN
    for row in listed:
        assert int(row['ttl']) == rows[f'WS#{WS_A}#{row["sk"]}'] + int(DIRECTORY_MARGIN.total_seconds())


def test_the_same_email_again_is_a_duplicate_in_the_workspace_and_new_to_another(aws, routed_ctx):
    _process(aws, routed_ctx, mail(f'acme@{DOMAIN}'))
    again = _process(aws, routed_ctx, mail(f'acme@{DOMAIN}'))
    assert again.reason == 'duplicate_message'
    other = _process(aws, routed_ctx, mail(f'bikes@{DOMAIN}'))
    assert other.status == 'accepted'


def test_a_workspaces_caps_and_counters_are_its_own(aws, routed_ctx):
    aws['aggregates'].put_item(Item={**inbox.workspace_config_key(WS_A), inbox.ADDRESS_ENABLED: True,
                                     'daily_cap': 1, 'sender_daily_cap': 20, 'daily_model_calls': 400})
    _process(aws, routed_ctx, mail(f'acme@{DOMAIN}'))
    stats = aws['aggregates'].get_item(Key=inbox.workspace_stats_key(WS_A, DAY))['Item']
    assert int(stats['accepted']) == 1
    assert 'Item' not in aws['aggregates'].get_item(Key=inbox.stats_key(DAY))
    with pytest.raises(intake.DailyCapError):
        _process(aws, routed_ctx, mail(f'acme@{DOMAIN}', '<root-002@customer.example>'))


def test_at_most_five_workspaces_are_decided_for_one_email(routed_ctx, workspaces, aws):
    locals_ = [f'team{n}' for n in range(MAX_WORKSPACES_PER_EMAIL + 2)]
    for n, local in enumerate(locals_):
        ws = f'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7E{n}'
        workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'slug': local, 'status': 'active'})
        aws['aggregates'].put_item(Item={**inbox_claim_key(local), 'workspace_id': ws})
        aws['aggregates'].put_item(Item={**inbox.workspace_config_key(ws), inbox.ADDRESS_ENABLED: True})
    deployment, contexts = targets(routed_ctx, locals_)
    assert not deployment
    assert len(contexts) == MAX_WORKSPACES_PER_EMAIL
    assert [c.inbox_local for c in contexts] == locals_[:MAX_WORKSPACES_PER_EMAIL]


def test_a_workspaces_state_refuses_a_key_outside_it(aws):
    from email_intake.state import IntakeState
    from shared.ws_repo import OutOfScopeError
    state = IntakeState(aws['watermarks'], aws['aggregates'], day=DAY, workspace=WorkspaceScope(WS_A))
    assert state._key('message#x')['source'] == f'WS#{WS_A}#email_intake#message#x'
    with pytest.raises(OutOfScopeError):
        state._watermarks.get({'source': 'email_intake#message#x'})   # (the deployment's row)
    with pytest.raises(OutOfScopeError):
        state._aggregates.get(inbox.workspace_config_key(WS_B))
    assert state.in_workspace(WorkspaceScope(WS_B)).workspace == WorkspaceScope(WS_B)


def raw_copies(aws, routed_ctx, monkeypatch, ws: str, *raws: bytes) -> list[str]:
    """Decide each of ``raws`` (``_process``) with a raw lake, ``ws``'s own source profile allowing a raw copy and
    none for the deployment (its built-in redact keeps none); the raw lake's keys."""
    from shared.test.source_profile_fixtures import seeded_source_profiles
    monkeypatch.setenv('APP_VERSION', '9.1.0')
    aws['s3'].create_bucket(Bucket=RAW_LAKE)
    ctx = replace(routed_ctx, raw_bucket=RAW_LAKE)
    allow = [{'id': inbox.EMAIL_INTAKE_SOURCE, 'label': 'Email', 'pii': 'allow'}]
    with seeded_source_profiles([], workspaces={ws: allow}):
        for raw in raws:
            _process(aws, ctx, raw)
    return [o['Key'] for o in aws['s3'].list_objects_v2(Bucket=RAW_LAKE).get('Contents', [])]


def test_a_workspaces_raw_copy_is_under_its_own_prefix_by_its_own_profile(aws, routed_ctx, monkeypatch):
    # (A's own profile allows a copy; the deployment's has none, so its built-in redact keeps none)
    keys = raw_copies(aws, routed_ctx, monkeypatch, WS_A, mail(f'acme@{DOMAIN}'),
                      mail(f'feedback@{DOMAIN}', '<root-009@customer.example>'))
    assert len(keys) == 1
    assert keys[0].startswith(f'ws/{WS_A}/raw/email_intake/')
    [workspace_message] = [m for m in queued(aws) if m.get('workspace_id') == WS_A]
    assert workspace_message['s3_raw_uri'].endswith(keys[0])


def test_a_deployment_alias_never_routes_to_a_workspace_even_if_claimed(aws, routed_ctx):
    # (E1 refuses the deployment's aliases; a claim of one anyway is never followed)
    aws['aggregates'].put_item(Item={**inbox_claim_key('feedback'), 'workspace_id': WS_A})
    _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}'))
    [message] = queued(aws)
    assert 'workspace_id' not in message


def test_a_workspaces_channel_is_its_own_address_beside_the_deployments(aws, routed_ctx):
    _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}, acme@{DOMAIN}'))
    channels = {m.get('workspace_id', ''): m['source_channel'] for m in queued(aws)}
    assert channels == {'': 'feedback', WS_A: 'acme'}


def test_a_spent_deployment_cap_never_holds_back_a_workspaces_email(aws, routed_ctx):
    aws['aggregates'].put_item(Item={**inbox.CONFIG_KEY, 'daily_cap': 1, 'sender_daily_cap': 20, 'daily_model_calls': 400})
    aws['aggregates'].put_item(Item={**inbox.stats_key(DAY), 'received': 1})
    with pytest.raises(intake.DailyCapError):
        _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}, acme@{DOMAIN}'))
    assert [m.get('workspace_id') for m in queued(aws)] == [WS_A]


def test_a_workspaces_deferral_is_counted_on_its_own_counters(aws, routed_ctx):
    from email_intake import handler
    aws['aggregates'].put_item(Item={**inbox.workspace_config_key(WS_A), inbox.ADDRESS_ENABLED: True,
                                     'daily_cap': 1, 'sender_daily_cap': 20, 'daily_model_calls': 400})
    aws['aggregates'].put_item(Item={**inbox.workspace_stats_key(WS_A, DAY), 'received': 1})
    with pytest.raises(intake.DailyCapError) as caught:
        _process(aws, routed_ctx, mail(f'acme@{DOMAIN}'))
    handler._defer(routed_ctx, {}, caught.value)
    assert int(aws['aggregates'].get_item(Key=inbox.workspace_stats_key(WS_A, DAY))['Item']['deferred']) == 1
    assert 'Item' not in aws['aggregates'].get_item(Key=inbox.stats_key(DAY))


def test_a_target_decided_before_an_interruption_is_never_decided_twice(aws, routed_ctx):
    # (acme drops the email at its sender cap while the deployment's cap defers it; tomorrow, acme's sender cap
    # reset, the retry must not accept it there: its earlier decision stands)
    from email_intake.state import IntakeState
    aws['aggregates'].put_item(Item={**inbox.CONFIG_KEY, 'daily_cap': 1, 'sender_daily_cap': 20, 'daily_model_calls': 400})
    aws['aggregates'].put_item(Item={**inbox.stats_key(DAY), 'received': 1})
    aws['aggregates'].put_item(Item={**inbox.workspace_config_key(WS_A), inbox.ADDRESS_ENABLED: True,
                                     'daily_cap': 200, 'sender_daily_cap': 1, 'daily_model_calls': 400})
    acme = IntakeState(aws['watermarks'], aws['aggregates'], day=DAY, workspace=WorkspaceScope(WS_A))
    assert acme.admit_sender('ana@customer.example')   # (the sender's one email at acme today is spent)
    raw = mail(f'feedback@{DOMAIN}, acme@{DOMAIN}')
    with pytest.raises(intake.DailyCapError):
        _process(aws, routed_ctx, raw)
    assert queued(aws) == []
    # (the next day: both caps are free again)
    aws['aggregates'].put_item(Item={**inbox.stats_key(DAY), 'received': 0})
    for item in aws['watermarks'].scan()['Items']:
        if '#sender#' in item['source']:
            aws['watermarks'].delete_item(Key={'source': item['source']})
    _process(aws, routed_ctx, raw)
    assert [m.get('workspace_id', '') for m in queued(aws)] == ['']


def test_one_targets_error_lets_the_others_be_decided_then_raises(aws, routed_ctx, monkeypatch):
    real = intake._decided

    def failing(target, prepared, key):
        if target.routed is None:
            raise RuntimeError('the deployment target failed')
        return real(target, prepared, key)

    monkeypatch.setattr(intake, '_decided', failing)
    with pytest.raises(RuntimeError, match='deployment target failed'):
        _process(aws, routed_ctx, mail(f'feedback@{DOMAIN}, acme@{DOMAIN}'))
    assert [m.get('workspace_id') for m in queued(aws)] == [WS_A]


def test_the_deployments_channel_is_never_a_workspaces_address(aws, routed_ctx):
    _process(aws, routed_ctx, mail(f'acme@{DOMAIN}, someone@{DOMAIN}'))
    channels = {m.get('workspace_id', ''): m['source_channel'] for m in queued(aws)}
    assert channels == {'': 'someone', WS_A: 'acme'}

"""The agent decision email (G258): agents/decision_mail/{request,recipients,message,handler}.py and the conductor's
hand-off.

The owner's rules, each held here: email only for a run that enters ``needs_human``; only to the people its Home card
is for (the scope's admins for any agent, else the agent's owner) who opted in, re-checked in Cognito (enabled,
matching sub, verified email) before each send; in a workspace, its own members only; once per run per person; at
most ``MAX_PER_DAY`` a day; a send failure never fails the run or the others' emails; the content holds the agent's
name, the waiting step and the link to the run, and no review, no model output; the person's language, else English;
the "turn it off in Account" line."""
from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from agents.decision_mail import handler, message, recipients, request
from shared import agent_decision_mail as mail
from shared import agents_store, outbound_mail
from shared.test.moto_tables import moto_pk_sk_table
from shared.ws_repo import WorkspaceScope

AGENT_ID = 'ag_0123456789ab'
RUN_ID = 'ar_0123456789abcdef'
WS = WorkspaceScope('ws_01HZY5W2X3C4V5B6N7M8K9J0H1')
NOW = datetime(2026, 12, 26, 9, 30, tzinfo=UTC)
SITE = 'https://app.example.invalid'
OBJECTION = 'The PR/FAQ quotes "my parcel never came" from a review'
AGENT = {'agent_id': AGENT_ID, 'name': 'Weekly delivery digest', 'owner_sub': 'sub-owner', 'status': 'enabled',
         'last_run_id': RUN_ID}
RUN = {'run_id': RUN_ID, 'status': 'needs_human', 'error': 'Review: no agreement after 3 round(s).',
       'needs_human': {'reason': 'loop_exhausted', 'node_id': 'n4', 'node_title': 'Persona review',
                       'verdicts': [{'name': 'Ada', 'objections': [OBJECTION]}]}}
#: username -> (sub, enabled, verified, email, groups)
ACCOUNTS = {
    'admin': ('sub-admin', True, 'true', 'admin@example.com', ['admins']),
    'owner': ('sub-owner', True, 'true', 'owner@example.com', ['users']),
    'reader': ('sub-reader', True, 'true', 'reader@example.com', ['users']),
    'gone-admin': ('sub-gone', False, 'true', 'gone@example.com', ['admins']),
    'swapped': ('sub-someone-else', True, 'true', 'swapped@example.com', ['admins']),
    'unverified': ('sub-unverified', True, 'false', 'unverified@example.com', ['admins']),
}


def _cognito() -> MagicMock:
    cognito = MagicMock()

    def get_user(Username: str, **_pool: str) -> dict:
        if Username not in ACCOUNTS:
            raise ClientError({'Error': {'Code': 'UserNotFoundException'}}, 'AdminGetUser')
        sub, enabled, verified, email, _groups = ACCOUNTS[Username]
        return {'Username': Username, 'Enabled': enabled, 'UserAttributes': [
            {'Name': 'sub', 'Value': sub}, {'Name': 'email', 'Value': email},
            {'Name': 'email_verified', 'Value': verified}]}

    def groups(Username: str, **_kwargs: object) -> dict:
        return {'Groups': [{'GroupName': name} for name in ACCOUNTS[Username][4]]}

    cognito.admin_get_user.side_effect = get_user
    cognito.admin_list_groups_for_user.side_effect = groups
    return cognito


def _row(username: str, sub: str, *, language: str = 'en', site: str = SITE) -> dict:
    return {'sub': sub, 'username': username, 'enabled': True, 'language': language, 'site_url': site}


@pytest.fixture
def aggregates():
    yield from moto_pk_sk_table('test-aggregates')


@pytest.fixture
def world(aggregates):
    """Cognito, the agent and its run, and SES: every send recorded."""
    sent: list[outbound_mail.SimpleEmail] = []
    cognito = _cognito()
    with patch.dict('os.environ', {'USER_POOL_ID': 'us-east-1_pool', 'EMAIL_FROM': 'noreply@voc.example.com'}), \
         patch.object(recipients, 'get_cognito_idp_client', return_value=cognito), \
         patch.object(handler, 'optional_aggregates_table', return_value=aggregates), \
         patch.object(agents_store, 'get_agents_table', return_value=MagicMock(name='agents')), \
         patch.object(agents_store, 'get_agent', return_value=dict(AGENT)) as get_agent, \
         patch.object(agents_store, 'get_run', return_value=dict(RUN)) as get_run, \
         patch.object(outbound_mail, 'send', side_effect=lambda email, _from: sent.append(email)) as send:
        yield {'sent': sent, 'send': send, 'get_agent': get_agent, 'get_run': get_run, 'aggregates': aggregates,
               'cognito': cognito}


def _opt_in(aggregates, row: dict, workspace: WorkspaceScope | None = None) -> None:
    aggregates.put_item(Item={**mail.preference_key(row['sub'], workspace=workspace), **row})


def _event(workspace: WorkspaceScope | None = None) -> dict:
    return request.payload(AGENT_ID, RUN_ID, workspace)


def _recipients_of(world) -> list[str]:
    return sorted(email.to for email in world['sent'])


class TestWhoGetsIt:
    def test_the_deployments_admins_and_the_owner_who_opted_in(self, world):
        for username in ('admin', 'owner', 'reader'):
            _opt_in(world['aggregates'], _row(username, ACCOUNTS[username][0]))
        outcomes = handler.send_for_run(_event(), now=NOW)
        assert _recipients_of(world) == ['admin@example.com', 'owner@example.com']
        assert outcomes == {'sent': 2, 'not_recipient': 1}

    def test_nobody_who_did_not_opt_in(self, world):
        world['aggregates'].put_item(Item={**mail.preference_key('sub-admin', workspace=None),
                                           **_row('admin', 'sub-admin'), 'enabled': False})
        assert handler.send_for_run(_event(), now=NOW) == {}
        assert world['sent'] == []

    @pytest.mark.parametrize(('username', 'sub'), [
        ('gone-admin', 'sub-gone'),             # disabled
        ('swapped', 'sub-swapped-row'),         # the account's sub is no longer the row's
        ('unverified', 'sub-unverified'),       # no verified email
        ('nobody', 'sub-nobody')])              # the account is gone
    def test_an_account_that_cognito_no_longer_vouches_for(self, world, username, sub):
        _opt_in(world['aggregates'], _row(username, sub))
        handler.send_for_run(_event(), now=NOW)
        assert world['sent'] == []

    def test_in_a_workspace_its_admins_and_its_member_owner(self, world):
        roles = {'sub-admin': 'admin', 'sub-owner': 'viewer', 'sub-reader': 'editor'}
        for username in ('admin', 'owner', 'reader'):
            _opt_in(world['aggregates'], _row(username, ACCOUNTS[username][0]), WS)
        with patch.object(recipients, 'current_role', side_effect=lambda _ws, sub: roles.get(sub)) as role:
            handler.send_for_run(_event(WS), now=NOW)
        assert _recipients_of(world) == ['admin@example.com', 'owner@example.com']
        # Every read is the run's own workspace's; the deployment's admins group is never asked there.
        assert {call.args[0] for call in role.call_args_list} == {WS.ws}
        assert {call.kwargs['workspace'] for call in world['get_agent'].call_args_list} == {WS}
        world['cognito'].admin_list_groups_for_user.assert_not_called()

    def test_in_a_workspace_an_owner_who_left_and_a_deployment_admin_get_nothing(self, world):
        for username in ('admin', 'owner'):
            _opt_in(world['aggregates'], _row(username, ACCOUNTS[username][0]), WS)
        with patch.object(recipients, 'current_role', return_value=None):
            handler.send_for_run(_event(WS), now=NOW)
        assert world['sent'] == []

    def test_a_workspace_run_reads_no_other_scopes_opt_ins(self, world):
        _opt_in(world['aggregates'], _row('admin', 'sub-admin'))   # the deployment's
        _opt_in(world['aggregates'], _row('admin', 'sub-admin'), WorkspaceScope('ws_01HZY5W2X3C4V5B6N7M8K9J0H2'))
        with patch.object(recipients, 'current_role', return_value='admin'):
            assert handler.send_for_run(_event(WS), now=NOW) == {}
        assert world['sent'] == []


class TestAtScale:
    """review 8.00.00 agents-01: opted-in people the card is not for cost no account read, and a send about to time
    out counts the people it left, never drops them silently."""

    def test_a_person_the_card_is_not_for_costs_no_account_read(self, world):
        _opt_in(world['aggregates'], _row('reader', 'sub-reader'))
        assert handler.send_for_run(_event(), now=NOW) == {'not_recipient': 1}
        world['cognito'].admin_get_user.assert_not_called()

    def test_in_a_workspace_a_non_admin_member_costs_no_directory_read(self, world):
        _opt_in(world['aggregates'], _row('reader', 'sub-reader'), WS)
        with patch.object(recipients, 'current_role', return_value='editor'):
            assert handler.send_for_run(_event(WS), now=NOW) == {'not_recipient': 1}
        world['cognito'].admin_get_user.assert_not_called()

    def test_out_of_time_the_rest_are_counted_and_unchecked(self, world):
        for username in ('admin', 'owner', 'reader'):
            _opt_in(world['aggregates'], _row(username, ACCOUNTS[username][0]))
        left = iter([60_000, 1_000])
        outcomes = handler.send_for_run(_event(), now=NOW, remaining_ms=lambda: next(left))
        assert outcomes == {'sent': 1, 'out_of_time': 2}
        assert len(world['sent']) == 1


class TestWhen:
    @pytest.mark.parametrize(('agent', 'run'), [
        (AGENT, {**RUN, 'status': 'queued'}), (AGENT, None), (None, RUN),
        ({**AGENT, 'status': 'archived'}, RUN), ({**AGENT, 'last_run_id': 'ar_ffffffffffffffff'}, RUN)])
    def test_only_while_the_run_still_waits_as_the_agents_last(self, world, agent, run):
        _opt_in(world['aggregates'], _row('admin', 'sub-admin'))
        world['get_agent'].return_value, world['get_run'].return_value = agent, run
        assert handler.send_for_run(_event(), now=NOW) == {'not_waiting': 1}
        assert world['sent'] == []

    def test_once_per_run_per_person(self, world):
        _opt_in(world['aggregates'], _row('admin', 'sub-admin'))
        handler.send_for_run(_event(), now=NOW)
        assert handler.send_for_run(_event(), now=NOW) == {'repeat': 1}
        assert len(world['sent']) == 1

    def test_at_most_max_per_day_per_person(self, world):
        _opt_in(world['aggregates'], _row('admin', 'sub-admin'))
        outcomes = []
        for index in range(mail.MAX_PER_DAY + 1):
            run_id = f'ar_{index:016x}'
            world['get_run'].return_value = {**RUN, 'run_id': run_id}
            world['get_agent'].return_value = {**AGENT, 'last_run_id': run_id}
            outcomes.append(handler.send_for_run({'agent_id': AGENT_ID, 'run_id': run_id}, now=NOW))
        assert outcomes[-1] == {'daily_limit': 1}
        assert len(world['sent']) == mail.MAX_PER_DAY

    def test_nothing_without_email_from(self, world):
        _opt_in(world['aggregates'], _row('admin', 'sub-admin'))
        assert handler.send_for_run(_event(), now=NOW, env={}) == {'email_off': 1}
        assert world['sent'] == []

    @pytest.mark.parametrize('event', [{}, {'agent_id': 'ag_x', 'run_id': RUN_ID}, {'agent_id': AGENT_ID}])
    def test_a_malformed_event_sends_nothing(self, world, event):
        assert handler.send_for_run(event, now=NOW) == {'not_waiting': 1}
        assert world['sent'] == []


class TestFailures:
    def test_a_failed_send_never_stops_the_others_nor_raises(self, world):
        _opt_in(world['aggregates'], _row('admin', 'sub-admin'))
        _opt_in(world['aggregates'], _row('owner', 'sub-owner'))
        failing = {'admin@example.com'}

        def send(email, _from):
            if email.to in failing:
                raise ClientError({'Error': {'Code': 'MessageRejected'}}, 'SendEmail')
            world['sent'].append(email)

        world['send'].side_effect = send
        assert handler.send_for_run(_event(), now=NOW) == {'send_failed': 1, 'sent': 1}
        assert _recipients_of(world) == ['owner@example.com']

    def test_a_failed_read_of_the_run_answers_and_raises_nothing(self, world):
        world['get_run'].side_effect = RuntimeError('boom')
        assert handler.send_for_run(_event(), now=NOW) == {'send_failed': 1}

    def test_a_directory_fault_leaves_that_person_out(self, world):
        _opt_in(world['aggregates'], _row('admin', 'sub-admin'))
        broken = MagicMock()
        broken.admin_list_groups_for_user.return_value = {'Groups': [{'GroupName': 'admins'}]}
        broken.admin_get_user.side_effect = ClientError({'Error': {'Code': 'InternalErrorException'}}, 'AdminGetUser')
        with patch.object(recipients, 'get_cognito_idp_client', return_value=broken):
            assert handler.send_for_run(_event(), now=NOW) == {'check_failed': 1}

    def test_the_lambda_handler_never_raises(self, world):
        world['get_agent'].side_effect = RuntimeError('boom')
        context = SimpleNamespace(
            function_name='voc-agent-decision-mail', memory_limit_in_mb=256,
            invoked_function_arn='arn:aws:lambda:us-east-1:123456789012:function:voc-agent-decision-mail',
            aws_request_id='req-1', get_remaining_time_in_millis=lambda: 60_000)
        assert handler.lambda_handler(_event(), context) == {'outcomes': {'send_failed': 1}}


class TestContent:
    def test_the_agent_the_step_the_link_and_the_way_out_nothing_else(self, world):
        _opt_in(world['aggregates'], _row('admin', 'sub-admin'))
        handler.send_for_run(_event(), now=NOW)
        (email,) = world['sent']
        assert email.subject == 'VoC Analytics - Agent "Weekly delivery digest" needs your decision'
        assert 'Waiting at: Persona review' in email.text
        assert f'{SITE}/agents/{AGENT_ID}/runs' in email.text
        assert 'Account → Preferences' in email.text
        for words in (OBJECTION, 'my parcel', RUN['error'], 'loop_exhausted', 'Ada'):
            assert words not in email.text + email.html + email.subject

    def test_a_workspaces_link_is_under_its_own_path(self, world):
        _opt_in(world['aggregates'], _row('admin', 'sub-admin', site=f'{SITE}/workspace/acme'), WS)
        with patch.object(recipients, 'current_role', return_value='admin'):
            handler.send_for_run(_event(WS), now=NOW)
        assert f'{SITE}/workspace/acme/agents/{AGENT_ID}/runs' in world['sent'][0].text

    def test_in_the_persons_language(self, world):
        _opt_in(world['aggregates'], _row('admin', 'sub-admin', language='de'))
        handler.send_for_run(_event(), now=NOW)
        assert 'Entscheidung' in world['sent'][0].subject
        assert '<html lang="de">' in world['sent'][0].html

    def test_every_language_has_every_word(self):
        assert sorted(message.LABELS) == sorted(('en', 'es', 'fr', 'de', 'pt', 'ja', 'zh', 'ko', 'pl'))
        assert all(set(words) == set(message.LABELS['en']) for words in message.LABELS.values())

    def test_an_unknown_language_reads_english(self):
        email = message.decision_email(to='a@example.com', language='xx', agent_name='Digest', agent_id=AGENT_ID,
                                       step_title='Review', site_url=SITE)
        assert 'needs your decision' in email.subject
        assert '<html lang="en">' in email.html

    @pytest.mark.parametrize('name', ['', 'Visit www.example.com now', 'mail me@example.com', 'https://evil.example'])
    def test_a_link_like_or_empty_name_shows_the_agents_id(self, name):
        assert message.agent_label(name, AGENT_ID) == AGENT_ID

    def test_a_link_like_step_is_left_out(self):
        email = message.decision_email(to='a@example.com', language='en', agent_name='Digest', agent_id=AGENT_ID,
                                       step_title='see https://evil.example', site_url=SITE)
        assert 'Waiting at' not in email.text
        assert 'evil' not in email.text + email.html

    def test_names_are_escaped_in_the_html_and_kept_to_one_line(self):
        email = message.decision_email(to='a@example.com', language='en', agent_name='<b>Digest</b>\nBcc: x',
                                       agent_id=AGENT_ID, step_title='Review', site_url=SITE)
        assert '<b>Digest' not in email.html
        assert '&lt;b&gt;Digest' in email.html
        assert '\n' not in email.subject

    @pytest.mark.parametrize(('site', 'agent_id'), [('http://app.example.invalid', AGENT_ID), (SITE, '../x')])
    def test_no_link_is_made_from_a_bad_address_or_id(self, site, agent_id):
        with pytest.raises(ValueError, match=r'^not an (agent id|https address)$'):
            message.runs_link(site, agent_id)


class TestHandOff:
    def test_nothing_is_invoked_without_the_worker(self):
        with patch.dict('os.environ', {request.FUNCTION_ENV: ''}), \
             patch.object(request, 'invoke_lambda_async') as invoke:
            assert request.hand_off(AGENT_ID, RUN_ID, None) is False
        invoke.assert_not_called()

    def test_the_run_and_its_workspace_are_handed_to_the_worker(self):
        with patch.dict('os.environ', {request.FUNCTION_ENV: 'voc-agent-decision-mail'}), \
             patch.object(request, 'invoke_lambda_async') as invoke:
            assert request.hand_off(AGENT_ID, RUN_ID, WS) is True
        invoke.assert_called_once_with('voc-agent-decision-mail',
                                       {'agent_id': AGENT_ID, 'run_id': RUN_ID, 'workspace_id': WS.ws})

    def test_a_failed_invoke_never_raises(self):
        with patch.dict('os.environ', {request.FUNCTION_ENV: 'voc-agent-decision-mail'}), \
             patch.object(request, 'invoke_lambda_async',
                          side_effect=ClientError({'Error': {'Code': 'TooManyRequestsException'}}, 'Invoke')):
            assert request.hand_off(AGENT_ID, RUN_ID, None) is False


class TestTheConductorHandsOff:
    """The conductor's ``_finish``, the one place a run enters ``needs_human``, hands it off; no other end does."""

    @pytest.fixture
    def finish(self):
        from agents.conductor import handler as conductor
        with patch.object(conductor.store, 'finish_run', return_value=True), \
             patch.object(conductor.store, 'append_event'), \
             patch.object(conductor.store, 'bound_scope', return_value=WS), \
             patch.object(conductor.run_memory, 'enqueue_finished_run'), \
             patch.object(conductor.notices, 'run_changed'), \
             patch.object(conductor.decision_mail, 'hand_off') as hand_off:
            yield conductor._finish, hand_off

    def test_a_run_that_waits_is_handed_off_in_its_scope(self, finish):
        run_finish, hand_off = finish
        assert run_finish(AGENT_ID, RUN_ID, agents_store.RUN_NEEDS_HUMAN, 'Stop.', {'reason': 'end_node'}) == {
            'kind': 'finish', 'status': 'needs_human'}
        hand_off.assert_called_once_with(AGENT_ID, RUN_ID, WS)

    @pytest.mark.parametrize('status', ['completed', 'failed'])
    def test_no_other_end_is(self, finish, status):
        run_finish, hand_off = finish
        run_finish(AGENT_ID, RUN_ID, status, 'Done.')
        hand_off.assert_not_called()

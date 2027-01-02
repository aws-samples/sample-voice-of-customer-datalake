"""A self-managed GitLab instance reaches every call site of its connection (8.00.00, G256): the save's check of the
token and the stored row and credential (connections.py, named once at the creation, never moved by a later save), the
broker's reader (credentials.py), each request of the GitLab client and every address it makes (gitlab.py, one
transport per instance), the checkout cache's fetch (router.py, cache.py, its name resolved again first) and the run's
issue, merge request and compare links (run_links.py, views_inspector.py)."""
from __future__ import annotations

import base64
import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

import pytest
from moto import mock_aws

from engineering.board.test.table import RUN, engineering_table
from engineering.board.test.table import TABLE as BOARD_TABLE
from engineering.connectors import gitlab_api
from engineering.connectors.cache import EntryRefused, remote_url, token_environment
from engineering.connectors.connections import (
    LOG_PREFIX,
    OTHER_INSTANCE,
    ROW_PREFIX,
    ConnectionRefused,
    ConnectionStore,
    parse_request,
    partition,
)
from engineering.connectors.credentials import CredentialUnusable, GitLabTokenCredential, parse_stored
from engineering.connectors.github import GitHubHost
from engineering.connectors.gitlab import GitLabHost
from engineering.connectors.gitlab_api import GITLAB_HOST, check_token
from engineering.connectors.gitlab_instance import HostRefused
from engineering.connectors.hosts import FetchAccess
from engineering.connectors.router import HostRouter
from engineering.connectors.test.app_keys import credential as app_credential
from engineering.connectors.test.connections_aws import connections_aws
from engineering.connectors.test.fakes import BRANCH
from engineering.connectors.test.gitlab_fakes import PROJECT, PROJECT_ID, TOKEN, Clock, FakeGitLab, P, answer
from engineering.connectors.test.test_cache import COMMIT, CONNECTION, GEN, FakeGit, Tokens, filler
from engineering.connectors.test.test_connections import ADMIN, PREFIX, TABLE, WHEN, FakeCheck, gitlab_body
from engineering.connectors.test.test_gitlab_writes import TREE, draftable
from engineering.connectors.transport import Transport
from engineering.run_links import issue_link, link_of, own_url, pull_request_link, run_links, writes_pk
from engineering.runtime.outputs import run_branch
from engineering.views_inspector import _compare_url

INSTANCE = 'gitlab.example.com'
WEB = f'https://{INSTANCE}/{PROJECT}'
#: The project's path as the token check (``FakeCheck``) answers it, which the save stores.
CHECKED_PROJECT = 'Example-Org/payments/refund-service'


# --- the save: checked on the instance, stored on the row and in the credential, never moved -------------------------


@dataclass
class Saves:
    """The connections over moto, with the token check (``FakeCheck``) and the instance's resolution recorded."""

    table: Any
    ssm: Any
    key_id: str
    check: FakeCheck = field(default_factory=FakeCheck)
    resolved: list[str] = field(default_factory=list)
    private: frozenset[str] = frozenset()

    def _public(self, host: str) -> None:
        self.resolved.append(host)
        if host in self.private:
            raise HostRefused(f'gitlab_host {host} resolves to an address that is not public')

    def store(self) -> ConnectionStore:
        return ConnectionStore(self.table, lambda: self.ssm, PREFIX, self.key_id, lambda _connection: [],
                               clock=lambda: WHEN, gitlab=self.check, public_host=self._public)

    def save(self, connection_id: str = 'docs', **change: Any) -> dict[str, Any]:
        return self.store().save(connection_id, parse_request(gitlab_body(**change)), ADMIN)[0]

    def row(self, connection_id: str = 'docs') -> dict[str, Any]:
        return self.table.get_item(Key={'pk': partition(), 'sk': f'{ROW_PREFIX}{connection_id}'})['Item']

    def parameter(self, connection_id: str = 'docs') -> str:
        return self.ssm.get_parameter(Name=f'{PREFIX}{connection_id}', WithDecryption=True)['Parameter']['Value']


@pytest.fixture
def saves() -> Iterator[Saves]:
    with mock_aws():
        yield Saves(*connections_aws(TABLE))


def test_a_self_managed_connection_is_checked_on_its_instance_and_stored_with_it(saves: Saves) -> None:
    connection = saves.save(gitlab_host='https://GitLab.Example.com/')
    assert (saves.resolved, saves.check.hosts) == ([INSTANCE], [INSTANCE])
    assert (connection['host'], connection['gitlab_host']) == ('gitlab', INSTANCE)
    assert saves.row()['gitlab_host'] == INSTANCE
    stored = parse_stored(saves.parameter())
    assert isinstance(stored, GitLabTokenCredential)
    assert stored.host == INSTANCE
    audit = [row for row in saves.table.scan()['Items'] if row['sk'].startswith(LOG_PREFIX)]
    assert audit[-1]['changes']['gitlab_host'] == {'from': None, 'to': INSTANCE}


def test_a_gitlab_com_connection_names_no_instance_and_resolves_nothing(saves: Saves) -> None:
    connection = saves.save()
    assert (saves.resolved, saves.check.hosts, connection['gitlab_host']) == ([], [GITLAB_HOST], GITLAB_HOST)
    assert 'gitlab_host' not in saves.row()
    assert 'instance' not in json.loads(saves.parameter())


def test_a_save_that_names_no_instance_keeps_the_connection_s_own(saves: Saves) -> None:
    saves.save(gitlab_host=INSTANCE)
    # (the project's path as GitLab spells it, the check's answer: the same repository, so no credential is needed)
    kept = saves.save(repository=CHECKED_PROJECT, default_branch='develop', credential=None)
    renewed = saves.save()   # (a new token, the instance not named: checked on the connection's own)
    assert (kept['gitlab_host'], renewed['gitlab_host'], saves.check.hosts) == (INSTANCE, INSTANCE,
                                                                               [INSTANCE, INSTANCE])
    stored = parse_stored(saves.parameter())
    assert isinstance(stored, GitLabTokenCredential)
    assert stored.host == INSTANCE


@pytest.mark.parametrize('other', ['gitlab.example.org', 'gitlab.com'])   # (another public name: .example is reserved)
def test_a_save_never_moves_a_connection_to_another_instance(saves: Saves, other: str) -> None:
    saves.save(gitlab_host=INSTANCE)
    with pytest.raises(ConnectionRefused, match='never changes') as refused:
        saves.save(gitlab_host=other)
    assert (refused.value.kind, str(refused.value)) == ('conflict', OTHER_INSTANCE)
    assert saves.row()['gitlab_host'] == INSTANCE


def test_a_gitlab_com_connection_never_moves_to_a_self_managed_instance(saves: Saves) -> None:
    saves.save()
    with pytest.raises(ConnectionRefused, match='never changes'):
        saves.save(gitlab_host=INSTANCE)


def test_an_instance_that_resolves_to_a_private_address_is_refused_before_the_token_is_sent(saves: Saves) -> None:
    saves.private = frozenset({INSTANCE})
    with pytest.raises(ConnectionRefused, match='not public') as refused:
        saves.save(gitlab_host=INSTANCE)
    assert (refused.value.kind, saves.check.asked, saves.table.scan()['Items']) == ('invalid', [], [])
    assert saves.ssm.describe_parameters()['Parameters'] == []


@pytest.mark.parametrize(('body', 'said'), [
    (gitlab_body(gitlab_host='http://gitlab.example.com'), 'https only'),
    (gitlab_body(gitlab_host='10.0.0.5'), 'IP address'),
    (gitlab_body(gitlab_host='https://ops@gitlab.example.com'), 'user name'),
    (gitlab_body(gitlab_host='https://gitlab.example.com/group'), 'has a path'),
    (gitlab_body(gitlab_host='gitlab.internal'), 'reserved, private or service'),
    ({'host': 'github', 'repository': 'example-org/shop', 'default_branch': 'main', 'gitlab_host': INSTANCE},
     "GitHub connection names none"),
])
def test_an_instance_off_its_rule_is_refused_by_the_request_s_check(body: dict[str, Any], said: str) -> None:
    with pytest.raises(ConnectionRefused, match=said) as refused:
        parse_request(body)
    assert refused.value.kind == 'invalid'
    assert TOKEN not in str(refused.value)


def test_the_token_check_reaches_the_connection_s_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    made: list[tuple[float, str]] = []
    api = FakeGitLab().on('GET', '/api/v4/personal_access_tokens/self', answer(401, {}))

    def transport(timeout: float, host: str = GITLAB_HOST) -> Transport:
        made.append((timeout, host))
        return api

    monkeypatch.setattr(gitlab_api, 'gitlab_transport', transport)
    with pytest.raises(gitlab_api.TokenRefused):
        check_token(TOKEN, PROJECT, WHEN.date(), host=INSTANCE)
    assert made == [(gitlab_api.CHECK_TIMEOUT_SECONDS, INSTANCE)]


# --- the broker's reader and the GitLab client ---------------------------------------------------------------------


def _stored(**change: Any) -> str:
    return json.dumps({'host': 'gitlab', 'project_id': PROJECT_ID, 'repository': PROJECT, 'token': TOKEN,
                       'expires_at': '2027-11-01', **change})


def test_the_broker_s_reader_takes_the_instance_from_the_credential_and_fails_closed_on_one_off_its_rule() -> None:
    found = parse_stored(_stored(instance=INSTANCE))
    assert isinstance(found, GitLabTokenCredential)
    assert found.host == INSTANCE
    default = parse_stored(_stored())
    assert isinstance(default, GitLabTokenCredential)
    assert default.host == GITLAB_HOST
    for bad in ('10.0.0.5', 'gitlab.local', 'http://gitlab.example.com', 7):
        with pytest.raises(CredentialUnusable):
            parse_stored(_stored(instance=bad))


@dataclass
class Instances:
    """The client's transports, one fake per instance, and every instance asked for."""

    apis: dict[str, FakeGitLab]
    asked: list[str] = field(default_factory=list)

    def __call__(self, host: str) -> Transport:
        self.asked.append(host)
        return self.apis[host]


def _self_managed() -> GitLabTokenCredential:
    return GitLabTokenCredential(project_id=PROJECT_ID, repository=PROJECT, token=TOKEN, expires_at='2027-11-01',
                                 host=INSTANCE)


def _saas() -> GitLabTokenCredential:
    return GitLabTokenCredential(project_id=PROJECT_ID, repository=PROJECT, token=TOKEN, expires_at='2027-11-01')


def _client(instances: Instances) -> GitLabHost:
    credentials = {'self': _self_managed(), 'saas': _saas()}
    return GitLabHost(credentials.__getitem__, clock=Clock(), transports=instances)


def test_each_connection_s_requests_go_to_its_own_instance_alone() -> None:
    own, saas = FakeGitLab(), FakeGitLab()
    for api in (own, saas):
        api.on('GET', f'{P}/repository/files/README.md/raw?ref=HEAD', answer(200, '# hi'))
    instances = Instances({INSTANCE: own, GITLAB_HOST: saas})
    client = _client(instances)
    client.read('self', 'file', 'README.md', None)
    assert (len(own.sent), len(saas.sent), instances.asked) == (1, 0, [INSTANCE])
    client.read('saas', 'file', 'README.md', None)
    assert (len(own.sent), len(saas.sent), instances.asked) == (1, 1, [INSTANCE, GITLAB_HOST])
    assert own.sent[0].headers['Authorization'] == f'Bearer {TOKEN}'


@pytest.mark.parametrize(('on', 'kind'), [('issue', 'issues'), ('pull_request', 'merge_requests')])
def test_a_note_s_address_is_on_the_connection_s_instance(on: Any, kind: str) -> None:
    api = FakeGitLab().on('POST', f'{P}/{kind}/42/notes', answer(201, {'id': 99}))
    url = _client(Instances({INSTANCE: api})).post_comment('self', on, 42, 'Thanks')
    assert url == f'{WEB}/-/{kind}/42#note_99'


def test_the_run_s_own_note_is_looked_for_on_the_instance_and_answered_with_its_address() -> None:
    marker = '<!-- voc-engineering-run:01JD3R4NZXQ7Y2W8K4M6P9T0AB -->'
    notes = f'{P}/issues/42/notes?per_page=100&sort=desc&order_by=created_at&page=1'
    own = {'author': {'id': 7001}, 'system': False}
    api = (FakeGitLab().on('GET', '/api/v4/user', answer(200, {'id': 7001}))
           .on('GET', notes, answer(200, [{'id': 3, 'body': f'Triage\n\n{marker}', **own}])))
    found = _client(Instances({INSTANCE: api})).issue_comment('self', 42, marker)
    assert found == f'{WEB}/-/issues/42#note_3'
    assert [path for _, path in api.calls()] == ['/api/v4/user', notes]


def test_a_merge_request_the_client_opens_names_its_instance() -> None:
    api = draftable(FakeGitLab(), open_mrs=[])
    ref = _client(Instances({INSTANCE: api})).open_or_update_draft_pr('self', BRANCH, 'main', 'Fix', 'Body', TREE)
    assert (ref.host, ref.instance) == ('gitlab', INSTANCE)
    saas = draftable(FakeGitLab(), open_mrs=[])
    assert _client(Instances({GITLAB_HOST: saas})).open_or_update_draft_pr(
        'saas', BRANCH, 'main', 'Fix', 'Body', TREE).instance == ''


# --- the checkout cache's fetch ------------------------------------------------------------------------------------


def test_the_router_hands_the_cache_the_connection_s_instance() -> None:
    router = HostRouter(lambda _c: _self_managed(), GitHubHost(lambda _c: app_credential()),
                        GitLabHost(lambda _c: _self_managed(), FakeGitLab()))
    assert router.fetch_access('gl') == FetchAccess(PROJECT, TOKEN, host='gitlab', revocable=False, instance=INSTANCE)


def test_the_fetch_s_remote_and_its_token_header_are_the_instance_s() -> None:
    assert remote_url(PROJECT, 'gitlab', INSTANCE) == f'{WEB}.git'
    assert remote_url(PROJECT, 'gitlab') == f'https://gitlab.com/{PROJECT}.git'
    assert token_environment(PROJECT, TOKEN, 'gitlab', INSTANCE)['GIT_CONFIG_KEY_0'] == f'http.{WEB}.git.extraHeader'
    with pytest.raises(EntryRefused, match='public DNS name'):
        remote_url(PROJECT, 'gitlab', '10.0.0.5')


def test_a_fill_resolves_the_instance_again_then_fetches_from_it_alone(tmp_path: Any) -> None:
    git, resolved = FakeGit(), list[str]()
    tokens = Tokens(access=FetchAccess(PROJECT, TOKEN, host='gitlab', revocable=False, instance=INSTANCE))
    assert filler(tmp_path, git, tokens=tokens, public_host=resolved.append).fill(CONNECTION, COMMIT, GEN) == 'filled'
    args, env, _timeout = next(call for call in git.calls if 'fetch' in call[0])
    header = base64.b64encode(f'oauth2:{TOKEN}'.encode()).decode()
    assert (resolved, f'{WEB}.git' in args) == ([INSTANCE], True)
    assert (env['GIT_CONFIG_KEY_0'], env['GIT_CONFIG_VALUE_0']) == (f'http.{WEB}.git.extraHeader',
                                                                     f'Authorization: Basic {header}')


def test_a_fill_whose_instance_now_resolves_to_a_private_address_fetches_nothing(tmp_path: Any) -> None:
    def private(host: str) -> None:
        raise HostRefused(f'gitlab_host {host} resolves to an address that is not public')

    git = FakeGit()
    tokens = Tokens(access=FetchAccess(PROJECT, TOKEN, host='gitlab', revocable=False, instance=INSTANCE))
    with pytest.raises(EntryRefused, match='not public'):
        filler(tmp_path, git, tokens=tokens, public_host=private).fill(CONNECTION, COMMIT, GEN)
    assert [call for call in git.calls if 'fetch' in call[0]] == []


def test_a_gitlab_com_fill_resolves_nothing_first(tmp_path: Any) -> None:
    resolved: list[str] = []
    tokens = Tokens(access=FetchAccess(PROJECT, TOKEN, host='gitlab', revocable=False, instance=GITLAB_HOST))
    assert filler(tmp_path, FakeGit(), tokens=tokens, public_host=resolved.append).fill(
        CONNECTION, COMMIT, GEN) == 'filled'
    assert resolved == []


# --- the run's links -----------------------------------------------------------------------------------------------


def test_the_run_s_issue_and_merge_request_are_kept_on_its_instance() -> None:
    issue = issue_link('gitlab', PROJECT, 7, INSTANCE)
    assert issue is not None
    assert (issue.url, issue.item()['instance']) == (f'{WEB}/-/issues/7', INSTANCE)
    branch = run_branch('run-1')
    link = pull_request_link('gitlab', PROJECT, 8, f'{WEB}/-/merge_requests/8', branch, 'main', INSTANCE)
    assert link is not None
    assert link_of(link.result(), PROJECT) == link   # (read back with the instance its record names)
    assert json.loads(link.result())['instance'] == INSTANCE


@pytest.mark.parametrize(('host', 'url', 'instance'), [
    ('gitlab', f'https://gitlab.com/{PROJECT}/-/merge_requests/8', INSTANCE),   # (gitlab.com, the record an instance)
    ('gitlab', f'{WEB}/-/merge_requests/8', ''),   # (the instance's, the record none)
    ('gitlab', f'https://other.example.net/{PROJECT}/-/merge_requests/8', INSTANCE),
    ('github', f'https://{INSTANCE}/example-org/shop/pull/8', INSTANCE),   # (an instance is GitLab's alone)
    ('gitlab', f'https://10.0.0.5/{PROJECT}/-/merge_requests/8', '10.0.0.5'),
])
def test_an_address_off_the_record_s_own_instance_is_never_kept(host: str, url: str, instance: str) -> None:
    repository = 'example-org/shop' if host == 'github' else PROJECT
    assert not own_url(host, repository, 'pull_request', 8, url, instance)


def test_a_pushed_change_s_compare_page_is_on_the_run_s_instance() -> None:
    assert _compare_url('gitlab', PROJECT, 'main', 'voc-agent/run-1-fix', INSTANCE) == (
        f'{WEB}/-/compare/main...voc-agent/run-1-fix')
    assert _compare_url('gitlab', PROJECT, 'main', 'voc-agent/run-1-fix') == (
        f'https://gitlab.com/{PROJECT}/-/compare/main...voc-agent/run-1-fix')
    assert _compare_url('github', 'example-org/shop', 'main', 'voc-agent/run-1-fix', INSTANCE) is None


def test_the_run_monitor_reads_a_self_managed_merge_request_back_and_names_the_run_s_instance() -> None:
    result = json.dumps({'host': 'gitlab', 'number': 8, 'url': f'{WEB}/-/merge_requests/8', 'head': run_branch(RUN),
                         'base': 'main', 'instance': INSTANCE, 'ci': {}})
    with engineering_table() as client:
        client.put_item(TableName=BOARD_TABLE, Item={
            'pk': {'S': writes_pk('default', RUN)}, 'sk': {'S': 'WRITE#pr-author-4#8#open_or_update_draft_pr#d'},
            'op': {'S': 'open_or_update_draft_pr'}, 'state': {'S': 'done'}, 'at': {'N': '1000'},
            'closed_at': {'N': '1000'}, 'result': {'S': result}})
        links = run_links(client, BOARD_TABLE, 'default', RUN, {'repo': {'S': PROJECT}, 'gitlab_host': {'S': INSTANCE}})
        saas = run_links(client, BOARD_TABLE, 'default', RUN, {'repo': {'S': PROJECT}})
    assert (links['pull_request']['url'], links['pull_request']['instance'], links['gitlab_host']) == (
        f'{WEB}/-/merge_requests/8', INSTANCE, INSTANCE)
    assert 'gitlab_host' not in saas


def test_the_clients_caches_never_answer_one_instance_or_scope_with_anothers() -> None:
    """(8.00.00 review, engineering-07) A connection id repeats across workspaces, and a connection may be connected
    again on another instance: a default branch, the token's own user or a member's level read for one is read again
    for the other, never answered from the first's cache."""
    from shared.engineering_scope import use_scope

    own, saas = FakeGitLab(), FakeGitLab()
    own.on('GET', P, answer(200, {'default_branch': 'main'})).on('GET', '/api/v4/user', answer(200, {'id': 7001}))
    saas.on('GET', P, answer(200, {'default_branch': 'trunk'})).on('GET', '/api/v4/user', answer(200, {'id': 8001}))
    current = {'conn': _self_managed()}
    client = GitLabHost(lambda name: current[name], clock=Clock(), transports=Instances({INSTANCE: own,
                                                                                          GITLAB_HOST: saas}))
    assert (client.default_branch('conn'), client._own_user('conn')) == ('main', 7001)
    current['conn'] = _saas()   # (the same id, connected again on gitlab.com)
    assert (client.default_branch('conn'), client._own_user('conn')) == ('trunk', 8001)
    current['conn'] = _self_managed()
    with use_scope('ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'):   # (another workspace's connection of the same id)
        client.default_branch('conn')
    assert [path for _, path in own.calls()].count(P) == 2

"""A run on a self-managed GitLab instance (8.00.00, G256): its start copies the connection's instance onto META from
the stored row alone (shared/engineering_agent_runs.py ``run_connection``), its issue and review links are on that
instance, and its agents' sessions gain the instance on the dependency step's proxy only, for the agents that run code,
for that run only (runtime/egress.py ``repository_host``); an instance shaped like a host only the agent reaches is
never on it."""
from __future__ import annotations

from typing import Any

import boto3
import pytest

from engineering.run_links import review_of
from engineering.runtime import egress, handler
from engineering.runtime.interface import AgentSpec, RuntimeRefused
from engineering.runtime.runs import RunCaps, RunStore
from engineering.runtime.test.conftest import RUN, TABLE
from engineering.runtime.test.test_engineering_runs import META
from shared import engineering_agent_runs as eng_runs

INSTANCE = 'gitlab.example.com'
PROJECT = 'example-org/payments/refund-service'
OTHER_RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0AC'


def _hosts(role: str, repository_host: str = '') -> tuple[str, ...]:
    return egress.egress_allowlist(role=role, language='python', region='us-east-1', bucket='voc-raw-test',
                                   repository_host=repository_host)


def test_an_agent_that_runs_code_reaches_its_run_s_instance_on_the_dependency_step_s_proxy_alone() -> None:
    agent, code = egress.split(_hosts('fixer', INSTANCE))
    assert (INSTANCE in code, INSTANCE in agent) == (True, False)
    assert set(_hosts('fixer', INSTANCE)) - set(_hosts('fixer')) == {INSTANCE}


@pytest.mark.parametrize('role', ['committer', 'pr-author', 'issue-understander', 'coordinator', 'final-go'])
def test_an_agent_that_runs_no_code_never_reaches_the_instance(role: str) -> None:
    assert INSTANCE not in _hosts(role, INSTANCE)


def test_a_run_on_gitlab_com_or_github_adds_no_repository_host() -> None:
    assert not {'gitlab.com', 'github.com', INSTANCE} & set(_hosts('fixer'))


@pytest.mark.parametrize('instance', [
    'bedrock-runtime.us-east-1.amazonaws.com', 'voc-raw-test.s3.us-east-1.amazonaws.com', 'ssm.us-east-1.amazonaws.com',
    'abc123def.lambda-url.us-east-1.on.aws', 'runtime.us-east-1.kiro.dev',
])
def test_an_instance_shaped_like_a_host_only_the_agent_reaches_is_refused(instance: str) -> None:
    with pytest.raises(RuntimeRefused, match='never on a session'):
        _hosts('fixer', instance)


@pytest.mark.parametrize('instance', ['https://gitlab.example.com', 'gitlab.example.com:443', '*.example.com'])
def test_an_instance_that_is_not_a_plain_dns_name_is_refused(instance: str) -> None:
    with pytest.raises(RuntimeRefused, match='plain DNS name'):
        _hosts('fixer', instance)


# --- the run's record ----------------------------------------------------------------------------------------------


def test_a_start_records_the_instance_and_its_issue_on_it(aws: Any) -> None:
    runs = RunStore(aws[1])
    runs.start(RUN, caps=RunCaps(max_tasks=5), now=0, repo=PROJECT, issue=7, host='gitlab', gitlab_host=INSTANCE)
    meta = aws[1].get_item(Key=META)['Item']
    assert (meta['gitlab_host'], meta['issue']['url'], meta['issue']['instance']) == (
        INSTANCE, f'https://{INSTANCE}/{PROJECT}/-/issues/7', INSTANCE)
    found = runs.get(RUN)
    assert found is not None
    assert found.gitlab_host == INSTANCE


def test_a_run_without_an_instance_records_none(aws: Any) -> None:
    runs = RunStore(aws[1])
    runs.start(RUN, caps=RunCaps(max_tasks=5), now=0, repo=PROJECT, issue=7, host='gitlab')
    meta = aws[1].get_item(Key=META)['Item']
    assert ('gitlab_host' in meta, meta['issue']['url'], 'instance' in meta['issue']) == (
        False, f'https://gitlab.com/{PROJECT}/-/issues/7', False)
    found = runs.get(RUN)
    assert found is not None
    assert found.gitlab_host == ''


REVIEWED = '3f786850e387550fdab836ed7e6dc881de23001b'
REVIEW = {'host': 'gitlab', 'number': 7, 'commit': REVIEWED, 'base': 'main'}


def _low_level_meta() -> dict[str, Any]:
    key = {name: {'S': value} for name, value in META.items()}
    item = boto3.client('dynamodb', region_name='us-east-1').get_item(TableName=TABLE, Key=key).get('Item')
    assert item is not None
    return dict(item)


def test_a_review_run_on_the_instance_records_its_merge_request_there(aws: Any) -> None:
    # (8.00.00: META's review on the run's own instance, read back as the broker and the board read it)
    runs = RunStore(aws[1])
    runs.start(RUN, caps=RunCaps(max_tasks=5), now=0, repo=PROJECT, host='gitlab', commit=REVIEWED, review=REVIEW,
               gitlab_host=INSTANCE)
    url = f'https://{INSTANCE}/{PROJECT}/-/merge_requests/7'
    assert aws[1].get_item(Key=META)['Item']['review'] == {**REVIEW, 'url': url, 'instance': INSTANCE}
    found = review_of(_low_level_meta())
    assert found is not None
    assert (found.number, found.url, found.instance) == (7, url, INSTANCE)


def test_a_review_run_on_gitlab_com_records_it_there_whatever_the_review_names(aws: Any) -> None:
    # (a restart copies META's review: its address is rebuilt on the run's own instance, never the copy's)
    runs = RunStore(aws[1])
    copied = {**REVIEW, 'instance': INSTANCE, 'url': f'https://{INSTANCE}/{PROJECT}/-/merge_requests/7'}
    runs.start(RUN, caps=RunCaps(max_tasks=5), now=0, repo=PROJECT, host='gitlab', commit=REVIEWED, review=copied)
    url = f'https://gitlab.com/{PROJECT}/-/merge_requests/7'
    assert aws[1].get_item(Key=META)['Item']['review'] == {**REVIEW, 'url': url}
    found = review_of(_low_level_meta())
    assert found is not None
    assert (found.url, found.instance) == (url, '')


@pytest.mark.parametrize('instance', ['gitlab.com', '10.0.0.5', 'https://gitlab.example.com', 'GitLab.Example.com'])
def test_a_start_naming_an_instance_off_its_stored_form_is_refused_before_anything_is_written(
        aws: Any, instance: str) -> None:
    runs = RunStore(aws[1])
    with pytest.raises(RuntimeRefused, match='self-managed GitLab instance'):
        runs.start(RUN, caps=RunCaps(max_tasks=5), now=0, repo=PROJECT, gitlab_host=instance)
    assert runs.get(RUN) is None


def test_the_start_takes_the_instance_from_the_stored_connection_alone() -> None:
    gitlab = {'host': 'gitlab', 'repository': PROJECT, 'default_branch': 'main', 'gitlab_host': INSTANCE}
    assert eng_runs.run_connection(gitlab, 7, pushes=True) == {
        'repo': PROJECT, 'default_branch': 'main', 'gitlab_host': INSTANCE, 'issue': 7, 'host': 'gitlab'}
    saas = {key: value for key, value in gitlab.items() if key != 'gitlab_host'}
    assert 'gitlab_host' not in eng_runs.run_connection(saas, None, pushes=True)
    github = {**gitlab, 'host': 'github', 'repository': 'example-org/shop'}
    assert 'gitlab_host' not in eng_runs.run_connection(github, None, pushes=True)


# --- the launch: the run's own instance, on that run's sessions only -------------------------------------------------


def test_a_launch_hands_the_run_s_instance_to_its_sessions_and_no_other_run_s(wired: Any,
                                                                            monkeypatch: pytest.MonkeyPatch) -> None:
    assert wired is not None
    handler.lambda_handler({'action': 'start_run', 'run_id': OTHER_RUN, 'max_tasks': 50, 'goal': 'fix the refund',
                            'repo': PROJECT, 'flow': 'bug-hunt', 'gitlab_host': INSTANCE}, None)
    supervisor = handler._supervisor()
    specs: list[AgentSpec] = []
    started = supervisor.runtime.run
    monkeypatch.setattr(supervisor.runtime, 'run', lambda spec: specs.append(spec) or started(spec))
    for run_id in (OTHER_RUN, RUN):
        handler.lambda_handler({'action': 'launch', 'run_id': run_id, 'agent_id': 'fixer-1', 'role': 'fixer',
                                'task_id': 'task-1', 'language': 'python', 'connection': 'conn-1',
                                'commit': 'a' * 40, 'paths': ['src'],
                                # (a launch's own word for the instance is never read: only the run's record)
                                'gitlab_host': 'gitlab.attacker.example'}, None)
    on_instance, elsewhere = specs
    agent, code = egress.split(on_instance.egress)
    assert (INSTANCE in code, INSTANCE in agent, INSTANCE in elsewhere.egress) == (True, False, False)
    assert not any('attacker' in host for spec in specs for host in spec.egress)

"""``scripts/workspaces/migrate_default.py``: 3h-M1's dry run, M1a and M1b-1 (docs/multi-workspace.md, "The
migration into `default`"). It changes nothing; it reports each precondition it checks, refuses on each it cannot check yet, and is
ready only when every one passed.

The decision over injected readers (no AWS), and the readers against moto (DynamoDB) or stubs (CloudFormation, SQS,
Lambda). The script is loaded by path.
"""
from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.project_keys import project_pk, project_type_pk
from shared.project_scope import SWITCH_KEY
from shared.retention_defaults import RETENTION_DEFAULTS_KEY
from shared.test.moto_tables import (
    create_pk_sk_table,
    create_projects_table_with_type_index,
    mark_review_registries_backfilled,
)
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_default.py'
NOW = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
VERSION = '7.279.0'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
DENIED = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'GetItem')


@pytest.fixture(scope='module')
def script():
    path = list(sys.path)
    loaded = {name for name in ('switch_projects', 'backfill_review_registries', 'projects_handler')
              if name in sys.modules}
    module = load_module_from_path('migrate_default', _SCRIPT)
    try:
        yield module
    finally:  # leave the module table and the path as they were before this file
        for name in ('migrate_default', 'switch_projects', 'backfill_review_registries', 'projects_handler'):
            if name not in loaded:
                sys.modules.pop(name, None)
        sys.path[:] = path


ACCOUNT_REGION = '111122223333-eu-west-1'


def _queue(base: str, prefix: str = '') -> str:
    """A queue's name as lib/utils/naming.ts ``uniqueName`` builds it."""
    return f'{prefix}-{base}-{ACCOUNT_REGION}' if prefix else f'{base}-{ACCOUNT_REGION}'


def _shown(base: str, prefix: str = '') -> str:
    """That name as the report shows it: the account replaced."""
    return _queue(base, prefix).replace('111122223333', '<account>')


def _readers(script, **override: Any):
    """Readers on which every check this part makes passes."""
    answers: dict[str, Any] = {
        's0_outcome': lambda: {'status': 'passed', 'reason': None},
        's0_gap': lambda: None,
        'deployed_versions': lambda: {'voc-a': VERSION, 'voc-b': VERSION, 'voc-c': None},
        'slug_holder': lambda _slug: None,
        'claims': lambda _page, _pages: (0, []),
        'retention_state': lambda: 'stripped',
        'queue_depths': lambda: {**{_queue(name): 0 for name in script.FAILURE_QUEUES}, _queue('voc-processing'): 0},
        'family_rows': lambda _pages: [script.families.Row('voc-projects', 'PROJECT_IDS', 'REGISTRY')],
    }
    answers.update(override)
    return script.Readers(**answers)


def _run(script, readers, not_yet: list[str] | None = None, *, clean: bool = True, prefix: str = '') -> dict[str, Any]:
    return script.run_dry_run(readers, version=VERSION, clean=clean, not_yet=not_yet or [], now=lambda: NOW,
                              prefix=prefix)


def _check(report: Mapping[str, Any], name: str) -> dict[str, Any]:
    return next(check for check in report['checks'] if check['name'] == name)


# ── The decision ─────────────────────────────────────────────────────────────

def test_it_is_ready_only_when_every_check_passed_and_none_is_left_unbuilt(script, monkeypatch):
    monkeypatch.setattr(script, 'DECLARED', ())
    monkeypatch.setattr(script, 'NOT_BUILT', ())
    report = _run(script, _readers(script))
    assert (report['status'], script.exit_code(report)) == ('ready', 0)
    assert [check['name'] for check in report['checks']] == [
        'release', 's0_switch_check', 'not_yet_empty', 'default_slug', 'no_project_claims', 'queues_empty',
        'retention_home_stripped', 'families_placed', 'families_have_workspace_forms']


def test_today_it_refuses_on_every_precondition_it_cannot_check_yet_each_named(script):
    report = _run(script, _readers(script))
    assert (report['status'], script.exit_code(report)) == ('refused', 1)
    failed = [check['name'] for check in report['checks'] if not check['passed']]
    assert failed == [name for _number, name, _why in script.DECLARED] + [name for _n, name in script.NOT_BUILT]
    assert {check['precondition'] for check in report['checks'] if check['name'] in
            {name for _n, name, _w in script.DECLARED}} == {2, 3, 7, 8}


@pytest.mark.parametrize(('override', 'name', 'detail'), [
    ({'s0_outcome': lambda: {'status': 'refused', 'reason': 'not_backfilled'}}, 's0_switch_check',
     'refused (not_backfilled)'),
    ({'slug_holder': lambda _slug: WS}, 'default_slug', f"the workspace {WS} holds the slug 'default'"),
    ({'claims': lambda _page, _pages: (2, ['proj_1', 'proj_2'])}, 'no_project_claims', '2 claims, the first: proj_1'),
    ({'queue_depths': lambda: {_queue('voc-processing-dlq'): 3, _queue('voc-aggregator-stream-failures'): 0,
                               _queue('voc-memory-extract-dlq'): 0, _queue('voc-briefing-dlq'): 0,
                               _queue('voc-api-async-failures'): 0}},
     'queues_empty', f"{_shown('voc-processing-dlq')}: 3 (a failure queue)"),
    ({'retention_state': lambda: 'written'}, 'retention_home_stripped', "state 'written'"),
    ({'retention_state': lambda: None}, 'retention_home_stripped', 'the platform row is absent'),
], ids=['s0', 'slug', 'claims', 'queues', 'retention-written', 'retention-absent'])
def test_each_failed_precondition_is_named_with_what_it_found(script, monkeypatch, override, name, detail):
    monkeypatch.setattr(script, 'DECLARED', ())
    monkeypatch.setattr(script, 'NOT_BUILT', ())
    report = _run(script, _readers(script, **override))
    assert report['status'] == 'refused'
    assert [check['name'] for check in report['checks'] if not check['passed']] == [name]
    assert detail in _check(report, name)['detail']


def test_not_yet_with_entries_refuses_and_names_each_route(script, monkeypatch):
    monkeypatch.setattr(script, 'DECLARED', ())
    monkeypatch.setattr(script, 'NOT_BUILT', ())
    report = _run(script, _readers(script), not_yet=['POST /projects/{id}/personas'])
    assert (report['status'], _check(report, 'not_yet_empty')['detail']) == (
        'refused', '1 routes not threaded: POST /projects/{id}/personas')


@pytest.mark.parametrize(('deployed', 'clean'), [
    ({'voc-a': VERSION, 'voc-b': '7.278.0'}, True), ({'voc-a': None}, True), ({'voc-a': VERSION}, False),
], ids=['an-older-function', 'no-version-at-all', 'a-dirty-checkout'])
def test_a_checkout_that_is_not_the_release_is_refused_and_its_code_checks_not_judged(script, deployed, clean):
    report = _run(script, _readers(script, deployed_versions=lambda: deployed), not_yet=['GET /x'], clean=clean)
    assert report['status'] == 'refused'
    assert not _check(report, 'release')['passed']
    # The code checks keep their rows, not judged; the data checks still run (the slug's guard row is read).
    assert _check(report, 'not_yet_empty') == {'precondition': 3, 'name': 'not_yet_empty', 'passed': False,
                                              'detail': 'not judged: the checkout is not the release'}
    assert _check(report, 'default_slug')['detail'] == 'free; reserved not judged: the checkout is not the release'
    assert _check(report, 'retention_home_stripped')['passed']


@pytest.mark.parametrize(('gap', 'passed'), [(None, True), ('incomplete', False)])
def test_a_deployment_that_switched_already_has_its_gap_check_walked_again(script, monkeypatch, gap, passed):
    monkeypatch.setattr(script, 'DECLARED', ())
    monkeypatch.setattr(script, 'NOT_BUILT', ())
    walked: list[bool] = []

    def walk():
        walked.append(True)
        return gap

    report = _run(script, _readers(script, s0_outcome=lambda: {'status': 'already_switched'}, s0_gap=walk))
    assert (walked, _check(report, 's0_switch_check')['passed'], report['status']) == (
        [True], passed, 'ready' if passed else 'refused')


def test_the_release_check_counts_the_functions_carrying_no_version(script):
    report = _run(script, _readers(script))
    assert _check(report, 'release')['detail'] == f'2 of 3 functions carry APP_VERSION, all {VERSION}'


def test_an_aws_error_is_the_error_status_with_its_code_and_nothing_else(script):
    def denied(_slug):
        raise DENIED

    report = _run(script, _readers(script, slug_holder=denied))
    assert (report['status'], report['error_code'], report['checks'], script.exit_code(report)) == (
        'error', 'AccessDeniedException', [], 2)


def test_an_aws_error_s0_caught_is_the_error_status_too_never_a_refusal(script):
    report = _run(script, _readers(script, s0_outcome=lambda: {'status': 'error', 'error_code': 'ThrottlingException'}))
    assert (report['status'], report['error_code'], script.exit_code(report)) == ('error', 'ThrottlingException', 2)


def test_a_bound_reached_refuses_that_check_and_keeps_every_other(script):
    def too_many(_page, _pages):
        raise script.PageCapReached('more than 3 pages of voc-projects: raise --max-pages')

    report = _run(script, _readers(script, claims=too_many))
    assert report['status'] == 'refused'
    assert _check(report, 'no_project_claims') == {
        'precondition': 5, 'name': 'no_project_claims', 'passed': False,
        'detail': 'not counted: more than 3 pages of voc-projects: raise --max-pages'}
    assert len(report['checks']) == 9 + len(script.DECLARED) + len(script.NOT_BUILT)


def test_a_failure_queue_not_found_refuses_even_with_every_queue_empty(script, monkeypatch):
    monkeypatch.setattr(script, 'DECLARED', ())
    monkeypatch.setattr(script, 'NOT_BUILT', ())
    others = {_queue(name): 0 for name in script.FAILURE_QUEUES[1:]}
    for found in ({}, others,
                  {**others, 'voc-processing-dlq': 0},  # the bare base: not a deployed queue's name
                  {**others, f'voc-processing-dlq-old-{ACCOUNT_REGION}': 0},  # a name that only starts the same
                  {**others, _queue('voc-processing-dlq', 'other'): 0}):  # another deployment's
        report = _run(script, _readers(script, queue_depths=lambda found=found: found))
        assert report['status'] == 'refused'
        assert 'voc-processing-dlq' in _check(report, 'queues_empty')['detail']
    prefixed = {_queue(name, 'b'): 0 for name in script.FAILURE_QUEUES}
    assert _check(_run(script, _readers(script, queue_depths=lambda: prefixed), prefix='b'), 'queues_empty')['passed']


def test_a_queue_count_sqs_did_not_answer_refuses_never_reads_as_empty(script):
    depths = {**{_queue(name): 0 for name in script.FAILURE_QUEUES}, _queue('voc-processing'): None}
    assert _check(_run(script, _readers(script, queue_depths=lambda: depths)), 'queues_empty') == {
        'precondition': 6, 'name': 'queues_empty', 'passed': False,
        'detail': f"counts SQS did not answer: {_shown('voc-processing')}"}


def test_a_busy_queue_is_named_as_work_in_flight_or_a_failure_queue(script):
    depths = {**{_queue(name, 'b'): 0 for name in script.FAILURE_QUEUES}, _queue('voc-processing-dlq', 'b'): 2,
              _queue('voc-processing', 'b'): 5}
    detail = _check(_run(script, _readers(script, queue_depths=lambda: depths), prefix='b'), 'queues_empty')['detail']
    assert f"{_shown('voc-processing', 'b')}: 5 (work in flight)" in detail
    assert f"{_shown('voc-processing-dlq', 'b')}: 2 (a failure queue)" in detail
    assert '111122223333' not in detail  # the report never holds the account


def test_the_failure_queues_are_the_alarmed_ones_every_deployment_has(script):
    """lib/stacks/dlq-alarms.ts and the two workers whose base names it imports declare each required name."""
    stacks = repo_root() / 'lib' / 'stacks'
    declared = ''.join((stacks / name).read_text('utf-8')
                       for name in ('dlq-alarms.ts', 'memory-workers.ts', 'briefing-worker.ts'))
    assert [name for name in script.FAILURE_QUEUES if f"'{name}'" not in declared] == []


def test_a_slug_not_reserved_in_the_release_refuses(script, monkeypatch):
    monkeypatch.setattr(script, 'RESERVED_WORKSPACE_SLUGS', frozenset({'admin'}))
    assert _check(_run(script, _readers(script)), 'default_slug')['detail'] == "'default' is not reserved in this release"


def test_the_summary_names_each_check_that_did_not_pass(script):
    report = _run(script, _readers(script, slug_holder=lambda _slug: WS))
    text = script.summary(report)
    assert text.splitlines()[0].startswith('refused: ')
    assert f"default_slug (precondition 4): the workspace {WS} holds the slug 'default'" in text
    assert 'migration_lock (precondition 7)' in text


# ── The code checks ──────────────────────────────────────────────────────────

def test_not_yet_is_the_handlers_own_map_as_this_checkout_builds_it(script):
    not_yet = script.handler_not_yet()
    assert not_yet is sys.modules['projects_handler'].NOT_YET
    entries = script.not_yet_entries(not_yet)
    assert entries == sorted(' '.join(key) for key in not_yet)
    # Today some 3h slices' routes are still on the deployment's branch (api/test/test_project_routes_workspace.py
    # pins which, and the flip's xfail the map empty): the check refuses on them.
    assert entries
    assert all(str(slice_id).startswith('3h-') for slice_id in not_yet.values())


def test_not_yet_entries_are_each_method_and_path(script):
    assert script.not_yet_entries({('POST', '/a'): '3h-S10', ('GET', '/b'): '3h-S11'}) == ['GET /b', 'POST /a']


def test_a_handler_without_a_not_yet_map_is_an_error_never_a_pass(script, monkeypatch):
    script.handler_not_yet()
    monkeypatch.delattr(sys.modules['projects_handler'], 'NOT_YET')
    with pytest.raises(script.SetupError, match='no NOT_YET map'):
        script.handler_not_yet()


def test_the_handler_imports_in_an_operators_shell_with_no_environment_set():
    """Outside the tests' environment (lambda/conftest.py sets the tables, a region, fake credentials): an operator's
    shell has none of it, and the import must still read NOT_YET."""
    code = ("import sys; sys.path.insert(0, 'scripts/workspaces'); import migrate_default; "
            "print(len(migrate_default.handler_not_yet()))")
    done = subprocess.run([sys.executable, '-I', '-c', code], cwd=repo_root(), env={'PATH': '/usr/bin:/bin'},  # noqa: S603  fixed arguments, this interpreter
                          capture_output=True, text=True, timeout=120, check=False)
    assert done.returncode == 0, done.stderr[-500:]
    assert int(done.stdout.strip().splitlines()[-1]) > 0


def test_the_checkout_version_is_its_package_json(script, tmp_path):
    (tmp_path / 'package.json').write_text('{"name": "voc-datalake", "version": "7.279.0"}', 'utf-8')
    assert script.checkout_version(tmp_path / 'package.json') == '7.279.0'
    assert script.checkout_version() == script.checkout_version(script.PACKAGE_JSON)


def test_each_declared_blocker_is_still_unbuilt(script, monkeypatch):
    """Each declared blocker stays declared only while what shows it unbuilt holds: the slice that builds it makes
    its line here fail, and removes the entry with it."""
    from jobs.retention import exports
    from shared import project_request_scope
    from shared.ws_repo import WorkspaceScope

    assert {name for _number, name, _why in script.DECLARED} == {
        'family_forms', 's12a', 'migration_lock', 'erasure_migrating'}
    # 2: a family without its workspace form: Radar's reviews are written for the deployment only until R1 (its
    # write path takes no workspace), and the engineering agents and flows are the deployment's until 3g3-c (S1c's
    # readers are guarded since 7.305.00: test_s1cc_readers_guarded.py).
    import inspect

    from shared import radar_store
    assert 'workspace' not in inspect.signature(radar_store.store_item).parameters
    assert project_request_scope.RESOLVE is False  # 3: S12a turns the projects' seam on
    assert not (repo_root() / 'lambda' / 'shared' / 'migration_lock.py').exists()  # 7
    # 8: the erasure's exports step (jobs/retention/exports.py, the design's named one) reads a 'migrating'
    # workspace as not active.
    table = MagicMock()
    table.get_item.return_value = {'Item': {'status': 'migrating'}}
    monkeypatch.setattr(exports, 'get_workspaces_table', lambda: table)
    assert exports._workspace_active(WorkspaceScope(WS)) is False


# ── The AWS readers ──────────────────────────────────────────────────────────

@pytest.fixture
def tables():
    with mock_aws():
        yield {name: create_pk_sk_table(f'voc-{name}') for name in ('projects', 'workspaces', 'aggregates')}


def test_the_slug_holder_is_the_guard_rows_workspace(script, tables):
    workspaces = tables['workspaces']
    assert script.slug_holder(workspaces, 'default') is None
    workspaces.put_item(Item={'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': WS})
    assert script.slug_holder(workspaces, 'default') == WS


def test_the_claims_are_counted_over_every_page_and_only_claims(script, tables):
    projects = tables['projects']
    for index in range(5):
        projects.put_item(Item={'pk': f'PROJECT_ID#proj_{index}', 'sk': 'CLAIM', 'workspace_id': WS})
        projects.put_item(Item={'pk': f'PROJECT#proj_{index}', 'sk': 'META'})
    found, first = script.project_claims(projects, 2, 100)
    assert (found, sorted(first)) == (5, [f'proj_{index}' for index in range(5)])


def test_the_claims_past_their_page_cap_raise_rather_than_count_part(script, tables):
    for index in range(5):
        tables['projects'].put_item(Item={'pk': f'PROJECT#proj_{index}', 'sk': 'META'})
    with pytest.raises(script.PageCapReached, match='more than 2 pages'):
        script.project_claims(tables['projects'], 1, 2)


def test_the_retention_state_is_the_platform_rows(script, tables):
    aggregates = tables['aggregates']
    assert script.retention_state(aggregates) is None
    aggregates.put_item(Item={**RETENTION_DEFAULTS_KEY, 'state': 'stripped', 'windows': []})
    assert script.retention_state(aggregates) == 'stripped'


RESOURCES = [
    {'ResourceType': 'AWS::DynamoDB::Table', 'LogicalResourceId': 'ProjectsTable0A1B2C3D', 'PhysicalResourceId': 'p'},
    {'ResourceType': 'AWS::DynamoDB::Table', 'LogicalResourceId': 'WorkspacesTable9F8E7D6C', 'PhysicalResourceId': 'w'},
    {'ResourceType': 'AWS::DynamoDB::Table', 'LogicalResourceId': 'AggregatesTable11223344', 'PhysicalResourceId': 'a'},
    {'ResourceType': 'AWS::SQS::Queue', 'LogicalResourceId': 'Dlq', 'PhysicalResourceId': 'https://sqs/1/voc-processing-dlq'},
    {'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'Fn', 'PhysicalResourceId': 'voc-fn'},
]


def test_the_tables_are_found_by_their_logical_ids(script):
    assert script.table_names(RESOURCES) == {'projects': 'p', 'workspaces': 'w', 'aggregates': 'a'}
    with pytest.raises(script.SetupError, match='no WorkspacesTable'):
        script.table_names([RESOURCES[0], RESOURCES[2]])


def test_a_queues_depth_counts_visible_in_flight_and_delayed_messages(script):
    sqs = MagicMock()
    sqs.get_queue_attributes.return_value = {'Attributes': {
        'ApproximateNumberOfMessages': '2', 'ApproximateNumberOfMessagesNotVisible': '1',
        'ApproximateNumberOfMessagesDelayed': '4'}}
    assert script.queue_depths(sqs, RESOURCES) == {'voc-processing-dlq': 7}
    sqs.get_queue_attributes.assert_called_once_with(QueueUrl='https://sqs/1/voc-processing-dlq',
                                                     AttributeNames=list(script.QUEUE_COUNTS))
    sqs.get_queue_attributes.return_value = {'Attributes': {'ApproximateNumberOfMessages': '0'}}
    assert script.queue_depths(sqs, RESOURCES) == {'voc-processing-dlq': None}  # two counts left out: unread


def test_the_clean_checkout_check_reads_git_and_counts_an_untracked_file_as_dirty(script):
    asked: list[list[str]] = []

    def git(args, **_options):
        asked.append(args)
        out = {'rev-parse': 'abc123\n', 'status': '?? migrate-default-m1-x.json\n'}[args[1]]
        return MagicMock(stdout=out)

    assert script.checkout_commit(git) == ('abc123', False)
    assert asked == [['git', 'rev-parse', 'HEAD'], ['git', 'status', '--porcelain']]
    assert script.checkout_commit(lambda args, **_o: MagicMock(stdout='' if args[1] == 'status' else 'abc\n')) == (
        'abc', True)


def test_each_function_reports_the_app_version_it_carries(script):
    client = MagicMock()
    client.get_function_configuration.return_value = {'Environment': {'Variables': {'APP_VERSION': VERSION}}}
    assert script.deployed_versions(client, RESOURCES) == {'voc-fn': VERSION}
    client.get_function_configuration.return_value = {}
    assert script.deployed_versions(client, RESOURCES) == {'voc-fn': None}


def test_a_prefixed_deployment_names_its_stacks_as_the_deploy_does(script):
    assert script.stack_name('b', 'VocCoreStack') == 'b-VocCoreStack'
    assert script.stack_name('', 'VocCoreStack') == 'VocCoreStack'


def test_s0s_gap_check_alone_walks_the_registry_and_writes_nothing(script):
    with mock_aws():
        projects = mark_review_registries_backfilled(create_projects_table_with_type_index('projects'))
        before = projects.scan()['Items']
        assert script.s0.gap_check(projects) is None  # every live project (none) is listed
        assert projects.scan()['Items'] == before
        # A live project on gsi1-by-type that PROJECT_IDS does not list (an older writer's): the walk refuses on it.
        projects.put_item(Item={'pk': project_pk('proj_unlisted_0001', workspace=None), 'sk': 'META',
                                'project_id': 'proj_unlisted_0001', 'created_at': '2026-11-01T00:00:00+00:00',
                                'gsi1pk': project_type_pk(workspace=None), 'gsi1sk': '2026-11-01T00:00:00+00:00'})
        before = projects.scan()['Items']
        assert script.s0.gap_check(projects) == 'incomplete'
        assert projects.scan()['Items'] == before


# ── main, end to end with a fake session over moto tables ────────────────────

class _Session:
    """boto3's Session as main uses it for the deployment prefixed ``b``: moto's DynamoDB, stubs for the rest (every
    call recorded), each queue named as lib/utils/naming.ts ``uniqueName`` names it."""

    region_name = 'eu-west-1'

    def __init__(self, script: Any, dynamodb: Any):
        self._dynamodb = dynamodb
        self.calls: list[tuple[str, str]] = []
        cloudformation = MagicMock()
        cloudformation.get_paginator.return_value.paginate.side_effect = self._pages
        sqs = MagicMock()
        sqs.get_queue_attributes.return_value = {'Attributes': dict.fromkeys(script.QUEUE_COUNTS, '0')}
        lambda_client = MagicMock()
        lambda_client.get_function_configuration.return_value = {
            'Environment': {'Variables': {'APP_VERSION': script.checkout_version()}}}
        sts = MagicMock()
        sts.get_caller_identity.return_value = {'Arn': 'arn:aws:iam::111122223333:role/Operator'}
        self._clients = {'cloudformation': cloudformation, 'sqs': sqs, 'lambda': lambda_client, 'sts': sts}
        self._queues = [_queue(name, 'b') for name in script.FAILURE_QUEUES]
        self._tables = script.FAMILY_TABLE_LOGICAL_IDS  # the script's own map: a new table is wired once

    def _pages(self, StackName: str):  # boto3's own keyword
        self.calls.append(('list_stack_resources', StackName))
        if StackName.endswith('VocCoreStack'):  # every family table, each named as its base (moto's tables below)
            return [{'StackResourceSummaries': [
                {'ResourceType': 'AWS::DynamoDB::Table', 'LogicalResourceId': f'{logical}A1B2', 'PhysicalResourceId': base}
                for base, logical in self._tables.items()]}]
        return [{'StackResourceSummaries': [
            {'ResourceType': 'AWS::SQS::Queue',
             'PhysicalResourceId': f'https://sqs.eu-west-1.amazonaws.com/111122223333/{name}'} for name in self._queues
        ] + [{'ResourceType': 'AWS::Lambda::Function', 'PhysicalResourceId': 'b-voc-fn'}]}]

    def client(self, name: str) -> Any:
        return self._clients[name]

    def resource(self, name: str) -> Any:
        assert name == 'dynamodb'
        return self._dynamodb


#: The only methods of the other clients the dry run may call: reads.
READ_CALLS = {'get_paginator', 'get_queue_attributes', 'get_function_configuration', 'get_caller_identity'}
#: The DynamoDB operations that write: the guard refuses each, so a write anywhere fails the test.
_WRITES = frozenset({'PutItem', 'UpdateItem', 'DeleteItem', 'BatchWriteItem', 'TransactWriteItems'})


@pytest.fixture
def deployment(script, monkeypatch):
    """A deployment prefixed ``b``: S0's backfilled projects table, the workspaces and aggregates tables (each holding
    the one row its reader looks for), and a session whose DynamoDB refuses any write."""
    import boto3

    with mock_aws():
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        projects = mark_review_registries_backfilled(create_projects_table_with_type_index('voc-projects'))
        projects.put_item(Item={'pk': 'PROJECT_ID#proj_1', 'sk': 'CLAIM', 'workspace_id': WS})
        create_pk_sk_table('voc-workspaces').put_item(Item={'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': WS})
        create_pk_sk_table('voc-aggregates').put_item(Item={**RETENTION_DEFAULTS_KEY, 'state': 'stripped',
                                                            'windows': []})
        for base in script.FAMILY_TABLE_LOGICAL_IDS:  # the other family tables, empty
            if base not in ('voc-projects', 'voc-workspaces', 'voc-aggregates'):
                create_pk_sk_table(base)

        def refuse(model, **_kwargs):
            if model.name in _WRITES:
                raise AssertionError(f'the dry run wrote: {model.name}')

        dynamodb.meta.client.meta.events.register('before-call.dynamodb', refuse)
        session = _Session(script, dynamodb)
        monkeypatch.setattr(boto3.session, 'Session', lambda **_options: session)
        monkeypatch.setattr(script, 'checkout_commit', lambda: ('abc123', True))
        monkeypatch.setattr(script, 'handler_not_yet', dict)
        yield session


def test_main_runs_s0s_real_dry_run_wires_each_reader_to_its_table_and_writes_nothing(
        script, deployment, monkeypatch, tmp_path):
    writers_of: list[str] = []
    monkeypatch.setattr(script.s0.backfill, 'link_writers',
                        lambda _cfn, _lambda, stack: writers_of.append(stack) or [])
    report_path = tmp_path / 'm1.json'
    # S0's own run_check, apply=False, over its backfilled table; any DynamoDB write would raise in the guard.
    assert script.main(['--prefix', 'b', '--report', str(report_path)]) == 1
    assert set(writers_of) == {'b-VocApiStack'}
    assert {stack for _call, stack in deployment.calls} == {
        'b-VocCoreStack', 'b-VocIngestionStack', 'b-VocProcessingStack', 'b-VocApiStack'}
    called = {call[0].split('.')[0] for client in deployment._clients.values() for call in client.method_calls}
    assert called <= READ_CALLS
    report = json.loads(report_path.read_text('utf-8'))
    assert (report['status'], report['commit'], report['region'], report['stacks']) == (
        'refused', 'abc123', 'eu-west-1', ['b-VocCoreStack', 'b-VocIngestionStack', 'b-VocProcessingStack',
                                           'b-VocApiStack'])
    # Each check answers from its own table: a reader wired to another table would answer otherwise.
    assert [_check(report, name)['passed'] for name in
            ('release', 'default_slug', 'no_project_claims', 'queues_empty', 'retention_home_stripped')] == [
        True, False, False, True, True]
    assert WS in _check(report, 'default_slug')['detail']
    assert 'proj_1' in _check(report, 'no_project_claims')['detail']
    assert _check(report, 's0_switch_check')['detail'].startswith('refused')  # S0's writers: none deployed here
    # The families, read from every table: each seeded row placed (the claim and the slug guard are control rows,
    # the retention row the platform's, the backfill's registry rows the review links').
    assert _check(report, 'families_placed') == {'precondition': 0, 'name': 'families_placed', 'passed': True,
                                                'detail': 'every row placed'}
    assert report['families']['control']['tables'] == {'voc-projects': 1, 'voc-workspaces': 1}
    assert report['families']['platform']['tables'] == {'voc-aggregates': 1}


def test_main_reaches_s0s_write_path_as_a_dry_run_and_s0_passes_without_writing(script, deployment, monkeypatch,
                                                                               tmp_path):
    """S0's writers ready, so S0's check runs to its end: with ``apply=True`` it would write its switch row there, the
    write guard would raise and the run would exit 2. A dry run passes it and writes nothing."""
    drained = datetime.now(UTC) - timedelta(hours=2)
    writers = [{'name': f'{base}-1-r', 'base': base, 'version': version, 'status': 'Successful', 'timeout': 900,
                'last_modified': drained}
               for base, version in (('voc-projects-api', '7.99.0'), ('voc-projects-assist', '7.98.0'))]
    monkeypatch.setattr(script.s0.backfill, 'link_writers', lambda _cfn, _lambda, _stack: writers)
    report_path = tmp_path / 'm1.json'
    assert script.main(['--prefix', 'b', '--report', str(report_path)]) == 1
    report = json.loads(report_path.read_text('utf-8'))
    assert _check(report, 's0_switch_check') == {'precondition': 1, 'name': 's0_switch_check', 'passed': True,
                                                'detail': 'passed'}
    assert deployment.resource('dynamodb').Table('voc-projects').get_item(Key=dict(SWITCH_KEY)).get('Item') is None


def test_the_write_guard_refuses_any_dynamodb_write_through_the_session(deployment):
    with pytest.raises(AssertionError, match='the dry run wrote: PutItem'):
        deployment.resource('dynamodb').Table('voc-workspaces').put_item(Item={'pk': 'x', 'sk': 'y'})


@pytest.mark.usefixtures('deployment')
def test_main_walks_s0s_gap_check_again_on_a_deployment_that_switched_already(script, monkeypatch, tmp_path):
    monkeypatch.setattr(script.s0, 'run_check', lambda _table, **_kwargs: {'status': 'already_switched'})
    report_path = tmp_path / 'm1.json'
    assert script.main(['--prefix', 'b', '--report', str(report_path)]) == 1
    s0_row = _check(json.loads(report_path.read_text('utf-8')), 's0_switch_check')
    assert (s0_row['passed'], s0_row['detail']) == (
        True, 'switched earlier; its gap check walked again: every live project listed')


def test_the_default_report_is_outside_the_checkout(script, tmp_path):
    path = script.report_path({'checked_at': '2026-12-04T09:00:00+00:00'}, None, tmp_path)
    assert path == tmp_path / 'migrate-default-m1-2026-12-04T090000+0000.json'
    assert script.report_path({'checked_at': 'x'}, None).parent == script.REPORTS_DIR
    assert script.DATALAKE.resolve() not in script.REPORTS_DIR.resolve().parents
    given = str(tmp_path / 'given.json')
    assert script.report_path({'checked_at': 'x'}, given) == Path(given)


@pytest.mark.parametrize(('error', 'code'), [
    (FileNotFoundError('/home/someone/.config/x'), 'FileNotFoundError'),
    ('setup', "the stack b-VocCoreStack cannot be read (ValidationError): check --prefix and the credentials"),
], ids=['an-unexpected-error-by-its-type-only', 'a-setup-error-by-its-own-words'])
def test_main_leaves_a_report_on_a_setup_it_cannot_read_and_exits_2(script, monkeypatch, tmp_path, error, code):
    import boto3

    if error == 'setup':
        cloudformation = MagicMock()
        cloudformation.get_paginator.return_value.paginate.side_effect = ClientError(
            {'Error': {'Code': 'ValidationError', 'Message': 'Stack does not exist'}}, 'ListStackResources')
        session = MagicMock(region_name='eu-west-1')
        session.client.return_value = cloudformation
        monkeypatch.setattr(boto3.session, 'Session', lambda **_options: session)
        monkeypatch.setattr(script, 'checkout_commit', lambda: ('abc123', True))
        monkeypatch.setattr(script, 'handler_not_yet', dict)
    else:
        def fail():
            raise error

        monkeypatch.setattr(script, 'checkout_commit', fail)
    report_path = tmp_path / 'm1.json'
    assert script.main(['--prefix', 'b', '--report', str(report_path)]) == 2
    report = json.loads(report_path.read_text('utf-8'))
    assert (report['status'], report['error_code']) == ('error', code)


# ── M1b-1: the families, by key ──────────────────────────────────────────────

def _rows(script, *rows: tuple[Any, ...]) -> list[Any]:
    """Rows as the Scan yields them, from ``(table, pk[, sk[, owners]])``."""
    return [script.families.Row(*row) for row in rows]


@pytest.mark.parametrize(('table', 'pk', 'family', 'kind'), [
    ('voc-feedback', 'SOURCE#app_store#123', 'feedback', 'moves'),
    ('voc-aggregates', 'SETTINGS#brand', 'settings', 'moves'),
    ('voc-aggregates', 'SETTINGS#model', 'deployment_settings', 'kept'),
    ('voc-aggregates', 'METRIC#daily_total', 'counters', 'rebuilt'),
    ('voc-aggregates', 'IMPORT_RUN', 'import_runs', 'moves'),
    ('voc-aggregates', 'FEEDBACK_FORM_TEST', 'feedback_forms', 'moves'),
    ('voc-aggregates', 'LOGS#processing#app_store', 'logs', 'ttl'),
    ('voc-aggregates', 'JOB#erasure', 'jobs_records', 'kept'),
    ('voc-aggregates', 'VOTING_SESSION', 'voting_sessions', 'blocker'),
    ('voc-projects', 'PROJECT#proj_1', 'projects', 'moves'),
    ('voc-projects', 'PROJECT#company_personas', 'company_personas', 'blocker'),  # the longer form wins
    ('voc-projects', 'DOCSHARE#share_1', 'docshares', 'moves'),
    ('voc-watermarks', 'app_store#123_last_run', 'watermarks', 'moves'),  # the table's fallback
    ('voc-watermarks', 'email_intake#thread#x', 'email_intake', 'blocker'),
    ('voc-engineering', 'WS#default#RUN#r1', 'engineering_agents', 'blocker'),  # never a workspace's row
    ('voc-idempotency', 'any-claim', 'idempotency_claims', 'ttl'),
])
def test_each_deployment_form_is_its_family(script, table, pk, family, kind):
    form = script.families.classify(table, pk)
    assert (form.family, form.kind) == (family, kind)


def test_a_workspaces_row_is_never_the_deployments_and_a_form_ends_where_it_says(script):
    assert script.families.classify('voc-aggregates', f'WS#{WS}#SETTINGS#brand') is None
    assert script.families.classify('voc-workspaces', f'WS#{WS}', 'META') is None  # a workspace's own control row
    assert script.families.classify('voc-workspaces', f'WS#{WS}X', 'META').kind == 'unplaced'  # not a workspace id
    # 'FEEDBACK_FORM' is an exact form: a key that only starts the same is no family's.
    assert script.families.classify('voc-aggregates', 'FEEDBACK_FORMX').kind == 'unplaced'


def test_an_unplaced_row_is_named_by_its_form_never_its_key(script):
    form = script.families.classify('voc-aggregates', 'USERFLAGS#sub-123')
    assert (form.kind, form.key) == ('unplaced', 'USERFLAGS#…')
    counts = script.families.count(_rows(script, ('voc-aggregates', 'USERFLAGS#sub-123'),
                                         ('voc-aggregates', 'USERFLAGS#sub-456')))
    assert list(counts) == ['unplaced:voc-aggregates:USERFLAGS#…']
    placed = script.family_checks(counts, '')[0]
    assert placed == script.Check(0, 'families_placed', False,
                                  'forms no family claims: voc-aggregates USERFLAGS#… (2 rows)')
    assert 'sub-123' not in placed.detail


def test_a_form_name_is_at_most_forty_characters(script):
    assert script.families.shown_form('A' * 40 + '#x') == 'A' * 40 + '#…'
    assert script.families.shown_form('A' * 41 + '#x') == '<not a form name>'


@pytest.mark.parametrize('pk', ['8f14e45f-ceea-467f-a0f6-6f1f2b3c4d5e', 'someone@example.com',
                                'someone@example.com#PROFILE', 'sub-123#x', 'lower_form', 'BAD-HEAD#1', ''])
def test_a_key_whose_head_is_not_a_form_name_is_never_shown(script, pk):
    """A bare id, a sub or an address (alone or before a ``#``) is shown as no form, never itself."""
    form = script.families.classify('voc-memory', pk)
    assert (form.kind, form.key) == ('unplaced', '<not a form name>')
    counts = script.families.count(_rows(script, ('voc-memory', pk)))
    report = json.dumps(script.families_block(counts)) + script.family_checks(counts, '')[0].detail
    assert list(counts) == ['unplaced:voc-memory:<not a form name>']
    assert not pk or pk.partition('#')[0] not in report


def test_the_counts_are_per_family_with_their_personal_rows_and_tables(script):
    counts = script.families.count(_rows(script, ('voc-feedback', 'SOURCE#a'), ('voc-feedback', 'SOURCE#b'),
                                         ('voc-aggregates', 'METRIC#x'), ('voc-aggregates', f'WS#{WS}#METRIC#x')))
    assert script.families_block(counts) == {
        'counters': {'kind': 'rebuilt', 'rows': 1, 'personal': 0, 'tables': {'voc-aggregates': 1}},
        'feedback': {'kind': 'moves', 'rows': 2, 'personal': 2, 'tables': {'voc-feedback': 2}}}


def test_a_family_with_no_workspace_form_holding_rows_refuses_precondition_2(script):
    counts = script.families.count(_rows(script, ('voc-engineering', 'WS#default#AMEM#PERSON#p1'),
                                         ('voc-feedback', 'SOURCE#a')))
    placed, forms = script.family_checks(counts, '')
    assert placed.passed
    assert forms == script.Check(2, 'families_have_workspace_forms', False,
                                 "rows of families with no workspace form yet: engineering_agents (1 rows, 1 may hold "
                                 "a person's data)")


def test_the_family_counts_past_a_page_cap_refuse_both_checks_never_count_part(script):
    def past_the_cap(_row):
        raise script.PageCapReached('more than 2 pages of voc-feedback: raise --max-pages')

    def capped(_pages):
        return map(past_the_cap, [None])  # lazy, as the reader is: it raises while the rows are counted

    counts, why = script.family_counts(capped, 2)
    assert counts is None
    assert [(check.name, check.passed, check.detail) for check in script.family_checks(counts, why)] == [
        ('families_placed', False, 'not counted: more than 2 pages of voc-feedback: raise --max-pages'),
        ('families_have_workspace_forms', False, 'not counted: more than 2 pages of voc-feedback: raise --max-pages')]


#: The workspace delete's families with no deployment row to classify, each with why.
WORKSPACE_ONLY: Mapping[str, str] = {
    'control_rows': "a workspace's own control rows (voc-workspaces' WS#{ws}): the deployment has none",
    'objects': "S3 objects, not rows: M1b-2's prefixes",
    'work_partition': "the workspace delete's own work partition",
    'exports': "a workspace's export jobs: the deployment's export is the operator's",
    'erasure_jobs': "the deployment's are kept records (JOB#erasure): jobs_records",
    'reprocess_jobs': "the deployment's are kept records (JOB#category_reprocess): jobs_records",
    'plugin_configs': "the deployment's plugin configuration lives in its shared secret, not a table: M1b-2",
}


def test_the_families_are_the_workspace_deletes_both_ways(script):
    """Every family the workspace delete registers (jobs/workspace_delete/test/families.py) is one the deployment's
    forms move, or named with why it has no deployment row here; and every family that moves is one it registers, but
    the tokens (a token's own row gains its workspace at M3: no WS# form)."""
    from jobs.workspace_delete.test import families as registry

    registered = {value for value in registry.FAMILIES.values()
                  if not str(value).startswith(('KEPT', 'TTL', 'RESERVED', 'GAP'))}
    moved = {form.family for form in script.families.FORMS if form.kind == 'moves'} | {'watermarks'}
    assert registered - moved - set(WORKSPACE_ONLY) == {'counters', 'failures', 'logs'}  # not moved
    assert moved - registered == {'mcp_tokens'}


def test_each_table_is_read_by_key_only_in_pages_with_its_cap(script):
    with mock_aws():
        feedback = create_pk_sk_table('voc-feedback')
        for index in range(5):
            feedback.put_item(Item={'pk': f'SOURCE#s{index}', 'sk': 'FEEDBACK#1', 'author': 'someone'})
        import boto3
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        rows = list(script.table_keys(dynamodb, {'voc-feedback': 'voc-feedback'}, 2, 10))
        assert sorted(rows, key=lambda row: row.pk) == _rows(
            script, *(('voc-feedback', f'SOURCE#s{index}', 'FEEDBACK#1') for index in range(5)))
        with pytest.raises(script.PageCapReached, match='more than 2 pages of voc-feedback'):
            list(script.table_keys(dynamodb, {'voc-feedback': 'voc-feedback'}, 1, 2))


def _paged_table(pages: list[list[dict[str, Any]]], key: str = 'pk') -> MagicMock:
    """A table whose Scan answers ``pages`` of items in turn, each but the last with a LastEvaluatedKey."""
    answers = [{'Items': items, **({'LastEvaluatedKey': {key: items[-1][key]}} if index < len(pages) - 1 else {})}
               for index, items in enumerate(pages)]
    table = MagicMock()
    table.scan.side_effect = answers
    return table


def test_a_table_read_in_exactly_its_cap_of_pages_is_counted_and_one_more_refuses(script):
    pages = [[{'pk': 'MEM#company', 'sk': 'a'}], [{'pk': 'MEMCURSOR', 'sk': 'b'}], [{'pk': 'MEMIMPORT', 'sk': 'c'}]]
    dynamodb = MagicMock()
    dynamodb.Table.return_value = _paged_table(pages)
    assert list(script.table_keys(dynamodb, {'voc-memory': 'x-voc-memory'}, 1, 3)) == _rows(
        script, ('voc-memory', 'MEM#company', 'a'), ('voc-memory', 'MEMCURSOR', 'b'), ('voc-memory', 'MEMIMPORT', 'c'))
    dynamodb.Table.return_value = _paged_table(pages)
    with pytest.raises(script.PageCapReached, match='more than 2 pages of voc-memory'):
        list(script.table_keys(dynamodb, {'voc-memory': 'x-voc-memory'}, 1, 2))


@pytest.mark.parametrize(('base', 'item', 'projection', 'row'), [
    ('voc-feedback', {'pk': 'k', 'sk': 's'}, ['pk', 'sk'], ('k', 's', {})),
    ('voc-watermarks', {'source': 'k'}, ['source'], ('k', '', {})),
    ('voc-idempotency', {'id': 'k'}, ['id'], ('k', '', {})),
    ('voc-projects', {'pk': 'k', 'sk': 's', 'workspace': WS}, ['pk', 'sk', 'workspace', 'workspace_id'],
     ('k', 's', {'workspace': WS})),
])
def test_each_scan_asks_for_the_tables_keys_and_owner_attributes_only(script, base, item, projection, row):
    key = projection[0]
    table = _paged_table([[item], [{**item, key: 'k2'}]], key)
    dynamodb = MagicMock()
    dynamodb.Table.return_value = table
    rows = list(script.table_keys(dynamodb, {base: 'physical'}, 7, 5))
    assert rows[0] == script.families.Row(base, *row)
    assert rows[1].pk == 'k2'
    first, second = (call.kwargs for call in table.scan.call_args_list)
    aliases = {f'#a{index}': name for index, name in enumerate(projection)}
    assert first == {'ProjectionExpression': ', '.join(aliases), 'ExpressionAttributeNames': aliases, 'Limit': 7}
    assert second == {**first, 'ExclusiveStartKey': {key: item[key]}}


@pytest.mark.parametrize(('table', 'pk', 'sk', 'family', 'kind'), [
    ('voc-agents', 'AGENT#a1', 'META', 'agents', 'moves'),
    ('voc-agents', 'AGENT#a1', 'RUN#r1', 'agent_runs', 'blocker'),  # a run's own row, in its agent's partition
    ('voc-agents', 'ISSUE_RUN#default', 'owner/name#1', 'agent_runs', 'blocker'),
    ('voc-agents', 'ISSUE_TRIAGE#default', 'owner/name#1', 'agent_runs', 'blocker'),
    ('voc-aggregates', 'ADOPTION#ROLLUP', 'latest', 'adoption_rollup', 'rebuilt'),
    ('voc-participants', 'PERSON#p1', 'ASK#a1', 'participant_asks', 'blocker'),  # an ask's mirror
    ('voc-participants', 'PERSON#p1', 'META', 'participants', 'moves'),
    ('voc-agents', 'CONNECTIONS#default', 'CONNECTION#c1', 'engineering_agents', 'blocker'),
    ('voc-agents', 'CONNECTIONS#default#CI#c1', 'ATTEST#1', 'engineering_agents', 'blocker'),
    ('voc-agents', 'CONNECTIONS#default#SETUP', 'STATE#x', 'engineering_agents', 'blocker'),
    ('voc-agents', 'SETTINGS#engineering', 'HARD_CAP', 'engineering_agents', 'blocker'),
    ('voc-projects', 'MCPTOKEN', 'TOKEN#t1', 'retired_mcp_tokens', 'kept'),
    ('voc-projects', 'MCPGTOKEN', 'CREATOR#sub#TOKEN#t1', 'mcp_token_index', 'kept'),
    ('voc-projects', 'MCPGTOKEN', 'MIGRATION#creator-index', 'mcp_token_index', 'kept'),
    ('voc-projects', 'MCPGTOKEN', 'TOKEN#t1', 'mcp_tokens', 'moves'),
    ('voc-radar', 'SETTINGS#radar', 'config', 'radar', 'moves'),
    ('voc-radar', 'SETTINGS#radar', 'brands', 'radar', 'moves'),
    ('voc-radar', 'SETTINGS#radar', 'version', 'radar', 'moves'),
    ('voc-radar', 'SETTINGS#radar', 'legacy', 'radar_settings_other', 'blocker'),
    ('voc-radar', 'SETTINGS#radar', 'configx', 'radar_settings_other', 'blocker'),  # an exact sort key form
    ('voc-aggregates', 'FEEDBACK_FORM', 'FORM#f1', 'feedback_forms', 'moves'),
    ('voc-aggregates', 'FEEDBACK_FORM', 'FORMSESSION#f1#s', 'form_sessions', 'ttl'),
    ('voc-aggregates', 'FEEDBACK_FORM_TEST', 'FORMDRAFT#sub#f1', 'form_sessions', 'ttl'),
])
def test_a_partition_the_design_splits_is_placed_by_its_sort_key(script, table, pk, sk, family, kind):
    form = script.families.classify(table, pk, sk)
    assert (form.family, form.kind) == (family, kind)


def test_a_longer_partition_form_wins_over_a_shorter_one_naming_its_sort_key(script, monkeypatch):
    shorter = script.families.Form('voc-x', 'A#', 'by_sort_key', 'blocker', sk='S#')
    longer = script.families.Form('voc-x', 'A#B#', 'by_partition', 'moves')
    monkeypatch.setattr(script.families, 'FORMS', (shorter, longer))
    assert script.families.classify('voc-x', 'A#B#1', 'S#1') == longer
    assert script.families.classify('voc-x', 'A#C#1', 'S#1') == shorter
    monkeypatch.setattr(script.families, 'FORMS', (longer, shorter))
    assert script.families.classify('voc-x', 'A#B#1', 'S#1') == longer


def test_no_two_forms_can_claim_one_row_alike(script):
    """Each form's ``(table, key, sk)`` is unique, and no two sort key forms of one partition form overlap, so the
    most specific match is one form, whatever FORMS' order."""
    forms = script.families.FORMS
    assert len({(form.table, form.key, form.sk) for form in forms}) == len(forms)
    for form in forms:
        for other in forms:
            if form is not other and (form.table, form.key) == (other.table, other.key) and form.sk and other.sk:
                assert not script.families.Form('t', form.key, '', '', sk=form.sk).matches(form.key, other.sk)


def test_the_report_and_stdout_say_where_the_report_went_never_another_folder(script, tmp_path):
    home = tmp_path / 'al'
    assert script.shown_path(home / 'r' / 'm1.json', home) == '~/r/m1.json'
    assert script.shown_path(tmp_path / 'alice' / 'm1.json', home) == 'm1.json'  # a sibling folder is not home
    assert script.shown_path(home / '..' / 'bob' / 'm1.json', home) == 'm1.json'  # nor one reached through it


def test_the_report_is_its_operators_alone(script, tmp_path):
    written = script._write({'status': 'refused'}, tmp_path / 'r' / 'm1.json')
    assert written.stat().st_mode & 0o777 == 0o600
    existing = tmp_path / 'old.json'  # a --report naming a file another tool left readable
    existing.write_text('{}', 'utf-8')
    existing.chmod(0o644)
    assert script._write({'status': 'refused'}, existing).stat().st_mode & 0o777 == 0o600


#: The table each settings kind's deployment row lives in, kept by hand from the owning modules named in
#: test_settings_scopes.py's maps (voc-aggregates else): a new kind in another table is added here.
SETTINGS_TABLES = {'radar': 'voc-radar', 'engineering': 'voc-agents', 'engineering_setup': 'voc-agents'}
#: Settings kinds the design does not place yet (the CHANGELOG's "Found"): their rows refuse as unplaced.
SETTINGS_UNPLACED = {'engineering_setup', 'participants'}


def test_every_settings_kind_has_its_form_or_is_named_unplaced(script):
    """The families module is out of test_settings_scopes.py's map by design (MIGRATION_FORMS); this holds it to the
    map instead: a new settings kind fails here until the migration places its row or names it unplaced."""
    from shared.test.test_settings_scopes import PARTICIPANTS, SETTINGS_KINDS

    placed, unplaced = set(), set()
    for kind in SETTINGS_KINDS:
        if kind == PARTICIPANTS:  # the participants' partition: pk SETTINGS, the kind its sort key
            form = script.families.classify('voc-participants', 'SETTINGS', 'config')
        else:
            form = script.families.classify(SETTINGS_TABLES.get(kind, 'voc-aggregates'), f'SETTINGS#{kind}', 'config')
        (unplaced if form.kind == 'unplaced' else placed).add(kind)
    assert unplaced == SETTINGS_UNPLACED
    assert placed == set(SETTINGS_KINDS) - SETTINGS_UNPLACED
    # and the other way: no form names a settings kind the map does not know (a typo, a kind that left)
    formed = {form.key.removeprefix('SETTINGS#') for form in script.families.FORMS if form.key.startswith('SETTINGS#')}
    assert formed - set(SETTINGS_KINDS) == set()


def test_each_family_has_one_kind_whatever_the_scans_order(script):
    kinds: dict[str, set[str]] = {}
    for form in (*script.families.FORMS, *script.families.FALLBACK.values()):
        kinds.setdefault(form.family, set()).add(form.kind)
    assert {family: kind for family, kind in kinds.items() if len(kind) > 1} == {}


def test_a_familys_tables_are_reported_in_one_order_whatever_the_scans(script):
    one = script.families.count(_rows(script, ('voc-projects', 'AUDIT#a'), ('voc-feedback', 'AUDIT#a')))
    other = script.families.count(_rows(script, ('voc-feedback', 'AUDIT#a'), ('voc-projects', 'AUDIT#a')))
    assert json.dumps(script.families_block(one)) == json.dumps(script.families_block(other))


@pytest.mark.parametrize(('table', 'pk', 'personal'), [
    ('voc-workspaces', 'USER#sub-1', True),  # a person's memberships
    ('voc-aggregates', 'JOB#erasure', True),  # an erasure's records name whom it erased
    ('voc-aggregates', 'JOB#category_reprocess', False),
    ('voc-workspaces', 'SLUG#acme', False),
])
def test_a_kept_row_that_may_name_a_person_counts_as_personal(script, table, pk, personal):
    assert script.families.classify(table, pk).personal is personal


def test_a_run_alone_refuses_precondition_2_with_no_event_written(script):
    """A run queued and never started has its row in its agent's partition and no RUN# partition at all."""
    counts = script.families.count(_rows(script, ('voc-agents', 'AGENT#a1', 'META'),
                                         ('voc-agents', 'AGENT#a1', 'RUN#r1')))
    forms = script.family_checks(counts, '')[1]
    assert not forms.passed
    assert forms.detail == "rows of families with no workspace form yet: agent_runs (1 rows, 1 may hold a person's data)"


@pytest.mark.parametrize(('pk', 'sk', 'owners', 'shown'), [
    ('DOCSHARE#s1', 'META', {'workspace_id': WS}, None),  # a workspace's link's routing row
    ('MCPGTOKEN', 'TOKEN#t1', {'workspace': WS}, None),  # a workspace's token
    ('DOCSHARE#s1', 'META', {}, 'docshares'),  # the deployment's own link
    ('MCPGTOKEN', 'TOKEN#t1', {}, 'mcp_tokens'),
    ('DOCSHARE#s1', 'META', {'workspace_id': 'default'}, 'unplaced:voc-projects:DOCSHARE#… workspace_id'),
    ('MCPGTOKEN', 'TOKEN#t1', {'workspace': 7}, 'unplaced:voc-projects:MCPGTOKEN workspace'),
    ('MCPGTOKEN', 'TOKEN#t1', {'workspace': WS + 'X'}, 'unplaced:voc-projects:MCPGTOKEN workspace'),  # whole id only
    ('PROJECT#p1', 'META', {'workspace': WS}, 'projects'),  # a form naming no owner attribute ignores it
    ('MCPGTOKEN', 'TOKEN#t1', {'workspace': None}, 'mcp_tokens'),  # NULL: the deployment's, as its reader reads it
    ('MCPGTOKEN', 'TOKEN#t1', {'workspace': ''}, 'unplaced:voc-projects:MCPGTOKEN workspace'),  # blank: damaged
])
def test_a_row_owned_by_a_workspace_is_never_the_deployments(script, pk, sk, owners, shown):
    counts = script.families.count(_rows(script, ('voc-projects', pk, sk, owners)))
    assert list(counts) == ([] if shown is None else [shown])


def test_a_workspaces_manual_import_is_its_own_and_the_deployments_is_counted(script):
    """A manual import's job keeps its MANUAL_IMPORT#{job} partition in a workspace, naming it in workspace_id."""
    assert 'workspace_id' in script.families.projected('voc-aggregates')
    counts = script.families.count(_rows(script, ('voc-aggregates', 'MANUAL_IMPORT#j1', 'JOB', {'workspace_id': WS}),
                                         ('voc-aggregates', 'MANUAL_IMPORT#j2', 'JOB')))
    assert script.families_block(counts) == {
        'manual_imports': {'kind': 'ttl', 'rows': 1, 'personal': 1, 'tables': {'voc-aggregates': 1}}}


def test_every_table_the_classifier_knows_has_its_logical_id_and_no_other(script):
    assert set(script.families.TABLES) == set(script.FAMILY_TABLE_LOGICAL_IDS)


def test_the_family_tables_are_found_by_logical_id_and_an_optional_one_may_be_absent(script):
    every = [{'ResourceType': 'AWS::DynamoDB::Table', 'LogicalResourceId': f'{logical}A1', 'PhysicalResourceId': base}
             for base, logical in script.FAMILY_TABLE_LOGICAL_IDS.items()]
    without_optional = [r for r in every if not r['LogicalResourceId'].startswith('EngineeringTable')]
    assert set(script.family_table_names(without_optional)) == set(script.FAMILY_TABLE_LOGICAL_IDS) - {
        'voc-engineering'}
    for required in ('FeedbackTable', 'FeatureRequestsTable'):  # the boards' table is always deployed
        with pytest.raises(script.SetupError, match=f'no {required}'):
            script.family_table_names([r for r in every if not r['LogicalResourceId'].startswith(required)])

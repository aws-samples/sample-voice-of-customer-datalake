"""``scripts/workspaces/migrate_default.py``: 3h-M1's dry run, part one (docs/multi-workspace.md, "The migration into
`default`"). It changes nothing; it reports each precondition it checks, refuses on each it cannot check yet, and is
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
        'retention_home_stripped']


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
    assert len(report['checks']) == 7 + len(script.DECLARED) + len(script.NOT_BUILT)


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
        's1c_remaining', 's12a', 'migration_lock', 'erasure_migrating'}
    # 2: the design's own record of S1c's remaining readers (no code lists them yet: the slice that builds the guard
    # for them rewrites that paragraph).
    design = (repo_root().parent / 'docs' / 'multi-workspace.md').read_text('utf-8')
    assert "Left of S1c-c's guard" in design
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

    def _pages(self, StackName: str):  # boto3's own keyword
        self.calls.append(('list_stack_resources', StackName))
        if StackName.endswith('VocCoreStack'):
            return [{'StackResourceSummaries': [
                {'ResourceType': 'AWS::DynamoDB::Table', 'LogicalResourceId': f'{logical}A1B2', 'PhysicalResourceId':
                 f'voc-{role}'} for role, logical in (('projects', 'ProjectsTable'), ('workspaces', 'WorkspacesTable'),
                                                      ('aggregates', 'AggregatesTable'))]}]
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

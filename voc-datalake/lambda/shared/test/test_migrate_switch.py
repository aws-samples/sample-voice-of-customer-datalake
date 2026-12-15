"""``scripts/workspaces/migrate_switch.py`` (the route split, slice B, 7.567.00): every function of the stacks but CDK's
own handlers read by its configuration, and each ``live`` alias by its qualified one (SnapStart's: API Gateway invokes
it), the projects' switch told by the functions' own rule (shared/project_request_scope.py ``resolve_switch``) and the
last update required ``Successful``; a failed read reported off as unreadable, never raised; ``switch_off`` names what
keeps writes shut and why, and no function at all reads as off. On a stub Lambda client: one
``GetFunctionConfiguration`` per function and per alias, nothing else."""
from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from types import ModuleType
from typing import Any

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

ON = {'PROJECTS_RESOLVE': 'true', 'APP_VERSION': '7.567.0'}


@pytest.fixture(scope='module', name='switch')
def switch_script() -> Iterator[ModuleType]:
    yield from loaded_script('migrate_switch', repo_root() / 'scripts' / 'workspaces' / 'migrate_switch.py',
                             ('migrate_switch',))


class StubLambda:
    """``get_function_configuration`` answered from ``configs`` by name, or ``<name>:<qualifier>`` for a qualified
    read (one not there raises botocore's ``ClientError`` ``ResourceNotFoundException``, as Lambda answers); every
    call recorded, by that key."""

    def __init__(self, configs: Mapping[str, Mapping[str, Any] | Exception]) -> None:
        self.configs = configs
        self.calls: list[str] = []

    def get_function_configuration(self, FunctionName: str, Qualifier: str | None = None) -> Mapping[str, Any]:
        key = FunctionName if Qualifier is None else f'{FunctionName}:{Qualifier}'
        self.calls.append(key)
        answer = self.configs.get(key)
        if answer is None:
            raise ClientError({'Error': {'Code': 'ResourceNotFoundException', 'Message': 'no'}},
                              'GetFunctionConfiguration')
        if isinstance(answer, Exception):
            raise answer
        return answer


def _function(logical: str, name: str) -> dict[str, str]:
    return {'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': logical, 'PhysicalResourceId': name}


def _alias(logical: str, name: str, alias: str = 'live') -> dict[str, str]:
    return {'ResourceType': 'AWS::Lambda::Alias', 'LogicalResourceId': logical,
            'PhysicalResourceId': f'arn:aws:lambda:eu-west-1:123456789012:function:{name}:{alias}'}


def _config(variables: Mapping[str, str] | None, status: str | None = 'Successful') -> dict[str, Any]:
    config: dict[str, Any] = {'FunctionName': 'x', 'Timeout': 30}
    if variables is not None:
        config['Environment'] = {'Variables': dict(variables)}
    if status is not None:
        config['LastUpdateStatus'] = status
    return config


RESOURCES = [
    _function('ProjectsApiFunction1A2B3C4D', 'voc-projects-api'),
    {'ResourceType': 'AWS::SQS::Queue', 'LogicalResourceId': 'Queue1A2B3C4D', 'PhysicalResourceId': 'https://q/x'},
    _function('CustomS3AutoDeleteObjectsCustomResourceProviderHandler9D90184F', 'VocCore-AutoDelete'),
    _function('BucketNotificationsHandler050a0587b7544547bf325f094a3db834', 'VocCore-Notifications'),
    _function('CustomCrossRegionExportWriterCustomResourceProviderHandlerD8786E8A', 'VocCore-Export'),
    _function('ChatStreamFunction1A2B3C4D', 'voc-chat-stream'),
]


def test_every_function_but_cdks_handlers_is_read_once_and_reported(switch):
    client = StubLambda({'voc-projects-api': _config(ON), 'voc-chat-stream': _config(ON, 'InProgress')})
    reports = switch.function_switches(client, RESOURCES)
    assert client.calls == ['voc-projects-api', 'voc-chat-stream']
    assert [(r.name, r.logical, r.on, r.status, r.successful) for r in reports] == [
        ('voc-projects-api', 'ProjectsApiFunction1A2B3C4D', True, 'Successful', True),
        ('voc-chat-stream', 'ChatStreamFunction1A2B3C4D', True, 'InProgress', False)]


@pytest.mark.parametrize(('variables', 'on'), [
    (ON, True),
    ({'PROJECTS_RESOLVE': 'True'}, False),   # exactly ``true``: the functions' own rule
    ({'PROJECTS_RESOLVE': 'true '}, False),
    ({'PROJECTS_RESOLVE': ''}, False),
    ({'APP_VERSION': '7.567.0'}, False),
    ({}, False),
    (None, False),   # no Environment at all
], ids=['on', 'capital', 'space', 'blank', 'absent', 'empty', 'no-environment'])
def test_the_switch_is_the_functions_own_rule(switch, variables, on):
    from shared.project_request_scope import resolve_switch

    [report] = switch.function_switches(StubLambda({'f': _config(variables)}), [_function('F1A2B3C4D', 'f')])
    assert report.on is on is resolve_switch(variables or {})


@pytest.mark.parametrize('status', ['InProgress', 'Failed', None, 'successful'],
                         ids=['in-progress', 'failed', 'absent', 'lowercase'])
def test_only_a_successful_last_update_counts(switch, status):
    [report] = switch.function_switches(StubLambda({'f': _config(ON, status)}), [_function('F1A2B3C4D', 'f')])
    assert (report.on, report.successful) == (True, False)
    assert switch.switch_off([report]) == ['f: its last update is not Successful']


def test_switch_off_names_each_function_off_or_not_successful_sorted(switch):
    client = StubLambda({'c': _config(ON), 'b': _config({}), 'a': _config(ON, 'Failed'), 'd': _config(ON)})
    reports = switch.function_switches(client, [_function(f'{n.upper()}1A2B3C4D', n) for n in 'cbade'])
    assert switch.switch_off(reports) == ['a: its last update is not Successful', 'b: the switch is off',
                                          'e: unreadable']


def test_every_function_on_and_successful_leaves_nothing_off(switch):
    client = StubLambda({'voc-projects-api': _config(ON), 'voc-chat-stream': _config(ON)})
    assert switch.switch_off(switch.function_switches(client, RESOURCES)) == []


def test_no_function_at_all_reads_as_off(switch):
    # a wrong prefix, or only CDK's handlers: never "every function on"
    assert switch.switch_off([]) == [switch.NO_FUNCTIONS]
    only_cdk = [resource for resource in RESOURCES if 'Handler' in resource['LogicalResourceId']]
    client = StubLambda({})
    assert switch.switch_off(switch.function_switches(client, only_cdk)) == [switch.NO_FUNCTIONS]
    assert client.calls == []


@pytest.mark.parametrize('failure', [
    ClientError({'Error': {'Code': 'ResourceNotFoundException', 'Message': 'no'}}, 'GetFunctionConfiguration'),
    ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'GetFunctionConfiguration'),
    ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'slow down'}}, 'GetFunctionConfiguration'),
    EndpointConnectionError(endpoint_url='x'),   # botocore's own (BotoCoreError): no answer from Lambda at all
], ids=['not-found', 'denied', 'throttled', 'no-endpoint'])
def test_a_failed_read_is_off_as_unreadable_and_the_rest_are_still_read(switch, failure):
    """Fail closed in the module: a configuration not read is never a switch on, and never an exception."""
    client = StubLambda({'gone': failure, 'f': _config(ON)})
    reports = switch.function_switches(client, [_function('G1A2B3C4D', 'gone'), _function('F1A2B3C4D', 'f')])
    assert client.calls == ['gone', 'f']
    assert [(r.name, r.on, r.status, r.unreadable, r.reason) for r in reports] == [
        ('gone', False, None, True, 'unreadable'), ('f', True, 'Successful', False, None)]
    assert switch.switch_off(reports) == ['gone: unreadable']


def test_another_error_is_a_bug_and_raises(switch):
    """Only AWS's answers are a failed read: a bug in the caller (a client without the call) is not hidden."""
    with pytest.raises(AttributeError):
        switch.function_switches(object(), [_function('F1A2B3C4D', 'f')])


# -- The live alias (SnapStart: API Gateway invokes it, lib/utils/snapstart.ts) ------------------------------------

SNAP = [_function('MemoryApiFunction1A2B3C4D', 'voc-memory-api'),
        _alias('MemoryApiFunctionLiveAlias1A2B3C4D', 'voc-memory-api')]


def test_a_live_alias_is_read_by_its_qualifier_and_reported_on_its_own(switch):
    client = StubLambda({'voc-memory-api': _config(ON), 'voc-memory-api:live': _config(ON)})
    reports = switch.function_switches(client, SNAP)
    assert client.calls == ['voc-memory-api', 'voc-memory-api:live']
    assert [(r.name, r.logical, r.on, r.successful) for r in reports] == [
        ('voc-memory-api', 'MemoryApiFunction1A2B3C4D', True, True),
        ('voc-memory-api:live', 'MemoryApiFunctionLiveAlias1A2B3C4D', True, True)]
    assert switch.switch_off(reports) == []


@pytest.mark.parametrize(('alias', 'off'), [
    (_config({'APP_VERSION': '7.585.0'}), 'voc-memory-api:live: the switch is off'),   # a version before the switch
    (_config(ON, 'InProgress'), 'voc-memory-api:live: its last update is not Successful'),
    (None, 'voc-memory-api:live: unreadable'),   # listed by the stack, gone from Lambda
], ids=['old-version', 'updating', 'unreadable'])
def test_the_latest_on_is_not_enough_while_the_alias_is_not(switch, alias, off):
    configs = {'voc-memory-api': _config(ON), **({} if alias is None else {'voc-memory-api:live': alias})}
    assert switch.switch_off(switch.function_switches(StubLambda(configs), SNAP)) == [off]


def test_the_alias_on_is_not_enough_while_the_latest_is_not(switch):
    client = StubLambda({'voc-memory-api': _config({}), 'voc-memory-api:live': _config(ON)})
    assert switch.switch_off(switch.function_switches(client, SNAP)) == ['voc-memory-api: the switch is off']


def test_no_alias_reads_nothing_more_and_still_passes(switch):
    client = StubLambda({'voc-memory-api': _config(ON)})
    assert switch.switch_off(switch.function_switches(client, SNAP[:1])) == []
    assert client.calls == ['voc-memory-api']


def test_another_alias_is_not_read_and_one_not_an_arn_is_unreadable(switch):
    client = StubLambda({'voc-memory-api': _config(ON)})
    odd = {'ResourceType': 'AWS::Lambda::Alias', 'LogicalResourceId': 'OddAlias1A2B3C4D', 'PhysicalResourceId': 'x'}
    reports = switch.function_switches(client, [*SNAP[:1], _alias('BetaAlias1A2B3C4D', 'voc-memory-api', 'beta'), odd])
    assert client.calls == ['voc-memory-api']
    assert switch.switch_off(reports) == ['x: unreadable']


def test_the_alias_is_snapstarts_own(switch):
    """LOCKSTEP: the alias name lib/utils/snapstart.ts has API Gateway invoke."""
    source = (repo_root() / 'lib' / 'utils' / 'snapstart.ts').read_text(encoding='utf-8')
    declared = re.search(r"^export const SNAPSTART_ALIAS_NAME = '([^']+)';$", source, re.MULTILINE)
    assert declared is not None
    assert declared.group(1) == switch.LIVE_ALIAS


def test_only_the_switch_and_the_status_are_kept(switch):
    [report] = switch.function_switches(StubLambda({'f': _config({**ON, 'SECRET_ARN': 'arn:x'})}),
                                        [_function('F1A2B3C4D', 'f')])
    assert set(vars(report)) == {'name', 'logical', 'on', 'status', 'unreadable'}


def test_cdks_handlers_are_the_switch_tests_own(switch):
    """LOCKSTEP: the regex lib/app-workspaces-native.test.ts proves every other function gets the switch with."""
    source = (repo_root() / 'lib' / 'app-workspaces-native.test.ts').read_text(encoding='utf-8')
    declared = re.search(r'^const CDK_HANDLERS = /(.+)/;$', source, re.MULTILINE)
    assert declared is not None
    assert switch.CDK_HANDLERS.pattern == declared.group(1)


@pytest.mark.parametrize(('logical', 'handler'), [
    ('CustomS3AutoDeleteObjectsCustomResourceProviderHandler9D90184F', True),
    ('BucketNotificationsHandler050a0587b7544547bf325f094a3db834', True),
    ('CustomCrossRegionExportReaderCustomResourceProviderHandler46647B68', True),
    ('ProjectsApiFunction1A2B3C4D', False),
    ('MyBucketNotificationsHandler1A2B3C4D', False),   # anchored at the start
], ids=['auto-delete', 'notifications', 'cross-region', 'a-function', 'not-at-the-start'])
def test_a_cdk_handler_is_told_by_the_start_of_its_logical_id(switch, logical, handler):
    assert switch.is_cdk_handler(logical) is handler


def test_switch_on_names_every_function_still_carrying_it_or_not_finished(switch):
    """(7.603.00) M4's rollback lifts the freeze only with none: a function on, one whose update is not finished, one
    unreadable are named; one off and finished is not; no function at all is never read as none on."""
    reports = [switch.Report('fn-on', 'A', True, 'Successful'), switch.Report('fn-off', 'B', False, 'Successful'),
               switch.Report('fn-busy', 'C', False, 'InProgress'), switch.Report('fn-x', 'D', False, None, True)]

    assert switch.switch_on(reports) == ['fn-busy: its last update is not Successful', 'fn-on: the switch is on',
                                         'fn-x: unreadable']
    assert switch.switch_on([reports[1]]) == []
    assert switch.switch_on([]) == ['(no function of the stacks was found)']

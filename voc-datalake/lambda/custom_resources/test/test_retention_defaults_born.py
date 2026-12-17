"""The born deployment's platform retention defaults (3h-S12a; custom_resources/retention_defaults_born.py,
lib/stacks/retention-defaults-seed.ts; docs/multi-workspace.md, "The retention windows' platform home").

Written, never inferred: on the resource's Create, with the projects switch on (``PROJECTS_RESOLVE``), while its own
stack is ``CREATE_IN_PROGRESS`` on a voc-aggregates no older than it, and when no source profile of the deployment
holds a window, ``PLATFORM#retention`` is put once, empty and ``stripped``, never over a row already there. Otherwise
nothing is written and every reader keeps refusing the absent row. From the row it writes, the readers answer "no
window". DynamoDB in moto (the condition really evaluated); the stack's answer from a stub (moto cannot hold a stack
mid-create). Red on 5ab4a9878 at ``_born``'s assertion: no seed wrote the row (``test_it_fits_inline`` there with
a FileNotFoundError, before its assertion). Made-up names only.
"""
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

from shared import retention_defaults, source_profiles
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED, WINDOW_FIELDS, RetentionDefaultsMissing
from shared.test.clock import held_now
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

TABLE = 'voc-aggregates-born'
STACK_ID = 'arn:aws:cloudformation:us-east-1:123456789012:stack/VocCoreStack/5a1b2c3d'
RELEASE = '7.295.0'
SWITCH_ON = {'PROJECTS_RESOLVE': 'true'}
WINDOWED = {'id': 'trail_forum', 'label': 'Forum', 'pii': 'allow', 'retention_days': 90,
            'retention_legal_basis': 'Forum terms, clause 4'}
_HANDLER = repo_root() / 'lambda' / 'custom_resources' / 'retention_defaults_born.py'
# The inline handler, loaded by its path as its Lambda runs it (``index.handler``); None before it existed.
_MODULE = load_module_from_path('retention_defaults_born', _HANDLER) if _HANDLER.is_file() else None


def _born() -> Any:
    assert _MODULE is not None, f"no deploy-time seed writes a born deployment's platform row ({_HANDLER.name})"
    return _MODULE


class Stacks:
    """``cloudformation.describe_stacks`` answering one stack, and the calls it got."""

    def __init__(self, status: str = 'CREATE_IN_PROGRESS', created: datetime | None = None):
        self.status, self.created = status, created
        self.calls: list[dict[str, Any]] = []

    def describe_stacks(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        created = self.created or datetime.now(UTC) - timedelta(minutes=5)
        stack = {'StackName': 'VocCoreStack', 'StackId': STACK_ID, 'StackStatus': self.status, 'CreationTime': created}
        return {'Stacks': [stack]}


@pytest.fixture
def aws() -> Iterator[dict[str, Any]]:
    with mock_aws(), patch.dict('os.environ', {'AGGREGATES_TABLE': TABLE}):
        retention_defaults.clear_retention_defaults_cache()
        table = create_pk_sk_table(TABLE, boto3.resource('dynamodb', region_name='us-east-1'))
        yield {'table': table, 'client': boto3.client('dynamodb', region_name='us-east-1')}
        retention_defaults.clear_retention_defaults_cache()


def _event(request_type: str = 'Create', **props: Any) -> dict[str, Any]:
    properties = {'TableName': TABLE, 'Release': RELEASE, **props}
    return {'StackId': STACK_ID, 'RequestType': request_type, 'ResourceProperties': properties}


def _seed(aws: dict[str, Any], *, env: dict[str, str] | None = None, stacks: Stacks | None = None,
          request_type: str = 'Create') -> str:
    answer = _born().seed(_event(request_type), stacks or Stacks(), aws['client'], SWITCH_ON if env is None else env)
    assert answer['PhysicalResourceId'] == _born().PHYSICAL_ID
    return answer['Data']['outcome']


def _row(aws: dict[str, Any]) -> dict[str, Any] | None:
    return aws['table'].get_item(Key=dict(RETENTION_DEFAULTS_KEY), ConsistentRead=True).get('Item')


def _profiles(aws: dict[str, Any], *sources: dict[str, Any]) -> None:
    aws['table'].put_item(Item={**source_profiles.SOURCES_SETTINGS_KEY, 'sources': list(sources),
                                'updated_at': '2026-12-01T00:00:00+00:00'})


def test_a_born_deployment_gets_the_empty_stripped_row_once(aws):
    with held_now() as now:
        assert _seed(aws) == 'written'
    row = _row(aws) or {}
    at = row.pop('written_at')
    assert row == {**RETENTION_DEFAULTS_KEY, 'windows': [], 'state': STATE_STRIPPED, 'born': True,
                   'born_release': RELEASE, 'written_by': 'deployment', 'stripped_at': at, 'updated_at': at,
                   'updated_by': 'deployment'}
    assert at == now.isoformat()
    # A second Create (a replaced resource) finds it there and keeps it.
    assert (_seed(aws), (_row(aws) or {}).get('written_at')) == ('kept', at)


def test_a_born_deployment_with_the_redact_seeds_profiles_row_gets_it_too(aws):
    """VocCoreStack's default PII policy seed may have written the profiles row first: no source, no window."""
    aws['table'].put_item(Item={**source_profiles.SOURCES_SETTINGS_KEY, 'sources': [], 'default_pii': 'redact'})
    assert _seed(aws) == 'written'


@pytest.mark.parametrize('env', [{}, {'PROJECTS_RESOLVE': 'false'}, {'PROJECTS_RESOLVE': 'True'}])
def test_with_the_switch_off_nothing_is_written_and_the_readers_still_refuse(aws, env):
    assert _seed(aws, env=env) == 'switch_off'
    assert _row(aws) is None
    with pytest.raises(RetentionDefaultsMissing):
        retention_defaults.load_windows(aws['table'], state=STATE_STRIPPED)


@pytest.mark.parametrize('window', [{'retention_days': 90}, {'retention_legal_basis': 'Forum terms, clause 4'},
                                    {'retention_days': 90, 'retention_legal_basis': 'Forum terms, clause 4'}])
def test_a_profile_holding_a_window_writes_nothing_and_names_it_by_id_only(aws, window):
    _profiles(aws, {'id': 'feedback_form', 'pii': 'allow'}, {'id': 'trail_forum', 'pii': 'allow', **window})
    with patch.object(_born().logger, 'warning') as warned:
        assert _seed(aws) == 'windows_in_profiles'
    assert _row(aws) is None
    [message] = [call.args[0] for call in warned.call_args_list]
    assert 'trail_forum' in message
    assert _born().MOVE in message
    assert 'feedback_form' not in message
    assert 'Forum terms' not in message
    with pytest.raises(RetentionDefaultsMissing):
        retention_defaults.load_windows(aws['table'])


def test_an_existing_row_is_never_overwritten(aws):
    kept = {**RETENTION_DEFAULTS_KEY, 'windows': [{k: WINDOWED[k] for k in ('id', *WINDOW_FIELDS)}],
            'state': STATE_STRIPPED, 'written_at': '2026-11-28T12:00:00+00:00', 'updated_by': 'admin-sub'}
    aws['table'].put_item(Item=kept)
    assert _seed(aws) == 'kept'
    assert _row(aws) == kept


def test_a_row_written_meanwhile_is_kept_by_the_condition(aws):
    """The put is conditioned on the key alone: a row that lands between the reads and the put is never replaced."""
    real = _born().put_empty

    def put_after_another_writer(dynamodb, table_name, release):
        aws['table'].put_item(Item={**RETENTION_DEFAULTS_KEY, 'windows': [], 'state': 'written',
                                    'written_at': '2026-12-04T00:00:00+00:00'})
        return real(dynamodb, table_name, release)

    with patch.object(_born(), 'put_empty', put_after_another_writer):
        assert _seed(aws) == 'kept'
    assert (_row(aws) or {})['state'] == 'written'


@pytest.mark.parametrize('status', ['UPDATE_IN_PROGRESS', 'UPDATE_ROLLBACK_IN_PROGRESS', 'IMPORT_IN_PROGRESS'])
def test_an_existing_stack_switched_on_writes_nothing(aws, status):
    """An existing deployment (b-) gets the resource on an update: it moves its windows with move_windows.py."""
    assert _seed(aws, stacks=Stacks(status=status)) == 'not_a_new_stack'
    assert _row(aws) is None


def test_a_table_older_than_the_stack_writes_nothing(aws):
    """A create that adopts a retained voc-aggregates (``cdk deploy --import-existing-resources``) runs as
    ``CREATE_IN_PROGRESS`` over an older table: that table's profiles and windows are not a born deployment's."""
    created = aws['client'].describe_table(TableName=TABLE)['Table']['CreationDateTime']
    assert _seed(aws, stacks=Stacks(created=created + timedelta(seconds=1))) == 'table_predates_stack'
    assert _row(aws) is None


@pytest.mark.parametrize('request_type', ['Update', 'Delete'])
def test_update_and_delete_do_nothing(aws, request_type):
    stacks = Stacks()
    assert _seed(aws, stacks=stacks, request_type=request_type) == 'skipped'
    assert (_row(aws), stacks.calls) == (None, [])


def test_the_readers_answer_no_window_from_the_born_row(aws):
    assert _seed(aws) == 'written'
    # The retention run's reader (it asks for the stripped state), the ingestion paths' cached reader, the merge.
    assert retention_defaults.load_windows(aws['table'], state=STATE_STRIPPED) == {}
    assert retention_defaults.cached_windows_or_none() == {}
    assert retention_defaults.cached_state() == 'ok'
    merged = retention_defaults.with_platform_window(WINDOWED, {}, workspace=True)
    assert (merged['retention_days'], merged['retention_legal_basis']) == (None, None)
    # A save of the deployment's profiles keeps no window once the row is stripped.
    assert retention_defaults.carried_windows([WINDOWED], [WINDOWED], _row(aws)) == [
        {'id': 'trail_forum', 'label': 'Forum', 'pii': 'allow'}]


@pytest.mark.parametrize('sources', [
    None, 'not a list', [], [{'id': 'a'}], [{'id': 'a', 'retention_days': None, 'retention_legal_basis': ''}],
    [{'id': 'a', 'retention_days': 30}], [{'id': 'a', 'retention_legal_basis': 'Terms'}], ['not a profile'],
    [{'id': 'a'}, {'id': 'b', 'retention_days': 0}],
])
def test_its_window_rule_is_the_shared_one(sources):
    item = None if sources is None else {'sources': sources}
    assert _born().holding_windows(item) == retention_defaults.holding_windows(item)


def test_its_names_are_the_python_stores():
    born = _born()
    assert born.ROW_KEY == RETENTION_DEFAULTS_KEY
    assert born.PROFILES_KEY == source_profiles.SOURCES_SETTINGS_KEY
    assert born.WINDOW_FIELDS == WINDOW_FIELDS
    assert born.STATE == STATE_STRIPPED


def test_it_fits_inline():
    """CloudFormation's documented ceiling for an inline ``ZipFile`` is 4096 characters (lib/stacks/core-cdn.ts)."""
    assert len(_HANDLER.read_text(encoding='utf-8')) <= 4096

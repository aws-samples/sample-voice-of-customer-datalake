"""voc-retention reaches the email inbox's per-sender counters (TENETS.md D5, the D5 row of 7.447.00; docs/email-intake.md).

End to end in moto: the rows are written by the intake itself (email_intake/state.py ``admit_sender``), the
deployment's, a listed workspace's (with its directory row in voc-aggregates) and the migrating default's (M2's
``email-intake-dedupe`` copy has the workspace form). An erasure by email deletes the address's sender rows of the
window (today and the 5 days before), in the deployment's scope and every listed workspace's, or a workspace's own job
in that workspace only, each by its exact key, and counts the rows that existed on the job and audit rows. Another
address's row, a ``domain:`` bucket (everyone at the domain shares it) and the rows no address leads to (forward,
content, subject, thread, message) are left to their ttl. The expected keys are computed here from the address
(sha256, its first 32 hex characters), not by the code under test.
"""
from __future__ import annotations

import fnmatch
import hashlib
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final
from unittest.mock import patch

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from email_intake.state import IntakeState
from jobs.retention import email_senders, handler
from jobs.retention.test.conftest import days_ago, erasure_job, erasure_rows
from jobs.retention.test.test_migration_object_copies import _default
from jobs.retention.test.test_named_workspace_erasure import _job as _named_job
from jobs.retention.test.test_named_workspace_erasure import _job_row as _named_job_row
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_workspace_erasure import BASIS, JOB_ID, WS, WS_TWO
from shared.ws_repo import WorkspaceScope

EMAIL_SENDERS_TABLE: Final = 'test-watermarks'
ADDRESS: Final = 'partner.contact@example.com'
TYPED: Final = '  Partner.Contact@Example.COM '
OTHER: Final = 'other.contact@example.com'
#: The counter on the job and audit rows (shared/retention.py), by its name.
COUNTER: Final = 'email_sender_rows_deleted'
#: The window's days back from today (today and the 5 before).
WINDOW: Final = range(6)


@pytest.fixture
def watermarks(aws) -> Iterator[Any]:
    """voc-watermarks (keyed on ``source`` alone), the handler pointed at it (the conftest's ``aws`` mock is active)."""
    region = aws['aggregates'].meta.client.meta.region_name
    table = boto3.resource('dynamodb', region_name=region).create_table(
        TableName=EMAIL_SENDERS_TABLE, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'source', 'KeyType': 'HASH'}],
        AttributeDefinitions=[{'AttributeName': 'source', 'AttributeType': 'S'}])
    with patch.object(handler, 'EMAIL_SENDERS_TABLE', EMAIL_SENDERS_TABLE, create=True):
        yield table


def _state(aws, table: Any, day: str, ws: str | None = None) -> IntakeState:
    state = IntakeState(table, aws['aggregates'], day=day)
    return state if ws is None else state.in_workspace(WorkspaceScope(ws))


def _count(aws, table: Any, bucket: str, back: int, ws: str | None = None) -> None:
    """One email of ``bucket`` counted ``back`` days ago by the intake itself (its directory row too, in a workspace)."""
    assert _state(aws, table, days_ago(back), ws).admit_sender(bucket)


def _tail(bucket: str, back: int) -> str:
    return f"sender#{hashlib.sha256(bucket.encode('utf-8')).hexdigest()[:32]}#{days_ago(back)}"


def _row(bucket: str, back: int, ws: str | None = None) -> str:
    """The row's ``source``, built here from the address."""
    return f'email_intake#{_tail(bucket, back)}' if ws is None else f'WS#{ws}#email_intake#{_tail(bucket, back)}'


def _sources(table: Any) -> set[str]:
    return {row['source'] for row in table.scan()['Items']}


def _directory(aws, ws: str, listing: str = 'EMAIL_SENDER_KEYS') -> set[str]:
    """The sort keys of ``ws``'s senders' listing (8.00.00), or of ``listing``."""
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(f'WS#{ws}#{listing}'))['Items']
    return {row['sk'] for row in rows}


def _erase(aws, context, value: str = ADDRESS, field: str = 'email', **row: Any) -> dict[str, Any]:
    return handler.handle_event(erasure_job(aws, JOB_ID, field, value, legal_basis=BASIS, **row), context)


def _in_window(aws, table: Any, bucket: str, ws: str | None = None) -> set[str]:
    for back in WINDOW:
        _count(aws, table, bucket, back, ws)
    return {_row(bucket, back, ws) for back in WINDOW}


class TestTheDeploymentsSenderRows:
    def test_the_addresss_rows_of_the_window_are_deleted(self, aws, watermarks, worker_context):
        rows = _in_window(aws, watermarks, ADDRESS)
        assert rows <= _sources(watermarks)

        result = _erase(aws, worker_context)

        assert result['status'] == 'completed'
        assert _sources(watermarks) & rows == set()

    def test_the_erased_address_is_trimmed_and_lower_cased_as_the_intake_counts_it(self, aws, watermarks,
                                                                                   worker_context):
        rows = _in_window(aws, watermarks, ADDRESS)

        _erase(aws, worker_context, TYPED)

        assert _sources(watermarks) & rows == set()

    def test_a_row_older_than_the_window_is_left_to_its_ttl(self, aws, watermarks, worker_context):
        _count(aws, watermarks, ADDRESS, 6)

        _erase(aws, worker_context)

        assert _sources(watermarks) == {_row(ADDRESS, 6)}

    def test_another_addresss_row_is_left(self, aws, watermarks, worker_context):
        _count(aws, watermarks, ADDRESS, 0)
        _count(aws, watermarks, OTHER, 0)

        _erase(aws, worker_context)

        assert _sources(watermarks) == {_row(OTHER, 0)}

    def test_the_domains_shared_bucket_is_left(self, aws, watermarks, worker_context):
        _count(aws, watermarks, 'domain:example.com', 0)

        _erase(aws, worker_context)

        assert _sources(watermarks) == {_row('domain:example.com', 0)}

    def test_the_rows_no_address_leads_to_are_left_to_their_ttl(self, aws, watermarks, worker_context):
        state = _state(aws, watermarks, days_ago(0))
        state.record_forward('a' * 64, 'item-1', 'example.com')
        state.remember_content(ADDRESS, 'b' * 64, 'thread-1')
        state.remember_subject('pricing feedback', 'example.com', 'thread-1')
        state.bump_thread('thread-1', 'messages', 'b' * 64)
        state.mark_message('item-1')
        before = _sources(watermarks)

        _erase(aws, worker_context)

        assert _sources(watermarks) == before
        assert {source.split('#')[1] for source in before} == {'forward', 'content', 'subject', 'thread', 'message'}


class TestTheWorkspacesSenderRows:
    def test_a_listed_workspaces_rows_are_deleted(self, aws, watermarks, worker_context):
        for ws, name in ((WS, 'Alpha'), (WS_TWO, 'Beta')):
            _list_workspace(aws, ws, name)
        rows = _in_window(aws, watermarks, ADDRESS, WS) | _in_window(aws, watermarks, ADDRESS, WS_TWO)

        _erase(aws, worker_context)

        assert _sources(watermarks) & rows == set()

    def test_their_directory_rows_are_deleted_and_another_addresss_kept(self, aws, watermarks, worker_context):
        _list_workspace(aws, WS, 'Alpha')
        _in_window(aws, watermarks, ADDRESS, WS)
        _count(aws, watermarks, OTHER, 0, WS)

        _erase(aws, worker_context)

        assert _directory(aws, WS) == {f'email_intake#{_tail(OTHER, 0)}'}

    def test_a_directory_row_older_than_the_counter_window_is_deleted(self, aws, watermarks, worker_context):
        """Days 6 to 8 back: the counter rows are past their window (left to their ttl), their directory rows are not
        (put again at every count, ``DIRECTORY_MARGIN`` later): deleted."""
        _list_workspace(aws, WS, 'Alpha')
        for back in (6, 7, 8):
            _count(aws, watermarks, ADDRESS, back, WS)

        _erase(aws, worker_context)

        assert _directory(aws, WS) == set()

    def test_the_counter_rows_window_is_unchanged_by_the_directorys(self, aws, watermarks, worker_context):
        _list_workspace(aws, WS, 'Alpha')
        for back in (6, 7, 8):
            _count(aws, watermarks, ADDRESS, back, WS)

        _erase(aws, worker_context)

        assert _sources(watermarks) == {_row(ADDRESS, back, WS) for back in (6, 7, 8)}

    def test_a_directory_row_past_its_own_window_is_left(self, aws, watermarks, worker_context):
        _list_workspace(aws, WS, 'Alpha')
        _count(aws, watermarks, ADDRESS, 9, WS)

        _erase(aws, worker_context)

        assert _directory(aws, WS) == {f'email_intake#{_tail(ADDRESS, 9)}'}

    def test_the_migrating_defaults_copy_is_deleted(self, aws, watermarks, worker_context):
        default = _default(aws)
        rows = _in_window(aws, watermarks, ADDRESS, default)

        _erase(aws, worker_context)

        assert _sources(watermarks) & rows == set()
        assert _directory(aws, default) == set()

    def test_a_listing_of_before_the_upgrade_goes_too_and_no_other_listing_row_does(self, aws, watermarks,
                                                                                   worker_context):
        """8.00.00, G164: a sender's row listed in the watermarks' listing before the upgrade (still there until its
        ``ttl``) is deleted with the senders' own; another address's and another plugin's listing rows stay."""
        from shared.email_intake_keys import legacy_sender_directory_key

        _list_workspace(aws, WS, 'Alpha')
        scope = WorkspaceScope(WS)
        for bucket, back in ((ADDRESS, 0), (ADDRESS, 8), (OTHER, 0)):
            aws['aggregates'].put_item(Item=legacy_sender_directory_key(bucket, days_ago(back), scope))
        aws['aggregates'].put_item(Item={'pk': f'WS#{WS}#WATERMARK_KEYS', 'sk': 'webscraper#last_id'})

        _erase(aws, worker_context)

        assert _directory(aws, WS, 'WATERMARK_KEYS') == {f'email_intake#{_tail(OTHER, 0)}', 'webscraper#last_id'}

    def test_a_workspaces_own_job_reaches_its_own_rows_only(self, aws, watermarks, worker_context):
        for ws, name in ((WS, 'Alpha'), (WS_TWO, 'Beta')):
            _list_workspace(aws, ws, name)
        _count(aws, watermarks, ADDRESS, 0)
        _count(aws, watermarks, ADDRESS, 0, WS)
        _count(aws, watermarks, ADDRESS, 0, WS_TWO)

        handler.handle_event(_named_job(aws, 'email', ADDRESS), worker_context)

        assert _sources(watermarks) == {_row(ADDRESS, 0), _row(ADDRESS, 0, WS_TWO)}
        assert _named_job_row(aws)[COUNTER] == 1


class TestWhenThePhaseApplies:
    def test_without_voc_watermarks_nothing_is_deleted(self, aws, watermarks, worker_context):
        _count(aws, watermarks, ADDRESS, 0)

        with patch.object(handler, 'EMAIL_SENDERS_TABLE', ''):
            result = _erase(aws, worker_context)

        assert result['status'] == 'completed'
        assert _sources(watermarks) == {_row(ADDRESS, 0)}

    @pytest.mark.parametrize(('field', 'value', 'source'), [('author', ADDRESS, None), ('email', ADDRESS, 'web')])
    def test_an_erasure_not_by_email_or_of_one_source_deletes_nothing(self, aws, watermarks, worker_context, field,
                                                                      value, source):
        _count(aws, watermarks, ADDRESS, 0)

        _erase(aws, worker_context, value, field, source=source)

        assert _sources(watermarks) == {_row(ADDRESS, 0)}


class TestWhatTheValueNames:
    def test_a_value_with_no_at_sign_deletes_nothing(self, aws, watermarks, worker_context):
        """A bucket keyed on the very value typed (``nobody``): read as no address, never hashed and deleted."""
        _count(aws, watermarks, 'nobody', 0)

        result = _erase(aws, worker_context, 'nobody')

        assert result['status'] == 'completed'
        assert _sources(watermarks) == {_row('nobody', 0)}

    def test_a_value_naming_a_domains_bucket_deletes_nothing(self, aws, watermarks, worker_context):
        """``domain:example.com`` is everyone's at that domain: the exact bucket typed is still left."""
        _count(aws, watermarks, 'domain:example.com', 0)

        _erase(aws, worker_context, 'domain:example.com')

        assert _sources(watermarks) == {_row('domain:example.com', 0)}


#: A second job of the same address (a rerun).
RERUN_JOB: Final = 'er_00000000c0df'


def _throttled_third_delete() -> Any:
    """``email_senders.table_view`` whose voc-watermarks view refuses its third DeleteItem (a throttle)."""
    real = email_senders.table_view
    calls = {'deletes': 0}

    class Failing:
        def __init__(self, view: Any) -> None:
            self._view = view

        def delete_item(self, key: dict[str, str], **kwargs: Any) -> dict:
            calls['deletes'] += 1
            if calls['deletes'] == 3:
                raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow'}},
                                  'DeleteItem')
            return self._view.delete_item(key, **kwargs)

    def view(scope: Any, table: Any, key: str = 'pk') -> Any:
        built = real(scope, table, key)
        return Failing(built) if key == 'source' else built

    return view


class TestAFailedDelete:
    def test_a_delete_that_fails_fails_the_job_with_only_the_deleted_rows_counted(self, aws, watermarks,
                                                                                worker_context):
        rows = _in_window(aws, watermarks, ADDRESS)

        with patch.object(email_senders, 'table_view', _throttled_third_delete()):
            result = _erase(aws, worker_context)

        job, _audit = erasure_rows(aws, JOB_ID)
        assert (result['status'], job['status'], job.get(COUNTER)) == ('failed', 'failed', 2)
        assert len(_sources(watermarks) & rows) == 4

    def test_a_rerun_after_the_failure_deletes_the_rest(self, aws, watermarks, worker_context):
        rows = _in_window(aws, watermarks, ADDRESS)
        with patch.object(email_senders, 'table_view', _throttled_third_delete()):
            _erase(aws, worker_context)

        result = handler.handle_event(erasure_job(aws, RERUN_JOB, 'email', ADDRESS, legal_basis=BASIS), worker_context)

        rerun = aws['aggregates'].get_item(Key={'pk': 'JOB#erasure', 'sk': RERUN_JOB})['Item']
        assert (result['status'], rerun.get(COUNTER)) == ('completed', 4)
        assert _sources(watermarks) & rows == set()


class TestTheCounts:
    def test_the_job_and_audit_rows_count_the_rows_that_existed(self, aws, watermarks, worker_context):
        _list_workspace(aws, WS, 'Alpha')
        for back in (0, 2, 5):
            _count(aws, watermarks, ADDRESS, back)
        for back in (1, 4):
            _count(aws, watermarks, ADDRESS, back, WS)

        result = _erase(aws, worker_context)

        job, audit = erasure_rows(aws, JOB_ID)
        assert (result.get(COUNTER), job.get(COUNTER), audit.get(COUNTER)) == (5, 5, 5)


class TestTheGrants:
    """Lockstep with lib/stacks/retention-email-senders.ts, whose partitions retention-worker.ts's key-pinned deletes
    name: they name the keys the phase deletes."""

    SOURCE: Final = Path(__file__).resolve().parents[4] / 'lib' / 'stacks' / 'retention-email-senders.ts'
    #: The worker's ``WORKSPACE_ID_PATTERN`` (lib/stacks/core-buckets.ts): ``ws_`` and 26 single characters.
    ONE_ID: Final = 'ws_' + '?' * 26

    def _patterns(self, constant: str) -> list[str]:
        found = re.search(rf'export const {constant} = \[([^\]]*)\]', self.SOURCE.read_text(encoding='utf-8'))
        assert found is not None, constant
        return [each.replace('${WORKSPACE_ID_PATTERN}', self.ONE_ID)
                for each in re.findall(r"['`]([^'`]+)['`]", found.group(1))]

    def test_the_watermarks_delete_names_the_deployments_and_a_workspaces_sender_rows(self):
        from shared.email_intake_keys import sender_row_key

        patterns = self._patterns('EMAIL_SENDER_PARTITIONS')
        for scope in (None, WorkspaceScope(WS)):
            key = sender_row_key(ADDRESS, days_ago(0), scope)['source']
            assert [fnmatch.fnmatchcase(key, pattern) for pattern in patterns].count(True) == 1, key

    def test_the_aggregates_delete_names_a_workspaces_directory_partitions(self):
        """The senders' own listing (8.00.00), and the watermarks' one rows of before the upgrade are in."""
        from shared.email_intake_keys import legacy_sender_directory_key, sender_directory_key

        scope = WorkspaceScope(WS)
        new = sender_directory_key(ADDRESS, days_ago(0), scope)['pk']
        legacy = legacy_sender_directory_key(ADDRESS, days_ago(0), scope)['pk']
        assert [fnmatch.fnmatchcase(new, pattern) for pattern in self._patterns('SENDER_DIRECTORY_PARTITIONS')] == [True]
        assert [fnmatch.fnmatchcase(legacy, pattern)
                for pattern in self._patterns('WATERMARK_DIRECTORY_PARTITIONS')] == [True]
        assert not any(fnmatch.fnmatchcase(new, pattern) for pattern in self._patterns('WATERMARK_DIRECTORY_PARTITIONS'))


class TestAHandOver:
    def test_a_hand_over_mid_listing_resumes_at_the_next_workspace(self, aws, watermarks, worker_context,
                                                                   invoke_mock):
        """Each phase hands over after every step (``MAX_PAGES`` 1): the sender phase's hand-over after the first
        listed workspace names the second only, the first's rows already gone and the second's still there."""
        for ws, name in ((WS, 'Alpha'), (WS_TWO, 'Beta')):
            _list_workspace(aws, ws, name)
        first, second = _in_window(aws, watermarks, ADDRESS, WS), _in_window(aws, watermarks, ADDRESS, WS_TWO)
        seen: list[tuple[bool, bool]] = []

        event: dict[str, Any] = erasure_job(aws, JOB_ID, 'email', ADDRESS, legal_basis=BASIS)
        result: dict = {}
        with patch.object(handler, 'MAX_PAGES', 1):
            for _invocation in range(200):
                result = handler.handle_event(event, worker_context)
                if result['status'] != 'continued':
                    break
                event = invoke_mock.call_args.args[1]
                if event.get('phase') == 'email_senders' and (event.get('cursor') or {}).get('ws') == [WS_TWO]:
                    left = _sources(watermarks)
                    seen.append((bool(left & first), second <= left))

        assert result['status'] == 'completed'
        assert seen == [(False, True)]
        assert _sources(watermarks) & (first | second) == set()

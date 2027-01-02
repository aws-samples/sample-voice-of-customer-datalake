"""``scripts/workspaces/migrate_default.py``: 3h-M1's dry run, M1a and M1b-1 (docs/multi-workspace.md, "The
migration into `default`"). It changes nothing; it reports each precondition it checks, refuses on each it cannot check yet, and is
ready only when every one passed.

The decision over injected readers (no AWS), and the readers against moto (DynamoDB) or stubs (CloudFormation, SQS,
Lambda). The script is loaded by path.
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterator, Mapping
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
from shared.test.clock import held_now
from shared.test.moto_tables import (
    create_pk_sk_table,
    create_projects_table_with_type_index,
    create_table_with_gsi1,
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


def _processing_at(script, depths: Iterator[int]) -> Callable[[], dict[str, Any]]:
    """The queues' depths, each read: every failure queue empty, voc-processing at the next of ``depths``."""
    return lambda: {**{_queue(name): 0 for name in script.FAILURE_QUEUES}, _queue('voc-processing'): next(depths)}


def _dry_run_waiting(script, readers: Any, wait: int) -> dict[str, Any]:
    """The dry run at ``NOW`` waiting up to ``wait`` seconds for quiet, on a clock that never moves and never
    sleeping."""
    return script.run_dry_run(readers, version=VERSION, clean=True, not_yet=[], now=lambda: NOW, wait=wait,
                              clock=lambda: 0.0, sleep=lambda _seconds: None)


def _readers_with_the_api(script, deployment: Any) -> tuple[list[dict[str, Any]], Any]:
    """The ``b`` deployment's core, ingestion and API stacks' resources, and the readers ``readers_for`` wires to
    them."""
    core = deployment._pages('b-VocCoreStack')[0]['StackResourceSummaries']
    resources = [summary for name in ('b-VocCoreStack', 'b-VocIngestionStack', 'b-VocApiStack')
                 for summary in deployment._pages(name)[0]['StackResourceSummaries']]
    return resources, script.readers_for(deployment, resources, script.table_names(core), 'b',
                                         script.family_table_names(core))


def _waited_on(script, work: list[dict[str, Any]], depths: list[int], wait: int) -> dict[str, Any]:
    """``_dry_run_waiting`` on readers whose work kinds read as ``work``, one reading a sample, and whose
    voc-processing queue reads as ``depths`` in turn."""
    answers = iter(work)
    readers = _readers(script, work=lambda _pages, _kinds: next(answers),
                       queue_depths=_processing_at(script, iter(depths)))
    return _dry_run_waiting(script, readers, wait)


def _readers(script, **override: Any):
    """Readers on which every check this part makes passes."""
    answers: dict[str, Any] = {
        's0_outcome': lambda: {'status': 'passed', 'reason': None},
        's0_gap': lambda: None,
        'deployed_versions': lambda: {'voc-a': VERSION, 'voc-b': VERSION, 'voc-c': None},
        'slug_holder': lambda _slug: None,
        'workspace_meta': lambda _ws: None,
        'claims': lambda _page, _pages, _own: (0, []),
        'retention_state': lambda: 'stripped',
        'projects_ttl': lambda: TTL_ON,
        'queue_depths': lambda: {**{_queue(name): 0 for name in script.FAILURE_QUEUES}, _queue('voc-processing'): 0},
        # a row of a family an M2 step copies (``families.STEPPED``): one with no step yet refuses precondition 2
        'family_rows': lambda _pages: [script.families.Row('voc-aggregates', 'SETTINGS#brand', 'config')],
        'work': lambda _pages, kinds: dict.fromkeys(kinds, 0),
        'schedules': lambda _pages: [script.quiet.Schedule('RetentionSchedule', False)],
        'prefixes': lambda _pages: {'raw/': script.quiet.PrefixCount('moves', current=1)},
        'pool': lambda _pages: script.people.People({'admins': frozenset({'sub-a'}), 'users': frozenset({'sub-u'})},
                                                    {'sub-a': True, 'sub-u': True}),
        'owns_rows': lambda _sub: False,
        'project_people': lambda _pages: [('proj_1', frozenset({'sub-a'}))],
        'tokens': lambda _pages: [],
        'links': lambda _pages: [],
        'deleted_links': lambda _pages: {},
        'forms': lambda _pages: [],
        'webhook_plugins': lambda: ['github_issues'],
        'deliveries': lambda _plugin: 0,
        'lock_holder': lambda: None,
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
        'release', 's0_switch_check', 'not_yet_empty', 's12a', 'default_slug', 'no_project_claims', 'queues_empty',
        'quiescence_work', 'schedules', 'migration_lock', 'erasure_migrating', 'retention_home_stripped',
        'projects_ttl_on', 'families_placed',
        'families_have_workspace_forms',
        's3_prefixes', 'members', 'tokens_and_grants', 'review_links_and_forms', 'no_deleted_project_links',
        'webhook_senders',
        'public_senders_retry', 'freeze_estimate', 'stream_consumers_skip']


def test_the_wait_samples_again_only_the_work_still_busy_and_judges_the_last_sample(script):
    """``--wait``: each kind of work is read until it reads zero (a quiet whole-table Scan is not repeated), the
    queues every time, and the checks judge the last sample."""
    read: list[list[str]] = []
    answers = iter([{**dict.fromkeys(script.quiet.WORK, 0), 'jobs': 2, 'runs': None}, {'jobs': 1, 'runs': 0},
                    {'jobs': 0}, dict.fromkeys(script.quiet.WORK, 0)])

    def work(_pages, kinds):
        read.append(list(kinds))
        return next(answers)

    now, slept = [0.0], []

    def sleep(seconds):
        slept.append(seconds)
        now[0] += seconds

    report = script.run_dry_run(_readers(script, work=work), version=VERSION, clean=True, not_yet=[], now=lambda: NOW,
                                wait=300, clock=lambda: now[0], sleep=sleep)
    # quiet on the third sample's earlier zeros, so every kind is read once more before quiet is judged
    assert read == [list(script.quiet.WORK), ['jobs', 'runs'], ['jobs'], list(script.quiet.WORK)]
    assert slept == [script.WAIT_INTERVAL, script.WAIT_INTERVAL]
    assert _check(report, 'quiescence_work')['passed'] is True
    assert _check(report, 'quiescence_work')['detail'].endswith('(the last of 3 samples)')
    assert 'the last of 3 samples' in _check(report, 'queues_empty')['detail']


def test_a_job_that_starts_while_the_queues_drain_is_never_judged_quiet_on_its_old_zero(script):
    """The queue is busy, then empty; meanwhile a job starts. The sample that looks quiet on the jobs' earlier zero
    reads every kind again, finds the job, and the wait goes on."""
    zeros = dict.fromkeys(script.quiet.WORK, 0)
    answers = [zeros, {**zeros, 'jobs': 1}, {'jobs': 1}, {**zeros, 'jobs': 1}]  # the last: the end's reading
    # voc-processing's depths: the second sample and the end each read the queues again after their work
    report = _waited_on(script, answers, [4, 0, 0, 0, 0], 60)
    work = _check(report, 'quiescence_work')
    assert (work['passed'], work['detail']) == (False, 'running: jobs: 1 (the last of 3 samples)')


@pytest.mark.parametrize(('text', 'seconds'), [('0', 0), ('30', 30), ('3600', 3600)])
def test_the_wait_takes_whole_seconds_up_to_an_hour(script, text, seconds):
    assert script.wait_seconds(text) == seconds
    assert script.parse_args(['--wait', text]).wait == seconds


@pytest.mark.parametrize('text', ['-1', '3601', 'soon', '1.5'])
def test_a_wait_out_of_its_range_is_refused_in_a_line(script, text):
    with pytest.raises(argparse.ArgumentTypeError, match='whole seconds, 0 to 3600'):
        script.wait_seconds(text)


@pytest.mark.usefixtures('deployment')
def test_main_passes_its_wait_to_the_run(script, monkeypatch, tmp_path):
    seen: dict[str, Any] = {}
    real = script.run_dry_run

    def run(*args, **kwargs):
        seen['wait'] = kwargs.get('wait')
        return real(*args, **{**kwargs, 'wait': 0})

    monkeypatch.setattr(script, 'run_dry_run', run)
    monkeypatch.setattr(script.s0.backfill, 'link_writers', lambda _cfn, _lambda, _stack: [])
    script.main(['--prefix', 'b', '--report', str(tmp_path / 'm1.json'), '--wait', '90'])
    assert seen == {'wait': 90}


def test_a_reading_past_its_cap_refuses_its_check_never_the_whole_run(script):
    def capped(*_args):
        raise script.quiet.CapReached('more than 2 pages of a schedule group')

    assert script.schedules_check(capped, 2) == script.Check(
        6, 'schedules', False, 'not listed: more than 2 pages of a schedule group: raise --max-pages')
    check, counts = script.prefixes_check(capped, 2)
    assert (check.passed, check.detail, counts) == (
        False, 'not counted: more than 2 pages of a schedule group: raise --max-pages', None)
    assert script.prefixes_block(None) == {}
    assert script.work_counts({'jobs': lambda: 3, 'runs': capped}) == {'jobs': 3, 'runs': None}


@pytest.mark.parametrize(('found', 'matches'), [
    ('FeedbackTable1A2B3C4D', True), ('FeedbackTableOld1A2B3C4D', False), ('FeedbackTable1A2B', False),
    ('FeedbackTable1a2b3c4d', False), ('FeedbackTable', False), ('XFeedbackTable1A2B3C4D', False),
    ('FeedbackTable1A2B3C4DX', False), ('FeedbackTable1A2B3C4D5E6F7A8B', False)])
def test_a_logical_id_is_matched_exactly_never_by_its_start(script, found, matches):
    assert script.is_logical(found, 'FeedbackTable') is matches


def test_a_bucket_missing_from_the_stacks_is_a_setup_error_named(script):
    found = [{'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'RawDataBucketA1B2C3D4', 'PhysicalResourceId': 'r'}]
    with pytest.raises(script.SetupError, match='no S3ImportBucket in the stacks'):
        script.bucket_names(found)
    both = [*found, {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'S3ImportBucketB2C3D4E5',
                     'PhysicalResourceId': 'i'}]
    assert script.bucket_names(both) == {'raw': 'r', 'import': 'i'}  # the blocker buckets: not deployed, not read
    mail = {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'InboundEmailBucketC3D4E5F6',
            'PhysicalResourceId': 'm'}
    assert script.bucket_names([*both, mail]) == {'raw': 'r', 'import': 'i', 'inbound email': 'm'}
    engineering = {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'EngineeringWorkspaceBucketD4E5F6A7',
                   'PhysicalResourceId': 'e'}
    assert script.bucket_names([*both, mail, engineering]) == {
        'raw': 'r', 'import': 'i', 'inbound email': 'm', 'engineering workspace': 'e'}


def test_a_message_left_by_work_that_ended_during_the_re_read_is_never_judged_quiet(script):
    """Every kind reads zero again, but the work that ended meanwhile left a message: the queues read after the
    re-read find it, and the sample refuses."""
    zeros = dict.fromkeys(script.quiet.WORK, 0)
    answers = [{**zeros, 'jobs': 1}, {'jobs': 0}, zeros, zeros]  # a job ends between the first two samples
    report = _waited_on(script, answers, [0, 0, 2, 2], 30)  # the last depth: the end's reading, after its work
    assert _check(report, 'queues_empty')['passed'] is False
    assert 'voc-processing' in _check(report, 'queues_empty')['detail']


def test_a_single_earlier_zero_is_read_again_before_quiet_is_judged(script):
    """Nine kinds busy and one at zero; then the nine read zero: the one earlier zero is read again, and it is now 1."""
    kinds = script.quiet.WORK
    first = {kind: (0 if kind == kinds[0] else 1) for kind in kinds}
    answers = iter([first, dict.fromkeys(kinds[1:], 0), {**dict.fromkeys(kinds, 0), kinds[0]: 1},
                    {**dict.fromkeys(kinds, 0), kinds[0]: 1}])  # the last: the end's fresh reading
    readers = _readers(script, work=lambda _pages, _kinds: next(answers))
    report = _dry_run_waiting(script, readers, 30)
    assert _check(report, 'quiescence_work')['detail'].startswith(f'running: {kinds[0]}: 1')


def test_a_wait_that_runs_out_reports_every_kind_as_read_at_its_end(script):
    """The queue stays busy to the end: the report's work row is a fresh reading of every kind, not an earlier zero
    (a job started while the wait ran is found)."""
    zeros = dict.fromkeys(script.quiet.WORK, 0)
    reads: list[list[str]] = []
    answers = iter([zeros, {**zeros, 'jobs': 1}])

    def work(_pages, kinds):
        reads.append(list(kinds))
        return next(answers)

    readers = _readers(script, work=work, queue_depths=_processing_at(script, itertools.repeat(3)))
    report = _dry_run_waiting(script, readers, 30)
    assert reads == [list(script.quiet.WORK), list(script.quiet.WORK)]  # the second sample read nothing; the end did
    assert _check(report, 'quiescence_work')['detail'].startswith('running: jobs: 1')


def test_a_job_that_ends_during_the_end_of_wait_reading_leaves_its_message_found(script):
    """Busy through the wait; at its end the job is gone but left five messages: the queues read after the work find
    them, so neither check passes."""
    zeros = dict.fromkeys(script.quiet.WORK, 0)
    report = _waited_on(script, [{**zeros, 'jobs': 1}, {'jobs': 1}, zeros], [0, 0, 5], 30)
    assert _check(report, 'queues_empty')['passed'] is False
    assert _check(report, 'quiescence_work')['passed'] is True  # the work is gone: its message is what remains


def test_a_reading_that_could_not_be_made_stays_not_read(script):
    """An unprocessed batch key or a state machine not in the stacks reads None: work_counts keeps it None."""
    assert script.work_counts({'product_extracts': lambda: None, 'jobs': lambda: 0}) == {
        'product_extracts': None, 'jobs': 0}


def test_an_unlisted_raw_prefix_and_the_raw_root_refuse_through_the_counts(script):
    s3 = MagicMock()
    s3.list_object_versions.side_effect = lambda **call: (
        ({'CommonPrefixes': [{'Prefix': 'newthing/'}], 'Versions': [{'Key': 'loose', 'IsLatest': True}],
          'IsTruncated': False} if call['Bucket'] == 'raw' else {'IsTruncated': False})
        if call.get('Delimiter') else {'Versions': [{'Key': 'newthing/x', 'IsLatest': True}], 'IsTruncated': False})
    counts = script.object_counts(s3, {'raw': 'raw', 'import': 'imp'}, 5)
    assert (counts['<other prefixes>'].kind, counts['(root)'].kind) == ('unplaced', 'unplaced')
    assert script.prefixes_check(lambda _pages: counts, 5)[0].passed is False


def test_the_import_buckets_counts_come_from_the_import_bucket(script):
    s3 = MagicMock()
    s3.list_object_versions.side_effect = lambda **call: (
        {'CommonPrefixes': [{'Prefix': 'processed/'}] if call['Bucket'] == 'imp' else [], 'IsTruncated': False}
        if call.get('Delimiter') else {'Versions': [{'Key': 'processed/x', 'IsLatest': True}], 'IsTruncated': False})
    counts = script.object_counts(s3, {'raw': 'raw', 'import': 'imp'}, 5)
    assert counts['import:processed/'].current == 1


@pytest.mark.parametrize(('rules', 'kind', 'passed'), [
    ([{'Status': 'Enabled', 'Prefix': 'engineering/cache/', 'Expiration': {'Days': 30},
       'NoncurrentVersionExpiration': {'NoncurrentDays': 1}}], 'ttl', True),
    ([], 'blocker', False),  # the engineering agents turned off: the rule is gone, the cache stays
])
def test_the_raw_buckets_cache_counts_as_expiring_only_while_its_rule_is_there(script, rules, kind, passed):
    s3 = MagicMock()
    s3.list_object_versions.side_effect = lambda **call: (
        {'CommonPrefixes': [{'Prefix': 'engineering/'}] if call['Bucket'] == 'raw' else [], 'IsTruncated': False}
        if call.get('Delimiter') else
        {'Versions': [{'Key': 'engineering/cache/c1/abc/g1/READY', 'IsLatest': True}], 'IsTruncated': False})
    s3.get_bucket_lifecycle_configuration.return_value = {'Rules': rules}
    counts = script.object_counts(s3, {'raw': 'raw', 'import': 'imp'}, 5)
    assert counts['engineering/cache/'].kind == kind
    assert script.prefixes_check(lambda _pages: counts, 5)[0].passed is passed
    assert s3.get_bucket_lifecycle_configuration.call_args.kwargs == {'Bucket': 'raw'}
    # a blocker or left to its expiry: never shown as waiting for an M2 step
    assert 'awaiting_step' not in script.prefixes_block(counts)['engineering/cache/']


def test_no_cache_reads_no_lifecycle(script):
    s3 = MagicMock()
    s3.list_object_versions.return_value = {'IsTruncated': False}
    script.object_counts(s3, {'raw': 'raw', 'import': 'imp'}, 5)
    s3.get_bucket_lifecycle_configuration.assert_not_called()


def test_a_wait_past_an_hour_is_refused_by_the_parser(script):
    with pytest.raises(SystemExit):
        script.parse_args(['--wait', '999999'])


def test_a_kind_of_work_not_read_refuses_the_run_never_reads_quiet(script):
    readers = _readers(script, work=lambda _pages, kinds: {**dict.fromkeys(kinds, 0), 'runs': None})
    work = _check(_run(script, readers), 'quiescence_work')
    assert (work['passed'], work['detail']) == (False, 'not read: runs')


def test_the_blocker_buckets_deployed_are_counted_and_refuse(script):
    s3 = MagicMock()
    s3.list_object_versions.side_effect = lambda **call: (
        {'CommonPrefixes': [], 'IsTruncated': False, 'Versions': [{'Key': 'x', 'IsLatest': True}]}
        if call.get('Delimiter') else {'IsTruncated': False})
    counts = script.object_counts(s3, {'raw': 'r', 'import': 'i', 'inbound email': 'm'}, 5)
    assert counts['inbound email:'].current == 1
    assert script.prefixes_check(lambda _pages: counts, 5)[0].passed is False


def test_the_engineering_bucket_is_counted_by_key_and_its_stepped_prefix_passes(script):
    """3g3-c Option A: the engineering workspace bucket's ``ws/default/`` objects move (E2's step copies them) and a
    workspace's own copies are shown, kept, so the bucket passes ``s3_prefixes``; an object anywhere else in it still
    refuses, as unplaced. It is never counted whole, a blocker's, as the inbound mail's bucket is."""
    def listing(stray: bool):
        def answer(**call):
            if call.get('Bucket') == 'e':
                keys = ['ws/default/runs/r1/manifest.json', 'ws/ws_01HZY5W2X3C4V5B6N7M8K9J0H1/runs/r1/manifest.json',
                        *(['elsewhere/x'] if stray else [])]
                return {'IsTruncated': False, 'Versions': [{'Key': key, 'IsLatest': True} for key in keys]}
            return {'CommonPrefixes': [], 'IsTruncated': False} if call.get('Delimiter') else {'IsTruncated': False}
        return answer

    for stray, passed in ((False, True), (True, False)):
        s3 = MagicMock()
        s3.list_object_versions.side_effect = listing(stray)
        counts = script.object_counts(s3, {'raw': 'r', 'import': 'i', 'engineering workspace': 'e'}, 5)
        assert counts['engineering workspace:ws/default/'].current == 1
        assert counts['engineering workspace:ws/<workspace ids>/'].kind == 'kept'
        assert script.quiet.ENGINEERING_BUCKET + ':' not in counts  # never the blocker's whole count
        assert script.prefixes_check(lambda _pages, found=counts: found, 5)[0].passed is passed


def test_the_blocker_buckets_are_the_stacks_own(script):
    stacks = repo_root() / 'lib' / 'stacks'
    sources = (stacks / 'email-intake.ts').read_text('utf-8') + (stacks / 'core-buckets.ts').read_text('utf-8')
    for logical in script.quiet.BLOCKER_BUCKETS.values():
        assert f"'{logical}'" in sources


def test_no_sub_reaches_the_report_or_the_summary_whatever_the_people_tokens_and_projects(script):
    """Members, outsiders owning rows, live tokens owned by outsiders, projects naming them: the report and the
    summary count them and hold none of their subs."""
    subs = ('sub-secret-admin', 'sub-secret-out', 'sub-secret-editor')
    pool = script.people.People({'admins': frozenset({subs[0]}), 'users': frozenset({subs[2]})},
                                dict.fromkeys(subs, True))
    later = (NOW + timedelta(days=5)).isoformat()
    readers = _readers(
        script, pool=lambda _pages: pool, owns_rows=lambda sub: sub == subs[1],
        project_people=lambda _pages: [('proj_1', frozenset(subs))],
        tokens=lambda _pages: [{'created_by': sub, 'expires_at': later, 'secret_hash': True, 'project_id': 'proj_1'}
                               for sub in subs])
    report = _run(script, readers)
    written = json.dumps(report) + script.summary(report)
    assert all(sub not in written for sub in subs)
    assert _check(report, 'members')['passed'] is False  # an outsider owns rows: refused, counted


def test_nothing_the_people_readers_hold_is_printed(script, capsys):
    """The process's own output too: no sub, no review link id, whatever the checks do with them."""
    share = 'shr_' + 'c' * 32
    pool = script.people.People({'admins': frozenset({'sub-secret-admin'})}, {'sub-secret-admin': True})
    later = int((NOW + timedelta(days=5)).timestamp())
    readers = _readers(script, pool=lambda _pages: pool,
                       links=lambda _pages: [{'pk': f'DOCSHARE#{share}', 'expires_at_epoch': later}])
    report = _run(script, readers)  # anything the checks print is captured
    printed = capsys.readouterr()
    seen = printed.out + printed.err + script.summary(report) + json.dumps(report)
    assert share not in seen
    assert 'sub-secret-admin' not in seen


def test_the_report_names_only_the_first_ten_projects_and_counts_them_all(script):
    pool = script.people.People({'admins': frozenset({'sub-a'})}, {'sub-a': True})
    projects = [(f'proj_{index:02d}', frozenset({'sub-gone'})) for index in range(12)]
    readers = _readers(script, pool=lambda _pages: pool, project_people=lambda _pages: projects)
    check_row, _members, block = script.members_check(readers, 5)
    assert block['projects_naming_non_members'] == 12
    assert block['first_projects'] == [f'proj_{index:02d}' for index in range(script.FIRST_IDS)]
    assert 'proj_09' in check_row.detail  # the detail names the same first ten, no more
    assert 'proj_10' not in check_row.detail


def test_with_no_project_naming_a_non_member_the_detail_names_none(script):
    pool = script.people.People({'admins': frozenset({'sub-a'})}, {'sub-a': True})
    readers = _readers(script, pool=lambda _pages: pool,
                       project_people=lambda _pages: [('proj_1', frozenset({'sub-a'}))])
    check_row, _members, _block = script.members_check(readers, 5)
    assert 'the first:' not in check_row.detail
    assert 'invite them' not in check_row.detail


def test_an_account_in_neither_group_is_never_counted_a_member_for_projects_or_tokens(script):
    """The members to be are the groups' own, never every account: an outsider who owns a project or a token is
    counted as someone who will not be a member, in both counts."""
    pool = script.people.People({'admins': frozenset({'sub-a'})}, {'sub-a': True, 'sub-out': True})
    later = (NOW + timedelta(days=5)).isoformat()
    readers = _readers(script, pool=lambda _pages: pool,
                       project_people=lambda _pages: [('proj_1', frozenset({'sub-out'}))],
                       tokens=lambda _pages: [{'created_by': 'sub-out', 'expires_at': later, 'secret_hash': True}])
    _check_row, members, block = script.members_check(readers, 5)
    assert members == frozenset({'sub-a'})
    assert (block['projects_naming_non_members'], block['first_projects']) == (1, ['proj_1'])
    _tokens, counts = script.tokens_check(readers, 5, members, NOW)
    assert counts['tokens']['owner_not_member'] == 1


def test_with_every_precondition_checked_and_passing_it_is_ready(script):
    """Nothing is left declared or unbuilt (2's family_forms left with its tie in 3g3-c slice 2b:
    test_migrate_default_engineering_tie.py; 6's job runs since 7.425.00), so a deployment whose every reader passes is
    ready, and no check refuses as not checked."""
    report = _run(script, _readers(script))
    assert (report['status'], script.exit_code(report)) == ('ready', 0)
    failed = [check['name'] for check in report['checks'] if not check['passed']]
    assert failed == [name for _number, name, _why in script.DECLARED] + [name for _n, name in script.NOT_BUILT] == []
    assert script.DECLARED == ()
    assert _check(report, 's12a')['passed'] is True  # 3: S12a's parts, its agent part too, judged from the checkout
    assert _check(report, 'stream_consumers_skip')['passed'] is True  # 0: the consumers skip (7.318.00)
    assert _check(report, 'migration_lock')['passed'] is True  # 7: built, and free here (7.316.00)
    assert _check(report, 'erasure_migrating')['passed'] is True  # 8: judged from the checkout since 7.315.00
    # M1b-3 built the last six parts of M1: nothing of it is left refusing as not checked.
    assert script.NOT_BUILT == ()
    assert script.not_built_checks() == []


@pytest.mark.parametrize(('override', 'name', 'detail'), [
    ({'s0_outcome': lambda: {'status': 'refused', 'reason': 'not_backfilled'}}, 's0_switch_check',
     'refused (not_backfilled)'),
    ({'slug_holder': lambda _slug: WS}, 'default_slug', f"the workspace {WS} holds the slug 'default'"),
    ({'claims': lambda _page, _pages, _own: (2, ['proj_1', 'proj_2'])}, 'no_project_claims',
     '2 claims, the first: proj_1'),
    ({'queue_depths': lambda: {_queue('voc-processing-dlq'): 3, _queue('voc-aggregator-stream-failures'): 0,
                               _queue('voc-memory-extract-dlq'): 0, _queue('voc-briefing-dlq'): 0,
                               _queue('voc-api-async-failures'): 0}},
     'queues_empty', f"{_shown('voc-processing-dlq')}: 3 (a failure queue)"),
    ({'retention_state': lambda: 'written'}, 'retention_home_stripped', "state 'written'"),
    ({'retention_state': lambda: None}, 'retention_home_stripped', 'the platform row is absent'),
    # (7.610.00) voc-projects' TTL: on, on ``ttl``, or M3's delta and route take a row past its ttl for an expiry
    ({'projects_ttl': lambda: {'TimeToLiveStatus': 'DISABLED'}}, 'projects_ttl_on',
     "DISABLED: deploy with -c enableProjectsTtl=true"),
    ({'projects_ttl': lambda: {'TimeToLiveStatus': 'DISABLING', 'AttributeName': 'ttl'}}, 'projects_ttl_on',
     "DISABLING: deploy with -c enableProjectsTtl=true"),
    ({'projects_ttl': lambda: {'TimeToLiveStatus': 'ENABLING', 'AttributeName': 'ttl'}}, 'projects_ttl_on',
     'ENABLING: run again once DynamoDB reads it ENABLED'),
    ({'projects_ttl': lambda: {'TimeToLiveStatus': 'ENABLED', 'AttributeName': 'expires_at'}}, 'projects_ttl_on',
     "ENABLED on 'expires_at', not on 'ttl'"),
    ({'projects_ttl': lambda: None}, 'projects_ttl_on', 'not read'),
    ({'projects_ttl': dict}, 'projects_ttl_on', 'no status read'),
], ids=['s0', 'slug', 'claims', 'queues', 'retention-written', 'retention-absent', 'ttl-off', 'ttl-disabling',
        'ttl-enabling', 'ttl-other-attribute', 'ttl-unread', 'ttl-no-status'])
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
    assert _check(report, 'erasure_migrating') == {'precondition': 8, 'name': 'erasure_migrating', 'passed': False,
                                                  'detail': 'not judged: the checkout is not the release'}
    assert _check(report, 'stream_consumers_skip') == {
        'precondition': 0, 'name': 'stream_consumers_skip', 'passed': False,
        'detail': 'not judged: the checkout is not the release'}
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


def test_m2s_dry_run_asks_no_ttl_and_is_ready_with_it_off(script, monkeypatch):
    """(7.610.00, voc-lead's 19:17) The TTL is M3's precondition: M2's steps (migrate_copy.py) run M1 without it, so a
    stack with voc-projects' TTL off still copies; asked (the default) it refuses."""
    monkeypatch.setattr(script, 'DECLARED', ())
    monkeypatch.setattr(script, 'NOT_BUILT', ())
    readers = _readers(script, projects_ttl=lambda: {'TimeToLiveStatus': 'DISABLED'})
    report = script.run_dry_run(readers, version=VERSION, clean=True, not_yet=[], now=lambda: NOW, projects_ttl=False)
    assert report['status'] == 'ready'
    assert 'projects_ttl_on' not in [check['name'] for check in report['checks']]
    assert _run(script, readers)['status'] == 'refused'


def test_wired_dry_run_hands_its_flag_on_so_m2s_wiring_asks_no_ttl(script, monkeypatch):
    """(7.610.00, voc-eval's 19:39) M2's path end to end: ``wired_dry_run(..., projects_ttl=False)`` on a reader whose
    TTL is off is ready with no ``projects_ttl_on`` row; asked, the same readers refuse."""
    import argparse

    import boto3

    monkeypatch.setattr(script, 'DECLARED', ())
    monkeypatch.setattr(script, 'NOT_BUILT', ())
    monkeypatch.setattr(boto3.session, 'Session', lambda **_options: type('Aws', (), {'region_name': 'eu-west-1'})())
    monkeypatch.setattr(script, 'checkout_commit', lambda: ('abc123', True))
    monkeypatch.setattr(script, 'checkout_version', lambda: VERSION)
    monkeypatch.setattr(script, 'handler_not_yet', dict)
    monkeypatch.setattr(script, 'read_deployment', lambda _aws, _prefix: type('Deployment', (), {
        'resources': [], 'tables': {}, 'family_tables': {}})())
    readers = _readers(script, projects_ttl=lambda: {'TimeToLiveStatus': 'DISABLED'})
    monkeypatch.setattr(script, 'readers_for', lambda *_args, **_kwargs: readers)
    options = argparse.Namespace(region='eu-west-1', prefix='', max_pages=3, wait=0)

    m2s = script.wired_dry_run(options, {}, projects_ttl=False)
    assert m2s['status'] == 'ready'
    assert 'projects_ttl_on' not in [check['name'] for check in m2s['checks']]
    asked = script.wired_dry_run(options, {})
    assert asked['status'] == 'refused'
    assert [check['name'] for check in asked['checks'] if not check['passed']] == ['projects_ttl_on']


def test_a_ttl_read_refused_is_the_error_status_never_a_refusal(script):
    """(7.610.00) The operator without dynamodb:DescribeTimeToLive on voc-projects: the dry run's error, by its code."""
    def denied():
        raise DENIED

    report = _run(script, _readers(script, projects_ttl=denied))
    assert report['status'] == 'error'
    assert report['error_code'] == 'AccessDeniedException'
    assert script.exit_code(report) == 2
    assert not any(check['name'] == 'projects_ttl_on' for check in report['checks'])   # never a refusal row


def test_an_aws_error_s0_caught_is_the_error_status_too_never_a_refusal(script):
    report = _run(script, _readers(script, s0_outcome=lambda: {'status': 'error', 'error_code': 'ThrottlingException'}))
    assert (report['status'], report['error_code'], script.exit_code(report)) == ('error', 'ThrottlingException', 2)


def test_a_bound_reached_refuses_that_check_and_keeps_every_other(script):
    def too_many(_page, _pages, _own):
        raise script.PageCapReached('more than 3 pages of voc-projects: raise --max-pages')

    report = _run(script, _readers(script, claims=too_many))
    assert report['status'] == 'refused'
    assert _check(report, 'no_project_claims') == {
        'precondition': 5, 'name': 'no_project_claims', 'passed': False,
        'detail': 'not counted: more than 3 pages of voc-projects: raise --max-pages'}
    assert len(report['checks']) == 24 + len(script.DECLARED) + len(script.NOT_BUILT)   # (7.610.00) the TTL's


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
    report = _run(script, _readers(script, slug_holder=lambda _slug: WS, lock_holder=lambda: 'migration-m2'))
    text = script.summary(report)
    assert text.splitlines()[0].startswith('refused: ')
    assert f"default_slug (precondition 4): the workspace {WS} holds the slug 'default'" in text
    assert 'migration_lock (precondition 7): held by a migration step' in text


# ── The code checks ──────────────────────────────────────────────────────────

def test_not_yet_is_the_handlers_own_map_as_this_checkout_builds_it(script):
    not_yet = script.handler_not_yet()
    assert not_yet is sys.modules['projects_handler'].NOT_YET
    entries = script.not_yet_entries(not_yet)
    assert entries == sorted(' '.join(key) for key in not_yet)
    # Since 3h-S7's card (7.398.00) no project route waits for a slice (api/test/test_project_routes_workspace.py
    # pins the map empty): the check finds nothing to refuse on.
    assert entries == []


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
    # The map as this checkout builds it, read for real: empty since 3h-S7's card (7.398.00).
    assert int(done.stdout.strip().splitlines()[-1]) == 0


def test_the_checkout_version_is_its_package_json(script, tmp_path):
    (tmp_path / 'package.json').write_text('{"name": "voc-datalake", "version": "7.279.0"}', 'utf-8')
    assert script.checkout_version(tmp_path / 'package.json') == '7.279.0'
    assert script.checkout_version() == script.checkout_version(script.PACKAGE_JSON)


def _fail_imports(monkeypatch: pytest.MonkeyPatch, refused: Any) -> None:
    """Every ``import`` that ``refused(name, args)`` names raises ImportError, the rest import as before."""
    import builtins

    real_import = builtins.__import__

    def failing(name, *args, **kwargs):
        if refused(name, args):
            raise ImportError('no module')
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', failing)


#: Each recorded job's handler (shared/scheduled_runs.py RECORDED_JOBS), whose source wraps its deployment branch.
_RECORDING_HANDLERS = {
    # (8.00.00, G134) the daily aggregates reconciliation records its run too
    'aggregates_check': 'lambda/jobs/aggregates_check/handler.py',
    'memory_scanner': 'lambda/memory/scanner/handler.py', 'memory_retention': 'lambda/memory/retention/handler.py',
    'briefing_dispatch': 'lambda/briefing/handler.py', 'agent_heartbeat': 'lambda/agents/heartbeat/handler.py',
    'cost_rollup': 'lambda/jobs/cost_rollup/handler.py', 'adoption_rollup': 'lambda/jobs/adoption_rollup/handler.py',
    'retention_window': 'lambda/jobs/retention/handler.py', 'radar_scan': 'lambda/jobs/radar_scan/handler.py',
}


def test_each_declared_blocker_is_still_unbuilt(script):
    """Each declared blocker stays declared only while what shows it unbuilt holds: the slice that builds it makes
    its line here fail, and removes the entry with it."""
    assert {name for _number, name, _why in script.DECLARED} == set()  # family_forms: its tie, in its own file
    # 6 (no longer declared since 7.425.00): M3's skips count a skipping schedule as quiet, so each skipping job's run
    # already under way has a reader. The ingestion ticks' runs: the ingestor's SCHEDULED_RUN# row (M1's work
    # ``scheduled_runs``, since 7.404.00). Every other skipping schedule's job, and the retention window (deferred, not
    # skipped): a job of shared/scheduled_runs.py RECORDED_JOBS whose handler records its run (M1's work ``job_runs``).
    # A new skip with no recording job, or a job whose handler stops recording, fails here.
    from shared.scheduled_runs import RECORDED_JOBS

    assert {'scheduled_runs', 'job_runs'} <= set(script.quiet.WORK)
    ingestor = (repo_root() / 'plugins' / '_shared' / 'base_ingestor.py').read_text('utf-8')
    assert 'if not self._record_scheduled_run():' in ingestor
    assert script.quiet.SCHEDULE_SKIPS | {'RetentionWorkerRetentionSchedule'} == set(RECORDED_JOBS.values())
    for job, handler in _RECORDING_HANDLERS.items():
        source = (repo_root() / handler).read_text('utf-8')
        # The call that opens the record around the branch (a `with`, or the retention window's ExitStack, its row kept
        # since 7.612.00 for the lock's waits), never a comment or a docstring naming it.
        # (or through the module's own constant naming the job, ``JOB: Final = '<job>'``)
        named = re.search(rf"^JOB: Final = '{job}'$", source, re.MULTILINE) is not None
        assert re.search(rf"^\s*(\w+ = )?(with recorded_run|recorded\.enter_context\(deployment_run)\(.*"
                         rf"('{job}'{'|, JOB,' if named else ''})", source, re.MULTILINE), (job, handler)
    assert set(_RECORDING_HANDLERS) == set(RECORDED_JOBS)
    # 2: the agents' runs have their form since 3g3-r2b: a run may be in default's workspace (the engineering
    # scope's: shared/agent_runs_scope.py), started by a person (r2a) and by the heartbeat, whose tick walks that
    # workspace too (``_tick_scope`` over ``runs_workspace()``), so a migrated agent runs on its schedule there.
    heartbeat = (repo_root() / 'lambda' / 'agents' / 'heartbeat' / 'handler.py').read_text('utf-8')
    assert 'store.list_agents(table, workspace=workspace)' in heartbeat
    assert 'runs_workspace()' in heartbeat


# ── Precondition 3's second half: S12a's built parts ─────────────────────────

#: The checkout's files the check reads (spelled here, not imported, so the file loads on a base without the check).
_S12A_FILES = ('lib/utils/workspaces-native.ts', 'lib/utils/deployed-record-read.ts',
               'lambda/api/workspaces_handler.py', 'frontend/src/api/workspacesApi.ts',
               'frontend/src/workspace/workspacesRequired.ts')
_SWITCH = "the projects' switch (shared/project_request_scope.py resolve_switch)"
_ASPECT = "the switch's CDK aspect (lib/utils/workspaces-native.ts)"
_REFUSAL = 'the 409 workspace_required (api/projects_handler.py)'
_FIRST_RUN = "GET /me/workspaces' workspaces_required and the web app's first run"
_RECORD = "the switch's deployed record (lib/utils/deployed-record-read.ts)"
_AGENT = "S12a-2's agent part (agents/principal.py call)"


def _s12a(script) -> dict[str, Any]:
    return _check(_run(script, _readers(script)), 's12a')


def test_precondition_3s_s12a_is_judged_from_the_checkouts_code(script):
    """S12a's parts are in the release (7.294.00's switch to 7.326.00's record, and its agent part): the dry run
    judges them from this checkout, and passes on it, instead of declaring S12a or its agent part unbuilt."""
    from agents import principal
    from shared import mcp_delegate, project_request_scope

    row = _s12a(script)
    assert (row['precondition'], row['passed']) == (3, True)
    assert row['detail'] == script.S12A_CONFIRMED
    assert [piece for piece, _missing in script.S12A_PIECES][-1] == _AGENT
    assert project_request_scope.RESOLVE is False  # the 409's probe turned the switch on for its own call only
    assert principal.call_domain is mcp_delegate.call_domain  # the agent part's stand-in restored: nothing sent


def test_precondition_3s_s12a_is_not_judged_on_a_checkout_that_is_not_the_release(script):
    report = _run(script, _readers(script, deployed_versions=lambda: {'voc-a': '7.278.0'}))
    assert _check(report, 's12a') == {'precondition': 3, 'name': 's12a', 'passed': False,
                                      'detail': 'not judged: the checkout is not the release'}


def test_precondition_3s_s12a_reads_no_workspace_and_nothing_from_aws(script, monkeypatch):
    """The 409's probe names no workspace: the seam resolves none, so no table is asked (a read would refuse)."""
    from shared import request_workspace

    def no_read(*_args, **_kwargs):
        raise AssertionError('a workspace was read')

    monkeypatch.setattr(request_workspace, '_workspaces_table', no_read)
    monkeypatch.setattr(request_workspace, 'resolve_workspace', no_read)
    assert _s12a(script)['passed'] is True


def test_precondition_3s_s12a_agent_piece_sends_nothing_by_construction(script, monkeypatch):
    """The agent part's probe invokes no Lambda even with a projects function configured: ``call_domain`` is the
    stand-in in shared/mcp_delegate.py too and ``PROJECTS_FUNCTION`` is cleared for the call, each restored after."""
    import os

    from agents import principal
    from shared import mcp_delegate

    def no_invoke():
        raise AssertionError('a Lambda was invoked')

    seen: list[str | None] = []
    real_projects = principal.projects

    def projects(*args, **kwargs):
        seen.append(os.environ.get('PROJECTS_FUNCTION'))
        return real_projects(*args, **kwargs)

    monkeypatch.setenv('PROJECTS_FUNCTION', 'voc-projects-api')
    monkeypatch.setattr(mcp_delegate, 'get_delegate_lambda_client', no_invoke)
    monkeypatch.setattr(principal, 'projects', projects)
    real = mcp_delegate.call_domain
    assert _s12a(script)['passed'] is True
    assert seen == [None]  # cleared for the call
    assert (mcp_delegate.call_domain, os.environ['PROJECTS_FUNCTION']) == (real, 'voc-projects-api')


def _checkout_without(monkeypatch, script, tmp_path, missing: str, text: str | None = None) -> None:
    """The check's files copied under ``tmp_path``, ``missing`` left out (or written as ``text``), the script pointed
    at the copy."""
    for relative in _S12A_FILES:
        if relative == missing and text is None:
            continue
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text if relative == missing else (repo_root() / relative).read_text('utf-8'), 'utf-8')
    monkeypatch.setattr(script, 'DATALAKE', tmp_path)


def _seam(script, monkeypatch, answer) -> None:
    """api/projects_handler.py's seam replaced by ``answer`` (None: removed)."""
    script.handler_not_yet()
    if answer is None:
        monkeypatch.delattr(sys.modules['projects_handler'], '_request_scope_of')
    else:
        monkeypatch.setattr(sys.modules['projects_handler'], '_request_scope_of', answer)


def _refuse_otherwise(*_args):
    from shared.exceptions import ConflictError

    raise ConflictError('not per workspace yet', code='not_per_workspace_yet')


def _fail(*_args):
    raise RuntimeError('boom')


def _break_switch(_script, monkeypatch, _tmp_path):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'resolve_switch', lambda env: bool(env.get('PROJECTS_RESOLVE')))


def _drop_words(_script, monkeypatch, _tmp_path):
    from shared import project_request_scope

    monkeypatch.delattr(project_request_scope, 'WORKSPACE_REQUIRED')


def _rewritten(relative: str, *edits: tuple[str, str]):
    """A ``breaks`` that copies the check's files with ``relative`` rewritten by ``edits`` (each found first)."""
    def breaks(script, monkeypatch, tmp_path):
        text = (repo_root() / relative).read_text('utf-8')
        for old, new in edits:
            assert old in text, old
            text = text.replace(old, new)
        _checkout_without(monkeypatch, script, tmp_path, relative, text)
    return breaks


def _switch_on_with_no_value(_script, monkeypatch, _tmp_path):
    from shared import project_request_scope

    monkeypatch.setattr(project_request_scope, 'resolve_switch',
                        lambda env: env.get('PROJECTS_RESOLVE', 'true') == 'true')


def _agent_call_unforwarded(_script, monkeypatch, _tmp_path):
    """agents/principal.py ``call`` as it was before S12a-2's agent part: the run's claims reach the route, its
    workspace never reaches ``call_domain``, so no ``X-Workspace-Id``."""
    from agents import principal
    from shared.mcp_delegate import DomainCall

    def call(_function_env, method, path, claims, *, body=None, query=None, path_parameters=None):
        return principal.call_domain(DomainCall(function_name='', method=method, path=path, body=body,
                                                query=query or {}, path_parameters=path_parameters or {}),
                                     claims=claims).payload

    monkeypatch.setattr(principal, 'call', call)


def _agent_call_refuses(_script, monkeypatch, _tmp_path):
    from agents import principal
    from shared.mcp_delegate import DelegationUnavailable

    def call(*_args, **_kwargs):
        raise DelegationUnavailable('the run names no workspace it may call in')

    monkeypatch.setattr(principal, 'call', call)


_NATIVE = 'lib/utils/workspaces-native.ts'
_ENV_LINE = "export const PROJECTS_RESOLVE_ENV = 'PROJECTS_RESOLVE';"
_ON_LINE = "export const PROJECTS_RESOLVE_ON = 'true';"
_SETS = 'node.addEnvironment(PROJECTS_RESOLVE_ENV, PROJECTS_RESOLVE_ON)'
_WEB_LIST = 'frontend/src/api/workspacesApi.ts'
_WEB_STORE = 'frontend/src/workspace/workspacesRequired.ts'


def test_precondition_3s_s12a_reads_the_aspects_names_whatever_their_quotes(script, monkeypatch, tmp_path):
    """The aspect's names read with any quote and ``as const``: a restyle is no refusal."""
    _rewritten(_NATIVE, (_ENV_LINE, 'export const PROJECTS_RESOLVE_ENV: string = "PROJECTS_RESOLVE" as const;'),
               (_ON_LINE, 'export const PROJECTS_RESOLVE_ON = `true` as const;'))(script, monkeypatch, tmp_path)
    assert _s12a(script)['passed'] is True


@pytest.mark.parametrize(('breaks', 'piece', 'why'), [
    (lambda _s, monkeypatch, _t: _fail_imports(monkeypatch, lambda name, args: name == 'shared' and bool(args)
                                               and bool(args[2]) and 'project_request_scope' in args[2]),
     _SWITCH, 'it could not be read: ImportError'),
    (_break_switch, _SWITCH, 'resolve_switch does not turn on for PROJECTS_RESOLVE=true alone'),
    (_switch_on_with_no_value, _SWITCH, 'resolve_switch does not turn on for PROJECTS_RESOLVE=true alone'),
    (lambda s, monkeypatch, t: _checkout_without(monkeypatch, s, t, _NATIVE), _ASPECT,
     'lib/utils/workspaces-native.ts is not in the checkout'),
    (_rewritten(_NATIVE, (_ENV_LINE, "export const PROJECTS_RESOLVE_ENV = 'PROJECTS_SWITCH';")), _ASPECT,
     'no aspect sets PROJECTS_RESOLVE=true'),
    (_rewritten(_NATIVE, (_ON_LINE, "export const PROJECTS_RESOLVE_ON = '1';")), _ASPECT,
     'no aspect sets PROJECTS_RESOLVE=true'),
    (_rewritten(_NATIVE, (_SETS, 'void node')), _ASPECT, 'no aspect sets PROJECTS_RESOLVE=true'),
    (_drop_words, _REFUSAL, 'has no seam that refuses'),
    (lambda s, monkeypatch, _t: _seam(s, monkeypatch, None), _REFUSAL, 'has no seam that refuses'),
    (lambda s, monkeypatch, _t: _seam(s, monkeypatch, lambda *_a: None), _REFUSAL,
     'a projects request naming no workspace is served with the switch on'),
    (lambda s, monkeypatch, _t: _seam(s, monkeypatch, _refuse_otherwise), _REFUSAL,
     'a request naming no workspace is answered 409 not_per_workspace_yet'),
    (lambda s, monkeypatch, _t: _seam(s, monkeypatch, _fail), _REFUSAL, 'it could not be read: RuntimeError'),
    (_rewritten('lambda/api/workspaces_handler.py', ("'workspaces_required'", "'required'")), _FIRST_RUN,
     'lambda/api/workspaces_handler.py does not answer workspaces_required'),
    (_rewritten(_WEB_LIST, ('workspaces_required: z.literal(true)', 'required: z.literal(true)')), _FIRST_RUN,
     'does not read it'),  # its comment still names the field: never enough
    (_rewritten(_WEB_STORE, ('export function setWorkspacesRequired(', 'export function setRequired(')), _FIRST_RUN,
     'does not read it'),
    (lambda s, monkeypatch, t: _checkout_without(monkeypatch, s, t, _WEB_STORE), _FIRST_RUN, 'does not read it'),
    (_rewritten(_NATIVE, ('function writeDeployedRecord(', 'function writeRecord(')), _RECORD,
     'does not write it and check it back'),
    (lambda s, monkeypatch, t: _checkout_without(monkeypatch, s, t, 'lib/utils/deployed-record-read.ts'), _RECORD,
     'lib/utils/deployed-record-read.ts is not in the checkout'),
    (_agent_call_unforwarded, _AGENT, "an agent's project call names no workspace for a run whose claims name one"),
    (_agent_call_refuses, _AGENT, 'it could not be read: DelegationUnavailable'),
], ids=['switch-not-importable', 'switch-on-for-other-values', 'switch-on-with-no-value', 'aspect-absent',
        'aspect-other-name', 'aspect-other-value', 'aspect-sets-nothing', 'no-refusal-words', 'no-seam',
        'seam-serves-the-deployment', 'seam-refuses-otherwise', 'seam-fails', 'list-without-the-field',
        'web-list-comment-only', 'web-store-without-its-setter', 'web-switch-absent', 'record-not-written',
        'record-reader-absent', 'agent-call-names-no-workspace', 'agent-call-refuses'])
def test_precondition_3s_s12a_refuses_naming_the_first_piece_missing(script, monkeypatch, tmp_path, breaks, piece,
                                                                     why):
    from agents import principal
    from shared import mcp_delegate, project_request_scope

    breaks(script, monkeypatch, tmp_path)
    row = _s12a(script)
    prefix = f"S12a's built parts are not all in the checkout: {piece}: "
    assert (row['passed'], row['detail'].startswith(prefix)) == (False, True)
    assert why in row['detail']
    assert project_request_scope.RESOLVE is False  # restored whatever the seam answered
    assert principal.call_domain is mcp_delegate.call_domain  # restored whatever the agent's call answered


def test_the_stream_consumers_decide_with_the_one_rule():
    """The migration's write marker is named in one module only (shared/migration_writes.py), and the one DynamoDB
    stream consumer (the aggregator: lib/stacks/processing-stack-consolidated.ts's DynamoEventSource) decides with
    it, so the dry run's check of that decision is the consumers' own. The TypeScript Lambdas are read too, so a
    consumer added there cannot name the marker apart."""
    python = [path for root in ('lambda', 'plugins') for path in (repo_root() / root).rglob('*.py')
              if not {'test', 'tests'} & set(path.relative_to(repo_root()).parts)]
    typescript = [path for path in (repo_root() / 'lambda' / 'stream' / 'src').rglob('*.ts')
                  if not path.name.endswith('.test.ts')]
    assert len(python) > 500
    assert len(typescript) > 100  # both scans read real sources, never an empty folder
    naming = [str(path.relative_to(repo_root())) for path in [*python, *typescript]
              if 'migrated_at' in path.read_text('utf-8')]
    assert naming == ['lambda/shared/migration_writes.py']
    aggregator = (repo_root() / 'lambda' / 'aggregator' / 'handler.py').read_text('utf-8')
    assert 'from shared.migration_writes import is_migration_write' in aggregator
    cdk = {str(path.relative_to(repo_root())): path.read_text('utf-8') for path in (repo_root() / 'lib').rglob('*.ts')
           if not path.name.endswith('.test.ts') and 'test-support' not in path.parts}
    assert len(cdk) > 100
    # Two tables with a stream: the feedback table, whose one consumer is the aggregator (it decides with the marker),
    # and (8.00.00, G123, only with -c enableProjectsTtl=true) voc-projects' keys-only stream, whose one consumer, the
    # TTL audit, is handed only DynamoDB's own TTL removals (its event filter and its handler's check), never a
    # migration's write. Each consumer is built by the one stream source helper; no raw event-source mapping, no Pipe.
    assert {name: text.count('StreamViewType.') for name, text in cdk.items() if 'StreamViewType.' in text} == {
        'lib/stacks/core-stack.ts': 2}
    assert {name: text.count('DynamoEventSource(') for name, text in cdk.items() if 'DynamoEventSource(' in text} == {
        'lib/utils/stream-source.ts': 1}
    assert {name: text.count('retriedStreamSource(') for name, text in cdk.items()
            if 'retriedStreamSource(' in text and name != 'lib/utils/stream-source.ts'} == {
        'lib/stacks/processing-stack-consolidated.ts': 1, 'lib/stacks/projects-ttl-audit.ts': 1}
    assert 'retriedStreamSource(feedbackTable,' in cdk['lib/stacks/processing-stack-consolidated.ts']
    ttl_audit = cdk['lib/stacks/projects-ttl-audit.ts']
    assert 'retriedStreamSource(props.projectsTable, failures, TTL_REMOVALS_ONLY)' in ttl_audit
    assert "eventName: lambda.FilterRule.isEqual('REMOVE')" in ttl_audit
    # A raw mapping is allowed only for an SQS queue, never a table's stream: (8.00.00, decision #10) the PII rewrite
    # queue's mapping is raw so it can wait for voc-retention's read policy (lib/stacks/retention-rewrite-queue.ts).
    sqs_only = {'lib/stacks/retention-rewrite-queue.ts'}
    assert [name for name, text in cdk.items()
            if any(word in text for word in ('EventSourceMapping', 'aws-pipes', 'CfnPipe')) and name not in sqs_only] == []
    for name in sqs_only:
        assert 'EventSourceMapping' in cdk[name]
        assert not any(word in cdk[name] for word in ('tableStreamArn', 'StreamViewType', 'DynamoEventSource', 'aws-pipes'))


def test_precondition_0s_stream_check_is_judged_from_the_checkouts_rule(script, monkeypatch):
    from shared import migration_writes

    assert script.consumers_skip_check(True) == script.Check(
        0, 'stream_consumers_skip', True,
        "the consumers' rule (shared/migration_writes.py) skips the migration's own writes, and only those")
    assert script.consumers_skip_check(False) == script.Check(
        0, 'stream_consumers_skip', False, 'not judged: the checkout is not the release')
    monkeypatch.delattr(migration_writes, 'is_migration_write')
    with pytest.raises(script.SetupError, match=r'shared/migration_writes\.py has no is_migration_write'):
        script.consumers_skip_check(True)


def _marker(image):
    return image.get('migrated_at') if isinstance(image, dict) else None


#: One wrong rule per probe: each passes every probe but the one it is aimed at.
_WRONG_RULES = {
    'modify-only': lambda event, new, old: (  # the copy's insert
        event == 'MODIFY' and _marker(new) is not None and _marker(new) != _marker(old)),
    'insert-only': lambda event, new, _old: event == 'INSERT' and _marker(new) is not None,  # the delta's rewrite
    'skips-every-marked-image': lambda event, new, _old: (  # an edit of a copied item
        event != 'REMOVE' and _marker(new) is not None),
    'marker-changed-at-all': lambda event, new, old: event != 'REMOVE' and _marker(new) != _marker(old),  # a put
    'removals-too': lambda event, new, old: (event == 'REMOVE' and _marker(old) is not None) or (  # a removal
        event != 'REMOVE' and _marker(new) is not None and _marker(new) != _marker(old)),
    'applications-too': lambda event, new, old: event == 'INSERT' or (  # an application's write
        _marker(new) is not None and _marker(new) != _marker(old)),
}


def test_every_probe_is_the_one_some_wrong_rule_fails(script):
    """No probe can be dropped unnoticed: for each, a wrong rule is right on every other probe and wrong on it."""
    probes = script._CONSUMER_PROBES
    for index, probe in enumerate(probes):
        assert any(all((rule(event, new, old) is skipped) is (other != index)
                       for other, (event, new, old, skipped) in enumerate(probes))
                   for rule in _WRONG_RULES.values()), probe


@pytest.mark.parametrize('rule', sorted(_WRONG_RULES))
def test_precondition_0s_stream_check_refuses_each_wrong_rule(script, monkeypatch, rule):
    from shared import migration_writes

    monkeypatch.setattr(migration_writes, 'is_migration_write', _WRONG_RULES[rule])
    refused = script.consumers_skip_check(True)
    assert (refused.passed, refused.detail) == (
        False, "the stream consumers' decision does not skip the migration's own writes alone")


def test_precondition_0s_rule_that_cannot_be_imported_is_a_setup_error(script, monkeypatch):
    _fail_imports(monkeypatch, lambda name, args: name == 'shared' and bool(args) and bool(args[2])
                  and 'migration_writes' in args[2])
    with pytest.raises(script.SetupError, match=r'shared/migration_writes\.py could not be imported: ImportError'):
        script.consumers_skip_check(True)


@pytest.mark.parametrize(('held', 'passed', 'detail'), [
    (None, True, 'free'),
    ('erasure-r1', False,
     'held by an erasure or a retention window of the deployment: run the dry run again once it ends'),
    ('migration-m2', False, 'held by a migration step: run the dry run again once it ends'),
    ('someone', False, 'held by an unknown holder: run the dry run again once it ends'),
])
def test_precondition_7_refuses_while_the_migration_lock_is_held(script, held, passed, detail):
    report = _run(script, _readers(script, lock_holder=lambda: held))
    assert _check(report, 'migration_lock') == {'precondition': 7, 'name': 'migration_lock', 'passed': passed,
                                               'detail': detail}  # the kind of holder, never its id


def test_precondition_7_reads_the_lock_from_voc_aggregates(script, deployment):
    """The wired reader reads the lock's row in the table its writers use (a held row refuses)."""
    import boto3

    from shared import migration_lock

    table = boto3.resource('dynamodb', region_name='us-east-1').Table('voc-aggregates')
    migration_lock.take(table, 'erasure-r1', datetime.now(UTC))
    assert _wired_readers(script, deployment).lock_holder() == 'erasure-r1'


def _wired_readers(script, deployment, without: str | None = None):
    """The readers ``main`` wires, over the ``deployment`` fixture's stacks (prefix ``b``), less any resource of the
    type ``without``."""
    core = deployment._pages('b-VocCoreStack')[0]['StackResourceSummaries']
    resources = [summary for name in ('b-VocCoreStack', 'b-VocIngestionStack')
                 for summary in deployment._pages(name)[0]['StackResourceSummaries']
                 if summary['ResourceType'] != without]
    return script.readers_for(deployment, resources, script.table_names(core), 'b', script.family_table_names(core))


@pytest.mark.parametrize(('status', 'reached'), [
    ('active', True), ('migrating', True), ('deleting', False), ('deleted', False), (None, False), ('', False),
    ('Migrating', False)])
def test_the_erasures_exports_step_reaches_an_active_or_migrating_workspace_only(monkeypatch, status, reached):
    """Precondition 8: the exports step (jobs/retention/exports.py, the design's named one) reads the workspace's
    status fresh and takes its export lock in an active workspace and in default while the migration copies, never
    in one being deleted or with no status."""
    from jobs.retention import exports
    from shared.ws_repo import WorkspaceScope

    table = MagicMock()
    table.get_item.return_value = {'Item': {} if status is None else {'status': status}}
    monkeypatch.setattr(exports, 'get_workspaces_table', lambda: table)
    assert exports._erasure_reaches(WorkspaceScope(WS)) is reached
    asked = table.get_item.call_args.kwargs
    assert asked['Key'] == {'pk': f'WS#{WS}', 'sk': 'META'}
    assert asked['ConsistentRead'] is True


def test_a_workspace_with_no_meta_is_not_reached_by_the_exports_step(monkeypatch):
    from jobs.retention import exports
    from shared.ws_repo import WorkspaceScope

    table = MagicMock()
    table.get_item.return_value = {}
    monkeypatch.setattr(exports, 'get_workspaces_table', lambda: table)
    assert exports._erasure_reaches(WorkspaceScope(WS)) is False


def test_precondition_8_is_judged_from_the_checkouts_erasure(script):
    assert script.erasure_reaches_check(True) == script.Check(
        8, 'erasure_migrating', True, 'the erasure reaches a migrating workspace as an active one')
    assert script.erasure_reaches_check(False) == script.Check(
        8, 'erasure_migrating', False, 'not judged: the checkout is not the release')


@pytest.mark.parametrize('decision', [
    'active-only',  # the step reverted to the active check, its constant still imported
    'reaches-deleting',  # a lock row that would outlive a deleted workspace
    'truthy-not-true',
    'migrating-only',  # an active workspace no longer reached
])
def test_precondition_8_refuses_on_the_steps_own_decision_not_on_its_constant(script, monkeypatch, decision):
    from jobs.retention import exports
    from shared.ws_repo import workspace_status

    decide = {'active-only': lambda table, scope: workspace_status(table, scope) == 'active',
              'reaches-deleting': lambda _table, _scope: True,
              'truthy-not-true': lambda table, scope: 'yes' if workspace_status(table, scope) else 'no',
              'migrating-only': lambda table, scope: workspace_status(table, scope) == 'migrating'}[decision]
    monkeypatch.setattr(exports, 'erasure_reaches', decide)
    refused = script.erasure_reaches_check(True)
    assert (refused.passed, refused.detail) == (False, "the erasure's exports step does not reach a 'migrating' workspace")


def test_precondition_8_reads_nothing_from_aws(script, monkeypatch):
    """The decision runs on the stand-in only: a probe workspace, never a real read."""
    from jobs.retention import exports

    asked = []
    real = exports.erasure_reaches
    monkeypatch.setattr(exports, 'erasure_reaches',
                        lambda table, scope: asked.append((type(table).__name__, scope.ws)) or real(table, scope))
    assert script.erasure_reaches_check(True).passed is True
    assert asked == [('_StatusOnly', script.PROBE_WORKSPACE)] * 3


def test_an_erasure_with_no_decision_is_a_setup_error_never_a_pass(script, monkeypatch):
    from jobs.retention import exports

    monkeypatch.delattr(exports, 'erasure_reaches')
    with pytest.raises(script.SetupError, match=r'jobs/retention/exports\.py has no erasure_reaches'):
        script.erasure_reaches_check(True)


def test_an_erasure_that_cannot_be_imported_is_a_setup_error_never_a_pass(script, monkeypatch):
    _fail_imports(monkeypatch, lambda name, _args: name == 'jobs.retention')
    with pytest.raises(script.SetupError, match=r'jobs/retention/exports\.py could not be imported: ImportError'):
        script.erasure_reaches_check(True)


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
    assert script.workspace_meta(workspaces, WS) is None
    workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'status': 'migrating', 'created_by': 'migration',
                              'name': 'Default'})
    assert script.workspace_meta(workspaces, WS) == {'status': 'migrating', 'created_by': 'migration'}


@pytest.mark.parametrize(('meta', 'passed'), [
    ({'status': 'migrating', 'created_by': 'migration'}, True),
    ({'status': 'active', 'created_by': 'migration'}, False),
    ({'status': 'migrating', 'created_by': 'sub-admin'}, False),
    ({'status': 'active', 'created_by': 'sub-admin'}, False),
    (None, False),
], ids=['the-migrations-own', 'opened', 'an-admins-migrating', 'an-admins', 'no-meta'])
def test_only_the_migrations_own_default_holds_the_slug_with_m1_passing(script, monkeypatch, meta, passed):
    """After M2's create-default, M1 run alone still judges the rest."""
    monkeypatch.setattr(script, 'DECLARED', ())
    monkeypatch.setattr(script, 'NOT_BUILT', ())
    seen: list[str] = []
    readers = _readers(script, slug_holder=lambda _slug: WS, workspace_meta=lambda ws: seen.append(ws) or meta)
    check = _check(_run(script, readers), 'default_slug')
    assert (check['passed'], seen) == (passed, [WS])
    assert check['detail'] == (f"reserved and held by the migration's own default {WS}" if passed
                               else f"the workspace {WS} holds the slug 'default': the maintainers' call")


def test_a_free_slug_reads_no_workspace(script):
    seen: list[str] = []
    check = _check(_run(script, _readers(script, workspace_meta=seen.append)), 'default_slug')
    assert (check['passed'], check['detail'], seen) == (True, 'reserved and free', [])


def test_the_claims_are_counted_over_every_page_and_only_claims(script, tables):
    projects = tables['projects']
    for index in range(5):
        projects.put_item(Item={'pk': f'PROJECT_ID#proj_{index}', 'sk': 'CLAIM', 'workspace_id': WS})
        projects.put_item(Item={'pk': f'PROJECT#proj_{index}', 'sk': 'META'})
    found, first = script.project_claims(projects, 2, 100)
    assert (found, sorted(first)) == (5, [f'proj_{index}' for index in range(5)])


def test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted(script, tables):
    """M2's projects step claims each deployment project id for default (P1); M1 run again after it counts every
    claim but those: another workspace's, and one naming no workspace."""
    projects = tables['projects']
    other = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
    projects.put_item(Item={'pk': 'PROJECT_ID#proj_ours', 'sk': 'CLAIM', 'workspace_id': WS})
    projects.put_item(Item={'pk': 'PROJECT_ID#proj_theirs', 'sk': 'CLAIM', 'workspace_id': other})
    projects.put_item(Item={'pk': 'PROJECT_ID#proj_nobody', 'sk': 'CLAIM'})
    found, first = script.project_claims(projects, 2, 100, WS)
    assert (found, sorted(first)) == (2, ['proj_nobody', 'proj_theirs'])
    assert script.project_claims(projects, 2, 100)[0] == 3  # no default of the migration's: every claim


@pytest.mark.parametrize(('meta', 'own'), [
    ({'status': 'migrating', 'created_by': 'migration'}, WS),
    ({'status': 'active', 'created_by': 'migration'}, None),
    ({'status': 'migrating', 'created_by': 'sub-admin'}, None),
], ids=['the-migrations-own', 'opened', 'an-admins-migrating'])
def test_the_claims_check_leaves_out_only_the_migrations_own_defaults_claims(script, meta, own):
    asked: list[str | None] = []
    readers = _readers(script, slug_holder=lambda _slug: WS, workspace_meta=lambda _ws: meta,
                       claims=lambda _page, _pages, ours: asked.append(ours) or (0, []))
    assert _check(_run(script, readers), 'no_project_claims')['passed']
    assert asked == [own]


def test_the_claims_past_their_page_cap_raise_rather_than_count_part(script, tables):
    for index in range(5):
        tables['projects'].put_item(Item={'pk': f'PROJECT#proj_{index}', 'sk': 'META'})
    with pytest.raises(script.PageCapReached, match='more than 2 pages'):
        script.project_claims(tables['projects'], 1, 2)


def test_voc_projects_ttl_is_read_as_dynamodb_describes_it(script, tables):
    """(7.610.00) DescribeTimeToLive of the named table: DISABLED until a deploy turns it on, then ENABLED on
    ``ttl``."""
    client = tables['projects'].meta.client
    assert script.read_projects_ttl(client, 'voc-projects')['TimeToLiveStatus'] == 'DISABLED'
    client.update_time_to_live(TableName='voc-projects',
                               TimeToLiveSpecification={'Enabled': True, 'AttributeName': 'ttl'})
    assert script.read_projects_ttl(client, 'voc-projects') == TTL_ON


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
        s3 = MagicMock()  # each bucket: one prefix holding one current object, nothing at its root
        s3.list_object_versions.side_effect = lambda **call: (
            {'CommonPrefixes': [{'Prefix': 'raw/'}], 'IsTruncated': False} if call.get('Delimiter') else
            {'Versions': [{'Key': 'raw/s/1.json', 'IsLatest': True}], 'IsTruncated': False})
        sfn = MagicMock()
        sfn.list_executions.return_value = {'executions': []}
        events = MagicMock()
        events.describe_rule.return_value = {'ScheduleExpression': 'cron(15 4 * * ? *)', 'State': 'ENABLED'}
        cognito = MagicMock()  # one admin, one editor, one account in neither group (no rows of its own here)
        members = {'admins': [_user('sub-admin')], 'users': [_user('sub-editor')]}
        cognito.list_users_in_group.side_effect = lambda **call: {'Users': members[call['GroupName']]}
        cognito.list_users.return_value = {'Users': [_user('sub-admin'), _user('sub-editor'), _user('sub-other')]}
        cloudwatch = MagicMock()  # the github_issues webhook delivered on two days of the thirty
        cloudwatch.get_metric_statistics.return_value = {'Datapoints': [{'Sum': 2.0}, {'Sum': 1.0}]}
        self._clients = {'cloudformation': cloudformation, 'sqs': sqs, 'lambda': lambda_client, 'sts': sts, 's3': s3,
                         'stepfunctions': sfn, 'events': events, 'scheduler': MagicMock(), 'cognito-idp': cognito,
                         'cloudwatch': cloudwatch}
        self._queues = [_queue(name, 'b') for name in script.FAILURE_QUEUES]
        self._tables = script.FAMILY_TABLE_LOGICAL_IDS  # the script's own map: a new table is wired once
        self._machines = script.quiet.STATE_MACHINES

    def _pages(self, StackName: str):  # boto3's own keyword
        self.calls.append(('list_stack_resources', StackName))
        if StackName.endswith('VocCoreStack'):  # every family table, each named as its base (moto's tables below)
            return [{'StackResourceSummaries': [
                {'ResourceType': 'AWS::DynamoDB::Table', 'LogicalResourceId': f'{logical}A1B2C3D4',
                 'PhysicalResourceId': base}
                for base, logical in self._tables.items()] + [
                {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'RawDataBucketA1B2C3D4',
                 'PhysicalResourceId': 'b-voc-raw'},
                {'ResourceType': 'AWS::Cognito::UserPool', 'LogicalResourceId': 'VocUserPoolA1B2C3D4',
                 'PhysicalResourceId': 'eu-west-1_Example1'}]}]
        if not StackName.endswith('VocIngestionStack'):
            return [{'StackResourceSummaries': [
                {'ResourceType': 'AWS::StepFunctions::StateMachine', 'LogicalResourceId': f'Construct{index}SmA1B2C3D4',
                 'PhysicalResourceId': f'arn:aws:states:eu-west-1:111122223333:stateMachine:{_queue(name, "b")}'}
                for index, name in enumerate(self._machines)]}]
        return [{'StackResourceSummaries': [
            {'ResourceType': 'AWS::SQS::Queue',
             'PhysicalResourceId': f'https://sqs.eu-west-1.amazonaws.com/111122223333/{name}'} for name in self._queues
        ] + [{'ResourceType': 'AWS::Lambda::Function', 'PhysicalResourceId': 'b-voc-fn'},
             {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'S3ImportBucketA1B2C3D4',
              'PhysicalResourceId': 'b-voc-import'},
             {'ResourceType': 'AWS::Events::Rule', 'LogicalResourceId': 'RetentionSchedule1A2B3C4D',
              'PhysicalResourceId': 'b-voc-retention-schedule'}]}]

    def client(self, name: str) -> Any:
        return self._clients[name]

    def resource(self, name: str) -> Any:
        assert name == 'dynamodb'
        return self._dynamodb


def _user(sub: str, *, enabled: bool = True) -> dict[str, Any]:
    """A Cognito user as ListUsers and ListUsersInGroup answer one (the username is not the sub, on purpose)."""
    return {'Username': f'name-of-{sub}', 'Attributes': [{'Name': 'sub', 'Value': sub}], 'Enabled': enabled}


#: voc-projects' TTL as DescribeTimeToLive answers it once it is on (7.610.00).
TTL_ON: dict[str, str] = {'TimeToLiveStatus': 'ENABLED', 'AttributeName': 'ttl'}


#: The only methods of the other clients the dry run may call: reads.
READ_CALLS = {'get_paginator', 'get_queue_attributes', 'get_function_configuration', 'get_caller_identity',
              'list_object_versions', 'list_objects_v2', 'list_executions', 'describe_rule', 'get_schedule',
              'list_schedules', 'list_users_in_group', 'list_users', 'get_metric_statistics'}


#: The DynamoDB operations that write: the guard refuses each, so a write anywhere fails the test (7.610.00: the
#: table-level ones too, so the dry run can never turn a TTL on or off, or change a table).
_WRITES = frozenset({'PutItem', 'UpdateItem', 'DeleteItem', 'BatchWriteItem', 'TransactWriteItems',
                     'UpdateTimeToLive', 'UpdateTable', 'CreateTable', 'DeleteTable'})


@pytest.fixture
def deployment(script, monkeypatch):
    """A deployment prefixed ``b``: S0's backfilled projects table, the workspaces and aggregates tables (each holding
    the one row its reader looks for), and a session whose DynamoDB refuses any write."""
    import boto3

    with mock_aws():
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        projects = mark_review_registries_backfilled(create_projects_table_with_type_index('voc-projects'))
        projects.put_item(Item={'pk': 'PROJECT_ID#proj_1', 'sk': 'CLAIM', 'workspace_id': WS})
        # (7.610.00) voc-projects' TTL on, as the deploy with -c enableProjectsTtl=true leaves it: the other tables have
        # none, so a reader wired to another table refuses
        dynamodb.meta.client.update_time_to_live(TableName='voc-projects', TimeToLiveSpecification={
            'Enabled': True, 'AttributeName': 'ttl'})
        create_pk_sk_table('voc-workspaces').put_item(Item={'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': WS})
        create_pk_sk_table('voc-aggregates').put_item(Item={**RETENTION_DEFAULTS_KEY, 'state': 'stripped',
                                                            'windows': []})
        create_table_with_gsi1(dynamodb, 'voc-jobs', script.quiet.JOB_STATUS_INDEX)
        create_table_with_gsi1(dynamodb, 'voc-agents', script.quiet.AGENTS_INDEX)
        for base in script.FAMILY_TABLE_LOGICAL_IDS:  # the other family tables, empty
            if base not in ('voc-projects', 'voc-workspaces', 'voc-aggregates', 'voc-jobs', 'voc-agents'):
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
            ('release', 'default_slug', 'no_project_claims', 'queues_empty', 'retention_home_stripped',
             'projects_ttl_on')] == [True, False, False, True, True, True]
    assert _check(report, 'projects_ttl_on')['detail'] == "ENABLED on 'ttl'"   # (7.610.00) voc-projects', read
    assert WS in _check(report, 'default_slug')['detail']
    assert 'proj_1' in _check(report, 'no_project_claims')['detail']
    assert _check(report, 's0_switch_check')['detail'].startswith('refused')  # S0's writers: none deployed here
    # The families, read from every table: each seeded row placed (the claim and the slug guard are control rows,
    # the retention row the platform's, the backfill's registry rows the review links').
    assert _check(report, 'families_placed') == {'precondition': 0, 'name': 'families_placed', 'passed': True,
                                                'detail': 'every row placed'}
    assert report['families']['control']['tables'] == {'voc-projects': 1, 'voc-workspaces': 1}
    assert report['families']['platform']['tables'] == {'voc-aggregates': 1}
    # M1b-2: nothing runs (voc-jobs' and voc-agents' indexes, the registry, the locks, the runs: moto's, all quiet;
    # no execution); the one schedule is on with no deployment skip; each bucket's prefix counted.
    assert _check(report, 'quiescence_work')['passed'] is True
    assert _check(report, 'schedules') == {'precondition': 6, 'name': 'schedules', 'passed': False,
                                          'detail': 'on with no deployment skip (M3 builds each): RetentionSchedule'}
    assert report['prefixes'] == {
        'raw/': {'kind': 'moves', 'current': 1, 'noncurrent': 0, 'delete_markers': 0},
        'import:source folders': {'kind': 'kept', 'current': 1, 'noncurrent': 0, 'delete_markers': 0}}
    assert _check(report, 's3_prefixes')['passed'] is True
    # M1b-3: the pool's one admin and one editor, one account in neither group owning no row; no token, link or form
    # (the link registry holds S0's marker alone); the github_issues webhook delivered, so it is named; the freeze
    # estimated from the families' rows and the prefixes' objects. Counts only: no sub and no username anywhere.
    assert [_check(report, name)['passed'] for name in (
        'members', 'tokens_and_grants', 'review_links_and_forms', 'no_deleted_project_links', 'webhook_senders',
        'public_senders_retry', 'freeze_estimate')] == [True] * 7
    assert report['members'] == {'admin': 1, 'editor': 1, 'disabled': 0, 'enabled_admin': 1, 'neither_group': 1,
                                 'neither_group_owning_rows': 0, 'projects': 0, 'projects_naming_non_members': 0,
                                 'first_projects': []}
    assert report['links_and_forms']['live_links'] == 0
    assert _check(report, 'webhook_senders')['detail'].endswith(": github_issues")
    rows = sum(entry['rows'] for entry in report['families'].values())
    assert report['freeze'] == {'fixed_wait_seconds': 960, 'longest_function_seconds': 900, 'cache_seconds': 30,
                                'rows_to_read': rows, 'objects_to_copy': 1}
    written = report_path.read_text('utf-8')
    assert 'sub-' not in written
    assert 'name-of-' not in written
    pool_calls = deployment.client('cognito-idp').list_users_in_group.call_args_list
    assert sorted(call.kwargs['GroupName'] for call in pool_calls) == ['admins', 'users']
    assert {call.kwargs['UserPoolId'] for call in pool_calls} == {'eu-west-1_Example1'}


def test_m1b3s_readers_each_read_their_own_table(script, deployment):
    """One row of each kind M1b-3 reads, each in the table its writer uses: a reader wired to another table, or not
    wired, would miss it."""
    import boto3

    tables = boto3.resource('dynamodb', region_name='us-east-1')  # its own client: the session's refuses writes
    later = datetime.now(UTC) + timedelta(days=5)
    share = 'shr_' + 'a' * 32
    for table, item in [
            ('voc-conversations', {'pk': 'USER#sub-talker', 'sk': 'CONV#c1'}),
            ('voc-aggregates', {'pk': 'USERCTX#sub-planner', 'sk': 'config'}),
            ('voc-memory', {'pk': 'MEM#user#sub-keeper', 'sk': 'MEM#m1'}),
            ('voc-projects', {'pk': 'PROJECT_IDS', 'sk': 'p1'}),
            ('voc-projects', {'pk': 'PROJECT#p1', 'sk': 'META', 'owner_sub': 'sub-talker',
                              'members': {'sub-admin': {'role': 'editor'}}}),
            ('voc-projects', {'pk': 'MCPGTOKEN', 'sk': 'TOKEN#tok_1', 'created_by': 'sub-admin', 'secret_hash': 'h',
                              'expires_at': later.isoformat()}),
            ('voc-projects', {'pk': 'DOCSHARE_IDS', 'sk': share}),
            ('voc-projects', {'pk': f'DOCSHARE#{share}', 'sk': 'META', 'expires_at_epoch': int(later.timestamp())}),
            ('voc-aggregates', {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#fd_1', 'enabled': True}),
            ('voc-aggregates', {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#1a2b3c4d', 'enabled': True})]:  # an older id
        tables.Table(table).put_item(Item=item)
    readers = _wired_readers(script, deployment)
    assert [readers.owns_rows(sub) for sub in ('sub-talker', 'sub-planner', 'sub-keeper', 'sub-admin')] == [
        True, True, True, False]
    assert list(readers.project_people(10)) == [('p1', frozenset({'sub-talker', 'sub-admin'}))]
    assert [row['created_by'] for row in readers.tokens(10)] == ['sub-admin']
    assert script.people.live_links(readers.links(10), datetime.now(UTC)) == 1
    assert sorted(readers.forms(10)) == [('1a2b3c4d', True), ('fd_1', True)]
    found = readers.pool(10)
    assert found is not None
    assert (dict(found.groups), set(found.accounts)) == (
        {'admins': frozenset({'sub-admin'}), 'users': frozenset({'sub-editor'})},
        {'sub-admin', 'sub-editor', 'sub-other'})
    assert list(readers.webhook_plugins()) == ['github_issues']
    with held_now() as now:
        assert readers.deliveries('github_issues') == 3
    asked = deployment.client('cloudwatch').get_metric_statistics.call_args.kwargs
    assert asked['Dimensions'] == [{'Name': 'service', 'Value': 'voc-webhook-github_issues'}]
    # the last 30 days, ending now: a window read elsewhere would read none delivered
    assert asked['EndTime'] == now
    assert asked['EndTime'] - asked['StartTime'] == timedelta(days=30)
    # no user pool in the core stack: the pool reads None, and the members check refuses
    assert _wired_readers(script, deployment, without='AWS::Cognito::UserPool').pool(10) is None


# ── M1b-3: the checks over their readers ─────────────────────────────────────

@pytest.mark.parametrize(('override', 'name', 'detail'), [
    ({'pool': lambda _pages: None}, 'members', 'not read: no VocUserPool in the core stack'),
    ({'pool': lambda _pages: _raise_cap()}, 'members', 'not read: more than 2 pages of the accounts: raise --max-pages'),
    ({'project_people': lambda _pages: _raise_not_read()}, 'members', 'not read: DynamoDB left a key unprocessed'),
    ({'tokens': lambda _pages: _raise_cap()}, 'tokens_and_grants',
     'not read: more than 2 pages of the accounts: raise --max-pages'),
    ({'links': lambda _pages: _raise_not_read()}, 'review_links_and_forms', 'not read: DynamoDB left a key unprocessed'),
    ({'forms': lambda _pages: _raise_cap()}, 'review_links_and_forms',
     'not read: more than 2 pages of the accounts: raise --max-pages'),
    ({'deliveries': lambda _plugin: None}, 'webhook_senders', 'deliveries not read: github_issues'),
], ids=['no-pool', 'pool-capped', 'projects-unprocessed', 'tokens-capped', 'links-unprocessed', 'forms-capped',
        'deliveries-unread'])
def test_each_m1b3_reading_not_made_refuses_its_check_alone(script, monkeypatch, override, name, detail):
    monkeypatch.setattr(script, 'DECLARED', ())
    report = _run(script, _readers(script, **override))
    assert report['status'] == 'refused'
    # the members not read leave the tokens' owners not judged (the next test): those refuse together
    assert [check['name'] for check in report['checks'] if not check['passed']] == (
        [name, 'tokens_and_grants'] if name == 'members' else [name])
    assert _check(report, name)['detail'] == detail


def _raise_cap():
    raise sys.modules['migration_quiet'].CapReached('more than 2 pages of the accounts')


def _raise_not_read():
    raise sys.modules['migration_people'].NotRead('DynamoDB left a key unprocessed')


def test_the_members_not_read_leave_the_tokens_not_judged(script, monkeypatch):
    monkeypatch.setattr(script, 'DECLARED', ())
    tokens_read: list[int] = []
    report = _run(script, _readers(script, pool=lambda _pages: None, tokens=lambda pages: tokens_read.append(pages) or []))
    assert _check(report, 'tokens_and_grants') == {'precondition': 0, 'name': 'tokens_and_grants', 'passed': False,
                                                  'detail': 'not judged: the members were not read'}
    assert tokens_read == []


@pytest.mark.parametrize(('override', 'name', 'detail'), [
    ({'pool': lambda _pages: _people().People({'admins': frozenset(), 'users': frozenset({'s'})}, {'s': True})},
     'members', "no enabled account would be default's admin"),
    ({'owns_rows': lambda _sub: True,
      'pool': lambda _pages: _people().People({'admins': frozenset({'a'})}, {'a': True, 'x': True})},
     'members', '1 accounts in neither group own deployment rows'),
    ({'forms': lambda _pages: [('fd_' + '0' * 32, True)]}, 'review_links_and_forms',
     'enabled forms have an id the public routes do not route'),
], ids=['no-admin', 'an-outsider-owning-rows', 'an-unroutable-form'])
def test_each_m1b3_refusal_is_named_and_alone(script, monkeypatch, override, name, detail):
    monkeypatch.setattr(script, 'DECLARED', ())
    report = _run(script, _readers(script, **override))
    assert [check['name'] for check in report['checks'] if not check['passed']] == [name]
    assert detail in _check(report, name)['detail']


def _people():
    return sys.modules['migration_people']


def test_the_outsiders_rows_are_asked_about_for_them_alone(script):
    asked: list[str] = []
    readers = _readers(script, owns_rows=lambda sub: asked.append(sub) or False, pool=lambda _pages: script.people.People(
        {'admins': frozenset({'a'}), 'users': frozenset({'u'})}, {'a': True, 'u': True, 'x': True, 'y': False}))
    _run(script, readers)
    assert asked == ['x', 'y']


def test_the_projects_naming_someone_not_to_be_a_member_are_counted_and_the_first_named(script):
    projects = [(f'proj_{index:02}', frozenset({'stranger'})) for index in range(12)] + [('proj_ok', frozenset({'sub-a'}))]
    report = _run(script, _readers(script, project_people=lambda _pages: projects))
    members = _check(report, 'members')
    assert members['passed'] is True  # informational: no refusal
    assert '12 of 13 projects name someone who will not be a member' in members['detail']
    assert report['members']['first_projects'] == [f'proj_{index:02}' for index in range(10)]
    assert 'stranger' not in json.dumps(report)


@pytest.mark.parametrize(('families_read', 'prefixes_read', 'detail'), [
    (False, True, 'not estimated: the rows not counted'),
    (True, False, 'not estimated: the objects not counted'),
    (False, False, 'not estimated: the rows and the objects not counted'),
])
def test_the_freeze_is_not_estimated_on_counts_not_made(script, families_read, prefixes_read, detail):
    def capped(_pages):
        raise script.quiet.CapReached('more than 1 pages')

    def rows_capped(_pages):
        raise script.PageCapReached('more than 1 pages of voc-feedback')

    override = {**({} if families_read else {'family_rows': rows_capped}),
                **({} if prefixes_read else {'prefixes': capped})}
    freeze = _check(_run(script, _readers(script, **override)), 'freeze_estimate')
    assert (freeze['passed'], freeze['detail']) == (False, detail)


def test_the_freeze_reads_every_familys_rows_and_only_the_objects_that_move(script):
    rows = [script.families.Row('voc-feedback', 'SOURCE#a', 'FEEDBACK#1'), script.families.Row('voc-feedback', 'SOURCE#b'),
            script.families.Row('voc-aggregates', 'METRIC#x')]
    objects = {'raw/': script.quiet.PrefixCount('moves', current=4, noncurrent=9),
               'scratch/': script.quiet.PrefixCount('ttl', current=7)}
    report = _run(script, _readers(script, family_rows=lambda _pages: rows, prefixes=lambda _pages: objects))
    assert (report['freeze']['rows_to_read'], report['freeze']['objects_to_copy']) == (3, 4)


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


def test_each_kind_of_work_is_read_from_its_own_table(script, deployment):
    """One live row of each kind, each in the table its writer uses: every reader wired to another table, or not
    wired, would read 0 here."""
    import boto3

    tables = boto3.resource('dynamodb', region_name='us-east-1')  # its own client: the session's refuses writes
    fresh = datetime.now(UTC)
    seeds = {
        'voc-jobs': {'pk': 'PROJECT#p1', 'sk': 'JOB#j1', 'gsi1pk': 'STATUS#running', 'gsi1sk': '2026'},
        'voc-agents': {'pk': 'AGENT#a1', 'sk': 'RUN#r1', 'gsi1pk': 'RUNS_ACTIVE', 'gsi1sk': '1#r1'},
        'voc-memory': {'pk': 'MEMIMPORT', 'sk': 'imp_1', 'status': 'queued'},
        'voc-aggregates': {'pk': 'SOURCE_RUN#app', 'sk': 'e1', 'status': 'running'}}
    rows = [*seeds.items(),
            ('voc-agents', {'pk': 'PLAN#p1', 'sk': 'META', 'status': 'approved'}),
            ('voc-projects', {'pk': 'PROJECT_IDS', 'sk': 'p1'}),
            ('voc-projects', {'pk': 'PROJECT#p1', 'sk': 'PRODUCT_EXTRACT', 'lock_id': 'l',
                              'started_epoch': int(fresh.timestamp())}),
            ('voc-projects', {'pk': 'PROJECT#p1', 'sk': 'PRODUCT_DOC#d1', 'status': 'pending'}),
            ('voc-aggregates', {'pk': 'JOB#erasure', 'sk': 'er_1', 'status': 'running',
                                'progress_at': fresh.isoformat()}),
            ('voc-aggregates', {'pk': 'JOB#category_reprocess', 'sk': 'LOCK', 'active_job_id': 'rp_1'}),
            ('voc-aggregates', {'pk': 'SCHEDULED_RUN#app', 'sk': f'{fresh.isoformat()}#r1', 'status': 'running',
                                'started_at': fresh.isoformat()}),
            ('voc-aggregates', {'pk': 'MIGRATION#job_runs#radar_scan', 'sk': 'radar_scan#r1#n1', 'job': 'radar_scan',
                                'started_at': fresh.isoformat(),
                                'ends_by': (fresh + timedelta(minutes=10)).isoformat()}),
            # an engineering run the supervisor still watches (3g3-c Option A's rest, slice 2)
            ('voc-engineering', {'pk': 'WS#default#RUNS', 'sk': 'RUN#r1'}),
            # (7.603.00) one live voice call and one whose stream expired
            ('voc-aggregates', {'pk': 'VOICEUSE#LIVE', 'sk': 'LIVE',
                                'live': {'s1': int(fresh.timestamp()) + 600, 's0': int(fresh.timestamp()) - 10}})]
    for table, item in rows:
        tables.Table(table).put_item(Item=item)
    deployment.client('stepfunctions').list_executions.return_value = {'executions': [{}]}
    # A file at the import bucket's root with no import record: waiting.
    listing = deployment.client('s3').list_objects_v2
    listing.return_value = {'Contents': [{'Key': 'reviews.csv', 'LastModified': fresh}], 'IsTruncated': False}
    resources, readers = _readers_with_the_api(script, deployment)
    assert readers.work(10, script.quiet.WORK) == {
        'jobs': 1, 'agent_runs': 1, 'plans': 1, 'product_extracts': 1, 'product_docs': 1, 'memory_imports': 1,
        'erasures': 1, 'reprocess': 1, 'runs': 1, 'executions': 3,  # one running execution of each machine
        'import_files': 1, 'scheduled_runs': 1, 'job_runs': 1, 'engineering_runs': 1, 'voice_sessions': 1}
    assert listing.call_args.kwargs['Bucket'] == script.bucket_names(resources)['import']


def test_the_slug_and_its_workspace_are_read_from_voc_workspaces(script, deployment):
    """The migration's own default, as create-default writes it, read through the wired readers: a reader wired to
    nothing (or another table) would read the slug as someone else's and M1 would refuse it."""
    import boto3

    tables = boto3.resource('dynamodb', region_name='us-east-1')  # its own client: the session's refuses writes
    workspaces = tables.Table('voc-workspaces')
    workspaces.put_item(Item={'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': WS})
    workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'status': 'migrating', 'created_by': 'migration'})
    _resources, readers = _readers_with_the_api(script, deployment)
    assert readers.slug_holder('default') == WS
    assert script.is_migrations_default(readers.workspace_meta(WS))
    holder, ours = script.migrations_default(readers)
    assert (holder, ours) == (WS, True)
    assert script.slug_check(holder, True, ours).passed


def test_the_workspace_read_is_strongly_consistent(script):
    """Just after a create, an eventually consistent read could miss default's META (and refuse as taken)."""
    asked: list[dict[str, Any]] = []
    table = MagicMock()
    table.get_item.side_effect = lambda **request: asked.append(request) or {}
    assert script.workspace_meta(table, WS) is None
    assert (asked[0]['ConsistentRead'], asked[0]['Key']) == (True, {'pk': f'WS#{WS}', 'sk': 'META'})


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
    ('voc-aggregates', 'SETTINGS#model', 'model_picks', 'moves'),  # 8.00.00: copied, the deployment's row kept too
    ('voc-aggregates', 'SETTINGS#model_default', 'deployment_settings', 'kept'),  # the pin made at deploy
    ('voc-aggregates', 'METRIC#daily_total', 'counters', 'rebuilt'),
    ('voc-aggregates', 'IMPORT_RUN', 'import_runs', 'moves'),
    ('voc-aggregates', 'FEEDBACK_FORM_TEST', 'feedback_forms', 'moves'),
    ('voc-aggregates', 'LOGS#processing#app_store', 'logs', 'ttl'),
    ('voc-aggregates', 'JOB#erasure', 'jobs_records', 'kept'),
    ('voc-aggregates', 'VOTING_SESSION', 'voting_sessions', 'ttl'),  # a day at most (V1)
    ('voc-aggregates', 'VOTING_SESSION_ROW', 'voting_sessions', 'ttl'),
    ('voc-aggregates', 'SETTINGS#design_system', 'design_system', 'blocker'),  # its objects' keys need a rewrite
    ('voc-aggregates', 'SETTINGS#appearance', 'deployment_settings', 'kept'),
    ('voc-aggregates', 'MIGRATION#lock', 'migration_lock', 'kept'),  # the lock's own row: never unplaced
    ('voc-aggregates', 'MIGRATION#runs', 'migration_runs', 'kept'),  # M2's run records: never unplaced either
    ('voc-projects', 'PROJECT#proj_1', 'projects', 'moves'),
    # the longer form wins; it moves, by M2's company-personas step
    ('voc-projects', 'PROJECT#company_personas', 'company_personas', 'moves'),
    ('voc-projects', 'DOCSHARE#share_1', 'docshares', 'moves'),
    ('voc-projects', 'VOICE#vs_1', 'voice_sessions', 'kept'),  # decided by its copied pointer; M3 stamps default
    ('voc-watermarks', 'app_store#123_last_run', 'watermarks', 'moves'),  # the table's fallback
    ('voc-watermarks', 'email_intake#thread#x', 'email_intake', 'moves'),  # M2's email-intake-dedupe copies it
    ('voc-aggregates', 'SETTINGS#email_intake', 'email_intake', 'moves'),  # its exact form; M2's email-intake
    ('voc-aggregates', 'EMAIL_INTAKE#stats', 'email_intake', 'moves'),
    ('voc-engineering', 'WS#default#RUN#r1', 'engineering', 'moves'),  # 3g3-c Option A: E1's step copies it
    # (8.00.00, stream A5) a run's history rows since, in its audit partition under default: moved with its run
    ('voc-engineering', 'WS#default#AUDIT#engineering#run#r1', 'engineering', 'moves'),
    ('voc-engineering', 'AUDIT#tombstone#agent_memory_person', 'audit', 'kept'),  # the memory erasure's own record
    ('voc-engineering', 'AUDIT#delete', 'audit', 'kept'),
    # (8.00.00) the engineering audit, (stream A2) the connections' audit under it and (stream A3) the engineering
    # settings' history: M2's engineering-audit step copies them into default, the originals kept for good
    ('voc-agents', 'AUDIT#engineering', 'engineering_audit', 'moves'),
    ('voc-agents', 'AUDIT#engineering#connections', 'engineering_audit', 'moves'),
    ('voc-agents', 'AUDIT#engineering#settings#engineering', 'engineering_audit', 'moves'),
    ('voc-agents', 'AUDIT#engineering#settings#engineering_setup', 'engineering_audit', 'moves'),
    # (stream A4) an agent's pause history since: the same step copies it into default, the original kept for good
    ('voc-agents', 'AUDIT#agent#ag_0123456789ab', 'agent_audit', 'moves'),
    ('voc-agents', 'AUDIT#delete', 'audit', 'kept'),   # every other audit row of voc-agents
    ('voc-idempotency', 'any-claim', 'idempotency_claims', 'ttl'),
])
def test_each_deployment_form_is_its_family(script, table, pk, family, kind):
    form = script.families.classify(table, pk)
    assert (form.family, form.kind) == (family, kind)


def test_the_voice_sessions_are_kept_never_a_blocker(script):
    """7.343.00: a voice session stays where it is (decided by the pointer the copy carries; M3 stamps default's id
    on it), so it never holds the migration back as a blocker."""
    form = script.families.classify('voc-projects', 'VOICE#vs_1')
    assert (form.family, form.kind) == ('voice_sessions', 'kept')


@pytest.mark.parametrize('pk', ['VOTING_SESSION', 'VOTING_SESSION_ROW', 'SETTINGS#design_system'])
def test_the_votes_and_the_design_system_may_hold_a_persons_data(script, pk):
    """A session names its facilitator (``created_by``); the design system's config its editor's username."""
    assert script.families.classify('voc-aggregates', pk).personal is True


def test_a_room_votes_routing_row_is_its_workspaces(script):
    """``VOTE#{session}`` / ``META`` is written only for a workspace's room vote, naming it: never counted as the
    deployment's; one naming no workspace is a vote route left to its ttl, one naming anything else refuses."""
    from shared.workspace_routing import vote_route_key

    key = vote_route_key('sess_1')
    classify = script.families.classify
    assert classify('voc-aggregates', key['pk'], key['sk'], {'workspace_id': WS}) is None
    assert (classify('voc-aggregates', key['pk'], key['sk']).family,
            classify('voc-aggregates', key['pk'], key['sk']).kind) == ('voting_sessions', 'ttl')
    assert classify('voc-aggregates', key['pk'], key['sk'], {'workspace_id': 'default'}).kind == 'unplaced'
    assert 'workspace_id' in script.families.projected('voc-aggregates')


def test_a_workspaces_row_is_never_the_deployments_and_a_form_ends_where_it_says(script):
    assert script.families.classify('voc-aggregates', f'WS#{WS}#SETTINGS#brand') is None
    assert script.families.classify('voc-workspaces', f'WS#{WS}', 'META') is None  # a workspace's own control row
    assert script.families.classify('voc-workspaces', f'WS#{WS}X', 'META').kind == 'unplaced'  # not a workspace id
    # 'FEEDBACK_FORM' is an exact form: a key that only starts the same is no family's.
    assert script.families.classify('voc-aggregates', 'FEEDBACK_FORMX').kind == 'unplaced'


def test_an_unplaced_row_is_named_by_its_form_never_its_key(script):
    # (the morning briefs' BRIEF# rows moved in 8.00.00, so a form no family claims stands in)
    form = script.families.classify('voc-aggregates', 'NOTAFAMILY#sub-123')
    assert (form.kind, form.key) == ('unplaced', 'NOTAFAMILY#…')
    counts = script.families.count(_rows(script, ('voc-aggregates', 'NOTAFAMILY#sub-123'),
                                         ('voc-aggregates', 'NOTAFAMILY#sub-456')))
    assert list(counts) == ['unplaced:voc-aggregates:NOTAFAMILY#…']
    placed = script.family_checks(counts, '')[0]
    assert placed == script.Check(0, 'families_placed', False,
                                  'forms no family claims: voc-aggregates NOTAFAMILY#… (2 rows)')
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
    counts = script.families.count(_rows(script, ('voc-aggregates', 'SETTINGS#design_system'),
                                         ('voc-feedback', 'SOURCE#a')))
    placed, forms = script.family_checks(counts, '')
    assert placed.passed
    assert forms == script.Check(2, 'families_have_workspace_forms', False,
                                 "rows of families with no workspace form or no M2 step yet: design_system (1 rows, "
                                 "1 may hold a person's data)")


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
    'manual_import_jobs': ("a workspace's paste parse jobs (WS#{ws}#MANUAL_IMPORT, 8.00.00 G7): the deployment's "
                           "MANUAL_IMPORT# jobs expire within their hour (ttl: manual_imports), none moves"),
    'plans': ("a workspace's assistant plans in its layer (WS#{ws}#PLAN#{id}, 8.00.00 review cdk-08 #2): the "
              "deployment's stay at PLAN#{id}, kept where they are and routed to default by their META (the plans "
              "form, KEPT; migration_routes.py route_plans)"),
}
#: A family M1 places by its own name that the workspace delete registers under another: the company persona
#: library's partition in a workspace (``WS#{ws}#PROJECT#company_personas``) is built by shared/project_keys.py
#: ``project_pk``, the ``projects`` family's builder (jobs/workspace_delete/test/families.py), and swept with the
#: projects as a fixed container (jobs/workspace_delete/sweeps.py ``_library_page``). No builder of its own exists, so
#: the delete's registry cannot name it apart (its test_registry.py refuses an entry no code builds).
#: The Radar's reviews, counters and markers in a workspace are written by shared/radar_store.py's builders, which
#: the delete registers under its ``radar`` sweep (they are named in the owner list it walks, ``_radar_partitions``).
#: The email inbox's caps and counters are the delete's ``settings`` (sweeps.py ``WORKSPACE_SETTINGS_KINDS`` and its
#: stats partition); its dedupe rows are ``watermarks``, which the both-ways test adds for every listed watermark.
#: The AI-model picks (8.00.00) are a settings kind of the delete's (``WS#{ws}#SETTINGS#model``, ``model`` in
#: ``WORKSPACE_SETTINGS_KINDS``).
SWEPT_AS: Mapping[str, str] = {'company_personas': 'projects', 'agent_runs': 'agents', 'radar_reviews': 'radar',
                                'email_intake': 'settings', 'model_picks': 'settings',
                                # (8.00.00) the morning briefs, their subscribers and preferences: one WS#{ws}#BRIEF
                                # partition, the settings entry's sweep (families.py 'BRIEF'); the default agent's seed
                                # marker is a row of the agents registry, deleted with it (shared/agent_seed.py)
                                'briefs': 'settings', 'brief_subscribers': 'settings',
                                'brief_preferences': 'settings', 'agent_seed': 'agents',
                                # (8.00.00, W7b) their citation index: one WS#{ws}#BRIEFCITE partition, the same
                                'brief_citations': 'settings',
                                # (8.00.00) the engineering settings: their partition registered in the agents
                                # registry (ENGINEERING#engineering), which the agents sweep reads (families.py)
                                'engineering_settings': 'agents',
                                # the asks (7.482.00): each ask's partition listed in the participants' index, which
                                # the participants' owner-list sweep reads
                                'participant_asks': 'participants'}


def test_each_family_swept_as_another_is_swept_by_that_familys_builder():
    """``SWEPT_AS`` is held by code, not by its comment: the persona library's partition in a workspace is the one the
    projects' builder makes for the library's container (``project_pk``), that builder is the ``projects`` family in
    the delete's registry, and the delete's sweep walks the library through it (sweeps.py ``_library_page``)."""
    from jobs.workspace_delete.test import families as registry
    from shared.company_personas import COMPANY_PERSONAS_CONTAINER
    from shared.project_keys import project_pk
    from shared.test.repo_paths import repo_root
    from shared.ws_repo import WorkspaceScope

    assert SWEPT_AS == {'company_personas': 'projects', 'agent_runs': 'agents', 'radar_reviews': 'radar',
                        'email_intake': 'settings', 'model_picks': 'settings', 'participant_asks': 'participants',
                        'briefs': 'settings', 'brief_subscribers': 'settings', 'brief_preferences': 'settings',
                        'agent_seed': 'agents', 'engineering_settings': 'agents', 'brief_citations': 'settings'}
    assert registry.FAMILIES['BRIEF'] == SWEPT_AS['briefs']
    assert registry.FAMILIES['BRIEFCITE'] == SWEPT_AS['brief_citations']
    assert registry.FAMILIES['agent_registry_pk'] == SWEPT_AS['agent_seed']
    assert registry.FAMILIES['engineering_settings_pk'] == SWEPT_AS['engineering_settings']
    # The asks: the participants' index names an ask's partition (an ASK# row), and that index is the participants'.
    from shared.participants_keys import indexed_partitions

    assert indexed_partitions({'sk': 'ASK#ask_0123456789abcdef'}, workspace=WorkspaceScope(WS)) == [
        f'WS#{WS}#ASK#ask_0123456789abcdef']
    assert registry.FAMILIES['PARTICIPANTS'] == SWEPT_AS['participant_asks']
    assert registry.FAMILIES['project_pk'] == SWEPT_AS['company_personas']
    assert COMPANY_PERSONAS_CONTAINER == 'company_personas'
    assert project_pk(COMPANY_PERSONAS_CONTAINER, workspace=WorkspaceScope(WS)) == f'WS#{WS}#PROJECT#company_personas'
    sweeps = (repo_root() / 'lambda' / 'jobs' / 'workspace_delete' / 'sweeps.py').read_text(encoding='utf-8')
    library = sweeps[sweeps.index('def _library_page('):]
    assert 'project_partitions(COMPANY_PERSONAS_CONTAINER' in library[:library.index('\ndef ', 1)]


def test_the_agents_runs_are_swept_by_the_agents_sweep():
    """``SWEPT_AS``' ``agent_runs`` (3g3-r1), held by code: a run's journal (``agent_run_pk``) and its own row, in its
    agent's partition (``agent_pk``), are partitions the delete's registry places under ``agents``, and the agents
    sweep builds a journal's partition from the run's ``RUN#{run}`` registry row (sweeps.py ``_AGENT_REGISTRY_KINDS``),
    so default's delete reaches each run the copy registers."""
    from jobs.workspace_delete import sweeps
    from jobs.workspace_delete.test import families as registry
    from shared.ws_repo import WorkspaceScope

    assert {registry.FAMILIES['agent_run_pk'], registry.FAMILIES['agent_pk']} == {SWEPT_AS['agent_runs']}
    scope = WorkspaceScope(WS)
    run = 'ar_0123456789abcdef'  # shared/agent_ids.py RUN_ID_RE
    assert sweeps._agent_partitions(scope, {'sk': f'RUN#{run}'}) == [f'WS#{WS}#RUN#{run}']


def test_the_radar_reviews_are_swept_with_the_radar():
    """``SWEPT_AS``'s Radar reviews, held by code: every builder of a workspace's review, counter and marker
    (shared/radar_store.py) is the delete registry's ``radar`` family, and the sweep reads the owner list the writer
    names each partition in (sweeps.py ``_radar_partitions``)."""
    from jobs.workspace_delete.test import families as registry
    from shared.test.repo_paths import repo_root

    for builder in ('radar_item', '_scoped_marker', '_transaction'):
        assert registry.FAMILIES[builder] == SWEPT_AS['radar_reviews']
    sweeps = (repo_root() / 'lambda' / 'jobs' / 'workspace_delete' / 'sweeps.py').read_text(encoding='utf-8')
    radar = sweeps[sweeps.index('def _radar_partitions('):]
    assert 'radar_owned_pk(ctx.scope)' in radar[:radar.index('\ndef ', 1)]


def test_the_families_are_the_workspace_deletes_both_ways(script):
    """Every family the workspace delete registers (jobs/workspace_delete/test/families.py) is one the deployment's
    forms move, or named with why it has no deployment row here; and every family that moves is one it registers, but
    the tokens (a token's own row gains its workspace at M3: no WS# form; the MCP tokens and, since 7.482.00, the
    participants', whose index rows are the participants' WS#{ws}#PARTICIPANTS and whose rows the delete's own
    participant_tokens entry releases), the engineering agents' (3g3-c Option A: default's delete sweeps them by a
    Scan of voc-engineering and voc-agents by scope, 7.424.00 and 7.509.00, no registered family), and (8.00.00, stream
    A3) the deployment's engineering audit trails, whose copies are audit partitions of default that its delete keeps
    (families.py's KEPT ``engineering_audit_pk`` and ``engineering_settings_history_pk``, the connections' audit), and
    (stream A4) the agents' pause history since 8.00.00 (KEPT ``agent_history_pk``)."""
    from jobs.workspace_delete.test import families as registry

    sweeps_source = (repo_root() / 'lambda' / 'jobs' / 'workspace_delete' / 'sweeps.py').read_text(encoding='utf-8')
    registered = {value for value in registry.FAMILIES.values()
                  if not str(value).startswith(('KEPT', 'TTL', 'RESERVED', 'GAP'))}
    moved = {SWEPT_AS.get(form.family, form.family) for form in script.families.FORMS
             if form.kind == 'moves'} | {'watermarks'}
    # not moved (the feedback boards move since their M2 step, B5); (8.00.00, G177) the deployment's reviews pending
    # on a Bedrock outage block M2 until the hourly pass empties them (a BLOCKER form): a workspace's own are swept
    assert registered - moved - set(WORKSPACE_ONLY) == {'counters', 'failures', 'logs', 'enrichment_pending'}
    assert moved - registered == {'mcp_tokens', 'participant_tokens', 'engineering', 'engineering_audit', 'agent_audit'}
    assert registry.FAMILIES['engineering_audit_pk'].startswith('KEPT: ')
    assert registry.FAMILIES['agent_history_pk'].startswith('KEPT: ')
    assert registry.FAMILIES['engineering_settings_history_pk'].startswith('KEPT: ')
    # engineering's sweeps, which M1's placing it as moving rests on (3g3-c parts 3 and 4)
    assert "Sweep('engineering'" in sweeps_source
    assert "Sweep('engineering_agents'" in sweeps_source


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
    ('voc-agents', 'AGENT#a1', 'RUN#r1', 'agent_runs', 'moves'),  # a run's own row, in its agent's partition
    ('voc-agents', 'RUN#r1', 'EVT#00000001', 'agent_runs', 'moves'),  # its journal
    ('voc-agents', 'ISSUE_RUN#default', 'owner/name#1', 'engineering', 'moves'),  # the engineering agents' claims
    ('voc-agents', 'ISSUE_RUN#default', 'owner/name#1#triage', 'engineering', 'moves'),  # (E3's step copies them)
    ('voc-agents', 'ISSUE_TRIAGE#default', 'owner/name#1', 'engineering', 'moves'),
    ('voc-agents', 'ISSUE_RUN#other', 'owner/name#1', 'engineering_other', 'blocker'),  # any other scope: never
    ('voc-agents', 'ISSUE_TRIAGE#other', 'owner/name#1', 'engineering_other', 'blocker'),  # written, never a run's
    ('voc-aggregates', 'ADOPTION#ROLLUP', 'latest', 'adoption_rollup', 'rebuilt'),
    ('voc-participants', 'PERSON#p1', 'ASK#a1', 'participant_asks', 'moves'),  # an ask's mirror (M2's step, 7.482.00)
    ('voc-participants', 'PERSON#p1', 'META', 'participants', 'moves'),
    ('voc-agents', 'CONNECTIONS#default', 'CONNECTION#c1', 'engineering', 'moves'),
    ('voc-agents', 'CONNECTIONS#default', 'GITHUB_APP#1', 'engineering', 'moves'),
    ('voc-agents', 'CONNECTIONS#default', 'LOG#2026-12-06T09:00:00+00:00#ab', 'engineering', 'moves'),
    ('voc-agents', 'CONNECTIONS#default#CI#c1', 'V#1', 'engineering', 'moves'),
    ('voc-agents', 'CONNECTIONS#default#SETUP', 'STATE#x', 'engineering_setup_states', 'ttl'),
    # (8.00.00) the engineering settings a workspace has of its own are copied into default; (stream A4) their history
    # into default's history partition, by the engineering audit's step; the Kiro key's rows stay
    ('voc-agents', 'SETTINGS#engineering', 'HARD_CAP', 'engineering_settings', 'moves'),
    ('voc-agents', 'SETTINGS#engineering', 'ROLE_MODELS', 'engineering_settings', 'moves'),
    ('voc-agents', 'SETTINGS#engineering', 'JUDGEMENT_FABLE', 'engineering_settings', 'moves'),
    ('voc-agents', 'SETTINGS#engineering', 'LOG#2026-12-06T09:00:00+00:00#ab', 'engineering_audit', 'moves'),
    ('voc-agents', 'SETTINGS#engineering', 'KIRO_KEY', 'deployment_settings', 'kept'),
    # (stream A4) the setup guide's progress is copied into default too, its history into default's history partition;
    # no other row is written there, so any other refuses
    ('voc-agents', 'SETTINGS#engineering_setup', 'config', 'engineering_settings', 'moves'),
    ('voc-agents', 'SETTINGS#engineering_setup', 'LOG#2026-12-06T09:00:00+00:00#ab', 'engineering_audit', 'moves'),
    ('voc-agents', 'SETTINGS#engineering_setup', 'other', 'unplaced', 'unplaced'),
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
    ('voc-aggregates', 'FEEDBACK_FORM', 'FORMDRAFT#sub#2026120110', 'form_sessions', 'ttl'),  # where the writer puts it
    ('voc-aggregates', 'FEEDBACK_FORM', 'FORMREPORTRATE#sub#2026120110', 'form_sessions', 'ttl'),
    ('voc-aggregates', 'FEEDBACK_FORM', 'FORMREPORT#f1#rep_1', 'feedback_forms', 'moves'),  # a saved AI report
])
def test_a_partition_the_design_splits_is_placed_by_its_sort_key(script, table, pk, sk, family, kind):
    form = script.families.classify(table, pk, sk)
    assert (form.family, form.kind) == (family, kind)


@pytest.mark.parametrize('pk', [f'CONNECTIONS#{WS}', f'CONNECTIONS#{WS}#CI#c1', f'ISSUE_RUN#{WS}', f'ISSUE_TRIAGE#{WS}'])
def test_the_engineering_agents_rows_under_a_workspace_id_are_that_workspaces(script, pk):
    """3g3-c: M2's engineering-agents copies (and, after the cut-over, the engineering agents' own rows) name default's
    id after their head, not as ``WS#``: a workspace's, never the deployment's, in voc-agents only."""
    assert script.families.classify('voc-agents', pk, 'x') is None
    assert script.families.classify('voc-aggregates', pk, 'x') is not None


@pytest.mark.parametrize('pk', ['CONNECTIONS#default', 'CONNECTIONS#ws_short', 'CONNECTIONSX#' + WS, f'ISSUE_RUNS#{WS}',
                                f'CONNECTIONS#{WS}X', f'ISSUE_TRIAGE#{WS}X#1'])  # an id with more after it
def test_a_scope_that_is_no_workspace_id_is_the_deployments(script, pk):
    assert script.families.classify('voc-agents', pk, 'x') is not None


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
    reports = tmp_path / 'reports'
    reports.mkdir(mode=0o755)
    written = script.write_report({'status': 'refused'}, reports / 'm1.json', reports)
    assert written.stat().st_mode & 0o777 == 0o600
    assert reports.stat().st_mode & 0o777 == 0o700  # the reports' own folder: its operator's alone
    assert json.loads(written.read_text('utf-8')) == {'status': 'refused'}


def test_a_report_never_writes_over_a_file_or_through_a_link(script, tmp_path):
    existing = tmp_path / 'old.json'  # a --report naming a file already there
    existing.write_text('{}', 'utf-8')
    with pytest.raises(FileExistsError):
        script.write_report({'status': 'refused'}, existing, tmp_path)
    assert existing.read_text('utf-8') == '{}'
    target = tmp_path / 'elsewhere.json'
    link = tmp_path / 'link.json'
    link.symlink_to(target)
    with pytest.raises(OSError, match=r'\[Errno \d+\]'):  # O_NOFOLLOW: the link is refused, not followed
        script.write_report({'status': 'refused'}, link, tmp_path)
    assert not target.exists()  # nothing written through the link


#: The table each settings kind's deployment row lives in, kept by hand from the owning modules named in
#: test_settings_scopes.py's maps (voc-aggregates else): a new kind in another table is added here.
SETTINGS_TABLES = {'radar': 'voc-radar', 'engineering': 'voc-agents', 'engineering_setup': 'voc-agents'}
#: Settings kinds the design does not place yet (the CHANGELOG's "Found"): their rows refuse as unplaced. (Stream A4
#: placed the last, ``engineering_setup``.)
SETTINGS_UNPLACED: set[str] = set()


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


def test_radars_settings_rows_beyond_its_three_are_a_blocker(script):
    """Radar's settings partition: config, brands and version move; any other sort key, a workspace refuses
    (radar_keys.py), is a blocker and refuses precondition 2."""
    for sk in ('config', 'brands', 'version'):
        assert script.families.classify('voc-radar', 'SETTINGS#radar', sk).kind == 'moves'
    for sk in ('legacy', 'configx'):
        assert script.families.classify('voc-radar', 'SETTINGS#radar', sk).kind == 'blocker'
    counts = script.families.count(_rows(script, ('voc-radar', 'SETTINGS#radar', 'legacy')))
    assert script.family_checks(counts, '')[1].passed is False


def test_a_run_alone_passes_precondition_2s_forms_once_its_step_copies_it(script):
    """A run queued and never started has its row in its agent's partition and no RUN# partition at all: since
    3g3-r1 the family moves with its step (``agent-runs``), so its rows no longer refuse precondition 2's forms."""
    counts = script.families.count(_rows(script, ('voc-agents', 'AGENT#a1', 'META'),
                                         ('voc-agents', 'AGENT#a1', 'RUN#r1')))
    forms = script.family_checks(counts, '')[1]
    assert forms.passed, forms.detail


@pytest.mark.parametrize(('row', 'passed'), [
    (('voc-aggregates', 'SETTINGS#brand', 'config'), True),  # settings: its step copies it
    (('voc-projects', 'PROJECT#company_personas', 'PERSONA#p1'), True),  # the persona library: its step copies it
    (('voc-projects', 'PROJECT#proj_1', 'META'), True),  # projects: the projects' wave's P1 copies it
    (('voc-projects', 'DOCSHARE#share_1', 'META'), True),  # docshares: the projects' wave's P3 copies them
    (('voc-agents', 'AGENT#a1', 'META'), True),  # agents: its step copies it
    (('voc-agents', 'AGENT#a1', 'RUN#r1'), True),  # agent_runs: its step copies a run's row (3g3-r1)
    (('voc-agents', 'RUN#r1', 'EVT#00000001'), True),  # and its journal
    (('voc-radar', 'RADARSCAN', 'LAST'), True),  # radar: its step copies it
    (('voc-aggregates', 'PRIORITIZATION', 'ROW#r1'), True),  # board: its step copies it
    (('voc-projects', 'LIBRARY', 'ITEM#i1'), True),  # library: the projects' wave's P4 copies it
    (('voc-participants', 'PROJECT#proj_1', 'LIST#l1'), True),  # projects' links: another table, P1's own step
    (('voc-projects', 'MCPGTOKEN', 'TOKEN#t1'), True),  # mcp_tokens: M3 stamps the row in place, no copy
    (('voc-aggregates', 'SETTINGS#email_intake', 'config'), True),  # the email inbox's caps: email-intake copies them
    (('voc-aggregates', 'EMAIL_INTAKE#stats', '2026-12-01'), True),  # its counters: the same step
    (('voc-watermarks', 'email_intake#thread#t1'), True),  # its dedupe rows: email-intake-dedupe copies them
])
def test_a_family_that_moves_with_no_m2_step_yet_refuses_precondition_2_named(script, row, passed):
    """voc-mp-e's finding 1 (D5): M1 never says ready while a family it places ``moves`` has no step to copy it, or
    the copy would leave its rows behind; the refusal names the family as a blocker's is."""
    counts = script.families.count(_rows(script, row))
    forms = script.family_checks(counts, '')[1]
    assert forms.passed is passed
    family = script.families.classify(*row).family
    assert (family in forms.detail) is not passed


@pytest.mark.parametrize(('row', 'pair'), [
    (('voc-agents', 'AGENT#a1', 'META'), ('voc-agents', 'agents')),
    (('voc-aggregates', 'PRIORITIZATION', 'ROW#r1'), ('voc-aggregates', 'board')),
    (('voc-radar', 'RADARSCAN', 'LAST'), ('voc-radar', 'radar')),
    (('voc-feature-requests', 'BOARD#brd_0a1b2c3d', 'META'), ('voc-feature-requests', 'feedback_boards')),
], ids=['agents', 'board', 'radar', 'feedback-boards'])
def test_a_family_whose_step_is_taken_out_refuses_precondition_2_named(script, monkeypatch, row, pair):
    """Every family placed ``moves`` has its step now (7.430.00's board the last), so the cases above all pass: the
    refusal itself is held here, ``STEPPED`` with one family's step taken out, the shape a family placed later has
    until its step lands. Precondition 2 refuses, naming the family; with the step back it passes."""
    counts = script.families.count(_rows(script, row))
    family = script.families.classify(*row).family
    assert script.family_checks(counts, '')[1].passed is True
    monkeypatch.setattr(script.families, 'STEPPED', script.families.STEPPED - {pair})
    forms = script.family_checks(counts, '')[1]
    assert forms.passed is False
    assert family in forms.detail
    assert forms.detail.startswith('rows of families with no workspace form or no M2 step yet: ')
    monkeypatch.undo()
    assert script.family_checks(counts, '')[1].passed is True  # the step back: it passes again


def test_every_family_m1_counts_as_waiting_or_stepped_is_one_m1_places_moves(script):
    """The two lists name only families the forms place: a typo would pass a family silently. A stepped family is
    placed ``moves`` (3g3-c's ``engineering`` too, since default's delete and the erasure reach it: no stepped family
    is a blocker any more); a family moved in place is placed ``moves``."""
    placed = {form.kind: set() for form in script.families.FORMS}
    for form in (*script.families.FORMS, *script.families.FALLBACK.values()):
        placed.setdefault(form.kind, set()).add((form.table, form.family))
    moves = placed['moves']
    assert moves >= script.families.STEPPED
    assert script.families.STEPPED & placed['blocker'] == set()
    assert {family for _table, family in moves} >= script.families.MOVED_IN_PLACE
    assert not {family for _table, family in script.families.STEPPED} & script.families.MOVED_IN_PLACE


def test_a_family_stepped_in_one_table_still_waits_in_another(script):
    """``projects`` moves in voc-projects and voc-participants, a step over each (P1): a family's step covers its own
    table only, so its rows in a table no step walks still wait."""
    assert not script.families.awaiting_step('projects', 'moves', ['voc-projects', 'voc-participants'])
    # voc-agents holds no project row: a stand-in for a third table no projects step walks
    assert script.families.awaiting_step('projects', 'moves', ['voc-projects', 'voc-agents'])
    assert not script.families.awaiting_step('settings', 'moves', ['voc-aggregates'])
    assert script.families.awaiting_step('settings', 'moves', ['voc-aggregates', 'voc-projects'])
    assert not script.families.awaiting_step('mcp_tokens', 'moves', ['voc-projects'])
    assert not script.families.awaiting_step('anything', 'blocker', ['voc-projects'])  # a blocker refuses as one


def test_the_report_names_a_family_and_a_prefix_waiting_for_its_step(script, monkeypatch):
    """Every family placed ``moves`` has its step now (the board's the last): the report is held to a ``STEPPED`` with
    the board's taken out, the shape a family placed later would have until its step lands."""
    monkeypatch.setattr(script.families, 'STEPPED', script.families.STEPPED - {('voc-aggregates', 'board')})
    counts = script.families.count(_rows(script, ('voc-aggregates', 'PRIORITIZATION', 'x'),
                                         ('voc-aggregates', 'SETTINGS#brand', 'config')))
    shown = script.families_block(counts)
    assert (shown['board'].get('awaiting_step'), 'awaiting_step' in shown['settings']) == (True, False)
    # A prefix placed ``moves`` whose step has not landed (none today since 7.436.00: the rule's own case).
    prefixes = script.prefixes_block({'later/': script.quiet.PrefixCount('moves', current=1),
                                      'memory-imports/': script.quiet.PrefixCount('moves', current=1)})
    assert (prefixes['later/'].get('awaiting_step'), 'awaiting_step' in prefixes['memory-imports/']) == (True, False)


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
    every = [{'ResourceType': 'AWS::DynamoDB::Table', 'LogicalResourceId': f'{logical}A1B2C3D4',
              'PhysicalResourceId': base}
             for base, logical in script.FAMILY_TABLE_LOGICAL_IDS.items()]
    without_optional = [r for r in every if not r['LogicalResourceId'].startswith('EngineeringTable')]
    assert set(script.family_table_names(without_optional)) == set(script.FAMILY_TABLE_LOGICAL_IDS) - {
        'voc-engineering'}
    for required in ('FeedbackTable', 'FeatureRequestsTable'):  # the boards' table is always deployed
        with pytest.raises(script.SetupError, match=f'no {required}'):
            script.family_table_names([r for r in every if not r['LogicalResourceId'].startswith(required)])


# ── A deleted project's leftover review links (precondition 0) ───────────────

def test_a_deleted_projects_leftover_links_refuse_by_project_and_say_to_sweep(script):
    report = _run(script, _readers(script, deleted_links=lambda _pages: {'proj_a': 2, 'proj_b': 1}))
    check = next(row for row in report['checks'] if row['name'] == 'no_deleted_project_links')
    assert (report['status'], check['passed'], check['precondition']) == ('refused', False, 0)
    assert check['detail'].startswith('3 review links of 2 deleted projects (proj_a, proj_b): run '
                                      'scripts/projects/sweep_deleted_project_reviews.py first')


def test_no_leftover_link_passes_and_a_reading_not_made_refuses(script):
    passed = _run(script, _readers(script))
    assert next(row for row in passed['checks'] if row['name'] == 'no_deleted_project_links')['passed'] is True

    def capped(_pages: int) -> dict[str, int]:
        raise script.quiet.CapReached('more than 3 pages of the review links registry')

    refused = _run(script, _readers(script, deleted_links=capped))
    check = next(row for row in refused['checks'] if row['name'] == 'no_deleted_project_links')
    assert (refused['status'], check['passed']) == ('refused', False)
    assert 'more than 3 pages of the review links registry' in check['detail']

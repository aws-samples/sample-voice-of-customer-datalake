"""``scripts/workspaces/migration_quiet.py``: the migration's dry run, M1b-2 (docs/multi-workspace.md "Quiescence",
"The scheduled jobs" and "What moves: the S3 prefixes"). What of the deployment still runs, which schedules serve it,
and its objects by prefix: counts only, in bounded readings, and a reading not made never reads as quiet.
"""
from __future__ import annotations

import re
import sys
from datetime import UTC, datetime, timedelta, timezone
from typing import Any
from unittest.mock import MagicMock

import pytest
from moto import mock_aws

from shared.test.moto_tables import create_pk_sk_table, create_table_with_gsi1
from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_quiet.py'
WS = 'ws_01HZY5W2X3C4V5B6N7M8K9J0H1'
NOW = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)


@pytest.fixture
def quiet():
    loaded = 'migration_quiet' in sys.modules
    module = load_module_from_path('migration_quiet', _SCRIPT)
    try:
        yield module
    finally:
        if not loaded:
            sys.modules.pop('migration_quiet', None)


def _indexed(name: str, index: str) -> Any:
    import boto3

    return create_table_with_gsi1(boto3.resource('dynamodb', region_name='us-east-1'), name, index)


# ── The verdicts ─────────────────────────────────────────────────────────────

def test_quiet_only_when_every_kind_of_work_was_read_and_none_runs(quiet):
    assert quiet.work_verdict(dict.fromkeys(quiet.WORK, 0))[0] is True
    passed, detail = quiet.work_verdict({**dict.fromkeys(quiet.WORK, 0), 'jobs': 2, 'executions': None})
    assert (passed, detail) == (False, 'running: jobs: 2; not read: executions')
    assert quiet.work_verdict({})[0] is False  # nothing read is never quiet
    assert quiet.is_quiet({'q': 0}, dict.fromkeys(quiet.WORK, 0)) is True
    assert quiet.is_quiet({'q': None}, dict.fromkeys(quiet.WORK, 0)) is False
    assert quiet.is_quiet({'q': 0}, {**dict.fromkeys(quiet.WORK, 0), 'runs': None}) is False


@pytest.mark.parametrize('kind', ['jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports',
                                  'erasures', 'reprocess', 'runs', 'executions'])
def test_each_kind_of_work_alone_running_or_not_read_refuses(quiet, kind):
    assert kind in quiet.WORK
    zeros = dict.fromkeys(quiet.WORK, 0)
    assert quiet.work_verdict({**zeros, kind: 1}) == (False, f'running: {kind}: 1')
    assert quiet.work_verdict({**zeros, kind: None}) == (False, f'not read: {kind}')
    assert quiet.is_quiet({}, {**zeros, kind: 1}) is False
    assert quiet.is_quiet({}, {**zeros, kind: None}) is False


class _Clock:
    """A clock the sleeps move (or not, ``frozen``), and the samples taken."""

    def __init__(self, frozen: bool = False):
        self.now, self.frozen, self.slept = 0.0, frozen, []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        if not self.frozen:
            self.now += seconds


def test_the_wait_samples_again_until_quiet_and_stops_there(quiet):
    clock, answers = _Clock(), iter([3, 1, 0, 0])
    last, taken = quiet.settle(lambda: next(answers), lambda count: count == 0, 300, 30, clock, clock.sleep)
    assert (last, taken, clock.slept) == (0, 3, [30, 30])


def test_the_wait_ends_at_its_deadline_with_what_it_last_saw(quiet):
    clock = _Clock()
    last, taken = quiet.settle(lambda: 'busy', lambda _x: False, 70, 30, clock, clock.sleep)
    assert (last, taken, clock.slept) == ('busy', 4, [30, 30, 10])


def test_a_slow_sample_ends_the_wait_at_its_deadline_and_never_sleeps_a_negative_time(quiet):
    clock = _Clock()

    def slow():  # each reading takes 50 s
        clock.now += 50
        return 'busy'

    _last, taken = quiet.settle(slow, lambda _x: False, 90, 30, clock, clock.sleep)
    assert (taken, clock.slept) == (2, [30])  # 50 s read, 30 s slept, 50 s read: past the deadline, so it stops
    assert all(seconds > 0 for seconds in clock.slept)


def test_the_wait_is_bounded_by_its_input_even_when_the_clock_stands_still(quiet):
    clock = _Clock(frozen=True)
    _last, taken = quiet.settle(lambda: 'busy', lambda _x: False, 90, 30, clock, clock.sleep)
    assert taken == 4  # one, then ceil(90 / 30) more, whatever the clock says


@pytest.mark.parametrize('wait', [0, -5])
def test_no_wait_is_one_sample(quiet, wait):
    clock = _Clock()
    assert quiet.settle(lambda: 'busy', lambda _x: False, wait, 30, clock, clock.sleep) == ('busy', 1)
    assert clock.slept == []


def test_a_schedule_on_with_no_deployment_skip_refuses_one_off_does_not(quiet):
    on, off, unread = (quiet.Schedule('RetentionSchedule', True), quiet.Schedule('Schedulewebscraper', False),
                       quiet.Schedule('RadarScanSchedule', None))
    assert quiet.schedules_verdict([off]) == (True, ('1 schedules, each skipping the deployment or off (off: '
                                                     'Schedulewebscraper)'))
    assert quiet.schedules_verdict([on, off, unread]) == (
        False, ('on with no deployment skip (M3 builds each): RetentionSchedule; state not read: RadarScanSchedule; '
                'off: Schedulewebscraper'))
    assert quiet.schedules_verdict([on], frozenset({'RetentionSchedule'}))[0] is True  # once M3 builds its skip
    assert 'RetentionSchedule' not in quiet.SCHEDULE_SKIPS  # M3's slices add each skip and its name


def _describe_rule(Name: str, EventBusName: str = 'default') -> dict[str, Any]:  # boto3's keywords
    """A rule is found only on its own bus, as EventBridge finds it."""
    return {('default', 'b-voc-retention-schedule'): {'ScheduleExpression': 'cron(15 4 * * ? *)', 'State': 'ENABLED'},
            ('bus', 'b-voc-inbox'): {'EventPattern': '{}', 'State': 'ENABLED'}}[(EventBusName, Name)]


def test_the_stacks_schedules_are_the_rules_with_a_schedule_and_the_schedulers(quiet):
    events, scheduler = MagicMock(), MagicMock()
    events.describe_rule.side_effect = _describe_rule
    scheduler.get_schedule.return_value = {'State': 'DISABLED'}
    scheduler.list_schedules.side_effect = [  # a group's run-time schedules, two pages; their names never shown
        {'Schedules': [{'Name': 'run-r1', 'State': 'ENABLED'}, {'Name': 'run-r2', 'State': 'DISABLED'}],
         'NextToken': 't'},
        {'Schedules': [{'Name': 'run-r3'}]}]  # a state not read counts as on, never as off
    resources = [
        {'ResourceType': 'AWS::Events::Rule', 'LogicalResourceId': 'RetentionScheduleA1B2C3D4',
         'PhysicalResourceId': 'b-voc-retention-schedule'},
        {'ResourceType': 'AWS::Events::Rule', 'LogicalResourceId': 'InboxRuleA1B2C3D4',
         'PhysicalResourceId': 'bus|b-voc-inbox'},
        {'ResourceType': 'AWS::Scheduler::Schedule', 'LogicalResourceId': 'EngineeringCrossRunLearnSchedule',
         'PhysicalResourceId': 'b-voc-eng-cross-run-learn'},
        {'ResourceType': 'AWS::Scheduler::ScheduleGroup', 'LogicalResourceId': 'EngineeringReactionsGroup',
         'PhysicalResourceId': 'b-voc-eng-reactions'},
        {'ResourceType': 'AWS::SQS::Queue', 'PhysicalResourceId': 'q'}]
    schedules = quiet.stack_schedules(events, scheduler, resources, 5)
    assert schedules == [quiet.Schedule('RetentionSchedule', True),
                         quiet.Schedule('EngineeringCrossRunLearnSchedule', False),
                         quiet.Schedule('EngineeringReactionsGroup (2 made at run time)', True)]
    scheduler.get_schedule.assert_called_once_with(Name='b-voc-eng-cross-run-learn')
    assert 'run-r1' not in str(schedules)


def test_a_schedule_group_past_its_cap_refuses(quiet):
    scheduler = MagicMock()
    scheduler.list_schedules.return_value = {'Schedules': [], 'NextToken': 't'}
    resources = [{'ResourceType': 'AWS::Scheduler::ScheduleGroup', 'LogicalResourceId': 'G', 'PhysicalResourceId': 'g'}]
    with pytest.raises(quiet.CapReached, match='more than 2 pages of a schedule group'):
        quiet.stack_schedules(MagicMock(), scheduler, resources, 2)


# ── The readers of running work ──────────────────────────────────────────────

@mock_aws
def test_the_deployments_pending_and_running_jobs_are_counted_never_a_workspaces(quiet):
    jobs = _indexed('voc-jobs', quiet.JOB_STATUS_INDEX)
    rows = [('STATUS#running', 'j1'), ('STATUS#pending', 'j2'), ('STATUS#completed', 'j3'),
            (f'WS#{WS}#STATUS#running', 'j4')]
    for index_pk, job in rows:
        jobs.put_item(Item={'pk': f'PROJECT#p#{job}', 'sk': f'JOB#{job}', 'gsi1pk': index_pk, 'gsi1sk': '2026'})
    assert quiet.jobs_running(jobs, 10) == 2


@mock_aws
def test_the_deployments_active_agent_runs_are_counted(quiet):
    agents = _indexed('voc-agents', quiet.AGENTS_INDEX)
    agents.put_item(Item={'pk': 'AGENT#a', 'sk': 'RUN#r1', 'gsi1pk': 'RUNS_ACTIVE', 'gsi1sk': '1#r1'})
    agents.put_item(Item={'pk': 'AGENT#a', 'sk': 'RUN#r2', 'gsi1pk': f'WS#{WS}#RUNS_ACTIVE', 'gsi1sk': '1#r2'})
    agents.put_item(Item={'pk': 'AGENT#a', 'sk': 'META', 'gsi1pk': 'AGENTS', 'gsi1sk': 'a'})
    assert quiet.agent_runs_active(agents, 10) == 1


@mock_aws
def test_a_product_extract_lock_is_held_only_when_set_and_fresh(quiet):
    import boto3

    projects = create_pk_sk_table('voc-projects')
    for project in ('p1', 'p2', 'p3', 'p4', 'p5'):
        projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': project})
    projects.put_item(Item={'pk': 'PROJECT#p5', 'sk': 'PRODUCT_EXTRACT', 'lock_id': 'l'})  # no start: held
    fresh, stale = NOW.timestamp() - 60, NOW.timestamp() - quiet.EXTRACT_STALE_SECONDS - 1
    projects.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'PRODUCT_EXTRACT', 'lock_id': 'l', 'started_epoch': int(fresh)})
    projects.put_item(Item={'pk': 'PROJECT#p2', 'sk': 'PRODUCT_EXTRACT', 'lock_id': 'l', 'started_epoch': int(stale)})
    projects.put_item(Item={'pk': 'PROJECT#p3', 'sk': 'PRODUCT_EXTRACT', 'released_at': 'x', 'started_epoch': 1})
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    assert quiet.extract_locks_held(dynamodb, projects, 10, NOW) == 2  # p1 and p5; p4 has no lock row


@mock_aws
def test_the_product_documents_still_being_extracted_are_counted(quiet):
    projects = create_pk_sk_table('voc-projects')
    for project in ('p1', 'p2'):
        projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': project})
    rows = [('PROJECT#p1', 'PRODUCT_DOC#d1', 'extracting'), ('PROJECT#p1', 'PRODUCT_DOC#d2', 'pending'),
            ('PROJECT#p1', 'PRODUCT_DOC#d3', 'ready'), ('PROJECT#p2', 'PRODUCT_DOC#d4', 'failed'),
            ('PROJECT#p2', 'META', 'pending'), (f'WS#{WS}#PROJECT#p9', 'PRODUCT_DOC#d5', 'extracting')]
    for pk, sk, status in rows:
        projects.put_item(Item={'pk': pk, 'sk': sk, 'status': status})
    assert quiet.product_docs_extracting(projects, 10) == 2


@mock_aws
def test_the_plans_approved_or_running_are_counted(quiet):
    agents = create_pk_sk_table('voc-agents')
    rows = [('PLAN#p1', 'META', 'approved'), ('PLAN#p2', 'META', 'running'), ('PLAN#p3', 'META', 'completed'),
            ('PLAN#p1', 'STEP#s1', 'running'), ('AGENT#a', 'META', 'running')]
    for pk, sk, status in rows:
        agents.put_item(Item={'pk': pk, 'sk': sk, 'status': status})
    assert quiet.plans_live(agents, 10) == 2


@mock_aws
def test_the_deployments_memory_imports_still_being_read_are_counted(quiet):
    memory = create_pk_sk_table('voc-memory')
    rows = [('MEMIMPORT', 'imp_1', 'queued'), ('MEMIMPORT', 'imp_2', 'processing'), ('MEMIMPORT', 'imp_3', 'completed'),
            (f'WS#{WS}#MEMIMPORT', 'imp_4', 'processing')]
    for pk, sk, status in rows:
        memory.put_item(Item={'pk': pk, 'sk': sk, 'status': status})
    assert quiet.memory_imports_live(memory, 10) == 2


def test_the_plans_and_imports_states_are_their_writers(quiet):
    from shared import memory_store, plans_store

    assert quiet.PLAN_LIVE == plans_store.ACTIVE_PLAN_STATUSES
    assert quiet.MEMORY_IMPORT_PK == memory_store.IMPORT_PK
    handler = (repo_root() / 'lambda' / 'api' / 'memory_handler.py').read_text('utf-8')
    extractor = (repo_root() / 'lambda' / 'memory' / 'extractor' / 'handler.py').read_text('utf-8')
    assert f"'status': '{quiet.MEMORY_IMPORT_LIVE[0]}'" in handler
    assert f"'{quiet.MEMORY_IMPORT_LIVE[1]}'" in extractor


def test_the_extractions_states_are_the_extractors(quiet):
    source = (repo_root() / 'lambda' / 'product_doc_extractor' / 'handler.py').read_text('utf-8')
    assert f'NON_TERMINAL_STATUSES = {quiet.DOC_EXTRACTING!r}' in source
    keys = (repo_root() / 'lambda' / 'shared' / 'project_keys.py').read_text('utf-8')
    assert f"PRODUCT_DOC_SK_PREFIX: Final = '{quiet.PRODUCT_DOC_SK}'" in keys


@mock_aws
def test_every_batch_of_projects_and_every_projects_documents_are_read(quiet):
    """A held lock and a pending document both in the last of 101 projects (the second batch of a hundred)."""
    import boto3

    projects = create_pk_sk_table('voc-projects')
    for index in range(101):
        projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': f'p{index:03d}'})
    for project in ('p000', 'p099', 'p100'):  # each batch's first and last: every batch whole, every count added
        projects.put_item(Item={'pk': f'PROJECT#{project}', 'sk': 'PRODUCT_EXTRACT', 'lock_id': 'l',
                                'started_epoch': int(NOW.timestamp())})
    projects.put_item(Item={'pk': 'PROJECT#p100', 'sk': 'PRODUCT_DOC#d', 'status': 'pending'})
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    assert quiet.extract_locks_held(dynamodb, projects, 10, NOW) == 3
    assert quiet.product_docs_extracting(projects, 10) == 1


_LOCK_WINDOW = 16 * 60  # shared/product_proposals.py LOCK_STALE_SECONDS (held to it above)


@pytest.mark.parametrize(('age', 'held'), [(_LOCK_WINDOW, True), (_LOCK_WINDOW + 1, False), (_LOCK_WINDOW - 1, True)])
def test_a_lock_is_held_up_to_its_stale_window_exactly(quiet, age, held):
    assert quiet._started_since(NOW.timestamp() - age, NOW.timestamp() - quiet.EXTRACT_STALE_SECONDS) is held


def test_the_registry_and_the_erasures_past_their_cap_refuse(quiet):
    table = MagicMock()
    table.query.return_value = {'Items': [{'sk': 'p'}], 'LastEvaluatedKey': {'pk': 'x'}}
    with pytest.raises(quiet.CapReached, match='more than 2 pages of the project registry'):
        quiet.product_docs_extracting(table, 2)
    with pytest.raises(quiet.CapReached, match='more than 2 pages of the erasure jobs'):
        quiet.erasures_live(table, 2, NOW)


def test_the_roots_markers_and_versions_add_up_across_pages(quiet):
    s3 = MagicMock()
    s3.list_object_versions.side_effect = [
        {'DeleteMarkers': [{'Key': 'a'}], 'Versions': [{'Key': 'b', 'IsLatest': False}], 'IsTruncated': True,
         'NextKeyMarker': 'b'},
        {'DeleteMarkers': [{'Key': 'c'}], 'Versions': [{'Key': 'd', 'IsLatest': False}, {'Key': 'e', 'IsLatest': True}],
         'IsTruncated': False}]
    _tops, root = quiet.top_prefixes(s3, 'raw', 5)
    assert (root.current, root.noncurrent, root.markers) == (1, 2, 2)


def test_a_prefixs_versions_and_markers_add_up_across_pages(quiet):
    bucket = _Bucket([('raw/a', False), ('raw/b', False), ('raw/c', False), ('raw/d', True)],
                     markers=('raw/x', 'raw/y'))
    entry = quiet.count_versions(bucket, 'raw', 'raw/', 'moves', 10)['raw/']
    assert (entry.current, entry.noncurrent, entry.markers) == (1, 3, 2)


def test_two_hidden_prefixes_and_a_blockers_folders_add_up_in_the_report(quiet):
    bucket = _Bucket([('one/a', True), ('one/a', False), ('two/b', True), ('two/b', False)],
                     markers=('one/m', 'two/m'))
    hidden = quiet.bucket_counts(bucket, 'raw', quiet.RAW_PREFIXES, quiet.UNPLACED, 10)['<other prefixes>']
    assert (hidden.current, hidden.noncurrent, hidden.markers) == (2, 2, 2)
    total = quiet.blocker_bucket_count(bucket, 'eng', 10)
    assert (total.current, total.noncurrent, total.markers) == (2, 2, 2)


def test_a_watched_engineering_run_is_live_work_and_none_without_the_table(quiet):
    """3g3-c Option A's rest, slice 2: a run the supervisor still watches counts busy (``WS#default#RUNS`` /
    ``RUN#…``, read strongly consistent, counted), whatever started it and while it waits on a person; a deployment
    without the engineering agents has none."""
    table = MagicMock()
    table.query.return_value = {'Count': 2}
    assert quiet.engineering_runs_live(table, 5) == 2
    asked = table.query.call_args.kwargs
    assert (asked['ConsistentRead'], asked['Select'], asked['ExpressionAttributeValues']) == (
        True, 'COUNT', {':p': 'WS#default#RUNS', ':run': 'RUN#'})
    assert quiet.engineering_runs_live(None, 5) == 0
    assert 'engineering_runs' in quiet.WORK


def test_the_engineering_buckets_objects_are_counted_by_key(quiet):
    """3g3-c Option A: the agents' objects under their literal scope move (E2's step copies them, a stepped prefix, so
    they never refuse); a workspace's own (``ws/<id>/``: default's copies) are counted and shown, kept, never refused;
    anything else is unplaced, together, never by its name. Across pages, markers included."""
    bucket = _Bucket([('ws/default/runs/r1/manifest.json', True), ('ws/default/runs/r1/manifest.json', False),
                      ('ws/default/t/c1.jsonl', True), (f'ws/{WS}/runs/r1/manifest.json', True),
                      ('ws/not-an-id/x', True), ('elsewhere/y', True)],
                     markers=('ws/default/gone.json', f'ws/{WS}/gone.json'))
    counts = quiet.engineering_bucket_counts(bucket, 'eng', 10)
    shown = {name: (entry.kind, entry.current, entry.noncurrent, entry.markers) for name, entry in counts.items()}
    assert shown == {'engineering workspace:ws/default/': ('moves', 2, 1, 1),
                     'engineering workspace:ws/<workspace ids>/': ('kept', 1, 0, 1),
                     'engineering workspace:other': ('unplaced', 2, 0, 0)}
    moving = {name: entry for name, entry in counts.items() if entry.kind != quiet.UNPLACED}
    copied = '2 current objects to copy; noncurrent versions counted, never copied'
    assert quiet.prefixes_verdict(moving) == (True, copied)
    assert quiet.prefixes_verdict(counts)[0] is False


def test_the_engineering_buckets_count_has_its_page_cap(quiet):
    bucket = _Bucket([('ws/default/a', True), ('ws/default/b', True), ('ws/default/c', True)])
    with pytest.raises(quiet.CapReached):
        quiet.engineering_bucket_counts(bucket, 'eng', 1)


def test_a_time_with_another_offset_is_read_as_its_own(quiet):
    five_minutes_ago_elsewhere = (NOW - timedelta(minutes=5)).astimezone(timezone(timedelta(hours=-5))).isoformat()
    assert quiet.erasure_row_live({'sk': 'SRCLOCK#s', 'locked_at': five_minutes_ago_elsewhere}, NOW) is True


def test_a_schedule_whose_state_was_not_read_refuses_alone(quiet):
    assert quiet.schedules_verdict([quiet.Schedule('S', None)]) == (False, 'state not read: S')


def test_every_page_of_the_top_level_and_of_the_registry_counts(quiet):
    s3 = MagicMock()
    s3.list_object_versions.side_effect = [
        {'CommonPrefixes': [{'Prefix': 'company-context/'}], 'IsTruncated': True, 'NextKeyMarker': 'k'},
        {'CommonPrefixes': [{'Prefix': 'raw/'}], 'IsTruncated': False}]
    assert quiet.top_prefixes(s3, 'raw', 5)[0] == ['company-context/', 'raw/']
    registry = iter([{'Items': [{'sk': 'p1'}], 'LastEvaluatedKey': {'sk': 'p1'}}, {'Items': [{'sk': 'p2'}]}])

    def query(**call):  # the registry in two pages; each project's documents answered by the project asked
        project = call['ExpressionAttributeValues'][':p']
        return next(registry) if project == 'PROJECT_IDS' else {'Count': 1 if project == 'PROJECT#p1' else 0}

    projects = MagicMock()
    projects.query.side_effect = query
    assert quiet.product_docs_extracting(projects, 5) == 1  # p1's document, on the registry's first page
    assert projects.query.call_args_list[1].kwargs['ExclusiveStartKey'] == {'sk': 'p1'}


def test_every_page_of_the_erasures_counts(quiet):
    recent = (NOW - timedelta(minutes=5)).isoformat()
    table = MagicMock()
    table.query.side_effect = [
        {'Items': [{'sk': 'er_1', 'status': 'running', 'progress_at': recent}], 'LastEvaluatedKey': {'sk': 'er_1'}},
        {'Items': [{'sk': 'er_2', 'status': 'completed'}]}]
    assert quiet.erasures_live(table, 5, NOW) == 1
    assert table.query.call_args_list[1].kwargs['ExclusiveStartKey'] == {'sk': 'er_1'}


@pytest.mark.parametrize(('minutes', 'live'), [(59, True), (61, False), (31, True)])
def test_an_erasure_is_live_up_to_its_hour(quiet, minutes, live):
    moved = (NOW - timedelta(minutes=minutes)).isoformat()
    assert quiet.erasure_row_live({'sk': 'er_1', 'status': 'running', 'progress_at': moved}, NOW) is live
    assert quiet.erasure_row_live({'sk': 'SRCLOCK#s', 'locked_at': moved}, NOW) is live


def test_at_the_hour_itself_a_lock_is_held_and_a_job_is_stale_as_the_erasure_reads_them(quiet):
    hour = (NOW - timedelta(hours=1)).isoformat()
    assert quiet.erasure_row_live({'sk': 'SRCLOCK#s', 'locked_at': hour}, NOW) is True  # put_free_lock
    assert quiet.erasure_row_live({'sk': 'er_1', 'status': 'running', 'progress_at': hour}, NOW) is False


def test_an_erasure_is_judged_by_its_last_progress_before_its_creation(quiet):
    """Created three hours ago, progressed five minutes ago: still running."""
    item = {'sk': 'er_1', 'status': 'running', 'created_at': (NOW - timedelta(hours=3)).isoformat(),
            'progress_at': (NOW - timedelta(minutes=5)).isoformat()}
    assert quiet.erasure_row_live(item, NOW) is True


def test_one_run_time_schedule_on_is_listed_and_refuses(quiet):
    scheduler = MagicMock()
    scheduler.list_schedules.return_value = {'Schedules': [{'Name': 'r', 'State': 'ENABLED'}]}
    resources = [{'ResourceType': 'AWS::Scheduler::ScheduleGroup', 'LogicalResourceId': 'G', 'PhysicalResourceId': 'g'}]
    schedules = quiet.stack_schedules(MagicMock(), scheduler, resources, 5)
    assert schedules == [quiet.Schedule('G (1 made at run time)', True)]
    assert quiet.schedules_verdict(schedules) == (
        False, 'on with no deployment skip (M3 builds each): G (1 made at run time)')


def test_an_erasure_job_a_second_under_its_hour_is_live(quiet):
    moved = (NOW - timedelta(hours=1) + timedelta(seconds=1)).isoformat()
    assert quiet.erasure_row_live({'sk': 'er_1', 'status': 'running', 'progress_at': moved}, NOW) is True


@pytest.mark.parametrize(('state', 'read'), [('ENABLED', True), ('DISABLED', False), ('PAUSED', None), (None, None)])
def test_a_schedule_state_not_known_is_not_read_never_off(quiet, state, read):
    scheduler = MagicMock()
    scheduler.get_schedule.return_value = {'State': state} if state else {}
    resources = [{'ResourceType': 'AWS::Scheduler::Schedule', 'LogicalResourceId': 'S', 'PhysicalResourceId': 's'}]
    assert quiet.stack_schedules(MagicMock(), scheduler, resources, 5) == [quiet.Schedule('S', read)]


def test_a_product_extract_reading_left_unprocessed_is_not_read(quiet):
    projects, dynamodb = MagicMock(), MagicMock()
    projects.name = 'voc-projects'
    projects.query.return_value = {'Items': [{'sk': 'p1'}]}
    dynamodb.batch_get_item.return_value = {'Responses': {}, 'UnprocessedKeys': {'voc-projects': {'Keys': [{}]}}}
    assert quiet.extract_locks_held(dynamodb, projects, 10, NOW) is None


_RECENT, _OLD = (NOW - timedelta(minutes=5)).isoformat(), (NOW - timedelta(hours=2)).isoformat()


@pytest.mark.parametrize(('item', 'live'), [
    ({'sk': 'er_1', 'status': 'running', 'progress_at': _RECENT}, True),
    ({'sk': 'er_1', 'status': 'queued', 'created_at': _RECENT}, True),
    ({'sk': 'er_1', 'status': 'running', 'progress_at': _OLD, 'created_at': _OLD}, False),  # its worker died
    ({'sk': 'er_1', 'status': 'running', 'progress_at': 'x', 'created_at': _RECENT}, True),  # the next readable time
    ({'sk': 'er_1', 'status': 'running'}, True),  # no time to read: never quiet on what cannot be read
    ({'sk': 'er_1', 'status': 'completed', 'progress_at': _RECENT}, False),
    ({'sk': 'er_1', 'status': 'running', 'progress_at': _RECENT, 'workspace_id': WS}, False),  # a workspace's
    ({'sk': 'SRCLOCK#s', 'locked_at': _RECENT}, True),
    ({'sk': 'SRCLOCK#s', 'locked_at': _OLD}, False),  # stale
    ({'sk': 'SRCLOCK#s', 'locked_at': NOW.isoformat(), 'released_at': 'x'}, False),
    ({'sk': 'SRCLOCK#s', 'locked_at': 'not a time'}, True),
    ({'sk': 'SRCLOCK#s', 'locked_at': '2026-12-04T11:30:00'}, True),  # no zone: read as UTC, as the code does
    ({'sk': 'SRCLOCK#s', 'locked_at': '2026-12-04T10:30:00'}, False),
    ({'sk': 'LOCK'}, False),
])
def test_an_erasure_row_is_live_while_its_job_runs_or_its_lock_is_held(quiet, item, live):
    assert quiet.erasure_row_live(item, NOW) is live


@mock_aws
def test_the_erasures_and_the_reprocess_lock_are_read_from_their_rows(quiet):
    aggregates = create_pk_sk_table('voc-aggregates')
    aggregates.put_item(Item={'pk': 'JOB#erasure', 'sk': 'er_1', 'status': 'running', 'progress_at': _RECENT})
    aggregates.put_item(Item={'pk': 'JOB#erasure', 'sk': 'er_2', 'status': 'running', 'progress_at': _OLD})
    aggregates.put_item(Item={'pk': 'JOB#erasure', 'sk': 'er_3', 'status': 'completed'})
    aggregates.put_item(Item={'pk': 'JOB#erasure', 'sk': 'er_4', 'status': 'running', 'progress_at': _RECENT,
                              'workspace_id': WS})  # a workspace's
    aggregates.put_item(Item={'pk': 'JOB#erasure', 'sk': 'SRCLOCK#app', 'locked_at': _RECENT})  # held
    aggregates.put_item(Item={'pk': 'JOB#erasure', 'sk': 'SRCLOCK#web', 'locked_at': _RECENT, 'released_at': 'x'})
    assert quiet.erasures_live(aggregates, 10, NOW) == 2  # er_1 and the held lock
    assert quiet.reprocess_held(aggregates) == 0
    aggregates.put_item(Item={'pk': 'JOB#category_reprocess', 'sk': 'LOCK', 'active_job_id': 'rp_1'})
    assert quiet.reprocess_held(aggregates) == 1


@mock_aws
def test_a_stale_source_lock_read_from_its_row_is_not_held(quiet):
    aggregates = create_pk_sk_table('voc-aggregates')
    aggregates.put_item(Item={'pk': 'JOB#erasure', 'sk': 'SRCLOCK#old', 'locked_at': _OLD})
    assert quiet.erasures_live(aggregates, 10, NOW) == 0  # its time read from the row: two hours old


def test_a_count_reads_every_page_from_where_the_last_ended(quiet):
    table = MagicMock()
    table.query.side_effect = [{'Count': 2, 'LastEvaluatedKey': {'pk': 'a'}}, {'Count': 3}]
    assert quiet.agent_runs_active(table, 5) == 5
    assert table.query.call_args_list[1].kwargs['ExclusiveStartKey'] == {'pk': 'a'}


def test_the_reprocess_lock_is_read_consistently(quiet):
    table = MagicMock()
    table.get_item.return_value = {}
    assert quiet.reprocess_held(table) == 0
    assert table.get_item.call_args.kwargs['ConsistentRead'] is True


@mock_aws
def test_the_running_source_scraper_and_manual_import_runs_are_the_deployments(quiet):
    aggregates = create_pk_sk_table('voc-aggregates')
    rows = [('SOURCE_RUN#app', 'e1', 'running', {}), ('SOURCE_RUN#app', 'e2', 'completed', {}),
            ('SCRAPER_RUN#s', 'e3', 'running', {}), (f'WS#{WS}#SOURCE_RUN#app', 'e4', 'running', {}),
            ('MANUAL_IMPORT#j1', 'JOB', 'processing', {}), ('MANUAL_IMPORT#j2', 'JOB', 'processing',
                                                              {'workspace_id': WS}),
            ('MANUAL_IMPORT#j3', 'JOB', 'completed', {}), ('METRIC#x', 'y', 'running', {}),
            ('MANUAL_IMPORT#j5', 'JOB', 'processing', {})]  # two of the deployment's, one workspace's: never swapped
    for pk, sk, status, more in rows:
        aggregates.put_item(Item={'pk': pk, 'sk': sk, 'status': status, **more})
    assert quiet.runs_running(aggregates, 10) == 4


def test_a_reading_past_its_cap_refuses_never_a_part_count(quiet):
    table = MagicMock()
    table.query.return_value = {'Count': 1, 'LastEvaluatedKey': {'pk': 'x'}}
    with pytest.raises(quiet.CapReached, match='more than 3 pages of agent runs'):
        quiet.agent_runs_active(table, 3)
    table.query.side_effect = [{'Count': 1, 'LastEvaluatedKey': {'pk': 'x'}}, {'Count': 2}]
    assert quiet.agent_runs_active(table, 2) == 3  # exactly at its cap: counted


def _machine(base: str, prefix: str = 'b') -> dict[str, str]:
    """A state machine as the stacks hold it: a logical id carrying its construct's path, a uniqueName'd ARN."""
    return {'ResourceType': 'AWS::StepFunctions::StateMachine', 'LogicalResourceId': 'AgentRuntimeRunSmA1B2C3D4',
            'PhysicalResourceId': f'arn:aws:states:eu-west-1:111122223333:stateMachine:{prefix}-{base}-111122223333'
                                  '-eu-west-1'}


def test_the_running_executions_of_each_state_machine_are_counted(quiet):
    resources = [_machine(base) for base in quiet.STATE_MACHINES]
    document = resources[0]['PhysicalResourceId']
    sfn = MagicMock()
    sfn.list_executions.side_effect = lambda stateMachineArn, **kwargs: (  # boto3's keywords
        {'executions': [{}, {}], 'nextToken': 't'} if stateMachineArn == document and 'nextToken' not in kwargs
        else {'executions': [{}] if stateMachineArn == document else []})
    assert quiet.executions_running(sfn, resources, 5, 'b') == 3
    assert {call.kwargs['statusFilter'] for call in sfn.list_executions.call_args_list} == {'RUNNING'}
    assert quiet.executions_running(sfn, resources[1:], 5, 'b') is None  # a machine not in the stacks: not read
    assert quiet.executions_running(sfn, resources, 5, 'c') is None  # another deployment's machines: not this one's


@pytest.mark.parametrize(('name', 'base', 'prefix', 'named'), [
    ('b-voc-agent-run-111122223333-eu-west-1', 'voc-agent-run', 'b', True),
    ('voc-agent-run-111122223333-us-gov-west-1', 'voc-agent-run', '', True),
    ('b-voc-agent-run-extra-111122223333-eu-west-1', 'voc-agent-run', 'b', False),
    ('b-voc-agent-run', 'voc-agent-run', 'b', False),
    ('b-voc-agent-run-111122223333-eu-west-1-old', 'voc-agent-run', 'b', False),  # whole name only
    ('b-voc-agent-run-11112222333-eu-west-1', 'voc-agent-run', 'b', False),  # an account is twelve digits
    ('b-voc-agent-run-1111222233334-eu-west-1', 'voc-agent-run', 'b', False),
    ('b-voc-agent-run-111122223333-eu-1', 'voc-agent-run', 'b', False),  # a region is a code, a part, a number
    ('b-voc-agent-run-111122223333-eu-west-', 'voc-agent-run', 'b', False),
    ('b-voc-agent-run-111122223333-eur-west-1', 'voc-agent-run', 'b', False),
])
def test_a_physical_name_is_its_bases_as_unique_name_builds_it(quiet, name, base, prefix, named):
    assert quiet.is_named(name, base, prefix) is named


# ── The S3 prefixes ──────────────────────────────────────────────────────────

class _Bucket:
    """list_object_versions over a fixed set of (key, latest) versions and delete markers: with ``Delimiter='/'`` the
    top-level prefixes (of versions and markers alike) and the root's own; else a prefix's, a page of two."""

    def __init__(self, versions: list[tuple[str, bool]], markers: tuple[str, ...] = ()):
        self.versions, self.markers = versions, markers

    def list_object_versions(self, Prefix: str = '', Delimiter: str | None = None,  # boto3's keywords
                             KeyMarker: str | None = None, **_call: Any) -> dict[str, Any]:
        if Delimiter:
            keys = [key for key, _latest in self.versions] + list(self.markers)
            tops = sorted({key.split('/', 1)[0] + '/' for key in keys if '/' in key})
            return {'CommonPrefixes': [{'Prefix': top} for top in tops], 'IsTruncated': False,
                    'Versions': [{'Key': key, 'IsLatest': latest} for key, latest in self.versions if '/' not in key],
                    'DeleteMarkers': [{'Key': key} for key in self.markers if '/' not in key]}
        found = [(key, latest) for key, latest in self.versions if key.startswith(Prefix)]
        start = int(KeyMarker or 0)
        page = found[start:start + 2]
        more = start + 2 < len(found)
        return {'Versions': [{'Key': key, 'IsLatest': latest} for key, latest in page],
                'DeleteMarkers': [{'Key': key} for key in self.markers if key.startswith(Prefix)] if not start else [],
                'IsTruncated': more, **({'NextKeyMarker': str(start + 2)} if more else {})}


def test_the_raw_buckets_objects_are_counted_by_prefix_and_kind(quiet):
    bucket = _Bucket([('raw/a/1.json', True), ('raw/a/1.json', False), ('raw/b/2.json', True),
                      ('projects/p1/product_docs/d.pdf', True), ('projects/p1/other/x.bin', True),
                      ('scratch/c.json', True), (f'ws/{WS}/raw/z.json', True), ('loose.txt', True),
                      ('Odd Name/q', True), ('newthing/q', True)], markers=('silver/s/1.json',))
    counts = quiet.bucket_counts(bucket, 'raw', quiet.RAW_PREFIXES, quiet.UNPLACED, 10)
    shown = {name: (entry.kind, entry.current, entry.noncurrent, entry.markers) for name, entry in counts.items()}
    assert shown == {
        'raw/': ('moves', 2, 1, 0), 'projects/': ('moves', 1, 0, 0), 'projects/:other': ('unplaced', 1, 0, 0),
        'scratch/': ('ttl', 1, 0, 0), '(root)': ('unplaced', 1, 0, 0),
        '<other prefixes>': ('unplaced', 2, 0, 0),
        'silver/': ('moves', 0, 0, 1)}  # the workspaces' ws/ left out; silver/ holds only a delete marker, still found
    passed, detail = quiet.prefixes_verdict(counts)
    assert passed is False
    assert detail.startswith('objects under prefixes the design does not place: (root) (1 versions), '
                             '<other prefixes> (2 versions), projects/:other (1 versions)')


def test_the_import_buckets_source_folders_are_kept_together_and_processed_moves(quiet):
    bucket = _Bucket([('processed/s/1.csv', True), ('reviews_a/1.csv', True), ('reviews_b/2.csv', True),
                      (f'ws/{WS}/reviews/3.csv', True)])
    counts = quiet.bucket_counts(bucket, 'import', quiet.IMPORT_PREFIXES, quiet.KEPT, 10)
    assert {name: (entry.kind, entry.current) for name, entry in counts.items()} == {
        'processed/': ('moves', 1), 'source folders': ('kept', 2)}
    # ``processed/`` moves, and its M2 step (7.436.00) is in ``STEPPED_PREFIXES`` by the name M1 reports it under
    # (migrate_default.py ``object_counts``: ``import:processed/``): placed. The bare name is never reported.
    named = {f'import:{name}': entry for name, entry in counts.items()}
    assert quiet.prefixes_verdict(named)[0] is True
    assert quiet.awaiting_step('processed/', quiet.MOVES)


@pytest.mark.parametrize(('logical', 'shown'), [('RetentionSchedule1A2B3C4D', 'RetentionSchedule'),
                                                ('EngineeringCrossRunLearnSchedule', 'EngineeringCrossRunLearnSchedule'),
                                                ('Rule1A2B3C4DX', 'Rule1A2B3C4DX'), ('Rule1a2b3c4d', 'Rule1a2b3c4d'),
                                                ('A1B2C3D4', 'A1B2C3D4')])
def test_a_schedules_shown_name_drops_only_cloudformations_hash(quiet, logical, shown):
    assert quiet.shown_logical(logical) == shown


def test_an_import_source_folder_named_projects_is_a_source_folder(quiet):
    bucket = _Bucket([('projects/a.csv', True)])
    counts = quiet.bucket_counts(bucket, 'import', quiet.IMPORT_PREFIXES, quiet.KEPT, 10)
    assert {name: (entry.kind, entry.current) for name, entry in counts.items()} == {'source folders': ('kept', 1)}


def test_a_prefix_whose_objects_were_all_deleted_still_counts_its_versions(quiet):
    """Only versions and markers left under engineering/ (a blocker's) and at the root: both found and counted."""
    bucket = _Bucket([('engineering/old.bin', False), ('loose.txt', False)], markers=('engineering/old.bin',))
    counts = quiet.bucket_counts(bucket, 'raw', quiet.RAW_PREFIXES, quiet.UNPLACED, 10)
    assert {name: (entry.current, entry.noncurrent, entry.markers) for name, entry in counts.items()} == {
        'engineering/': (0, 1, 1), '(root)': (0, 1, 0)}
    assert quiet.prefixes_verdict(counts)[0] is False


def test_the_engineering_checkout_cache_is_counted_apart_and_still_the_blocker(quiet):
    """3g3-c: ``engineering/cache/`` (a rebuildable copy of repository code) is counted under its own name, still the
    engineering agents' blocker until M1 reads the bucket's lifecycle to expire it (``cache_left_to_expiry``); any
    other object under ``engineering/`` is the blocker either way. Neither awaits an M2 step."""
    cache = [('engineering/cache/c1/abc/g1/READY', True), ('engineering/cache/c1/abc/g1/repo.git/HEAD', False)]
    counts = quiet.bucket_counts(_Bucket(cache), 'raw', quiet.RAW_PREFIXES, quiet.UNPLACED, 10)
    assert {name: (entry.kind, entry.current, entry.noncurrent) for name, entry in counts.items()} == {
        'engineering/cache/': ('blocker', 1, 1)}
    passed, detail = quiet.prefixes_verdict(counts)
    assert passed is False
    assert 'engineering/cache/ (2 versions)' in detail
    expiring = quiet.cache_left_to_expiry(counts)
    assert {name: (entry.kind, entry.current, entry.noncurrent) for name, entry in expiring.items()} == {
        'engineering/cache/': ('ttl', 1, 1)}
    assert quiet.prefixes_verdict(expiring)[0] is True
    assert not quiet.awaiting_step('engineering/cache/', expiring['engineering/cache/'].kind)
    assert not quiet.awaiting_step('engineering/cache/', counts['engineering/cache/'].kind)
    assert counts['engineering/cache/'].kind == 'blocker'  # a copy: the counts it was given are as they were
    counts = quiet.bucket_counts(_Bucket([*cache, ('engineering/other/x', True), ('engineering/cachex/y', True),
                                          ('engineering/x/engineering/cache/y', True)]),
                                 'raw', quiet.RAW_PREFIXES, quiet.UNPLACED, 10)
    expiring = quiet.cache_left_to_expiry(counts)
    assert {name: (entry.kind, entry.current) for name, entry in expiring.items()} == {
        'engineering/cache/': ('ttl', 1), 'engineering/': ('blocker', 3)}
    assert quiet.prefixes_verdict(expiring)[0] is False


def test_the_cache_prefix_and_its_days_are_the_stacks_own(quiet):
    """core-buckets.ts ``ENGINEERING_CACHE_PREFIX`` and ``ENGINEERING_CACHE_EXPIRATION_DAYS``, which the bucket's
    Deny and expiry rule (``engineeringExpiryRules``) are built on."""
    source = (repo_root() / 'lib' / 'stacks' / 'core-buckets.ts').read_text(encoding='utf-8')
    prefix = re.search(r"export const ENGINEERING_CACHE_PREFIX = '([^']+)'", source)
    days = re.search(r'export const ENGINEERING_CACHE_EXPIRATION_DAYS = (\d+);', source)
    noncurrent = re.search(r'const ENGINEERING_NONCURRENT_DAYS = (\d+);', source)
    assert prefix is not None
    assert days is not None
    assert noncurrent is not None
    assert (prefix[1], int(days[1]), int(noncurrent[1])) == (
        quiet.ENGINEERING_CACHE_PREFIX, quiet.ENGINEERING_CACHE_EXPIRATION_DAYS, quiet.ENGINEERING_NONCURRENT_DAYS)
    assert 'noncurrentVersionExpiration: cdk.Duration.days(ENGINEERING_NONCURRENT_DAYS)' in source
    assert "prefix: ENGINEERING_CACHE_PREFIX,\n    expiration: cdk.Duration.days(ENGINEERING_CACHE_EXPIRATION_DAYS)" in source


def _lifecycle(rules=None, code: str | None = None, answer: dict | None = None) -> MagicMock:
    s3 = MagicMock()
    if code is not None:
        from botocore.exceptions import ClientError
        s3.get_bucket_lifecycle_configuration.side_effect = ClientError({'Error': {'Code': code}}, 'Get')
    else:
        s3.get_bucket_lifecycle_configuration.return_value = answer if answer is not None else {'Rules': rules}
    return s3


#: The stack's rule as S3 answers it (core-buckets.ts ``engineeringExpiryRules``).
EXPIRY = {'ID': 'engineering-cache-expiry', 'Status': 'Enabled', 'Expiration': {'Days': 30},
          'NoncurrentVersionExpiration': {'NoncurrentDays': 1}}
CACHE_FILTER = {'Filter': {'Prefix': 'engineering/cache/'}}


@pytest.mark.parametrize(('s3', 'expires'), [
    (_lifecycle([{**EXPIRY, 'Prefix': 'engineering/cache/'}]), True),
    (_lifecycle([{**EXPIRY, **CACHE_FILTER}]), True),
    (_lifecycle([{**EXPIRY, **CACHE_FILTER, 'Expiration': {'Days': 1}}]), True),
    (_lifecycle([{**EXPIRY, **CACHE_FILTER, 'Status': 'Disabled'}]), False),
    (_lifecycle([{**{k: v for k, v in EXPIRY.items() if k != 'Status'}, **CACHE_FILTER}]), False),
    (_lifecycle([{**EXPIRY, **CACHE_FILTER, 'Expiration': {'ExpiredObjectDeleteMarker': True}}]), False),
    (_lifecycle([{**EXPIRY, **CACHE_FILTER, 'Expiration': {'Days': 3650}}]), False),
    (_lifecycle([{**EXPIRY, **CACHE_FILTER, 'Expiration': {'Days': 0}}]), False),
    (_lifecycle([{**EXPIRY, **CACHE_FILTER, 'Expiration': {'Date': '2027-01-01T00:00:00Z'}}]), False),
    (_lifecycle([{'ID': 'x', 'Status': 'Enabled', **CACHE_FILTER,
                  'NoncurrentVersionExpiration': {'NoncurrentDays': 1}}]), False),
    (_lifecycle([{**EXPIRY, 'Filter': {'And': {'Prefix': 'engineering/cache/', 'Tags': [{'Key': 'a', 'Value': 'b'}]}}}]),
     False),
    (_lifecycle([{**EXPIRY, 'Filter': {'Prefix': 'engineering/'}}]), False),
    (_lifecycle([{**EXPIRY, 'Filter': None}]), False),
    # the versioned bucket: an expired version stays for good without a noncurrent expiry, or with a longer one
    (_lifecycle([{**{k: v for k, v in EXPIRY.items() if k != 'NoncurrentVersionExpiration'}, **CACHE_FILTER}]), False),
    (_lifecycle([{**EXPIRY, **CACHE_FILTER, 'NoncurrentVersionExpiration': {'NoncurrentDays': 2}}]), False),
    (_lifecycle([{**EXPIRY, **CACHE_FILTER, 'NoncurrentVersionExpiration': {'NoncurrentDays': 0}}]), False),
    (_lifecycle([{**EXPIRY, **CACHE_FILTER,  # keeps the newest noncurrent version of every key for good
                  'NoncurrentVersionExpiration': {'NoncurrentDays': 1, 'NewerNoncurrentVersions': 1}}]), False),
    (_lifecycle([{**EXPIRY, 'Prefix': '', **CACHE_FILTER}]), False),  # the rule's own prefix first: the whole bucket
    (_lifecycle([{**EXPIRY, 'Filter': {'Prefix': 'scratch/'}}, {**EXPIRY, **CACHE_FILTER}]), True),
    (_lifecycle([]), False),
    (_lifecycle(answer={}), False),
    (_lifecycle(code='NoSuchLifecycleConfiguration'), False),
])
def test_the_cache_expires_only_by_an_enabled_expiry_of_days_on_its_prefix(quiet, s3, expires):
    assert quiet.cache_expires(s3, 'raw') is expires


def test_a_lifecycle_read_that_fails_otherwise_is_raised(quiet):
    from botocore.exceptions import ClientError

    with pytest.raises(ClientError):
        quiet.cache_expires(_lifecycle(code='AccessDenied'), 'raw')


def test_only_the_cache_is_left_to_its_expiry(quiet):
    counts = quiet.cache_left_to_expiry({'engineering/cache/': quiet.PrefixCount('blocker', current=2),
                                         'engineering/': quiet.PrefixCount('blocker', current=1),
                                         'raw/': quiet.PrefixCount('moves', current=1)})
    assert {name: entry.kind for name, entry in counts.items()} == {
        'engineering/cache/': 'ttl', 'engineering/': 'blocker', 'raw/': 'moves'}
    assert quiet.cache_left_to_expiry({}) == {}


def test_a_blocker_buckets_objects_are_counted_together_and_refuse(quiet):
    bucket = _Bucket([('inbound/m1', True), ('inbound/m1', False), ('loose', True)], markers=('inbound-raw/r',))
    total = quiet.blocker_bucket_count(bucket, 'mail', 10)
    assert (total.kind, total.current, total.noncurrent, total.markers) == ('blocker', 2, 1, 1)
    assert quiet.prefixes_verdict({'inbound email:': total})[0] is False
    assert set(quiet.BLOCKER_BUCKETS.values()) == {'InboundEmailBucket', 'EngineeringWorkspaceBucket'}


def test_each_raw_prefix_has_the_kind_the_design_gives_it(quiet):
    assert dict(quiet.RAW_PREFIXES) == {
        'raw/': 'moves', 'silver/': 'moves', 'avatars/': 'moves', 'library/': 'moves', 'memory-imports/': 'moves',
        'prototypes/': 'moves', 'projects/': 'moves', 'scratch/': 'ttl', 'engineering/': 'blocker',
        'company-context/': 'unplaced', 'ws/': 'workspaces'}
    assert dict(quiet.IMPORT_PREFIXES) == {'processed/': 'moves', 'ws/': 'workspaces'}


@pytest.mark.parametrize(('kind', 'entry'), [
    ('blocker', {'noncurrent': 1}), ('blocker', {'markers': 1}), ('unplaced', {'noncurrent': 1}),
    ('unplaced', {'markers': 1}), ('blocker', {'current': 1}), ('unplaced', {'current': 1})])
def test_any_version_or_marker_under_a_blocker_or_unplaced_prefix_refuses_alone(quiet, kind, entry):
    assert quiet.prefixes_verdict({'only/': quiet.PrefixCount(kind, **entry)})[0] is False


@pytest.mark.parametrize(('key', 'split'), [('projects/p1/product_docs/d.pdf', 'projects/'),
                                            ('projects/p1/product_docs', 'projects/:other'),
                                            ('projects/p1/other/x', 'projects/:other'),
                                            ('projects/p1/product_docsX/f', 'projects/:other'),
                                            ('projects/p1/product_docs_old/f', 'projects/:other'),
                                            ('projects/p1/x/product_docs/f', 'projects/:other')])
def test_only_a_product_documents_object_under_projects_moves(quiet, key, split):
    assert quiet.projects_split(key) == split


def test_a_marker_at_the_root_counts(quiet):
    counts = quiet.bucket_counts(_Bucket([], markers=('gone.txt',)), 'raw', quiet.RAW_PREFIXES, quiet.UNPLACED, 10)
    assert {name: entry.markers for name, entry in counts.items()} == {'(root)': 1}
    assert quiet.prefixes_verdict(counts)[0] is False


def test_the_executions_past_their_cap_refuse(quiet):
    resources = [_machine(base) for base in quiet.STATE_MACHINES]
    sfn = MagicMock()
    sfn.list_executions.return_value = {'executions': [{}], 'nextToken': 't'}
    with pytest.raises(quiet.CapReached, match='more than 2 pages of executions'):
        quiet.executions_running(sfn, resources, 2, 'b')


def test_an_object_of_a_blocker_refuses_and_an_empty_one_does_not(quiet):
    assert quiet.prefixes_verdict({'engineering/': quiet.PrefixCount('blocker', current=2)}) == (
        False, 'objects of a family with no workspace form or no M2 step yet: engineering/ (2 versions)')
    assert quiet.prefixes_verdict({'engineering/': quiet.PrefixCount('blocker')})[0] is True


@pytest.mark.parametrize(('prefix', 'passed'), [
    ('raw/', True), ('silver/', True),  # the objects step's
    ('avatars/', True), ('prototypes/', True), ('projects/', True),  # the projects step's (P2), what its rows name
    ('library/', True),  # the library step's (P4), each item's files
    ('memory-imports/', True), ('import:processed/', True),  # 7.436.00's two steps
    ('later/', False),  # a prefix placed ``moves`` whose step has not landed (none today: the rule's own case)
])
def test_a_prefix_that_moves_with_no_m2_step_yet_refuses_named(quiet, prefix, passed):
    """voc-mp-e's finding 1 (D5): objects under a prefix placed ``moves`` that no M2 step copies refuse, named, as a
    blocker's do; an empty one does not."""
    verdict = quiet.prefixes_verdict({prefix: quiet.PrefixCount('moves', current=1)})
    assert (verdict[0], prefix in verdict[1]) == (passed, not passed)
    assert quiet.prefixes_verdict({prefix: quiet.PrefixCount('moves')})[0] is True


def test_every_stepped_prefix_is_one_m1_places_moves(quiet):
    placed = ({p for p, kind in quiet.RAW_PREFIXES.items() if kind == quiet.MOVES}
              | {f'import:{p}' for p, kind in quiet.IMPORT_PREFIXES.items() if kind == quiet.MOVES}
              | {f'{quiet.ENGINEERING_BUCKET}:{quiet.ENGINEERING_SOURCE_PREFIX}'})  # engineering_bucket_counts' MOVES
    assert placed >= quiet.STEPPED_PREFIXES


def test_the_listings_page_on_both_markers_and_the_top_level_has_its_cap(quiet):
    """A key's versions can span two pages: the next page starts at the key and the version both."""
    s3 = MagicMock()
    s3.list_object_versions.side_effect = [
        {'CommonPrefixes': [{'Prefix': 'raw/'}], 'Versions': [{'Key': 'a', 'IsLatest': True}], 'IsTruncated': True,
         'NextKeyMarker': 'a', 'NextVersionIdMarker': 'v1'},
        {'CommonPrefixes': [{'Prefix': 'raw/'}, {'Prefix': 'silver/'}], 'Versions': [{'Key': 'a', 'IsLatest': False}],
         'IsTruncated': False}]
    tops, root = quiet.top_prefixes(s3, 'raw', 5)
    assert (tops, root.current, root.noncurrent) == (['raw/', 'silver/'], 1, 1)
    second = s3.list_object_versions.call_args_list[1].kwargs
    assert (second['KeyMarker'], second['VersionIdMarker'], second['Delimiter']) == ('a', 'v1', '/')
    s3.list_object_versions.side_effect = None
    s3.list_object_versions.return_value = {'IsTruncated': True, 'NextKeyMarker': 'a', 'NextVersionIdMarker': 'v'}
    with pytest.raises(quiet.CapReached, match='more than 3 pages of the top-level prefixes'):
        quiet.top_prefixes(s3, 'raw', 3)
    with pytest.raises(quiet.CapReached, match='more than 3 pages of versions under a prefix'):
        quiet.count_versions(s3, 'raw', 'raw/', 'moves', 3)
    assert s3.list_object_versions.call_args.kwargs['VersionIdMarker'] == 'v'


def test_the_versions_past_their_cap_refuse(quiet):
    bucket = _Bucket([(f'raw/{index}', True) for index in range(5)])
    with pytest.raises(quiet.CapReached, match='more than 2 pages of versions under a prefix'):
        quiet.count_versions(bucket, 'raw', 'raw/', 'moves', 2)
    assert quiet.count_versions(bucket, 'raw', 'raw/', 'moves', 3)['raw/'].current == 5  # at its cap: counted


@pytest.mark.parametrize('folder', ['0b5c1f9e-3a2d-4c7e-9f10-2b6a8d4e7c11', '111122223333', 'jane-doe', 'newthing',
                                    'someone@example.com'])
def test_a_folder_the_code_does_not_list_is_counted_never_named(quiet, folder):
    """A folder's name may be an id, an account or a person's name: only the code's own prefixes are named."""
    counts = quiet.bucket_counts(_Bucket([(f'{folder}/x', True)]), 'raw', quiet.RAW_PREFIXES, quiet.UNPLACED, 10)
    assert list(counts) == ['<other prefixes>']
    assert folder not in quiet.prefixes_verdict(counts)[1]


# ── Held to the code ─────────────────────────────────────────────────────────

def test_the_raw_prefixes_are_the_buckets_own_list(quiet):
    """Every top-level prefix lib/stacks/core-buckets.ts gives the raw data bucket has its kind here, and no other."""
    source = (repo_root() / 'lib' / 'stacks' / 'core-buckets.ts').read_text('utf-8')
    listed = re.search(r'RAW_BUCKET_WORKSPACE_PREFIXES = \[(.*?)\] as const', source, re.DOTALL)
    assert listed is not None
    layers = re.findall(r"export const (?:RAW_LAYER_PREFIX|SILVER_HISTORY_PREFIX) = '([a-z-]+/)'", source)
    assert len(layers) == 2
    prefixes = set(re.findall(r"'([a-z-]+/)'", listed.group(1))) | set(layers) | {'ws/'}
    assert set(quiet.RAW_PREFIXES) == prefixes


def test_each_reading_names_what_the_code_writes(quiet):
    from shared import agents_store, assist_jobs, product_proposals, reprocess_jobs, retention, source_erasure
    from shared.indexes import AGENTS_LISTING_INDEX

    assert set(quiet.JOB_RUNNING) == {assist_jobs.PENDING, assist_jobs.RUNNING}
    assert (quiet.AGENTS_INDEX, quiet.RUNS_ACTIVE) == (AGENTS_LISTING_INDEX, agents_store.RUNS_ACTIVE_GSI_PK)
    assert set(agents_store.ACTIVE_RUN_STATUSES) == {'queued', 'running'}  # what RUNS_ACTIVE lists
    assert quiet.EXTRACT_STALE_SECONDS == product_proposals.LOCK_STALE_SECONDS
    assert (quiet.ERASURE_PK, quiet.ERASURE_LIVE, quiet.ERASURE_LOCK_STALE) == (
        retention.ERASURE_JOB_PK, source_erasure.LIVE_STATUSES, source_erasure.STALE_AFTER)
    assert source_erasure.SOURCE_LOCK_PREFIX == 'SRCLOCK#'
    assert quiet.REPROCESS_LOCK == {'pk': reprocess_jobs.JOB_PK, 'sk': reprocess_jobs.LOCK_SK}
    stacks = (repo_root() / 'lib' / 'stacks' / 'core-stack.ts').read_text('utf-8')
    assert f"'{quiet.JOB_STATUS_INDEX}'" in stacks


def test_each_state_machine_is_named_as_the_stacks_name_it(quiet):
    """Every ``stateMachineName`` in lib/stacks is a uniqueName of one of the bases the reader looks for, and no
    other: a new state machine fails here until the dry run counts its executions."""
    sources = ''.join(path.read_text('utf-8') for path in (repo_root() / 'lib' / 'stacks').glob('*.ts')
                      if not path.name.endswith('.test.ts'))
    named = set(re.findall(r"stateMachineName: (?:ctx\.)?uniqueName\('([a-z-]+)'\)", sources))
    assert named == set(quiet.STATE_MACHINES)
    assert sources.count('stateMachineName:') == len(quiet.STATE_MACHINES)

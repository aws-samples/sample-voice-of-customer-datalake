"""``scripts/workspaces/migration_quiet.py``: M3's schedule rule for the schedules of the table in
docs/multi-workspace.md "The scheduled jobs" that have no deployment skip, and need none. M1's schedules check now
counts each as cleared, named apart from the skips:
- the retention window (``SCHEDULE_DEFERS``): deferred, not skipped. M3 holds the migration lock from its freeze to its
  last step before writes open, and the window takes that lock first: a daily window that cannot take it at its start
  runs nothing (``skipped: migration_lock``), and a later invocation waits, so its run is late, never inside the freeze;
- the trial expiry (``SCHEDULE_NO_DEPLOYMENT_BRANCH``): each tick pauses due trial workspaces only (their plugins and
  forms, through the workspace layer), so it runs nothing of the deployment's to skip;
- (8.00.00, G114) the counters rebuild after cancelled workspace deletes (``SCHEDULE_NO_DEPLOYMENT_BRANCH``): each run
  rebuilds the workspaces whose delete was cancelled, never the deployment's counters.
Each is held to its schedule's construct ids and to the code that makes it safe."""
from __future__ import annotations

from datetime import UTC, datetime

import pytest

from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_quiet.py'
RETENTION = 'RetentionWorkerRetentionSchedule'
TRIAL = 'TrialExpirySchedule'
AFTER_CANCEL = 'AggregatesRebuildWorkerAggregatesRebuildAfterCancelSchedule'


@pytest.fixture(scope='module')
def quiet():
    yield from loaded_script('migration_quiet', _SCRIPT, ('migration_quiet',))


def test_the_two_rules_are_named_apart_from_the_skips(quiet):
    assert frozenset({RETENTION}) == quiet.SCHEDULE_DEFERS
    assert frozenset({TRIAL, AFTER_CANCEL}) == quiet.SCHEDULE_NO_DEPLOYMENT_BRANCH
    # Neither is a skip: they never read the freeze row, and the skips' own tests stay theirs.
    assert not (quiet.SCHEDULE_DEFERS | quiet.SCHEDULE_NO_DEPLOYMENT_BRANCH) & quiet.default_skips()
    assert quiet.cleared_schedules() == (quiet.default_skips() | quiet.SCHEDULE_DEFERS
                                         | quiet.SCHEDULE_NO_DEPLOYMENT_BRANCH)


def test_m1s_schedules_check_passes_them_and_says_why(quiet):
    on = [quiet.Schedule(RETENTION, True), quiet.Schedule(TRIAL, True),
          quiet.Schedule('RadarScanWorkerRadarScanSchedule', True)]
    assert quiet.schedules_verdict(on) == (
        True, ('3 schedules, each skipping the deployment or off (deferred by the migration lock: '
               'RetentionWorkerRetentionSchedule; no deployment branch: TrialExpirySchedule)'))
    # Off, they are named off as any schedule; given skips still replace every default, these two included.
    assert quiet.schedules_verdict([quiet.Schedule(TRIAL, False)]) == (
        True, '1 schedules, each skipping the deployment or off (off: TrialExpirySchedule)')
    assert quiet.schedules_verdict([quiet.Schedule(RETENTION, True)], frozenset()) == (
        False, f'on with no deployment skip (M3 builds each): {RETENTION}')


@pytest.mark.parametrize('name', ['RetentionSchedule', 'RetentionWorkerRetentionScheduleX', 'TrialExpiry',
                                  'XTrialExpirySchedule', 'TrialExpirySchedule (2 made at run time)'])
def test_only_their_exact_names_clear(quiet, name):
    assert quiet.schedules_verdict([quiet.Schedule(name, True)]) == (
        False, f'on with no deployment skip (M3 builds each): {name}')


#: Where each rule's construct ids are (CloudFormation's logical id joins the parent's and the rule's), LOCKSTEP.
CONSTRUCTS = {
    RETENTION: (
        ('stacks/processing-stack-consolidated.ts', "const retentionWorker = createRetentionWorker(this, 'RetentionWorker', {"),
        ('stacks/retention-worker.ts', 'const worker = new Construct(scope, id);'),
        ('stacks/retention-worker.ts', "scheduleWorker(worker, 'RetentionSchedule', fn, uniqueName('voc-retention-schedule'),"),
    ),
    TRIAL: (
        ('stacks/trial-expiry.ts', "const TRIAL_EXPIRY_ID = 'TrialExpiry';"),
        ('stacks/trial-expiry.ts', 'const scope = new Construct(stack, TRIAL_EXPIRY_ID);'),
        ('stacks/trial-expiry.ts', "scheduleWorker(scope, 'Schedule', job, naming.uniqueName(TRIAL_EXPIRY_RULE_BASE_NAME),"),
    ),
    AFTER_CANCEL: (
        ('stacks/daily-rollups.ts', "createAggregatesRebuildWorker(stack, 'AggregatesRebuildWorker', counters)"),
        ('stacks/aggregates-check-worker.ts', "const role = workerRole(worker, 'AggregatesRebuildRole');"),
        ('stacks/aggregates-check-worker.ts', "scheduleWorker(worker, 'AggregatesRebuildAfterCancelSchedule', fn,"),
    ),
}


def test_each_name_is_its_rules_logical_id_in_the_stacks():
    """Each source line once in its file: every one that is not is named."""
    lib = repo_root() / 'lib'
    missing = [(name, path, line) for name, sources in CONSTRUCTS.items() for path, line in sources
               if (lib / path).read_text(encoding='utf-8').count(line) != 1]
    assert missing == []


def test_the_retention_window_takes_the_migration_lock_before_it_runs_and_a_daily_one_held_out_runs_nothing():
    """What defers it (jobs/retention/handler.py ``_invocation``; the behaviour: test_migration_hold.py's
    ``test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued`` and
    ``test_a_daily_window_past_its_first_invocation_waits_like_an_erasure``)."""
    handler = (repo_root() / 'lambda' / 'jobs' / 'retention' / 'handler.py').read_text(encoding='utf-8')
    take = handler.index('held = migration_hold.take(aggregates_table, state,')
    # (8.00.00) what the take leaves the invocation to answer is its own function, called right after the take
    assert handler.index('not_now = _after_the_take(aggregates_table, context, event, state, held,') > take
    after = handler[handler.index('def _after_the_take('):]
    after = after[:after.index('\ndef ', 1)]
    assert after.index('if held == migration_hold.LOCKED_OUT and starting_window:') < after.index(
        "state['skipped'] = migration_hold.SKIPPED_FOR")
    assert 'return _hand_over_unchanged(aggregates_table, context, event, state, waiting=True)' in after
    hold_tests = (repo_root() / 'lambda' / 'jobs' / 'retention' / 'test' / 'test_migration_hold.py').read_text('utf-8')
    for test in ('def test_a_daily_window_that_cannot_take_the_lock_is_skipped_never_queued(',
                 'def test_a_daily_window_past_its_first_invocation_waits_like_an_erasure('):
        assert test in hold_tests


def test_the_trial_expiry_reaches_only_the_trial_workspaces_it_pauses():
    """Its tick acts only on the due trials of the platform listing, and its role reaches no partition of the
    deployment's: the listing, a workspace's own rows (``WS#…``, its ``AUDIT#WS#…`` rows, its plugins' enable rows
    ``PLUGIN#{plugin}`` / ``WS#{ws}``) and a workspace's forms partition (lib/stacks/trial-expiry.ts; each statement
    and its negative pins: lib/stacks/trial-expiry.test.ts, which is what holds the grants)."""
    handler = (repo_root() / 'lambda' / 'jobs' / 'trial_expiry' / 'handler.py').read_text(encoding='utf-8')
    assert handler.count('for ws in due_trials(tables.workspaces, now):') == 1
    assert 'forms=lambda scope: ingest_table(scope, resource, AGGREGATES_TABLE)' in handler
    stack = (repo_root() / 'lib' / 'stacks' / 'trial-expiry.ts').read_text(encoding='utf-8')
    assert 'export const TRIAL_FORM_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}#FEEDBACK_FORM`];' in stack
    for keys in ("leadingKeys([LISTING_PARTITION])", "leadingKeys(['AUDIT#WS#*', 'PLUGIN#*', 'WS#*'])",
                 "['WORKSPACES', 'WS#*'], TRIAL_ATTRIBUTES", "['PutItem'], ['AUDIT#WS#*']", "['DeleteItem'], ['PLUGIN#*']",
                 "leadingKeys(['WS#*'])", 'leadingKeys(TRIAL_FORM_PARTITIONS)', "['UpdateItem'], TRIAL_FORM_PARTITIONS"):
        assert keys in stack, keys
    assert (repo_root() / 'lib' / 'stacks' / 'trial-expiry.test.ts').is_file()


def test_the_migrations_default_is_no_trial_the_trial_expiry_would_pause():
    """Default made as M2 makes it (shared/platform_workspaces.py ``create_default``) carries no trial, so the trial
    expiry's own reading of the listing (shared/trial_pause.py ``due_trials``) never names it, at any time."""
    import boto3
    from moto import mock_aws

    from shared.platform_workspaces import create_default
    from shared.test.moto_tables import create_pk_sk_table
    from shared.trial_pause import due_trials

    with mock_aws():
        table = create_pk_sk_table('voc-workspaces')
        ws = create_default(table, '2020-01-01T00:00:00+00:00')
        rows = boto3.resource('dynamodb', region_name='us-east-1').Table('voc-workspaces').scan()['Items']
        assert ws in [row.get('workspace_id') for row in rows]
        assert not [row for row in rows if 'trial' in row]
        assert due_trials(table, datetime(2100, 1, 1, tzinfo=UTC)) == []


def test_the_rebuild_after_cancel_reaches_only_the_workspaces_of_cancelled_deletes():
    """(8.00.00, G114) Its run reads the delete rows (``WSDELETE``) and starts each rebuild in the workspace a cancelled
    delete's row names (a ``WorkspaceScope``, never the deployment's scope, None); its grants: the rebuild worker's
    ``grantAfterCancel`` (lib/stacks/aggregates-check-worker.test.ts pins them)."""
    run = (repo_root() / 'lambda' / 'jobs' / 'aggregates_check' / 'after_cancel.py').read_text(encoding='utf-8')
    assert "':pk': workspace_deletes.JOB_PARTITION," in run
    assert "':cancelled': workspace_deletes.CANCELLED}" in run
    # (8.00.00) the scope from the row's workspace id through the workspace layer's one builder (a WorkspaceScope,
    # refusing anything but a workspace id)
    assert 'self.scope = scope_from_message({WORKSPACE_FIELD: self.ws})' in run
    assert run.count('scope=self.scope)') == 1
    assert 'scope=None' not in run
    rebuild = (repo_root() / 'lambda' / 'jobs' / 'aggregates_check' / 'rebuild.py').read_text(encoding='utf-8')
    assert "event.get('mode') == after_cancel.MODE" in rebuild

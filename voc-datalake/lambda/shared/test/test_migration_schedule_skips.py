"""``scripts/workspaces/migration_quiet.py``: M1's schedules check counts each schedule M3's slices built a skip for as
skipping the deployment's branch while frozen: each named one by its name (``SCHEDULE_SKIPS``, ``NAMED``: the Radar
scan, 3h-M3s-2; the memory scanner and retention, 3h-M3s-3; the brief dispatch, 3h-M3s-4; the agents' heartbeat,
3h-M3s-5; the cost and adoption rollups, 3h-M3s-6), held to its stack's construct ids, and each
plugin's ingestion tick (3h-M3s-1, plugins/_shared/base_ingestor.py ``run_in_workspace``), by the rule's
exact logical id, LOCKSTEP with the ingestion stack's construct id (lib/stacks/ingestion-stack.test.ts pins the
synth's ids). That each of those plugins' handlers does skip, through its real ``lambda_handler``:
plugins/_shared/test/test_base_ingestor_freeze.py."""
from __future__ import annotations

import json

import pytest

from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_quiet.py'
#: Today's plugins (their folders under plugins/ with a manifest.json) and their rules' ids.
TICKS = {'app_reviews_android': 'ScheduleAppReviewsAndroid', 'app_reviews_ios': 'ScheduleAppReviewsIos',
         'github_issues': 'ScheduleGithubIssues', 's3_import': 'ScheduleS3Import',
         'synthetic_reviews': 'ScheduleSyntheticReviews', 'web_reviews': 'ScheduleWebReviews',
         'webscraper': 'ScheduleWebscraper'}


@pytest.fixture(scope='module')
def quiet():
    yield from loaded_script('migration_quiet', _SCRIPT, ('migration_quiet',))


def test_a_rules_name_is_the_stacks_capitalized_plugin_id(quiet):
    assert {plugin: quiet.ingest_schedule_name(plugin) for plugin in TICKS} == TICKS
    assert quiet.ingest_schedule_name('a_2b') == 'ScheduleA2b'  # `_2` stays in capitalize; the logical id drops `_`
    assert quiet.ingest_schedule_name('a__b') == 'ScheduleAB'  # capitalize: `A_B` (only `_` and a letter); then `AB`


def test_every_plugin_folder_names_its_tick_and_nothing_else(quiet):
    assert quiet.PLUGINS_DIR.samefile(repo_root() / 'plugins')
    assert quiet.ingest_schedule_names() == frozenset(TICKS.values())


def test_a_folder_without_a_manifest_or_a_shared_one_is_no_plugin_and_no_folder_is_no_skip(quiet, tmp_path):
    for name in ('webscraper', '_template', 'notes'):
        (tmp_path / name).mkdir()
    (tmp_path / 'webscraper' / 'manifest.json').write_text(json.dumps({}))
    (tmp_path / '_template' / 'manifest.json').write_text(json.dumps({}))
    (tmp_path / 'readme.json').write_text('{}')
    assert quiet.ingest_schedule_names(tmp_path) == frozenset({'ScheduleWebscraper'})
    assert quiet.ingest_schedule_names(tmp_path / 'missing') == frozenset()


@pytest.mark.parametrize('name', sorted(TICKS.values()))
def test_each_plugins_tick_skips_the_deployment(quiet, name):
    assert name in quiet.default_skips()
    assert quiet.schedules_verdict([quiet.Schedule(name, True)]) == (
        True, '1 schedules, each skipping the deployment or off')


# (TrialExpirySchedule is no tick's skip either, but M3's rule clears it: test_migration_schedule_rules.py.)
@pytest.mark.parametrize('name', ['Schedule', 'ScheduleRule', 'Schedulewebscraper', 'RetentionSchedule',
                                  'ScheduleWebscraper (2 made at run time)',
                                  'XScheduleWebscraper', 'ScheduleWebscraperX', 'RadarScanSchedule',
                                  'AgentHeartbeatSchedule', 'SupervisorRule'])
def test_no_other_schedule_is_taken_for_a_ticks_skip(quiet, name):
    assert name not in quiet.default_skips()
    passed, detail = quiet.schedules_verdict([quiet.Schedule(name, True)])
    assert (passed, detail) == (False, f'on with no deployment skip (M3 builds each): {name}')


def test_given_skips_replace_the_defaults(quiet):
    on = quiet.Schedule('RetentionSchedule', True)
    assert quiet.schedules_verdict([on], frozenset({'RetentionSchedule'}))[0] is True
    assert quiet.schedules_verdict([quiet.Schedule('ScheduleWebscraper', True)], frozenset())[0] is False
    assert quiet.default_skips() == quiet.SCHEDULE_SKIPS | quiet.ingest_schedule_names()


#: Each named skip (``SCHEDULE_SKIPS``) and where its schedule's construct ids are: the parent construct's id in its
#: stack, the schedule's id inside it (CloudFormation's logical id joins them).
NAMED = {
    'RadarScanWorkerRadarScanSchedule': (
        ('stacks/processing-stack-consolidated.ts', "createRadarScanWorker(this, 'RadarScanWorker', {"),
        ('stacks/radar-scan-worker.ts', "scheduleWorker(worker, 'RadarScanSchedule', fn,"),
        ('stacks/radar-scan-worker.ts', 'const worker = new Construct(scope, id);'),
    ),
    'MemoryWorkersMemoryScannerSchedule': (
        ('stacks/processing-stack-consolidated.ts', "const memoryWorkers = new MemoryWorkers(this, 'MemoryWorkers', {"),
        ('stacks/memory-workers.ts', "scheduleWorker(this, 'MemoryScannerSchedule', fn,"),
        ('stacks/memory-workers.ts', 'export class MemoryWorkers extends Construct {'),
    ),
    'CostRollupWorkerCostRollupSchedule': (
        ('stacks/daily-rollups.ts', "createCostRollupWorker(stack, 'CostRollupWorker', {"),
        ('stacks/cost-rollup-worker.ts', "fnId: 'CostRollup',"),
        ('utils/worker-lambda.ts', 'scheduleWorker(worker, `${spec.fnId}Schedule`, fn,'),
        ('utils/worker-lambda.ts', 'const worker = new Construct(scope, id);'),
    ),
    'AdoptionRollupWorkerAdoptionRollupSchedule': (
        ('stacks/daily-rollups.ts', "createAdoptionRollupWorker(stack, 'AdoptionRollupWorker', {"),
        ('stacks/adoption-rollup-worker.ts', "fnId: 'AdoptionRollup',"),
        ('utils/worker-lambda.ts', 'scheduleWorker(worker, `${spec.fnId}Schedule`, fn,'),
        ('utils/worker-lambda.ts', 'const worker = new Construct(scope, id);'),
    ),
    'AgentRuntimeAgentHeartbeatSchedule': (
        ('stacks/processing-stack-consolidated.ts', "const agentRuntime = new AgentRuntime(this, 'AgentRuntime', {"),
        ('stacks/agent-runtime.ts', "scheduleWorker(this, 'AgentHeartbeatSchedule', fn,"),
        ('stacks/agent-runtime.ts', 'export class AgentRuntime extends Construct {'),
    ),
    'BriefingWorkerDispatchSchedule': (
        ('stacks/processing-stack-consolidated.ts', "const briefingWorker = createBriefingWorker(this, 'BriefingWorker', {"),
        ('stacks/briefing-worker.ts', "scheduleWorker(worker, 'DispatchSchedule', fn,"),
        ('stacks/briefing-worker.ts', 'const worker = new Construct(scope, id);'),
    ),
    'MemoryWorkersMemoryRetentionSchedule': (
        ('stacks/processing-stack-consolidated.ts', "const memoryWorkers = new MemoryWorkers(this, 'MemoryWorkers', {"),
        ('stacks/memory-workers.ts', "scheduleWorker(this, 'MemoryRetentionSchedule', fn,"),
        ('stacks/memory-workers.ts', 'export class MemoryWorkers extends Construct {'),
    ),
}


def test_each_named_skip_is_a_schedule_the_stacks_name_so(quiet):
    """LOCKSTEP: a named skip is the schedule's logical id without its suffix, its parent's id then its own
    (lib/stacks/processing-stack-radar.test.ts pins the Radar rule's id in the synth)."""
    assert set(NAMED) == quiet.SCHEDULE_SKIPS
    lib = repo_root() / 'lib'
    for name, sources in NAMED.items():
        for path, line in sources:
            assert (lib / path).read_text(encoding='utf-8').count(line) == 1, (name, path, line)


@pytest.mark.parametrize('name', sorted(NAMED))
def test_each_named_skip_passes_m1s_check(quiet, name):
    assert quiet.schedules_verdict([quiet.Schedule(name, True)]) == (
        True, '1 schedules, each skipping the deployment or off')


def test_the_names_follow_the_ingestion_stacks_construct_id_and_capitalize():
    lib = repo_root() / 'lib'
    stack = (lib / 'stacks' / 'ingestion-stack.ts').read_text(encoding='utf-8')
    assert stack.count('new events.Rule(this, `Schedule${capitalize(plugin.id)}`, {') == 1
    loader = (lib / 'plugin-loader.ts').read_text(encoding='utf-8')
    assert ("return str.charAt(0).toUpperCase() + str.slice(1).replace(/_([a-z])/g, (_, c) => c.toUpperCase());"
            in loader)

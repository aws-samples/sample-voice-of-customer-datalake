"""``scripts/workspaces/migration_quiet.py``: M1's schedules check counts each plugin's ingestion tick as skipping the
deployment's branch while frozen (3h-M3s-1, plugins/_shared/base_ingestor.py ``run_in_workspace``), by the rule's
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


@pytest.mark.parametrize('name', ['Schedule', 'ScheduleRule', 'Schedulewebscraper', 'RetentionSchedule',
                                  'TrialExpirySchedule', 'ScheduleWebscraper (2 made at run time)',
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
    assert not quiet.SCHEDULE_SKIPS
    assert quiet.default_skips() == quiet.ingest_schedule_names()


def test_the_names_follow_the_ingestion_stacks_construct_id_and_capitalize():
    lib = repo_root() / 'lib'
    stack = (lib / 'stacks' / 'ingestion-stack.ts').read_text(encoding='utf-8')
    assert stack.count('new events.Rule(this, `Schedule${capitalize(plugin.id)}`, {') == 1
    loader = (lib / 'plugin-loader.ts').read_text(encoding='utf-8')
    assert ("return str.charAt(0).toUpperCase() + str.slice(1).replace(/_([a-z])/g, (_, c) => c.toUpperCase());"
            in loader)

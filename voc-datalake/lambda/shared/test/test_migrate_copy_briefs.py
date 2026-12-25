"""``scripts/workspaces/migrate_copy.py briefs`` (8.00.00): the morning brief is per workspace (3h-S10), so the move
into default copies the deployment's briefs, subscriber index and brief preferences into default's one
``WS#{d}#BRIEF`` partition (scripts/workspaces/migration_briefs.py), the keys shared/briefing_store.py builds there;
the org layers are rebuilt, never copied. Against moto (DynamoDB and KMS); the script is loaded by path."""
from __future__ import annotations

from typing import Any

import pytest

from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import copies_of, copy_deployment, migrate_copy_script, rows_by_key, run_copy_step

HOLDER = 'migration-m2-brf123'
BRIEF = {'pk': 'BRIEF#sub-ada', 'sk': '2026-12-20', 'status': 'ready', 'headline': 'Example Air: delays up',
         'cards': [{'id': 'trend_0123456789abcdef', 'title': 'Delays'}], 'card_state': {'trend_0123456789abcdef': 'seen'}}
OLDER = {'pk': 'BRIEF#sub-ada', 'sk': '2026-12-19', 'status': 'failed'}
SUBSCRIBER = {'pk': 'BRIEFSUB', 'sk': 'USER#sub-ada', 'hour': 7, 'time_zone': 'Europe/Madrid'}
PREFERENCES = {'pk': 'USERCTX#sub-ada', 'sk': 'briefing', 'language': 'es', 'instructions': 'Short, please'}
ROWS = [BRIEF, OLDER, SUBSCRIBER, PREFERENCES]
# Rows the step leaves alone: an org layer (rebuilt), a person's objectives and onboarding (other families').
LEFT = [{'pk': 'BRIEFORG#abc', 'sk': '2026-12-20', 'cards': []},
        {'pk': 'USERCTX#sub-ada', 'sk': 'config', 'objectives': ['retention']},
        {'pk': 'USERCTX#sub-ada', 'sk': 'onboarding', 'state': 'active'}]


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    yield from copy_deployment(script, ROWS + LEFT)


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'briefs', store, HOLDER, apply=apply)


def _expected(ws: str) -> dict[tuple[str, str], dict[str, Any]]:
    part = f'WS#{ws}#BRIEF'
    return {(part, 'USER#sub-ada#2026-12-20'): BRIEF, (part, 'USER#sub-ada#2026-12-19'): OLDER,
            (part, 'SUB#sub-ada'): SUBSCRIBER, (part, 'PREF#sub-ada'): PREFERENCES}


def test_the_step_is_registered_and_m1_places_the_brief_families(script):
    families = script.m1.families
    assert script.COPY_STEPS['briefs'] == ('voc-aggregates', ('briefs', 'brief_subscribers', 'brief_preferences'))
    placed = {(form.family, form.kind) for form in families.FORMS if form.family.startswith('brief')}
    assert placed == {('briefs', families.MOVES), ('brief_subscribers', families.MOVES),
                      ('brief_preferences', families.MOVES), ('brief_org_layers', families.REBUILT),
                      # the erasure's registry of the deployment's brief partitions: control rows, kept (8.00.00)
                      ('brief_index', families.KEPT)}
    assert all(('voc-aggregates', name) in families.STEPPED
               for name in ('briefs', 'brief_subscribers', 'brief_preferences'))


@pytest.mark.parametrize(('pk', 'sk', 'family'), [
    ('BRIEF#sub-ada', '2026-12-20', 'briefs'), ('BRIEFSUB', 'USER#sub-ada', 'brief_subscribers'),
    ('USERCTX#sub-ada', 'briefing', 'brief_preferences'), ('BRIEFORG#abc', '2026-12-20', 'brief_org_layers'),
    ('USERCTX#sub-ada', 'config', 'user_contexts'), ('USERCTX#sub-ada', 'onboarding', 'person_preferences')])
def test_each_brief_row_is_placed_in_its_own_family_and_no_longer_unplaced(script, pk, sk, family):
    form = script.m1.families.classify('voc-aggregates', pk, sk)
    assert form is not None
    assert form.family == family


def test_a_dry_run_counts_the_rows_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.aggregates)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome']) == ('ready', 'would_copy')
    assert {name: report['families'][name] for name in ('briefs', 'brief_subscribers', 'brief_preferences')} == {
        'briefs': 2, 'brief_subscribers': 1, 'brief_preferences': 1}
    assert rows_by_key(deployment.aggregates) == before


def test_default_holds_the_same_briefs_subscribers_and_preferences_under_its_own_brief_partition(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    defaults = copies_of(deployment)
    expected = _expected(deployment.ws)
    assert set(defaults) == set(expected)  # the org layer and the other USERCTX rows are not copied
    for key, row in expected.items():
        copied = defaults[key]
        assert {name: copied[name] for name in row if name not in ('pk', 'sk')} == {
            name: row[name] for name in row if name not in ('pk', 'sk')}
        assert (copied['migrated_from'], MIGRATED_AT in copied) == ({'pk': row['pk'], 'sk': row['sk']}, True)
    # a brief carries its day (the workspace's sort key holds more than the day)
    assert defaults[(f'WS#{deployment.ws}#BRIEF', 'USER#sub-ada#2026-12-20')]['day'] == '2026-12-20'
    sources = rows_by_key(deployment.aggregates)
    assert all((row['pk'], row['sk']) in sources for row in ROWS + LEFT)  # nothing of the deployment's deleted


def test_a_rerun_of_a_finished_copy_copies_nothing_twice(script, deployment):
    def data_rows() -> dict[tuple[str, str], dict[str, Any]]:  # the run's own MIGRATION# records left out
        return {key: row for key, row in rows_by_key(deployment.aggregates).items() if not key[0].startswith('MIGRATION#')}

    _run(script, deployment.store)
    after = data_rows()
    assert (_run(script, deployment.store)['outcome'], data_rows()) == ('copied', after)


@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': 'BRIEF#', 'sk': '2026-12-20'}, 'brief_without_person'),
    ({'pk': 'BRIEF#sub-ed', 'sk': 'latest'}, 'brief_not_a_day'),
    ({'pk': 'BRIEFSUB', 'sk': 'USER#'}, 'brief_without_person')])
def test_a_row_with_no_key_in_default_refuses_before_any_write(script, row, reason):
    for found in copy_deployment(script, [row]):
        before = rows_by_key(found.aggregates)
        report = _run(script, found.store, apply=False)
        assert (report['status'], reason in str(report)) == ('refused', True)
        assert rows_by_key(found.aggregates) == before

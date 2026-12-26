"""``scripts/workspaces/migrate_copy.py briefs`` (8.00.00): the morning brief is per workspace (3h-S10), so the move
into default copies the deployment's briefs, subscriber index and brief preferences into default's one
``WS#{d}#BRIEF`` partition (scripts/workspaces/migration_briefs.py), the keys shared/briefing_store.py builds there;
the org layers are rebuilt, never copied. Against moto (DynamoDB and KMS); the script is loaded by path."""
from __future__ import annotations

from typing import Any

import pytest

from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import (
    copies_of,
    copy_deployment,
    migrate_copy_script,
    rerun_of_a_finished_copy,
    rows_by_key,
    step_runner,
)

HOLDER = 'migration-m2-brf123'
BRIEF = {'pk': 'BRIEF#sub-ada', 'sk': '2026-12-20', 'status': 'ready', 'headline': 'Example Air: delays up',
         'cards': [{'id': 'trend_0123456789abcdef', 'title': 'Delays'}], 'card_state': {'trend_0123456789abcdef': 'seen'}}
OLDER = {'pk': 'BRIEF#sub-ada', 'sk': '2026-12-19', 'status': 'failed'}
SUBSCRIBER = {'pk': 'BRIEFSUB', 'sk': 'USER#sub-ada', 'hour': 7, 'time_zone': 'Europe/Madrid'}
PREFERENCES = {'pk': 'USERCTX#sub-ada', 'sk': 'briefing', 'language': 'es', 'instructions': 'Short, please'}
# (8.00.00, W7b) the brief's citation index row of review f1 (shared/briefing_citations.py)
CITATION = {'pk': 'BRIEFCITE#f1', 'sk': 'BRIEF#sub-ada#2026-12-20', 'feedback_id': 'f1', 'brief_pk': 'BRIEF#sub-ada',
            'brief_sk': '2026-12-20', 'generated_at': '2026-12-20T07:00:00+00:00'}
ROWS = [BRIEF, OLDER, SUBSCRIBER, PREFERENCES, CITATION]
# voc-retention's backfill of the index, done (the step refuses before it: brief_citations_not_indexed).
INDEXED = {'pk': 'BRIEFINDEX', 'sk': 'CITATIONS', 'done': True, 'step_no': 1}
# Rows the step leaves alone: an org layer and its index row (rebuilt), an erasure's mark (expires), the backfill's
# row (kept), a person's objectives and onboarding (other families').
LEFT = [{'pk': 'BRIEFORG#abc', 'sk': '2026-12-20', 'cards': []},
        {'pk': 'BRIEFCITE#f1', 'sk': 'BRIEFORG#abc#2026-12-20', 'feedback_id': 'f1', 'brief_pk': 'BRIEFORG#abc',
         'brief_sk': '2026-12-20'},
        {'pk': 'BRIEFCITE#f9', 'sk': 'ERASED', 'feedback_id': 'f9', 'ttl': 1767225600}, INDEXED,
        {'pk': 'USERCTX#sub-ada', 'sk': 'config', 'objectives': ['retention']},
        {'pk': 'USERCTX#sub-ada', 'sk': 'onboarding', 'state': 'active'}]


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    """voc-aggregates holding the deployment's briefs, subscriber index and brief preferences, an org layer and two
    rows of other families."""
    yield from copy_deployment(script, ROWS + LEFT)


_run = step_runner('briefs', HOLDER)


def _expected(ws: str) -> dict[tuple[str, str], dict[str, Any]]:
    part = f'WS#{ws}#BRIEF'
    return {(part, 'USER#sub-ada#2026-12-20'): BRIEF, (part, 'USER#sub-ada#2026-12-19'): OLDER,
            (part, 'SUB#sub-ada'): SUBSCRIBER, (part, 'PREF#sub-ada'): PREFERENCES,
            (f'WS#{ws}#BRIEFCITE', 'f1#USER#sub-ada#2026-12-20'): {
                **CITATION, 'brief_pk': part, 'brief_sk': 'USER#sub-ada#2026-12-20'}}


def test_the_step_is_registered_and_m1_places_the_brief_families(script):
    families = script.m1.families
    assert script.COPY_STEPS['briefs'] == ('voc-aggregates', ('briefs', 'brief_subscribers', 'brief_preferences',
                                                              'brief_citations'))
    placed = {(form.family, form.kind) for form in families.FORMS if form.family.startswith('brief')}
    assert placed == {('briefs', families.MOVES), ('brief_subscribers', families.MOVES),
                      ('brief_preferences', families.MOVES), ('brief_org_layers', families.REBUILT),
                      # the citation index's backfill row: a control row, kept (8.00.00)
                      ('brief_index', families.KEPT),
                      # (W7b) the citation index: a person's brief's moves with it, an org layer's is rebuilt with it,
                      # an erasure's marks expire where they are
                      ('brief_citations', families.MOVES), ('brief_org_citations', families.REBUILT),
                      ('brief_erasure_marks', families.TTL)}
    assert all(('voc-aggregates', name) in families.STEPPED
               for name in ('briefs', 'brief_subscribers', 'brief_preferences', 'brief_citations'))


@pytest.mark.parametrize(('pk', 'sk', 'family'), [
    ('BRIEF#sub-ada', '2026-12-20', 'briefs'), ('BRIEFSUB', 'USER#sub-ada', 'brief_subscribers'),
    ('USERCTX#sub-ada', 'briefing', 'brief_preferences'), ('BRIEFORG#abc', '2026-12-20', 'brief_org_layers'),
    ('USERCTX#sub-ada', 'config', 'user_contexts'), ('USERCTX#sub-ada', 'onboarding', 'person_preferences'),
    ('BRIEFCITE#f1', 'BRIEF#sub-ada#2026-12-20', 'brief_citations'),
    ('BRIEFCITE#f1', 'BRIEFORG#abc#2026-12-20', 'brief_org_citations'), ('BRIEFCITE#f1', 'ERASED', 'brief_erasure_marks'),
    ('BRIEFINDEX', 'CITATIONS', 'brief_index')])
def test_each_brief_row_is_placed_in_its_own_family_and_no_longer_unplaced(script, pk, sk, family):
    form = script.m1.families.classify('voc-aggregates', pk, sk)
    assert form is not None
    assert form.family == family


def test_a_dry_run_counts_the_rows_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.aggregates)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome']) == ('ready', 'would_copy')
    assert {name: report['families'][name] for name in ('briefs', 'brief_subscribers', 'brief_preferences',
                                                        'brief_citations')} == {
        'briefs': 2, 'brief_subscribers': 1, 'brief_preferences': 1, 'brief_citations': 1}
    assert rows_by_key(deployment.aggregates) == before


def test_default_holds_the_same_briefs_subscribers_and_preferences_under_its_own_brief_partition(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    defaults = copies_of(deployment)
    expected = _expected(deployment.ws)
    assert set(defaults) == set(expected)  # the org layer, its index row and the other USERCTX rows are not copied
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
    outcome, first, second = rerun_of_a_finished_copy(_run, script, deployment)
    assert (outcome, second) == ('copied', first)


def test_the_step_refuses_until_every_older_brief_is_indexed(script):
    for found in copy_deployment(script, ROWS):
        before = rows_by_key(found.aggregates)
        for apply in (False, True):
            report = _run(script, found.store, apply=apply)
            assert (report['status'], report['reason']) == ('refused', 'brief_citations_not_indexed')
        assert rows_by_key(found.aggregates) == before


@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': 'BRIEF#', 'sk': '2026-12-20'}, 'brief_without_person'),
    ({'pk': 'BRIEF#sub-ed', 'sk': 'latest'}, 'brief_not_a_day'),
    ({'pk': 'BRIEFSUB', 'sk': 'USER#'}, 'brief_without_person'),
    ({**CITATION, 'feedback_id': 'f2'}, 'brief_citation_without_review'),
    ({**CITATION, 'brief_sk': 'latest'}, 'brief_not_a_day')])
def test_a_row_with_no_key_in_default_refuses_before_any_write(script, row, reason):
    for found in copy_deployment(script, [row, INDEXED]):
        before = rows_by_key(found.aggregates)
        report = _run(script, found.store, apply=False)
        assert (report['status'], reason in str(report)) == ('refused', True)
        assert rows_by_key(found.aggregates) == before

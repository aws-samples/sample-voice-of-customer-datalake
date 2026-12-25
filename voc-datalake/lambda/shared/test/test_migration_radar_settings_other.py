"""Radar's settings partition in M1 (scripts/workspaces/migration_families.py ``radar_settings_other``): its
``config``, ``brands`` and ``version`` rows move (each has a workspace form, shared/radar_keys.py), and a row under
any other sort key stays a blocker by design: a workspace has no such row (radar_keys.py refuses one), and no code
writes one. M1's refusal names that row's sort key when it is a plain setting name, so an operator can find it, and
only counts one that is not (a report shows no content)."""
from __future__ import annotations

import pytest

from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_default.py'
_BRINGS = ('migrate_default', 'switch_projects', 'backfill_review_registries', 'projects_handler')


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_default', _SCRIPT, _BRINGS)


def _radar_rows(script, *sort_keys: str):
    return [script.families.Row('voc-radar', 'SETTINGS#radar', sk) for sk in sort_keys]


def _forms_check(script, counts):
    [check] = [check for check in script.family_checks(counts, '') if check.name == 'families_have_workspace_forms']
    return check


def test_the_refusal_names_a_plain_sort_key(script):
    counts = script.families.count(_radar_rows(script, 'config', 'brands', 'legacy', 'legacy_2'))
    assert counts['radar_settings_other'].sort_keys == {'legacy': 1, 'legacy_2': 1}
    check = _forms_check(script, counts)
    assert not check.passed
    # (`radar` itself is refused too while its M2 step has not landed: only this family's part is checked.)
    assert check.detail.endswith("radar_settings_other (2 rows, 0 may hold a person's data; sort keys: legacy, "
                                 "legacy_2)")


@pytest.mark.parametrize('sort_key', ['jane@example.com', 'Legacy', 'a b', '', 'x' * 33, 'café', 'legacy#1'])
def test_a_sort_key_that_is_not_a_plain_name_is_counted_never_shown(script, sort_key):
    counts = script.families.count(_radar_rows(script, 'legacy', sort_key))
    detail = _forms_check(script, counts).detail
    assert detail.endswith("(2 rows, 0 may hold a person's data; sort keys: legacy, 1 not a plain name)")
    if sort_key:
        assert sort_key not in detail.replace('legacy', '')
    assert script.families_block(counts)['radar_settings_other']['sort_keys'] == {'legacy': 1, '': 1}


def test_only_this_family_shows_its_sort_keys(script):
    """Every other family's refusal stays as it was: its rows' keys are never shown."""
    # (a blocker family with no M2 step yet: the Radar's reviews move since 7.435.00, the email inbox since 7.447.00,
    # the feedback boards since B5)
    counts = script.families.count([script.families.Row('voc-aggregates', 'SETTINGS#design_system', 'config')])
    assert counts['design_system'].sort_keys == {}
    assert _forms_check(script, counts).detail.endswith("design_system (1 rows, 1 may hold a person's data)")
    assert 'sort_keys' not in script.families_block(counts)['design_system']


def test_the_moving_sort_keys_are_the_ones_a_workspace_has():
    """LOCKSTEP: M1 moves exactly the sort keys shared/radar_keys.py gives a workspace; any other is the blocker."""
    from shared import radar_keys

    for families in loaded_script('migration_families',
                                  repo_root() / 'scripts' / 'workspaces' / 'migration_families.py',
                                  ('migration_families',)):
        moving = {form.sk for form in families.FORMS if form.table == 'voc-radar' and form.key == 'SETTINGS#radar'
                  and form.family == 'radar'}
        other = [form for form in families.FORMS if form.family == 'radar_settings_other']
        assert moving == radar_keys._WORKSPACE_SORT_KEYS  # the lockstep reads the one source
        assert [(form.table, form.key, form.sk, form.kind, form.names_sort_key) for form in other] == [
            ('voc-radar', 'SETTINGS#radar', None, families.BLOCKER, True)]

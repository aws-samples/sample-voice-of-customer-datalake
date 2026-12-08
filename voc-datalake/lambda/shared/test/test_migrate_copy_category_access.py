"""``scripts/workspaces/migrate_copy.py category-access``: category_access's M2 step (the second of its two slices;
the owner's 2026-12-07 choice (a), docs/multi-workspace.md "Category access per workspace"): default takes a copy of
the deployment's restriction rows, ``CATEGORY_ACCESS`` / ``USER#{sub}`` under default's prefix
(``WS#{d}#CATEGORY_ACCESS``, the key the workspace form reads, shared/category_access.py ``access_key``), since the
restriction was a rule about the deployment's data, which becomes default's. Against moto (DynamoDB and KMS); the
script is loaded by path."""
from __future__ import annotations

from typing import Any

import pytest

from shared.category_access import access_key
from shared.category_gate import read_access_row
from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import copies_of, copy_deployment, migrate_copy_script, rows_by_key, run_copy_step
from shared.ws_repo import WorkspaceScope

HOLDER = 'migration-m2-cat123'
ROWS = [
    {**access_key('sub-ada'), 'categories': ['billing'], 'updated_by': 'sub-root', 'updated_at': '2026-12-01'},
    {**access_key('sub-ed'), 'categories': ['*'], 'sources': ['tickets'], 'updated_by': 'sub-root'},
]
# Rows the step must leave alone: another workspace's own restriction and another family's row (objectives').
LEFT = [
    {**access_key('sub-ada', workspace=WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')), 'categories': ['shipping']},
    {'pk': 'USERCTX#sub-ada', 'sk': 'config', 'objectives': ['retention']},
]


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    yield from copy_deployment(script, ROWS + LEFT)


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'category-access', store, HOLDER, apply=apply)


def test_the_step_is_registered_and_m1_places_the_family_as_moving(script):
    assert script.COPY_STEPS['category-access'] == ('voc-aggregates', ('category_access',))
    families = script.m1.families
    [form] = [form for form in families.FORMS if form.family == 'category_access']
    assert (form.kind, ('voc-aggregates', 'category_access') in families.STEPPED) == (families.MOVES, True)


def test_a_dry_run_counts_the_rows_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.aggregates)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome'], report['families']['category_access']) == ('ready', 'would_copy', 2)
    assert rows_by_key(deployment.aggregates) == before


def test_each_persons_restriction_is_copied_into_defaults_own_row(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert report['families']['category_access']['copied'] == 2
    default = WorkspaceScope(deployment.ws)
    defaults = copies_of(deployment)
    # Exactly the two restrictions, every attribute as it was, each marked with its origin; nothing else copied.
    keys = [(key['pk'], key['sk']) for key in (access_key(row['sk'][len('USER#'):], workspace=default) for row in ROWS)]
    assert set(defaults) == set(keys)
    for row, key in zip(ROWS, keys, strict=True):
        copied = defaults[key]
        assert {name: copied[name] for name in row if name != 'pk'} == {name: row[name] for name in row if name != 'pk'}
        assert (copied['migrated_from'], MIGRATED_AT in copied) == ({'pk': row['pk'], 'sk': row['sk']}, True)
    # The gate's own read finds default's copy.
    assert (read_access_row(deployment.aggregates, 'sub-ada', workspace=default) or {}).get('categories') == ['billing']
    sources = rows_by_key(deployment.aggregates)
    assert all((row['pk'], row['sk']) in sources for row in ROWS + LEFT)  # nothing deleted, M2's rule


def test_a_rerun_of_a_finished_copy_writes_nothing(script, deployment):
    """(The finished checkpoint's own answer, as every copy step's.)"""
    def data_rows() -> dict[tuple[str, str], dict[str, Any]]:  # the run's own MIGRATION# records left out
        return {key: row for key, row in rows_by_key(deployment.aggregates).items() if not key[0].startswith('MIGRATION#')}

    _run(script, deployment.store)
    after = data_rows()
    assert (_run(script, deployment.store)['outcome'], data_rows()) == ('copied', after)

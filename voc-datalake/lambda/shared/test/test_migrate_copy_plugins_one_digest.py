"""M3's delta for M2's plugins step meets a one-digest record among its own records (``digest``, the design tools' and
the Radar Exa key's shape, which no plugins step writes: a hand-made or misplaced row): the step stops by its own named
refusal (``plugin_differs``, its family ``plugins``, as for a stray recorded name), in the apply and the dry run, and
nothing is written; never a bare ``ValueError`` (voc-lead's deferred finding on 7.510.00, migrate_copy.py's
``_judge_plugins``). Against moto, through the store's real wiring."""
from __future__ import annotations

import dataclasses
from typing import Any, Final

import pytest

from shared.test import test_migrate_copy_plugins as plugins
from shared.test.migrate_scripts import migrate_copy_script, rows_by_key

FREEZE: Final = '2026-12-09T09:00:00+00:00'


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def copied(script):
    """M2's plugins step done; then a one-digest row among the plugins step's records."""
    for world in plugins._deployment(script, plugins.SECRET):
        report = plugins._run(script, world.store)
        assert (report['status'], report.get('outcome')) == ('ready', 'plugins_migrated'), report
        world.workspaces.put_item(Item={'pk': f'WS#{world.ws}', 'sk': f'MIGRATION#plugins#delta#{FREEZE}',
                                        'done': True, 'digest': 'a' * 64})
        yield world


def _delta(store: Any) -> Any:
    return dataclasses.replace(store, delta=FREEZE)


def _refused_by_name(script, world, *, apply: bool) -> None:
    before, held = rows_by_key(world.workspaces), plugins._parameter(world, 'github_issues')

    report = plugins._run(script, _delta(world.store), apply=apply)

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'plugin_differs', 'plugins')
    assert rows_by_key(world.workspaces) == before  # no record, no enable
    assert plugins._parameter(world, 'github_issues') == held  # no put
    assert 'a' * 64 not in str(report)


def test_the_dry_run_refuses_a_one_digest_record_by_the_steps_name(script, copied):
    _refused_by_name(script, copied, apply=False)


def test_the_apply_refuses_a_one_digest_record_by_the_steps_name_under_the_lock(script, copied):
    """Under the lock (``_held_or_stopped``'s ``differs``), before anything is written."""
    _refused_by_name(script, copied, apply=True)


def test_outside_the_delta_m2_reads_no_record_and_runs_as_before(script, copied):
    """M2 judges default's copy by its values alone (``_step_rows`` reads nothing outside the delta): the store's record
    reader is never called, and the step runs as before. The spy is on the store's seam (``step_records``), the one
    reader of a step's records; a read past the store would not be seen here."""
    reads: list[tuple[Any, ...]] = []
    real = copied.store.step_records

    def spied(*args: Any) -> Any:
        reads.append(args)
        return real(*args)

    report = plugins._run(script, dataclasses.replace(copied.store, step_records=spied))
    assert (report['status'], report.get('outcome'), report.get('reason')) == ('ready', 'plugins_migrated', None)
    assert reads == []

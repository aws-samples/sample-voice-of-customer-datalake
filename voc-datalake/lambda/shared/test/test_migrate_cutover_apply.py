"""(7.603.00, piece 5d-3c) scripts/workspaces/migrate_cutover.py ``applied_run``: ``run --apply --hold`` and ``resume
--apply`` on their real steps (migration_wiring.py), which the command line reaches since the lift of 7.603.00.
Default's plugins are asked before any lock (none recorded: refused, nothing else run), the participant
tokens' cap sized from the table, the opening's steps built with the run's own store, holder and clock, then the
run with the verify and the held opening, or the resume with the resumed one. The steps the run is handed are
stubbed; the module is loaded by path."""
from __future__ import annotations

import dataclasses
import importlib
from collections.abc import Iterator
from datetime import UTC, datetime
from types import ModuleType, SimpleNamespace
from typing import Any, Final
from unittest.mock import MagicMock

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.migration_cutover_test_support import no_region, reported, stacks_never_read
from shared.test.repo_paths import repo_root

DEFAULT: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
HOLDER: Final = 'migration-m3-run1'
NOW: Final = datetime(2026, 12, 15, 21, 0, tzinfo=UTC)


@pytest.fixture(scope='module')
def script() -> Iterator[ModuleType]:
    yield from loaded_script('migrate_cutover', repo_root() / 'scripts' / 'workspaces' / 'migrate_cutover.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover', 'migrate_opening', 'migration_wiring',
                              'migrate_open_writes', 'migration_counters', 'migration_m3_checks', 'migration_routes',
                              'migration_last_check', 'migration_last_check_tokens', 'migration_verify',
                              'migration_readback', 'migration_people', 'migration_quiet'))


class World:
    """The run's world: the stubbed steps, each call logged."""

    def __init__(self, script: ModuleType, monkeypatch: pytest.MonkeyPatch, *, plugins: Any = ('plugin_a',),
                 default: Any = DEFAULT) -> None:
        self.log: list[tuple[Any, ...]] = []
        self.wiring = importlib.import_module('migration_wiring')   # the module applied_run imports, by its name
        self.opening = importlib.import_module('migrate_opening')
        self.store = SimpleNamespace(default_holder=lambda: default)
        monkeypatch.setattr(self.wiring, 'enabled_plugins', lambda _aggregates, ws: (
            self.log.append(('plugins', ws)), plugins)[1])
        monkeypatch.setattr(self.wiring, 'participants_size', lambda _aws, table: (
            self.log.append(('size', table)), (10_000, 0))[1])
        monkeypatch.setattr(self.wiring, 'opening_steps_for', self._steps)
        monkeypatch.setattr(self.opening, 'held_opening_for', lambda steps, *, hold_max_seconds: (
            self.log.append(('held-opening', steps.store, hold_max_seconds)), 'the-held-opening')[1])
        monkeypatch.setattr(self.opening, 'resumed_opening_for', lambda steps: (
            self.log.append(('resumed-opening', steps.store)), 'the-resumed-opening')[1])
        monkeypatch.setattr(script, 'run_step', lambda *_args, **kwargs: (
            self.log.append(('run', kwargs.get('apply'), kwargs.get('opening'), kwargs.get('verify') is not None)),
            setattr(self, 'verify', kwargs.get('verify')), {'status': 'ready'})[2])
        self.verify: Any = None
        monkeypatch.setattr(self.wiring.checks, 'verify_all', lambda _held, holder, default, *, at: (
            self.log.append(('verify', holder, default, at)), {'status': 'ready'})[1])
        monkeypatch.setattr(script, 'resume_step', lambda *_args, **kwargs: (
            self.log.append(('resume', kwargs.get('apply'), kwargs.get('opening'))), {'status': 'ready'})[1])

    def _steps(self, _aws: Any, _deployment: Any, *, holder: str, now: Any, max_pages: int, scan: int,
               store: Any = None) -> Any:
        self.log.append(('steps', holder, now(), max_pages, scan))
        return self.opening.OpeningSteps(store=store, writes_store=None, key=lambda _ws: b'',
                                         plugins=lambda _ws: (), now=now, counters=lambda *_: {},
                                         last_check=lambda *_: {}, reread=lambda *_: {})

    def run(self, script: ModuleType, step: str) -> dict[str, Any]:
        deployment = SimpleNamespace(family_tables={'voc-aggregates': 'agg', 'voc-participants': 'part',
                                                    'voc-agents': 'agents'},
                                     tables={'workspaces': 'ws'}, resources=[])
        return script.applied_run(MagicMock(), deployment, self.store, 'the-m2-store', lambda _own: {}, step=step,
                                  hold_max=1800, max_pages=40, holder=HOLDER, now=lambda: NOW)


def test_run_apply_hold_runs_the_verify_and_the_held_opening_on_this_runs_store(script, monkeypatch):
    world = World(script, monkeypatch)

    answer = world.run(script, 'run')

    assert answer == {'status': 'ready'}
    # (8.00.00) the table-wide Scans' cap is sized from both tables they read: 20,000 items over 100, twice, plus ten
    assert world.log == [('plugins', DEFAULT), ('size', 'part'), ('size', 'agents'), ('steps', HOLDER, NOW, 40, 410),
                         ('held-opening', world.store, 1800), ('run', True, 'the-held-opening', True)]


def test_resume_apply_runs_the_resumed_opening(script, monkeypatch):
    world = World(script, monkeypatch)

    world.run(script, 'resume')

    assert [entry[0] for entry in world.log] == ['plugins', 'size', 'size', 'steps', 'resumed-opening', 'resume']
    assert world.log[-2:] == [('resumed-opening', world.store), ('resume', True, 'the-resumed-opening')]


def test_no_plugins_recorded_refuses_before_any_lock_and_runs_nothing(script, monkeypatch):
    world = World(script, monkeypatch, plugins=None)

    answer = world.run(script, 'run')

    assert (answer.get('status'), answer.get('reason'), answer.get('workspace_id')) == (
        'refused', 'plugins_not_recorded', DEFAULT)
    assert world.log == [('plugins', DEFAULT)]


def test_no_default_is_refused_at_once(script, monkeypatch):
    world = World(script, monkeypatch, default=None)

    answer = world.run(script, 'run')

    assert (answer.get('status'), answer.get('reason')) == ('refused', 'no_default')
    assert world.log == []   # refused at once: nothing asked, sized or built, and no run handed an empty opening


def test_the_runs_verify_reads_the_runs_clock_when_it_runs(script, monkeypatch):
    world = World(script, monkeypatch)
    world.run(script, 'run')

    assert world.verify is not None
    world.verify(None, HOLDER, DEFAULT)

    assert world.log[-1] == ('verify', HOLDER, DEFAULT, NOW.isoformat())


# ── the command line: the lift (7.603.00, voc-lead's 12-15 20:38) ───────────────────────────────────────────────────

def _command_line(script: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Any, dry_run: Any,
                  argv: list[str], handed: list[dict[str, Any]] | None = None) -> tuple[dict[str, Any], Any]:
    """``main`` on the stacks as read (stubbed), the cut-over's store a record of calls, M1's dry run ``dry_run``:
    the report written, and the store's record. ``handed``: each call's keywords to M1's wiring, recorded."""
    import json

    from shared.test.test_migrate_cutover_run import _m2_store
    from shared.test.test_migrate_cutover_script import FakeStore

    fake = FakeStore()
    deployment = SimpleNamespace(resources=[], tables={'workspaces': 'voc-workspaces-x'},
                                 family_tables={name: f'{name}-x' for name in (
                                     'voc-projects', 'voc-aggregates', 'voc-participants', 'voc-agents',
                                     'voc-feedback')})
    wiring = importlib.import_module('migration_wiring')
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc1234', True))
    monkeypatch.setattr(script.m1, 'read_deployment', lambda _aws, _prefix: deployment)
    monkeypatch.setattr(script, 'store_for', lambda _aws, _deployment: fake.store(script))
    monkeypatch.setattr(script.m2, 'store_for', lambda *_args, **_kwargs: _m2_store(script, []))
    monkeypatch.setattr(script.m1, 'wired_dry_run', lambda _options, _context, **holder: (
        (handed if handed is not None else []).append(holder), dry_run())[1])
    monkeypatch.setattr(wiring, 'enabled_plugins', lambda _aggregates, _ws: ['plugin_a'])
    monkeypatch.setattr(wiring, 'participants_size', lambda _aws, _table: (0, 0))
    for name in ('AGGREGATES_TABLE', 'WORKSPACES_TABLE', 'AWS_DEFAULT_REGION'):
        monkeypatch.setenv(name, 'before')   # restored after the test
    path = tmp_path / 'report.json'
    script.main([*argv, '--report', str(path)])
    return json.loads(path.read_text()), fake


def test_run_apply_hold_reaches_m1s_dry_run_and_refuses_before_any_lock_when_it_is_not_ready(script, monkeypatch,
                                                                                           tmp_path):
    asked: list[int] = []
    report, fake = _command_line(script, monkeypatch, tmp_path, lambda: (asked.append(1), {'status': 'refused'})[1],
                                 ['run', '--apply', '--hold', '--region', 'us-west-2'])

    assert (report.get('status'), report.get('reason'), report.get('step')) == ('refused', 'dry_run_refused', 'run')
    assert asked == [1]   # M1's dry run asked: the refusal that stood here is lifted
    assert not [call for call in fake.calls if call[0] in ('take', 'put_freeze')]   # no lock, nothing written


def test_functions_older_than_the_checkouts_release_are_refused_by_m1s_release_check_before_any_lock(
        script, monkeypatch, tmp_path):
    """M1's own release check (what the lifted refusal waited for: M3-2's 503s and the route split deployed) refuses a
    deployment whose functions are older than the checkout's release, and the run refuses before any lock."""
    check = script.m1.release_check('7.603.0', True, {'voc-api-a': '7.600.0', 'voc-api-b': '7.603.0'})

    def dry_run() -> dict[str, Any]:
        return {'status': 'ready' if check.passed else 'refused', 'checks': [dataclasses.asdict(check)]}

    report, fake = _command_line(script, monkeypatch, tmp_path, dry_run,
                                 ['run', '--apply', '--hold', '--region', 'us-west-2'])

    assert check.passed is False
    assert (report.get('status'), report.get('reason')) == ('refused', 'dry_run_refused'), report
    assert not [call for call in fake.calls if call[0] in ('take', 'put_freeze')]


def test_resume_apply_reaches_its_own_checks(script, monkeypatch, tmp_path):
    report, fake = _command_line(script, monkeypatch, tmp_path, lambda: {'status': 'ready'},
                                 ['resume', '--apply', '--region', 'us-west-2'])

    assert (report.get('status'), report.get('reason'), report.get('step')) == ('refused', 'not_marked', 'resume')
    assert not [call for call in fake.calls if call[0] == 'take']


def test_an_apply_with_no_region_is_refused_before_any_read(script, monkeypatch, tmp_path):
    no_region(monkeypatch, tmp_path)
    stacks_never_read(script, monkeypatch)
    report = reported(script, tmp_path, ['run', '--apply', '--hold'])

    assert (report.get('status'), report.get('reason')) == ('refused', 'region_unknown')


def test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap(script, monkeypatch, tmp_path):
    """(e4)'s follow-up (7.606.00) closed TENETS.md D5's gap: after the move default's erasure panels send the erasure
    by email (the deployment's) and a whole source's (default's), so ``run --apply --hold`` asks for no acknowledgement
    and goes on to M1's dry run."""
    asked: list[int] = []

    report, _fake = _command_line(script, monkeypatch, tmp_path, lambda: (asked.append(1), {'status': 'refused'})[1],
                                  ['run', '--apply', '--hold', '--region', 'us-west-2'])

    assert (report.get('status'), report.get('reason'), report.get('gap')) == ('refused', 'dry_run_refused', None), report
    assert asked == [1]   # M1's dry run asked: nothing stood before it


def test_the_removed_gap_flag_stops_the_command_line_before_any_read(script, monkeypatch, tmp_path):
    """A runbook line that still passes ``--accept-erasure-panel-gap`` (removed in 7.606.00) fails closed: argparse
    exits 2 on the unknown option before the checkout or the stacks are read, and no report is written."""
    def never(*_args: Any) -> Any:
        raise AssertionError('read before the command line was parsed')

    monkeypatch.setattr(script.m1, 'checkout_commit', never)
    monkeypatch.setattr(script.m1, 'read_deployment', never)
    path = tmp_path / 'report.json'

    with pytest.raises(SystemExit) as stopped:
        script.main(['run', '--apply', '--hold', '--accept-erasure-panel-gap', '--region', 'us-west-2',
                     '--report', str(path)])

    assert (stopped.value.code, path.exists()) == (2, False)


def test_run_apply_hands_m1_this_runs_holder_under_its_freeze_and_none_before_the_lock(script, monkeypatch, tmp_path):
    """(7.610.00, voc-eval2's 18:29) M1 under the freeze judges M3's own schedules (migrate_default.py
    ``own_schedules``) and the held intake by the holder the cut-over hands it (``main``'s ``dry_run``,
    ``own_lock_holder=own``): ``None`` before the lock, this run's own holder under its freeze. Through
    ``run --apply --hold``'s path, M1 ready before the lock and refusing under the freeze, so the run stops right after
    that second call."""
    handed: list[dict[str, Any]] = []
    answers = iter([{'status': 'ready', 'checks': []},
                    {'status': 'refused', 'checks': [{'name': 'schedules', 'passed': False, 'detail': 'held here'}]}])
    monkeypatch.setattr(script, 'new_holder', lambda: HOLDER)

    report, _fake = _command_line(script, monkeypatch, tmp_path, lambda: next(answers),
                                  ['run', '--apply', '--hold', '--region', 'us-west-2'], handed=handed)

    assert (report.get('reason'), handed) == ('refused_under_freeze',
                                              [{'own_lock_holder': None}, {'own_lock_holder': HOLDER}]), report

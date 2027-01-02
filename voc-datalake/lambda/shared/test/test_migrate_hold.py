"""``scripts/workspaces/migrate_cutover.py``'s hold (7.533.00, the design's step 6): ``run --hold`` ends after the
routes with the freeze and the mark standing, the hold's end (``hold_until``: ``held_at`` plus ``--hold-max``) on
the freeze row; ``resume`` takes step 7 in a new run, refused without a mark naming the guard's default, without M3's
freeze, without a recorded hold, or past the hold's end (the way back is M4's rollback). ``--hold-max`` defaults to an
hour and is refused over four (precondition (d), decided 2026-12-09)."""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from typing import Any

import pytest
from moto import mock_aws

from shared import migration_freeze
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.test.moto_tables import create_pk_sk_table
from shared.test.test_migrate_cutover_run import (  # noqa: F401  (run_script: a fixture, taken by name)
    HOLDER,
    NOW,
    _m2_store,
    run_script,
)
from shared.test.test_migrate_cutover_script import FREEZE_ROW, OURS, FakeStore

FREEZE_HOLDER = str(FREEZE_ROW['holder'])
UNTIL = (NOW + timedelta(minutes=30)).isoformat()   # the hold still running at NOW
READY = {'status': 'ready', 'outcome': 'writes_open', 'freeze_lifted': True}


def _row(table: Any) -> dict[str, Any]:
    """The freeze row as moto holds it (an empty dict when it is gone)."""
    return dict(table.get_item(Key=dict(FREEZE_KEY)).get('Item') or {})


class HeldStore(FakeStore):
    """The cut-over's store after a held run: the mark naming default (OURS, the guard's), M3's freeze row with the
    hold's end, unless told otherwise."""

    def __init__(self, *, mark: Any = 'default', until: str | None = UNTIL, **given: Any):
        freeze = {**FREEZE_ROW, **({'hold_until': until} if until is not None else {})}
        mark_row = {**MARK_KEY, MIGRATED_TO: OURS} if mark == 'default' else mark
        super().__init__(mark=mark_row, freeze=given.pop('freeze', freeze), **given)

    def store(self, script):
        """The hold's deploy made (the route split, slice B): the checkout is the release, and every function carries
        the projects' switch."""
        return replace(super().store(script), release_differs=lambda: None, projects_switch=list)


def _resume(script, fake, *, apply: bool = True, opening=None, now=NOW):
    seen: list[tuple[Any, ...]] = []

    def opened(held, holder: str, default: str, freeze_holder: str) -> dict[str, Any]:
        seen.append((holder, default, freeze_holder))
        held.take_lock(holder)   # inside the resume's own hold: a renewal
        return READY

    report = script.resume_step(fake.store(script), _m2_store(script, []), apply=apply, holder=HOLDER,
                                now=lambda: now, opening=opening or opened)
    return report, seen


def test_the_holds_end_is_the_freeze_plus_its_max(script):
    assert script.hold_until_for('2026-12-07T19:00:00+00:00', 3600) == '2026-12-07T20:00:00+00:00'
    assert script.HOLD_MAX_DEFAULT_SECONDS == 3600   # an hour by default: the operator's check, kept short


def _too_long(script, seconds: int) -> None:
    with pytest.raises(ValueError, match='hold_max_too_long'):
        script.hold_until_for('2026-12-07T19:00:00+00:00', seconds)


def test_a_hold_of_no_time_is_refused(script):
    _too_long(script, 0)


def test_a_negative_hold_is_refused(script):
    _too_long(script, -1)


def test_a_hold_over_four_hours_is_refused(script):
    _too_long(script, 4 * 3600 + 1)


def test_the_command_lines_hold_max_rule_is_the_same(script):
    """The command line refuses a --hold-max before any read by this one rule."""
    assert [script.hold_max_valid(s) for s in (0, -1, 1, 3600, 4 * 3600, 4 * 3600 + 1)] == [
        False, False, True, True, True, False]


def test_four_hours_is_the_longest_hold(script):
    assert script.hold_until_for('2026-12-07T19:00:00+00:00', 4 * 3600) == '2026-12-07T23:00:00+00:00'


def test_a_resume_takes_step_7_under_its_own_hold_for_the_held_runs_freeze(script):
    fake = HeldStore()
    report, seen = _resume(script, fake)
    assert (report['status'], report['outcome'], report['workspace_id']) == ('ready', 'resumed', OURS)
    assert seen == [(HOLDER, OURS, FREEZE_HOLDER)]   # the close checks the held run's freeze and this run's hold
    assert report['opening'] == {'status': 'ready', 'freeze_lifted': True}
    assert ('take', HOLDER) in fake.calls   # a new hold of the lock, a new process


def test_a_dry_run_says_what_it_would_resume_and_takes_nothing(script):
    fake = HeldStore()
    report, seen = _resume(script, fake, apply=False)
    assert (report['outcome'], report['hold_until'], report['freeze_holder']) == ('would_resume', UNTIL, FREEZE_HOLDER)
    assert (seen, fake.writes()) == ([], [])


def _refused(script, fake, **given) -> str:
    report, seen = _resume(script, fake, **given)
    assert seen == []   # step 7 never run
    assert report['status'] == 'refused'
    return str(report['reason'])


def test_no_mark_is_refused(script):
    assert _refused(script, HeldStore(mark=None)) == 'not_marked'


def test_a_mark_naming_another_workspace_than_the_guards_default_is_refused(script):
    other = {**MARK_KEY, MIGRATED_TO: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'}
    assert _refused(script, HeldStore(mark=other)) == 'mark_not_default'


def test_no_freeze_row_is_refused(script):
    assert _refused(script, HeldStore(freeze=None)) == 'not_frozen'


def test_a_freeze_that_is_not_m3s_is_refused(script):
    assert _refused(script, HeldStore(freeze={**FREEZE_ROW, 'holder': 'someone-else', 'hold_until': UNTIL})) == (
        'freeze_foreign')


def test_a_freeze_no_hold_recorded_is_refused(script):
    """A run that stopped (its freeze kept under the mark) is not a held one: resume never opens it."""
    assert _refused(script, HeldStore(until=None)) == 'not_held'


def test_a_hold_past_its_end_is_refused_for_the_rollback(script):
    assert _refused(script, HeldStore(until=(NOW - timedelta(seconds=1)).isoformat())) == 'hold_past_max'


def test_the_checks_are_read_again_under_the_lock(script):
    """The hold's end passed between the dry checks and the take: refused under the lock, step 7 never run."""
    fake, reads = HeldStore(), {'count': 0}
    store = fake.store(script)

    def freeze_row():
        reads['count'] += 1
        frozen = dict(fake.freeze or {})
        return frozen if reads['count'] == 1 else {**frozen, 'hold_until': (NOW - timedelta(1)).isoformat()}

    report = script.resume_step(replace(store, freeze_row=freeze_row), _m2_store(script, []), apply=True,
                                holder=HOLDER, now=lambda: NOW, opening=lambda *_args: READY)
    assert (report['status'], report.get('reason')) == ('refused', 'hold_past_max')


def test_a_resumed_step_7_that_stops_is_named_and_keeps_the_freeze(script):
    fake = HeldStore()
    report, _seen = _resume(script, fake, opening=lambda *_args: {'status': 'refused', 'reason': 'last_check_refused',
                                                                   'stopped_at': 'last_check', 'freeze_lifted': False})
    assert (report['reason'], report['opening_reason'], report['opening_stopped_at']) == (
        'opening_stopped', 'last_check_refused', 'last_check')
    assert (report.get('freeze_lifted'), report.get('freeze_kept')) == (False, 'marked')


def test_the_hold_is_recorded_on_m3s_freeze_row_only_while_its_holder_is_the_runs(script):
    with mock_aws():
        workspaces = create_pk_sk_table('voc-workspaces')
        workspaces.put_item(Item=dict(FREEZE_ROW))
        assert script.set_freeze_attributes(workspaces, 'migration-m3-other', {'hold_until': UNTIL}) is False
        assert 'hold_until' not in _row(workspaces)
        assert script.set_freeze_attributes(workspaces, FREEZE_HOLDER, {'hold_until': UNTIL, 'held_at': 'x'}) is True
        assert (_row(workspaces)['hold_until'], _row(workspaces)['held_at']) == (UNTIL, 'x')   # one update, both


def test_the_command_line_takes_hold_hold_max_and_resume(script):
    options = script.parse_args(['run', '--hold'])
    assert (options.hold, options.hold_max) == (True, 3600)
    assert script.parse_args(['resume']).step == 'resume'
    assert script.parse_args(['run', '--hold', '--hold-max', '1800']).hold_max == 1800


def test_a_held_runs_report_says_it_held(script):
    """A held opening (ready, ``outcome: held``) is kept in the run's report and record as held, the freeze under the
    mark kept (``freeze_kept: marked``)."""
    kept = script._opening_kept({'status': 'ready', 'outcome': 'held', 'freeze_lifted': False})
    assert kept == {'status': 'ready', 'freeze_lifted': False, 'held': True}
    assert {'opening_held', 'hold_until', 'opening_begun'} <= set(script.RUN_FIELDS)


def test_the_retention_hold_reader_is_lockstep_with_the_runs_holder_and_cap(script):
    """shared/migration_freeze.py reads M3's hold by the run's own holder prefix and cap (7.533.00, B1)."""
    assert migration_freeze.M3_HOLDER_PREFIX == script.HOLDER_PREFIX
    assert migration_freeze.HOLD_CAP_SECONDS == script.HOLD_MAX_CAP_SECONDS

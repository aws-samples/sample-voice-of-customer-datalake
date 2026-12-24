"""(7.603.00, voc-eval2's 23:52) The counters' note of the deployment's drift reaches the run's report through the
opening: migrate_opening.py carries it beside the close's answer, migrate_cutover.py ``_opening_kept`` keeps it as
codes; it never stops the opening."""
from __future__ import annotations

from typing import Any

from shared.test.test_migrate_opening import DEFAULT, FREEZE_HOLDER, HOLDER, Held, Steps, opening_script  # noqa: F401

DRIFT = {'status': 'ready', 'summary': {'rows': 3}, 'drift': ['daily_source', 'daily_total'], 'drift_rows': 2}


def _opened(script: Any, steps: Steps) -> dict[str, Any]:
    return steps.opening(script)(Held(steps.log), HOLDER, DEFAULT, FREEZE_HOLDER)


def test_a_drift_note_rides_beside_the_close_and_never_stops_the_opening(script, monkeypatch):
    answer = _opened(script, Steps(script, monkeypatch, counters=DRIFT))
    assert answer == {'status': 'ready', 'outcome': 'writes_open', 'freeze_lifted': True,
                      'counters_drift': ['daily_source', 'daily_total'], 'counters_drift_rows': 2, 'reread_seconds': 0.0, 'reread_carried': 0}


def test_a_note_left_unread_is_said_never_read_as_no_drift(script, monkeypatch):
    unread = {'status': 'ready', 'summary': {'rows': 3}, 'drift_unread': True}
    answer = _opened(script, Steps(script, monkeypatch, counters=unread))
    assert (answer.get('status'), answer.get('counters_drift_unread')) == ('ready', True)
    assert script.cutover._opening_kept(answer).get('counters_drift_unread') is True
    assert 'counters_drift_unread' not in script.cutover._opening_kept({'status': 'ready'})


def test_no_drift_adds_nothing(script, monkeypatch):
    answer = _opened(script, Steps(script, monkeypatch))
    assert 'counters_drift' not in answer


def test_the_report_keeps_the_note_as_codes(script):
    kept = script.cutover._opening_kept({'status': 'ready', 'counters_drift': ['daily_total', 'not a code!'],
                                         'counters_drift_rows': 2})
    assert (kept.get('counters_drift'), kept.get('counters_drift_rows')) == (['daily_total', 'unnamed'], 2)
    bare = script.cutover._opening_kept({'status': 'ready', 'counters_drift_rows': 'many'})
    assert 'counters_drift' not in bare
    assert 'counters_drift_rows' not in bare

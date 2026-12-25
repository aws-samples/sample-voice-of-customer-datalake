"""``scripts/workspaces/migrate_cutover.py``'s hold through ``main`` and ``run_step`` (7.533.00, round 1's S-3, S-4,
S-5, S-6 and S-2's resume side): ``--hold-max`` refused before any read, and only for ``run --hold``; a held run's
report and record keep the hold's end; a naive or malformed hold's end refused, named; a resume whose step 7 began is
taken whatever the hold's end; a resume's stopped report keeps the run's fields (a lost close's freeze state)."""
from __future__ import annotations

import json
from datetime import timedelta
from typing import Any

import boto3
from moto import mock_aws

from shared.test.moto_tables import create_pk_sk_table
from shared.test.test_migrate_cutover_mark import VERIFIED, MarkingStore, _run, _verified
from shared.test.test_migrate_cutover_run import (  # noqa: F401  (run_script: a fixture, taken by name)
    HOLDER,
    NOW,
    run_script,
)
from shared.test.test_migrate_cutover_script import FREEZE_ROW, OURS
from shared.test.test_migrate_hold import FREEZE_HOLDER, UNTIL, HeldStore, _refused, _resume, _row


def _never(*_args: Any, **_kwargs: Any) -> None:
    raise AssertionError('the stacks were read')


def _main(script, monkeypatch, tmp_path, *args: str) -> dict[str, Any]:
    monkeypatch.setattr(script.m1, 'read_deployment', _never)
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc1234', True))
    path = tmp_path / 'report.json'
    assert script.main([*args, '--region', 'us-west-2', '--report', str(path)]) == 1
    return json.loads(path.read_text())


def test_main_refuses_a_hold_over_four_hours_before_any_read(script, monkeypatch, tmp_path):
    written = _main(script, monkeypatch, tmp_path, 'run', '--hold', '--hold-max', str(4 * 3600 + 1))
    assert (written['status'], written['reason'], written['step']) == ('refused', 'hold_max_too_long', 'run')


def test_main_checks_hold_max_only_for_a_held_run(script, monkeypatch, tmp_path):
    """Round 1's nit: another step given a --hold-max is not refused by it (here: run --apply's own refusal, without
    --hold since the route split's slice B)."""
    written = _main(script, monkeypatch, tmp_path, 'run', '--apply', '--hold-max', '0')
    assert written['reason'] == 'run_apply_needs_hold'


def _held_opening():
    def run(held, holder: str, _default: str, _freeze_holder: str) -> dict[str, Any]:
        held.take_lock(holder)
        return {'status': 'ready', 'outcome': 'held', 'freeze_lifted': False, 'hold_until': UNTIL}
    return run


def test_a_held_run_reports_its_hold_and_its_end_and_keeps_the_freeze(script):
    """Round 1's S-5 and S-6: through run_step, a held opening's end in the report beside ``opening_held``."""
    fake = MarkingStore(timeout=30)
    report = _run(script, fake, verify=_verified(VERIFIED), opening=_held_opening())
    assert (report.get('opening_held'), report.get('hold_until')) == (True, UNTIL)
    assert (report.get('freeze_lifted'), report.get('freeze_kept')) == (False, 'marked')
    assert 'delete_freeze' not in [call[0] for call in fake.calls]


def test_a_naive_hold_end_is_refused_unreadable(script):
    """Round 1's S-3: never compared with an aware now (a TypeError before)."""
    assert _refused(script, HeldStore(until='2026-12-07T23:00:00')) == 'hold_unreadable'


def test_a_malformed_hold_end_is_refused_unreadable(script):
    assert _refused(script, HeldStore(until='not-a-time')) == 'hold_unreadable'


def test_a_resume_whose_step_7_began_is_taken_past_the_holds_end(script):
    """Round 1's S-2: open_writes is forward-only, so a resume that stopped after it is never stranded."""
    past = (NOW - timedelta(minutes=5)).isoformat()
    fake = HeldStore(freeze={**FREEZE_ROW, 'hold_until': past, 'opening_begun_at': past})
    report, seen = _resume(script, fake)
    assert (report['status'], report.get('outcome'), report.get('opening_begun')) == ('ready', 'resumed', True)
    assert seen == [(HOLDER, OURS, FREEZE_HOLDER)]


def test_a_resume_whose_close_lost_its_answer_keeps_the_runs_fields(script):
    """Round 1's S-4: the stopped report the run's (the freeze's state the lost close read back)."""
    lost = {'status': 'error', 'reason': 'close_unanswered', 'stopped_at': 'close', 'freeze_lifted': False,
            'freeze_state': 'standing'}
    report, _seen = _resume(script, HeldStore(), opening=lambda *_args: lost)
    assert (report['opening_reason'], report['opening_stopped_at'], report['opening_freeze_state']) == (
        'close_unanswered', 'close', 'standing')


class _Aws:
    """``store_for``'s ``aws``: moto's DynamoDB resource (inside the test's ``mock_aws``)."""

    @staticmethod
    def resource(_name: str):
        return boto3.resource('dynamodb', region_name='us-east-1')


def test_the_wired_store_marks_step_7_and_the_hold_on_m3s_freeze_row_only_for_its_holder(script):
    """Through ``store_for``'s own wiring: step 7's start as ``opening_begun_at``, the hold as ``hold_until``, each
    written only while the row's holder is the one given."""
    with mock_aws():
        workspaces = create_pk_sk_table('voc-workspaces')
        create_pk_sk_table('voc-aggregates')
        workspaces.put_item(Item=dict(FREEZE_ROW))
        deployment = script.m1.Deployment(resources=[], tables={'workspaces': 'voc-workspaces'},
                                          family_tables={'voc-aggregates': 'voc-aggregates'})
        store = script.store_for(_Aws(), deployment, now=lambda: NOW)
        at = NOW.isoformat()
        assert store.mark_opening_begun('migration-m3-other', at) is False   # another run's freeze
        assert store.record_hold('migration-m3-other', UNTIL, at) is False
        assert 'opening_begun_at' not in _row(workspaces)
        assert store.mark_opening_begun(FREEZE_HOLDER, at) is True
        row = _row(workspaces)
        assert (row['opening_begun_at'], 'hold_until' in row) == (at, False)
        assert store.record_hold(FREEZE_HOLDER, UNTIL, at) is True
        assert (_row(workspaces)['hold_until'], _row(workspaces)['held_at']) == (UNTIL, at)


def _dry(script, monkeypatch, tmp_path, *args: str) -> dict[str, Any]:
    """``main``'s run dry run over stubs: the stacks read as a deployment, the run's own answer ready."""
    monkeypatch.setattr(script.m1, 'read_deployment', lambda _aws, _prefix: script.m1.Deployment(
        resources=[], tables={'workspaces': 'voc-workspaces'}, family_tables={'voc-aggregates': 'voc-aggregates'}))
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc1234', True))
    monkeypatch.setattr(script, 'store_for', lambda _aws, _deployment: None)
    monkeypatch.setattr(script.m2, 'store_for', lambda *_args, **_kwargs: None)
    answer = script.m2.Reporter('run', False, lambda: NOW)('ready', outcome='would_freeze')
    monkeypatch.setattr(script, 'run_step', lambda *_args, **_kwargs: answer)
    path = tmp_path / f'report-{len(args)}.json'   # one file a run: each call reads its own
    script.main([*args, '--region', 'us-west-2', '--report', str(path)])
    return json.loads(path.read_text())


def test_main_runs_dry_run_says_the_hold_it_would_take(script, monkeypatch, tmp_path):
    """7.540.00: ``main``'s run dry run goes through held_dry_run with the command line's hold."""
    held = _dry(script, monkeypatch, tmp_path, 'run', '--hold', '--hold-max', '1800')
    assert (held.get('hold'), held.get('hold_max_seconds')) == (True, 1800)
    plain = _dry(script, monkeypatch, tmp_path, 'run')
    assert ('hold' in plain, 'hold_max_seconds' in plain) == (False, False)

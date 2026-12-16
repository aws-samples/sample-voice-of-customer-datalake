"""(7.610.00, voc-lead's 12-16 20:38) The final go's GO rests on its reads in code (role_tools ``_go_read_all``): the
harness refuses a GO by name after a gate read refused past a cap (gate_tools ``ReadRefused``, carried by the task's
checkpoints), before the findings were read, while a page of them is unread, or when the shards changed since. The
blocking findings come a page at a time and the should-fix ones and nits are counted (neither holds a GO back), so a
busy run's never stop its final go; past the pages a session reads, the read refuses, to a person."""
from __future__ import annotations

import json
from typing import Any

import pytest

from engineering.runtime.harness import gate_tools
from engineering.runtime.harness.main import _restore
from engineering.runtime.harness.review_tools import PAGE_CHARS
from engineering.runtime.test.harness_fakes import HARNESS_COMMIT, RUN_ID, timed, world
from engineering.runtime.test.test_engineering_gate_reads_paged import FINDING, HEAD, every_row, rows
from engineering.runtime.test.test_engineering_issue_gate_tools import TREE

BASE = f'ws/default/runs/{RUN_ID}'
AT = f'commits/{HARNESS_COMMIT}'
MODEL = 'global.anthropic.claude-opus-5-5'
GO = {'verdict': 'GO', 'reasons': ['every check passed, no blocking finding open']}
NO_GO = {'verdict': 'NO-GO', 'reasons': ['a read was refused']}
NIT = {**FINDING, 'severity': 'nit', 'title': 'a nit'}
SHOULD = {**FINDING, 'severity': 'should_fix', 'title': 'should fix'}
#: gate_tools ``MAX_FINDINGS_PAGES`` (pinned in its own test; a literal, so the tests at it are red at their own
#: assertions on code without it, as ``raising=False`` lets the page size be set on code without it).
PAGES_CAP = 4


def _final_go(tmp_path: Any) -> Any:
    """A final go's session that may write a GO: its model, and the tree it judges, still its checkout's."""
    w = world(tmp_path, role='final-go')
    w.session.context.agent_id, w.session.context.model = 'final-go-9', MODEL
    w.session.context.gate_tree = w.runner.tree = TREE
    return w


def _put(w: Any, agent: str, found: list[dict[str, Any]], package: str = 'src', name: str = 'review') -> None:
    w.store.objects[f'{BASE}/{agent}/{AT}/{package}/attempt-1/{name}.jsonl'] = ''.join(
        json.dumps(row) + '\n' for row in found).encode()


def _past_the_shards_cap(w: Any) -> None:
    for n in range(gate_tools.MAX_SHARDS + 1):
        _put(w, 'commit-reviewer-5', [FINDING], package=f'pkg{n % 2}', name=f'r{n:04d}')


def _read(w: Any, page: int = 1) -> Any:
    return w.session.tools.call('read_findings', {'page': page})


def _go(w: Any) -> Any:
    return w.session.tools.call('write_gate_record', GO)


# ── a GO after a refused read ──────────────────────────────────────────────────────────────────────────────────────

def test_a_go_after_a_refused_findings_read_is_refused_by_name(tmp_path: Any):
    w = _final_go(tmp_path)
    _past_the_shards_cap(w)
    assert _read(w).error
    go = _go(w)
    assert (go.error, 'one was refused' in go.text) == (True, True), go.text
    assert gate_tools.SHARDS_PAST_CAP in go.text
    assert not w.session.tools.call('write_gate_record', NO_GO).error


def test_a_go_after_a_refused_gate_record_read_is_refused_by_name(tmp_path: Any):
    w = _final_go(tmp_path)
    for n in range(gate_tools.MAX_GATE_KEYS + 1):
        w.store.objects[f'{BASE}/gate-runner-3/{AT}/_gate/attempt-1/log-{n:05d}.txt'] = b'{}'
    _put(w, 'hunter-1', [FINDING])
    assert w.session.tools.call('read_gate_record', {}).error
    assert not _read(w).error
    go = _go(w)
    assert (go.error, 'one was refused' in go.text) == (True, True), go.text
    assert gate_tools.RECORDS_PAST_CAP in go.text


def test_a_refused_read_is_kept_by_the_tasks_continuation(tmp_path: Any):
    """The refusal is in the checkpoint, so a continuation (a new session from it) cannot GO without it."""
    w = _final_go(tmp_path)
    _past_the_shards_cap(w)
    assert _read(w).error
    key = w.session.checkpoint(turn=3, clean=True)
    state = json.loads(w.store.objects[key])
    again = _final_go(tmp_path / 'again')
    _put(again, 'hunter-1', [FINDING])
    _restore(again.session, again.store, key.rsplit('/', 1)[1], state)
    assert not _read(again).error
    go = _go(again)
    assert (go.error, gate_tools.SHARDS_PAST_CAP in go.text) == (True, True), go.text


def test_a_bad_argument_or_a_failed_store_is_no_refusal_kept(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    """A page past the last, a record's key of the right shape for no record, a store that fails: each answered as
    an error, none kept and none marking a page read; the GO stands once every page is read whole."""
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING])

    def failing(key: str, _limit: int) -> bytes:
        raise OSError(f'the store timed out on {key}')

    with monkeypatch.context() as patched:
        patched.setattr(w.store, 'get', failing)
        assert _read(w).error
    assert 'read them with read_findings first' in _go(w).text
    def answered(page: Any) -> Any:
        try:
            return w.session.tools.call('read_findings', {'page': page}).error
        except Exception as crashed:   # noqa: BLE001 - (a crash is no answer: the assertion below names it)
            return type(crashed).__name__

    assert [answered(page) for page in (0, 2, 'one')] == [True, True, True]
    missing = w.session.tools.call('read_gate_record', {'key': f'{BASE}/gate-runner-3/{AT}/_gate/attempt-2/record.json'})
    assert (missing.error, 'no gate record could be read at that key' in missing.text) == (True, True), missing.text
    assert not _read(w).error
    go = _go(w)
    assert not go.error, go.text


# ── the findings read, every page, before a GO ─────────────────────────────────────────────────────────────────────

def test_a_go_before_the_findings_are_read_is_refused(tmp_path: Any):
    w = _final_go(tmp_path)
    go = _go(w)
    assert (go.error, 'read them with read_findings first' in go.text) == (True, True), go.text
    assert not _read(w).error   # (no finding at all: one page, read)
    assert not _go(w).error


def test_a_go_while_a_findings_page_is_unread_is_refused_naming_it(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)   # (one finding a page)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING, {**FINDING, 'title': 'second'}])
    first = _read(w)
    assert (first.error, f'{HEAD} page 1 of 2;' in first.text,
            '(read_findings with page 2 for the next)' in first.text) == (False, True, True), first.text
    go = _go(w)
    assert (go.error, 'pages 2 of 2 are unread' in go.text) == (True, True), go.text
    second = _read(w, 2)
    assert ([row['title'] for row in rows(second)], second.text.endswith('(the last page)')) == (['second'], True)
    assert not _go(w).error


def test_the_pages_read_are_kept_by_the_tasks_continuation(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    """A final go that read page 1 of 2, then started again from its checkpoint, reads page 2 alone and writes its GO
    (its pages read and their digest are in the checkpoint; the GO lists the shards again)."""
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING, {**FINDING, 'title': 'second'}])
    timed(w.store, {})   # (each key's time its own, as S3's: the fake's own moves with the keys around it)
    assert not _read(w).error
    key = w.session.checkpoint(turn=3, clean=True)
    again = _final_go(tmp_path / 'again')
    again.store.objects.update(w.store.objects)
    timed(again.store, {})
    _restore(again.session, again.store, key.rsplit('/', 1)[1], json.loads(w.store.objects[key]))
    assert not _read(again, 2).error
    go = _go(again)
    assert not go.error, go.text


def test_findings_changed_between_pages_are_read_again_from_their_new_pages(tmp_path: Any,
                                                                          monkeypatch: pytest.MonkeyPatch):
    """A shard written between two pages moves the findings: the pages read before are cleared, the answer says so,
    and the GO waits until every page of the new numbering is read."""
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [{**FINDING, 'title': 'b'}, {**FINDING, 'title': 'c'}])
    assert not _read(w).error
    _put(w, 'commit-reviewer-2', [{**FINDING, 'title': 'a'}])   # (sorted first: every finding moves a page on)
    second = _read(w, 2)
    assert (second.error, 'changed since you last read them' in second.text) == (False, True), second.text
    assert [row['title'] for row in rows(second)] == ['b']
    go = _go(w)
    assert (go.error, 'pages 1, 3 of 3 are unread' in go.text) == (True, True), go.text
    assert [_read(w, page).error for page in (1, 3)] == [False, False]
    assert not _go(w).error


def test_a_shard_written_after_the_last_page_holds_the_go_back(tmp_path: Any):
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING])
    assert not _read(w).error
    _put(w, 'commit-reviewer-2', [{**FINDING, 'title': 'late'}])
    go = _go(w)
    assert (go.error, 'they changed since' in go.text) == (True, True), go.text
    assert not _read(w).error
    assert not _go(w).error


def test_the_shards_are_read_once_for_a_digest_and_listed_at_each_page(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING, {**FINDING, 'title': 'second'}])
    got, gets = w.store.get, []
    monkeypatch.setattr(w.store, 'get', lambda key, limit: (gets.append(key), got(key, limit))[1])
    assert [_read(w, page).error for page in (1, 2, 1)] == [False, False, False]
    assert len(gets) == 1


# ── the should-fix ones and nits counted; the pages a session reads ────────────────────────────────────────────────

def test_should_fix_findings_and_nits_are_counted_never_shown_and_never_fill_a_page(tmp_path: Any):
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [NIT] * 150 + [SHOULD] * 50)
    _put(w, 'commit-reviewer-2', [FINDING, *[NIT] * 199])
    read = _read(w)
    assert (read.error, f'{HEAD} page 1 of 1; besides, 50 should_fix, 349 nit finding(s)' in read.text) == (
        False, True), read.text
    assert [row['severity'] for row in rows(read)] == ['blocking']


def test_findings_past_their_pages_cap_refuse_by_name(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)   # (one finding a page)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING] * PAGES_CAP)
    _put(w, 'commit-reviewer-2', [FINDING])
    read = _read(w)
    assert (read.error, 'more than a session reads' in read.text) == (True, True), read.text
    assert gate_tools.FINDINGS_PAST_CAP in read.text


def test_findings_at_their_pages_cap_exactly_are_read_and_reach_a_go(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING] * (PAGES_CAP - 1))
    _put(w, 'commit-reviewer-2', [FINDING])
    first = _read(w)
    assert (first.error, f'page 1 of {PAGES_CAP};' in first.text) == (False, True), first.text
    found, stopped = every_row(w)
    assert (stopped, len(found)) == ('', PAGES_CAP)
    assert not _go(w).error


def test_the_pages_cap_is_under_half_a_sessions_input():
    """``MAX_FINDINGS_PAGES`` pages of ``FINDINGS_PAGE_CHARS`` as the model reads them (JSON with its escapes, at 3
    characters a token) are under half of a session's input (converse_loop ``MAX_INPUT_TOKENS``)."""
    from engineering.runtime.harness.converse_loop import MAX_INPUT_TOKENS
    pages, chars = (getattr(gate_tools, name, None) for name in ('MAX_FINDINGS_PAGES', 'FINDINGS_PAGE_CHARS'))
    assert (pages, chars) == (PAGES_CAP, PAGE_CHARS)
    assert PAGES_CAP * PAGE_CHARS / 3 < MAX_INPUT_TOKENS / 2


# ── a busy run at the reader's bound ───────────────────────────────────────────────────────────────────────────────

def test_a_busy_run_whose_blocking_findings_fill_every_page_is_read_whole_and_reaches_its_verdict(tmp_path: Any):
    """The shipped flows' largest run (``max_tasks`` 40: 40 commit reviewers, each one full shard of role_tools
    ``MAX_LINES``), its blocking findings at their full size (a 500-character evidence, a 200-character title and a
    100-character rule) filling exactly ``MAX_FINDINGS_PAGES`` pages, the rest should-fix and nits: every page read,
    every finding counted, and the GO written. (More blocking findings than these pages hold are refused by name, to
    a person: ``test_findings_past_their_pages_cap_refuse_by_name``.)"""
    from engineering.runtime.harness.role_tools import MAX_LINES
    w = _final_go(tmp_path)
    full = {**FINDING, 'line': 100, 'rule': 'r' * 100, 'title': 't' * 200, 'evidence': 'e' * 500}
    served = {name: value for name, value in full.items() if name != 'schema'}
    size = len(json.dumps({'by': 'commit-reviewer-10', **served}, sort_keys=True)) + 2   # (every row this size)
    blocking = (PAGE_CHARS // size) * PAGES_CAP
    for n in range(40):
        mine = blocking // 40 + (1 if n < blocking % 40 else 0)
        _put(w, f'commit-reviewer-{10 + n}', [full] * mine + [SHOULD] * 20 + [NIT] * (MAX_LINES - 20 - mine),
             package=f'pkg{n:02d}')
    first = _read(w)
    assert (first.error, f'page 1 of {PAGES_CAP}; besides, 800 should_fix' in first.text) == (False, True), (
        first.text[:300])
    found, stopped = every_row(w)
    assert (stopped, len(found)) == ('', blocking)
    go = _go(w)
    assert not go.error, go.text


def test_the_shards_cap_holds_the_runs_the_flows_and_their_calibration_record():
    from engineering.orchestration.calibrate import MAX_TASKS
    from engineering.runtime.harness.role_tools import MAX_RESULT_KEYS
    assert gate_tools.MAX_SHARDS >= MAX_TASKS * MAX_RESULT_KEYS
    assert gate_tools.MAX_PACKAGES == gate_tools.MAX_SHARDS


# ── the final go's skill ───────────────────────────────────────────────────────────────────────────────────────────

def test_the_final_gos_skill_reads_every_page_and_writes_no_go_on_any_refusal():
    """The final go's skill (version 8): every page of ``read_findings``, read last; a refusal, for any reason it
    gives, is a NO-GO quoting it, never "no finding"."""
    from engineering.skills.templates import bundled
    template = bundled().skill('final-go')
    assert template is not None
    text = json.dumps(template.record)
    assert ('every page of `read_findings`' in text, 'refuses, for any reason it gives' in text,
            'A refused read is never \\"no' in text, template.version) == (True, True, True, 8)

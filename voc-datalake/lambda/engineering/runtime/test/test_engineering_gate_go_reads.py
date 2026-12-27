"""(7.610.00, voc-lead's 12-16 20:38) The final go's GO rests on its reads in code (role_tools ``_go_read_all``): the
harness refuses a GO by name after a gate read refused past a cap (gate_tools ``ReadRefused``, carried by the task's
checkpoints), before the findings were read, while a page of them is unread, or when the shards changed since. The
blocking findings come a page at a time and the should-fix ones and nits are counted (neither holds a GO back), so a
busy run's never stop its final go; past the pages a session reads, the read refuses, to a person."""
from __future__ import annotations

import json
import re
from typing import Any

import pytest

from engineering.runtime.harness import gate_tools
from engineering.runtime.harness.main import _restore
from engineering.runtime.harness.review_tools import PAGE_CHARS
from engineering.runtime.test.gate_fakes import AT, BASE, FINDING, HEAD, RECORD, TREE, every_row, read_findings, rows
from engineering.runtime.test.harness_fakes import HARNESS_COMMIT, RUN_ID, timed, world

#: The gate runner's GO record of the judged tree (every final go here has one, ``_final_go``).
RECORD_KEY = f'{BASE}/gate-runner-3/{AT}/_gate/attempt-1/record.json'
MODEL = 'global.anthropic.claude-opus-5-5'
GO = {'verdict': 'GO', 'reasons': ['every check passed, no blocking finding open']}
NO_GO = {'verdict': 'NO-GO', 'reasons': ['a read was refused']}
NIT = {**FINDING, 'severity': 'nit', 'title': 'a nit'}
SHOULD = {**FINDING, 'severity': 'should_fix', 'title': 'should fix'}
#: gate_tools ``MAX_FINDINGS_PAGES`` (pinned in its own test; a literal, so the tests at it are red at their own
#: assertions on code without it, as ``raising=False`` lets the page size be set on code without it).
PAGES_CAP = 4
#: gate_tools ``MAX_RECORD_READS``, a literal the same way (pinned in its at-cap test).
RECORD_READS = 200


def _final_go(tmp_path: Any) -> Any:
    """A final go's session that may write a GO: its model, the tree it judges (still its checkout's), and a gate
    runner's GO record of that tree in the run."""
    w = world(tmp_path, role='final-go')
    w.session.context.agent_id, w.session.context.model = 'final-go-9', MODEL
    w.session.context.gate_tree = w.runner.tree = TREE
    w.store.objects[RECORD_KEY] = json.dumps(RECORD).encode()
    return w


def _put(w: Any, agent: str, found: list[dict[str, Any]], package: str = 'src', name: str = 'review') -> None:
    w.store.objects[f'{BASE}/{agent}/{AT}/{package}/attempt-1/{name}.jsonl'] = ''.join(
        json.dumps(row) + '\n' for row in found).encode()


def _past_the_shards_cap(w: Any) -> None:
    for n in range(gate_tools.MAX_SHARDS + 1):
        _put(w, 'commit-reviewer-5', [FINDING], package=f'pkg{n % 2}', name=f'r{n:04d}')


def _past_the_records_cap(w: Any) -> None:
    """Keys past ``MAX_GATE_KEYS`` under a gate runner's records (logs: no record)."""
    for n in range(gate_tools.MAX_GATE_KEYS + 1):
        w.store.objects[f'{BASE}/gate-runner-3/{AT}/_gate/attempt-1/log-{n:05d}.txt'] = b'{}'


def _go(w: Any) -> Any:
    """The gate runner's record read (the newest of the judged tree), then the GO written."""
    assert not w.session.tools.call('read_gate_record', {}).error
    return w.session.tools.call('write_gate_record', GO)


# ── a GO after a refused read ──────────────────────────────────────────────────────────────────────────────────────

def test_a_go_after_a_refused_findings_read_is_refused_by_name(tmp_path: Any):
    w = _final_go(tmp_path)
    _past_the_shards_cap(w)
    assert read_findings(w).error
    go = _go(w)
    assert (go.error, 'one was refused' in go.text) == (True, True), go.text
    assert gate_tools.SHARDS_PAST_CAP in go.text
    assert not w.session.tools.call('write_gate_record', NO_GO).error


def test_a_go_after_a_refused_gate_record_read_is_refused_by_name(tmp_path: Any):
    w = _final_go(tmp_path)
    _past_the_records_cap(w)
    _put(w, 'hunter-1', [FINDING])
    assert w.session.tools.call('read_gate_record', {}).error
    assert not read_findings(w).error
    go = w.session.tools.call('write_gate_record', GO)
    assert (go.error, 'one was refused' in go.text) == (True, True), go.text
    assert gate_tools.RECORDS_PAST_CAP in go.text


# ── the gate runner's GO record of the judged tree ─────────────────────────────────────────────────────────────────

#: The two refusals of a GO on the gate record (role_tools ``_go_read_all``): none read is a GO, and the one read is
#: not the tree's newest when the records are read again at the GO.
NONE_HELD = "GO record of the tree you judge: read it with read_gate_record and no key first"
NOT_NEWEST = 'it is not the newest of the tree you judge now'


def _record_at(w: Any, runner: int, attempt: int, verdict: Any, tree: str = TREE) -> str:
    key = f'{BASE}/gate-runner-{runner}/{AT}/_gate/attempt-{attempt}/record.json'
    w.store.objects[key] = json.dumps({**RECORD, 'verdict': verdict, 'tree_hash': tree}).encode()
    return key


def _go_after_reads(w: Any) -> Any:
    """The findings read, the gate record read with no key, then a GO: the GO's result, for the test to judge."""
    assert not read_findings(w).error
    return _go(w)


def _newer_records(w: Any, count: int, tree_at: str = '2026-11-16T10:00:00Z',
                   extra: dict[str, str] | None = None) -> None:
    """``count`` records of another tree, at 11:00 and after; the judged tree's GO at ``tree_at`` (older, or newer);
    ``extra``: other keys' times, listed with them."""
    times = {RECORD_KEY: tree_at, **(extra or {})}
    for n in range(count):
        times[_record_at(w, 90, n + 1, 'GO', tree='a' * 40)] = f'2026-11-16T11:{n // 60:02d}:{n % 60:02d}Z'
    timed(w.store, times)


def test_a_go_before_the_gate_record_is_read_is_refused_by_name(tmp_path: Any):
    w = _final_go(tmp_path)
    assert not read_findings(w).error
    go = w.session.tools.call('write_gate_record', GO)
    assert (go.error, NONE_HELD in go.text) == (True, True), go.text
    assert not _go(w).error


@pytest.mark.parametrize('verdict', ['NO-GO', 'STOPPED'])
def test_a_go_on_a_newest_record_that_is_not_a_go_is_refused(tmp_path: Any, verdict: str):
    """The judged tree's newest record is the one a GO rests on: a newer NO-GO or STOPPED of it holds no GO, though an
    older GO of the same tree is in the run, and though the model read that older GO by its key (the records read
    again at the GO find another newest)."""
    w = _final_go(tmp_path)
    newer = _record_at(w, 3, 2, verdict)
    timed(w.store, {RECORD_KEY: '2026-11-16T10:00:00Z', newer: '2026-11-16T10:05:00Z'})
    assert not read_findings(w).error
    assert not w.session.tools.call('read_gate_record', {'key': RECORD_KEY}).error
    go = w.session.tools.call('write_gate_record', GO)
    assert (go.error, NOT_NEWEST in go.text) == (True, True), go.text
    again = _go(w)   # (read with no key: its newest, the NO-GO or STOPPED, holds none)
    assert (again.error, NONE_HELD in again.text) == (True, True), again.text


def test_the_judged_trees_record_is_found_past_newer_records_of_other_trees(tmp_path: Any):
    """Six records of other trees, newer than the judged tree's GO: the tree's is read (each record's tree is its own,
    read newest first), never "no gate record of the tree you judge yet", and the GO rests on it."""
    w = _final_go(tmp_path)
    times = {RECORD_KEY: '2026-11-16T10:00:00Z'}
    for n in range(2, 8):
        times[_record_at(w, 10 + n, 1, 'GO', tree=f'{n}' * 40)] = f'2026-11-16T10:0{n}:00Z'
    timed(w.store, times)
    read = w.session.tools.call('read_gate_record', {})
    assert (read.error, RECORD_KEY in read.text) == (False, True), read.text
    assert not read_findings(w).error
    go = w.session.tools.call('write_gate_record', GO)
    assert not go.error, go.text


def test_records_of_other_trees_past_the_reads_cap_refuse_by_name(tmp_path: Any):
    w = _final_go(tmp_path)
    _newer_records(w, RECORD_READS)
    read = w.session.tools.call('read_gate_record', {})
    assert (read.error, 'is a readable record of the tree you judge' in read.text) == (True, True), read.text
    assert gate_tools.RECORDS_PAST_READS in read.text


def test_the_judged_trees_record_at_the_reads_cap_exactly_is_read(tmp_path: Any):
    w = _final_go(tmp_path)
    _newer_records(w, RECORD_READS - 1)
    read = w.session.tools.call('read_gate_record', {})
    assert (read.error, RECORD_KEY in read.text) == (False, True), read.text[:300]
    assert gate_tools.MAX_RECORD_READS == RECORD_READS


def test_the_reads_cap_after_the_trees_newest_is_found_answers_it_and_says_the_rest_was_left(tmp_path: Any):
    """The judged tree's GO is the newest record, and more than the cap of older records of other trees follow: the
    tree's newest is in hand, so the read answers it, saying the older rest was left unread, and the GO rests on it."""
    w = _final_go(tmp_path)
    _newer_records(w, RECORD_READS + 1, tree_at='2026-11-16T12:00:00Z')
    read = w.session.tools.call('read_gate_record', {})
    assert (read.error, RECORD_KEY in read.text, f'left unread past {RECORD_READS}' in read.text) == (
        False, True, True), read.text[-300:]
    assert not read_findings(w).error
    go = w.session.tools.call('write_gate_record', GO)
    assert not go.error, go.text


def test_the_reads_cap_with_only_an_unreadable_record_found_refuses_by_name(tmp_path: Any):
    """An unreadable record is the newest, and more than the cap of older records of other trees follow: no record of
    the tree that reads was found, so the read refuses by name, never "the unreadable one" as the tree's."""
    w = _final_go(tmp_path)
    broken = f'{BASE}/gate-runner-4/{AT}/_gate/attempt-1/record.json'
    w.store.objects[broken] = b'{not json'
    _newer_records(w, RECORD_READS + 1, extra={broken: '2026-11-16T13:00:00Z'})
    read = w.session.tools.call('read_gate_record', {})
    assert (read.error, gate_tools.RECORDS_PAST_READS in read.text) == (True, True), read.text[:300]


def test_a_newer_unreadable_record_holds_the_go_back(tmp_path: Any):
    """A record that does not read says no tree: newer than the tree's GO, it may be the tree's newest, so no GO rests
    on the older one."""
    w = _final_go(tmp_path)
    newer = f'{BASE}/gate-runner-4/{AT}/_gate/attempt-1/record.json'
    w.store.objects[newer] = b'{not json'
    timed(w.store, {RECORD_KEY: '2026-11-16T10:00:00Z', newer: '2026-11-16T10:05:00Z'})
    go = _go_after_reads(w)
    assert (go.error, NONE_HELD in go.text) == (True, True), go.text


@pytest.mark.parametrize(('go_at', 'no_go_at'), [((3, 7), (4, 5)), ((4, 7), (3, 5)), ((3, 9), (3, 10)),
                                                ((3, 10), (3, 9))])
def test_records_of_the_tree_in_one_second_that_disagree_hold_no_go(tmp_path: Any, go_at: tuple[int, int],
                                                                   no_go_at: tuple[int, int]):
    """S3's times are to the second: a GO and a NO-GO of the tree listed in one second (two gate runners', either way
    round, or one's attempts 9 and 10, where "attempt-10" sorts before "attempt-9" as text): which is newer cannot be
    told, so neither holds a GO."""
    w = _final_go(tmp_path)
    _record_at(w, *go_at, 'GO')
    _record_at(w, *no_go_at, 'NO-GO')
    timed(w.store, {RECORD_KEY: '2026-11-16T09:00:00Z'}, default='2026-11-16T10:00:00Z')
    go = _go_after_reads(w)
    assert (go.error, NONE_HELD in go.text) == (True, True), go.text


@pytest.mark.parametrize('read', ['first', 'at the GO'])
def test_more_records_of_the_tree_in_one_second_than_the_answer_holds_are_all_read(tmp_path: Any, read: str):
    """Six records of the tree in its newest second, five GOs and a NO-GO that sorts after them: the newest second is
    read whole, past the ``MAX_RECORDS`` answer, so the NO-GO is seen and no GO stands, whether at the first read or
    at the GO's read again (the five GOs read first, the NO-GO written since)."""
    w = _final_go(tmp_path)
    for runner in range(4, 9):
        _record_at(w, runner, 1, 'GO')
    if read == 'first':
        _record_at(w, 1, 1, 'NO-GO')   # (gate-runner-1: sorted last of the second, by key)
    timed(w.store, {RECORD_KEY: '2026-11-16T09:00:00Z'}, default='2026-11-16T10:00:00Z')
    assert not read_findings(w).error
    first = w.session.tools.call('read_gate_record', {})
    assert not first.error, first.text
    if read == 'first':   # (the sixth of the second answered by what the tie rule reads: its key, verdict and time)
        views = json.loads(first.text.split('\n', 1)[1].rsplit('\n', 1)[0])
        assert [sorted(view) for view in views[5:]] == [['key', 'listed_at', 'verdict']], views[5:]
    if read == 'at the GO':
        _record_at(w, 1, 1, 'NO-GO')   # (written since the read; the listing's default time is the same second)
    go = w.session.tools.call('write_gate_record', GO)
    assert (go.error, (NONE_HELD if read == 'first' else NOT_NEWEST) in go.text) == (True, True), go.text


@pytest.mark.parametrize('forged', ['v' * 5_000, ['GO'], {'GO': 1}], ids=['long text', 'a list', 'a map'])
def test_a_tie_groups_record_past_the_fifth_answers_only_a_known_verdict(tmp_path: Any, forged: Any):
    """Past the fifth of the newest second, a record's verdict is answered only when it is one of the gate's verdicts
    (a forged one, 5,000 characters, a list or a map, is answered as none, never an error), and it still holds the GO
    back."""
    w = _final_go(tmp_path)
    for runner in range(4, 9):
        _record_at(w, runner, 1, 'GO')
    _record_at(w, 1, 1, forged)
    timed(w.store, {RECORD_KEY: '2026-11-16T09:00:00Z'}, default='2026-11-16T10:00:00Z')
    try:
        first = w.session.tools.call('read_gate_record', {})
    except TypeError as crash:   # (pinned as an answer: a record's value never raises out of the read)
        first = crash
    assert not isinstance(first, Exception), repr(first)
    views = json.loads(first.text.split('\n', 1)[1].rsplit('\n', 1)[0])
    assert [view.get('verdict') for view in views[5:]] == [None], views[5:]
    go = _go_after_reads(w)
    assert (go.error, NONE_HELD in go.text) == (True, True), go.text


def test_a_cut_inside_the_trees_newest_second_refuses_by_name(tmp_path: Any):
    """The reads' cap counts every record at the commit: 198 newer records of other trees, then three of the tree in
    one second (two GOs and a NO-GO sorting last). The cap falls inside that second, so its tie cannot be judged: the
    read refuses by name, never the two GOs answered as the tree's newest."""
    w = _final_go(tmp_path)
    tied = [_record_at(w, 8, 1, 'GO'), _record_at(w, 7, 1, 'GO'), _record_at(w, 1, 1, 'NO-GO')]
    _newer_records(w, RECORD_READS - 2, tree_at='2026-11-16T09:00:00Z',
                   extra=dict.fromkeys(tied, '2026-11-16T10:30:00Z'))
    read = w.session.tools.call('read_gate_record', {})
    assert (read.error, 'end inside the newest second of the tree you judge' in read.text) == (True, True), (
        read.text[:300])
    assert gate_tools.RECORDS_TIED_PAST_READS in read.text


def test_a_record_written_after_the_read_holds_the_go_back(tmp_path: Any):
    """The records are read again at the GO: a newer NO-GO of the tree written since the read (or a GO key carried
    stale) holds no GO, and the GO waits for the record to be read again."""
    w = _final_go(tmp_path)
    assert not w.session.tools.call('read_gate_record', {}).error
    assert not read_findings(w).error
    newer = _record_at(w, 4, 1, 'NO-GO')
    timed(w.store, {RECORD_KEY: '2026-11-16T10:00:00Z', newer: '2026-11-16T10:05:00Z'})
    go = w.session.tools.call('write_gate_record', GO)
    assert (go.error, NOT_NEWEST in go.text) == (True, True), go.text
    assert getattr(w.session.context, 'gate_record_go', None) == ''


def test_the_gos_own_read_of_the_records_stops_at_the_trees_newest(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    """At the GO the records are read again only as far as the tree's newest second: with three older records of the
    tree, one record is fetched, not four."""
    w = _final_go(tmp_path)
    newest = _record_at(w, 3, 4, 'GO')
    older = [_record_at(w, 3, n, 'GO') for n in (1, 2, 3)]
    timed(w.store, {**{key: f'2026-11-16T09:0{n}:00Z' for n, key in enumerate(older)}, newest: '2026-11-16T10:00:00Z'})
    assert not w.session.tools.call('read_gate_record', {}).error
    assert not read_findings(w).error
    got, gets = w.store.get, []
    monkeypatch.setattr(w.store, 'get', lambda key, limit: (gets.append(key), got(key, limit))[1])
    go = w.session.tools.call('write_gate_record', GO)
    assert (go.error, [key for key in gets if key.endswith('/record.json')]) == (False, [newest]), go.text


# ── a read made again at the GO that fails or is refused ───────────────────────────────────────────────────────────

#: The final go's own gate record (``_final_go``'s agent): written only by a verdict that stands.
OWN_RECORD = f'{BASE}/final-go-9/{AT}/_gate/attempt-1/record.json'
#: A package folder listed whole for its shards (``<BASE>/<agent>/<AT>/<package>/``: the folders gate_tools
#: ``_packages`` finds, which ``_shards`` lists, a package's name never starting with ``_``).
PACKAGE_PREFIX = re.compile(rf'{re.escape(BASE)}/[^/]+/{re.escape(AT)}/[^_/][^/]*/')


def _get_down(failed: list[str]) -> Any:
    """The store's ``get``, failing for every key (each key it failed in ``failed``)."""
    def get(key: str, limit: int) -> bytes:
        del limit
        failed.append(key)
        raise ConnectionError('the store did not answer')
    return get


def _shards_listing_down(store_list: Any, failed: list[str]) -> Any:
    """``store_list`` (the store's ``list``), failing for a package folder's shards alone (each prefix it failed in
    ``failed``): never the run's folders, an agent's packages, nor the gate runners' records (``…/_gate/``)."""
    def listing(prefix: str, token: str | None = None, delimiter: str | None = None) -> dict[str, Any]:
        if delimiter is None and PACKAGE_PREFIX.fullmatch(prefix):
            failed.append(prefix)
            raise ConnectionError('the store did not answer')
        return store_list(prefix, token, delimiter)
    return listing


@pytest.mark.parametrize('read', ['the gate record', 'the findings'])
def test_a_store_failing_in_a_read_again_at_the_go_refuses_that_go_alone(tmp_path: Any,
                                                                        monkeypatch: pytest.MonkeyPatch, read: str):
    """A store that fails when the GO reads the tree's records again, or lists the findings' shards again, refuses
    that GO by its read's name, writes no record and keeps nothing: once the store answers, the next GO stands."""
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [NIT])   # (a shard to list again; a nit holds no GO back)
    assert not read_findings(w).error
    assert not w.session.tools.call('read_gate_record', {}).error
    failed_at: list[str] = []
    before = dict(w.store.objects)
    with monkeypatch.context() as patched:
        if read == 'the gate record':
            patched.setattr(w.store, 'get', _get_down(failed_at))
        else:
            patched.setattr(w.store, 'list', _shards_listing_down(w.store.list, failed_at))
        failed = w.session.tools.call('write_gate_record', GO)
    assert (failed.error, f'a GO rests on {read} read again, and the read failed (ConnectionError)' in failed.text) == (
        True, True), failed.text
    assert failed_at == ([RECORD_KEY] if read == 'the gate record' else [f'{BASE}/hunter-1/{AT}/src/'])
    assert (w.session.context.gate_read_refused, w.store.objects == before) == ('', True)
    again = w.session.tools.call('write_gate_record', GO)
    assert not again.error, again.text


@pytest.mark.parametrize('read', ['the gate record', 'the findings'])
def test_a_cap_refusal_in_a_read_again_at_the_go_is_kept_as_a_no_go(tmp_path: Any, read: str):
    """Past a cap when the GO reads the tree's records again (``RECORDS_PAST_CAP``) or lists the findings' shards
    again (``SHARDS_PAST_CAP``): the GO is refused, asking for a NO-GO quoting the refusal, and nothing is written; the
    refusal is kept, so a GO stays refused once the keys past the cap are gone; the NO-GO is written."""
    w = _final_go(tmp_path)
    assert not read_findings(w).error
    assert not w.session.tools.call('read_gate_record', {}).error
    before = set(w.store.objects)
    (_past_the_records_cap if read == 'the gate record' else _past_the_shards_cap)(w)
    planted = set(w.store.objects) - before
    refusal = gate_tools.RECORDS_PAST_CAP if read == 'the gate record' else gate_tools.SHARDS_PAST_CAP
    go = w.session.tools.call('write_gate_record', GO)
    assert (go.error, 'one was refused' in go.text, refusal in go.text) == (True, True, True), go.text
    assert ('Write NO-GO quoting that refusal' in go.text, set(w.store.objects) - before == planted) == (
        True, True), go.text
    for key in planted:
        del w.store.objects[key]
    kept = w.session.tools.call('write_gate_record', GO)
    assert (kept.error, refusal in kept.text, set(w.store.objects) == before) == (True, True, True), kept.text
    assert not w.session.tools.call('write_gate_record', NO_GO).error
    assert json.loads(w.store.objects[OWN_RECORD])['verdict'] == 'NO-GO'


def test_a_carried_newest_read_with_no_go_clears_an_older_go(tmp_path: Any):
    """A tool server's state (or a checkpoint) whose newest record read found no GO clears the GO an older read left:
    a NO-GO read later never leaves the older GO standing."""
    w = _final_go(tmp_path)
    assert not w.session.tools.call('read_gate_record', {}).error
    assert getattr(w.session.context, 'gate_record_go', None) == RECORD_KEY
    gate_tools.take_reads(w.session.context, {'record': ''})
    assert w.session.context.gate_record_go == ''


@pytest.mark.parametrize('carried', [
    RECORD_KEY.replace(RUN_ID, 'Z' * len(RUN_ID)), RECORD_KEY.replace(HARNESS_COMMIT, 'b' * 40),
    RECORD_KEY.replace('/_gate/', '/_plan/'), 7])
def test_a_carried_record_key_of_another_run_commit_or_shape_is_dropped(tmp_path: Any, carried: Any):
    w = _final_go(tmp_path)
    assert not w.session.tools.call('read_gate_record', {}).error
    gate_tools.take_reads(w.session.context, {'record': carried})
    assert getattr(w.session.context, 'gate_record_go', None) == ''


def test_the_record_key_alone_is_handed_to_a_continuations_tool_server(tmp_path: Any):
    from engineering.runtime.harness import main as harness_main
    w = _final_go(tmp_path)
    assert not w.session.tools.call('read_gate_record', {}).error
    handed = json.loads(harness_main._tool_environment({}, w.session.context).get('VOC_GATE_READS', '{}'))
    assert handed.get('record') == RECORD_KEY


def test_a_refused_read_is_kept_by_the_tasks_continuation(tmp_path: Any):
    """The refusal is in the checkpoint, so a continuation (a new session from it) cannot GO without it."""
    w = _final_go(tmp_path)
    _past_the_shards_cap(w)
    assert read_findings(w).error
    key = w.session.checkpoint(turn=3, clean=True)
    state = json.loads(w.store.objects[key])
    again = _final_go(tmp_path / 'again')
    _put(again, 'hunter-1', [FINDING])
    _restore(again.session, again.store, key.rsplit('/', 1)[1], state)
    assert not read_findings(again).error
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
        assert read_findings(w).error
    assert 'read them with read_findings first' in _go(w).text
    def answered(page: Any) -> Any:
        try:
            return w.session.tools.call('read_findings', {'page': page}).error
        except Exception as crashed:   # noqa: BLE001 - (a crash is no answer: the assertion below names it)
            return type(crashed).__name__

    assert [answered(page) for page in (0, 2, 'one')] == [True, True, True]
    missing = w.session.tools.call('read_gate_record', {'key': f'{BASE}/gate-runner-3/{AT}/_gate/attempt-2/record.json'})
    assert (missing.error, 'no gate record could be read at that key' in missing.text) == (True, True), missing.text
    assert not read_findings(w).error
    go = _go(w)
    assert not go.error, go.text


# ── the findings read, every page, before a GO ─────────────────────────────────────────────────────────────────────

def test_a_go_before_the_findings_are_read_is_refused(tmp_path: Any):
    w = _final_go(tmp_path)
    go = _go(w)
    assert (go.error, 'read them with read_findings first' in go.text) == (True, True), go.text
    assert not read_findings(w).error   # (no finding at all: one page, read)
    assert not _go(w).error


def test_a_go_while_a_findings_page_is_unread_is_refused_naming_it(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)   # (one finding a page)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING, {**FINDING, 'title': 'second'}])
    first = read_findings(w)
    assert (first.error, f'{HEAD} page 1 of 2;' in first.text,
            '(read_findings with page 2 for the next)' in first.text) == (False, True, True), first.text
    go = _go(w)
    assert (go.error, 'pages 2 of 2 are unread' in go.text) == (True, True), go.text
    second = read_findings(w, 2)
    assert ([row['title'] for row in rows(second)], second.text.endswith('(the last page)')) == (['second'], True)
    assert not _go(w).error


def test_the_pages_read_are_kept_by_the_tasks_continuation(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    """A final go that read page 1 of 2, then started again from its checkpoint, reads page 2 alone and writes its GO
    (its pages read and their digest are in the checkpoint; the GO lists the shards again)."""
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING, {**FINDING, 'title': 'second'}])
    timed(w.store, {})   # (each key's time its own, as S3's: the fake's own moves with the keys around it)
    assert not read_findings(w).error
    key = w.session.checkpoint(turn=3, clean=True)
    again = _final_go(tmp_path / 'again')
    again.store.objects.update(w.store.objects)
    timed(again.store, {})
    _restore(again.session, again.store, key.rsplit('/', 1)[1], json.loads(w.store.objects[key]))
    assert not read_findings(again, 2).error
    go = _go(again)
    assert not go.error, go.text


def test_findings_changed_between_pages_are_read_again_from_their_new_pages(tmp_path: Any,
                                                                          monkeypatch: pytest.MonkeyPatch):
    """A shard written between two pages moves the findings: the pages read before are cleared, the answer says so,
    and the GO waits until every page of the new numbering is read."""
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [{**FINDING, 'title': 'b'}, {**FINDING, 'title': 'c'}])
    assert not read_findings(w).error
    _put(w, 'commit-reviewer-2', [{**FINDING, 'title': 'a'}])   # (sorted first: every finding moves a page on)
    second = read_findings(w, 2)
    assert (second.error, 'changed since you last read them' in second.text) == (False, True), second.text
    assert [row['title'] for row in rows(second)] == ['b']
    go = _go(w)
    assert (go.error, 'pages 1, 3 of 3 are unread' in go.text) == (True, True), go.text
    assert [read_findings(w, page).error for page in (1, 3)] == [False, False]
    assert not _go(w).error


def test_a_shard_written_after_the_last_page_holds_the_go_back(tmp_path: Any):
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING])
    assert not read_findings(w).error
    _put(w, 'commit-reviewer-2', [{**FINDING, 'title': 'late'}])
    go = _go(w)
    assert (go.error, 'they changed since' in go.text) == (True, True), go.text
    assert not read_findings(w).error
    assert not _go(w).error


def test_the_shards_are_read_once_for_a_digest_and_listed_at_each_page(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING, {**FINDING, 'title': 'second'}])
    got, gets = w.store.get, []
    monkeypatch.setattr(w.store, 'get', lambda key, limit: (gets.append(key), got(key, limit))[1])
    assert [read_findings(w, page).error for page in (1, 2, 1)] == [False, False, False]
    assert len(gets) == 1


# ── the should-fix ones and nits counted; the pages a session reads ────────────────────────────────────────────────

def test_should_fix_findings_and_nits_are_counted_never_shown_and_never_fill_a_page(tmp_path: Any):
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [NIT] * 150 + [SHOULD] * 50)
    _put(w, 'commit-reviewer-2', [FINDING, *[NIT] * 199])
    read = read_findings(w)
    assert (read.error, f'{HEAD} page 1 of 1; besides, 50 should_fix, 349 nit finding(s)' in read.text) == (
        False, True), read.text
    assert [row['severity'] for row in rows(read)] == ['blocking']


def test_findings_past_their_pages_cap_refuse_by_name(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)   # (one finding a page)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING] * PAGES_CAP)
    _put(w, 'commit-reviewer-2', [FINDING])
    read = read_findings(w)
    assert (read.error, 'more than a session reads' in read.text) == (True, True), read.text
    assert gate_tools.FINDINGS_PAST_CAP in read.text


def test_findings_at_their_pages_cap_exactly_are_read_and_reach_a_go(tmp_path: Any, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(gate_tools, 'FINDINGS_PAGE_CHARS', 1, raising=False)
    w = _final_go(tmp_path)
    _put(w, 'hunter-1', [FINDING] * (PAGES_CAP - 1))
    _put(w, 'commit-reviewer-2', [FINDING])
    first = read_findings(w)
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
    first = read_findings(w)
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
    """The final go's skill (version 9; 10 since 8.00.00, naming read_file's pages): the gate record read with no key
    before a GO; every page of
    ``read_findings``, read last; a refusal past a cap is a NO-GO quoting it, never "no finding"; an error it gave
    for a wrong argument or a failed store is asked again."""
    from engineering.skills.templates import bundled
    template = bundled().skill('final-go')
    assert template is not None
    text = json.dumps(template.record)
    assert ('a GO is refused before you read it' in text, 'every page of `read_findings`' in text,
            'refuses, for any reason it gives past a cap' in text, 'refused read is never \\"no' in text,
            'is answered as an error: ask again' in text, template.version) == (True, True, True, True, True, 10)

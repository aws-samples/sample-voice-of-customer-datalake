"""(7.610.00, voc-lead's 12-16 19:33) The final go's readers (runtime/harness/gate_tools.py ``read_gate_record``,
``read_findings``) list their own agents' prefixes to the last page, as the plan tools do: a gate record or a finding
past the run's first 1,000 keys is read; past a cap the reader refuses by name, never an older record, nor a part of
the findings read as the whole."""
from __future__ import annotations

import json
import re
from types import SimpleNamespace
from typing import Any

from engineering.runtime.harness import coordinator, gate_tools, role_tools
from engineering.runtime.test.harness_fakes import HARNESS_COMMIT, RUN_ID, paged, timed, world
from engineering.runtime.test.test_engineering_issue_gate_tools import TREE, _block

BASE = f'ws/default/runs/{RUN_ID}'
AT = f'commits/{HARNESS_COMMIT}'
RECORD = {'schema': 'voc-gate-record/1', 'verdict': 'GO', 'tree_hash': TREE, 'packs': ['python'], 'rounds': [],
          'stop_reason': '', 'tool_versions': {}}
FINDING = {'schema': 'voc-finding/1', 'file': 'calc.py', 'line': 3, 'severity': 'blocking', 'rule': 'r',
           'title': 'floors', 'evidence': 'uses //'}


def _final_go(tmp_path: Any) -> Any:
    """A final go's session on the tree it judges (each test pages its store itself, ``paged``)."""
    w = world(tmp_path, role='final-go')
    w.session.context.gate_tree = TREE
    return w


def _record(w: Any, agent: str, attempt: int, verdict: str) -> str:
    key = f'{BASE}/{agent}/{AT}/_gate/attempt-{attempt}/record.json'
    w.store.objects[key] = json.dumps({**RECORD, 'verdict': verdict}).encode()
    return key


def _filler(w: Any, prefix: str, count: int) -> None:
    """``count`` keys under ``prefix`` that are no record and no shard (logs)."""
    for n in range(count):
        w.store.objects[f'{prefix}zz-log-{n:05d}.txt'] = b'{}'


def _shard(w: Any, agent: str, package: str, rows: list[dict[str, Any]], name: str = 'review') -> None:
    w.store.objects[f'{BASE}/{agent}/{AT}/{package}/attempt-1/{name}.jsonl'] = ''.join(
        json.dumps(row) + '\n' for row in rows).encode()


def _findings(w: Any) -> Any:
    return w.session.tools.call('read_findings', {})


# ── the gate records ───────────────────────────────────────────────────────────────────────────────────────────────

def test_a_newer_gate_record_past_the_runs_first_thousand_keys_is_read_first_never_the_older_alone(tmp_path: Any):
    """A gate runner's own records' listing is read every page to the end: with 1,200 logs of its first attempt
    between its older record and its newer one, the newer is on the second page of that listing, and it is read,
    first (newest first), never the older alone as if it were the newest."""
    w = _final_go(tmp_path)
    older = _record(w, 'gate-runner-3', 1, 'NO-GO')
    _filler(w, f'{BASE}/gate-runner-3/{AT}/_gate/attempt-1/', 1_200)
    newer = _record(w, 'gate-runner-3', 2, 'GO')
    paged(w.store)
    timed(w.store, {older: '2026-11-16T10:00:00Z', newer: '2026-11-16T10:05:00Z'})
    read = w.session.tools.call('read_gate_record', {})
    assert not read.error, read.text
    assert [view['verdict'] for view in json.loads(_block(read.text))] == ['GO', 'NO-GO']


def test_gate_record_keys_past_the_cap_refuse_by_name_never_an_older_record(tmp_path: Any):
    w = _final_go(tmp_path)
    _record(w, 'gate-runner-3', 1, 'NO-GO')
    _filler(w, f'{BASE}/gate-runner-3/{AT}/_gate/attempt-1/', 10_000)
    paged(w.store)
    read = w.session.tools.call('read_gate_record', {})
    assert (read.error, 'so the newest record cannot be told' in read.text, 'NO-GO' in read.text) == (
        True, True, False)
    assert gate_tools.RECORDS_PAST_CAP in read.text


def test_gate_record_keys_at_the_cap_exactly_are_read(tmp_path: Any):
    w = _final_go(tmp_path)
    _record(w, 'gate-runner-3', 1, 'GO')
    _filler(w, f'{BASE}/gate-runner-3/{AT}/_gate/attempt-1/', gate_tools.MAX_GATE_KEYS - 1)
    paged(w.store)
    read = w.session.tools.call('read_gate_record', {})
    assert (read.error, '"GO"' in read.text) == (False, True), read.text


def test_only_the_gate_runners_records_are_listed_another_agents_keys_never_count(tmp_path: Any):
    """Only each gate runner's ``commits/<sha>/_gate/`` is listed (the gate runners found by the run's folders): a
    fixer's thousands of keys never stop the read, and its folder is never listed."""
    w = _final_go(tmp_path)
    _record(w, 'gate-runner-3', 1, 'GO')
    _filler(w, f'{BASE}/fixer-2/', 10_001)
    paged(w.store)
    read = w.session.tools.call('read_gate_record', {})
    assert (read.error, '"GO"' in read.text) == (False, True)
    assert [prefix for prefix in w.store.prefixes if '/fixer-2/' in prefix] == []


# ── the findings ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_finding_on_the_second_page_of_its_package_is_read(tmp_path: Any):
    """A reviewer's shards are listed per package folder to the last page: with 1,200 logs of the package sorted
    before it, a hunter's shard on the second page of its package's listing is read."""
    w = _final_go(tmp_path)
    _filler(w, f'{BASE}/hunter-2/{AT}/src/attempt-1/', 1_200)
    _shard(w, 'hunter-2', 'src', [FINDING], name='zz-review')
    paged(w.store)
    read = _findings(w)
    assert (read.error, 'floors' in read.text) == (False, True), read.text
    assert [(row['by'], row['title']) for row in json.loads(_block(read.text))] == [('hunter-2', 'floors')]


def test_a_reviewers_checkpoints_are_never_listed_nor_counted(tmp_path: Any):
    """A hunter's checkpoints at the commit (``_checkpoints/``, past the keys' cap and sorted before its package)
    never stop the read and are never listed: its finding is read."""
    w = _final_go(tmp_path)
    _filler(w, f'{BASE}/hunter-2/{AT}/_checkpoints/attempt-1/', 10_001)
    _shard(w, 'hunter-2', 'src', [FINDING])
    paged(w.store)
    read = _findings(w)
    assert (read.error, 'floors' in read.text) == (False, True), read.text
    assert [prefix for prefix in w.store.prefixes if '/_checkpoints/' in prefix] == []


def test_review_keys_past_the_cap_refuse_by_name_never_a_part_of_the_findings(tmp_path: Any):
    w = _final_go(tmp_path)
    _shard(w, 'commit-reviewer-5', 'src', [FINDING])
    _filler(w, f'{BASE}/commit-reviewer-5/{AT}/src/attempt-1/', 10_000)
    paged(w.store)
    read = _findings(w)
    assert (read.error, 'floors' in read.text) == (True, False)
    assert gate_tools.REVIEWS_PAST_CAP in read.text


def test_review_keys_at_the_cap_exactly_are_read(tmp_path: Any):
    w = _final_go(tmp_path)
    _shard(w, 'commit-reviewer-5', 'src', [FINDING])
    _filler(w, f'{BASE}/commit-reviewer-5/{AT}/src/attempt-1/', gate_tools.MAX_REVIEW_KEYS - 1)
    paged(w.store)
    read = _findings(w)
    assert (read.error, 'floors' in read.text) == (False, True), read.text


def _packages(w: Any, agent: str, count: int, start: int = 0) -> None:
    for n in range(start, start + count):
        w.store.objects[f'{BASE}/{agent}/{AT}/pkg{n:04d}/attempt-1/x.txt'] = b''


def test_package_folders_past_their_cap_refuse_by_name_before_their_keys_are_listed(tmp_path: Any):
    """The package folders are capped together (``MAX_PACKAGES``), checked as they are gathered: one past it, in the
    first agent's folder, is refused before the next agent's folder or any package is listed."""
    w = _final_go(tmp_path)
    _packages(w, 'hunter-1', 201)
    _packages(w, 'hunter-2', 1, start=201)
    _shard(w, 'hunter-1', 'pkg0000', [FINDING])
    read = _findings(w)
    assert (read.error, 'floors' in read.text) == (True, False)
    assert gate_tools.PACKAGES_PAST_CAP in read.text
    assert [prefix for prefix in w.store.prefixes if '/pkg' in prefix or '/hunter-2/' in prefix] == []


def test_package_folders_at_their_cap_exactly_across_agents_are_read(tmp_path: Any):
    w = _final_go(tmp_path)
    _packages(w, 'hunter-1', gate_tools.MAX_PACKAGES - 1)
    _packages(w, 'hunter-2', 1, start=gate_tools.MAX_PACKAGES - 1)
    _shard(w, 'hunter-2', f'pkg{gate_tools.MAX_PACKAGES - 1:04d}', [FINDING])
    read = _findings(w)
    assert (read.error, 'floors' in read.text) == (False, True), read.text


def _shards(w: Any, count: int) -> None:
    """``count`` shards of one finding each, in two packages of a commit reviewer."""
    for n in range(count):
        _shard(w, 'commit-reviewer-5', f'pkg{n % 2}', [FINDING], name=f'review-{n:04d}')


def test_shards_past_their_cap_refuse_by_name_never_the_first_of_them_as_the_whole(tmp_path: Any):
    w = _final_go(tmp_path)
    _shards(w, gate_tools.MAX_SHARDS + 1)
    read = _findings(w)
    assert (read.error, 'findings shards' in read.text) == (True, True)
    assert gate_tools.SHARDS_PAST_CAP in read.text


def test_shards_at_their_cap_exactly_are_read(tmp_path: Any):
    w = _final_go(tmp_path)
    _shards(w, gate_tools.MAX_SHARDS)
    read = _findings(w)
    assert (read.error, len(json.loads(_block(read.text)))) == (False, gate_tools.MAX_SHARDS), read.text


def test_findings_past_their_cap_across_shards_refuse_by_name(tmp_path: Any):
    """A full shard's findings (role_tools ``MAX_LINES``, a shard's most) and one in another: refused by name."""
    w = _final_go(tmp_path)
    _shard(w, 'commit-reviewer-5', 'a', [FINDING] * role_tools.MAX_LINES)
    _shard(w, 'hunter-1', 'b', [FINDING])
    read = _findings(w)
    assert (read.error, 'findings at this commit' in read.text) == (True, True)
    assert gate_tools.FINDINGS_PAST_CAP in read.text


def test_findings_at_their_cap_exactly_are_read(tmp_path: Any):
    w = _final_go(tmp_path)
    _shard(w, 'commit-reviewer-5', 'a', [FINDING] * (gate_tools.MAX_FINDINGS - 1))
    _shard(w, 'hunter-1', 'b', [FINDING])
    read = _findings(w)
    assert (read.error, len(json.loads(_block(read.text)))) == (False, gate_tools.MAX_FINDINGS), read.text


def test_a_shard_past_its_bytes_refuses_by_name_never_its_first_lines_as_the_whole(tmp_path: Any):
    w = _final_go(tmp_path)
    _shard(w, 'commit-reviewer-5', 'src', [FINDING])
    w.store.objects[f'{BASE}/commit-reviewer-5/{AT}/src/attempt-1/review.jsonl'] += b' ' * gate_tools.MAX_SHARD_BYTES
    read = _findings(w)
    assert (read.error, 'floors' in read.text) == (True, False)
    assert gate_tools.SHARD_PAST_BYTES in read.text


def test_a_shard_of_its_bytes_exactly_is_read(tmp_path: Any):
    w = _final_go(tmp_path)
    _shard(w, 'commit-reviewer-5', 'src', [FINDING])
    key = f'{BASE}/commit-reviewer-5/{AT}/src/attempt-1/review.jsonl'
    w.store.objects[key] += b' ' * (gate_tools.MAX_SHARD_BYTES - len(w.store.objects[key]))
    read = _findings(w)
    assert (read.error, 'floors' in read.text) == (False, True), read.text


# ── the folders ────────────────────────────────────────────────────────────────────────────────────────────────────

def _endless(w: Any, under: str) -> list[Any]:
    """``w``'s delimited listings of ``under`` never end (a continuation token each time); the reads, recorded."""
    listed, reads = w.store.list, []

    def never_ends(prefix: str, token: Any = None, delimiter: Any = None) -> dict[str, Any]:
        if delimiter is None or prefix != under:
            return listed(prefix, token, delimiter)
        reads.append(token)
        return {**listed(prefix, None, delimiter), 'NextContinuationToken': f'{len(reads)}'}

    w.store.list = never_ends
    return reads


def test_the_run_folders_past_their_pages_refuse_both_readers_by_name(tmp_path: Any):
    """The run's agents' folders are paged as S3 pages them; past ``MAX_FOLDER_PAGES`` pages both readers refuse by
    the folders' own name, after exactly that many reads each."""
    w = _final_go(tmp_path)
    _record(w, 'gate-runner-3', 1, 'GO')
    _shard(w, 'commit-reviewer-5', 'src', [FINDING])
    reads = _endless(w, f'{BASE}/')
    record = w.session.tools.call('read_gate_record', {})
    findings = _findings(w)
    assert [(read.error, "pages of the run's agents' folders" in read.text) for read in (record, findings)] == [
        (True, True)] * 2
    past = gate_tools.FOLDERS_PAST_PAGES
    assert (past.format(what='gate records', where=gate_tools.AGENTS_FOLDERS) in record.text,
            past.format(what='findings', where=gate_tools.AGENTS_FOLDERS) in findings.text) == (True, True)
    assert len(reads) == 2 * coordinator.MAX_FOLDER_PAGES


def test_an_agents_package_folders_past_their_pages_refuse_the_findings_by_name(tmp_path: Any):
    w = _final_go(tmp_path)
    _shard(w, 'commit-reviewer-5', 'src', [FINDING])
    reads = _endless(w, f'{BASE}/commit-reviewer-5/{AT}/')
    read = _findings(w)
    assert (read.error, 'floors' in read.text) == (True, False)
    assert (gate_tools.FOLDERS_PAST_PAGES.format(what='findings', where=gate_tools.PACKAGES_FOLDERS) in read.text,
            len(reads)) == (True, coordinator.MAX_FOLDER_PAGES)


def test_a_folder_the_store_names_outside_the_listed_prefix_is_never_taken():
    """A store answering a folder outside the prefix it was asked for (S3 never does): not taken, even when its tail
    matches."""
    store = SimpleNamespace(list=lambda prefix, *_page: {'CommonPrefixes': [
        {'Prefix': f'{prefix}hunter-1/'}, {'Prefix': f'ws/default/runs/{"Z" * len(RUN_ID)}/hunter-2/'}]})
    found = coordinator.folders_under(SimpleNamespace(store=store), f'{BASE}/', re.compile(r'hunter-[0-9]/\Z'))
    assert found == [f'{BASE}/hunter-1/']


# ── the final go's rule ────────────────────────────────────────────────────────────────────────────────────────────

def test_the_final_gos_skill_writes_no_go_when_a_read_is_refused():
    """A refused ``read_gate_record`` or ``read_findings`` is a NO-GO quoting it (the final go's skill, version 7),
    never read as "no finding"."""
    from engineering.skills.templates import bundled
    template = bundled().skill('final-go')
    assert template is not None
    text = json.dumps(template.record)
    assert ('`read_gate_record` or `read_findings` refuses' in text, 'A refused read is never \\"no finding\\"' in text,
            template.version) == (True, True, 7)

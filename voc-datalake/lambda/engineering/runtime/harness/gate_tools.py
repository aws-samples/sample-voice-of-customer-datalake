"""The quality gate's tools in the harness (7.50.00): the deterministic gate and what the final go reads.

- ``run_gate`` (the gate runner): the packs (``VOC_GATES_DIR``, ``/opt/voc/gates`` in the images) detect the
  checkout's languages and plan their checks (``quality_gate/packs.plan``; 7.54.00: the python pack in a virtual
  environment of the gate's own, ``IMAGE_VENVS``), and ``quality_gate/checks.run_plan`` runs each one through the
  sandbox's runner (``SandboxRunner``: repository code as ``code``, the dependency step alone with the registries);
  the harness records each check as it ended (``AgentContext.checks``), the packs and (7.54.00) the gate's own stop
  when no check judged the code (``AgentContext.gate_stop``), which the gate record takes, so a GO or a STOPPED is the
  packs' and never a free-form command's or the model's word.
- ``read_gate_record`` (the final go): the gate runners' records of the run at the task's commit (one by its key, or
  the newest of the tree the final go judges, newest first: up to ``MAX_RECORDS`` of it, more when its newest second
  holds more (that second read whole), with any record that does not read among them), as data.
- ``read_findings`` (the final go): the run's ``voc-finding/1`` shards at the task's commit (the hunters', the commit
  reviewers', the PR reviewers'), as data, bounded.
- (7.610.00) Both find their agents by the run's folders and list those agents' own prefixes at the commit, every page
  to the end; past a cap they refuse by name (``ReadRefused``), never an older record, nor a part of the findings read
  as the whole. The blocking findings come a page at a time, the should-fix ones and nits counted. The task keeps a
  refusal, the gate runner's GO record read (its key) and the pages read with their digest (``reads_state``: in its
  checkpoints, and between the harness and kiro-cli's tool server). A final go's GO is refused (role_tools
  ``_go_read_all``) after a refusal; before its task read a gate runner's GO record (``go_record``), or the findings;
  while a page is unread; when the tree's records, read again with no key at the GO, have another newest than the
  record read (a NO-GO, STOPPED or unreadable one, one in the same second that is not a GO, one written since); or
  when the shards listed again are not the ones its pages came from.

The agent's role reads its run's keys and lists its run's prefix only (engineering-runtime.ts ``ReadCacheAndRun``,
``ListRun``), so nothing here reaches another run.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final, NamedTuple

from engineering.connectors.identity import current_ws
from engineering.quality_gate import checks, packs
from engineering.quality_gate.runner import CommandResult
from engineering.runtime.checkout import CHECKOUT_DIR
from engineering.runtime.checkpoints import run_prefix
from engineering.runtime.harness import deps_cache
from engineering.runtime.harness.coordinator import (
    MAX_FOLDER_PAGES,
    Built,
    Tool,
    folders_under,
    keys_under,
    offered,
    optional,
)
from engineering.runtime.harness.review_tools import PAGE_CHARS
from engineering.runtime.outputs import FINDING_SCHEMA, GATE_SCHEMA, GATE_VERDICTS, SEVERITIES

#: A refusal kept on the task (its sessions, its tool server and its checkpoints) at most.
MAX_REFUSAL: Final = 1_000


class ReadRefused(ValueError):
    """(7.610.00) A gate read refused past a cap: the tool answers it by name, and the task keeps it
    (``AgentContext.gate_read_refused``, carried by ``reads_state``), so a final go's GO after it is refused. A store
    that fails is no such refusal: nothing it served is marked read, so no GO rests on it either."""


#: The gate packs' place in every image (templates/orchestration/images/*/Dockerfile ``VOC_GATES_DIR``).
GATES_DIR_ENV: Final = 'VOC_GATES_DIR'
#: What a missing tool exits with (the shell's "command not found").
NOT_FOUND_EXIT: Final = 127
#: A check's output the model reads at most (its end, where compilers and test runners say what failed).
MAX_CHECK_OUTPUT: Final = 2_000
MAX_RECORDS: Final = 5
MAX_RECORD_BYTES: Final = 512 * 1024
#: (7.610.00) The gate records read, newest first and of every tree at the commit, to find the newest of the tree the
#: final go judges (each record names its tree inside it) and its newest second whole. An explicit cap on the store's
#: gets, sized to the shipped flows with room: a gate runner writes one record an attempt, a quality gate step at most
#: ``max_rounds`` 3 rounds (feature, bug-hunt-and-fix); attempts are not capped here. Past it the read refuses with
#: none of the tree found (``RECORDS_PAST_READS``), never "no record of the tree" when one may be among the rest, or
#: when the cap falls inside the tree's newest second (``RECORDS_TIED_PAST_READS``: the next unread may share it, so
#: its tie cannot be judged; reading on would lift the cap on gets), each to a person; past the newest second, those
#: found are answered (the newest of the tree among them, what a GO rests on).
MAX_RECORD_READS: Final = 200
#: (7.610.00) The shards read at a commit, each fetched alone, at most ``MAX_SHARD_BYTES``: every attempt of every
#: hunter's and reviewer's package counts. Sized to the largest run the flows allow: a run's ``max_tasks`` is at most
#: 100 (orchestration/calibrate.py ``MAX_TASKS``, the most a calibration proposes; the shipped flows ask 40), and a
#: task records at most 16 outputs (role_tools ``MAX_RESULT_KEYS``), so 1,600 shards a run's tasks record; every
#: attempt's shards count too (attempts are not capped here), and past 2,000 the read refuses (``SHARDS_PAST_CAP``):
#: the run goes to a person.
MAX_SHARDS: Final = 2_000
#: (7.610.00) The findings a GO judges, shown in full: the blocking ones (the final go's skill: "none blocking may be
#: open"; the board's ``review.no_blocking``). The should-fix ones and the nits never hold a GO back: they are counted
#: by severity, not shown, so a busy run's never stop its final go.
JUDGED: Final = ('blocking',)
#: The blocking findings' pages (``read_findings`` ``page``), about ``FINDINGS_PAGE_CHARS`` characters each as the
#: model reads them (``read_patch``'s page; JSON with its escapes, counted at 3 characters a token: about 13 000
#: tokens). A final go reads every one before a GO (role_tools ``_go_read_all``; the pages read are kept across its
#: continuations, ``reads_state``), and a session's input is at most 120 000 tokens (converse_loop
#: ``MAX_INPUT_TOKENS``, past which it starts again from its notes): ``MAX_FINDINGS_PAGES`` pages take under half of
#: it. That is about 160 blocking findings at their full size (a 500-character evidence, a 200-character title), or
#: about 380 short ones of 420 characters: for the shipped flows' largest run (40 tasks), about 4 full-size or 9
#: short blocking findings a task. The flows' caps allow more (200 a shard), which no session could read: past it
#: the read refuses (``FINDINGS_PAST_CAP``), to a person.
FINDINGS_PAGE_CHARS: Final = PAGE_CHARS
MAX_FINDINGS_PAGES: Final = 4
#: A shard as ``write_findings`` writes it is at most ``MAX_LINES`` lines of ``MAX_LINE_BYTES`` (about 1.6 MiB).
MAX_SHARD_BYTES: Final = 2 * 1024 * 1024
#: (7.610.00) The keys each reader lists, every page to the end: the gate runners' under their records at the
#: commit (each one's ``commits/<sha>/_gate/``), the hunters' and reviewers' under their findings (each one's
#: ``commits/<sha>/<package>/``, never its checkpoints), from at most ``MAX_PACKAGES`` package folders together. The
#: list calls: the run's folders' pages, then at most ``MAX_FOLDER_PAGES`` for each gate runner, hunter or reviewer
#: (the board numbers at most 999 agents a run), then each package's or gate runner's records to the keys' cap. Past
#: a cap, past ``MAX_SHARD_BYTES`` in a shard, or the run's or an agent's folders past their pages, the reader refuses
#: by name: never an older record, nor a part of the findings read as the whole, and no GO rests on it (the final go's
#: skill, and the harness: a GO after a refused read is refused, role_tools ``_go_read_all``).
MAX_GATE_KEYS: Final = 10_000
MAX_REVIEW_KEYS: Final = 10_000
#: Each shard is in one package folder, so the largest run's folders are at most its shards.
MAX_PACKAGES: Final = MAX_SHARDS
_NO_GO: Final = 'no GO can rest on this read'
RECORDS_PAST_CAP: Final = (f'the run\'s gate runners hold more than {MAX_GATE_KEYS} keys under their records at this '
                           f'commit, so the newest record cannot be told and none is read: {_NO_GO}.')
RECORDS_PAST_READS: Final = (f'none of the newest {MAX_RECORD_READS} gate records at this commit is a readable '
                             f'record of the tree you judge, and more are left, so its record cannot be found and none '
                             f'is read: {_NO_GO}.')
RECORDS_TIED_PAST_READS: Final = (f'the {MAX_RECORD_READS} gate records read at this commit end inside the newest '
                                  f'second of the tree you judge, so whether more of it share that second cannot be '
                                  f'told and none is read: {_NO_GO}.')
REVIEWS_PAST_CAP: Final = (f'the run\'s hunters and reviewers hold more than {MAX_REVIEW_KEYS} keys under their '
                           f'findings at this commit, so the findings cannot all be read and none is: {_NO_GO}.')
PACKAGES_PAST_CAP: Final = (f'the run\'s hunters and reviewers wrote findings in more than {MAX_PACKAGES} package '
                            f'folders at this commit, so the findings cannot all be read and none is: {_NO_GO}.')
SHARDS_PAST_CAP: Final = (f'the run holds more than {MAX_SHARDS} findings shards at this commit, so the findings '
                          f'cannot all be read and none is: {_NO_GO}.')
SHARD_PAST_BYTES: Final = (f'a findings shard at this commit is over {MAX_SHARD_BYTES // (1024 * 1024)} MiB, so the '
                           f'findings cannot all be read and none is: {_NO_GO}.')
FINDINGS_PAST_CAP: Final = (f'the run\'s blocking findings at this commit fill more than {MAX_FINDINGS_PAGES} pages, '
                            f'more than a session reads, so they cannot all be read and none is: {_NO_GO}.')
#: ``{what}``: the gate records or the findings; ``{where}``: the run's agents' folders or an agent's packages'.
FOLDERS_PAST_PAGES: Final = (f'the run holds more than {MAX_FOLDER_PAGES} pages of {{where}} folders, so its {{what}} '
                             f'cannot all be found and none is read: {_NO_GO}.')


#: The run workspace's keys in the engineering scope (connectors/identity.py WORKSPACE), escaped.
def _runs_prefix() -> str:
    """In the current engineering scope (engineering/connectors/identity.py ``current_ws``)."""
    return 'ws/' + re.escape(current_ws()) + '/runs/'


def _record_key() -> re.Pattern[str]:
    """In the current engineering scope (engineering/connectors/identity.py ``current_ws``)."""
    return re.compile(_runs_prefix() + r'(?P<run>[A-Za-z0-9_-]{1,64})/gate-runner-[0-9]{1,3}/commits/'
                      r'(?P<commit>[0-9a-f]{40}|[0-9a-f]{64})/_gate/attempt-[1-9][0-9]{0,3}/record\.json\Z')


def _shard_key() -> re.Pattern[str]:
    """In the current engineering scope (engineering/connectors/identity.py ``current_ws``)."""
    return re.compile(_runs_prefix() + r'(?P<run>[A-Za-z0-9_-]{1,64})/(?P<agent>(?:hunter|commit-reviewer|'
                      r'pr-reviewer)-[0-9]{1,3})/commits/(?P<commit>[0-9a-f]{40}|[0-9a-f]{64})/[^_/][^/]*/'
                      r'attempt-[1-9][0-9]{0,3}/[A-Za-z0-9][A-Za-z0-9_.-]{0,121}\.jsonl\Z')


#: A gate runner's folder in its run, and a hunter's or a reviewer's, as the run's delimited listing names them
#: (``<run>/<agent>/``); a package's folder at a commit (``commits/<sha>/<package>/``: never ``_checkpoints/``).
_GATE_RUNNER: Final = re.compile(r'gate-runner-[0-9]{1,3}/\Z')
_REVIEWER: Final = re.compile(r'(?:hunter|commit-reviewer|pr-reviewer)-[0-9]{1,3}/\Z')
_PACKAGE: Final = re.compile(r'[^_/][^/]*/\Z')


#: Where every image puts the gate packs (templates/orchestration/images/*/Dockerfile).
IMAGE_GATES: Final = Path('/opt/voc/gates')
#: Where the gate's virtual environments go in the images (7.54.00, the python pack's ``{venv}``): under the home of
#: the `code` user (unit_runner.CODE_HOME), which repository code writes, outside the checkout, whose tree the gate
#: hashes; never the image's site-packages, which it cannot write (the first live run's Errno 13).
IMAGE_VENVS: Final = '/home/code/.voc-gate/venvs'


def gates_dir(configured: str) -> Path:
    """The packs' directory: the session's (``VOC_GATES_DIR``), else the image's (``IMAGE_GATES``), else the
    repository's own (a local run: ``packs.default_packs_dir``)."""
    if configured:
        return Path(configured)
    return IMAGE_GATES if IMAGE_GATES.is_dir() else packs.default_packs_dir()


def gate_venvs(configured: str) -> str:
    """The gate's virtual environments' directory: the session's, else the image's (``IMAGE_VENVS``), else none (a
    local run, on an interpreter that has its tools: ``{python}`` is that one)."""
    if configured:
        return configured
    return IMAGE_VENVS if IMAGE_GATES.is_dir() else ''


class SandboxRunner:
    """``quality_gate.runner.CommandRunner`` on the session's runner (``tools.Runs``): each command as repository
    code (the ``code`` user), from its root in the checkout, with the registries only for the dependency step
    (``network``); ``env`` is never passed (the runner gives repository code its own clean environment)."""

    def __init__(self, runner: Any, on_wait: Callable[[], None] | None = None) -> None:
        self._runner = runner
        self._on_wait = on_wait

    def run(self, argv: Sequence[str], *, cwd: str = '', timeout_s: float, env: Mapping[str, str] | None = None,
            network: bool = False, expect: str = '') -> CommandResult:
        del env, expect   # (the runner's own environment; the judge reads the kept output for ``expect``)
        place = f'{CHECKOUT_DIR}/{cwd}' if cwd else CHECKOUT_DIR
        answer = self._runner.run(['/usr/bin/env', '-C', place, *argv], timeout_seconds=max(1, int(timeout_s)),
                                  repository_code=True, network=network, in_checkout=False, on_wait=self._on_wait)
        code = answer.get('exit_code')
        output = '\n'.join(part for part in (str(answer.get('stdout_tail', '')), str(answer.get('stderr_tail', '')))
                           if part)
        return CommandResult(exit_code=code if isinstance(code, int) else None, output=output,
                             duration_s=float(answer.get('duration_seconds', 0) or 0),
                             timed_out=bool(answer.get('timed_out')), missing=code == NOT_FOUND_EXIT)


def run_gate(context: Built) -> dict[str, Any]:
    """The deterministic gate on the checkout (the tree the harness applied the task's patch to and hashed): every
    planned check, recorded on the session as it ended; the packs, the plan's outcome and, when no check judged the
    code (7.54.00), the gate's stop. The Python pack installs into a virtual environment of the gate's own
    (``IMAGE_VENVS``, writable by repository code and outside the checkout), and its later steps run that environment's
    interpreter."""
    loaded = packs.load_packs(gates_dir(context.gates_dir))
    root = Path(context.workspace.root)
    # (8.00.00: a lock file's dependency cache entry in the session's mount, from which its setup step installs offline)
    repo = packs.RepoView.from_dir(root, deps_entry=deps_cache.entry_reader(root))
    plan = packs.plan(packs.detect(loaded, repo), repo, venvs=gate_venvs(context.gate_venvs))
    ran = checks.run_plan(plan, SandboxRunner(context.runner, lambda: context.progress('the gate is still running')))
    context.checks = [{'name': f'{result.key}: {result.name}'[:200], 'status': 'pass' if not result.blocking
                       else 'fail'} for result in ran.results][:100]
    context.gate_packs = tuple(plan.packs)
    context.gate_ran = bool(plan.checks)
    context.gate_tool_versions = dict(ran.tool_versions)
    context.gate_stop = stop = checks.stop_reason(plan, ran)
    context.progress(f'ran the gate: {len(ran.results)} checks, {len(ran.failures)} failed'
                     + (f'; it stopped ({stop})' if stop else ''))
    return {'packs': list(plan.packs), 'passed': ran.passed and bool(plan.checks),
            # (7.54.00: the gate's own stop, when no check judged the code: the record is STOPPED with it, never NO-GO)
            'stopped': ({'stop_reason': stop, 'means': packs.STOPS[stop]} if stop else None),
            'own_gate': plan.own_gate, 'tool_versions': dict(ran.tool_versions),
            'skipped': [{'check': key, 'why': why} for key, why in plan.skipped][:50],
            'checks': [{**result.summary(), 'output': result.output[-MAX_CHECK_OUTPUT:]} for result in ran.results]}


def _record_view(key: str, raw: bytes) -> dict[str, Any]:
    try:
        record = json.loads(raw)
    except ValueError:
        return {'key': key, 'unreadable': True}
    if not isinstance(record, dict) or record.get('schema') != GATE_SCHEMA:
        return {'key': key, 'unreadable': True}
    return {'key': key, **{name: record.get(name) for name in ('verdict', 'stop_reason', 'tree_hash', 'packs',
                                                                'rounds', 'tool_versions')}}


class GateRecords(NamedTuple):
    """The records ``read_gate_record`` answers, and whether it stopped at ``MAX_RECORD_READS`` with more left unread
    (none of them newer than the last answered: S3's times are to the second, so one may share its second)."""

    views: list[dict[str, Any]]
    cut: bool = False


def read_gate_record(context: Built, arguments: Mapping[str, Any], *, newest_only: bool = False) -> GateRecords:
    """One gate record by ``key`` (a gate runner's of this run at the task's commit), else the newest of the tree the
    final go judges: up to ``MAX_RECORDS`` of it, more when its newest second holds more (that second read whole; the
    ``newest_only`` read, that second alone), with any record that does not read among them (it names no tree, so it
    may be the tree's). Read newest first, each record's tree its own, so newer records of other trees never hide the
    tree's. Newest first is by the listing's time (S3's, to the second: which of two records in one second is newer
    cannot be told, so ``go_record`` holds no GO when they disagree; each view says its ``listed_at``); the tree's
    records in its newest second past the first ``MAX_RECORDS`` are answered only by their key, verdict (one of
    ``GATE_VERDICTS``, else none), time and whether they read. ``newest_only`` (the GO's own read again, role_tools
    ``_go_read_all``) stops once a record older than the first answered is reached. ``ReadRefused`` by name: past
    ``MAX_GATE_KEYS`` keys under the gate runners' records (``RECORDS_PAST_CAP``); past ``MAX_RECORD_READS`` read with
    none of the tree found that reads (``RECORDS_PAST_READS``), or with the tree's newest second not yet read whole
    (``RECORDS_TIED_PAST_READS``); never an older record read as the newest."""
    key = optional(arguments, 'key', 512)
    if key:
        match = _record_key().fullmatch(key)
        if match is None or match.group('run') != context.run_id or match.group('commit') != context.commit:
            raise ValueError("key is a gate runner's record of this run at its commit (…/_gate/attempt-<n>/record.json)")
        try:   # (a key of the right shape for no record is the model's to give again: an argument, never kept)
            return GateRecords([_record_view(key, context.store.get(key, MAX_RECORD_BYTES))])
        except Exception as missing:   # (missing, or denied: the store's own error, said by its name)
            raise ValueError(f'no gate record could be read at that key ({type(missing).__name__})') from missing
    runners = _folders(context, run_prefix(context.run_id), _GATE_RUNNER, 'gate records', AGENTS_FOLDERS)
    listed = _keys(context, [f'{runner}commits/{context.commit}/_gate/' for runner in runners], MAX_GATE_KEYS,
                   RECORDS_PAST_CAP)
    # (the commit's check stays as a guard: only prefixes at the task's commit are listed)
    ordered = sorted((at, found) for found, at in listed
                     if (match := _record_key().fullmatch(found)) and match['commit'] == context.commit)
    views: list[dict[str, Any]] = []
    for reads, (at, found) in enumerate(reversed(ordered)):
        # (the newest second read whole, past MAX_RECORDS when more of the tree share it: go_record's tie rule sees
        # every record of it)
        past_newest = bool(views) and at != views[0]['listed_at']
        if past_newest and (len(views) >= MAX_RECORDS or newest_only):
            break
        if reads == MAX_RECORD_READS:   # (more records unread, none newer than those read)
            if not any(not view.get('unreadable') for view in views):
                raise ReadRefused(RECORDS_PAST_READS)
            if not past_newest:   # (the next unread is in the tree's newest second: its tie cannot be judged)
                raise ReadRefused(RECORDS_TIED_PAST_READS)
            return GateRecords(views, cut=True)
        view = {**_record_view(found, context.store.get(found, MAX_RECORD_BYTES)), 'listed_at': at}
        # (an unreadable record says no tree: kept, so a newer one that may be the tree's holds the GO back)
        if not context.gate_tree or view.get('unreadable') or view.get('tree_hash') == context.gate_tree:
            # (past MAX_RECORDS, the newest second's tie group is kept by what the tie rule reads: its key, a known
            # verdict, its time and whether it reads, never the whole record)
            views.append(view if len(views) < MAX_RECORDS else {
                **{name: view[name] for name in ('key', 'unreadable', 'listed_at') if name in view},
                'verdict': _known_verdict(view.get('verdict'))})
    return GateRecords(views)


def _known_verdict(verdict: object) -> str | None:
    """The verdict when it is one of ``GATE_VERDICTS``, else none (a list or a map included, never an error)."""
    return verdict if isinstance(verdict, str) and verdict in GATE_VERDICTS else None


def _finding(line: str) -> dict[str, Any] | None:
    try:
        row = json.loads(line)
    except ValueError:
        return None
    if not isinstance(row, dict) or row.get('schema') != FINDING_SCHEMA or row.get('severity') not in SEVERITIES:
        return None
    return {name: row.get(name) for name in ('file', 'line', 'severity', 'rule', 'title', 'evidence')}


#: Which folders a ``FOLDERS_PAST_PAGES`` names: the run's agents', or one agent's packages' at the commit.
AGENTS_FOLDERS: Final = "the run's agents'"
PACKAGES_FOLDERS: Final = "an agent's packages'"


def _folders(context: Built, prefix: str, name: re.Pattern[str], what: str, where: str) -> list[str]:
    """``coordinator.folders_under``, refused by name (``FOLDERS_PAST_PAGES``) past its pages."""
    found = folders_under(context, prefix, name)
    if found is None:
        raise ReadRefused(FOLDERS_PAST_PAGES.format(what=what, where=where))
    return found


def _keys(context: Built, prefixes: Sequence[str], cap: int, refusal: str) -> list[tuple[str, str]]:
    """``coordinator.keys_under``, refused by name (``refusal``) past ``cap``."""
    found = keys_under(context, prefixes, cap)
    if found is None:
        raise ReadRefused(refusal)
    return found


def _packages(context: Built) -> list[str]:
    """The hunters' and reviewers' package folders at the task's commit (``<agent>/commits/<sha>/<package>/``),
    ``PACKAGES_PAST_CAP`` as soon as they are more than ``MAX_PACKAGES`` together."""
    at = f'commits/{context.commit}/'
    packages: list[str] = []
    for agent in _folders(context, run_prefix(context.run_id), _REVIEWER, 'findings', AGENTS_FOLDERS):
        packages += _folders(context, f'{agent}{at}', _PACKAGE, 'findings', PACKAGES_FOLDERS)
        if len(packages) > MAX_PACKAGES:
            raise ReadRefused(PACKAGES_PAST_CAP)
    return packages


class Findings(NamedTuple):
    """The judged findings (``JUDGED``) of the shards with ``digest`` (their keys and times; every shard is written
    once, so the same digest is the same findings), in their pages, and the others counted by severity."""

    digest: str
    pages: tuple[tuple[dict[str, Any], ...], ...]
    counted: dict[str, int]


def read_findings(context: Built) -> Findings:
    """The run's valid findings at the task's commit: the blocking ones in pages of about ``FINDINGS_PAGE_CHARS``
    characters as the model reads them (by the agent that wrote them, in the shards' key order; one finding a page at
    least, one empty page for none), the others counted by severity. The shards are listed at each call and read
    only when their digest is not the session's last (``AgentContext.findings``). ``ReadRefused`` by name past
    ``MAX_PACKAGES`` package folders, ``MAX_REVIEW_KEYS`` keys, ``MAX_SHARDS`` shards, ``MAX_SHARD_BYTES`` in a shard or
    ``MAX_FINDINGS_PAGES`` pages, never a part of them as all."""
    listed = _shards(context)
    digest = _digest(listed)
    if isinstance(context.findings, Findings) and context.findings.digest == digest:
        return context.findings
    pages: list[list[dict[str, Any]]] = [[]]
    counted = {severity: 0 for severity in SEVERITIES if severity not in JUDGED}
    filled = 0
    for shard, _at in listed:
        agent = shard.split('/')[4]
        raw = context.store.get(shard, MAX_SHARD_BYTES)   # (at most one byte past the limit: over it, refused)
        if len(raw) > MAX_SHARD_BYTES:
            raise ReadRefused(SHARD_PAST_BYTES)
        for line in raw.decode('utf-8', 'replace').splitlines():
            if (row := _finding(line)) is None:
                continue
            if row['severity'] not in JUDGED:
                counted[row['severity']] += 1
                continue
            row = {'by': agent, **row}
            size = len(json.dumps(row, sort_keys=True)) + 2   # (as the page's list holds it, its ", " with it)
            if pages[-1] and filled + size > FINDINGS_PAGE_CHARS:
                if len(pages) == MAX_FINDINGS_PAGES:
                    raise ReadRefused(FINDINGS_PAST_CAP)
                pages.append([])
                filled = 0
            pages[-1].append(row)
            filled += size
    context.findings = Findings(digest, tuple(tuple(found) for found in pages), counted)
    return context.findings


def _shards(context: Built) -> list[tuple[str, str]]:
    """The findings shards at the task's commit with their times, in key order; ``ReadRefused`` past the caps."""
    # (the commit's check stays as a guard: only prefixes at the task's commit are listed)
    listed = sorted((found, at) for found, at in _keys(context, _packages(context), MAX_REVIEW_KEYS, REVIEWS_PAST_CAP)
                    if (match := _shard_key().fullmatch(found)) and match.group('commit') == context.commit)
    if len(listed) > MAX_SHARDS:
        raise ReadRefused(SHARDS_PAST_CAP)
    return listed


def _digest(listed: list[tuple[str, str]]) -> str:
    """The shards' digest: their keys and times (each shard written once, ``IfNoneMatch``)."""
    return hashlib.sha256(json.dumps(listed).encode()).hexdigest()


def listed_digest(context: Built) -> str:
    """The digest of the findings shards at the task's commit as they are listed now (no shard read), to hold a GO to
    the shards its pages came from (``AgentContext.findings_digest``); ``ReadRefused`` past the caps."""
    return _digest(_shards(context))


def _is_digest(value: object) -> bool:
    """A sha256 hex digest, as ``_digest`` writes one."""
    return isinstance(value, str) and len(value) == 64 and all(char in '0123456789abcdef' for char in value)


def go_record(views: list[dict[str, Any]]) -> str:
    """The key of the first of ``views`` when it is a gate runner's GO, '' otherwise (none, a NO-GO, a STOPPED or an
    unreadable one, or one of them listed in the same second as the first): what a final go's GO rests on (role_tools
    ``_go_read_all``). An unkeyed ``read_gate_record``'s views are the judged tree's, newest first, so its first is the
    tree's newest; a keyed one's is the record named, which the GO holds to only when an unkeyed read at the GO finds it
    the tree's newest (a session that judges no tree writes no GO at all: role_tools ``_verdict``)."""
    newest = views[0] if views else {}
    # (a record of the tree in the same second that is not a GO: which is newer cannot be told, so neither holds one)
    tied = [view for view in views if view.get('listed_at') == newest.get('listed_at')]
    return str(newest.get('key', '')) if all(view.get('verdict') == 'GO' for view in tied) and tied else ''


def reads_state(context: Built) -> dict[str, Any]:
    """(7.610.00) What a final go's reads leave for the rest of its task: a refusal kept, the gate runner's GO record of
    the judged tree read, and the findings' digest, pages and pages read. The harness's checkpoints keep it
    (``AgentSession.checkpoint``), kiro-cli's tool server hands it back to the harness (``SessionFiles.record``), and the
    harness hands it to its tool server (main ``READS_ENV``)."""
    return {'refused': context.gate_read_refused, 'record': context.gate_record_go, 'digest': context.findings_digest,
            'pages': context.findings_pages, 'read': sorted(context.findings_pages_read)}


def take_reads(context: Built, state: object) -> None:
    """``reads_state``'s answer back on ``context``: a refusal is kept, never cleared (the one already on the context
    stands); the GO record is the state's when it has one, '' when it is off its shape or of another run or commit (a
    newer read's NO-GO clears an older GO), as it was when the state has none (a checkpoint from before 7.610.00); the
    findings' digest, pages and pages read are taken together, or not at all when one is off its shape."""
    if not isinstance(state, Mapping):
        return
    refused, digest, pages, read = (state.get(name) for name in ('refused', 'digest', 'pages', 'read'))
    if isinstance(refused, str) and refused and not context.gate_read_refused:
        context.gate_read_refused = refused[:MAX_REFUSAL]
    if 'record' in state:   # (the newest read's answer, a GO record of the tree or none: '' clears an older GO)
        record = state.get('record')
        context.gate_record_go = record if (
            isinstance(record, str) and (match := _record_key().fullmatch(record))
            and match['run'] == context.run_id and match['commit'] == context.commit) else ''
    if (_is_digest(digest) and isinstance(digest, str) and type(pages) is int
            and 1 <= pages <= MAX_FINDINGS_PAGES and isinstance(read, list)):
        context.findings_digest, context.findings_pages = digest, pages
        context.findings_pages_read = {page for page in read if type(page) is int and 1 <= page <= pages}


def kept(context: Built, read: Callable[[], Any]) -> Any:
    """``read``'s answer; a refusal past a cap (``ReadRefused``) kept on the task, so a final go's GO after it is
    refused. An argument the model can give again (a page, a record's key) and a store that fails are not kept:
    nothing they answered is marked read."""
    try:
        return read()
    except ReadRefused as refused:
        context.gate_read_refused = str(refused)[:MAX_REFUSAL]
        raise


def specs(tool_spec: Callable[..., Built], role: str, roles: Mapping[str, frozenset[str]]) -> tuple[Built, ...]:
    """The tools of this module ``role`` may have (``roles``: role_tools.ROLE_TOOLS)."""
    all_specs = (
        tool_spec('run_gate', 'Run the quality gate on your checkout: the packs detect its languages, plan their '
                  'checks and run every one in the sandbox; the harness records each check as it ends.', {}),
        tool_spec('read_gate_record', 'Read the gate runners\' records of this run (data): one by its key, or (no key) '
                  'the newest of the tree you judge, newest first, with any record that does not read among them; a '
                  'GO rests on a read with no key.', {'key': {'type': 'string', 'description': 'A record\'s key '
                                                              '(…/_gate/attempt-<n>/record.json), or nothing.'}}),
        tool_spec('read_findings', 'Read the run\'s blocking findings at its commit (data): the hunters\', the '
                  'commit reviewers\' and the PR reviewers\', a page at a time, read every page; its should-fix '
                  'findings and nits are counted.',
                  {'page': {'type': 'integer', 'description': 'The page, from 1 (the first when left out).'}}),
    )
    return offered(all_specs, role, roles)


def handlers(context: Built, result: Callable[..., Built]) -> dict[str, Tool]:
    def run(_arguments: Mapping[str, Any]) -> Built:
        outcome = run_gate(context)
        return result(context.data('gate', json.dumps(outcome, sort_keys=True)), error=not outcome['passed'])

    def records(arguments: Mapping[str, Any]) -> Built:
        found = kept(context, lambda: read_gate_record(context, arguments))
        # (what a GO rests on: the first served, a GO; a key that names an older one is caught at the GO, which reads
        # the tree's records again, unkeyed, and refuses when its newest is not this one)
        context.gate_record_go = go_record(found.views)
        if not found.views:
            return result('no gate record of the tree you judge yet')
        cut = (f'\n(the newest of the tree read; more records at this commit, none newer, were left unread past '
               f'{MAX_RECORD_READS})') if found.cut else ''
        return result(context.data('gate-records', json.dumps(found.views, sort_keys=True)) + cut)

    def findings(arguments: Mapping[str, Any]) -> Built:
        page = arguments.get('page', 1)
        if type(page) is not int or page < 1:
            raise ValueError('page is a whole number from 1')
        found = kept(context, lambda: read_findings(context))
        if page > len(found.pages):
            raise ValueError(f'page is a whole number from 1 to {len(found.pages)}')
        changed = bool(context.findings_digest) and found.digest != context.findings_digest
        if changed:   # (the shards changed since a page was read: its numbering is not this one's)
            context.findings_pages_read = set()
        context.findings_digest, context.findings_pages = found.digest, len(found.pages)
        context.findings_pages_read.add(page)
        again = ' The findings changed since you last read them: read every page again.' if changed else ''
        if not any(found.pages) and not any(found.counted.values()):
            return result(f'no finding at this commit.{again}' if again else 'no finding at this commit')
        others = ', '.join(f'{count} {severity}' for severity, count in found.counted.items())
        head = (f'The blocking findings at this commit: page {page} of {len(found.pages)}; besides, {others} '
                f'finding(s), counted, not shown.{again}')
        tail = '(the last page)' if page == len(found.pages) else f'(read_findings with page {page + 1} for the next)'
        rows = json.dumps(list(found.pages[page - 1]), sort_keys=True)
        return result(f'{head}\n{context.data("findings", rows)}\n{tail}')

    return {'run_gate': run, 'read_gate_record': records, 'read_findings': findings}


def configured_gates_dir(env: Mapping[str, str]) -> str:
    """The session's packs' directory (``VOC_GATES_DIR``), '' when the session names none."""
    value = env.get(GATES_DIR_ENV, '')
    return value if value and os.path.isabs(value) else ''

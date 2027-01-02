"""An Understand run's end (KB-1, 7.114.00): the done mappers' notes drafted as each package's next knowledge pack
version (``knowledge/store.py``), for an administrator to approve on the setup guide's Understand step.

At an ended run's retrospective (``handler._retrospect``, after the tenets' draft), for a run whose META names its
connection and its commit: the packages its map step fanned out (its ``STEP#<map>#fan_out`` rows, as the conductor
reads them; since 8.00.00 a page shard of the history or the pull requests, ``history/<n>`` or ``pr_pages/<n>``, as the
repository's root ``.``, where its mapper wrote its notes: ``outputs.shard_package``), and for each the done ``mapper``
tasks of that shard. A task's recorded notes keys are read only when they
are its own (``own_notes_agent``: the workspace's, the run's, the task's mapper agent's, the run's commit's and the
shard's package, ``<name>.jsonl``; a key the task recorded, never a listing). Each object is read and its notes parsed
again (what an agent wrote is data: ``notes.parse_notes`` against the package alone, a note about another package
dropped; a ``path:line`` citation kept only under the package, any path for the root ``.``; a full commit sha kept; a
review comment's URL removed, since the run's end holds neither the pages a shard read nor the connection's host).
Each package's notes are reduced on its latest approved version and published as a draft (``knowledge/refresh.py``
``publish_refresh``: author the package's mapper agents, reason ``refresh``, ``built_from`` the run's commit, based on
the approved version). Since 8.00.00 the draft also checks the claims it keeps from that version (its people's edits
included) against the run's commit (``kept_citations_check``: knowledge/understand.py ``citation_check`` on the
package's listing, ``listing.json``, which its mapper's harness wrote beside its notes and its task recorded,
runtime/listing.py), so a kept ``path:line`` the commit no longer holds is marked stale for the approver; a package
with no readable listing (a mapper of an earlier release) is drafted unchecked, as before.

A package with any notes object that cannot be read (missing, over ``MAX_NOTES_BYTES``, refused) is not drafted, since
a pack missing a shard's notes would drop its claims silently, and is named. A package left with no notes is not
drafted either: its draft would only repeat the approved version (7.186.00: a document no note touches is kept).
Once per run: the
run's ``KPACKRUN#<run>`` row (create-only, ``PackStore.claim_run``) is written before the first draft, naming the
packages to draft and those not read, so a retrospective run again (the 72-hour sweep, a retry) drafts nothing more.
Each package's outcome goes on that row as soon as its publish ends (``PackStore.record_outcome``: ``drafted`` or
``failed``), and the loop stops before a publish when the invocation has under ``PUBLISH_MARGIN_MS`` left, so a run cut
off partway leaves the row naming which were drafted; a package in neither set is still to draft. Nothing retries a
failed or left one: a person re-runs Understand.

Never raises: whatever fails is logged by ids and package paths only (never a note's text) and answered, so the
retrospective goes on. A package whose publish fails is logged and the next one drafted.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from engineering.board.model import Task
from engineering.connectors.identity import MAPPER, current_ws
from engineering.flow.record import ADDED, STEP_PREFIX, board_state
from engineering.knowledge.notes import MAX_LINE_BYTES, MAX_NOTES, CitationRules, Note, NoteBatch, parse_notes
from engineering.knowledge.refresh import publish_refresh
from engineering.knowledge.store import Actor, PackError, PackStore
from engineering.knowledge.understand import citation_check, listing_sources
from engineering.knowledge.workspaces import ROOT, Package
from engineering.rows import get_row, run_pk, run_rows, string_attr
from engineering.run_overview import MAX_REASON, NEEDS_HUMAN_DETAIL
from engineering.runtime.listing import LISTING_FILE, MAX_LISTING_BYTES, Listing, read_listing
from engineering.runtime.outputs import is_repository_level, shard_package
from engineering.runtime.runs import flow_step
from engineering.runtime.triage_end import FAILED, ended_meta, on_run_end_stores, run_tasks
from engineering.workspace.layout import SHA, AgentKey, parse_agent_key
from shared.aws import is_conditional_check_failure
from shared.logging import logger

#: The largest notes object read: a shard holds at most ``MAX_NOTES`` lines of ``MAX_LINE_BYTES`` each, and their
#: newlines.
MAX_NOTES_BYTES: Final = MAX_NOTES * (MAX_LINE_BYTES + 1)
#: The rules' repository address: unused, since no comment URL is kept here (``urls`` is empty).
_NO_COMMENTS: Final = 'https://repository.invalid/comments-not-kept'
#: The time a publish may take, at least (a few reads and eleven writes, retries included): with less left in the
#: invocation, the loop stops and the rest stay to draft.
PUBLISH_MARGIN_MS: Final = 20_000
#: The longest author a draft names (``store.Actor``'s bound): whole agent ids only.
MAX_AUTHOR: Final = 200
#: What a draft's ``outcome`` is (and ``triage_end.FAILED``: the draft failed, or every publish did).
DRAFTED, KEPT, NO_CONNECTION, NO_COMMIT, NO_NOTES, NOT_ENDED, UNREADABLE, OUT_OF_TIME = (
    'drafted', 'kept', 'no_connection', 'no_commit', 'no_notes', 'not_ended', 'unreadable', 'out_of_time')


@dataclass(frozen=True)
class PackDrafts:
    """What came of a run's end: its outcome, and the packages drafted, not read, left with no notes, failed, and left
    to draft when the invocation's time ran short."""

    outcome: str
    drafted: tuple[str, ...] = ()
    unreadable: tuple[str, ...] = ()
    empty: tuple[str, ...] = ()
    failed: tuple[str, ...] = ()
    left: tuple[str, ...] = ()


@dataclass
class _Mapped:
    """One package's own notes keys, by the mapper agents that recorded them."""

    keys: list[str] = field(default_factory=list)
    agents: set[str] = field(default_factory=set)
    #: (the fan-out fix) The mapper tasks that recorded them, named when a note of theirs is dropped.
    tasks: set[str] = field(default_factory=set)
    #: (8.00.00) The package's listings its mapper tasks recorded (runtime/listing.py), the kept citations' check.
    listings: list[str] = field(default_factory=list)


def added_packages(client: Any, table: str, run_id: str) -> frozenset[str]:
    """(the fan-out fix) The packages the board added to the run's map steps because they already had a pack
    (``flow.record.ADDED`` on a fan_out row)."""
    added: set[str] = set()
    for row in run_rows(client, table, current_ws(), run_id, STEP_PREFIX):
        try:
            listed = json.loads(row.get(ADDED, {}).get('S', '[]'))
        except ValueError:
            continue
        if isinstance(listed, list):
            added.update(path for path in listed if isinstance(path, str))
    return frozenset(added)


def fanned_packages(client: Any, table: str, run_id: str) -> tuple[str, ...]:
    """The packages the run's map steps fanned out (``board_state``'s reading of the step rows), each once; a page shard
    (8.00.00, G248: ``history/<n>``, ``pr_pages/<n>``) as the repository's root, whose notes its mapper wrote
    (``outputs.shard_package``), never as a package of that name."""
    state = board_state((), run_rows(client, table, current_ws(), run_id, STEP_PREFIX), cap_reached=False)
    return tuple(dict.fromkeys(shard_package(shard) for shards in state.fanned_out.values() for shard in shards
                               if shard))


def own_notes_agent(key: str, task: Task, run_id: str, commit: str) -> str | None:
    """The mapper agent of ``key`` when it is the task's own notes object for its shard's package: the workspace's, the
    run's, the run's commit's and the task's package's, under the agent the task was launched as (a ``mapper-`` agent
    when the board recorded none); None otherwise. The ``<name>.jsonl`` is the mapper's own (``write_notes``' shard: no
    shard name is fixed for a package, so it is not checked here, and ``own_key``'s name check would only compare the
    key with itself); what makes the object the task's is that the task recorded the key (``task.result_keys``, never a
    listing), so an object under the same prefix that the task did not record is never read."""
    parsed = parse_agent_key(key)
    if parsed is None or not parsed.name.endswith('.jsonl'):
        return None
    return parsed.agent if _tasks_own(parsed, task, run_id, commit) else None


def _tasks_own(parsed: AgentKey, task: Task, run_id: str, commit: str) -> bool:
    """A parsed agent key is under the task's mapper agent (a ``mapper-`` agent when the board recorded none), in the
    workspace's run, at the run's commit and under the task's package."""
    agent_ok = parsed.agent == task.launched_agent if task.launched_agent else parsed.agent.startswith(f'{MAPPER}-')
    own = (parsed.ws, parsed.run_id, parsed.sha, parsed.package) == (current_ws(), run_id, commit,
                                                                     shard_package(task.shard))
    return agent_ok and own


def own_listing(key: str, task: Task, run_id: str, commit: str) -> bool:
    """(8.00.00) ``key`` is the task's own listing of its shard's package (``listing.LISTING_FILE`` in the folder of its
    notes: the workspace's, the run's, the run's commit's and the task's package, under its mapper agent), which the
    task recorded."""
    parsed = parse_agent_key(key)
    return parsed is not None and parsed.name == LISTING_FILE and _tasks_own(parsed, task, run_id, commit)


def mapped_packages(tasks: Sequence[Task], packages: Sequence[str], run_id: str, commit: str) -> dict[str, _Mapped]:
    """Each fanned-out package's own notes keys, from its done mapper tasks (in the fan-out's order; a page shard's
    under the root, ``outputs.shard_package``). A done mapper task's notes key that is not its package's own is never
    read, and is logged by the task and its package (7.216.00: never silent)."""
    found: dict[str, _Mapped] = {}
    for task in sorted(tasks, key=lambda t: t.task_id):
        package = shard_package(task.shard)
        if task.role != MAPPER or task.state != 'done' or package not in packages:
            continue
        refused = 0
        for key in sorted(task.result_keys):
            if own_listing(key, task, run_id, commit):
                found.setdefault(package, _Mapped()).listings.append(key)
            elif (agent := own_notes_agent(key, task, run_id, commit)) is not None:
                mapped = found.setdefault(package, _Mapped())
                mapped.keys.append(key)
                mapped.agents.add(agent)
                mapped.tasks.add(task.task_id)
            elif key.endswith('.jsonl'):
                refused += 1
        if refused:
            logger.warning('engineering pack: a mapper\'s notes are not under its package\'s own key; not read',
                           extra={'run_id': run_id, 'task_id': task.task_id, 'package': package,
                                  'refused': refused})
    return {package: found[package] for package in packages if package in found and found[package].keys}


def under(path: str, package: str) -> bool:
    """``path`` is in ``package`` (its directory or below it; every path is in the root ``.``)."""
    return package in (ROOT, path) or path.startswith(f'{package}/')


def is_root_file(path: str) -> bool:
    """(the Mac's b- checks of 7.223.00 and 7.229.00) ``path`` is the repository's (``outputs.is_repository_level``: a
    top-level file, or a path under a top-level dot-folder such as ``.github/``): where a package's tooling and CI live.
    The one exception to the package-prefix rule: such a path, cited by a package's mapper, is that package's evidence
    (``cited_paths``), and it never decides where a note goes (``_destination``)."""
    return is_repository_level(path)


def cited_paths(text: str, package: str) -> frozenset[str]:
    """The paths the notes' ``path:line`` citations name inside ``package``, and the root files they name
    (``is_root_file``): all a citation may name here. A path is held to the package's prefix (and
    ``CitationRules.valid``'s shape) only, never checked to exist at the commit here: the harness checked each against
    the checkout when the mapper wrote it (and since 8.00.00 the kept ones are checked against its listing,
    ``kept_citations_check``)."""
    found: set[str] = set()
    for raw in text.splitlines():
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        citations = data.get('citations') if isinstance(data, dict) else None
        for citation in citations if isinstance(citations, list) else ():
            if isinstance(citation, str) and not citation.startswith('https://'):
                path = citation.rpartition(':')[0]
                if path and (under(path, package) or is_root_file(path)):
                    found.add(path)
    return frozenset(found)


def package_notes(text: str, package: str) -> NoteBatch:
    """``package``'s notes in one of its objects, parsed again: a note about another package dropped (it is that
    package's mapper's to make), citations held to the package-prefix rule."""
    rules = CitationRules('github', _NO_COMMENTS, paths=cited_paths(text, package), shas=None, urls=frozenset())
    return parse_notes(text, package, rules, {package})


def _read(workspace: Any, key: str) -> str | None:
    try:
        body = workspace.read_bytes(key, MAX_NOTES_BYTES)
    except (ClientError, BotoCoreError, OSError, ValueError):   # (ObjectTooLarge is a ValueError)
        return None
    return None if body is None else body.decode('utf-8', errors='replace')


#: (the fan-out fix) At most this many dropped notes of one notes object are logged one by one; the rest are counted.
MAX_LOGGED_DROPS: Final = 50


def _holder(path: str, packages: Collection[str]) -> str | None:
    """The package of ``packages`` other than the root a repository path lies in: the longest one it is under; None
    when it lies in none. Never the root by default: the run's end has no layout, so a path in no mapped package may
    lie in a package with no mapper, and a note about it is dropped as before, never moved to the root (round 2)."""
    holding = [p for p in packages if p != ROOT and under(path, p)]
    return max(holding, key=len) if holding else None


def _route(texts: Mapping[str, Sequence[str]]) -> tuple[dict[str, list[str]], dict[str, set[str]]]:
    """(the fan-out fix) Each package's notes objects, with a note whose path citations all lie in one other package
    of ``texts``, none in its own, moved to that package, relabelled: a mapper that read two packages labels every
    note its own (7.216.00), so a note about the other one would be dropped by the package-prefix rule. A line that is
    not a note, cites no path, or cites any path of its own package stays where it is (so the root's notes, and a
    parent's, never move into a package nested in them). Each object stays an object of its own (its moved lines
    another one), so the per-object bounds of ``parse_notes`` hold as before. Also each package's sources: the
    packages it took lines from."""
    routed: dict[str, list[str]] = {package: [] for package in texts}
    sources: dict[str, set[str]] = {}
    for package, objects in texts.items():
        for text in objects:
            parts: dict[str, list[str]] = {}
            for raw in text.splitlines():
                target, line = _destination(raw, package, texts.keys())
                parts.setdefault(target, []).append(line)
                if target != package:
                    sources.setdefault(target, set()).add(package)
            for target, lines in parts.items():
                routed[target].append('\n'.join(lines))
    return routed, sources


def _destination(raw: str, package: str, packages: Collection[str]) -> tuple[str, str]:
    """Where one notes line goes (``_route``), and the line as it goes there."""
    try:
        data = json.loads(raw) if raw.strip() else None
    except ValueError:
        return package, raw
    if not isinstance(data, dict):
        return package, raw
    citations = data.get('citations')
    if not isinstance(citations, list):
        return package, raw
    # (a root file is the citing package's evidence, never where a note goes: only the other paths decide; a path in
    # a mapped package, such as an action's own package under .github/, still decides: round 1)
    paths = [path for c in citations if isinstance(c, str) and ':' in c and not c.startswith('https://')
             for path in [c.rpartition(':')[0]] if not is_root_file(path) or _holder(path, packages)]
    if not paths or any(under(path, package) for path in paths):
        # (a note citing its own package's code stays: only one the package-prefix rule would drop moves, so the
        # root's notes, and a parent package's, never leave it for a package nested in it; review round 1)
        return package, raw
    holders = {_holder(path, packages) for path in paths}
    other = next(iter(holders)) if len(holders) == 1 else None
    if other is None or other == package:
        return package, raw
    moved = json.dumps({**data, 'package': other}, ensure_ascii=False)
    # (a line the relabel would put past the line bound stays, to be dropped and reported as before)
    return (other, moved) if len(moved.encode()) <= MAX_LINE_BYTES else (package, raw)


#: (the Mac's b- check of 7.225.00) A warning ``read_notes`` has to say: its message and its fields. ``_draft`` says
#: them (``_say``) unless the run drafted its packs already, so a second call (the Stop's ended path after the
#: approval step's draft) never logs a run's dropped notes twice.
_Said = tuple[str, dict[str, Any]]


def _say(said: Sequence[_Said]) -> None:
    for message, extra in said:
        logger.warning(message, extra=extra)


def _log_drops(run_id: str, package: str, found: _Mapped, batch: NoteBatch, said: list[_Said]) -> None:
    """(the fan-out fix) Each note of one notes object of ``package`` dropped, by its tasks, subject and reason, at
    most ``MAX_LOGGED_DROPS``, then a count. No claim text: a claim is repository text. The subject is model-written
    too, but bounded (``notes.subject_of``: at most 80 characters of ``[a-z0-9 ._-]``, redacted)."""
    for reason, subject in batch.dropped_subjects[:MAX_LOGGED_DROPS]:
        said.append(('engineering pack: a note was dropped', {
            'run_id': run_id, 'package': package, 'tasks': sorted(found.tasks)[:20], 'subject': subject,
            'reason': reason}))
    if len(batch.dropped_subjects) > MAX_LOGGED_DROPS:
        said.append(('engineering pack: more notes were dropped', {
            'run_id': run_id, 'package': package, 'count': len(batch.dropped_subjects) - MAX_LOGGED_DROPS}))


def read_notes(workspace: Any, mapped: Mapping[str, _Mapped], run_id: str = '',
               added: Collection[str] = ()) -> tuple[dict[str, list[Note]], list[str], list[_Said]]:
    """Each mapped package's notes, the packages with a notes object that could not be read (not drafted), and what
    to log of them (``_say``). A note whose citations all lie in another mapped package is that package's
    (``_route``); each dropped note is to log (``_log_drops``); a package left with no notes is to log by name with
    why (7.216.00), saying when the board ``added`` it for its pack, so an empty package reads as empty, never as
    missing."""
    said: list[_Said] = []
    unreadable: list[str] = []
    texts: dict[str, list[str]] = {}
    for package, found in mapped.items():
        read = [_read(workspace, key) for key in found.keys]
        if any(text is None for text in read):
            unreadable.append(package)
            continue
        texts[package] = [text for text in read if text is not None]
    notes: dict[str, list[Note]] = {}
    routed, sources = _route(texts)
    # (D4: a moved note's draft names the mappers that wrote it, beside the package's own: each source's own, read
    # before any merge, so chained moves credit the same mappers whatever the order)
    own = {package: (frozenset(found.agents), frozenset(found.tasks)) for package, found in mapped.items()}
    for target, from_packages in sources.items():
        for source in from_packages:
            mapped[target].agents.update(own[source][0])
            mapped[target].tasks.update(own[source][1])
    for package, objects in routed.items():
        batches = [package_notes(text, package) for text in objects]
        notes[package] = [note for batch in batches for note in batch.notes]
        dropped: dict[str, int] = {}
        for batch in batches:
            _log_drops(run_id, package, mapped[package], batch, said)
            for reason, count in batch.dropped.items():
                dropped[reason] = dropped.get(reason, 0) + count
        removed = sum(batch.citations_removed for batch in batches)
        if removed and notes[package]:
            # (a kept claim stands on fewer citations than its mapper gave: said, never silent; tenet 2)
            said.append(('engineering pack: citations were removed from kept notes',
                         {'run_id': run_id, 'package': package, 'count': removed}))
        if not notes[package]:
            said.append(('engineering pack: a package left with no notes is not drafted',
                         {'run_id': run_id, 'package': package, 'objects': len(texts[package]),
                          'dropped': dropped, 'citations_removed': removed, 'added_for_its_pack': package in added}))
    return notes, unreadable, said


def draft_pack(run_id: str, *, client: Any, table: str, workspace: Any, store: PackStore,
               remaining_ms: Callable[[], int] | None = None, at_approval: bool = False) -> PackDrafts:
    """The ended run's packs drafted (the module's doc); what came of it. ``remaining_ms``: the invocation's time left
    (Lambda's ``get_remaining_time_in_millis``; None: no limit), checked before each publish. ``at_approval``
    (7.149.00): a run waiting at its flow's decision point counts too (``waiting_meta``), so its approver has a draft
    to approve. Never raises: what an AWS call, a store's refusal (``claim_run``'s ``PackError`` included) or a record
    off its shape raises is logged and answered ``failed``."""
    try:
        return _draft(run_id, client=client, table=table, workspace=workspace, store=store, remaining_ms=remaining_ms,
                      at_approval=at_approval)
    except (ClientError, BotoCoreError, OSError, ValueError, KeyError, TypeError, PackError):
        logger.exception('engineering pack: the draft failed', extra={'run_id': run_id})
        return PackDrafts(FAILED)


def waiting_meta(client: Any, table: str, run_id: str) -> dict[str, Any] | None:
    """The run's META while it waits at a decision point of its flow (``needs_human`` at ``flow:<step>``: the
    supervisor's ``TableRunControl`` hands the draft on only from the flow's approval step); None otherwise, read
    again here, since a Resume or a Stop may land between the hand-on and this read."""
    meta = get_row(client, table, {'pk': {'S': run_pk(current_ws(), run_id)}, 'sk': {'S': 'META'}})
    if meta is None or string_attr(meta, 'status') != 'needs_human':
        return None
    return meta if flow_step(string_attr(meta, 'needs_human')) else None


def _claimed(store: PackStore, connection: str, run_id: str, packages: list[str], unreadable: list[str],
             said: Sequence[_Said]) -> bool:
    """``PackStore.claim_run``; a claim that fails (one that may have been written before its answer was lost) says
    the run's notes first, so they are never lost to the next call's "drafted already" (round 1)."""
    try:
        return store.claim_run(current_ws(), connection, run_id, packages=packages, unreadable=unreadable)
    except BaseException:
        _say(said)
        raise


def _draft(run_id: str, *, client: Any, table: str, workspace: Any, store: PackStore,
           remaining_ms: Callable[[], int] | None, at_approval: bool = False) -> PackDrafts:
    meta = ended_meta(client, table, run_id)
    if meta is None and at_approval:
        meta = waiting_meta(client, table, run_id)
    if meta is None:
        return PackDrafts(NOT_ENDED)
    connection, commit = string_attr(meta, 'connection'), string_attr(meta, 'commit')
    if not connection:
        return PackDrafts(NO_CONNECTION)
    if not SHA.fullmatch(commit):
        return PackDrafts(NO_COMMIT)
    packages = fanned_packages(client, table, run_id)
    mapped = mapped_packages(run_tasks(client, table, run_id), packages, run_id, commit)
    unmapped = [package for package in packages if package not in mapped]
    if unmapped:
        # (7.216.00) A fanned-out package no done mapper recorded notes of its own for: not drafted, and said so.
        logger.warning('engineering pack: fanned-out packages with no mapper notes of their own; not drafted',
                       extra={'run_id': run_id, 'packages': unmapped[:20], 'count': len(unmapped)})
        # (the Mac's b- check of 7.279.00: only that warning said so) and on the run's page, beside its approval
        say_undrafted(client, table, run_id, meta, unmapped)
    notes, unreadable, said = read_notes(workspace, mapped, run_id, added_packages(client, table, run_id))
    empty = tuple(package for package, found in notes.items() if not found)
    to_draft = {package: found for package, found in notes.items() if found}
    if not to_draft and not unreadable:
        _say(said)   # (nothing to draft, so nothing claimed: each call says why)
        return PackDrafts(NO_NOTES, empty=empty)
    if unreadable:
        logger.warning('engineering pack: notes that cannot be read; those packages are not drafted',
                       extra={'run_id': run_id, 'packages': unreadable[:20]})
    if not _claimed(store, connection, run_id, list(to_draft), unreadable, said):
        logger.info('engineering pack: the run drafted its packs already', extra={'run_id': run_id})
        return PackDrafts(KEPT)   # (its notes said when it drafted: never twice)
    _say(said)
    listed = tuple(Package(path, path, ()) for path in packages)   # (the overview's table, the root's pack only)
    drafted: list[str] = []
    failed: list[str] = []
    left: tuple[str, ...] = ()
    for index, (package, found) in enumerate(to_draft.items()):
        if remaining_ms is not None and remaining_ms() < PUBLISH_MARGIN_MS:
            # (stopped before a publish that may not fit: the rest stay to draft, neither drafted nor failed)
            left = tuple(list(to_draft)[index:])
            logger.warning('engineering pack: out of time; packages left to draft', extra={
                'run_id': run_id, 'left': len(left), 'packages': list(left[:20])})
            break
        check = kept_citations_check(workspace, mapped[package].listings, package, packages)
        ok = _publish(store, connection, commit, package, found, mapped[package].agents, listed, run_id, check)
        (drafted if ok else failed).append(package)
        try:
            store.record_outcome(current_ws(), connection, run_id, package, drafted=ok)
        except (ClientError, BotoCoreError):
            # (the draft stands; only its line on the run's row is missing, and the next package is still drafted)
            logger.exception('engineering pack: a package\'s outcome could not be recorded',
                             extra={'run_id': run_id, 'package': package})
    logger.info('engineering pack: drafts recorded', extra={
        'run_id': run_id, 'connection_id': connection, 'drafted': len(drafted), 'unreadable': len(unreadable),
        'empty': len(empty), 'failed': failed[:20], 'left': len(left)})
    outcome = DRAFTED if drafted else FAILED if failed else OUT_OF_TIME if left else UNREADABLE
    return PackDrafts(outcome, tuple(drafted), tuple(unreadable), empty, tuple(failed), left)


#: (the Mac's b- check of 7.279.00) How many undrafted packages the run's page names, and the most its reason holds
#: (what the page shows of it).
MAX_UNDRAFTED_NAMED: Final = 10
MAX_DETAIL: Final = MAX_REASON


def undrafted_detail(before: str, unmapped: Sequence[str]) -> str:
    """The run's reason at a person (``before``) with the packages no mapper wrote notes for named after it, at most
    ``MAX_UNDRAFTED_NAMED`` (and how many more), within ``MAX_DETAIL``: ``before`` is shortened (with an ellipsis) so
    the sentence stays whole; ``before`` as it is when it names them already (a draft handed on twice)."""
    named = ', '.join(unmapped[:MAX_UNDRAFTED_NAMED])
    more = len(unmapped) - MAX_UNDRAFTED_NAMED
    said = (f'Not drafted: {named}{f" and {more} more" if more > 0 else ""}: no mapper of this run wrote notes for '
            f'{"it" if len(unmapped) == 1 else "them"}, so {"its" if len(unmapped) == 1 else "their"} knowledge '
            'pack stays as it was. Approve what was drafted, or run Understand again.')
    if said in before:
        return before
    if len(said) >= MAX_DETAIL:
        return f'{said[:MAX_DETAIL - 1]}…'
    room = MAX_DETAIL - len(said) - 1
    if room <= 1:   # (no room for a word of ``before`` beside its ellipsis: the sentence alone)
        return said
    if len(before) > room:
        before = f'{before[:room - 1]}…'
    return f'{before} {said}' if before else said


def say_undrafted(client: Any, table: str, run_id: str, meta: Mapping[str, Any], unmapped: Sequence[str]) -> None:
    """(the Mac's b- check of 7.279.00: the tests mapper's notes were refused, it finished all the same, and the
    package went undrafted with only a log warning) ``unmapped`` named on the run's page beside its approval: META's
    ``needs_human_detail`` (run_overview's ``waiting_detail``), written only while the run still waits at the same
    step of its flow (a Resume or a Stop meanwhile: nothing). Nothing for a run that ended (its page shows no
    reason). Best effort: a write that fails is logged, and the drafts go on."""
    reason = string_attr(meta, 'needs_human')
    if string_attr(meta, 'status') != 'needs_human' or not flow_step(reason):
        return
    before = string_attr(meta, NEEDS_HUMAN_DETAIL)
    detail = undrafted_detail(before, unmapped)
    if detail == before:
        return
    # (and the detail as read: a Resume and a new wait with a reason of its own meanwhile is never overwritten; review
    # round 1)
    same = '#detail = :before' if before else 'attribute_not_exists(#detail)'
    values: dict[str, Any] = {':detail': {'S': detail}, ':human': {'S': 'needs_human'}, ':reason': {'S': reason}}
    if before:
        values[':before'] = {'S': before}
    try:
        client.update_item(
            TableName=table, Key={'pk': {'S': run_pk(current_ws(), run_id)}, 'sk': {'S': 'META'}},
            UpdateExpression='SET #detail = :detail',
            ConditionExpression=f'#status = :human AND needs_human = :reason AND {same}',
            ExpressionAttributeNames={'#detail': NEEDS_HUMAN_DETAIL, '#status': 'status'},
            ExpressionAttributeValues=values)
    except ClientError as error:
        if not is_conditional_check_failure(error):
            logger.exception('engineering pack: the undrafted packages were not named on the run',
                             extra={'run_id': run_id, 'count': len(unmapped)})
            return
        logger.info('engineering pack: the run moved on before its undrafted packages were named',
                    extra={'run_id': run_id, 'count': len(unmapped)})
    except BotoCoreError:
        logger.exception('engineering pack: the undrafted packages were not named on the run',
                         extra={'run_id': run_id, 'count': len(unmapped)})


def author_of(agents: set[str]) -> str:
    """The draft's author: the package's mapper agents, whole ids only, joined while they fit ``MAX_AUTHOR``."""
    taken: list[str] = []
    for agent in sorted(agents):
        if len(','.join([*taken, agent])) > MAX_AUTHOR:
            break
        taken.append(agent)
    return ','.join(taken) or sorted(agents)[0][:MAX_AUTHOR]


def _read_listing(workspace: Any, key: str) -> Listing | None:
    try:
        body = workspace.read_bytes(key, MAX_LISTING_BYTES)
    except (ClientError, BotoCoreError, OSError, ValueError):   # (ObjectTooLarge is a ValueError)
        return None
    return None if body is None else read_listing(body)


def kept_citations_check(workspace: Any, listings: Sequence[str], package: str,
                         packages: Collection[str]) -> Callable[[str], bool | None] | None:
    """(8.00.00) The check of the kept citations for ``package``'s draft (knowledge/understand.py ``citation_check``)
    from the first of its mappers' listings that reads back (runtime/listing.py); None when none does (a mapper of an
    earlier release, a listing that could not be written or read: no kept citation is checked, as before)."""
    for key in listings:
        listing = _read_listing(workspace, key)
        if listing is None:
            logger.warning('engineering pack: a mapper\'s listing could not be read', extra={'package': package})
            continue
        return citation_check(listing_sources(listing.files, complete=listing.complete), package, packages)
    return None


def _publish(store: PackStore, connection: str, commit: str, package: str, notes: Sequence[Note], agents: set[str],
             packages: Sequence[Package], run_id: str, check: Callable[[str], bool | None] | None = None) -> bool:
    """One package's draft (``publish_refresh``, ``check`` its kept citations' when its mappers listed it); False
    (logged) when the store refuses it or a call fails."""
    try:
        publish_refresh(store, current_ws(), connection, package, notes, packages,
                        author=Actor(author_of(agents), 'agent', connection=connection), built_from=commit,
                        check=check)
    except (PackError, ClientError, BotoCoreError, OSError, ValueError):
        logger.exception('engineering pack: a package\'s draft failed', extra={'run_id': run_id, 'package': package})
        return False
    return True


def _drafting_store(client: Any, table: str, workspace: Any, run_id: str) -> PackStore:
    """The pack store a run's end drafts with: its rows written by voc-engineering-proposals (the PR #606 review,
    cdk-04), its objects by this function."""
    from engineering.proposals.knowledge_stores import ProposingPackStore
    from engineering.proposals.stores import proposal_writer
    return ProposingPackStore(client, table, workspace, writer=proposal_writer(client, table), run_id=run_id)


def draft_pack_at_end(run_id: str, *, remaining_ms: Callable[[], int] | None = None,
                      at_approval: bool = False) -> PackDrafts:
    """``draft_pack`` on this function's clients (voc-engineering-runtime: its table and its workspace bucket, the
    stores looked up at the call) within ``remaining_ms`` (``at_approval``: ``draft_pack``'s); ``failed`` where the
    deployment names neither. Never raises."""
    return on_run_end_stores(
        run_id, lambda client, table, workspace: draft_pack(
            run_id, client=client, table=table, workspace=workspace, store=_drafting_store(client, table, workspace, run_id),
            remaining_ms=remaining_ms, at_approval=at_approval),
        failed=PackDrafts(FAILED), message='engineering pack: the draft could not start')

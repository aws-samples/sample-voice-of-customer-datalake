"""voc-retention's bookkeeping: the run state, the erasure job row and the audit row.

A run's state travels across hand-overs in the event (``run``). Every finished
(or failed) run writes ONE audit row (``pk AUDIT#retention``, no ``ttl``: an
audit trail never expires, TENETS.md D4) with its counts and legal basis, never
the erased value. An erasure job's row (``pk JOB#erasure``; a workspace's job ``WS#{ws}#JOB#erasure``,
shared/erasure_jobs.py) is claimed, kept
moving while the job runs, and closed with the outcome; closing it tells the admin who started it
(``/jobs/<sub>``, best effort, docs/realtime.md).
"""

from __future__ import annotations

import re
import secrets
import time
import uuid
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import registries, review_lists
from jobs.retention.exports import CARRIED_CURSORS as EXPORTS_CURSORS
from jobs.retention.exports import CARRIED_FLAGS as EXPORTS_FLAGS
from jobs.retention.exports import (
    ERASED_WORKSPACES,
    MARKED_AT,
    MARKED_COUNT,
)
from jobs.retention.run_lists import job_scope
from shared import erased_items, job_notices
from shared.aws import is_conditional_check_failure, update_unless_condition_fails
from shared.brief_redaction import MARK_FIELD
from shared.erasure_jobs import job_key, job_partition
from shared.erasure_resolution import PARTICIPANTS_COMPLETE
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.retention import (
    AGENT_MEMORY_NOT_ERASED_COUNTER,
    BOARD_BALLOTS_NOT_ERASED_COUNTER,
    ENGINEERING_RUNS_HELD_COUNTER,
    ENGINEERING_RUNS_UNDER_WAY_COUNTER,
    ERASURE_ID_RE,
    ERASURE_JOB_COUNTERS,
    ERASURE_OPTIONAL_COUNTERS,
    GUARD_MALFORMED_COUNTER,
    INDEX_KEPT_COUNTER,
    JOB_WORKSPACE_FIELD,
    NOT_ERASED_COUNTER,
    REKEY_KEY_FIELD,
)
from shared.retention import RETENTION_AUDIT_PK as AUDIT_PK  # (the run rows' partition, by its name here)
from shared.timestamps import iso_text, now_iso, parse_iso
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

MODE_RETENTION: Final = erased_items.MODE_RETENTION   # (7.604.00) one home: the processor's rule reads it too
MODE_ERASE: Final = 'erase'
STATUS_QUEUED: Final = 'queued'
STATUS_RUNNING: Final = 'running'
#: The notice's ``job_type`` (shared/job_notices.py): the SPA's erasure panels listen for it.
ERASURE_JOB_TYPE: Final = 'erasure'
# A running job's row is refreshed when its counts move, and at least this often.
PROGRESS_EVERY_SECONDS: Final = 60
# Whole-file uploads a run lists for review (keys only); a run that meets more says so (``more``).
MAX_REVIEW_FILES: Final = 200

# The counters a run keeps and carries across hand-overs (audit row, result).
COUNTERS: Final = ('scanned', *ERASURE_JOB_COUNTERS)
# The optional counters (BOARD_COUNTER, MEMBER_COUNTER, WORKSPACE_ITEM_COUNTER, shared/retention.py) are carried
# like the others, and written on the job and audit rows only once above 0 (a run without boards, members or
# workspace items reads as before).
_CARRIED_LISTS: Final = ('erased_sources', 'review_files')
#: The counters the job and audit rows carry once above 0, the ones the settings API's job view reads (shared/
#: retention.py ``ERASURE_OPTIONAL_COUNTERS``, the briefs redacted among them since 8.00.00).
OPTIONAL_COUNTERS: Final = ERASURE_OPTIONAL_COUNTERS
# ``ERASED_WORKSPACES`` (jobs/retention/exports.py): carried by a hand-over from before 8.00.00 only, the workspaces
# whose exports that run still had to clear; since then the list is rows of the run's own job partition (exports.py,
# run_lists.py: G81, a list of thousands of workspaces passed the invoke payload's 256 KB), the run carries only its
# flags and cursors (``EXPORTS_FLAGS``, ``EXPORTS_CURSORS``), and the first read of the list moves a carried one into
# rows. ``LINEAGE_WORKSPACES``, the workspaces whose items the run deleted or whose board rows it de-identified (7.512.00)
# and whose projects the ``workspace_lineage``
# phase still has to mark (jobs/retention/lineage.py), are each carried only while they hold one (a run that reached
# no workspace reads as before). Every other carried list is bounded (``MAX_LINEAGE_WORKSPACES``, ``MAX_REVIEW_FILES``,
# ``MAX_HOLDING_RUNS``, registries.py ``MAX_OWED_SOURCES``, which also bounds the sources a run that owes may carry; a
# phase cursor's participants.py ``MAX_SAVED``), so a hand-over's payload stays below the cap, about 200 KB with every
# one full (test_run_lists.py ``test_a_hand_over_payload_stays_bounded_with_every_carried_list_full``).
#: The workspaces whose deleted items or de-identified board rows the run's ``workspace_lineage`` phase still has to
#: look up in their projects.
LINEAGE_WORKSPACES: Final = 'lineage_workspaces'
#: The most workspaces ``LINEAGE_WORKSPACES`` holds: past it the run sets ``LINEAGE_ALL`` instead, and the phase walks
#: every listed workspace (the list travels in every hand-over's payload).
MAX_LINEAGE_WORKSPACES: Final = 500
LINEAGE_ALL: Final = 'lineage_all_workspaces'
#: The product documents an erasure could not judge (project_people.py), kept apart from ``review_files`` so they
#: never crowd out a document that holds the address, each list capped at ``MAX_REVIEW_FILES`` with its own ``more``;
#: carried only while it holds one.
UNCHECKED_FILES: Final = 'unchecked_files'
_UNCHECKED_MORE: Final = 'unchecked_files_more'
#: (7.582.00's landing review) The live child runs that held an ended engineering run the erasure reached
#: (engineering_actors.py): their ids, at most ``MAX_HOLDING_RUNS``, ``_HOLDING_MORE`` past them; on the job's and
#: audit rows as ``engineering_runs_holding`` (``{count, keys, more}``), so an admin knows which runs to wait for.
HOLDING_RUNS: Final = 'engineering_runs_holding'
_HOLDING_MORE: Final = 'engineering_runs_holding_more'
MAX_HOLDING_RUNS: Final = 50
_CARRIED_WORKSPACE_LISTS: Final = (ERASED_WORKSPACES, LINEAGE_WORKSPACES, UNCHECKED_FILES, HOLDING_RUNS)
#: How an erasure by email found the deployment's links, series and projects (``registry`` or ``scan``,
#: project_people.py), and whether it walked the deployment's own projects at all (7.48.00): both on the job and audit
#: rows of the deployment's erasure by email without a source (``deployment_fields``), so an admin can tell from the
#: data which jobs to submit again (one that did not walk them never reached them).
DEPLOYMENT_FOUND: Final = 'deployment_rows_found'
DEPLOYMENT_WALKED: Final = 'deployment_projects_walked'
#: (7.98.00, 3g-pin) Whether that walk also reached every prototype pin of the deployment: true only for a walk that
#: began under 7.98.00 or later and ended (one carried across the upgrade walked some projects without their pins).
#: The rerun rule reads it beside ``DEPLOYMENT_WALKED``.
PINS_WALKED: Final = 'pins_walked'
#: Whether an erasure by email without a source looked the address up in voc-participants and erased whom it found
#: (7.72.00, projects 3g2; participants.py): on the job and audit rows of every such job, the deployment's and a
#: workspace's own (``participant_fields``), so an admin can tell which jobs to submit again.
PARTICIPANTS_WALKED: Final = 'participants_walked'
#: (7.84.00, with the engineering agents) The run walks the agents' memory (``AGENT_MEMORY_DUE``, set by the handler
#: when the phase is in its list), whether that phase ended (``AGENT_MEMORY_WALKED``), and whether it then left no
#: account holding the address unverified (``AGENT_MEMORY_COMPLETE``, ``agent_memory_accounts_not_erased`` 0): on the
#: job and audit rows of such a run only (``agent_memory_fields``). The rerun rule reads ``agent_memory_complete``.
AGENT_MEMORY_DUE: Final = 'agent_memory_due'
AGENT_MEMORY_WALKED: Final = 'agent_memory_walked'
AGENT_MEMORY_COMPLETE: Final = 'agent_memory_complete'
#: (7.170.00) The run walks the prioritization boards' ballots (``BOARD_BALLOTS_DUE``, set by the handler when the
#: phase is in its list), whether that phase ended (``BOARD_BALLOTS_WALKED``), and whether it then left no account
#: holding the address unverified (``BOARD_BALLOTS_COMPLETE``, ``board_ballots_accounts_not_erased`` 0): on the job and
#: audit rows of such a run only (``board_ballots_fields``). The rerun rule reads ``board_ballots_complete``.
BOARD_BALLOTS_DUE: Final = 'board_ballots_due'
BOARD_BALLOTS_WALKED: Final = 'board_ballots_walked'
BOARD_BALLOTS_COMPLETE: Final = 'board_ballots_complete'
#: (7.526.00) Whether that walk's engineering runs part (engineering_actors.py, in the same phase) ended with no run under
#: way naming the person (``engineering_runs_under_way`` 0): on the same rows, its own flag and its own rerun rule.
ENGINEERING_RUNS_COMPLETE: Final = 'engineering_runs_complete'
#: (7.593.00) Whether the run's engineering actors walk took a step (engineering_actors.py ``actors_step``): carried,
#: and on the job and audit rows only when true. A workspace's own job writes ``engineering_runs_complete`` whether it
#: walked or not, so the settle rule trusts that flag on such a row only with this one (engineering_lineage.py
#: ``_walk_complete``): a row of default's from before 7.593.00, or of a job whose walk never started (begun while the
#: engineering scope was still ``default``), reads as one that walked none, as one limited to a source: it settles
#: nothing and its own ids stay until a job of the address that walks them completes after it.
ENGINEERING_RUNS_WALKED: Final = 'engineering_runs_walked'
#: (3g3-c slice 2b's review) The run passed its workspaces' lineage phase (walked to its end, or not due): carried, so
#: a hand-over at the engineering marks, the last phase since then, tells this build's run, which walked it, from one
#: of the build before, which walked the engineering marks first (handler.py ``_with_workspace_lineage``). Carried
#: only, never on a job or audit row.
WORKSPACE_LINEAGE_PASSED: Final = 'workspace_lineage_passed'
_CARRIED_FLAGS: Final = (LINEAGE_ALL, _UNCHECKED_MORE, _HOLDING_MORE, DEPLOYMENT_WALKED, PINS_WALKED, PARTICIPANTS_WALKED,
                         AGENT_MEMORY_DUE, AGENT_MEMORY_WALKED, BOARD_BALLOTS_DUE, BOARD_BALLOTS_WALKED,
                         WORKSPACE_LINEAGE_PASSED, ENGINEERING_RUNS_WALKED, *EXPORTS_FLAGS)
#: The field of an erasure by email (boards.py ``ERASE_FIELD``; that module imports this one).
EMAIL_FIELD: Final = 'email'
#: (8.00.00, G72) An erasure by email's address as it matches it, hashed (erasure_audit.py ``address_hash``): on the run
#: from its event's value at each claim (handler.py ``_erase_setup``), and on its audit rows, never the value.
ADDRESS_HASH: Final = 'address_hash'
# ``workspace_id``: the one workspace a job named and walked (its row's, checked by the handler's
# ``_named_workspace``); ``job_workspace_id`` and ``as_deployment_of`` (7.469.00): a default's job run as the
# deployment's scope past the mark, its row default's (D4: the audit row says whose job it was).
_AUDIT_OPTIONAL: Final = ('job_id', 'field', 'source', 'value_hash', ADDRESS_HASH, 'cutoffs', 'legal_basis',
                          'legal_bases', 'erased_sources', 'workspace_id', 'skipped', JOB_WORKSPACE_FIELD,
                          'as_deployment_of')


def new_run(event: Mapping[str, Any], mode: str) -> dict[str, Any]:
    """The run's running state: carried across hand-overs in the event."""
    raw = event.get('run')
    carried: Mapping[str, Any] = raw if isinstance(raw, dict) else {}
    run: dict[str, Any] = {
        'mode': mode,
        'run_id': carried.get('run_id') or uuid.uuid4().hex[:12],
        'started_at': carried.get('started_at') or now_iso(),
        'generation': int(carried.get('generation', 0)),
        **{counter: int(carried.get(counter, 0)) for counter in COUNTERS}, **optional_counts(carried),
    }
    for name in _CARRIED_LISTS:
        values = carried.get(name)
        run[name] = [str(value) for value in values] if isinstance(values, list) else []
    run['review_files_more'] = carried.get('review_files_more') is True
    for name in _CARRIED_WORKSPACE_LISTS:
        listed = carried.get(name)
        if isinstance(listed, list) and listed:
            run[name] = [str(ws) for ws in listed]
    for flag in _CARRIED_FLAGS:
        if carried.get(flag) is True:
            run[flag] = True
    _carry_export_cursors(carried, run)
    if carried.get(DEPLOYMENT_FOUND) in ('registry', 'scan'):
        run[DEPLOYMENT_FOUND] = carried[DEPLOYMENT_FOUND]
    waits = carried.get(LOCK_WAITS)
    if isinstance(waits, int) and not isinstance(waits, bool) and waits > 0:
        run[LOCK_WAITS] = waits
    marked = iso_text(carried.get(MARKED_AT))
    if marked is not None:
        # (8.00.00, G88) when the run last first-closed a workspace's exports: its late sweep waits on it (exports.py)
        run[MARKED_AT] = marked
    live = carried.get(MARKED_COUNT)
    if isinstance(live, int) and not isinstance(live, bool) and live > 0:
        # (8.00.00, FX5) how many queued or running exports its closes marked (the wait's log line)
        run[MARKED_COUNT] = live
    moved = carried.get(AS_DEPLOYMENT_OF)
    if isinstance(moved, str) and is_workspace_id(moved):
        # 7.469.00: checked again at setup against the job's workspace and the mark (handler.py _as_the_deployment)
        run[AS_DEPLOYMENT_OF] = moved
    _carry_registries(carried, run)
    return run


def _carry_export_cursors(carried: Mapping[str, Any], run: dict[str, Any]) -> None:
    """(8.00.00, G81) The cursors into the run's exports list (exports.py ``CARRIED_CURSORS``), each a workspace id;
    anything else is not carried (the list is then read from its start, every step of it idempotent)."""
    for name in EXPORTS_CURSORS:
        if is_workspace_id(carried.get(name)):
            run[name] = carried[name]


def _carry_registries(carried: Mapping[str, Any], run: dict[str, Any]) -> None:
    """The ``registries`` phase's result and the owed lineage's state (registries.py), each kept only in its shape.
    Carried owed sources past ``MAX_OWED_SOURCES`` (more than any owed row holds) fail the invocation rather than be
    cut (round 2, q-2): a dropped source would be cleared from the row unmarked."""
    if carried.get(registries.RESULT) in registries.RESULTS:
        run[registries.RESULT] = carried[registries.RESULT]
    for flag in (registries.LINEAGE_OWED, registries.REPLAYED, registries.LINEAGE_DONE):
        if carried.get(flag) is True:
            run[flag] = True
    if isinstance(carried.get(registries.INCOMPLETE_REASON), str):
        run[registries.INCOMPLETE_REASON] = carried[registries.INCOMPLETE_REASON]
    owed, version = carried.get(registries.OWED_SOURCES), carried.get(registries.OWED_VERSION)
    if isinstance(owed, list) and isinstance(version, int) and not isinstance(version, bool):
        if len(owed) > registries.MAX_OWED_SOURCES:
            raise ValueError(f'a hand-over carried more than {registries.MAX_OWED_SOURCES} owed sources')
        run[registries.OWED_SOURCES] = [str(source) for source in owed]
        run[registries.OWED_VERSION] = version


_REGISTRIES_CARRIED: Final = (registries.RESULT, registries.LINEAGE_OWED, registries.REPLAYED, registries.LINEAGE_DONE,
                              registries.INCOMPLETE_REASON, registries.OWED_SOURCES, registries.OWED_VERSION)


def carried_state(run: Mapping[str, Any]) -> dict[str, Any]:
    """What a hand-over passes on (the next generation re-reads its job row and profiles)."""
    return {
        'run_id': run['run_id'], 'started_at': run['started_at'], 'generation': run['generation'] + 1,
        **{counter: run[counter] for counter in COUNTERS}, **optional_counts(run),
        **{name: list(run[name]) for name in _CARRIED_LISTS},
        'review_files_more': run['review_files_more'],
        **{name: list(run[name]) for name in _CARRIED_WORKSPACE_LISTS if run.get(name)},
        **{flag: True for flag in _CARRIED_FLAGS if run.get(flag) is True},
        **{name: run[name] for name in EXPORTS_CURSORS if run.get(name)},
        **({DEPLOYMENT_FOUND: run[DEPLOYMENT_FOUND]} if run.get(DEPLOYMENT_FOUND) else {}),
        **{name: run[name] for name in _REGISTRIES_CARRIED if name in run},
        **({LOCK_WAITS: run[LOCK_WAITS]} if run.get(LOCK_WAITS) else {}),
        **({AS_DEPLOYMENT_OF: run[AS_DEPLOYMENT_OF]} if run.get(AS_DEPLOYMENT_OF) else {}),
        **({MARKED_AT: run[MARKED_AT]} if run.get(MARKED_AT) else {}),
        **({MARKED_COUNT: run[MARKED_COUNT]} if run.get(MARKED_COUNT) else {}),
    }


def deployment_fields(run: Mapping[str, Any]) -> dict[str, Any]:
    """What the deployment's erasure by email without a source (the one job that walks the deployment's own projects,
    project_people.py ``applies`` with no workspace) says of them on its job and audit rows: ``DEPLOYMENT_WALKED``,
    true or false (a job handed over past its ``workspace_projects`` phase across the upgrade finishes with false),
    and ``DEPLOYMENT_FOUND`` once known. Nothing for any other run: a retention run, an erasure by another field or of
    one source, a workspace's own."""
    if not email_without_source(run) or run.get(WORKSPACE_FIELD):
        return {}
    found = {DEPLOYMENT_FOUND: run[DEPLOYMENT_FOUND]} if run.get(DEPLOYMENT_FOUND) else {}
    return {DEPLOYMENT_WALKED: run.get(DEPLOYMENT_WALKED) is True, PINS_WALKED: run.get(PINS_WALKED) is True, **found}


def email_without_source(run: Mapping[str, Any]) -> bool:
    """An erasure by email that is not limited to a source, the deployment's or a workspace's own: the runs that walk
    the projects (project_people.py) and the participants (participants.py)."""
    return run.get('mode') == MODE_ERASE and run.get('field') == EMAIL_FIELD and not run.get('source')


def participant_fields(run: Mapping[str, Any]) -> dict[str, Any]:
    """What an erasure by email without a source, the deployment's or a workspace's own, says of voc-participants on
    its job and audit rows (7.72.00): ``PARTICIPANTS_WALKED``, true once its ``participants`` phase ended (false for a
    job handed over past that phase across the upgrade, a run where voc-participants is not configured, or the
    deployment's run without voc-workspaces), and ``PARTICIPANTS_COMPLETE``, walked, nobody refused, no guard's
    index row left holding the address (kept after every try conflicted, no guard back: the next erasure unlists it)
    and no malformed row skipped (``participant_guards_malformed``, 7.72.03). Nothing for any other run."""
    if not email_without_source(run):
        return {}
    walked = run.get(PARTICIPANTS_WALKED) is True
    left = sum(int(run.get(counter) or 0) for counter in (NOT_ERASED_COUNTER, INDEX_KEPT_COUNTER,
                                                         GUARD_MALFORMED_COUNTER))
    return {PARTICIPANTS_WALKED: walked, PARTICIPANTS_COMPLETE: walked and not left}


def agent_memory_fields(run: Mapping[str, Any]) -> dict[str, Any]:
    """What a run that walks the agents' memory (7.84.00) says of it on its job and audit rows:
    ``AGENT_MEMORY_WALKED`` and ``AGENT_MEMORY_COMPLETE``; nothing for any other run."""
    if run.get(AGENT_MEMORY_DUE) is not True:
        return {}
    walked = run.get(AGENT_MEMORY_WALKED) is True
    return {AGENT_MEMORY_WALKED: walked,
            AGENT_MEMORY_COMPLETE: walked and not int(run.get(AGENT_MEMORY_NOT_ERASED_COUNTER) or 0)}


def board_ballots_fields(run: Mapping[str, Any]) -> dict[str, Any]:
    """What a run that walks the prioritization boards' ballots (7.170.00) says of them on its job and audit rows:
    ``BOARD_BALLOTS_WALKED``, ``BOARD_BALLOTS_COMPLETE`` (walked, no account holding the address unverified) and
    (7.526.00) ``ENGINEERING_RUNS_COMPLETE`` (walked, no engineering run naming the person left as it was because it was
    still under way, ``engineering_runs_under_way``, or held by a child run still under way,
    ``engineering_runs_held_by_child``: engineering_actors.py, in the same walk); nothing for any other
    run. From 7.499.00 to 7.525.00 such a run made the ballots' flag false too, so the panel asked for the ballots'
    rerun; each now has its own flag and step."""
    if run.get(BOARD_BALLOTS_DUE) is not True:
        return {}
    walked = run.get(BOARD_BALLOTS_WALKED) is True
    return {BOARD_BALLOTS_WALKED: walked,
            BOARD_BALLOTS_COMPLETE: walked and not int(run.get(BOARD_BALLOTS_NOT_ERASED_COUNTER) or 0),
            ENGINEERING_RUNS_COMPLETE: walked and not any(int(run.get(counter) or 0) for counter in (
                ENGINEERING_RUNS_UNDER_WAY_COUNTER, ENGINEERING_RUNS_HELD_COUNTER)),
            **({ENGINEERING_RUNS_WALKED: True} if run.get(ENGINEERING_RUNS_WALKED) is True else {})}


def _job_fields(run: Mapping[str, Any]) -> dict[str, Any]:
    """The fields of the job and audit rows that say what an erasure by email walked (``deployment_fields``,
    ``participant_fields``, ``agent_memory_fields``, ``board_ballots_fields``)."""
    return {**deployment_fields(run), **participant_fields(run), **agent_memory_fields(run),
            **board_ballots_fields(run), **registries.fields(run)}


def optional_counts(run: Mapping[str, Any]) -> dict[str, int]:
    """``{BOARD_COUNTER: n, …}``: each optional counter (``OPTIONAL_COUNTERS``) that is above 0, else none."""
    counts = {counter: int(run.get(counter) or 0) for counter in OPTIONAL_COUNTERS}
    return {counter: count for counter, count in counts.items() if count}


def note_erased_source(run: dict[str, Any], source: str) -> None:
    """Remember a source this run deleted from (the lineage pass looks up its tombstones)."""
    if source not in run['erased_sources']:
        run['erased_sources'].append(source)


def note_lineage_workspace(run: dict[str, Any], ws: str) -> None:
    """Remember a workspace whose item this run deleted, or whose board row it de-identified (7.512.00): its projects'
    artifacts may cite it (``workspace_lineage``)."""
    if run.get(LINEAGE_ALL):
        return
    listed = run.setdefault(LINEAGE_WORKSPACES, [])
    if ws in listed:
        return
    if len(listed) >= MAX_LINEAGE_WORKSPACES:
        # Past the cap the phase walks every listed workspace (lineage.py), so the list is no longer needed.
        run[LINEAGE_ALL] = True
        del run[LINEAGE_WORKSPACES]
        return
    listed.append(ws)


#: The workspaces whose Radar review this run deleted (``note_radar_workspace``): each one's own Radar version is
#: bumped after the run's deletes (handler.py), never only the deployment's.
RADAR_WORKSPACES: Final = 'radar_workspaces'


def note_radar_workspace(run: dict[str, Any], ws: str) -> None:
    """Remember a workspace whose Radar review this run deleted, once (so the list holds at most one entry per
    workspace)."""
    listed = run.setdefault(RADAR_WORKSPACES, [])
    if ws not in listed:
        listed.append(ws)


def note_unchecked_file(run: dict[str, Any], key: str) -> None:
    """List a product document (or a folder of them) the erasure could not judge (``UNCHECKED_FILES``)."""
    listed = run.setdefault(UNCHECKED_FILES, [])
    if key in listed:
        return
    if len(listed) >= MAX_REVIEW_FILES:
        run[_UNCHECKED_MORE] = True
        return
    listed.append(key)


def note_holding_run(run: dict[str, Any], run_id: str) -> None:
    """Name a live child run that held an ended engineering run the erasure reached (``HOLDING_RUNS``), once."""
    listed = run.setdefault(HOLDING_RUNS, [])
    if run_id in listed:
        return
    if len(listed) >= MAX_HOLDING_RUNS:
        run[_HOLDING_MORE] = True
        return
    listed.append(run_id)


def runs_holding(run: Mapping[str, Any]) -> dict[str, Any] | None:
    """``{count, keys, more}`` of the live child runs that held a reached run, or None when none did."""
    keys = list(run.get(HOLDING_RUNS) or [])
    if not keys:
        return None
    return {'count': len(keys), 'keys': keys, 'more': run.get(_HOLDING_MORE) is True}


def files_not_checked(run: Mapping[str, Any]) -> dict[str, Any] | None:
    """``{count, keys, more}`` of the product documents the erasure could not judge, or None when there are none."""
    keys = list(run.get(UNCHECKED_FILES) or [])
    if not keys:
        return None
    return {'count': len(keys), 'keys': keys, 'more': run.get(_UNCHECKED_MORE) is True}


def note_review_file(run: dict[str, Any], key: str) -> None:
    """List a whole-file upload that holds a deleted row but was kept (see shared/retention.py)."""
    if key in run['review_files']:
        return
    if len(run['review_files']) >= MAX_REVIEW_FILES:
        run['review_files_more'] = True
        return
    run['review_files'].append(key)


def files_needing_review(run: Mapping[str, Any]) -> dict[str, Any] | None:
    """``{count, keys, more}`` of the kept whole-file uploads, or None when there are none."""
    keys = list(run['review_files'])
    if not keys:
        return None
    return {'count': len(keys), 'keys': keys, 'more': bool(run['review_files_more'])}


def write_audit(aggregates_table: Any, run: Mapping[str, Any], status: str, error: str | None = None,
                workspaces_table: Any = None) -> None:
    """One audit row for a finished (or failed) run: mode, counts, legal basis, never the erased value. A workspace's
    job's review lists go to its own audit in ``workspaces_table`` (voc-workspaces), this row keeping their counts
    alone (review_lists.py, 8.00.00); when they cannot, this row is written and then ``ReviewListsNotRecorded``
    raised."""
    now = now_iso()
    named = (('files_needing_review', files_needing_review(run)), ('files_not_checked', files_not_checked(run)),
             (HOLDING_RUNS, runs_holding(run)))
    lists, failure = review_lists.audit_fields(workspaces_table, job_scope(run), run, status,
                                               {name: listed for name, listed in named if listed})
    item = {
        'pk': AUDIT_PK, 'sk': f"{now}#{run['run_id']}", 'run_id': run['run_id'], 'mode': run['mode'],
        'status': status, **{counter: run[counter] for counter in COUNTERS}, **optional_counts(run),
        'started_at': run['started_at'], 'finished_at': now,
        **{key: run[key] for key in _AUDIT_OPTIONAL if run.get(key)},
        **_job_fields(run), **lists,
        **({'error': error} if error else {}),
    }
    aggregates_table.put_item(Item=item)
    if failure is not None:
        raise failure


#: On a run of the migration's default as the deployment's scope (its job row's workspace in ``JOB_WORKSPACE_FIELD``,
#: shared/retention.py's), and carried at each hand-over: the marked default it runs for, reached as the deployment's
#: copy.
AS_DEPLOYMENT_OF: Final = 'as_deployment_of'


def walk_scope(run: Mapping[str, Any]) -> WorkspaceScope | None:
    """The workspace the run walks (a job of one workspace), or None for a run of the deployment's scope, a
    default's job run as the deployment's scope past the mark included (its job row stays its own: ``job_scope``),
    from the start of each invocation (its carried ``as_deployment_of``), so a failure before the setup re-drops
    ``workspace_id`` still releases the migration lock and owes the lineage as the deployment's run."""
    if run.get(AS_DEPLOYMENT_OF):
        return None
    return scope_from_message(run) if run.get(WORKSPACE_FIELD) else None


def _job_row(aggregates_table: Any, run: Mapping[str, Any]) -> tuple[Any, dict[str, str]]:
    """The table view and the key of the run's job row (shared/erasure_jobs.py)."""
    scope = job_scope(run)
    return table_view(scope, aggregates_table), job_key(str(run['job_id']), scope)


#: A job row that exists and is not finished. The claim takes only such a row, and a workspace job's finish lands
#: only on one (``queued`` too: a claim fault or the generation guard fails a job before it ran), so a duplicate
#: invoke of a completed job never turns it into failed.
_UNFINISHED_JOB: Final = 'attribute_exists(pk) AND #status IN (:queued, :running)'
#: The same condition for another writer of a job row (gone_copies.py, 7.611.00): one home.
UNFINISHED_JOB: Final = _UNFINISHED_JOB


def claim_erasure_job(aggregates_table: Any, job_id: str, scope: WorkspaceScope | None = None) -> dict[str, Any] | None:
    """The job ``job_id`` in ``scope``'s job partition (the deployment's ``JOB#erasure`` for None), marked running,
    its ``claimed_at`` now (8.00.00, G73: each invocation claims before it deletes, so a run killed before its audit row
    deletes nothing past this plus the worker's timeout, erasure_audit.py ``last_end``);
    None when it is missing or already finished. Its re-key secret is the erasure's own row's (``take_rekey_key``,
    7.538.00), never the job row's."""
    table, key = table_view(scope, aggregates_table), job_key(job_id, scope)
    try:
        response = table.update_item(
            key,
            UpdateExpression=('SET #status = :running, started_at = if_not_exists(started_at, :now), '
                              'claimed_at = :now'),
            ConditionExpression=_UNFINISHED_JOB,
            ExpressionAttributeNames={'#status': 'status'},
            ExpressionAttributeValues={':running': STATUS_RUNNING, ':queued': STATUS_QUEUED, ':now': now_iso()},
            ReturnValues='ALL_NEW',
        )
    except ClientError as e:
        if is_conditional_check_failure(e):
            return None
        raise
    return response.get('Attributes')


#: (7.538.00) An erasure's re-key secret has a row of its own beside its jobs, ``{job partition, REKEY#<erasure_id>}``
#: (the job list's and the export's ``er_`` prefix never reads it), holding the secret (``REKEY_KEY_FIELD``) and its
#: ``ttl`` only; the job row says it took one (``REKEY_TAKEN``). Every claim pushes the ``ttl`` ``REKEY_LIFETIME`` on, so
#: voc-aggregates' TTL removes a secret no job used for that long: an erasure never restarted, a job never finished.
REKEY_ROW_PREFIX: Final = 'REKEY#'
REKEY_TAKEN: Final = 'erasure_secret_taken'
REKEY_LIFETIME: Final = timedelta(days=30)
_SECRET_HEX_RE: Final = re.compile(r'\A[0-9a-f]{64}\Z')


class RekeyKeyGone(RuntimeError):
    """A job that took its erasure's re-key secret finds its row gone (voc-aggregates' TTL took it, unused for
    ``REKEY_LIFETIME``): the job fails by name, never re-keying under a new secret, which would key its +1s apart from
    those it already re-keyed. An admin starts the erasure again: its +1s re-keyed before keep their keys."""


def erasure_of(job: Mapping[str, Any]) -> str:
    """The erasure a job runs: its row's ``erasure_id`` (api/settings_handler.py, kept by a restart), or its own job id
    (a row from before 7.538.00)."""
    erasure = job.get('erasure_id')
    return erasure if isinstance(erasure, str) and ERASURE_ID_RE.match(erasure) else str(job.get('job_id') or job['sk'])


def _rekey_row(erasure_id: str, scope: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': job_partition(scope), 'sk': f'{REKEY_ROW_PREFIX}{erasure_id}'}


def take_rekey_key(aggregates_table: Any, scope: WorkspaceScope | None, job: Mapping[str, Any], now: datetime) -> str:
    """The re-key secret of the erasure ``job`` (just claimed) runs, its row's ``ttl`` pushed ``REKEY_LIFETIME`` past
    ``now``. A job that has not taken one yet makes it when none is live (32 random bytes, hex; a 7.535.00 job row's own
    ``rekey_key`` seeds it, so a job under way across the deploy keys alike), so a restart (the same erasure) takes the
    one its failed job left; then the job row says it took one. A job that took one and finds the row gone fails
    (``RekeyKeyGone``)."""
    table = table_view(scope, aggregates_table)
    key = _rekey_row(erasure_of(job), scope)
    ttl = int((now + REKEY_LIFETIME).timestamp())
    secret = _live_secret(table, key, ttl, now)
    if job.get(REKEY_TAKEN) is True:
        if secret is None:
            raise RekeyKeyGone('the erasure\'s re-key secret is gone')
        return secret
    if secret is None:
        secret = _new_secret(table, key, job, ttl, now)
    try:
        table.update_item(job_key(str(job.get('job_id') or job['sk']), scope), UpdateExpression='SET #taken = :yes',
                          ConditionExpression=_UNFINISHED_JOB,
                          ExpressionAttributeNames={'#taken': REKEY_TAKEN, '#status': 'status'},
                          ExpressionAttributeValues={':yes': True, ':queued': STATUS_QUEUED, ':running': STATUS_RUNNING})
    except ClientError as e:
        if not is_conditional_check_failure(e):
            raise   # (a job that finished meanwhile: nothing more is keyed under it)
    return secret


def _new_secret(table: Any, key: dict[str, str], job: Mapping[str, Any], ttl: int, now: datetime) -> str:
    """None live (none yet, or one past its ttl): this job's (a 7.535.00 job row's own, else 32 random bytes), put
    only while none is live, so of two first claims at once (a duplicated delivery) the second reads the first's."""
    legacy = job.get(REKEY_KEY_FIELD)
    secret = legacy if isinstance(legacy, str) and _SECRET_HEX_RE.match(legacy) else secrets.token_bytes(32).hex()
    try:
        table.update_item(key, UpdateExpression='SET #secret = :seed, #ttl = :ttl',
                          ConditionExpression='attribute_not_exists(#secret) OR #ttl <= :now',
                          ExpressionAttributeNames={'#secret': REKEY_KEY_FIELD, '#ttl': 'ttl'},
                          ExpressionAttributeValues={':seed': secret, ':ttl': ttl, ':now': int(now.timestamp())})
    except ClientError as e:
        if not is_conditional_check_failure(e):
            raise
        live = _live_secret(table, key, ttl, now)   # (another claim put one meanwhile: that one)
        if live is None:
            raise RekeyKeyGone('the erasure\'s re-key secret changed while it was taken') from e
        return live
    return secret


def _live_secret(table: Any, key: dict[str, str], ttl: int, now: datetime) -> str | None:
    """The secret at ``key``, its ``ttl`` pushed to ``ttl``, while it is live; None when there is none or it is past
    its ``ttl`` (voc-aggregates' TTL deletes some time after: such a secret is never read again)."""
    try:
        response = table.update_item(key, UpdateExpression='SET #ttl = :ttl',
                                     ConditionExpression='attribute_exists(#secret) AND #ttl > :now',
                                     ExpressionAttributeNames={'#secret': REKEY_KEY_FIELD, '#ttl': 'ttl'},
                                     ExpressionAttributeValues={':ttl': ttl, ':now': int(now.timestamp())},
                                     ReturnValues='ALL_NEW')
    except ClientError as e:
        if is_conditional_check_failure(e):
            return None
        raise
    return str(response['Attributes'][REKEY_KEY_FIELD])


def spend_rekey_key(aggregates_table: Any, run: Mapping[str, Any], now: datetime) -> None:
    """A completed job's erasure is done: its secret is REMOVEd at once and its row's ``ttl`` set to ``now``, for the
    TTL to remove the rest (an UpdateItem: voc-retention deletes nothing in the job partitions, which hold the erasure
    job rows D5 keeps). A row already gone is left so (never one made); any other fault is logged by type and left to
    the ``ttl`` (the job's outcome is written already)."""
    scope = job_scope(run)
    try:
        table_view(scope, aggregates_table).update_item(
            _rekey_row(erasure_of(run), scope), UpdateExpression='REMOVE #secret SET #ttl = :now',
            ConditionExpression='attribute_exists(pk)', ExpressionAttributeNames={'#secret': REKEY_KEY_FIELD, '#ttl': 'ttl'},
            ExpressionAttributeValues={':now': int(now.timestamp())})
    except ClientError as e:
        if not is_conditional_check_failure(e):
            logger.warning('Could not remove the erasure\'s re-key secret; its ttl removes it',
                           extra={'error_type': type(e).__name__})


def _counter_sets(run: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
    """``SET`` clauses and values for the job's moving counters: every optional one the run has moved, at 0 too (a
    participants' retry pass takes its refusals back off, 8.00.00, so a count a progress write recorded may end at 0
    and must be written so)."""
    moved = {counter: int(run.get(counter) or 0) for counter in OPTIONAL_COUNTERS if counter in run}
    counts = {**{counter: run[counter] for counter in ERASURE_JOB_COUNTERS}, **moved}
    clauses = ', '.join(f'{counter} = :{counter}' for counter in counts)
    return clauses, {f':{counter}': value for counter, value in counts.items()}


def finish_erasure_job(aggregates_table: Any, run: Mapping[str, Any], status: str, error: str | None = None, *,
                       drop_rekey_key: bool = False) -> bool:
    """Record the job's outcome and counts (the row keeps its value_hash, never the value); whether it was written.

    ``drop_rekey_key`` (the handler's, for every job it ends, completed or failed): the same write REMOVEs a 7.535.00
    job row's own re-key secret (``REKEY_KEY_FIELD``): beside ``value_hash`` anyone who could read this row and knew the
    address could rebuild a re-keyed +1's id. Since 7.538.00 no claim puts one there: the erasure's own row holds it
    (``take_rekey_key``), which a completed job spends (``spend_rekey_key``) and a failed one leaves for a restart.

    A workspace job's row (``run['workspace_id']``) is written only while it is unfinished (``_UNFINISHED_JOB``):
    when it already reads completed or failed (or is gone), the outcome is logged and dropped, nobody is told, and
    nothing is raised. The deployment's ``JOB#erasure`` is written unconditionally, as before.
    """
    clauses, values = _counter_sets(run)
    names = {'#status': 'status'}
    values.update({':status': status, ':now': now_iso()})
    expression = f'SET #status = :status, {clauses}, finished_at = :now'
    for n, (name, value) in enumerate(_job_fields(run).items()):
        expression += f', {name} = :deployment{n}'
        values[f':deployment{n}'] = value
    review = files_needing_review(run)
    if review:
        expression += ', files_needing_review = :review'
        values[':review'] = review
    unchecked = files_not_checked(run)
    if unchecked:
        expression += ', files_not_checked = :unchecked'
        values[':unchecked'] = unchecked
    holding = runs_holding(run)
    if holding:
        expression += f', {HOLDING_RUNS} = :holding'
        values[':holding'] = holding
    if error:
        expression += ', #error = :error'
        names['#error'] = 'error'
        values[':error'] = error
    # A finished job waits for nothing: a run that ended while it waited for the migration lock, or while its exports
    # phase waited for its last sweep, leaves no note.
    expression += f' REMOVE {WAITING_FOR}, {WAITING_UNTIL}'
    if drop_rekey_key:
        expression += ', #rekey'
        names['#rekey'] = REKEY_KEY_FIELD
    table, key = _job_row(aggregates_table, run)
    condition: dict[str, str] = {}
    if job_scope(run) is not None:
        condition['ConditionExpression'] = _UNFINISHED_JOB
        values.update({':queued': STATUS_QUEUED, ':running': STATUS_RUNNING})
    try:
        table.update_item(key, UpdateExpression=expression, ExpressionAttributeNames=names,
                          ExpressionAttributeValues=values, **condition)
    except ClientError as e:
        if not condition or not is_conditional_check_failure(e):
            raise
        logger.info('Erasure job already finished; its outcome is not overwritten',
                    extra={'job_id': str(run['job_id']), 'status': status})
        return False
    job_notices.notify(run.get('started_by_sub'), run['job_id'], status, job_type=ERASURE_JOB_TYPE)
    return True


def record_progress(aggregates_table: Any, run: dict[str, Any], phase: str, *, force: bool = False) -> None:
    """Write a running erasure job's counts and phase (no-op for retention runs).

    Throttled: only when the counts moved since the last write or
    ``PROGRESS_EVERY_SECONDS`` passed, so a long scan with few matches still
    shows it is alive without one write per page. ``force`` (8.00.00, G80: every hand-over, handler.py
    ``_hand_over``): written whatever the throttle says, so the next generation, which may start up to the worker's
    ``maxEventAge`` later, finds a row that moved at the hand-over (``erasure_jobs.job_stalled``).
    """
    if not run.get('job_id'):
        return
    counts = (*(run[counter] for counter in ERASURE_JOB_COUNTERS),
              *(run.get(counter) for counter in OPTIONAL_COUNTERS), phase)
    last = run.get('_progress')
    if not force and isinstance(last, tuple) and last[0] == counts \
            and time.monotonic() - last[1] < PROGRESS_EVERY_SECONDS:
        return
    clauses, values = _counter_sets(run)
    table, key = _job_row(aggregates_table, run)
    try:
        table.update_item(
            key,
            UpdateExpression=f'SET {clauses}, phase = :phase, progress_at = :now',
            ConditionExpression='#status = :running',
            ExpressionAttributeNames={'#status': 'status'},
            ExpressionAttributeValues={**values, ':phase': phase, ':now': now_iso(), ':running': STATUS_RUNNING},
        )
    except ClientError as e:
        # A row that is gone or no longer running is never recreated; the outcome write still runs.
        if not is_conditional_check_failure(e):
            raise
    run['_progress'] = (counts, time.monotonic())


#: On a running erasure job's row while it waits for the migration lock (jobs/retention/migration_hold.py).
WAITING_FOR: Final = 'waiting_for'
#: The run's hand-overs spent waiting for the migration lock, carried apart from its ``generation`` (which counts its
#: work against the runaway guard): a wait never moves the generation.
LOCK_WAITS: Final = 'lock_waits'
WAITING_FOR_MIGRATION: Final = 'migration_lock'


def note_waiting(aggregates_table: Any, run: Mapping[str, Any], *, waiting: bool) -> None:
    """Say on a running erasure job's row that it waits for the migration lock (``waiting_for``, and ``progress_at``
    moved, so an admin tells a waiting job from a stalled one), or remove that note once it holds the lock. A no-op
    for a retention run (no job row); a row gone or no longer running is left as it is."""
    update = f'SET {WAITING_FOR} = :lock, progress_at = :now' if waiting else f'REMOVE {WAITING_FOR}'
    _update_running_job(aggregates_table, run, update,
                        {':lock': WAITING_FOR_MIGRATION, ':now': now_iso()} if waiting else {})


def _update_running_job(aggregates_table: Any, run: Mapping[str, Any], update: str, values: dict[str, Any]) -> None:
    """``update`` (with ``values``) on the run's erasure job row while it is running; nothing for a retention run
    (no job row), and a row gone or no longer running is left as it is."""
    if not run.get('job_id'):
        return
    table, key = _job_row(aggregates_table, run)
    update_unless_condition_fails(table, key, UpdateExpression=update, ConditionExpression='#status = :running',
                                  ExpressionAttributeNames={'#status': 'status'},
                                  ExpressionAttributeValues={':running': STATUS_RUNNING, **values})


#: (8.00.00, FX5) On a running erasure job's row while its exports phase waits for its last sweep (exports.py step 4):
#: until when (ISO 8601, UTC), beside ``phase`` ``exports``; removed once the wait is over.
WAITING_UNTIL: Final = 'waiting_until'
#: The phase the wait belongs to (handler.py ``PHASE_EXPORTS``).
_EXPORTS_PHASE: Final = 'exports'


def note_exports_wait(aggregates_table: Any, run: Mapping[str, Any], until: datetime | None) -> None:
    """(8.00.00, FX5) Say on a running erasure job's row that its exports phase waits for its last sweep until
    ``until`` (``phase`` and ``waiting_until``, ``progress_at`` moved: an admin, and the 409 of a second start, tell a
    waiting job from a stalled one), or remove ``waiting_until`` once the wait is over (None). A no-op for a retention
    run (no job row); a row gone or no longer running is left as it is."""
    if until is None:
        _update_running_job(aggregates_table, run, f'REMOVE {WAITING_UNTIL}', {})
        return
    _update_running_job(aggregates_table, run, f'SET phase = :phase, {WAITING_UNTIL} = :until, progress_at = :now',
                        {':phase': _EXPORTS_PHASE, ':until': until.isoformat(), ':now': now_iso()})


def log_phase(run: Mapping[str, Any], phase: str) -> None:
    """(8.00.00, FX5) One INFO ``retention_phase`` line as a phase starts: the phase, the job (or run) id, the
    generation and the time since the run started (``elapsed_ms``); never a value or a hash."""
    started = parse_iso(iso_text(run.get('started_at')))
    elapsed = None if started is None else round((datetime.now(UTC) - started).total_seconds() * 1000)
    logger.info('retention_phase', extra={'phase': phase, 'job_id': run.get('job_id') or run.get('run_id'),
                                          'mode': run.get('mode'), 'generation': run.get('generation'),
                                          'elapsed_ms': elapsed})


def note_moved(aggregates_table: Any, run: Mapping[str, Any]) -> None:
    """(8.00.00, G80) Move a running erasure job's ``progress_at`` alone: a hand-over that carries the run on unchanged
    without waiting (handler.py ``_hand_over_unchanged``, the migration lock taken too late in the invocation), so its
    next generation never reads the row stale. A no-op for a retention run (no job row); a row gone or no longer
    running is left as it is."""
    _update_running_job(aggregates_table, run, 'SET progress_at = :now', {':now': now_iso()})


#: An erasure job's id (one home since 8.00.00: handler.py ``JOB_ID_RE``, lineage_reowe.py).
ERASURE_JOB_ID_RE: Final = re.compile(r'^er_[0-9a-f]{12}\Z')
#: At most this many earlier runs a replayed mark names (``erased_mark``'s ``owed_by``).
MAX_MARK_OWERS: Final = 20


def erased_mark(row: Mapping[str, Any], removed: int, run: Mapping[str, Any], *,
                erased_by: Iterable[str] = ()) -> dict[str, Any]:
    """The row's ``erased_evidence`` once ``removed`` more of its ids went (``count`` adds up over runs): this run's
    job (or run) id, its mode and the time; lineage.py, engineering_lineage.py and briefs.py mark with it. A replay of
    owed lineage (8.00.00, G76) also names the earlier jobs (or runs) whose deletions it records (``erased_by``, the
    tombstones' makers other than this run: ``owed_by``, sorted, at most ``MAX_MARK_OWERS``)."""
    previous = row.get(MARK_FIELD)
    before = previous.get('count') if isinstance(previous, Mapping) else 0
    maker = run.get('job_id') or run['run_id']
    owers = sorted({one for one in erased_by if one and one != maker})[:MAX_MARK_OWERS]
    return {
        'count': int(before or 0) + removed, 'job_id': maker,
        'mode': run['mode'], 'at': now_iso(), **({'owed_by': owers} if owers else {}),
    }

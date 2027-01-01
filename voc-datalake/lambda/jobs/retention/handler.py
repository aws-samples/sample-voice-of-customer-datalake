"""voc-retention: the opt-in per-source retention and erasure worker.

The only Lambda that deletes customer feedback (``shared/retention.py`` says
what and how), and only for a legal obligation (TENETS.md D5). Two modes:

- ``{"mode": "retention"}`` — the daily schedule (an event without ``mode``
  reads the same). Deletes items of every source whose window sets
  ``retention_days`` and whose ``date`` is older than the cutoff, under the
  window's ``retention_legal_basis`` (``shared/legal_basis.py``). The windows are the platform's retention defaults
  (``PLATFORM#retention``, shared/retention_defaults.py, since 7.133.00), never a source profile's. Nothing is
  deleted when no source has one, or when the row cannot be read; an absent or corrupt row, or one the upgrade step
  has not finished (the step has not run, or not to its end) fails the run by name, ``RetentionWindowsNotMoved``,
  which the run's alarm counts.
- ``{"mode": "erase", "job_id": "er_<12 hex>", "value": ...}`` — started by
  ``POST /settings/erasure`` (async invoke). The job row (``pk JOB#erasure``)
  holds the field, the optional source, the legal basis and the value's
  SHA-256; the value itself travels only in the invoke payload, is checked
  against that hash, and is never stored or logged. A workspace's job row is
  ``WS#{ws}#JOB#erasure`` (shared/erasure_jobs.py), the event naming that
  workspace (``workspace_id``, written only by the server from the request's
  resolved membership, shared/erasure_scope.py) and the row naming the same
  one: the run then reaches that workspace's feedback items and their copies
  only (``_named_workspace``), by author, source id, CSV row or email (by email also
  the addresses in its projects), and by a whole source (its own: default's since 7.475.00, any other workspace's
  since 7.615.00); and frees
  the workspace's one-erasure lock when it ends.

(8.00.00, G124) A third, ``{"mode": "engineering_transcripts"}``, once a day with the engineering agents: the
engineering agents' transcripts past their lifetime (365 days, ``-c engineeringTranscriptDays``) deleted, each page's
``AUDIT#delete`` row first (engineering_transcripts.py).
(8.00.00, the owner's decision of 2026-12-27) And ``{"mode": "pii_silver_rewrite", "rewrite": ...}``, asked by the
processor when an item's owed name and address check passes and redacts more: the Silver versions other changes kept
while the item was marked ``pii_check: pending`` each redacted strictly from its own text (the recheck's strict path:
Comprehend, and the model for a ``pii_llm`` source), each old version deleted, the record first (silver_redaction.py).
The processor sends it on the Silver rewrite queue, never by an invoke, and from that queue's delivery (an event of
``Records``) this worker runs that mode alone, refusing any other (rewrite_queue.py; the 8.00.00 review's cdk-iam-06).
A run walks its PHASES in order, each paged and time-budgeted:

1. ``items`` — voc-feedback. An erasure by email and a retention window reach every workspace's items too
   (``WS#{ws}#SOURCE#…``, with their objects under ``ws/{ws}/``; counted in ``deleted_workspace_items`` as
   well); an erasure by author (a display name), source id or CSV row (ids unique only within one account or
   upload) and a whole-source erasure leave them (``shared/retention.reaches_workspaces``), but for the migrating
   default's, which are the deployment's items copied (``_migration_copy``, since 7.388.00); a job that names a
   workspace reaches that workspace's items only, and walks no other phase but its Radar reviews, its feedback boards
   (by email, its request listing: 7.506.00), its projects, its participants and its board's ballots (by email),
   (its own whole-source job: default's, 7.475.00, any other's, 7.615.00) its ``raw`` sweep, its exports and its
   projects' lineage marks, and (8.00.00 per workspace: its own engineering agents; the migrating default's own job
   not before the cut-over) the agents' memory (by email) and the engineering lineage, in its own engineering scope.
   Since 7.96.00 such a job reads no Scan except in two
   fallbacks: its items are found on the workspace's own index partitions, filtered there by the Scan's own filter,
   keys only, each hit read again from the table (strongly consistent) and erased only if that row still matches
   (``item_walk.py``: by source id one Query of gsi4-by-feedback-id, else the gsi1-by-date day walk from the
   workspace's creation); it Scans only when handed over with a Scan cursor or when its workspace names no creation
   time (counted, ``workspace_item_scans``). Its ``scanned`` count is then the index hits (the rows the index's filter
   matched), not rows of the table. Every other run Scans as before;
   then ``form_tests`` — a feedback form's test responses (voc-aggregates, their own test partitions: the deployment's
   ``FEEDBACK_FORM_TEST`` and, as for items, the workspaces' ``WS#{ws}#FEEDBACK_FORM_TEST``), when the run reaches the
   ``feedback_form`` source: its retention window, an erasure by email or name, or its whole-source erasure
   (``form_tests.py``, since 7.55.00's AI review); a job that names a workspace walks that workspace's only;
   then ``quarantine`` (8.00.00, G210) — the redacted messages a plugin ingestor kept before it dropped them
   (``quarantine/`` and each workspace's ``ws/{ws}/quarantine/``, shared/quarantine.py), each one the run matches
   deleted with every version, in the scopes its items reach (``quarantine.py``), in every run;
   then (after the boards and memberships below, before the raw sweep's successor, lineage) ``exports`` — an erasure
   only, once it deleted any workspace's item or de-identified one of its memberships: that workspace's exports, a
   derived copy (``exports.py``): its export jobs marked ``erased``, its open export upload aborted, every version
   under ``ws/{ws}/exports/`` deleted and swept once more (``deleted_export_objects``);
2. ``radar`` — voc-radar (other brands' reviews), when ``RADAR_TABLE`` is set;
   then ``boards`` — an erasure by email only, when ``FEATURE_REQUESTS_TABLE`` is set:
   the person's board requests and +1s are de-identified and their raw copies deleted
   (``boards.py``); then ``members`` — an erasure by email without a source, when
   ``WORKSPACES_TABLE`` is set: the email and name on the person's workspace membership
   rows are removed (``members.py``); then ``workspace_projects`` — an erasure by email without a source, when
   ``PROJECTS_TABLE`` is set (the deployment's job walks the deployment's own projects first, since 7.48.00, then,
   with ``WORKSPACES_TABLE``, every listed workspace's; a job that names a workspace walks its own): the address is
   removed from each walked scope's reviewer comment threads, review link audiences and project ``META`` rows (since
   7.98.00 also from its prototype pins' replies, ``pins.py``), and
   the product documents that hold it are listed for review (``project_people.py``, since 7.43.00); then
   ``participants`` — the same erasures, when ``PARTICIPANTS_TABLE`` is set (since 7.72.00): the address is looked up
   in the deployment's participant guard and each listed workspace's (a workspace's own job: its own guard), and each
   person found is erased in voc-participants, their ids saved first (``participants.py``); then ``email_senders`` —
   the same erasures, when ``EMAIL_SENDERS_TABLE`` is set (the fix of TENETS.md D5's row of 7.447.00): the email inbox's
   per-sender counter rows of the address (voc-watermarks, keyed on the address's hash and the day by
   shared/email_intake_keys.py, the intake's own key), of today and the 5 days before, each deleted by its exact key,
   in the deployment's scope then each listed workspace's, the migrating default's copies among them (a workspace's own
   job: its own), with each workspace's directory rows in voc-aggregates of today and the 8 days before; counted in ``email_sender_rows_deleted``,
   no tombstone (a counter is no item, its only name the hash), and the inbox's other rows left to their ttl
   (``email_senders.py``): after the participants, with the other people phases, before the exports and the lineage
   passes, which it changes nothing for (an export never carries voc-watermarks, nothing cites a counter); then
   ``saved_links`` — the deployment's erasure by email without a source, when ``WORKSPACES_TABLE`` and
   ``PROJECTS_TABLE`` are set (7.539.00): while M3's freeze row stands and its mark names default, the address is
   removed from default's saved review link rows (``WS#{d}`` / ``MIGRATION#docshare#{id}``, kept for M4's rollback)
   as from the live links, after them (``saved_links.py``); then ``agent_memory`` —
   every erasure by email without a source (the deployment's in its scopes and every listed workspace's, 8.00.00 per
   workspace, ``engineering_scopes.py``; a workspace's own in its own),
   with ``ENGINEERING_TABLE`` and ``USER_POOL_ID`` set (the engineering agents, since 7.84.00): the address's
   verified account in the user pool, its ``sub`` saved first,
   erased from the engineering agents' memory (``agent_memory.py``); then ``board_ballots`` — every erasure by email
   without a source, the deployment's and a workspace's own, with ``USER_POOL_ID`` set (since 7.170.00): the address's
   verified account in the user pool, its ``sub`` saved first, and its prioritization ballots deleted on the
   deployment's board and every listed workspace's, or a workspace job's own board only (``board_ballots.py``), and
   (since 7.450.00, VBF-2) in each of those scopes the person taken off Radar's settings ``updated_by`` and latest
   scan ``requested_by`` (``person_fields.py``, counted in ``radar_people_fields_cleared``) and (since 7.451.00) off
   the agents' and workflows' rows that record who created, saved, paused, archived or started them
   (``agent_people_fields_cleared``; voc-agents, ``AGENTS_TABLE``, in every build), and (since 7.462.00) an agent
   that ran as them turned off and left without an owner (``agents_turned_off``), and (since 7.498.00) their name
   off a decided run's journal lines, their sub off the personas they copied (``persona_copiers_cleared``) and, the
   deployment's job, off the plans they approved (``person_walks.py``) and (since 7.499.00, with ``ENGINEERING_TABLE``)
   off the ended engineering runs they started or acted on, their sub set to the erased marker
   (``engineering_actors_cleared``; a run still under way left as it is and counted, ``engineering_runs_under_way``:
   ``engineering_actors.py``);
3. ``raw`` — whole-source erasure only (``whole_source_targets``): the deployment's job, every object version left
   under ``raw/{source}/`` and ``silver/{source}/`` (``shared/retention.delete_raw_prefix_page``), and, while the
   migration copies into default, under their copies ``ws/{d}/raw/{source}/`` and ``ws/{d}/silver/{source}/`` too
   (``_migration_copy``); a workspace's own job (default's, 7.475.00; any other's, 7.615.00), under
   ``ws/{ws}/raw/{source}/`` and ``ws/{ws}/silver/{source}/`` only. For ``s3_import`` the raw folder (or its copy) is
   listed for review, never deleted: IAM refuses it;
4. ``lineage`` — when the run deleted anything of the deployment's and ``PROJECTS_TABLE`` is set:
   the deployment's artifacts that cited a deleted item are marked, its projects found through its project registry
   (``PROJECT_IDS``, since 7.48.00; ``lineage.py``), which the review registries' backfill must have completed (its
   marker) and which must list every live project (the gap check), since 7.93.00; then ``workspace_lineage`` —
   when the run deleted a workspace's item: that workspace's artifacts that cite it, found through its project
   registry, never a Scan (``lineage.py``, since 7.43.00); then, every run's last phase (3g3-c slice 2b's review: a
   job failing closed there has made every other mark), ``engineering_lineage`` — with ``ENGINEERING_TABLE`` and
   ``AGENTS_TABLE`` set (since 7.84.00), in every erasure and a retention window that deleted an item a walked scope's
   runs may cite, by that scope's tombstones (the deployment's scopes: both eras'; 8.00.00 per workspace, the
   deployment's job then every listed workspace's own, a workspace's own job its own): the erased review ids leave the
   engineering runs' ``META`` and the issues' run claims (``engineering_lineage.py``).

Each deleted item first gets a tombstone (``copies.py``); its kept Silver versions
(``silver/{source}/{feedback_id}/``) are deleted with it (``shared/retention.delete_item``), and so are a deployment
item's objects' copies in the migrating default (``_migration_copy``). Before the Lambda's
budget runs out, or once a phase has read ``MAX_PAGES`` pages, the worker re-invokes itself with its phase, the
phase's scan cursor and its running state (``runs.py``). A scan that answers with the cursor it was read from
fails the run (``CursorStuck``) rather than reading the same page again. Deletes are idempotent, so a
duplicate delivery or an overlapping daily run only repeats no-ops. Every
finished run (and every failure) writes one audit row (``pk AUDIT#retention``).

The deployment's review registries (since 7.93.00, projects 3g-d2): every run that names no workspace and can delete or replay, with
``PROJECTS_TABLE`` set, starts with the ``registries`` phase (``registries.py``: the backfill's marker, then the gap
check, bounded and handed over like the other phases), whose result is the run's (``review_registries`` on its rows).
The deployment's erasure by email without a source fails there, by name, before it deletes anything (its people walk
cannot be owed: the address is not stored). Every other run deletes as usual, and without complete registries it OWES
its deployment ``lineage`` pass (one durable row, ``JOB#retention`` / ``LINEAGE_OWED``), which the next run with
complete registries replays, whether it deleted anything or not, then clears. The marker is read again at each
invocation's start, so an ``--unmark`` during a run is seen. A failure an admin fixes outside the job
(``registries.NeedsAnAdmin``) puts what to do on the job's and audit rows beside its name, fixed text that quotes
nothing of the erasure; a failed run and a run that owes print the alarm's EMF line (``RetentionRunFailed``,
``RetentionLineageOwed``; shared/ops_alerts.py).

A deployment-wide run (an erasure that names no workspace, the retention window) runs as the deployment; each step it
takes inside one workspace is attributed to that workspace for its log lines (``workspaces.inside``, since 7.84.00).
Since 7.316.00 it holds the migration lock from its first step to its last (migration_hold.py: taken before the
first phase of each invocation, renewed at each hand-over, released at the finish); while another holder has it, the
run waits, bounded, and hands over unchanged (``waiting``), failing (named) only past ``MAX_LOCK_WAITS``; one that takes
it too late in its invocation hands over holding it (``continued``); a daily window that cannot take it in its first
invocation (it marks the lock wanted and tries as an erasure does, 7.612.00) completes having run nothing
(``skipped: migration_lock`` on its audit row). Since 7.461.00, once it holds
the lock, an erasure that names no workspace and stays the deployment's (by author, ``source_id``, ``csv_row_id``, a
whole source) after M3's mark and the opening of writes fails, named (``DeploymentMoved``), at each invocation; an
erasure by email and the daily window run as before. Since 7.469.00 a job naming the marked
default by those fields runs as the deployment's scope with default as its copy
(``_as_the_deployment``): the route past the move.

Env: ``FEEDBACK_TABLE``, ``AGGREGATES_TABLE``, ``RAW_DATA_BUCKET``, ``RADAR_TABLE``, ``PROJECTS_TABLE``,
``FEATURE_REQUESTS_TABLE``, ``WORKSPACES_TABLE``, ``PARTICIPANTS_TABLE``, ``USER_POOL_ID`` (every build since
7.170.00), ``AGENTS_TABLE`` (every build since 7.451.00), ``EMAIL_SENDERS_TABLE`` (every build since 7.473.00:
voc-watermarks, where the email inbox's sender rows are, named for the one use this worker has of it rather than
``WATERMARKS_TABLE``, which the ingestors and their tests set for their watermarks; without it the ``email_senders``
phase does not apply); with the engineering agents also ``ENGINEERING_TABLE`` and (7.582.00)
``ENGINEERING_WORKSPACE_BUCKET``, voc-eng-workspace, whose reached runs' objects an erasure by email deletes
(engineering_objects.py).
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Mapping, Sequence
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar, Final, NoReturn

from boto3.dynamodb.conditions import ConditionBase
from botocore.exceptions import BotoCoreError, ClientError

from jobs.retention import (
    accounts,
    agent_memory,
    board_ballots,
    board_raw_gone,
    boards,
    brief_backfill,
    briefs,
    email_senders,
    engineering_actors,
    engineering_lineage,
    engineering_objects,
    engineering_transcripts,
    erasure_audit,
    exports,
    form_tests,
    gone_copies,
    item_walk,
    layout_backfills,
    lineage,
    lineage_jobs,
    lineage_reowe,
    members,
    migration_hold,
    orphan_uploads,
    participants,
    person_own_data,
    project_people,
    quarantine,
    radar_walk,
    registries,
    review_backfill,
    rewrite_queue,
    room_ballots,
    saved_links,
    silver_history,
    silver_redaction,
    support_audit_ids,
    voice_scratch,
    workspaces,
)
from jobs.retention import directory as directory_lookup
from jobs.retention.copies import ItemDeleter, write_tombstones
from jobs.retention.runs import (
    AGENT_MEMORY_DUE,
    AS_DEPLOYMENT_OF,
    BOARD_BALLOTS_DUE,
    ERASURE_JOB_ID_RE,
    JOB_WORKSPACE_FIELD,
    LOCK_WAITS,
    MODE_ERASE,
    MODE_RETENTION,
    RADAR_WORKSPACES,
    WORKSPACE_LINEAGE_PASSED,
    carried_state,
    claim_erasure_job,
    erasure_of,
    finish_erasure_job,
    job_scope,
    log_phase,
    new_run,
    note_exports_wait,
    note_moved,
    note_review_file,
    note_waiting,
    optional_counts,
    record_progress,
    spend_rekey_key,
    take_rekey_key,
    walk_scope,
    write_audit,
)
from shared import erased_addresses, retention
from shared.aws import (
    get_cognito_idp_client,
    get_dynamodb_client,
    get_dynamodb_resource,
    get_lambda_client,
    get_s3_client,
    invoke_lambda_async,
)
from shared.data_version import bump_data_version, bump_radar_version
from shared.digests import sha256_hex
from shared.erasure_jobs import job_stalled, refresh_workspace_lock, release_workspace_lock
from shared.invocation_cost import instrumented_handler
from shared.jobs import has_time_left
from shared.legal_basis import legal_basis_or_legacy
from shared.logging import logger, metrics
from shared.migration_freeze import deployment_frozen
from shared.migration_mark import FaultyGuard, MalformedMark, deployment_moved, mark_names_without_a_guard
from shared.platform_workspaces import (
    active_default,
    guard_default,
    is_migrations_default,
    marks_the_default,
    migrating_default,
)
from shared.retention import (
    BALLOT_FIELD,
    BOARD_COUNTER,
    SOURCE_FIELD,
    STORE_FEEDBACK,
    STORE_RADAR,
    UNSCOPED_ROW_COUNTER,
    WORKSPACE_ERASE_FIELDS,
    WORKSPACE_ITEM_COUNTER,
    WORKSPACE_RADAR_COUNTER,
    reaches_workspaces,
)
from shared.retention_defaults import STATE_STRIPPED, RetentionDefaultsMissing, load_windows
from shared.scheduled_runs import RunRow, deployment_run
from shared.source_erasure import refresh_source_lock, release_source_lock
from shared.source_profiles import SOURCE_ID_RE
from shared.timestamps import now_iso
from shared.warm_init import warm_at_init
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, message_scope, scope_from_message

# Bundled beside `shared/` (no sys.path shim); tests import `jobs.retention.handler`.
(FEEDBACK_TABLE, AGGREGATES_TABLE, RAW_DATA_BUCKET, RADAR_TABLE, PROJECTS_TABLE, FEATURE_REQUESTS_TABLE,
 WORKSPACES_TABLE, PARTICIPANTS_TABLE, ENGINEERING_TABLE, AGENTS_TABLE, USER_POOL_ID, EMAIL_SENDERS_TABLE) = (
    os.environ.get(name, '')
    for name in ('FEEDBACK_TABLE', 'AGGREGATES_TABLE', 'RAW_DATA_BUCKET', 'RADAR_TABLE', 'PROJECTS_TABLE',
                 'FEATURE_REQUESTS_TABLE', 'WORKSPACES_TABLE', 'PARTICIPANTS_TABLE', 'ENGINEERING_TABLE',
                 'AGENTS_TABLE', 'USER_POOL_ID', 'EMAIL_SENDERS_TABLE'))
#: (8.00.00, G120 and G79) voc-users-api, by name: the erased person's accounts are deleted there (accounts.py).
USERS_FUNCTION: Final = os.environ.get('USERS_FUNCTION', '')
#: (7.582.00) voc-eng-workspace, with the engineering agents: its reached runs' objects (engineering_objects.py).
ENGINEERING_WORKSPACE_BUCKET: Final = os.environ.get(engineering_objects.BUCKET_ENV, '')
#: (the owner's "Fix it first", 12-13) With the voice personas: the lineage passes reach the voice sessions' scratch
#: in the raw bucket (voice_scratch.py).
VOICE_SCRATCH_ERASURE: Final = os.environ.get(voice_scratch.ENABLED_ENV, '') == '1'
#: (8.00.00, W7b) voc-conversations and voc-memory: an erasure by email deletes the person's own conversations and
#: personal memories (person_own_data.py).
CONVERSATIONS_TABLE: Final = os.environ.get('CONVERSATIONS_TABLE', '')
MEMORY_TABLE: Final = os.environ.get('MEMORY_TABLE', '')
#: (8.00.00, G75) voc-jobs: the lineage passes rewrite a persona job's result citing an erased id (lineage_jobs.py).
JOBS_TABLE: Final = os.environ.get('JOBS_TABLE', '')

JOB_ID_RE: Final = ERASURE_JOB_ID_RE
STATUS_COMPLETED: Final = 'completed'
STATUS_FAILED: Final = 'failed'
PHASE_REGISTRIES: Final = registries.PHASE
PHASE_BRIEF_CITATIONS: Final = brief_backfill.PHASE
PHASE_REVIEW_CITATIONS: Final = review_backfill.PHASE
PHASE_ITEMS: Final = 'items'
PHASE_FORM_TESTS: Final = 'form_tests'
PHASE_QUARANTINE: Final = quarantine.PHASE
PHASE_EXPORTS: Final = 'exports'
PHASE_RADAR: Final = 'radar'
PHASE_BOARDS: Final = 'boards'
PHASE_MEMBERS: Final = 'members'
PHASE_RAW: Final = 'raw'
#: (8.00.00, G92) a whole-source erasure's uploads no item points at, after the raw sweep (orphan_uploads.py)
PHASE_ORPHAN_UPLOADS: Final = orphan_uploads.PHASE
PHASE_LINEAGE: Final = 'lineage'
PHASE_WORKSPACE_PROJECTS: Final = project_people.STORE_PROJECTS
PHASE_WORKSPACE_LINEAGE: Final = 'workspace_lineage'
PHASE_PARTICIPANTS: Final = participants.STORE_PARTICIPANTS
PHASE_EMAIL_SENDERS: Final = 'email_senders'
PHASE_SAVED_LINKS: Final = 'saved_links'
PHASE_AGENT_MEMORY: Final = 'agent_memory'
PHASE_BOARD_BALLOTS: Final = 'board_ballots'
#: (8.00.00, G85) An erasure by ``ballot_id``: a room vote's anonymous ballots (room_ballots.py).
PHASE_ROOM_BALLOTS: Final = 'room_ballots'
#: (8.00.00, G120 and G79) The deployment's erasure by email: the person's accounts, through the users API.
PHASE_ACCOUNTS: Final = 'accounts'
#: (8.00.00, G104) An erasure by email: the +1 delete records that kept the address's derived id.
PHASE_SUPPORT_AUDIT_IDS: Final = 'support_audit_ids'
PHASE_ENGINEERING_LINEAGE: Final = 'engineering_lineage'
#: (8.00.00, G97) Printed (registries.py ``emit``) each time a page skips rows under a ``WS#`` key naming no workspace:
#: the ``retention-runs`` alarm sums it (shared/ops_alerts.py ``RETENTION_ALARM_METRICS``).
UNSCOPED_ROWS_METRIC: Final = 'RetentionUnscopedRowsSkipped'
_PHASE_STORES: Final = {PHASE_ITEMS: STORE_FEEDBACK, PHASE_RADAR: STORE_RADAR}

PAGE_SIZE: Final = 100
# Hand over to a fresh invocation when less than this remains of the budget.
TIME_RESERVE_MS: Final = 60 * 1000
#: The longest one invocation can run: the function's timeout (lib/stacks/retention-worker.ts, Lambda's 15-minute
#: cap), so a window's run row (shared/scheduled_runs.py) stops counting by then even if the invocation died.
RUN_DEADLINE: Final = timedelta(minutes=15)
# A runaway guard: a chain this long means something is wrong (the table would
# have to hold millions of matching items); it stops and fails loudly instead.
MAX_GENERATIONS: Final = 500
# An event handed over while the run waited for the migration lock (``_hand_over_unchanged``).
WAITED: Final = 'waited_for_migration'
# The most hand-overs one run spends waiting for the migration lock (each about 13 minutes: at least 17 days), counted
# apart from MAX_GENERATIONS: past it the run fails, named, and an admin runs it again.
MAX_LOCK_WAITS: Final = 2000
# The most pages one phase reads in one invocation (a million rows scanned at PAGE_SIZE): past it the phase hands
# over exactly as when the time runs low, so every loop of the walk is finite whatever the clock says. A store whose
# pages come back in under 84 ms reaches it before the clock (14 minutes of budget): one more hand-over per million
# rows, the same reads. With MAX_GENERATIONS a run stops (fails) past 500 million rows scanned.
MAX_PAGES: Final = 10_000

_AWS_ERRORS: Final = (ClientError, BotoCoreError)


def _aws_call_of(error: BaseException) -> dict[str, str]:
    """A ``ClientError``'s error code and API operation, for the failure log (7.610.00): AWS's own fixed names
    (``AccessDenied``, ``GetItem``), never its message, which can quote a key or a value. Nothing for any other error."""
    if not isinstance(error, ClientError):
        return {}
    code = error.response.get('Error', {}).get('Code')
    return {'error_code': str(code or 'unknown'), 'operation': str(error.operation_name or 'unknown')}

# The scan filter of one store (shared.retention.STORE_*), built once per invocation by the mode's setup; its
# keyword ``copy``, the migrating default whose copied items a deployment's erasure reaches too (``_migration_copy``).
Filters = Callable[..., ConditionBase]
# The invocation's clock: whether there is still room for one more slice before handing over.
TimeLeft = Callable[[], bool]


@dataclass
class Walk:
    """One invocation's tables, clients, state and clock, handed to every phase.

    ``time_left`` is the one budget clock every phase reads (``_lambda_clock`` in the Lambda); ``clock`` the wall
    clock a walk of the workspace listing stamps its start and its re-walk passes with (workspaces.py); ``context``
    names the function a hand-over re-invokes.
    """

    tables: dict[str, Any]
    context: Any
    event: dict[str, Any]
    run: dict[str, Any]
    #: The store scans' filters; None for a run that scans no store (``owed_only``).
    filters: Filters | None
    s3: Any
    time_left: TimeLeft
    clock: Callable[[], datetime] = workspaces.utc_now
    #: A retention window that retains nothing but replays owed lineage (7.93.00): its registries and lineage phases.
    owed_only: bool = False
    #: Whether this invocation read the review registries' marker already (``_recheck_marker``, 7.93.00).
    marker_read: bool = False

    @property
    def aggregates(self) -> Any:
        return self.tables['aggregates']


def _start_layout_backfills(tables: Mapping[str, Any], context: Any) -> None:
    """(8.00.00, G113) What every daily window starts first, retaining anything or not: the layout backfills
    (layout_backfills.py: the counters' ``ws_counter`` and the plans' registry) while a mark is missing, so no operator
    step stands between an upgrade and a complete workspace export or hard delete. Best effort, as the citation walks'
    start: logged, the next window starts it again."""
    layout_backfills.start_if_pending(tables, lambda payload: invoke_lambda_async(context.function_name, payload))


def _start_citation_walks(tables: Mapping[str, Any], context: Any) -> None:
    """What a window with nothing to retain starts on its own: the briefs' citation index backfill while it is not
    done (brief_backfill.py) and (W7b item 6, with voc-conversations) the conversations' and memories' citation index,
    daily (review_backfill.py ``MODE``). Best effort: a start that fails is logged and the window goes on (the next
    window starts it again; every run of the deployment's scope walks both too)."""
    brief_backfill.start_if_pending(tables['aggregates'],
                                    lambda payload: invoke_lambda_async(context.function_name, payload))
    if review_backfill.STORE_CONVERSATIONS not in tables:
        return
    try:
        review_backfill.start_alone(lambda payload: invoke_lambda_async(context.function_name, payload),
                                    workspaces.utc_now)
    except _AWS_ERRORS as error:
        logger.warning('Could not start the review citations walk', extra={'error_type': type(error).__name__})


def _lambda_clock(context: Any) -> TimeLeft:
    """The Lambda's own clock: more than ``TIME_RESERVE_MS`` of the invocation's budget remain."""
    return lambda: has_time_left(context, TIME_RESERVE_MS)


def _tables() -> dict[str, Any]:
    dynamodb = get_dynamodb_resource()
    tables = {STORE_FEEDBACK: dynamodb.Table(FEEDBACK_TABLE), 'aggregates': dynamodb.Table(AGGREGATES_TABLE)}
    for name, table_name in ((STORE_RADAR, RADAR_TABLE), ('projects', PROJECTS_TABLE),
                             (boards.STORE_BOARDS, FEATURE_REQUESTS_TABLE),
                             (members.STORE_MEMBERS, WORKSPACES_TABLE),
                             (participants.STORE_PARTICIPANTS, PARTICIPANTS_TABLE),
                             # The email inbox's per-sender rows (an erasure by email, email_senders.py).
                             (email_senders.STORE_WATERMARKS, EMAIL_SENDERS_TABLE),
                             # voc-engineering with the engineering agents (7.84.00; on by default, absent under
                             # -c engineeringAgents=false); voc-agents in every
                             # build (7.451.00: the people fields; the engineering phases need both).
                             (engineering_lineage.STORE_ENGINEERING, ENGINEERING_TABLE),
                             (engineering_lineage.STORE_AGENTS, AGENTS_TABLE),
                             # (8.00.00, W7b) an erasure by email deletes the person's own conversations and their
                             # personal memories, in person_own_data.py
                             (person_own_data.STORE_CONVERSATIONS, CONVERSATIONS_TABLE),
                             (person_own_data.STORE_MEMORY, MEMORY_TABLE),
                             (lineage_jobs.STORE_JOBS, JOBS_TABLE)):
        if table_name:
            tables[name] = dynamodb.Table(table_name)
    return tables


# ============================================
# Run setup (one per mode)
# ============================================

class DeploymentMoved(registries.NeedsAnAdmin):
    """An erasure that names no workspace and stays the deployment's (by author, ``source_id``, ``csv_row_id``, or a
    whole source: shared/retention.py ``reaches_workspaces`` false), run after M3's mark and the opening of writes
    (shared/migration_mark.py ``deployment_moved``): it fails, named, before that invocation reads or deletes
    anything (a resume keeps what earlier invocations did). Run past that point it would miss default's copies of the deployment's data (the reach past the mark ends at the opening:
    shared/platform_workspaces.py ``migrating_default``) and could reach default's own data (D8). Checked at each
    invocation, so one queued under the freeze and run after the opening is refused too. An erasure by email (it
    reaches every workspace, and alone walks the deployment-only phases) and a daily window (the platform's, over every
    workspace) run as before."""

    what_to_do: ClassVar[str] = ('the deployment has moved into its default workspace and writes are open: start an '
                                 "erasure by author, source_id or csv_row_id again naming the default workspace (it "
                                 "reaches the deployment's originals too); a whole-source erasure past the move "
                                 "names the default workspace and reaches default's own keys (the deployment's "
                                 'originals stay until the cleanup: docs/source-policies.md); an erasure by email '
                                 'still runs as before')


def _refuse_past_the_move(tables: dict[str, Any], run: dict[str, Any]) -> None:
    """``DeploymentMoved`` when the run is an erasure it refuses: of the deployment's scope (it holds the migration
    lock), by a field that stays the deployment's, once ``deployment_moved`` holds on voc-workspaces (when the worker
    names it: with none, no migration ever ran here). The cheap tests first, so a window or an erasure by email reads
    nothing more."""
    if run.get('mode') != MODE_ERASE or not migration_hold.holds(run) or reaches_workspaces(str(run.get('field'))):
        return
    if run.get(AS_DEPLOYMENT_OF):   # default's own job, run as the deployment's scope: the route past the move
        return
    listing = tables.get(members.STORE_MEMBERS)
    if listing is not None and deployment_moved(listing):
        raise DeploymentMoved


class CutOverUnderway(registries.NeedsAnAdmin):
    """Default's own whole-source job (7.475.00) run inside M3's cut-over: a freeze row stands (with M3's mark or
    without), so the deployment's whole-source job and M3's delta may still reach default's
    copies under locks this job never takes. It fails, named, before anything is read or deleted
    (``_named_workspace``), and frees default's lock as every failed job does."""

    what_to_do: ClassVar[str] = ('the deployment is moving into the default workspace: start the whole-source erasure '
                                 'again once the cut-over has ended and writes are open')


class RetentionWindowsNotMoved(registries.NeedsAnAdmin):
    """The platform's retention defaults are absent or corrupt (7.133.00): the run fails by name before it reads or
    deletes anything, never taking "no row" for "no window"."""

    what_to_do: ClassVar[str] = ('the retention windows have not moved to the platform yet, or their move has not '
                                 'finished: run scripts/retention/move_windows.py --apply (docs/deployment.md), then '
                                 'the run again')


def _retention_setup(aggregates_table: Any, run: dict[str, Any]) -> Filters | None:
    """The scan filters for today's retention run, or None when nothing is retained. The windows and their bases
    are the platform's (shared/retention_defaults.py, 7.133.00), read strongly consistent; an absent or corrupt row
    fails the run (``RetentionWindowsNotMoved``), and so does a row the upgrade step has not finished (``written``):
    until its strip, a release rolled back meanwhile could have changed the profiles' copy, and the step rewrites the
    row from it, so the run deletes only under the row that is the one copy (``stripped``)."""
    try:
        windows = load_windows(aggregates_table, state=STATE_STRIPPED)
    except RetentionDefaultsMissing as e:
        raise RetentionWindowsNotMoved from e
    cutoffs = retention.retention_cutoffs(list(windows.values()), datetime.now(UTC).date())
    if not cutoffs:
        return None
    run['cutoffs'] = cutoffs
    # Each retained source's basis; a window saved before 6.00.00 reads "not recorded".
    run['legal_bases'] = {source: legal_basis_or_legacy(windows[source].get('retention_legal_basis'))
                          for source in cutoffs}
    # A window reaches every workspace's items already, default's copies among them: the copy changes nothing here.
    return lambda store, copy=None: retention.retention_filter(cutoffs, store)  # noqa: ARG005 - the walk's keyword


class DefaultJobBegunBeforeTheMark(registries.NeedsAnAdmin):
    """A job naming the migration's default that began as default's own walk before M3's mark and resumes after it
    (7.469.00): it fails, named, rather than complete having missed the deployment's originals of default's copies;
    started again, its first invocation runs as the deployment's scope (``_as_the_deployment``)."""

    what_to_do: ClassVar[str] = ('the deployment moved into this default workspace while the erasure ran: start it '
                                 "again; it then reaches the deployment's originals of default's copies too")


#: The fields whose job naming the marked default runs as the deployment's scope (``_as_the_deployment``). Not a
#: whole source (``SOURCE_FIELD``), though it stays the deployment's too: default's own whole-source job (7.475.00)
#: keeps its own walk, default's lock alone and its own folders alone; nor an erasure by email.
REVERSE_REACH_FIELDS: Final = frozenset({'author', 'source_id', 'csv_row_id'})


def _as_the_deployment(run: dict[str, Any], scope: WorkspaceScope, workspaces: Any) -> bool:
    """7.469.00 (the reverse reach, the Mac's 08:51 (A)): past M3's mark, a job naming the marked default by author,
    ``source_id`` or ``csv_row_id`` (``REVERSE_REACH_FIELDS``: fields that stay the deployment's, shared/retention.py
    ``reaches_workspaces`` false, a whole source excepted) runs as the deployment's scope, with default as its copy,
    so it reaches the deployment's old keys (the originals of default's copies, until M4's cleanup) as well as
    default's own items, under the migration lock,
    exempt from the refusal past the move (``DeploymentMoved``: it names default). An erasure by email keeps its own
    walk: as the deployment it would reach every workspace, and the deployment's own erasure by email already reaches
    every copy and original. Its job row stays default's (runs.py ``JOB_WORKSPACE_FIELD``); the run drops
    ``workspace_id``. Decided at its first invocation and carried (``AS_DEPLOYMENT_OF``); one that began as default's
    own walk before the mark and resumes after it fails, named (``DefaultJobBegunBeforeTheMark``). With no
    voc-workspaces named, no migration ran: unchanged."""
    carried = run.get(AS_DEPLOYMENT_OF)
    if carried is not None and carried != scope.ws:
        raise ValueError("The run's carried scope names another workspace than its job")
    if str(run.get('field')) not in REVERSE_REACH_FIELDS or workspaces is None:
        if carried is not None:
            raise ValueError('The run was carried as the deployment for a field that never runs so')
        # an erasure by email keeps its own walk (run as the deployment it would reach every workspace), and so does
        # default's own whole-source job (7.475.00: default's lock alone, its own folders alone)
        return False
    # read at each invocation (a carried flag alone selects nothing). 7.483.00: only the slug guard's default can run
    # as the deployment (a mark naming any other workspace never lets it reach the deployment's own items); for that
    # default the mark is read strictly, so a malformed one, or one naming another workspace, fails the job, named
    # (MalformedMark), never read as no mark, which would walk default only and miss the originals
    guard = guard_default(workspaces)
    if guard is None:
        # 7.496.00: no guard naming a workspace while the mark names this one is the guard's fault (nothing removes
        # or rewrites it), so default's own job stops, named, never walking default only; any other workspace's job
        # is not concerned. The mark is read strictly here (voc-lead's carry review): a malformed one as well is the
        # double fault (GuardAndMarkFaulty), where nothing tells which workspace is default, so every job by these
        # fields stops, named, rather than one of them walking default only
        if mark_names_without_a_guard(workspaces) == scope.ws:
            raise FaultyGuard('the slug guard names no workspace while the cut-over mark names this one')
        as_deployment = False
    else:
        as_deployment = guard == scope.ws and marks_the_default(workspaces, scope.ws)
    if carried and not as_deployment:
        raise ValueError('The run was carried as the deployment of a workspace no mark names')
    if as_deployment and not carried and run['generation'] > 0:
        # begun as default's own walk before the mark: it would end having missed the deployment's originals
        raise DefaultJobBegunBeforeTheMark
    if as_deployment:
        run[JOB_WORKSPACE_FIELD] = scope.ws
        run[AS_DEPLOYMENT_OF] = scope.ws
        run.pop(WORKSPACE_FIELD, None)
    return as_deployment


class JobStalled(registries.NeedsAnAdmin):
    """(8.00.00, G80) A hand-over of an erasure job (generation 1 or more) whose job row has not moved for
    ``STALE_AFTER`` (shared/erasure_jobs.py ``job_stalled``): every hand-over moves it and the worker drops an event
    older than its ``maxEventAge`` (40 minutes), so the chain died or its event ran late, and its locks (the source's,
    the workspace's, the export locks) may have been taken over by a new job. The invocation runs nothing more than
    its claim and ends the job failed, by name (the export's rule: shared/export_jobs.py ``claim_generation``)."""

    what_to_do: ClassVar[str] = ('the erasure stopped moving for an hour (its hand-over was dropped or ran late) and '
                                 'its locks may be another job\'s now: start it again (a restart continues it)')


def _refuse_stalled(job: Mapping[str, Any], run: Mapping[str, Any]) -> None:
    """``JobStalled`` for a hand-over whose just-claimed job row (its claim moves no ``progress_at``) reads an hour old;
    a first invocation (generation 0) never does: it is the row's first move. A row with no readable stamp is not
    ended on that alone (``undated_stalled``)."""
    if run['generation'] > 0 and job_stalled(job, datetime.now(UTC), undated_stalled=False):
        raise JobStalled


def _erase_setup(aggregates_table: Any, event: dict[str, Any], run: dict[str, Any],
                 workspaces: Any = None) -> Filters | None:
    """The scan filters for an erasure job, or None when the job cannot (or need not) run."""
    job_id, value = event.get('job_id'), event.get('value')
    if not isinstance(job_id, str) or not JOB_ID_RE.match(job_id) or not isinstance(value, str) or not value:
        logger.error('Erasure event without a valid job_id and value')
        return None
    refused, partition = message_scope(event)
    if refused:
        logger.error('Erasure event whose workspace_id names no workspace', extra={'job_id': job_id})
        return None
    # A workspace job's id and partition are already on the run (``_workspace_job``, before any read); the
    # deployment's job_id only after a successful claim, as before (a claim fault then fails no row).
    job = claim_erasure_job(aggregates_table, job_id, partition)
    if job is None:
        logger.info('Erasure job is missing or already finished', extra={'job_id': job_id})
        return None
    run.update(job_id=job_id, field=job.get('field'), source=job.get('source') or None,
               value_hash=job.get('value_hash'), legal_basis=legal_basis_or_legacy(job.get('legal_basis')),
               started_by_sub=job.get('started_by_sub'))
    if job.get('value_hash') != sha256_hex(value):
        raise ValueError('The erasure value does not match the job')
    _refuse_stalled(job, run)
    _note_address(aggregates_table, job, value, run)
    scope = _named_workspace(job, workspaces, aggregates_table)
    if (scope.ws if scope else None) != (partition.ws if partition else None):
        raise ValueError('The job row names another workspace than its partition')
    # The erasure's own secret (7.538.00: its row beside the job's, runs.py ``take_rekey_key``, the same for a restart),
    # taken at each claim of a job checked above that re-keys (below), its ttl pushed on: the key of each re-keyed +1's new id (boards.py
    # ``erasure_key_id``). In this invocation's memory only: no hand-over event, audit row or answer carries it. A job
    # whose secret is gone fails here by name (``RekeyKeyGone``). Only an erasure that re-keys +1s takes one
    # (``boards.applies``, 7.544.00): the others never run the boards phase, its one reader.
    run['erasure_id'] = erasure_of(job)
    run[retention.REKEY_KEY_FIELD] = (take_rekey_key(aggregates_table, partition, job, datetime.now(UTC))
                                      if boards.applies(run) else None)
    if scope is None and run.get(AS_DEPLOYMENT_OF):
        raise ValueError("The deployment's own job was carried as a default's")   # only a default's job flips
    if scope is not None and _as_the_deployment(run, scope, workspaces):
        if run['generation'] == 0:
            # default's exports closed at its start, as any job of one workspace's are, before anything is read
            exports.note_workspace(run, scope, aggregates_table)
        scope = None   # the deployment's filter: its items, and default's as the copy (``_migration_copy``)
    if scope is not None and run['generation'] == 0:
        # A job of one workspace closes its exports at its start (the lock, every export marked erased), before
        # anything is read or deleted; the `exports` phase sweeps them and frees the lock (exports.py).
        exports.note_workspace(run, scope, aggregates_table)
    if run['field'] == SOURCE_FIELD:
        _check_whole_source(run['source'], value)
    field, source = str(job.get('field')), run['source']
    return lambda store, copy=None: retention.erase_filter(field, value, source, store, scope, copy)


def _note_address(aggregates_table: Any, job: Mapping[str, Any], value: str, run: dict[str, Any]) -> None:
    """(8.00.00, G72) The address as the erasure matches it, hashed, on the run: an earlier erasure of it typed in
    another case is the same person's (erasure_audit.py); kept on the audit rows, never the value. (REVIEW-3
    retention-01) And, for each later invocation that claimed the job, before it deletes anything, its ``alive`` row in
    the erased addresses' record (its start is generation 0's, ``write_started``), so a run killed later stops counting
    for plans approved a bounded time after (shared/erased_addresses.py ``LIVENESS``)."""
    address = erasure_audit.address_hash(job.get('field'), value)
    if address is not None:
        run[erasure_audit.ADDRESS_HASH] = address
    if run['generation'] > 0:
        erasure_audit.record_address(aggregates_table, run, erased_addresses.ALIVE, now_iso())


def _workspace_job(event: dict[str, Any], run: dict[str, Any]) -> None:
    """A workspace erasure's job id and partition on the run from the start of the invocation (before the
    generation guard and the claim), so every failure path, ``MAX_GENERATIONS`` included, marks the workspace's own
    row failed and frees its lock. Only for a well-formed job id and a valid workspace (``message_scope``); the
    deployment's job keeps its order (``_erase_setup``)."""
    job_id = event.get('job_id')
    refused, partition = message_scope(event)
    if refused or partition is None or not isinstance(job_id, str) or not JOB_ID_RE.match(job_id):
        return
    run['job_id'] = job_id
    run[WORKSPACE_FIELD] = partition.ws


def _named_workspace(job: dict[str, Any], listing: Any = None, aggregates: Any = None) -> WorkspaceScope | None:
    """The one workspace the job ROW names (``workspace_id``), or None for a job of the deployment.

    The settings API writes it from the request's resolved membership (shared/erasure_scope.py ``scoped_job_row``),
    never from a body, in that workspace's own job partition, and names the same workspace on the invoke event
    (``workspace_payload``) so the worker finds the row; the event alone never makes a job (the row must exist in
    that partition) and the row must name the same workspace (``_erase_setup``). A field that is there but not a
    workspace id fails the job (ValueError) before anything is read: never run deployment-wide instead. A whole-source
    job naming a workspace other than default erases that workspace's own source (7.615.00, the owner's "yes only in
    the workspace not in default"): its walk, its folders and its exports are the named workspace's alone, so the
    cut-over, which moves the deployment into default, never reaches it. One naming default (the slug's guard names it,
    in any state, or M2's create-default record does: ``_names_default``) may name the migration's own ``default``
    alone, once it is its own (7.475.00): the slug's holder while ``active`` (``active_default`` of ``listing``,
    voc-workspaces) and the workspace M2's create-default made (``is_migrations_default`` of ``aggregates``), each read
    again here, and only once the cut-over is over
    (no freeze row stands, which for the active holder also means ``migrating_default`` answers none; a check the
    route leaves to this one: while default migrates, and from M3's mark to the freeze's lift, the deployment's
    whole-source job and M3's delta still reach default's copies, holding the source and migration locks this job never takes: ``CutOverUnderway``). The
    two never run side by side because the cut-over only moves forward: M3 freezes only while default migrates and
    no mark is set (scripts/workspaces/migrate_cutover.py, ``test_a_mark_already_set_refuses_the_freeze``), so a slice
    that freezes again after the mark must take the migration lock here. Any other, or a table missing to check it
    with, fails the job the same way; so does a whole-source job of any workspace with no table to tell default
    apart.
    """
    if WORKSPACE_FIELD not in job:
        return None
    scope = scope_from_message(job)
    field = job.get('field')
    if field == SOURCE_FIELD:
        if listing is None or aggregates is None:
            raise ValueError('A whole-source erasure in a workspace needs the tables that tell default apart')
        if not _names_default(scope.ws, listing, aggregates):
            return scope
        if active_default(listing) != scope.ws or not is_migrations_default(aggregates, scope.ws):
            raise ValueError('A whole-source erasure names default alone, once it is active')
        # Past the holder's check ``migrating_default`` answers default only with the mark AND the freeze row, so the
        # freeze row alone decides the cut-over (platform_workspaces.py).
        if deployment_frozen(listing):
            raise CutOverUnderway
        return scope
    if field not in WORKSPACE_ERASE_FIELDS and field != BALLOT_FIELD:
        raise ValueError('This erasure cannot name a workspace')
    return scope


def _names_default(ws: str, listing: Any, aggregates: Any) -> bool:
    """Whether ``ws`` is default by either of its marks, whatever its state: the ``default`` slug's guard names it
    (``guard_default``: migrating, active or deleting alike, so a default mid-migration is never taken for another
    workspace) or M2's create-default record does (``is_migrations_default``). Its whole-source job then keeps
    7.475.00's checks (``_named_workspace``); any other workspace's is its own (7.615.00). Both marks missing at once
    for the migration's default (no guard row and no recorded create) would take its job down the other path: it
    still reaches ``ws/{d}/`` alone, but unchecked against the cut-over; two faults, which nothing writes."""
    return guard_default(listing) == ws or is_migrations_default(aggregates, ws)


def _check_whole_source(source: object, value: str) -> None:
    """A whole-source job names the invoked source, and it is a source id (defence in depth).

    The settings route already insists on both; a job row written any other way
    must not turn into an erasure of something else.
    """
    if source != value or not SOURCE_ID_RE.match(value):
        raise ValueError('The whole-source erasure does not name one valid source')


# ============================================
# Hand-over and the source lock
# ============================================

def _hand_over(walk: Walk, phase: str, cursor: dict | None) -> dict:
    run = walk.run
    _whole_source_lock_call(walk.aggregates, run, refresh_source_lock, 'renew')
    _workspace_lock_call(walk.aggregates, run, refresh_workspace_lock, 'renew')
    _renew_export_locks(walk.aggregates, run)
    migration_hold.renew(walk.aggregates, run)
    # (8.00.00, G80) The job row moves at every hand-over, whatever the progress throttle says, so the next generation
    # (at most the worker's maxEventAge later) never reads it stale (``_refuse_stalled``).
    record_progress(walk.aggregates, run, phase, force=True)
    payload = {**walk.event, 'mode': run['mode'], 'phase': phase, 'cursor': cursor, 'run': carried_state(run)}
    invoke_lambda_async(walk.context.function_name, payload)
    return {'status': 'continued', 'run_id': run['run_id']}


def _hand_over_unchanged(aggregates_table: Any, context: Any, event: dict[str, Any], run: dict[str, Any], *,
                         waiting: bool) -> dict:
    """Hand over before the first phase, unchanged (the same phase and cursor, the generation unmoved), for the
    migration lock (migration_hold.py): ``waiting`` while another holder has it, or holding it, taken too late in the
    invocation to start a page. Its own locks are renewed as at any hand-over: a whole-source job's, and the export
    locks of the workspaces it still has to clear, and a default's job's own lock when it runs as the deployment's
    scope (7.469.00; any other workspace's job never takes the migration lock).

    Only a wait is counted (``LOCK_WAITS``, never one of the run's ``MAX_GENERATIONS``, which count its work: past
    ``MAX_LOCK_WAITS`` the run fails, ``migration_hold.WaitedTooLong``, named, as any failure) and puts the waiting
    note on the job row, which the next invocation removes once it holds the lock (``WAITED``)."""
    waits = int(run.get(LOCK_WAITS) or 0) + (1 if waiting else 0)
    if waits > MAX_LOCK_WAITS:
        raise migration_hold.WaitedTooLong
    _whole_source_lock_call(aggregates_table, run, refresh_source_lock, 'renew')
    _renew_export_locks(aggregates_table, run)
    # 7.469.00: a default's job run as the deployment's scope waits for the migration lock too; its own
    # one-erasure lock (default's, through job_scope) stays renewed while it waits
    _workspace_lock_call(aggregates_table, run, refresh_workspace_lock, 'renew')
    if waiting:
        note_waiting(aggregates_table, run, waiting=True)
    else:
        note_moved(aggregates_table, run)   # (8.00.00, G80: a hand-over moves the job row, a wait's note does too)
    carried = {**carried_state(run), 'generation': run['generation'], **({LOCK_WAITS: waits} if waits else {})}
    payload = {**event, 'mode': run['mode'], **({WAITED: True} if waiting else {}), 'run': carried}
    invoke_lambda_async(context.function_name, payload)
    return {'status': 'waiting' if waiting else 'continued', 'run_id': run['run_id']}


def _renew_export_locks(aggregates_table: Any, run: dict[str, Any]) -> None:
    """Re-close the exports of every workspace the run still has to clear (``exports.renew``: each export lock
    renewed, any export that slipped in marked erased); best effort, as the other locks: a failure is logged, and
    the ``exports`` phase closes them again before it sweeps."""
    try:
        exports.renew(run, aggregates_table)
    except _AWS_ERRORS as e:
        logger.warning('Could not renew the workspace export locks', extra={'error_type': type(e).__name__})


def _workspace_lock_call(aggregates_table: Any, run: dict[str, Any],
                         operation: Callable[[Any, WorkspaceScope, str, datetime], None], action: str) -> None:
    """Renew or release a workspace job's lock (one live erasure per workspace, shared/erasure_jobs.py); best
    effort, as the source lock (``_whole_source_lock_call``): a stale lock frees itself after ``STALE_AFTER``."""
    scope = job_scope(run)
    if not run.get('job_id') or scope is None:
        return
    try:
        operation(aggregates_table, scope, str(run['job_id']), datetime.now(UTC))
    except _AWS_ERRORS as e:
        logger.warning('Could not update the workspace erasure lock',
                       extra={'action': action, 'error_type': type(e).__name__})


def _whole_source_lock_call(aggregates_table: Any, run: dict[str, Any],
                            operation: Callable[[Any, str, str, datetime], None], action: str) -> None:
    """Renew or release a whole-source erasure run's source lock (shared/source_erasure.py); best effort.

    At a hand-over (``refresh_source_lock``) a missed renewal only lets the
    lock read as stale sooner, and the live-job check still sees this job's
    ``progress_at``. At the finish (``release_source_lock``) a failed release
    must not fail the invocation: the job already reads completed, the audit
    row would be lost, and the lock goes stale after ``STALE_AFTER`` anyway.
    A workspace's own whole-source job (default's since 7.475.00, any other's since 7.615.00) holds its
    one-live-erasure lock, never the source lock.
    """
    if not (run.get('job_id') and run.get('field') == SOURCE_FIELD and run.get('source')) or job_scope(run):
        return
    try:
        operation(aggregates_table, str(run['source']), str(run['job_id']), datetime.now(UTC))
    except _AWS_ERRORS as e:
        logger.warning('Could not update the source erasure lock',
                       extra={'action': action, 'error_type': type(e).__name__})


# ============================================
# Phases
# ============================================

def _scan_page(table: Any, condition: ConditionBase, cursor: dict | None) -> dict:
    kwargs: dict[str, Any] = {'Limit': PAGE_SIZE, 'FilterExpression': condition}
    if cursor:
        kwargs['ExclusiveStartKey'] = cursor
    return table.scan(**kwargs)


@dataclass(frozen=True)
class _Resume:
    """A page left unfinished when the time ran out: resume the scan from ``cursor`` (None = the start)."""

    cursor: dict | None


def _walk(walk: Walk, phase: str, cursor: dict | None, scan: Callable[[dict | None], dict],
          handle: Callable[[dict, dict | None], _Resume | None]) -> dict | None:
    """The paged, time-budgeted loop every scanning phase shares; a hand-over result, or None when done.

    ``scan(cursor)`` reads one page; ``handle(page, cursor)`` works through it and
    returns ``_Resume`` when the time ran out mid-page. The cursor is checkpointed
    across self re-invocations. At most ``MAX_PAGES`` pages, then a hand-over at the next one. A page whose
    ``LastEvaluatedKey`` is the cursor it was read from stops the run (``CursorStuck``) before it is handled, so it
    is never worked through twice; a longer cycle (A, B, A) is bounded by the page cap.
    """
    for _page in range(MAX_PAGES):
        page = scan(cursor)
        following = page.get('LastEvaluatedKey') or None
        if following is not None and following == cursor:
            _cursor_stuck(phase)
        resume = handle(page, cursor)
        if resume is not None:
            return _hand_over(walk, phase, resume.cursor)
        record_progress(walk.aggregates, walk.run, phase)
        if following is None:
            return None
        cursor = following
        if not walk.time_left():
            return _hand_over(walk, phase, cursor)
    return _page_cap(walk, phase, cursor)


class CursorStuck(RuntimeError):
    """A scan answered with the cursor it was read from: the walk would read that page forever."""


def _cursor_stuck(phase: str) -> NoReturn:
    """Stop the run: it fails and is audited like any other failure (``_run``). The cursor is a row key (it may
    name a person), so only the phase is logged."""
    logger.error('Retention scan returned the cursor it started from; stopping the run', extra={'phase': phase})
    raise CursorStuck(phase)


def _page_cap(walk: Walk, phase: str, cursor: dict | None) -> dict:
    """The phase read ``MAX_PAGES`` pages in this invocation: hand over from ``cursor``, as when the time runs low."""
    logger.warning('Retention phase read its page cap in one invocation; handing over',
                   extra={'phase': phase, 'pages': MAX_PAGES})
    return _hand_over(walk, phase, cursor)


def _table_position(_page: dict, item: dict) -> dict:
    """A Scan's cursor right after ``item``: its table key."""
    return {'pk': item['pk'], 'sk': item['sk']}


def _erase_pages(walk: Walk, phase: str, cursor: dict | None, scan: Callable[[dict | None], dict],
                 tombstones: Callable[[list[dict]], None], erase: Callable[[dict], None],
                 position: Callable[[dict, dict], dict] = _table_position) -> dict | None:
    """Per page: every match's tombstone first, then each match erased, until the time runs low. ``position(page,
    item)``: the cursor right after an erased item (a Scan's table key; a workspace job's index walk names its own,
    item_walk.py)."""

    def handle(page: dict, start: dict | None) -> _Resume | None:
        walk.run['scanned'] += int(page.get('ScannedCount', 0))
        items = page.get('Items', [])
        tombstones(items)
        done = start
        for item in items:
            if not walk.time_left():
                # After the last erased item (this page's start when none was).
                return _Resume(done)
            erase(item)
            done = position(page, item)
        return None

    return _walk(walk, phase, cursor, scan, handle)


def _without_unscoped_rows(run: dict[str, Any], page: dict) -> dict:
    """A page without the rows whose partition starts ``WS#`` but names no workspace.

    Such a row is never deleted, nor changed, as the deployment's (``shared/retention.item_scope``). Every run skips
    it, the daily retention run and (8.00.00, G97) an erasure alike, so one bad row never fails every erasure that
    matches it: counted on the job and audit rows (``UNSCOPED_ROW_COUNTER``, possibly more than once across a
    hand-over: above 0 is what matters), logged by count only, and printed as ``UNSCOPED_ROWS_METRIC``, which the
    ``retention-runs`` alarm sums (shared/ops_alerts.py), so an operator finds and removes the row (the runbook,
    docs/source-policies.md). The items, Radar and boards phases read their pages through it.
    """
    items = page.get('Items', [])
    kept = [item for item in items if not _unscoped(item)]
    skipped = len(items) - len(kept)
    if not skipped:
        return page
    run[UNSCOPED_ROW_COUNTER] = int(run.get(UNSCOPED_ROW_COUNTER) or 0) + skipped
    registries.emit(UNSCOPED_ROWS_METRIC, 'unscoped_row')
    logger.warning('Retention skipped rows whose WS# partition names no workspace', extra={'rows': skipped})
    return {**page, 'Items': kept}


def _only_in_workspace(ws: str, page: dict) -> None:
    """Defence in depth for a job that names workspace ``ws``: every matched row of the page is that workspace's (its
    ``pk``), checked before any tombstone is written; any other row fails the job (ValueError), nothing deleted."""
    for item in page.get('Items', []):
        scope = retention.item_scope(item)
        if scope is None or scope.ws != ws:
            raise ValueError('A matched row is outside the named workspace')


def _unscoped(item: dict) -> bool:
    try:
        retention.item_scope(item)
    except ValueError:
        return True
    return False


def _walk_store(walk: Walk, phase: str, cursor: dict | None) -> dict | None:
    """Tombstone, then delete, every match of the phase's store from ``cursor`` on; a hand-over or None."""
    store = _PHASE_STORES[phase]
    if walk.filters is None:
        # An owed-only run's phases are ``registries`` and ``lineage`` (``_phases``): never a store's.
        raise RuntimeError(f'a run that replays owed lineage only scanned {store}')
    copy = _migration_copy(walk)
    # The copy only when one migrates: a filter built for one store alone (no copy to reach) is called as it was.
    condition = walk.filters(store) if copy is None else walk.filters(store, copy=copy)
    table, run = walk.tables[store], walk.run
    named = run.get('workspace_id')
    # (8.00.00, G95) An erasure by a field a correction can replace also reaches the kept Silver versions that alone
    # hold the value (silver_history.py): their items come back beside the matches, and only the matches are erased.
    history = silver_history.for_run(run, str(walk.event.get('value') or ''), walk.s3, RAW_DATA_BUCKET,
                                     walk.aggregates, _named_scope(walk) if named else None,
                                     copy) if store == STORE_FEEDBACK else None
    if history is not None:
        condition = condition | history.candidates()
    # (8.00.00, G91) the erased value, for the whole files it rewrites (file_rewrite.py; never stored or logged)
    deleter = ItemDeleter(run, walk.s3, RAW_DATA_BUCKET, walk.tables, copy, value=str(walk.event.get('value') or ''))
    def tombstones(items: list[dict]) -> None:
        write_tombstones(walk.aggregates, run, items, store)

    def erase(item: dict) -> None:
        # Inside the item's workspace (a deployment-wide run's workspace item, a workspace's Radar review too since
        # 7.336.00's R1): its lines are that workspace's.
        with workspaces.inside(retention.item_scope(item)):
            deleter.delete(item, store)

    # 7.96.00: a job that names a workspace reads that workspace's index partitions, filtered there, keys only, each
    # hit re-read (item_walk.py); it Scans only when handed over with a Scan cursor or its workspace names no creation time.
    indexed = _workspace_index_walk(walk, cursor, history) if named and store == STORE_FEEDBACK else None
    if indexed is not None:
        def walk_page(at: dict | None) -> dict:
            page = _without_unscoped_rows(run, indexed.page(at))
            _only_in_workspace(str(named), page)
            return page

        return _erase_pages(walk, phase, cursor, walk_page, tombstones, erase, indexed.position)
    if named and store == STORE_RADAR:
        # R2 (7.337.00): its own Radar reviews by its owner list, never a Scan of voc-radar (radar_walk.py).
        owned = radar_walk.owned_review_pages(table, _named_scope(walk), condition, PAGE_SIZE)

        def owned_page(at: dict | None) -> dict:
            page = _without_unscoped_rows(run, owned(at))
            _only_in_workspace(str(named), page)
            return page

        return _erase_pages(walk, phase, cursor, owned_page, tombstones, erase)

    def scan(at: dict | None) -> dict:
        page = _without_unscoped_rows(run, _scan_page(table, condition, at))
        if named:
            # Before the Silver split (G95), which erases a candidate's kept versions: the whole page is checked, the
            # candidates with the matches, so a row outside the workspace fails the job before anything is erased.
            _only_in_workspace(str(named), page)
        if history is not None:
            page = history.split(page)
        return page

    return _erase_pages(walk, phase, cursor, scan, tombstones, erase)


def _named_scope(walk: Walk) -> WorkspaceScope:
    """The scope of a job that names a workspace."""
    scope = walk_scope(walk.run)
    if scope is None:
        raise RuntimeError('a job that names a workspace has no workspace scope')
    return scope


def _workspace_index_walk(walk: Walk, cursor: dict | None,
                          history: silver_history.SilverHistory | None = None) -> item_walk.IndexWalk | None:
    """A workspace job's index read of its items from ``cursor`` (item_walk.py ``index_walk``; with ``history``, its
    kept Silver versions' candidates too, 8.00.00), or None to Scan."""
    scope = _named_scope(walk)
    return item_walk.index_walk(walk.run, str(walk.event.get('value') or ''), walk.tables[STORE_FEEDBACK],
                                walk.tables.get(members.STORE_MEMBERS), scope, cursor,
                                walk.clock().astimezone(UTC).date(), PAGE_SIZE, history)


def _migration_copy(walk: Walk) -> WorkspaceScope | None:
    """The migration's default whose object copy holds the deployment's ``raw/`` and ``silver/`` objects at the same
    keys (shared/retention.py ``migration_copy_key``; shared/platform_workspaces.py ``migrating_default``: while
    default is migrating, or once M3's mark names it while the freeze row stands, up to the opening of writes; up to
    four strongly consistent reads, a failed one raises), so a run of the deployment's scope deletes those copies with
    the deployment's own; None for a job that names a workspace (it never reaches the deployment's objects), with no
    voc-workspaces named, or when no default is migrating or marked under the freeze (from the opening of writes the
    same prefixes in default hold its own objects too, which a deployment-scope erasure never reaches: D8). A read that fails raises, a missing table's too
    (never read as no default: an erasure that left default's copies would end completed). Read once a phase's
    invocation: a deployment run holds the migration lock from its first step to its last, so default cannot be
    created meanwhile."""
    listing = walk.tables.get(members.STORE_MEMBERS)
    if walk.run.get('workspace_id') or listing is None:
        return None
    if walk.run.get(AS_DEPLOYMENT_OF):   # 7.469.00: default's own job run as the deployment's scope past the mark
        return scope_from_message({WORKSPACE_FIELD: walk.run[AS_DEPLOYMENT_OF]})
    ws = migrating_default(listing)
    return None if ws is None else scope_from_message({WORKSPACE_FIELD: ws})


@dataclass(frozen=True)
class WholeSourceTarget:
    """One place a whole-source erasure's raw phase empties: ``scope`` (None: the deployment's keys), the object
    ``prefixes`` it deletes under, and the ``listed`` ones it may never delete (IAM keeps them: each listed for review
    when it holds a file)."""

    scope: WorkspaceScope | None
    prefixes: tuple[str, ...]
    listed: tuple[str, ...] = ()


def whole_source_targets(run: Mapping[str, Any], copy: WorkspaceScope | None) -> tuple[WholeSourceTarget, ...]:
    """Where a whole-source job's raw phase sweeps (7.475.00's seam). The deployment's job: ``raw/{s}/`` and
    ``silver/{s}/``, and, while the migration copies into default (``copy``), their copies there (for the source
    ``s3_import``, the copy of ``raw/s3_import/`` listed, never deleted). A job named for a workspace
    (``_named_workspace``: default's, 7.475.00; any other's, 7.615.00): its own ``ws/{ws}/raw/{s}/`` and
    ``ws/{ws}/silver/{s}/`` only (for ``s3_import``, ``ws/{ws}/raw/s3_import/`` listed). It holds its workspace's lock
    alone, no deployment lock (the source lock, the migration lock): default's runs only once the cut-over is over
    (``_named_workspace``), so it never runs beside the deployment's whole-source job or M3's delta, which hold them
    and reach default's keys; another workspace's keys are never theirs, so its job runs whenever. A reach to the
    deployment's keys (the reverse reach) must take those locks first. Empty for a source that is no source id."""
    source = str(run.get('source') or '')
    raw_prefix, silver_prefix = retention.raw_source_prefix(source), retention.silver_source_prefix(source)
    if raw_prefix is None or silver_prefix is None:
        return ()
    named = job_scope(run)
    if named is not None:
        return (_copies_target(named, (raw_prefix, silver_prefix)),)
    targets = [WholeSourceTarget(None, (raw_prefix, silver_prefix))]
    if copy is not None:
        targets.append(_copies_target(copy, (raw_prefix, silver_prefix)))
    return tuple(targets)


def _copies_target(scope: WorkspaceScope, prefixes: tuple[str, ...]) -> WholeSourceTarget:
    """``prefixes`` (the deployment's ``raw/``/``silver/`` folders) at their keys under ``scope``'s own root
    (``migration_copy_key``: the same key below ``ws/{ws}/``), the ones IAM keeps listed instead."""
    deleted: list[str] = []
    listed: list[str] = []
    for prefix in prefixes:
        copied = retention.migration_copy_key(prefix, scope)
        if copied is None:
            continue
        (listed if retention.copy_kept_by_iam(copied, scope) else deleted).append(copied)
    return WholeSourceTarget(scope, tuple(deleted), tuple(listed))


def _sweep_raw(walk: Walk, _cursor: dict | None) -> dict | None:
    """A whole-source erasure's raw phase: every object left under each of its targets' prefixes
    (``whole_source_targets``), each prefix IAM keeps listed for review, never deleted.

    The per-item archives and kept Silver versions went with their items; this
    removes what no item points at any more (an archive whose item failed
    processing, an older copy). Each page lists from the start of the prefix
    (what was listed is gone), so a hand-over carries no cursor. At most ``MAX_PAGES`` pages a prefix, then a
    hand-over.
    """
    if not RAW_DATA_BUCKET:
        return None
    targets = whole_source_targets(walk.run, _migration_copy(walk))
    for target in targets:
        for kept in target.listed:
            # An S3 import's originals' folder: the worker may never delete under it (IAM), so it is listed.
            if retention.holds_files(walk.s3, RAW_DATA_BUCKET, kept):
                note_review_file(walk.run, kept)
    for target in targets:
        for prefix in target.prefixes:
            handed_over = _sweep_prefix(walk, prefix)
            if handed_over is not None:
                return handed_over
    return None


def _sweep_prefix(walk: Walk, prefix: str) -> dict | None:
    """Delete every object version under ``prefix``, page by page; a hand-over result, or None once it is empty."""
    for _page in range(MAX_PAGES):
        if not walk.time_left():
            return _hand_over(walk, PHASE_RAW, None)
        objects, more = retention.delete_raw_prefix_page(walk.s3, RAW_DATA_BUCKET, prefix)
        walk.run['deleted_objects'] += objects
        record_progress(walk.aggregates, walk.run, PHASE_RAW)
        if not more:
            return None
    return _page_cap(walk, PHASE_RAW, None)


def _erase_from_boards(walk: Walk, cursor: dict | None) -> dict | None:
    """Tombstone, then de-identify, every board request and +1 of the erased email (``boards.py``): the deployment's
    job by its Scan (every place's rows), a job that names a workspace by that workspace's listing alone (7.506.00)."""
    table, value = walk.tables[boards.STORE_BOARDS], str(walk.event.get('value') or '')
    # (8.00.00, G65) by email, or by name (``boards.NAME_FIELD``: the deployment's own boards and default's copy)
    field = str(walk.run.get('field') or boards.ERASE_FIELD)
    copy = _migration_copy(walk)
    if cursor is None:
        # (8.00.00, G82) first the sweep rows of its scopes still pending (a route's invoke that never ran, an
        # erasure's crash guard): a deleted or late row's raw copies go before this erasure walks the boards
        swept = board_raw_gone.drain(
            walk.tables, walk.s3, RAW_DATA_BUCKET,
            board_raw_gone.erasure_scopes(walk_scope(walk.run), walk.tables.get(members.STORE_MEMBERS)), copy)
        walk.run['deleted_objects'] = int(walk.run.get('deleted_objects') or 0) + swept
    eraser = boards.BoardEraser(walk.run, walk.tables, walk.s3, RAW_DATA_BUCKET, value, copy, field)
    if walk.run.get('workspace_id'):
        place = _named_scope(walk)
        return _erase_pages(walk, PHASE_BOARDS, cursor,
                            lambda at: _without_unscoped_rows(walk.run,
                                                              boards.workspace_page(table, place, value, at, field)),
                            eraser.tombstones, eraser.erase, boards.listing_position)
    # (8.00.00, G97) A row under a WS# key naming no workspace is skipped and counted, never failing the job.
    return _erase_pages(walk, PHASE_BOARDS, cursor,
                        lambda at: _without_unscoped_rows(walk.run, boards.scan_page(table, value, at, field, copy)),
                        eraser.tombstones, eraser.erase)


def _replace_support_audit_ids(walk: Walk, cursor: dict | None) -> dict | None:
    """Replace the email-derived id each +1 delete record of the erased address kept (``support_audit_ids.py``)."""
    replacer = support_audit_ids.SupportAuditIds(walk.run, walk.tables, str(walk.event.get('value') or ''))
    return _step_walk(walk, PHASE_SUPPORT_AUDIT_IDS, cursor, replacer.step)


def _erase_from_members(walk: Walk, cursor: dict | None) -> dict | None:
    """Tombstone, then de-identify, every workspace membership row of the erased email (``members.py``)."""
    table, value = walk.tables[members.STORE_MEMBERS], str(walk.event.get('value') or '')
    eraser = members.MemberEraser(walk.run, walk.tables)
    if members.applies_by_name(walk.run):
        # (8.00.00, G65) a workspace's own erasure by name: its own memberships of that name
        place = _named_scope(walk)
        return _erase_pages(walk, PHASE_MEMBERS, cursor, lambda at: members.name_page(table, place, value, at),
                            eraser.tombstones, eraser.erase)
    return _erase_pages(walk, PHASE_MEMBERS, cursor, lambda at: members.scan_page(table, value, at),
                        eraser.tombstones, eraser.erase)


def _erase_form_tests(walk: Walk, cursor: dict | None) -> dict | None:
    """Tombstone, then delete, every test response of a feedback form the run matches, partition by partition
    (``form_tests.py``); nothing, not even a read, for a run that reaches none."""
    matches = form_tests.row_matcher(walk.run, str(walk.event.get('value') or ''))
    if matches is None:
        return None
    eraser = form_tests.FormTestEraser(walk.run, walk.tables, matches, walk.clock, members.STORE_MEMBERS)
    return _step_walk(walk, PHASE_FORM_TESTS, cursor, eraser.step)


def _erase_quarantine(walk: Walk, cursor: dict | None) -> dict | None:
    """Delete the quarantined messages the run reaches (``quarantine.py``), one listing page a step; nothing for a run
    without the raw bucket."""
    eraser = quarantine.QuarantineEraser(walk.run, walk.tables, walk.s3, RAW_DATA_BUCKET,
                                         str(walk.event.get('value') or ''), clock=walk.clock)
    return _step_walk(walk, PHASE_QUARANTINE, cursor, eraser.step)


def _erase_exports(walk: Walk, _cursor: dict | None) -> dict | None:
    """The exports of every workspace the erasure reached: marked erased, open uploads aborted, every version of
    their objects deleted (exports.py, TENETS.md D5). Each step is idempotent, so a hand-over resumes with none."""
    if not RAW_DATA_BUCKET:
        return None
    done = exports.clear(walk.run, walk.s3, RAW_DATA_BUCKET, walk.aggregates, walk.time_left,
                         lambda until: note_exports_wait(walk.aggregates, walk.run, until))
    record_progress(walk.aggregates, walk.run, PHASE_EXPORTS)
    return None if done else _hand_over(walk, PHASE_EXPORTS, None)


def _mark_lineage(walk: Walk, cursor: dict | None) -> dict | None:
    """Mark the deployment's artifacts that cited a deleted item (``lineage.deployment_step``: its projects by Query,
    since 7.48.00), step by step; a workspace's rows are the ``workspace_lineage`` phase's. Once the pass ended, what an
    earlier run owed and this one replayed is cleared (registries.py ``clear_owed``, 7.93.00)."""
    projects = walk.tables['projects']
    voice = _voice_scratch(walk)
    handed_over = _step_walk(walk, PHASE_LINEAGE, cursor,
                             lambda at: lineage.deployment_step(projects, walk.aggregates, walk.run, at, voice,
                                                                jobs_table=walk.tables.get(lineage_jobs.STORE_JOBS)))
    if handed_over is None:
        registries.clear_owed(walk.aggregates, walk.run)
        walk.run[registries.LINEAGE_DONE] = True
    return handed_over


def _check_registries(walk: Walk, cursor: dict | None) -> dict | None:
    """The ``registries`` phase (registries.py ``step``: the marker, then the gap check, one page a step), first in
    every run that names no workspace and can delete or replay; then the deployment's erasure by email requires its
    result. Resumed with a cursor, it reads the marker again first (round 2, R2-4): an ``--unmark`` between two
    invocations ends the phase with ``not_backfilled`` before anything is deleted."""
    projects = walk.tables['projects']
    if cursor is not None and not walk.marker_read:
        walk.marker_read = True
        if not registries.marker_present(projects):
            walk.run[registries.RESULT] = registries.REGISTRIES_NOT_BACKFILLED
            _require_for_people(walk)
            return None
    handed_over = _step_walk(walk, PHASE_REGISTRIES, cursor, lambda at: registries.step(projects, walk.run, at))
    if handed_over is None:
        walk.marker_read = True
        _require_for_people(walk)
    return handed_over


def _walks_deployment_people(walk: Walk) -> bool:
    """The deployment's erasure by email without a source: its walk of the deployment's projects is the erasure."""
    return project_people.applies(walk.run, walk.tables) and not walk.run.get('workspace_id')


def _require_for_people(walk: Walk) -> None:
    """The deployment's erasure by email cannot be owed (the address is not stored): without complete registries it
    fails by name; what it already deleted (an ``--unmark`` between two invocations) owes its lineage marks first."""
    run = walk.run
    if not _walks_deployment_people(walk) or run.get(registries.RESULT) == registries.REGISTRIES_COMPLETE:
        return
    if _deleted_anything(run):
        registries.owe(walk.aggregates, run)
    raise registries.refusal(run.get(registries.RESULT))


def _recheck_marker(walk: Walk) -> None:
    """The backfill's marker read again at an invocation's start (7.93.00, review round 2: an ``--unmark`` during a run
    is seen), once an invocation; a run handed over from before 7.93.00 (no result yet) takes the marker alone."""
    if walk.marker_read:
        return
    walk.marker_read = True
    run = walk.run
    present = registries.marker_present(walk.tables['projects'])
    if run.get(registries.RESULT) is None:
        run[registries.RESULT] = registries.REGISTRIES_COMPLETE if present else registries.REGISTRIES_NOT_BACKFILLED
    elif not present:
        run[registries.RESULT] = registries.REGISTRIES_NOT_BACKFILLED


def _people_walk_ahead(phases: list[str], resumed: str, cursor: dict | None) -> bool:
    """Whether the deployment's people walk is still ahead of this invocation (a phase before ``workspace_projects``,
    or that phase before its ``deployment_done``)."""
    if PHASE_WORKSPACE_PROJECTS not in phases or resumed not in phases:
        return False
    if resumed == PHASE_WORKSPACE_PROJECTS:
        return (cursor or {}).get(project_people.DEPLOYMENT_DONE) is not True
    return phases.index(resumed) < phases.index(PHASE_WORKSPACE_PROJECTS)


def _lineage_due(walk: Walk, cursor: dict | None) -> bool:
    """Whether the deployment's lineage pass runs now (7.93.00): only with complete registries, and then when the run
    deleted anything or an earlier run owes it a pass (registries.py ``load_owed``); without them, a run that deleted
    anything owes the pass instead (``owe``), and walks on."""
    run = walk.run
    _recheck_marker(walk)
    if run.get(registries.RESULT) != registries.REGISTRIES_COMPLETE:
        if run.get(registries.LINEAGE_OWED) is not True:
            if _deleted_anything(run) or run.get(registries.OWED_SOURCES):
                registries.owe(walk.aggregates, run)
            elif registries.owes(walk.aggregates):
                # Nothing of its own owed, but it cannot replay what is (round 2, R2-3): it says so all the same.
                registries.note_owed(run)
        return False
    if cursor is not None:
        return True
    registries.load_owed(walk.aggregates, run)
    return _deleted_anything(run) or bool(run.get(registries.OWED_SOURCES))


def _step_walk(walk: Walk, phase: str, cursor: dict | None, step: Callable[[dict | None], dict | None]) -> dict | None:
    """The time-budgeted loop of a phase made of steps (shared/project_walk.py: one Query page each, with its writes):
    ``step(cursor)`` gives the next step's cursor, None when the phase is done. A hand-over between two steps carries
    the cursor; at most ``MAX_PAGES`` steps an invocation, then a hand-over, as ``_walk``."""
    for _page in range(MAX_PAGES):
        cursor = step(cursor)
        record_progress(walk.aggregates, walk.run, phase)
        if cursor is None:
            return None
        if not walk.time_left():
            return _hand_over(walk, phase, cursor)
    return _page_cap(walk, phase, cursor)


def _mark_workspace_lineage(walk: Walk, cursor: dict | None) -> dict | None:
    """Mark the workspaces' artifacts that cite an erased item or board request (``lineage.workspace_step``)."""
    projects = walk.tables['projects']
    listing = walk.tables.get(members.STORE_MEMBERS)
    voice = _voice_scratch(walk)
    return _step_walk(walk, PHASE_WORKSPACE_LINEAGE, cursor,
                      lambda at: lineage.workspace_step(projects, walk.aggregates, walk.run, at, listing, walk.clock,
                                                        voice, jobs_table=walk.tables.get(lineage_jobs.STORE_JOBS)))


def _voice_scratch(walk: Walk) -> voice_scratch.VoiceScratch | None:
    """The voice scratch's erasure the lineage passes take (voice_scratch.py), with the voice personas only."""
    return voice_scratch.VoiceScratch(walk.s3, RAW_DATA_BUCKET) if VOICE_SCRATCH_ERASURE and RAW_DATA_BUCKET else None


def _erase_from_projects(walk: Walk, cursor: dict | None) -> dict | None:
    """De-identify the erased email in the workspaces' projects (``project_people.py``), step by step."""
    eraser = project_people.ProjectPeopleEraser(walk.run, walk.tables, str(walk.event.get('value') or ''), walk.s3,
                                                RAW_DATA_BUCKET, walk.time_left, walk.clock)
    return _step_walk(walk, PHASE_WORKSPACE_PROJECTS, cursor, eraser.step)


def _erase_saved_links(walk: Walk, cursor: dict | None) -> dict | None:
    """De-identify the erased email in default's saved review link rows while M3's freeze stands (saved_links.py)."""
    eraser = saved_links.SavedLinkEraser(walk.run, walk.tables, str(walk.event.get('value') or ''))
    return _step_walk(walk, PHASE_SAVED_LINKS, cursor, eraser.step)


def _erase_participants(walk: Walk, cursor: dict | None) -> dict | None:
    """Erase, in voc-participants, each person the address's guards name (``participants.py``), step by step."""
    eraser = participants.ParticipantEraser(walk.run, walk.tables, str(walk.event.get('value') or ''), walk.clock)
    return _step_walk(walk, PHASE_PARTICIPANTS, cursor, eraser.step)


def _erase_email_senders(walk: Walk, cursor: dict | None) -> dict | None:
    """Delete, by key, the email inbox's per-sender rows of the erased address and (8.00.00, G66) the copies its copies
    rows name (``email_senders.py``, ``email_copies.py``), a scope a step."""
    eraser = email_senders.SenderRowEraser(walk.run, walk.tables, str(walk.event.get('value') or ''),
                                           clock=walk.clock, s3=walk.s3, raw_bucket=RAW_DATA_BUCKET)
    return _step_walk(walk, PHASE_EMAIL_SENDERS, cursor, eraser.step)


def _erase_agent_memory(walk: Walk, cursor: dict | None) -> dict | None:
    """Erase, from the engineering agents' memory, the person the address's account names (``agent_memory.py``)."""
    directory = directory_lookup.with_identities(
        directory_lookup.cognito_directory(get_cognito_idp_client(), USER_POOL_ID), walk.aggregates)
    eraser = agent_memory.AgentMemoryEraser(walk.run, walk.tables, str(walk.event.get('value') or ''), directory,
                                            client=get_dynamodb_client(), clock=walk.clock)
    return _step_walk(walk, PHASE_AGENT_MEMORY, cursor, eraser.step)


def _erase_board_ballots(walk: Walk, cursor: dict | None) -> dict | None:
    """Erase, on the prioritization boards, the ballots of the person the address's account names
    (``board_ballots.py``: deleted), and in each scope it walks take them off Radar's rows that record who saved or
    started them (``person_fields.py``), step by step."""
    directory = directory_lookup.with_identities(
        directory_lookup.cognito_directory(get_cognito_idp_client(), USER_POOL_ID), walk.aggregates)
    # (7.582.00) The engineering runs' objects the actors walk reaches; none without the bucket (a reached run then
    # fails the job, named: engineering_actors.py ``EngineeringBucketUnset``).
    objects = engineering_objects.EngineeringObjects(walk.s3, ENGINEERING_WORKSPACE_BUCKET) \
        if ENGINEERING_WORKSPACE_BUCKET else None
    eraser = board_ballots.BoardBallotEraser(walk.run, walk.tables, str(walk.event.get('value') or ''), directory,
                                             clock=walk.clock, objects=objects)
    return _step_walk(walk, PHASE_BOARD_BALLOTS, cursor, eraser.step)


def _erase_room_ballots(walk: Walk, cursor: dict | None) -> dict | None:
    """Delete a room vote's anonymous ballots of the erased ballot id, on every board the job walks
    (``room_ballots.py``), step by step."""
    eraser = room_ballots.RoomBallotEraser(walk.run, walk.tables, str(walk.event.get('value') or ''), walk.clock)
    return _step_walk(walk, PHASE_ROOM_BALLOTS, cursor, eraser.step)


def _erase_accounts(walk: Walk, _cursor: dict | None) -> dict | None:
    """Delete the person's app and board accounts through the users API, one call (``accounts.py``)."""
    accounts.erase_accounts(walk.run, walk.aggregates, str(walk.event.get('value') or ''), USERS_FUNCTION,
                            accounts.invoke_users(get_lambda_client()))
    record_progress(walk.aggregates, walk.run, PHASE_ACCOUNTS)
    return None


def _mark_engineering_lineage(walk: Walk, cursor: dict | None) -> dict | None:
    """Remove the erased review ids the engineering runs and the issues' run claims keep
    (``engineering_lineage.py``)."""
    walker = engineering_lineage.EngineeringLineage(walk.run, walk.tables, walk.clock)
    return _step_walk(walk, PHASE_ENGINEERING_LINEAGE, cursor, walker.step)


def _citation_index_step(walk: Walk, at: dict | None) -> dict | None:
    """One step of the conversations' and memories' citation index: the deployment's passes (review_backfill.py
    ``step``), or (8.00.00, G98) a workspace's job's own (``workspace_step``, its own partitions only)."""
    scope = walk_scope(walk.run)
    if scope is None:
        return review_backfill.step(walk.tables, at, walk.clock)
    return review_backfill.workspace_step(walk.tables, scope, at)


def _first_phases(walk: Walk) -> list[str]:
    """The phases a run naming no workspace takes before any other: 7.93.00 (3g-d2) the review registries' check
    (with the projects table); 8.00.00 (W7b) the briefs' citation index backfill (brief_backfill.py), so no review is
    deleted while a brief citing it is missing from the index (one read once done); and (W7b item 6, with
    voc-conversations) the conversations' and memories' citation index brought up to date (review_backfill.py), so the
    item deletes find every conversation saved before the run by Query. A workspace's job (8.00.00, G98) takes the
    last in its own scope only (review_backfill.py ``workspace_step``: its own conversations and memories)."""
    if walk.run.get('workspace_id'):
        own = review_backfill.STORE_CONVERSATIONS in walk.tables and walk_scope(walk.run) is not None
        return [PHASE_REVIEW_CITATIONS] if own else []
    first = [PHASE_REGISTRIES] if 'projects' in walk.tables else []
    first.append(PHASE_BRIEF_CITATIONS)
    if review_backfill.STORE_CONVERSATIONS in walk.tables:
        first.append(PHASE_REVIEW_CITATIONS)
    return first


def _people_phases(walk: Walk) -> list[str]:
    """The people phases after the boards: the projects' addresses, then the participants (7.72.00), after the boards'
    +1s are de-identified, so no later promote finds the address to make a participant of again (participants.py; a
    job handed over in an earlier phase across the upgrade still reaches them), then the email inbox's per-sender rows
    of the address (email_senders.py), the last of the people phases that walk the deployment's scope and the listed
    workspaces' (a workspace job's own): deleted by key, nothing any later phase reads or cites."""
    phases = [PHASE_WORKSPACE_PROJECTS] if project_people.applies(walk.run, walk.tables) else []
    if participants.applies(walk.run, walk.tables):
        phases.append(PHASE_PARTICIPANTS)
    if email_senders.applies(walk.run, walk.tables):
        phases.append(PHASE_EMAIL_SENDERS)
    return phases


def _source_sweep_phases(walk: Walk) -> list[str]:
    """A whole-source job's sweep of the source's raw folders, then (8.00.00, G92) of its uploads no item points at
    (orphan_uploads.py)."""
    if walk.run.get('field') != SOURCE_FIELD:
        return []
    return [PHASE_RAW, PHASE_ORPHAN_UPLOADS] if orphan_uploads.applies(walk.run) else [PHASE_RAW]


def _boards_phases(walk: Walk) -> list[str]:
    """The boards (an erasure by email): the deployment's Scan reaches every workspace's rows (7.491.00); a job that
    names a workspace walks its own, by its listing, no Scan (7.506.00, B4b), after its Radar, before its people
    phases; (8.00.00, G104) then the +1 delete records that kept the address's derived id (support_audit_ids.py)."""
    phases = [PHASE_BOARDS] if boards.STORE_BOARDS in walk.tables and boards.applies(walk.run) else []
    if phases and support_audit_ids.applies(walk.run):
        phases.append(PHASE_SUPPORT_AUDIT_IDS)
    return phases


def _phases(walk: Walk) -> list[str]:
    """The phases this run walks, in order (the lineage ones are decided when they are reached).

    A retention window that retains nothing and replays owed lineage (``owed_only``) walks the registries and the
    lineage pass only. A job that names a workspace walks the item scan, its own Radar reviews (7.336.00's R1), (an
    erasure by email) that workspace's projects, its participants, its inbox's sender rows (``email_senders``, with
    ``EMAIL_SENDERS_TABLE``) and (7.170.00, with the user pool) its prioritization
    board's ballots, its exports and its projects' lineage marks only (8.00.00 per workspace: also the agents' memory
    and the engineering marks, in its own engineering scope); the deployment's erasure by email walks
    ``email_senders`` right after the participants, then (7.539.00) ``saved_links``, and
    ``board_ballots`` after the memberships, the projects, the participants and the agents' memory, before the exports
    and the lineage passes. The feedback boards: the deployment's Scan reaches every workspace's rows (7.491.00),
    and a job that names a workspace walks its own by its listing, no Scan (7.506.00); the workspace memberships are
    walked by the deployment's erasure only; a workspace's own whole-source job (default's, 7.475.00; any other's,
    7.615.00) sweeps after its people phases, before its exports. A form's test
    responses follow the items in every run (their phase ends at once for a run that reaches none of them; a
    workspace's job walks its own test partition only). The engineering marks are every run's last phase (3g3-c slice
    2b's review, D5): a window may fail closed as it reaches them (``_walk_phases``), every other mark made by then."""
    if walk.owed_only:
        return [PHASE_REGISTRIES, PHASE_LINEAGE]
    if room_ballots.applies(walk.run):
        # (8.00.00, G85) An erasure by a room vote's ballot id reaches those ballots only (no item, row or person
        # holds the id), then the exports of each workspace it deleted one in.
        return [PHASE_ROOM_BALLOTS, PHASE_EXPORTS]
    # (8.00.00, G210) The quarantined messages after the form tests, in every run: the phase decides what it reaches.
    phases = [PHASE_ITEMS, PHASE_FORM_TESTS, PHASE_QUARANTINE]
    first = _first_phases(walk)
    # The exports of every workspace the item scan, the memberships, the projects or the participants reached, after
    # them (decided when it is reached: exports.py), so an export started between them is swept too; before the
    # lineage passes. Each such workspace's exports were already closed (locked, marked erased) when the run first met
    # it: no link meanwhile. Since 8.00.00 (G87) in a retention window too: the workspaces whose item it deleted.
    exports_phase = [PHASE_EXPORTS]
    projects_phase = _people_phases(walk)
    # Then (7.170.00) the prioritization boards' ballots of the address's person, after the people phases and before
    # the exports and the lineage passes: the deployment's board and every listed workspace's, or a workspace job's own.
    ballots_phase = [PHASE_BOARD_BALLOTS] if board_ballots.applies(walk.run, bool(USER_POOL_ID)) else []
    # The workspaces' lineage marks (decided when reached: only once the run deleted a workspace's item or
    # de-identified a workspace's board row).
    workspace_lineage = [PHASE_WORKSPACE_LINEAGE] if 'projects' in walk.tables else []
    # A workspace's own Radar reviews (7.336.00's R1): a job that names a workspace walks its Radar too, held to that
    # workspace's rows (``_only_in_workspace``); a deployment-wide run's Radar scan reaches every workspace's for a
    # person's erasure or a window (``shared/retention.py`` ``_store_items``).
    radar_phase = [PHASE_RADAR] if STORE_RADAR in walk.tables else []
    boards_phase = _boards_phases(walk)
    if walk.run.get('workspace_id'):
        # A workspace's own whole-source job (default's, 7.475.00; any other's, 7.615.00) sweeps its own folders of
        # the source after its items.
        raw_phase = _source_sweep_phases(walk)
        # 8.00.00 per workspace: a workspace's own erasure also walks the agents' memory and the engineering marks, in
        # the deployment's order, in its own engineering scope only (engineering_lineage.py ``fixed_scopes``).
        memory_phase = [PHASE_AGENT_MEMORY] if agent_memory.applies(walk.run, walk.tables, bool(USER_POOL_ID)) else []
        engineering_phase = [PHASE_ENGINEERING_LINEAGE] if (
            engineering_lineage.applies(walk.tables) and engineering_lineage.engineering_job(walk.run)) else []
        # (8.00.00, G65) a workspace's own erasure by name: its memberships of that name, after its boards.
        members_phase = [PHASE_MEMBERS] if (members.STORE_MEMBERS in walk.tables
                                            and members.applies_by_name(walk.run)) else []
        return [*first, *phases, *radar_phase, *boards_phase, *members_phase, *projects_phase, *memory_phase,
                *ballots_phase, *raw_phase, *exports_phase, *workspace_lineage, *engineering_phase]
    phases.extend(radar_phase)
    phases.extend(boards_phase)
    if members.STORE_MEMBERS in walk.tables and members.applies(walk.run):
        phases.append(PHASE_MEMBERS)
    phases.extend(projects_phase)
    # 7.539.00: default's saved review link rows (saved_links.py), while M3's freeze stands, after the people phases
    # that walk the live links (the projects, the participants, the inbox's senders)
    if saved_links.applies(walk.run, walk.tables):
        phases.append(PHASE_SAVED_LINKS)
    # With the engineering agents (7.84.00): the agents' memory of the address's person, in the deployment's scopes and
    # (8.00.00 per workspace) every listed workspace's (agent_memory.py, engineering_scopes.py).
    if agent_memory.applies(walk.run, walk.tables, bool(USER_POOL_ID)):
        phases.append(PHASE_AGENT_MEMORY)
    phases.extend(ballots_phase)
    # (8.00.00, G120 and G79) The person's accounts, once every phase that resolves the address to them has run.
    if accounts.applies(walk.run, USERS_FUNCTION):
        phases.append(PHASE_ACCOUNTS)
    phases.extend(_source_sweep_phases(walk))
    phases.extend(exports_phase)
    if 'projects' in walk.tables:
        phases.append(PHASE_LINEAGE)
    phases.extend(workspace_lineage)
    # The engineering runs' and issue claims' review ids (decided when reached: once a deployment item was deleted),
    # last: a window that fails closed there (_walk_phases) has made every other mark.
    if engineering_lineage.applies(walk.tables):
        phases.append(PHASE_ENGINEERING_LINEAGE)
    return [*first, *phases]


def _deleted_anything(run: dict[str, Any]) -> bool:
    """Whether the run deleted or de-identified anything the deployment's artifacts may cite (a workspace's item
    is cited by its own workspace's artifacts only: the ``workspace_lineage`` phase's; a form's test responses are
    never cited, so they never count here)."""
    deployment_items = run['deleted_items'] - int(run.get(WORKSPACE_ITEM_COUNTER) or 0)
    return deployment_items + _deployment_radar_items(run) + int(run.get(BOARD_COUNTER) or 0) > 0


def _deployment_radar_items(run: dict[str, Any]) -> int:
    """Of the run's deleted Radar reviews, the deployment's (a workspace's are its own workspace's to cite)."""
    return run['deleted_radar_items'] - int(run.get(WORKSPACE_RADAR_COUNTER) or 0)


def _walk_phases(walk: Walk) -> dict | None:
    """Every phase from the event's on; a hand-over result or None.

    A hand-over names its phase; one without (from before 6.00.00) was in the item
    scan. The event's cursor belongs to that first phase only.
    """
    phases = _phases(walk)
    if PHASE_AGENT_MEMORY in phases:
        # Its job and audit rows say whether the memory was walked (runs.py ``agent_memory_fields``), failed or not.
        walk.run[AGENT_MEMORY_DUE] = True
    if PHASE_BOARD_BALLOTS in phases:
        # Its job and audit rows say whether the boards' ballots were walked (runs.py ``board_ballots_fields``).
        walk.run[BOARD_BALLOTS_DUE] = True
    # A hand-over without a phase but with a cursor (from before 6.00.00) was in the item scan.
    resumed = walk.event.get('phase') or (PHASE_ITEMS if walk.event.get('cursor') else phases[0])
    remaining = _with_workspace_lineage(walk.run, phases, resumed,
                                        phases[phases.index(resumed):] if resumed in phases else phases)
    cursor = (walk.event.get('cursor') or None) if resumed in phases else None
    # 3g3-c slice 2b's review (D5): a resume with the workspaces' lineage ahead of the engineering marks (a hand-over in
    # that phase, or one at the engineering marks from the build before) makes those marks first, so its check waits
    # for the engineering marks, as a window's does.
    marks_first = remaining[:1] == [PHASE_WORKSPACE_LINEAGE]
    if not marks_first and _erasure_reaches_engineering(walk.run, remaining):
        # 3g3-c slice 2b (TENETS.md D5): an erasure checks, before it changes anything, that it walks the copies M2
        # makes under a migrating default (-c migrationDefault), or fails, named.
        _require_engineering_copies_reached(walk)
    if PHASE_REGISTRIES in phases and remaining[:1] != [PHASE_REGISTRIES]:
        # An invocation past the registries phase reads the marker again first (7.93.00), and an erasure by email whose
        # people walk is still ahead stops before it deletes anything more.
        _recheck_marker(walk)
        if _people_walk_ahead(phases, resumed, cursor):
            _require_for_people(walk)
    for phase in remaining:
        # The event's cursor is its own phase's only (a phase walked ahead of it starts at its start).
        at = cursor if phase == resumed else None
        due = not ((phase == PHASE_LINEAGE and not _lineage_due(walk, at)) or (
                phase == PHASE_EXPORTS and not exports.pending(walk.run)) or (
                phase == PHASE_ENGINEERING_LINEAGE and not engineering_lineage.has_work(walk.run)) or (
                phase == PHASE_WORKSPACE_LINEAGE
                and not lineage.has_work(walk.run, walk.tables.get(members.STORE_MEMBERS))))
        if due:
            if phase in _ENGINEERING_REACH and (walk.run['mode'] != MODE_ERASE or marks_first):
                # A retention window (or an erasure resumed with the workspaces' lineage ahead), only as it reaches
                # them, last (_phases): its deletions and every other mark stand, and it fails named. No row owes the
                # engineering marks: a later erasure by email of the deployment makes them, or a later window that
                # deletes in the same sources (engineering_lineage.py ``_lookup_sources``).
                _require_engineering_copies_reached(walk)
            log_phase(walk.run, phase)
            handed_over = _PHASE_RUNNERS[phase](walk, at)
            if handed_over is not None:
                return handed_over
        if phase == PHASE_WORKSPACE_LINEAGE:
            # Walked to its end, or not due: a later hand-over at the engineering marks knows (_with_workspace_lineage).
            walk.run[WORKSPACE_LINEAGE_PASSED] = True
    return None


def _with_workspace_lineage(run: Mapping[str, Any], phases: Sequence[str], resumed: str,
                            remaining: list[str]) -> list[str]:
    """``remaining``, with the workspaces' lineage ahead of it for a hand-over at the engineering marks from the build
    before they were last (3g3-c slice 2b's review): that build walked them before the workspaces' lineage, so its run
    never passed that phase (runs.py ``WORKSPACE_LINEAGE_PASSED``), and resuming at the engineering marks alone would
    leave the workspaces' artifacts citing what it deleted (D5). This build's run always passed it by then. A resumed
    phase this build does not list walks the whole list, unchanged. For one release: the next drops this and the flag,
    once no hand-over of the build before can be in flight."""
    if (resumed == PHASE_ENGINEERING_LINEAGE and resumed in phases and PHASE_WORKSPACE_LINEAGE in phases
            and run.get(WORKSPACE_LINEAGE_PASSED) is not True):
        return [PHASE_WORKSPACE_LINEAGE, *remaining]
    return remaining


def _erasure_reaches_engineering(run: Mapping[str, Any], remaining: Sequence[str]) -> bool:
    """Whether an erasure has a phase still ahead that reaches the engineering agents' data (``_ENGINEERING_REACH``;
    an erasure's always runs: engineering_lineage.py ``has_work``). An invocation past them has nothing to check."""
    return run['mode'] == MODE_ERASE and not _ENGINEERING_REACH.isdisjoint(remaining)


def _require_engineering_copies_reached(walk: Walk) -> None:
    """A deployment job about to reach the engineering agents' data walks a migrating default's id too, or fails
    (engineering_lineage.py ``require_copies_reached``; up to four strongly consistent reads, a failed one raises). A
    job that names a workspace never reaches the deployment's engineering data (default's own as the deployment's
    drops its id first, ``_as_the_deployment``); without the engineering tables or voc-workspaces there is nothing to
    reach or no migration."""
    if not engineering_lineage.applies(walk.tables) or walk.run.get('workspace_id') \
            or members.STORE_MEMBERS not in walk.tables:
        return
    engineering_lineage.require_copies_reached(migrating_default(walk.tables[members.STORE_MEMBERS]))


#: The phases that reach the engineering agents' data (the board ballots' phase marks the runs' actors).
_ENGINEERING_REACH: Final = frozenset({PHASE_AGENT_MEMORY, PHASE_BOARD_BALLOTS, PHASE_ENGINEERING_LINEAGE})

_PHASE_RUNNERS: Final[dict[str, Callable[[Walk, dict | None], dict | None]]] = {
    PHASE_ITEMS: lambda walk, cursor: _walk_store(walk, PHASE_ITEMS, cursor),
    PHASE_FORM_TESTS: _erase_form_tests,
    PHASE_QUARANTINE: _erase_quarantine,
    PHASE_EXPORTS: _erase_exports,
    PHASE_RADAR: lambda walk, cursor: _walk_store(walk, PHASE_RADAR, cursor),
    PHASE_BOARDS: _erase_from_boards,
    PHASE_SUPPORT_AUDIT_IDS: _replace_support_audit_ids,
    PHASE_MEMBERS: _erase_from_members,
    PHASE_RAW: _sweep_raw,
    PHASE_ORPHAN_UPLOADS: lambda walk, cursor: _step_walk(
        walk, PHASE_ORPHAN_UPLOADS, cursor,
        orphan_uploads.OrphanUploads(walk.run, walk.s3, RAW_DATA_BUCKET, _migration_copy(walk),
                                     walk.aggregates).step),
    PHASE_LINEAGE: _mark_lineage,
    PHASE_REGISTRIES: _check_registries,
    PHASE_BRIEF_CITATIONS: lambda walk, cursor: _step_walk(
        walk, PHASE_BRIEF_CITATIONS, cursor, lambda _at: None if brief_backfill.step(walk.aggregates) else {}),
    PHASE_REVIEW_CITATIONS: lambda walk, cursor: _step_walk(walk, PHASE_REVIEW_CITATIONS, cursor,
                                                            lambda at: _citation_index_step(walk, at)),
    PHASE_WORKSPACE_PROJECTS: _erase_from_projects,
    PHASE_WORKSPACE_LINEAGE: _mark_workspace_lineage,
    PHASE_PARTICIPANTS: _erase_participants,
    PHASE_EMAIL_SENDERS: _erase_email_senders,
    PHASE_SAVED_LINKS: _erase_saved_links,
    PHASE_AGENT_MEMORY: _erase_agent_memory,
    PHASE_BOARD_BALLOTS: _erase_board_ballots,
    PHASE_ROOM_BALLOTS: _erase_room_ballots,
    PHASE_ACCOUNTS: _erase_accounts,
    PHASE_ENGINEERING_LINEAGE: _mark_engineering_lineage,
}


# ============================================
# Entry
# ============================================

def _finish(aggregates_table: Any, run: dict[str, Any], status: str, error: str | None = None) -> dict:
    # (8.00.00) an erasure by email's end in the erased addresses' record, first (REVIEW-3 retention-01: before the
    # job row and the audit row, either of which can raise, and for a duplicate delivery too: put once, by the run's
    # key): an approved plan write approved after it may run again (shared/erased_addresses.py); completed or failed,
    # it deletes nothing more, and a rerun records its own start
    erasure_audit.record_address(aggregates_table, run, erased_addresses.FINISHED, now_iso())
    finished = True
    if run.get('job_id'):
        # A 7.535.00 job row's own secret goes in the same write (runs.finish_erasure_job), completed or failed; the
        # erasure's own (7.538.00) goes once it completed, and stays for a restart after a failure (its ttl bounds it).
        finished = finish_erasure_job(aggregates_table, run, status, error, drop_rekey_key=True)
        if finished and status == STATUS_COMPLETED:
            spend_rekey_key(aggregates_table, run, datetime.now(UTC))
        # Completed or failed: the next erasure of this source may start (each release frees only its own job's lock).
        _whole_source_lock_call(aggregates_table, run, release_source_lock, 'release')
        _workspace_lock_call(aggregates_table, run, release_workspace_lock, 'release')
    # Completed or failed: the migration, or the next run of the deployment's scope, may take the lock.
    migration_hold.release(aggregates_table, run)
    if not finished:
        # A workspace job whose row already reads finished (a duplicate invoke): its outcome, audit row and counts
        # are the first run's; this one adds none (runs.finish_erasure_job logged it).
        return {'status': 'already_finished', 'job_id': run['job_id']}
    # A workspace's job puts its review lists in its own audit, voc-workspaces' AUDIT#WS#{ws} (review_lists.py).
    write_audit(aggregates_table, run, status, error, _tables().get(members.STORE_MEMBERS))
    metrics.add_metric(name='RetentionItemsDeleted', unit='Count',
                       value=run['deleted_items'] + run['deleted_radar_items'])
    return {'status': status, 'run_id': run['run_id'], 'deleted_items': run['deleted_items'],
            'deleted_radar_items': run['deleted_radar_items'], 'deleted_objects': run['deleted_objects'],
            'artifacts_marked': run['artifacts_marked'], **optional_counts(run)}


def _citation_walk_alone(mode: object, event: dict[str, Any], context: Any) -> dict | None:
    """A citation index walk as its own invocation, started by a window with nothing to do: the briefs' (8.00.00,
    W7b: brief_backfill.py) or the conversations' and memories' (W7b item 6: review_backfill.py); None for another
    mode."""
    def reinvoke(payload: dict[str, Any]) -> Any:
        return invoke_lambda_async(context.function_name, payload)
    if mode == brief_backfill.MODE:
        return brief_backfill.run_alone(_tables()['aggregates'], event, _lambda_clock(context), reinvoke)
    if mode == review_backfill.MODE:
        return review_backfill.run_alone(_tables(), event, _lambda_clock(context), reinvoke, workspaces.utc_now)
    if mode == layout_backfills.MODE:   # 8.00.00, G113
        return layout_backfills.run_alone(_tables(), event, _lambda_clock(context), reinvoke)
    return None


def _maintenance_alone(mode: object, event: dict[str, Any], context: Any) -> dict | None:
    """A maintenance mode as its own invocation (the migration hold's and freeze's checks, the gone copies, the
    engineering transcripts' expiry, a lineage owe's retry); None for another mode."""
    if mode == migration_hold.MODE_HOLD_CHECK:   # 7.534.00: the alarm at M3's hold's end (its one-time schedule)
        return migration_hold.check_hold(_tables().get(members.STORE_MEMBERS), event, datetime.now(UTC))
    if mode == migration_hold.MODE_FREEZE_CHECK:   # 7.603.00: a freeze left standing by a run that died
        tables = _tables()
        return migration_hold.check_freeze(tables.get(members.STORE_MEMBERS), tables.get('aggregates'), event,
                                           datetime.now(UTC))
    if mode == gone_copies.MODE:   # the owner's item 1 of 12-15: default's copies of erased sources M3 named gone
        tables = _tables()
        return gone_copies.handle(event, {'aggregates': tables['aggregates'],
                                          'workspaces': tables.get(members.STORE_MEMBERS)},
                                  get_s3_client(), RAW_DATA_BUCKET, _lambda_clock(context),
                                  lambda payload: invoke_lambda_async(context.function_name, payload))
    if mode == engineering_transcripts.MODE:   # (8.00.00, G124) the engineering transcripts' daily expiry
        return engineering_transcripts.handle(
            event, _tables(), get_s3_client(), ENGINEERING_WORKSPACE_BUCKET,
            engineering_transcripts.lifetime_days(os.environ), _lambda_clock(context),
            lambda payload: invoke_lambda_async(context.function_name, payload), workspaces.utc_now)
    if mode == lineage_reowe.MODE:   # 8.00.00 (G76): the retry of an owe a failed run could not write
        return lineage_reowe.handle(_tables()['aggregates'], event,
                                    lambda payload: invoke_lambda_async(context.function_name, payload))
    if mode == board_raw_gone.MODE:   # (8.00.00, G82) a deleted or late board row's raw copies (a route's invoke)
        tables = _tables()
        return board_raw_gone.handle(event, tables, get_s3_client(), RAW_DATA_BUCKET,
                                     board_raw_gone.default_copy(tables.get(members.STORE_MEMBERS)))
    if mode == silver_redaction.MODE:   # 8.00.00: a passed pii_check's window of Silver versions redacted (a retry)
        return _silver_rewrite(event, context)
    return None


def _silver_rewrite(event: Mapping[str, Any], context: Any) -> dict:
    """One try of a Silver rewrite request (silver_redaction.py), its retry re-invoking this worker."""
    return silver_redaction.handle(event, get_s3_client(), RAW_DATA_BUCKET, _tables()['aggregates'],
                                   lambda payload: invoke_lambda_async(context.function_name, payload))


def handle_event(event: dict[str, Any], context: Any) -> dict:
    """One invocation of either mode (see the module docstring)."""
    # The Silver rewrite queue's delivery (the processor's requests): the rewrite mode alone, nothing else it names.
    if rewrite_queue.is_queue_event(event):
        return rewrite_queue.handle(event, lambda request: _silver_rewrite(request, context))
    mode = event.get('mode') or MODE_RETENTION
    alone = _maintenance_alone(mode, event, context)
    if alone is None:
        alone = _citation_walk_alone(mode, event, context)
    if alone is not None:
        return alone
    if mode not in (MODE_RETENTION, MODE_ERASE):
        logger.error('Retention event with an unknown mode', extra={'mode': str(mode)[:32]})
        return {'status': 'ignored'}
    tables = _tables()
    if mode == MODE_ERASE:
        return _invocation(tables, event, context, mode)
    # Each invocation of the daily window is recorded for the migration (shared/scheduled_runs.py, 3h-M1 item 6),
    # from before its first read to after its last write (the version bumps included), ended however it ends; between
    # two invocations the migration lock covers it (migration_hold). An erasure is no schedule and records nothing.
    # Its deadline is the function's timeout, not the invocation's remaining time: the run's own budget reads
    # (``_time_left``) stay the walk's alone.
    now = datetime.now(UTC)
    with ExitStack() as recorded:
        try:
            row = recorded.enter_context(deployment_run(tables['aggregates'], 'retention_window',
                                                        str(context.aws_request_id), now=now,
                                                        ends_by=now + RUN_DEADLINE))
        except _AWS_ERRORS as error:
            return _not_recorded(tables, event, mode, error, context)
        return _invocation(tables, event, context, mode, row)


class _WaitingRow:
    """(7.612.00, voc-lead's 09:06) The migration lock's sleeps of a recorded window: its run row marked waiting at
    the first (it writes none of the deployment's data while it waits, so M1's ``job_runs`` never counts it), the mark
    cleared once the take returns (``done``). No row (an erasure records none): the sleeps only."""

    def __init__(self, row: RunRow | None) -> None:
        self.row, self.marked = row, False

    def sleep(self, seconds: float) -> None:
        if self.row is not None and not self.marked:
            self.row.waiting(datetime.now(UTC))
            self.marked = True
        time.sleep(seconds)

    def done(self) -> None:
        if self.row is not None and self.marked:
            self.row.not_waiting()


def _not_recorded(tables: dict[str, Any], event: dict[str, Any], mode: str, error: Exception,
                  context: Any = None) -> dict:
    """A window invocation whose run row could not be written (shared/scheduled_runs.py): it runs nothing, never
    unseen by the migration, and fails like any other failure (round 2, R2-1 and R2-2): counted by the alarm, its
    lineage owed (a later generation of the chain may have deleted), its audit row written."""
    state = new_run(event, mode)
    message_scope({})
    logger.error('Retention window: its run could not be recorded for the migration; it ran nothing',
                 extra={'error_type': type(error).__name__})
    registries.emit(registries.FAILED_METRIC, 'RunNotRecorded')
    _owe_after_failure(tables, state, context)
    return _finish(tables['aggregates'], state, STATUS_FAILED, 'The run could not be recorded for the migration')


def _invocation(tables: dict[str, Any], event: dict[str, Any], context: Any, mode: str,
                row: RunRow | None = None) -> dict:
    """One invocation's run, its hand-over cap and its version bumps (``handle_event``, inside the window's record,
    ``row``)."""
    state = new_run(event, mode)
    if mode == MODE_ERASE:
        _workspace_job(event, state)
    else:
        # The daily window names no workspace: it runs as the deployment (7.84.00), each workspace's item inside its
        # own (``workspaces.inside``), as an erasure's message scope sets it (``_erase_setup``).
        message_scope({})
    if state['generation'] >= MAX_GENERATIONS:
        # A failure like any other (round 2, R2-1 and R2-2): counted by the alarm, and its lineage owed.
        registries.emit(registries.FAILED_METRIC, 'TooManyHandOvers')
        _owe_after_failure(tables, state, context)
        return _finish(tables['aggregates'], state, STATUS_FAILED, 'Stopped after too many hand-overs')
    before = (state['deleted_items'], state['deleted_radar_items'], _workspace_items(state),
              _deployment_radar_items(state))
    try:
        return _run(tables, context, event, state, row)
    finally:
        # After deletes (a hand-over, completion or failure): cached reads move on. A job that names a workspace
        # deleted that workspace's items only: its own data_version moves (WS#{ws}#METRIC#meta), not the deployment's.
        # (Only ``_workspace_job`` puts a workspace on the run, beside its job id; a default's job run as the
        # deployment's scope bumps as the deployment's run does: walk_scope.)
        named = walk_scope(state)
        if named is not None:
            if _workspace_items(state) > before[2]:
                bump_data_version(tables['aggregates'], named)
        elif state['deleted_items'] > before[0]:
            bump_data_version(tables['aggregates'])
        if state.get(AS_DEPLOYMENT_OF) and _workspace_items(state) > before[2]:
            # default is active past the mark: its own readers' caches move on too
            bump_data_version(tables['aggregates'], scope_from_message({WORKSPACE_FIELD: state[AS_DEPLOYMENT_OF]}))
        if state['deleted_radar_items'] > before[1] and STORE_RADAR in tables:
            # Each workspace whose Radar review went: its own Radar version; the deployment's only when one of the
            # deployment's own reviews went (a workspace's job reaches its own reviews only).
            for ws in state.get(RADAR_WORKSPACES) or []:
                bump_radar_version(tables[STORE_RADAR], scope_from_message({WORKSPACE_FIELD: ws}))
            if named is None and _deployment_radar_items(state) > before[3]:
                bump_radar_version(tables[STORE_RADAR], None)  # the deployment's own counter


def _owe_after_failure(tables: dict[str, Any], run: dict[str, Any], context: Any = None) -> None:
    """A run that fails (any failure path: round 2, R2-1) after it deleted, before its deployment lineage pass ended,
    owes that pass (registries.py ``owe``), so the next run with complete registries marks what it deleted; one that
    deleted nothing but cannot replay what is owed says so (``note_owed``). It never raises (round 2, q-10): a failure
    here is logged, the run's own failure stays the one recorded or raised, and a run that deleted still says its marks
    are owed, that they could not be recorded (``OWE_FAILED_REASON``, the metric's ``OWE_FAILED``: q-1), and (8.00.00,
    G76; with the invocation's ``context``) queues the owe's retry (lineage_reowe.py), so the owed row is written once
    DynamoDB takes it and a later run replays the marks. Never a workspace's own job (its lineage is
    ``workspace_lineage``)."""
    if ('projects' not in tables or walk_scope(run) is not None or run.get(registries.LINEAGE_DONE) is True
            or run.get(registries.LINEAGE_OWED) is True):
        return
    try:
        if _deleted_anything(run):
            registries.owe(tables['aggregates'], run)
        elif run.get(registries.RESULT) not in (None, registries.REGISTRIES_COMPLETE) and registries.owes(
                tables['aggregates']):
            registries.note_owed(run)
    except Exception as e:  # noqa: BLE001 - recording what is owed must never replace the run's own failure
        logger.warning('Could not record the owed lineage of a failed run', extra={'error_type': type(e).__name__})
        if _deleted_anything(run):
            registries.note_owed(run, reason=registries.OWE_FAILED_REASON, error_type=registries.OWE_FAILED)
            if context is not None:
                lineage_reowe.queue(run, lambda payload: invoke_lambda_async(context.function_name, payload))


def _workspace_items(run: dict[str, Any]) -> int:
    return int(run.get(WORKSPACE_ITEM_COUNTER) or 0)


def _after_the_take(aggregates_table: Any, context: Any, event: dict[str, Any], state: dict[str, Any], held: str, *,
                    starting_window: bool) -> dict | None:
    """What the migration lock's take (``held``) leaves this invocation to answer before it walks; None to walk."""
    if held == migration_hold.LOCKED_OUT and starting_window:
        # Still held after its tries (a holder that never yields: M3's steps, its hold): skipped, never queued, so
        # no chain of waiting windows bills its sleep or repeats their deletes; the next day's run covers the same
        # windows.
        state['skipped'] = migration_hold.SKIPPED_FOR
        return _finish(aggregates_table, state, STATUS_COMPLETED)
    if held == migration_hold.LOCKED_OUT:
        return _hand_over_unchanged(aggregates_table, context, event, state, waiting=True)
    if event.pop(WAITED, None):
        note_waiting(aggregates_table, state, waiting=False)
    if held == migration_hold.HELD_LATE:
        return _hand_over_unchanged(aggregates_table, context, event, state, waiting=False)
    if (migration_hold.holds(state) and state.get('job_id')
            and claim_erasure_job(aggregates_table, str(state['job_id']), job_scope(state)) is None):
        # Another delivery of this job held the lock and finished it before this one took it (while it waited,
        # or in the moment between its setup's claim and its take): run nothing, and never write over the
        # finished row (the deployment's job row has no condition).
        migration_hold.release(aggregates_table, state)
        logger.info('Erasure job finished while it waited for the migration lock',
                    extra={'job_id': state['job_id']})
        return {'status': 'nothing_to_do'}
    return None


def _run(tables: dict[str, Any], context: Any, event: dict[str, Any], state: dict[str, Any],
         row: RunRow | None = None) -> dict:
    """Set the run up for its mode, walk its phases, and record the outcome (a window's waits for the lock marked
    on its run ``row``: ``_WaitingRow``)."""
    mode, aggregates_table = state['mode'], tables['aggregates']
    if mode == MODE_RETENTION:
        state.pop(AS_DEPLOYMENT_OF, None)   # only a default's erasure job runs so (7.469.00): a window never does
    try:
        filters = (_retention_setup(aggregates_table, state) if mode == MODE_RETENTION
                   else _erase_setup(aggregates_table, event, state, tables.get(members.STORE_MEMBERS)))
        owed_only = filters is None and mode == MODE_RETENTION and 'projects' in tables and registries.owes(
            aggregates_table)
        if filters is None and not owed_only:
            # Retention with no retained source still audits its (empty) run, and starts the briefs' citation index
            # backfill while it is not done (brief_backfill.py: no deployment waits for an erasure to finish it);
            # an erase event that cannot run leaves its job as it was.
            if mode == MODE_RETENTION:
                _start_layout_backfills(tables, context)
                _start_citation_walks(tables, context)
            return (_finish(aggregates_table, state, STATUS_COMPLETED) if mode == MODE_RETENTION
                    else {'status': 'nothing_to_do'})
        # Precondition 7: a run of the deployment's scope holds the migration lock from its first step to its last; while
        # another holder has it, the run waits and hands over unchanged (migration_hold.py), up to MAX_LOCK_WAITS.
        starting_window = mode == MODE_RETENTION and state['generation'] == 0
        if starting_window:
            _start_layout_backfills(tables, context)
        # (7.612.00, voc-lead's 05:48, TENETS D5) a daily window starting marks the lock wanted and tries again within
        # its own invocation, as an erasure does: a holder that yields (M2's steps, the gone-copies job, at its next
        # page or record) lets it run that same day
        waits = _WaitingRow(row)
        try:
            held = migration_hold.take(aggregates_table, state, _lambda_clock(context), sleep=waits.sleep,
                                       workspaces=tables.get(members.STORE_MEMBERS))
        finally:
            waits.done()   # counted again from here, taken or not (a window skipped is counted while it finishes)
        not_now = _after_the_take(aggregates_table, context, event, state, held, starting_window=starting_window)
        if not_now is not None:
            return not_now
        # 7.461.00: past the opening of writes the deployment has moved into default, whose partitions hold its own
        # data too (D8). Checked here, at each invocation (a run, each resume), whenever the job was queued.
        _refuse_past_the_move(tables, state)
        if mode == MODE_ERASE and state['generation'] == 0:
            # (8.00.00, G73) its started row before its first phase, so before any tombstone: a run killed before its
            # end's audit row is still known, and its ids settle once it can no longer run (erasure_audit.py)
            erasure_audit.write_started(aggregates_table, state)
        # 7.93.00: a window that retains nothing still replays the lineage an earlier run owed (its registries and
        # lineage phases only; retention is opt-in, so a deployment may never run a window that deletes).
        handed_over = _walk_phases(Walk(tables, context, event, state, filters, get_s3_client(),
                                        _lambda_clock(context), owed_only=owed_only))
    except (*_AWS_ERRORS, ValueError, RuntimeError) as e:
        failure = type(e).__name__
        aws_call = _aws_call_of(e)
        # An admin's next steps (7.93.00): the class's own fixed text, never the exception's message.
        what_to_do = type(e).what_to_do if isinstance(e, (registries.NeedsAnAdmin, MalformedMark,
                                                          engineering_lineage.EngineeringCopiesUnreached,
                                                          engineering_actors.EngineeringBucketUnset,
                                                          voice_scratch.VoiceScratchUnbounded,
                                                          voice_scratch.VoiceEvidenceUnreadable,
                                                          quarantine.QuarantineUnreadable,
                                                          briefs.BriefKeptChanging)) else None
    except Exception as e:
        # Unexpected (round 2, R2-2): counted by the alarm too, its lineage owed, then raised as before.
        registries.emit(registries.FAILED_METRIC, type(e).__name__)
        _owe_after_failure(tables, state, context)
        raise
    else:
        return handed_over or _finish(aggregates_table, state, STATUS_COMPLETED)
    # The error TYPE only, and for an AWS call its error code and operation (7.610.00: AWS's own fixed names, so an
    # operator tells an AccessDenied from a missing key): a message (or a traceback) could quote the erased value back.
    logger.error('Retention run failed', extra={'mode': mode, 'error_type': failure, **aws_call})
    # The alarm's metric (7.93.00; shared/ops_alerts.py): by service, and by service and the failure's name.
    registries.emit(registries.FAILED_METRIC, failure)
    _owe_after_failure(tables, state, context)
    return _finish(aggregates_table, state, STATUS_FAILED,
                   f'Run failed ({failure})' + (f': {what_to_do}' if what_to_do else ''))


# Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
warm_at_init(get_dynamodb_resource, get_s3_client)


@instrumented_handler
def lambda_handler(event: dict, context: Any) -> dict:
    return handle_event(event, context)

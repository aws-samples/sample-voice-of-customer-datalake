"""voc-workspace-export: a workspace's export, one zip of JSONL files and a manifest (docs/multi-workspace.md,
"Export and delete", step 2).

Started by ``POST /me/workspaces/current/export`` (the workspaces API, a workspace admin): the route writes the job
row and the workspace's export lock (shared/export_jobs.py) and invokes this function asynchronously with
``{export_id, workspace_id}``, the workspace named from the request's resolved membership only (shared/
workspace_routing.py ``workspace_payload``). Each invocation:

1. reads the workspace from its event (``message_scope``: a ``workspace_id`` that names no workspace is ignored) and
   claims its generation on the job row (shared/export_jobs.py ``claim_generation``: a duplicate or stale delivery
   claims nothing and stops); the row must name the same workspace;
2. stops with ``cancelled`` / ``workspace_deleting`` (the upload aborted, the lock released) when the workspace's
   ``META`` is gone or no longer ``active``: read at every start, before every hand-over and before completing;
3. writes the entities of jobs/workspace_export/entities.py, in order, each as JSONL files of at most 256 MB
   (``feedback/feedback-0001.jsonl``, …), then every current object of the workspace outside its exports, each as
   ``objects/{key without ws/{ws}/}`` (jobs/workspace_export/objects.py: read through shared/ws_repo.py's read-only
   ``WorkspaceObjects``, whole, DEFLATE or STORE; one too large or badly named is listed in the manifest instead),
   into one streaming ZIP64 (zip_stream.py) cut into 64 MB parts of one S3 multipart upload,
   ``ws/{ws}/exports/{export id}/workspace-export.zip`` (shared/ws_repo.py ``ExportObjects``); then counts what it
   leaves out, each count a phase of its own before the completion: the personal memories and extraction cursors
   (``memory_counts``, memory.py) and how many people keep conversations (``conversation_counts``,
   conversations.py), ``Select COUNT`` only;
4. with less than ``TIME_RESERVE_MS`` left, or before an object it could not copy in the time left, closes the open
   file (no entry crosses an invocation), keeps the zip's
   unsent tail (under 5 MB; a larger one goes up as a part) in ``work/tail-{gen}`` and this invocation's
   central-directory records in ``work/cd-{gen}`` (both tagged ``voc-export=true``), renews the lock, records its
   progress, deletes the previous generation's tail (now inside its own) and re-invokes itself with its state (``run``);
5. when every entity is written: ``manifest.json``, the central directory (every generation's records), the ZIP64
   end records, the last part, then CompleteMultipartUpload with the ETags ListParts returns, every work object then
   deleted; the job is
   ``completed`` with its size, counts and ``expires_at`` (completion + 7 days); the starter gets a job notice
   (``job_type`` ``workspace_export``, shared/job_notices.py) and the lock is released.

Any failure (an AWS error, too many hand-overs, a row naming another workspace) aborts the upload (its work objects
deleted, best effort: one that stays expires by its tag), ends the job
``failed`` with the error's type only (or, for ``ExportRefused``, a message that says what to do) and releases the
lock. The starter gets a notice only when that outcome is written on the row (it was still queued or running): an
invocation the timeout or an out-of-memory kills writes nothing, nor does a hand-over Lambda drops (throttled past
``maxEventAge``), so its row stays ``running`` until the export page shows it ``failed`` ("The export stopped before
it finished") an hour later, when its lock is free again. Before completing,
an invocation with too little time left hands over once more, every entity written, and the next one completes. A
workspace's credentials are never read (no SSM or Secrets Manager grant).

An event whose run state cannot be read (a phase no release names, a value of the wrong type) fails the job the same
way when the row waits for the generation it names (no claim can be made from it): the upload it names aborted, the
lock released, the starter notified. One for another generation, or with no readable generation, changes nothing.

Env: ``FEEDBACK_TABLE``, ``AGGREGATES_TABLE``, ``MEMORY_TABLE``, ``CONVERSATIONS_TABLE``, ``WORKSPACES_TABLE``,
``PROJECTS_TABLE``, ``JOBS_TABLE``, ``PARTICIPANTS_TABLE`` (7.39.00: the project entities, projects.py; 8.00.00 also
the workspace's participants, participants.py),
``AGENTS_TABLE`` (7.80.00: the agents and workflows, agents.py), ``RADAR_TABLE`` (7.614.00: the workspace's own
Radar rows, entities.py ``radar``), ``RAW_DATA_BUCKET``; ``ENGINEERING_TABLE`` and
``ENGINEERING_WORKSPACE_BUCKET`` with the engineering agents only (3g3-c part 3, every workspace since 8.00.00: the
workspace's engineering rows and objects, engineering.py; since part 4 its objects are copied whole into the zip as
``engineering_objects/{key without ws/{ws}/}``, by the same ``_write_objects`` as the raw bucket's, from their own
checkpoint, the run state's ``engineering_objects``).
"""
from __future__ import annotations

import itertools
import os
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Final, Protocol

from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    ConnectionClosedError,
    IncompleteReadError,
    ReadTimeoutError,
    ResponseStreamingError,
)

from jobs.workspace_export.agents import ENTITIES as AGENT_ENTITIES
from jobs.workspace_export.agents import AgentsSource
from jobs.workspace_export.agents import check_cursor as check_agents_cursor
from jobs.workspace_export.conversations import ConversationCount, carried_state, fresh_state
from jobs.workspace_export.engineering import OBJECTS_ENTITY as ENGINEERING_OBJECTS
from jobs.workspace_export.engineering import EngineeringSource, objects_section
from jobs.workspace_export.engineering import check_after as check_engineering_after
from jobs.workspace_export.entities import (
    ENTITIES,
    FILE_CAP,
    ExportRefused,
    Source,
    check_pins_cursor,
    check_radar_cursor,
    check_settings_cursor,
    encode_row,
    manifest,
)
from jobs.workspace_export.library import LibrarySource
from jobs.workspace_export.memory import COUNTED
from jobs.workspace_export.objects import (
    BAD_NAME,
    CHUNK,
    GONE,
    MAX_OBJECT_BYTES,
    TOO_LARGE,
    TOO_SLOW,
    ObjectsState,
    entry_for,
    manifest_section,
    stored,
)
from jobs.workspace_export.objects import ENTITY as OBJECTS
from jobs.workspace_export.participants import ENTITIES as PARTICIPANT_ENTITIES
from jobs.workspace_export.participants import ParticipantsSource
from jobs.workspace_export.participants import check_cursor as check_participants_cursor
from jobs.workspace_export.plans import ENTITIES as PLAN_ENTITIES
from jobs.workspace_export.plans import PlansSource
from jobs.workspace_export.plans import check_cursor as check_plans_cursor
from jobs.workspace_export.projects import ENTITIES as PROJECT_ENTITIES
from jobs.workspace_export.projects import ProjectSource, add_tally, check_cursor
from jobs.workspace_export.secret_scan import (
    MAX_SCANNED_BYTES,
    NOT_SCANNED,
    REDACTED_COUNT,
    TRANSCRIPT_NOT_SCANNED,
    is_transcript,
    scanned_transcript,
    secret_scan_section,
)
from jobs.workspace_export.zip_stream import PartSink, ZipEntry, ZipState, ZipWriter
from shared import export_jobs
from shared.aws import get_dynamodb_resource, get_s3_client, invoke_lambda_async
from shared.carried_values import count_of, flag_or, is_count, mapping_or_empty
from shared.engagement_config import PARTICIPANTS_TABLE_ENV
from shared.erasure_jobs import refresh_lock, release_lock, release_quietly
from shared.export_jobs import EXPORT_JOB_TYPE, WORKSPACE_DELETING
from shared.ingest_tables import ingest_table
from shared.invocation_cost import instrumented_handler
from shared.job_notices import notify
from shared.jobs import has_time_left
from shared.logging import logger
from shared.tables import JOBS_TABLE_ENV, get_workspaces_table
from shared.timestamps import now_iso, parse_iso
from shared.warm_init import warm_at_init
from shared.workspace import ACTIVE
from shared.ws_repo import (
    PROJECTS_TABLE_ENV,
    WORKSPACE_FIELD,
    ExportObjects,
    ListedObject,
    OpenedObject,
    WorkspaceObjects,
    WorkspaceScope,
    WorkspaceTable,
    control_query,
    export_job_pk,
    message_scope,
    s3_prefix,
)

FEEDBACK_TABLE, AGGREGATES_TABLE, MEMORY_TABLE, CONVERSATIONS_TABLE, RAW_DATA_BUCKET = (
    os.environ.get(name, '') for name in ('FEEDBACK_TABLE', 'AGGREGATES_TABLE', 'MEMORY_TABLE', 'CONVERSATIONS_TABLE',
                                          'RAW_DATA_BUCKET'))
#: The project tables (7.39.00), by the names shared/project_keys.py ``project_partitions`` gives their partitions.
PROJECTS_TABLE, JOBS_TABLE, PARTICIPANTS_TABLE = (
    os.environ.get(name, '') for name in (PROJECTS_TABLE_ENV, JOBS_TABLE_ENV, PARTICIPANTS_TABLE_ENV))
#: voc-agents (7.80.00, agents.py): the workspace's agents and workflows.
AGENTS_TABLE: Final = os.environ.get('AGENTS_TABLE', '')
#: voc-engineering and voc-eng-workspace (3g3-c part 3, engineering.py): set only with the engineering agents; read
#: for every workspace's export (8.00.00).
ENGINEERING_TABLE: Final = os.environ.get('ENGINEERING_TABLE', '')
ENGINEERING_WORKSPACE_BUCKET: Final = os.environ.get('ENGINEERING_WORKSPACE_BUCKET', '')
#: voc-radar (7.614.00, entities.py ``radar``): the workspace's own Radar rows.
RADAR_TABLE: Final = os.environ.get('RADAR_TABLE', '')

#: Hand over to a fresh invocation when less than this remains (the 15-minute timeout's reserve: a part of up to
#: 64 MB, the work objects, the progress write and the invoke all fit in it).
TIME_RESERVE_MS: Final = 2 * 60 * 1000
#: The function's timeout (lib/stacks/workspace-export-worker.ts: 15 minutes).
TIMEOUT_MS: Final = 15 * 60 * 1000
#: What a fresh invocation can give one object: its timeout less the reserve, and a minute for its start (the claim,
#: the deleting check, the tail and the listing). An object allowed more is never started (objects.py, ``too_slow``);
#: one allowed less fits the next invocation, so a hand-over before it always makes progress.
FRESH_BUDGET_MS: Final = TIMEOUT_MS - TIME_RESERVE_MS - 60 * 1000
#: A runaway guard: an export this long means something is wrong; it fails loudly instead.
MAX_GENERATIONS: Final = 300
#: The bucket's lifecycle (lib/stacks/core-buckets.ts, held to these by a test): an export's zip expires
#: ``EXPORT_EXPIRATION_DAYS`` after its upload began, and an upload still open after ``ABORT_MULTIPART_DAYS`` is
#: aborted. So a run must end while the whole download window (``export_jobs.DOWNLOAD_DAYS``) still fits before the
#: expiry: 3 days from its creation, less an hour's margin; one that runs longer (a very large workspace, or starts
#: held up by throttling) fails, saying so, instead of completing a zip that would vanish inside its window.
EXPORT_EXPIRATION_DAYS: Final = 10
ABORT_MULTIPART_DAYS: Final = 7
MAX_RUN: Final = timedelta(days=min(EXPORT_EXPIRATION_DAYS - export_jobs.DOWNLOAD_DAYS,
                                    ABORT_MULTIPART_DAYS)) - timedelta(hours=1)
RAN_TOO_LONG: Final = 'Stopped after running for 3 days (the zip would expire inside its download window)'
ZIP_CONTENT_TYPE: Final = 'application/zip'
MANIFEST_NAME: Final = 'manifest.json'
#: The job row's phase once every entity is written: the manifest, the central directory, the upload's completion.
COMPLETING: Final = 'manifest'
_AWS_ERRORS: Final = (ClientError, BotoCoreError)
#: How many times one object's dropped read stream is resumed, and what counts as one dropping.
STREAM_RESUMES: Final = 2
_STREAM_ERRORS: Final = (ResponseStreamingError, ReadTimeoutError, ConnectionClosedError, IncompleteReadError)
#: The counts of the memory left out of the export (memory.py), after the objects and before the completion.
MEMORY_COUNTS: Final = 'memory_counts'
#: The count of the members' conversations (conversations.py, 7.24.00), never exported: after the memory counts.
CONVERSATION_COUNTS: Final = 'conversation_counts'
#: Every phase of a run, in order, each named: a checkpoint (and the job row's ``phase``) names the one it is in, so
#: a phase added in a later release never shifts a running export onto another.
PHASES: Final = (*ENTITIES, OBJECTS, MEMORY_COUNTS, CONVERSATION_COUNTS, COMPLETING)
#: What reading a carried run state raises when it is malformed (a phase no release names, a value of the wrong type
#: or shape).
#: ValueError only: every reader of a carried state raises it for bad input (shared/carried_values.py, ZipState,
#: ObjectsState), so a TypeError (a coding bug) surfaces as a crash instead of quietly failing a healthy export.
_MALFORMED: Final = (ValueError,)
MALFORMED_RUN: Final = 'Export failed (its hand-over state could not be read)'
#: (3g3-c part 4) A run handed over inside or past ``engineering_objects`` by a release from 7.424.00 until 7.509.00,
#: which listed the objects as rows.
OLD_ENGINEERING_CHECKPOINT: Final = ('Export failed: an earlier release listed the engineering objects before it '
                                     'handed over, and this release copies them instead. Start a new export.')


class OldEngineeringCheckpoint(ValueError):
    """A carried run state of a release from 7.424.00 until 7.509.00, inside or past ``engineering_objects``
    (``RunState.from_event``): the job fails with ``OLD_ENGINEERING_CHECKPOINT`` (``_fail_malformed``), never
    resumed."""


#: A checkpoint written before phases were named held an index into the 4b release's phases.
_PHASES_4B: Final = ('feedback', 'plugin_configs', 'feedback_forms', 'import_runs', 'erasure_jobs', 'workspace',
                     'members', 'audit', 'plugin_config_history', OBJECTS, COMPLETING)


def phase_of(value: object) -> str:
    """The phase a checkpoint names (an old numeric one by the 4b order); ValueError for anything else."""
    if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < len(_PHASES_4B):
        return _PHASES_4B[value]
    if isinstance(value, str) and value in PHASES:
        return value
    raise ValueError('not an export phase')


def _list(value: object, name: str) -> list[Any]:
    """``value``, a list (empty when absent); ValueError for anything else."""
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f'{name} is not a list')
    return value


def _names(value: object) -> list[str]:
    """One entity's file names: a list of strings; ValueError for anything else."""
    names = _list(value, 'files')
    if not all(isinstance(name, str) and name for name in names):
        raise ValueError('files is not a list of names')
    return list(names)


def next_phase(phase: str) -> str:
    return PHASES[PHASES.index(phase) + 1]



def _check_entity_cursor(phase: str, cursor: Mapping[str, Any], scope: WorkspaceScope) -> None:
    """What a carried entity cursor names, checked by its entity's own module (ValueError) before a Query is sent."""
    if phase in PROJECT_ENTITIES:
        check_cursor(cursor)  # the ids a project entity's cursor carries (projects.py)
    if phase in AGENT_ENTITIES:
        check_agents_cursor(cursor)  # the entries the agents' cursor carries (agents.py, 7.80.00)
    if phase in PLAN_ENTITIES:
        check_plans_cursor(cursor)  # the plans its cursor carries (plans.py, W6b)
    if phase == 'prototype_pins':
        check_pins_cursor(cursor)  # the pin form a prototype_pins cursor names (entities.py, 3h-S7)
    if phase == 'settings':
        check_settings_cursor(cursor)  # the settings kind its cursor names (entities.py, 7.614.00)
    if phase == 'radar':
        check_radar_cursor(cursor, scope)  # the Radar stage and partition its cursor names (entities.py, 7.614.00)
    if phase in PARTICIPANT_ENTITIES:
        check_participants_cursor(cursor)  # the stage and partitions its cursor names (participants.py, 8.00.00)

@dataclass
class RunState:
    """What one invocation hands the next (the event's ``run``)."""

    generation: int = 0
    upload_id: str = ''
    part: int = 1
    zip_state: ZipState = field(default_factory=ZipState)
    phase: str = PHASES[0]
    cursor: dict[str, Any] | None = None
    counts: dict[str, int] = field(default_factory=dict)
    files: dict[str, list[str]] = field(default_factory=dict)
    cd_generations: list[int] = field(default_factory=list)
    tail_generation: int | None = None
    objects: ObjectsState = field(default_factory=ObjectsState)
    #: Each count of the memory left out, as far as it went (memory.py ``MemorySource.count``).
    memory_counts: dict[str, dict[str, Any]] = field(default_factory=dict)
    #: Whether this run writes the memory entities: False for one resumed from a checkpoint of the 4b order already
    #: past them (its manifest then says the memory is not in it).
    memory_exported: bool = True
    #: The count of the conversations left out, as far as it went (conversations.py ``ConversationCount.count``).
    conversation_count: dict[str, Any] = field(default_factory=fresh_state)
    #: Whether this run counts the conversations: False for one resumed from a checkpoint of an earlier release
    #: already at the completion, past the count (its manifest then says they were not counted).
    conversations_counted: bool = True
    #: Whether this run writes the project entities (7.39.00): False for one resumed from a checkpoint of an earlier
    #: release already past them (its manifest then says the projects are not in it).
    projects_exported: bool = True
    #: Whether this run writes the prototypes' pins (7.353.00): False for one resumed past the entities from a
    #: checkpoint without the flag whose counts name no pins (from before 7.353.00, or one that found none: its
    #: manifest's note then says the pins may be incomplete, ``from_event``).
    pins_exported: bool = True
    #: Whether this run writes the settings (7.614.00): False for one resumed past the entities from a checkpoint of an
    #: earlier release (its manifest then says the settings are not in it).
    settings_exported: bool = True
    #: Whether this run writes the participants and the prioritization board (8.00.00): False for one resumed past the
    #: entities from a checkpoint of an earlier release (its manifest then says they are not in it).
    engagement_exported: bool = True
    #: (3g3-c part 4) The engineering objects' copy, as ``objects``' (its last key handled, bytes, skips and rates):
    #: the ``engineering_objects`` phase's checkpoint.
    engineering_objects: ObjectsState = field(default_factory=ObjectsState)

    @classmethod
    def from_event(cls, event: Mapping[str, Any], scope: WorkspaceScope) -> RunState:
        """The carried state (a fresh one for a start); ValueError, and only ValueError, for a part of the wrong shape,
        which
        ``handle_event`` turns into a failed job (``_fail_malformed``). Checked here: the generation (which a carried
        state must name), the part number, the upload id, the phase, the flags, the entity cursor (a mapping or
        none), the counts, the files, the central-directory generations and the tail's, the top level of the zip,
        objects and memory-count states (a mapping or none; inside them ``ZipState`` checks its offset and entries,
        ``ObjectsState`` its counts and measured rates, and a memory count's own fields are read as before), and the
        conversations' count whole (conversations.py ``carried_state``). A project entity's cursor has its
        ids checked (projects.py ``check_cursor``), the agents' its entries (agents.py ``check_cursor``), the
        prototypes' pins' its form id (entities.py ``check_pins_cursor``), and every key a cursor names is checked by
        the workspace layer before a Query is sent."""
        carried = event.get('run')
        if not isinstance(carried, Mapping):
            return cls()
        if 'generation' not in carried:
            raise ValueError('a carried run names no generation')
        raw_phase = carried.get('phase', PHASES[0])
        phase = phase_of(raw_phase)
        # Each flag a bool, or absent in a checkpoint of an earlier release (then derived from its phase).
        exported = flag_or(carried.get('memory_exported'), 'memory_exported',
                           default=not (isinstance(raw_phase, int) and phase in (OBJECTS, COMPLETING)))
        # A checkpoint from before 7.24.00 carries no such flag: one already at the completion is past the count.
        counted = flag_or(carried.get('conversations_counted'), 'conversations_counted', default=phase != COMPLETING)
        # A checkpoint from before 7.39.00 carries no such flag: one already past the entities is past the projects.
        projects = flag_or(carried.get('projects_exported'), 'projects_exported', default=phase in ENTITIES)
        # A checkpoint without the flag: one from before 7.401.00. At any entity it reaches the pins (the last one); past
        # the entities it wrote them if its counts name them (7.353.00 to 7.400.00 wrote them, flagless), and
        # otherwise it either passed them (from before 7.353.00) or found none: the manifest's note is true either way.
        written = 'prototype_pins' in mapping_or_empty(carried.get('counts'), 'counts')
        pins = flag_or(carried.get('pins_exported'), 'pins_exported', default=phase in ENTITIES or written)
        # A checkpoint from before 7.614.00 carries no such flag: at any entity it reaches the settings (the last one);
        # past the entities it passed them.
        settings = flag_or(carried.get('settings_exported'), 'settings_exported', default=phase in ENTITIES)
        # The same for one from before 8.00.00: at any entity it reaches the participants and the board (the last ones).
        engagement = flag_or(carried.get('engagement_exported'), 'engagement_exported', default=phase in ENTITIES)
        upload_id = carried.get('upload_id', '')
        if not isinstance(upload_id, str):
            raise ValueError('upload_id is not an upload id')
        part = count_of(carried.get('part', 1), 'part')
        if part < 1:
            raise ValueError('part is not a part number')
        tail = carried.get('tail_generation')
        cursor = carried.get('cursor')
        if isinstance(cursor, Mapping):
            _check_entity_cursor(phase, cursor, scope)
        listed = ENGINEERING_OBJECTS in mapping_or_empty(carried.get('counts'), 'counts')
        # (the run state's own ``engineering_objects`` checkpoint: written by 7.509.00 and later, ``to_json``)
        if 'engineering_objects' not in carried and PHASES.index(phase) >= PHASES.index(ENGINEERING_OBJECTS) and (
                listed or (phase == ENGINEERING_OBJECTS and cursor is not None)):
            # 7.424.00 until 7.509.00 listed these objects as JSONL rows (a cursor ``after``, a count): resumed inside,
            # the zip would hold part of that listing and then the objects; resumed past it (in ``objects`` or later),
            # the listing and none of the bytes, under a manifest saying every object is in it. Failed, saying so; a
            # new export starts clean.
            raise OldEngineeringCheckpoint(OLD_ENGINEERING_CHECKPOINT)
        engineering_objects = ObjectsState.from_json(mapping_or_empty(carried.get('engineering_objects'),
                                                                      'engineering_objects'))
        check_engineering_after(engineering_objects.after, scope)  # (3g3-c part 4: the objects' last key)
        return cls(
            engineering_objects=engineering_objects,
            memory_exported=exported, conversations_counted=counted, projects_exported=projects, pins_exported=pins,
            settings_exported=settings, engagement_exported=engagement,
            conversation_count=carried_state(carried.get('conversation_count'), scope),
            generation=count_of(carried['generation'], 'generation'), upload_id=upload_id, part=part,
            zip_state=ZipState.from_json(dict(mapping_or_empty(carried.get('zip'), 'zip')) or None),
            phase=phase,
            cursor=dict(mapping_or_empty(cursor, 'cursor')) if cursor is not None else None,
            counts={str(name): count_of(count, 'counts')
                    for name, count in mapping_or_empty(carried.get('counts'), 'counts').items()},
            files={str(name): _names(names) for name, names in mapping_or_empty(carried.get('files'), 'files').items()},
            cd_generations=[count_of(generation, 'cd_generations')
                            for generation in _list(carried.get('cd_generations'), 'cd_generations')],
            tail_generation=None if tail is None else count_of(tail, 'tail_generation'),
            objects=ObjectsState.from_json(mapping_or_empty(carried.get('objects'), 'objects')),
            memory_counts={str(what): dict(mapping_or_empty(state, 'memory_counts'))
                           for what, state in mapping_or_empty(carried.get('memory_counts'), 'memory_counts').items()})

    def to_json(self) -> dict[str, Any]:
        return {'generation': self.generation, 'upload_id': self.upload_id, 'part': self.part,
                'zip': self.zip_state.to_json(), 'phase': self.phase, 'cursor': self.cursor, 'counts': dict(self.counts),
                'files': {name: list(names) for name, names in self.files.items()},
                'cd_generations': list(self.cd_generations), 'tail_generation': self.tail_generation,
                'objects': self.objects.to_json(),
                'memory_counts': {what: dict(state) for what, state in self.memory_counts.items()},
                'memory_exported': self.memory_exported,
                'conversation_count': dict(self.conversation_count),
                'conversations_counted': self.conversations_counted,
                'projects_exported': self.projects_exported, 'pins_exported': self.pins_exported,
                'settings_exported': self.settings_exported, 'engagement_exported': self.engagement_exported,
                'engineering_objects': self.engineering_objects.to_json()}


class _HandOver(Exception):
    """The time ran low between rows: the open file is closed and the run's cursor is where to resume."""


@dataclass
class _Progress:
    """Where one entity's writing stands in this invocation: its next cursor and its open file."""

    resume: dict[str, Any] | None
    entry: ZipEntry | None = None


class _Writable(Protocol):
    """Where ``ExportRun._copy`` writes an object's bytes: a zip entry, or (W7d) a transcript's buffer."""

    def write(self, data: bytes) -> object: ...


@dataclass
class _Buffer:
    """A transcript's bytes, read whole before they are scanned (``ExportRun._scanned_entry``)."""

    data: bytearray = field(default_factory=bytearray)

    def write(self, data: bytes) -> None:
        self.data += data


class ExportRun:
    """One invocation of one export (see the module docstring)."""

    def __init__(self, scope: WorkspaceScope, export_id: str, row: Mapping[str, Any], run: RunState,
                 event: Mapping[str, Any], context: Any) -> None:
        self.scope = scope
        self.export_id = export_id
        self.row = row
        self.run = run
        self.event = event
        self.context = context
        resource = get_dynamodb_resource()
        self.jobs: WorkspaceTable = ingest_table(scope, resource, AGGREGATES_TABLE)
        self.workspaces = get_workspaces_table()
        projects = ProjectSource(scope, *(ingest_table(scope, resource, name)
                                          for name in (PROJECTS_TABLE, JOBS_TABLE, PARTICIPANTS_TABLE)))
        s3 = get_s3_client()
        # voc-agents itself, for the rows keyed outside the workspace's: the plans its registry lists (W6b) and the
        # engineering agents' rows (W7d), each checked to be the workspace's before it is read
        agents = resource.Table(AGENTS_TABLE) if AGENTS_TABLE else None
        engineering = EngineeringSource(
            scope, ingest_table(scope, resource, ENGINEERING_TABLE) if ENGINEERING_TABLE else None,
            WorkspaceObjects(scope, s3, ENGINEERING_WORKSPACE_BUCKET) if ENGINEERING_WORKSPACE_BUCKET else None, agents)
        self.source = Source(scope, ingest_table(scope, resource, FEEDBACK_TABLE), self.jobs, self.workspaces,
                             ingest_table(scope, resource, MEMORY_TABLE), projects,
                             LibrarySource(scope, ingest_table(scope, resource, PROJECTS_TABLE)),
                             AgentsSource(scope, ingest_table(scope, resource, AGENTS_TABLE)), engineering,
                             ingest_table(scope, resource, RADAR_TABLE) if RADAR_TABLE else None,
                             # (W6b) voc-agents itself for the plans its registry lists (plans.py)
                             PlansSource(scope, ingest_table(scope, resource, AGENTS_TABLE), agents),
                             # (8.00.00) voc-participants through the workspace's view (participants.py)
                             ParticipantsSource(scope, ingest_table(scope, resource, PARTICIPANTS_TABLE)))
        # voc-conversations through the workspace's view (shared/ingest_tables.py: ``ws_table`` in a workspace).
        self.conversations = ConversationCount(scope, ingest_table(scope, resource, CONVERSATIONS_TABLE))
        self.objects = ExportObjects(scope, s3, RAW_DATA_BUCKET)
        self.workspace_objects = WorkspaceObjects(scope, s3, RAW_DATA_BUCKET)
        self.zip_key = self.objects.key(export_id, export_jobs.ZIP_NAME)
        self.created = parse_iso(row.get('created_at')) or datetime.now(UTC)
        self.records = bytearray()

    # ── The run ─────────────────────────────────────────────────────────────────────────────────────────────

    def execute(self) -> dict[str, Any]:
        """The invocation's outcome; any AWS error, refusal or too-large export fails the job."""
        try:
            outcome = self._execute()
        except ExportRefused as error:
            # A message of our own, which names no row: it says what to do.
            failure, message = type(error).__name__, str(error)
        except (*_AWS_ERRORS, ValueError, RuntimeError) as error:
            failure = type(error).__name__
            message = f'Export failed ({failure})'
        else:
            return outcome
        # The error TYPE only: a message (or a traceback) could quote a row back into the logs.
        logger.error('Workspace export failed', extra={'export_id': self.export_id, 'error_type': failure})
        return self.fail(message)

    def _execute(self) -> dict[str, Any]:
        if self.run.generation >= MAX_GENERATIONS:
            return self.fail('Stopped after too many hand-overs')
        if datetime.now(UTC) - self.created >= MAX_RUN:
            return self.fail(RAN_TOO_LONG)
        if self._deleting():
            return self._cancel()
        if self.run.generation == 0:
            self.run.upload_id = self.objects.start_upload(self.zip_key, ZIP_CONTENT_TYPE)
        sink = PartSink(self._upload_part, next_part=self.run.part, tail=self._tail())
        writer = ZipWriter(sink, self.created, self.run.zip_state)
        try:
            self._write_entities(writer)
        except _HandOver:
            return self._hand_over(sink, writer)
        if not self._time_left():
            # Every entity, the objects and the counts are done (phase COMPLETING): the next invocation completes.
            return self._hand_over(sink, writer)
        return self._complete(sink, writer)

    def _time_left(self) -> bool:
        return has_time_left(self.context, TIME_RESERVE_MS)

    def _write_entities(self, writer: ZipWriter) -> None:
        """Every phase from the run's on, up to the completion: the entities, the workspace's objects, the counts of
        the memory and the conversations left out; ``_HandOver`` when the time runs low."""
        while self.run.phase in ENTITIES:
            entity = self.run.phase
            if entity == ENGINEERING_OBJECTS:
                # (3g3-c part 4) Objects, not rows: copied whole as the raw bucket's are, from their own checkpoint.
                bucket = self.source.engineering.objects()
                if bucket is not None:
                    self._write_objects(writer, bucket, self.run.engineering_objects, ENGINEERING_OBJECTS)
            else:
                cursor = self.run.cursor or self.source.first_cursor(entity, self.created.date())
                if cursor is not None:
                    self._write_entity(writer, entity, cursor)
            self.run.phase = next_phase(entity)
            self.run.cursor = None
        if self.run.phase == OBJECTS:
            self._write_objects(writer, self.workspace_objects, self.run.objects, OBJECTS)
            self.run.phase = next_phase(OBJECTS)
        if self.run.phase == MEMORY_COUNTS:
            self._count_memory_left_out()
            self.run.phase = next_phase(MEMORY_COUNTS)
        if self.run.phase == CONVERSATION_COUNTS:
            if not self.conversations.count(self.run.conversation_count, self._time_left):
                raise _HandOver
            self.run.phase = next_phase(CONVERSATION_COUNTS)

    # ── The workspace's objects (objects.py) ────────────────────────────────────────────────────────────────

    def _write_objects(self, writer: ZipWriter, bucket: WorkspaceObjects, state: ObjectsState, folder: str) -> None:
        """Every current object of the workspace in ``bucket`` after ``state``'s last key, a listing page at a time,
        each as ``{folder}/…`` (the raw bucket's ``objects``, since 3g3-c part 4 also the engineering workspace
        bucket's ``engineering_objects``, each with its own state); the last key handled is the checkpoint, so a
        hand-over (``_HandOver``) between any two objects resumes right after it."""
        while True:
            page = bucket.list_page(state.after)
            for listed in page.objects:
                if not self._time_left():
                    raise _HandOver
                self._write_object(writer, listed, bucket, state, folder)
                state.after = listed.key
            if page.following is None:
                return
            state.after = page.following

    def _write_object(self, writer: ZipWriter, listed: ListedObject, bucket: WorkspaceObjects, state: ObjectsState,
                      folder: str) -> None:
        """One object as its entry, whole; or listed as not included; ``_HandOver`` before one that would not fit in
        the time left at its kind's measured rate. One that would not fit even a fresh invocation's budget
        (``FRESH_BUDGET_MS``) is listed ``too_slow`` instead of started."""
        if listed.key.endswith('/') and listed.size == 0:
            return  # a folder marker (a console's "create folder"): no object, nothing to list
        name, why = entry_for(self.scope, listed.key, folder)
        relative = listed.key.removeprefix(s3_prefix(self.scope))
        if name is None:
            state.skip(relative, listed.size, BAD_NAME, why)
            return
        if listed.size > MAX_OBJECT_BYTES:
            state.skip(relative, listed.size, TOO_LARGE)
            return
        # Opened first: its kind (STORE or DEFLATE) comes with its content type, before any byte is read.
        opened = bucket.open(listed.key)
        if opened is None:
            state.skip(relative, listed.size, GONE)
            return
        store = stored(opened.content_type, listed.key)
        allowed_ms = state.seconds_for(opened.size, store) * 1000
        if opened.size > MAX_OBJECT_BYTES or allowed_ms >= FRESH_BUDGET_MS or not self._fits(allowed_ms):
            opened.body.close()
            if opened.size > MAX_OBJECT_BYTES:
                # Replaced by a larger version since it was listed.
                state.skip(relative, opened.size, TOO_LARGE)
            elif allowed_ms >= FRESH_BUDGET_MS:
                state.skip(relative, opened.size, TOO_SLOW)
            else:
                raise _HandOver
            return
        started = time.monotonic()
        if folder == ENGINEERING_OBJECTS and is_transcript(listed.key):
            # (8.00.00, W7d) a session transcript is scanned for credentials before it is written
            entry = self._scanned_entry(writer, name, listed.key, opened, bucket)
            if entry is None:
                state.skip(relative, opened.size, NOT_SCANNED, TRANSCRIPT_NOT_SCANNED)
                return
            store = False
        else:
            entry = writer.open_entry(name, store=store)
            self._copy(entry, listed.key, opened, bucket)
        self._close(entry)
        state.measured(store, entry.size, time.monotonic() - started)
        state.copied_bytes += entry.size
        self.run.counts[folder] = self.run.counts.get(folder, 0) + 1

    def _scanned_entry(self, writer: ZipWriter, name: str, key: str, opened: OpenedObject,
                       bucket: WorkspaceObjects) -> ZipEntry | None:
        """(W7d) A transcript read whole, redacted (secret_scan.py ``scanned_transcript``, its matches counted) and
        written as its entry (DEFLATE), still open; None, nothing written, when it cannot be scanned (over
        ``MAX_SCANNED_BYTES``, or not UTF-8)."""
        if opened.size > MAX_SCANNED_BYTES:
            opened.body.close()
            return None
        read = _Buffer()
        self._copy(read, key, opened, bucket)
        scanned = scanned_transcript(bytes(read.data))
        if scanned is None:
            return None
        body, found = scanned
        self._add({REDACTED_COUNT: found} if found else {})
        entry = writer.open_entry(name, store=False)
        entry.write(body)
        return entry

    def _copy(self, entry: _Writable, key: str, opened: OpenedObject, bucket: WorkspaceObjects) -> None:
        """``opened``'s bytes into ``entry``. A read stream that drops (a reset or timed-out connection, a short body)
        is resumed from the byte reached, on the same version (``WorkspaceObjects.resume``), at most
        ``STREAM_RESUMES`` times; past that, or when the object changed meanwhile, the error is raised (the entry is
        part-written, so the export fails rather than hold a spliced object)."""
        body, copied, resumes = opened.body, 0, 0
        try:
            while copied < opened.size:
                try:
                    chunk = body.read(CHUNK)
                except _STREAM_ERRORS:
                    resumes += 1
                    if resumes > STREAM_RESUMES or not opened.etag:
                        raise
                    logger.warning('export object stream dropped, resuming',
                                   extra={'resume': resumes, 'at_byte': copied})
                    body.close()
                    body = bucket.resume(key, copied, opened.etag)
                    continue
                if not chunk:
                    # botocore raises IncompleteReadError first; should that change, a short object still never
                    # ends its entry quietly.
                    raise IncompleteReadError(actual_bytes=copied, expected_bytes=opened.size)
                entry.write(chunk)
                copied += len(chunk)
        finally:
            body.close()

    def _fits(self, allowed_ms: float) -> bool:
        """Whether a copy allowed ``allowed_ms`` ends before this invocation's reserve."""
        return allowed_ms < self.context.get_remaining_time_in_millis() - TIME_RESERVE_MS

    def _write_entity(self, writer: ZipWriter, entity: str, cursor: dict[str, Any]) -> None:
        """One entity's rows as JSONL files from ``cursor`` on. Its open file always ends in this invocation (at the
        entity's end, at ``FILE_CAP``, or before a hand-over, the run's cursor then right after its last row)."""
        progress = _Progress(cursor)
        out_of_time = self._write_pages(writer, entity, progress)
        if progress.entry is not None:
            self._close(progress.entry)
        if out_of_time:
            self.run.cursor = progress.resume
            raise _HandOver

    def _write_pages(self, writer: ZipWriter, entity: str, progress: _Progress) -> bool:
        """The entity's pages from ``progress.resume`` on; True when the time ran low (``progress.resume`` is then
        right after the last row written)."""
        while progress.resume is not None:
            if not self._time_left():
                return True
            page = self.source.page(entity, progress.resume)
            for row in page.rows:
                if not self._time_left():
                    return True
                line = encode_row(row.item)
                if progress.entry is not None and progress.entry.size + len(line) > FILE_CAP:
                    self._close(progress.entry)
                    progress.entry = None
                progress.entry = progress.entry or self._open(writer, entity)
                progress.entry.write(line)
                self.run.counts[entity] = self.run.counts.get(entity, 0) + 1
                self._add(row.tally)
                progress.resume = row.after
            # A page's own counts (the project registry's, projects.py) only once every row of it is written: a
            # page cut by a hand-over is read again from its last row, and counts then. A row's own counts go with
            # the row.
            self._add(page.tally)
            progress.resume = page.following
        return False

    def _add(self, tally: Mapping[str, int]) -> None:
        add_tally(self.run.counts, tally)  # projects.py: at most 50 unclassified entries carried, (more) included

    def _open(self, writer: ZipWriter, entity: str) -> ZipEntry:
        files = self.run.files.setdefault(entity, [])
        name = f'{entity}/{entity}-{len(files) + 1:04d}.jsonl'
        files.append(name)
        return writer.open_entry(name)

    def _close(self, entry: ZipEntry) -> None:
        self.records += entry.close()

    def _upload_part(self, number: int, body: bytes) -> None:
        self.objects.upload_part(self.zip_key, self.run.upload_id, number, body)

    def _work_key(self, name: str) -> str:
        return self.objects.key(self.export_id, export_jobs.WORK_FOLDER, name)

    def _tail(self) -> bytes:
        if self.run.tail_generation is None:
            return b''
        return self.objects.read_object(self._work_key(f'tail-{self.run.tail_generation}'))

    # ── Hand-over and completion ────────────────────────────────────────────────────────────────────────────

    def _hand_over(self, sink: PartSink, writer: ZipWriter) -> dict[str, Any]:
        if self._deleting():
            return self._cancel()
        generation = self.run.generation
        previous_tail = self.run.tail_generation
        next_part, tail = sink.hand_over()
        self.run.tail_generation = None
        if tail:
            self.objects.put_work_object(self._work_key(f'tail-{generation}'), tail)
            self.run.tail_generation = generation
        if self.records:
            self.objects.put_work_object(self._work_key(f'cd-{generation}'), bytes(self.records))
            self.run.cd_generations.append(generation)
        self.run.part = next_part
        self.run.zip_state = writer.state
        now = datetime.now(UTC)
        refresh_lock(self.jobs, export_job_pk(self.scope), self.export_id, now)
        progressed = export_jobs.record_progress(self.jobs, self.export_id, generation, {
            'progress_at': now.isoformat(),
            'phase': self.run.phase,
            'counts': dict(self.run.counts)})
        if not progressed:
            return self._stop(previous_tail)
        # The previous generation's tail is in this one's (the sink began with it): nothing reads it again.
        if previous_tail is not None and previous_tail != self.run.tail_generation:
            self._delete_work_object(f'tail-{previous_tail}')
        self.run.generation = generation + 1
        invoke_lambda_async(self.context.function_name, {**self.event, 'run': self.run.to_json()})
        return {'status': 'continued', 'export_id': self.export_id, 'generation': self.run.generation}

    def _complete(self, sink: PartSink, writer: ZipWriter) -> dict[str, Any]:
        if self._deleting():
            return self._cancel()
        completed = datetime.now(UTC)
        daily_total = self.source.daily_total()
        entry = writer.open_entry(MANIFEST_NAME)
        entry.write(manifest(
            export_id=self.export_id, scope=self.scope, workspace=self._workspace_names(),
            created_at=self.created.isoformat(), completed_at=completed.isoformat(), files=self.run.files,
            counts=self.run.counts, daily_total=daily_total,
            objects=manifest_section(self.run.counts.get(OBJECTS, 0), self.run.objects),
            memory_left_out=self._memory_left_out(), memory_exported=self.run.memory_exported,
            conversations=self._conversations_left_out(), projects_exported=self.run.projects_exported,
            pins_exported=self.run.pins_exported, settings_exported=self.run.settings_exported,
            engagement_exported=self.run.engagement_exported, engineering=self._engineering_section()))
        self._close(entry)
        exported = self.run.counts.get('feedback', 0)
        if exported != daily_total:
            # Reported, not fatal: an item without a date, an expired counter or an arrival during the run.
            logger.warning('Workspace export counts differ from daily_total',
                           extra={'export_id': self.export_id, 'feedback': exported, 'daily_total': daily_total})
        # Each generation's records read and streamed into the parts in turn (never joined: memory stays at about
        # one part plus one generation's records), then this invocation's.
        earlier = (self.objects.read_object(self._work_key(f'cd-{generation}'))
                   for generation in self.run.cd_generations)
        writer.finish(itertools.chain(earlier, [bytes(self.records)]))
        uploaded = sink.close()
        parts = self.objects.list_parts(self.zip_key, self.run.upload_id)
        if [part['PartNumber'] for part in parts] != list(range(1, uploaded + 1)):
            raise RuntimeError('the upload does not hold every part')
        # The row re-checked right before the zip exists: an erasure that marked it since this invocation's claim
        # (whose sweep may have run before the upload began) stops it here; one that marks it after this write
        # comes before that erasure's sweep, which aborts the upload or deletes the zip.
        if not export_jobs.record_progress(self.jobs, self.export_id, self.run.generation, {
                'progress_at': now_iso(), 'phase': COMPLETING}):
            return self._stop(None)
        self.objects.complete_multipart_upload(self.zip_key, self.run.upload_id, parts)
        # The zip is whole: its work objects (the records in it, the last tail) have no reader left.
        self._delete_work_objects(None)
        return self._finish(export_jobs.EXPORT_COMPLETED, {
            'completed_at': completed.isoformat(), 'expires_at': export_jobs.expires_at(completed),
            'counts': dict(self.run.counts), 'size_bytes': writer.state.offset, 'phase': COMPLETING})

    def _engineering_section(self) -> dict[str, Any]:
        """The manifest's ``engineering``: whether the engineering scope's data is in it and why, and (3g3-c part 4)
        when it is, its objects' section (engineering.py ``objects_section``)."""
        engineering = self.source.engineering
        section: dict[str, Any] = {'exported': engineering.exported(), 'note': engineering.note()}
        if engineering.exported():
            section['objects'] = objects_section(self.run.counts.get(ENGINEERING_OBJECTS, 0),
                                                 self.run.engineering_objects)
            section['secret_scan'] = secret_scan_section(self.run.counts)   # (8.00.00, W7d)
        return section

    def _count_memory_left_out(self) -> None:
        """Count the personal memories and the extraction cursors (never exported: memory.py), each from where the
        run's checkpoint left it. Each invocation reads at least one page of a count; after a page with more to
        count, ``_HandOver`` once the time has reached ``TIME_RESERVE_MS``, and the next invocation goes on from the
        checkpoint. So the counts eat into the completion's reserve by one page of each at most (two Queries here, and
        one for the conversations' count, conversations.py, which keeps the same contract)."""
        for what in COUNTED:
            state = self.run.memory_counts.setdefault(what, {})
            if not self.source.memory.count(what, state, self._time_left):
                raise _HandOver

    def _memory_left_out(self) -> dict[str, tuple[int, bool]]:
        """``{what: (count, complete)}`` for the manifest (none for an export checkpointed before the counts)."""
        return {what: (int(state.get('total') or 0), bool(state.get('done')))
                for what, state in self.run.memory_counts.items()}

    def _conversations_left_out(self) -> int | None:
        """How many people have any conversation, for the manifest (the phase ends only once the count is done);
        None for a run that never counted them (resumed from an earlier release's checkpoint already at the
        completion)."""
        if not self.run.conversations_counted:
            return None
        return self.run.conversation_count['people']

    def _workspace_names(self) -> dict[str, Any]:
        page = control_query(self.scope, self.workspaces, 'meta', sort_condition='#sk = :meta',
                             ExpressionAttributeNames={'#sk': 'sk'}, ExpressionAttributeValues={':meta': 'META'},
                             ConsistentRead=True)
        items = page.get('Items') or []
        return dict(items[0]) if items else {}

    def _deleting(self) -> bool:
        """The workspace's ``META`` is gone or no longer ``active`` (its delete began)."""
        return self._workspace_names().get('status') != ACTIVE

    # ── The end ─────────────────────────────────────────────────────────────────────────────────────────────

    def _abort(self) -> None:
        if not self.run.upload_id:
            return
        try:
            self.objects.abort_multipart_upload(self.zip_key, self.run.upload_id)
        except _AWS_ERRORS as error:
            # The raw bucket's `abort-incomplete-uploads` lifecycle rule aborts an upload 7 days after it began
            # (lib/stacks/core-buckets.ts ABORT_MULTIPART_DAYS), and an erasure aborts it at once.
            logger.warning('Could not abort the export upload', extra={'error_type': type(error).__name__})

    def _delete_work_objects(self, previous_tail: int | None) -> None:
        """Every work object of this export the run knows of (each generation's central-directory records, this and
        the last tail), best effort: one that stays expires by its tag."""
        names = [f'cd-{generation}' for generation in self.run.cd_generations]
        names += [f'tail-{generation}' for generation in (previous_tail, self.run.tail_generation)
                  if generation is not None]
        for name in dict.fromkeys(names):
            self._delete_work_object(name)

    def _delete_work_object(self, name: str) -> None:
        """One work object, best effort: one that stays expires by its tag."""
        try:
            self.objects.delete_work_object(self._work_key(name))
        except _AWS_ERRORS as error:
            logger.warning('Could not delete an export work object', extra={'error_type': type(error).__name__})

    def _stop(self, previous_tail: int | None) -> dict[str, Any]:
        """The row no longer reads running at this generation (an erasure marked it erased, or another invocation
        holds it): nothing this export wrote may stay. Its upload goes, and every work object it knows of."""
        # The row says why (an erasure's mark carries export_jobs.ERASED_DURING_EXPORT); nothing more is written.
        logger.warning('Workspace export row moved on (erased, or another invocation holds it); this invocation stops',
                       extra={'export_id': self.export_id})
        self._abort()
        self._delete_work_objects(previous_tail)
        return {'status': 'stopped', 'export_id': self.export_id}

    def _cancel(self) -> dict[str, Any]:
        self._abort()
        return self._finish(export_jobs.EXPORT_CANCELLED, {'error': WORKSPACE_DELETING})

    def fail(self, error: str) -> dict[str, Any]:
        """End the job ``failed`` with ``error`` (no row content in it), the upload aborted, the lock released, and
        every work object it knows of deleted: with the upload gone, nothing reads them (a row that moved on: nothing
        this export wrote may stay)."""
        self._abort()
        outcome = self._finish(export_jobs.EXPORT_FAILED, {'error': error})
        self._delete_work_objects(None)
        return outcome

    def fail_awaited(self, generation: int, error: str) -> dict[str, Any]:
        """End the job ``failed`` for an event no generation can be claimed from (``_fail_malformed``), only while
        the row still waits for ``generation`` (shared/export_jobs.py ``fail_awaited``: the condition is in the
        write). Written first, so a claim that lands meanwhile keeps its run, its upload and its lock; then the
        upload aborted, the lock released, the starter notified and the work objects the event still names deleted,
        as any failure does (REVIEW-3 workspace-01: they stayed until their tag expired them)."""
        if not export_jobs.fail_awaited(self.jobs, self.export_id, generation, {'error': error}):
            return {'status': 'not_claimed', 'export_id': self.export_id}
        self._abort()
        outcome = self._after_finish(export_jobs.EXPORT_FAILED, written=True)
        self._delete_work_objects(None)
        return outcome

    def _finish(self, status: str, fields: Mapping[str, Any]) -> dict[str, Any]:
        written = export_jobs.finish_job(self.jobs, self.export_id, status, fields)
        return self._after_finish(status, written=written)

    def _after_finish(self, status: str, *, written: bool) -> dict[str, Any]:
        # The job already reads finished; a lock that cannot be released goes stale after an hour anyway.
        release_quietly(lambda: release_lock(self.jobs, export_job_pk(self.scope), self.export_id, datetime.now(UTC)),
                        'workspace export')
        if written:
            notify(self.row.get('started_by_sub'), self.export_id, status, job_type=EXPORT_JOB_TYPE)
        return {'status': status, 'export_id': self.export_id}


def handle_event(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """One invocation of an export (see the module docstring)."""
    refused, scope = message_scope(event)
    export_id = event.get('export_id')
    if refused or scope is None or not export_jobs.is_export_id(export_id):
        logger.error('Export event without a valid workspace and export id')
        return {'status': 'ignored'}
    jobs = ingest_table(scope, get_dynamodb_resource(), AGGREGATES_TABLE)
    try:
        run = RunState.from_event(event, scope)
    except _MALFORMED as error:
        return _fail_malformed(scope, export_id, jobs, event, context, error)
    row = export_jobs.claim_generation(jobs, export_id, run.generation, datetime.now(UTC))
    if row is None:
        logger.info('Export generation not claimed (missing, finished, a duplicate or late)',
                    extra={'export_id': export_id, 'generation': run.generation})
        return {'status': 'not_claimed', 'export_id': export_id}
    export = ExportRun(scope, export_id, row, run, event, context)
    if row.get(WORKSPACE_FIELD) != scope.ws:
        return export.fail('The job row names another workspace')
    return export.execute()


def _named_work(carried: Mapping[str, Any], generation: int) -> tuple[list[int], int | None]:
    """The work objects a malformed run state names, for its failure to delete: its central-directory generations
    and its tail when both read as counts, else every generation before ``generation`` (at most ``MAX_GENERATIONS``,
    each a delete of a key that may be gone already)."""
    tail, written = carried.get('tail_generation'), carried.get('cd_generations')
    if (tail is None or is_count(tail)) and isinstance(written, list) and all(is_count(g) for g in written):
        return [g for g in written if is_count(g)], tail if is_count(tail) else None
    every = list(range(min(generation, MAX_GENERATIONS)))
    return every, every[-1] if every else None


def _fail_malformed(scope: WorkspaceScope, export_id: str, jobs: WorkspaceTable, event: Mapping[str, Any],
                    context: Any, error: Exception) -> dict[str, Any]:
    """An event whose run state cannot be read: no generation can be claimed from it, and left alone its row would
    wait an hour for its stale lock. When the row waits for the generation the event names
    (shared/export_jobs.py ``awaits_generation``, beside the claim's own conditions, read first), the job ends
    ``failed`` by a write that carries the same condition (``ExportRun.fail_awaited``), so a claim that lands between
    the read and the write keeps its run; then the upload the state names is aborted when it names one, the lock
    released, the starter notified and the work objects it names (each generation a count) deleted. Any other event
    changes nothing."""
    logger.error('Workspace export run state could not be read',
                 extra={'export_id': export_id, 'error_type': type(error).__name__})
    carried = event.get('run')
    carried = carried if isinstance(carried, Mapping) else {}
    generation = carried.get('generation')
    found = jobs.get_item(export_jobs.job_key(scope, export_id), ConsistentRead=True).get('Item')
    # ``awaits_generation`` checks the generation is a count too; this ``is_count`` is here for the type checker, so
    # ``generation`` reaches ``fail_awaited`` as an int.
    if not isinstance(found, Mapping) or not is_count(generation) \
            or not export_jobs.awaits_generation(found, generation):
        # Not the generation the row waits for (a late or repeated event, another invocation's row now, or no
        # generation named): nothing is written, as for any event the claim refuses.
        return {'status': 'not_claimed', 'export_id': export_id}
    upload_id = carried.get('upload_id')
    written, tail = _named_work(carried, generation)
    run = RunState(upload_id=upload_id if isinstance(upload_id, str) else '', cd_generations=written,
                   tail_generation=tail)
    message = str(error) if isinstance(error, OldEngineeringCheckpoint) else MALFORMED_RUN
    return ExportRun(scope, export_id, dict(found), run, event, context).fail_awaited(generation, message)


# Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
warm_at_init(get_dynamodb_resource, get_s3_client)


@instrumented_handler
def lambda_handler(event: dict, context: Any) -> dict:
    return handle_event(event, context)

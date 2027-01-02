"""voc-workspace-delete: a workspace's hard delete (docs/multi-workspace.md, "Export and delete", steps 3 and 4;
decision 17).

Started by ``POST /me/workspaces/current/delete`` (shared/workspace_deletes.py ``request_delete``: the workspace
``deleting``, its job row ``WSDELETE`` / ``{ws}`` ``waiting``) with ``{workspace_id}``, the workspace named from the
request's resolved membership only; resumed by ``POST /platform/workspaces/{ws}/delete/resume``. Each invocation:

1. reads the workspace from its event (``message_scope``) and claims its generation on the job row (shared/
   workspace_deletes.py ``claim_generation``: a duplicate, stale or late delivery claims nothing and stops); the row
   must name the same workspace, and it, not the event, says where the run is (``_take_phase_from_the_row``: a row
   ``waiting`` or in the fence runs the fence; a resume with no checkpoint starts at the row's phase);
2. **the fence** (phase ``fence``, generation 0 and the waiting ones after it): nothing is deleted before the row's
   ``fence_at`` (``deleting_at`` + 21 minutes: every writer's cached ``active`` has expired and the invocation each
   was running has ended, shared/ws_repo.py ``workspace_is_active``). It sleeps toward it ``FENCE_STEP_SECONDS`` at
   a time, handing over after each step (so a waiting delete holds a reserved slot only briefly); at the fence it
   moves the row ``waiting`` → ``running`` (``begin_sweeps``), which a cancel races for on the same row: one of the
   two wins, and a lost race stops here, having deleted nothing;
3. runs ``SWEEPS`` (sweeps.py) in order, each a named phase, a page at a time from its checkpointed cursor; with
   less than ``TIME_RESERVE_MS`` left it records its checkpoint on the row and re-invokes itself, the event carrying
   the next generation only (the next invocation reads the checkpoint from the row). Every invocation past the fence
   first reads the workspace's ``META``: one that reads ``active`` stops the job (``failed``), whatever the phase;
4. **verifies** (``verify``; 8.00.00, G109: at least one check for every sweep of ``SWEEPS``, ``VERIFY_CHECKS``):
   each prefix and partition a sweep named must hold nothing, checked positively one by one: every partition the
   inventory lists (each partition family's, the counters' with the workspace's every-counter index, each owner
   list's named partitions with the list, each listed project's partitions with the registry), each fixed partition,
   the workspace's versions and open uploads (in the raw bucket and the import bucket), its credentials path, its MCP
   credentials, its review link registry and its control partition. What a pass found left is kept per sweep
   (``verified``: every sweep named, 0 for one found empty; counts, never a key) on the job row and, on a completion,
   the completed audit row. A key no sweep names is beyond it (TENETS.md D5's gaps). Anything found sends the job back
   to the first sweep once (every sweep is idempotent), then fails it naming the checks left (never a key),
   checkpointed at the first sweep with its rounds reset, so a resume sweeps and verifies again;
5. deletes its inventory and the export LOCK it held to the end, writes the platform's ``completed`` audit row
   (counts and the verify pass's report, never a row's content) and ends the job
   ``completed``. Kept: ``AUDIT#WS#{ws}``, the tombstones, ``AUDIT#workspace-deletes``, the job row, ``SLUG#{slug}``
   (marked ``deleted_at``, reserved for good; a discard's ``default`` is released instead) and, until their TTL, the idempotency claims; backups and logs until
   they expire (TENETS.md D5's gaps).

A late upload's event (``late_uploads``, shared/late_uploads.py; 8.00.00, G108), sent by the import trigger for a file
that landed in the workspace while it was not active, claims no generation: once the delete has begun deleting and may
have passed its ``import_objects`` sweep (``LATE_SWEPT_PHASES``), it sweeps the workspace's ``ws/{ws}/`` of the import
bucket again and records the counts (late_uploads.py).

Any failure (an AWS error, a refusal of the layer, too many hand-overs) ends the job ``failed`` with the error's type
only and its checkpoint on the row: a platform admin resumes it from there (a hand-over whose invoke fails fails the
row the same way, then raises). An invocation the timeout kills writes
nothing; the job reads ``failed`` an hour later and resumes the same way. No retry of its own (``retryAttempts`` 0),
events older than 40 minutes dropped, at most ``MAX_GENERATIONS``, two invocations at once in the deployment.

Env: ``FEEDBACK_TABLE``, ``AGGREGATES_TABLE``, ``MEMORY_TABLE``, ``WATERMARKS_TABLE``, ``RADAR_TABLE``,
``WORKSPACES_TABLE``, ``PROJECTS_TABLE``, ``JOBS_TABLE``, ``PARTICIPANTS_TABLE``, ``CONVERSATIONS_TABLE``,
``AGENTS_TABLE`` (7.80.00), ``FEATURE_REQUESTS_TABLE`` (the feedback boards), ``RAW_DATA_BUCKET``, ``S3_IMPORT_BUCKET`` (the S3 import's staging bucket),
``ENGINEERING_TABLE`` and ``ENGINEERING_WORKSPACE_BUCKET`` (3g3-c part 3, with the engineering agents only: the
engineering scope's own workspace's rows and objects, sweeps.py ``engineering``, checked again by the verify pass),
``ENGINEERING_PARAMETER_PREFIX`` and ``ENGINEERING_TOKEN_PARAMETER_PREFIX`` (3g3-c part 4, with them: that scope's
voc-agents families and the SSM credentials their rows name, sweeps.py ``engineering_agents``),
``WORKSPACE_PARAMETER_PREFIX``, ``PLUGIN_IDS`` (the deployment's plugin ids, a JSON list),
``WORKSPACE_HARD_DELETE`` (``true``: the job is built only with the hard delete, on by default and left out by
``-c workspaceHardDelete=false``, and refuses every event without it).
"""
from __future__ import annotations

import json
import os
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from jobs.workspace_delete import discard_lock, held_replay
from jobs.workspace_delete.late_uploads import handle_late_uploads
from jobs.workspace_delete.sweeps import (
    AGENTS_PARTITIONS_KIND,
    DROPPED_MESSAGES,
    OWNER_LISTS,
    PARTITION_FAMILIES,
    PARTITION_FAMILY_TABLES,
    PIN_FAMILY,
    PROJECTS_KIND,
    SWEEPS,
    WORK_PARTITION,
    Context,
    OutOfTime,
    OwnerList,
    Sweep,
    engineering_agents_partition_left,
    engineering_agents_reachable,
    engineering_key_page,
    engineering_reachable,
    engineering_segments_left,
    fixed_engineering_agents_partitions,
    inventory_page,
    listed_left,
    mcp_tokens_left,
    memory_pages,
    partition_has_rows,
    plans_left,
    unthrottled,
    watermark_listings,
)
from jobs.workspace_export.pages import items
from shared import agents_on, workspace_deletes
from shared.aws import get_dynamodb_resource, get_s3_client, get_ssm_run_client, invoke_lambda_async
from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.dynamo_paging import KEYS_ONLY
from shared.export_jobs import export_lock_key
from shared.indexes import AGGREGATES_BY_WORKSPACE_COUNTER_INDEX
from shared.ingest_tables import ingest_table
from shared.invocation_cost import instrumented_handler
from shared.jobs import has_time_left
from shared.late_uploads import late_upload_count
from shared.logging import logger
from shared.metric_keys import WORKSPACE_COUNTER_ATTRIBUTE, workspace_counter_partition
from shared.participants_keys import TOKEN_INDEX_PREFIX, participants_index_pk
from shared.project_keys import project_partitions, project_registry_pk, review_link_registry_pk
from shared.tables import get_workspaces_table
from shared.timestamps import now_iso, parse_iso
from shared.warm_init import warm_at_init
from shared.workspace import ACTIVE
from shared.workspace_credentials import list_parameter_names
from shared.ws_repo import (
    LOOKUP_SORT_KEY,
    WORKSPACE_FIELD,
    ExportObjects,
    WorkspaceObjectVersions,
    WorkspaceScope,
    WorkspaceTable,
    control_query,
    delete_work_pk,
    message_scope,
)

FEEDBACK_TABLE, AGGREGATES_TABLE, MEMORY_TABLE, WATERMARKS_TABLE, RADAR_TABLE, RAW_DATA_BUCKET, PARAMETER_PREFIX = (
    os.environ.get(name, '') for name in ('FEEDBACK_TABLE', 'AGGREGATES_TABLE', 'MEMORY_TABLE', 'WATERMARKS_TABLE',
                                          'RADAR_TABLE', 'RAW_DATA_BUCKET', 'WORKSPACE_PARAMETER_PREFIX'))
#: The tables of a workspace's projects (shared/project_keys.py ``project_partitions``: voc-projects, voc-jobs,
#: voc-participants).
PROJECTS_TABLE, JOBS_TABLE, PARTICIPANTS_TABLE = (
    os.environ.get(name, '') for name in ('PROJECTS_TABLE', 'JOBS_TABLE', 'PARTICIPANTS_TABLE'))
#: voc-conversations: the members' conversations in the workspace and their owner list (sweeps.py ``conversations``).
CONVERSATIONS_TABLE: Final = os.environ.get('CONVERSATIONS_TABLE', '')
#: voc-agents (7.80.00): the workspace's agents, workflows and their registry (sweeps.py ``agents``).
AGENTS_TABLE: Final = os.environ.get('AGENTS_TABLE', '')
#: voc-feature-requests: the workspace's feedback boards and their requests (sweeps.py ``feedback_boards``).
FEATURE_REQUESTS_TABLE: Final = os.environ.get('FEATURE_REQUESTS_TABLE', '')
#: The S3 import's staging bucket (VocIngestionStack ``s3ImportBucket``): a workspace's staged files under ``ws/{ws}/``
#: (sweeps.py ``import_objects``). Empty, the layer refuses it as it does an empty RAW_DATA_BUCKET: the invocation
#: stops before the fence, deleting nothing, and the job is never completed.
S3_IMPORT_BUCKET: Final = os.environ.get('S3_IMPORT_BUCKET', '')
#: voc-engineering and voc-eng-workspace (3g3-c part 3, sweeps.py ``engineering``): set only with the engineering
#: agents; empty, the entry deletes nothing (counted for the engineering scope's own workspace).
ENGINEERING_TABLE: Final = os.environ.get('ENGINEERING_TABLE', '')
ENGINEERING_WORKSPACE_BUCKET: Final = os.environ.get('ENGINEERING_WORKSPACE_BUCKET', '')
#: The engineering parameters' paths (3g3-c part 4, sweeps.py ``engineering_agents``): the connections' and the write
#: tokens' (``/[<prefix>-]voc/engineering/``, ``…/engineering-token/``), set with the engineering table only.
ENGINEERING_PARAMETER_PREFIX: Final = os.environ.get('ENGINEERING_PARAMETER_PREFIX', '')
ENGINEERING_TOKEN_PARAMETER_PREFIX: Final = os.environ.get('ENGINEERING_TOKEN_PARAMETER_PREFIX', '')
#: (8.00.00, W5b) The Kiro API key's parameter, set where a role runs on Kiro: a workspace's own key is deleted with it.
ENGINEERING_KIRO_KEY_PARAMETER: Final = os.environ.get('ENGINEERING_KIRO_KEY_PARAMETER', '')

#: Hand over to a fresh invocation when less than this remains (a page's tombstones, its deletes, the checkpoint and
#: the invoke all fit in it).
TIME_RESERVE_MS: Final = 2 * 60 * 1000
#: A runaway guard: a delete this long means something is wrong; it fails loudly instead (600 times 15 minutes). A
#: resume grants another 600 (at most ``workspace_deletes.MAX_RESUMES`` resumes).
MAX_GENERATIONS: Final = 600
TOO_MANY_HAND_OVERS: Final = (f'Stopped after {MAX_GENERATIONS} hand-overs. A platform admin can resume it, with '
                              f'{MAX_GENERATIONS} more, at most {workspace_deletes.MAX_RESUMES} times in all')
#: The fence is waited for in steps: an invocation sleeps at most this long, then hands over, so a waiting delete
#: holds one of the job's two reserved slots only briefly and a third delete requested meanwhile is not throttled
#: past its event age (about 11 short invocations over the 21 minutes).
FENCE_STEP_SECONDS: Final = 120
#: How many verify passes find rows left before the job fails (each but the last sends it back to the first sweep).
VERIFY_ROUNDS: Final = 2
PHASE_FENCE: Final = workspace_deletes.PHASE_FENCE
VERIFY: Final = 'verify'
COMPLETE: Final = 'complete'
SWEEP_NAMES: Final = tuple(sweep.name for sweep in SWEEPS)
#: Every phase of a run, in order, each named (a checkpoint names the one it is in).
PHASES: Final = (PHASE_FENCE, *SWEEP_NAMES, VERIFY, WORK_PARTITION, COMPLETE)
#: The phases of a delete that may have passed its import bucket's sweep (that sweep's own and every later one): a
#: late upload's sweep runs only in them (late_uploads.py, 8.00.00 G108).
LATE_SWEPT_PHASES: Final = PHASES[PHASES.index('import_objects'):]
#: What the completed audit row says is kept, or left to expire (never content).
KEPT: Final = {
    'audit': "AUDIT#WS#{ws} (the workspace's audit trail) and AUDIT#workspace-deletes, for good",
    'tombstones': 'AUDIT#tombstone#<source> and AUDIT#tombstone#memory, one per deleted item and memory, for good',
    'job_row': 'WSDELETE/{ws}, for good',
    'slug': 'SLUG#{slug}, marked deleted_at and kept: the slug is never reused',
    'inbox_claim': 'EMAIL_INBOX#{slug} in voc-aggregates (when its address was on), naming the workspace, kept with '
                   'the slug guard: it routes nothing to a workspace that is not active',
    'idempotency': 'the processing claims in voc-idempotency (no content) until their TTL, at most two days',
    'engineering_audit': ("WS#{ws}#AUDIT#… in voc-engineering (its engineering agents' host writes' audit: the agent, "
                          "the operation, its target and when, never a body; since 8.00.00 its skills' and Registry "
                          "cards' history, WS#{ws}#AUDIT#engineering#skill#… and #card#…, and its connections' knowledge "
                          "decisions' log, WS#{ws}#AUDIT#engineering#knowledge#…, and its people's decisions on its agents' "
                          "repository and role memories, WS#{ws}#AUDIT#engineering#memory#…: who changed what and "
                          "when, by their id alone, and its runs' history, WS#{ws}#AUDIT#engineering#run#…: what "
                          "changed and when, naming nobody, who being on the run's own rows, deleted with it), for good"),
    'agents_audit': ("WS#{ws}#AUDIT#engineering in voc-agents (its engineering writes' audit) and, since 8.00.00, "
                     "WS#{ws}#AUDIT#engineering#connections (its repository connections' audit: who changed what and "
                     'when, never a credential) and WS#{ws}#AUDIT#engineering#settings#… (its engineering settings\' '
                     'history) and WS#{ws}#AUDIT#agent#… (its agents\' pause and resume history), each naming who by '
                     'their id alone, never a name or an address, with when and what, for good'),
    'mcp_audit': 'MCPAUDIT#{{token id}} in voc-jobs, each deleted MCP token\'s or grant\'s audit trail (tool, time, '
                 'project, outcome; never an argument), for good',
    'backups_and_logs': 'point-in-time backups and logs keep what they hold until they expire (TENETS.md D5 gaps)',
}
#: What a discard's completed audit row says instead (sweeps.py ``_end_slug``).
DISCARD_KEPT: Final = {'slug': 'SLUG#{slug} released: a later migration may make a new default'}
_AWS_ERRORS: Final = (ClientError, BotoCoreError)


def _plugin_ids() -> tuple[str, ...]:
    try:
        parsed = json.loads(os.environ.get('PLUGIN_IDS') or '[]')
    except ValueError:
        return ()
    return tuple(plugin for plugin in parsed if isinstance(plugin, str)) if isinstance(parsed, list) else ()


def _counts(value: object) -> dict[str, int]:
    """A carried ``{name: count}`` (none: ``{}``)."""
    return {str(name): int(count) for name, count in value.items()} if isinstance(value, Mapping) else {}


def phase_of(value: object) -> str:
    """A checkpoint's phase; ValueError for anything else."""
    if isinstance(value, str) and value in PHASES:
        return value
    raise ValueError('not a delete phase')


def event_generation(event: Mapping[str, Any]) -> int:
    """The generation an event asks to claim (``run.generation``; 0 for a start). Nothing else of the event is read:
    where the run is comes from the job row's checkpoint (``RunState.from_row``)."""
    carried = event.get('run')
    generation = carried.get('generation', 0) if isinstance(carried, Mapping) else 0
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
        raise ValueError('not a delete generation')
    return generation


@dataclass
class RunState:
    """Where a run is: the job row's ``checkpoint`` (each hand-over records it there first), at a generation."""

    generation: int = 0
    phase: str = PHASE_FENCE
    verify_rounds: int = 0
    cursor: dict[str, Any] | None = None
    #: Per sweep, the rows or objects it deleted; the tombstones written and kept.
    counts: dict[str, int] = field(default_factory=dict)
    #: What the verify pass under way found left, per check (a count, never a key).
    leftovers: dict[str, int] = field(default_factory=dict)
    #: (8.00.00, G109) What the last finished verify pass found left, per sweep (every sweep named, 0 for one found
    #: empty; a count, never a key): on the job row and the platform's completed audit row.
    verified: dict[str, int] = field(default_factory=dict)

    @classmethod
    def from_row(cls, row: Mapping[str, Any], generation: int) -> RunState:
        """The row's ``checkpoint`` (a fresh state when it has none), its phase checked (``phase_of``)."""
        carried = row.get('checkpoint')
        if not isinstance(carried, Mapping):
            return cls(generation=generation)
        cursor = carried.get('cursor')
        return cls(phase=phase_of(carried.get('phase', PHASE_FENCE)), generation=generation,
                   verify_rounds=int(carried.get('verify_rounds') or 0),
                   cursor=dict(cursor) if isinstance(cursor, Mapping) else None,
                   counts=_counts(carried.get('counts')), leftovers=_counts(carried.get('leftovers')),
                   verified=_counts(carried.get('verified')))

    def checkpoint(self) -> dict[str, Any]:
        """What the row records for the next invocation (everything but the generation, which the event carries)."""
        return {'phase': self.phase, 'cursor': self.cursor, 'counts': dict(self.counts),
                'verify_rounds': self.verify_rounds, 'leftovers': dict(self.leftovers),
                'verified': dict(self.verified)}


class _HandOver(OutOfTime):
    """The time ran low between two pages (or inside one: sweeps.py ``OutOfTime``): the run's cursor is where to
    resume."""


class _RowMovedOn(Exception):
    """The job row moved on (cancelled, or another invocation holds it) when the run recorded its phase."""


class _VerifyFailed(RuntimeError):
    """The verify pass still found rows after its last round; its message names the families, never a key."""


class DeleteRun:
    """One invocation of one workspace's delete (see the module docstring)."""

    def __init__(self, scope: WorkspaceScope, row: Mapping[str, Any], run: RunState, context: Any, *,
                 sleep: Callable[[float], None] | None = None) -> None:
        """``sleep``: how a discard's page waits for the migration lock (discard_lock.py; ``time.sleep``, read at the
        call, when None), injected so a test passes a fake one and a wait is counted, never slept on the real
        clock."""
        self.scope = scope
        self.row = row
        self.run = run
        self.context = context
        self.workspaces = get_workspaces_table()
        resource = get_dynamodb_resource()
        s3 = get_s3_client()
        # voc-projects itself: the project claims and routes, and (8.00.00, G111) the MCP credentials' partition.
        projects_itself = resource.Table(PROJECTS_TABLE)
        self.ctx = Context(
            scope=scope, feedback=ingest_table(scope, resource, FEEDBACK_TABLE),
            aggregates=ingest_table(scope, resource, AGGREGATES_TABLE),
            memory=ingest_table(scope, resource, MEMORY_TABLE),
            watermarks=ingest_table(scope, resource, WATERMARKS_TABLE, key='source'),
            radar=ingest_table(scope, resource, RADAR_TABLE),
            workspaces=self.workspaces, objects=WorkspaceObjectVersions(scope, s3, RAW_DATA_BUCKET),
            import_objects=WorkspaceObjectVersions(scope, s3, S3_IMPORT_BUCKET),
            exports=ExportObjects(scope, s3, RAW_DATA_BUCKET), ssm=get_ssm_run_client(),
            parameter_prefix=PARAMETER_PREFIX, plugin_ids=_plugin_ids(), job=row,
            # The config readers' handle: each read goes through the workspace's view (sweeps.py Context.settings).
            settings=ingest_table(None, resource, AGGREGATES_TABLE).table,
            projects=ingest_table(scope, resource, PROJECTS_TABLE), jobs=ingest_table(scope, resource, JOBS_TABLE),
            participants=ingest_table(scope, resource, PARTICIPANTS_TABLE),
            # The registry's read and the ids' claims, each built by the layer (sweeps.py Context.project_claims).
            project_claims=projects_itself,
            # The MCP tokens and OAuth grants acting in the workspace (sweeps.py Context.mcp_tokens).
            mcp_tokens=projects_itself,
            # A workspace's tokens' own rows, each released by the layer's condition (sweeps.py Context.participant_tokens).
            participant_tokens=resource.Table(PARTICIPANTS_TABLE),
            conversations=ingest_table(scope, resource, CONVERSATIONS_TABLE),
            agents=ingest_table(scope, resource, AGENTS_TABLE),
            feature_requests=ingest_table(scope, resource, FEATURE_REQUESTS_TABLE),
            engineering=ingest_table(scope, resource, ENGINEERING_TABLE) if ENGINEERING_TABLE else None,
            # voc-engineering itself for the runs' routing rows (sweeps.py Context.engineering_routing, 8.00.00).
            engineering_routing=resource.Table(ENGINEERING_TABLE) if ENGINEERING_TABLE else None,
            engineering_objects=(WorkspaceObjectVersions(scope, s3, ENGINEERING_WORKSPACE_BUCKET)
                                 if ENGINEERING_WORKSPACE_BUCKET else None),
            # voc-agents itself for the engineering scope's families outside WS#{ws}# (sweeps.py
            # Context.engineering_agents), with the engineering agents only.
            engineering_agents=resource.Table(AGENTS_TABLE) if ENGINEERING_TABLE and AGENTS_TABLE else None,
            engineering_parameter_prefix=ENGINEERING_PARAMETER_PREFIX,
            # voc-agents itself for the heartbeat's registry row of the workspace (sweeps.py Context.agents_on, W6).
            agents_on=resource.Table(AGENTS_TABLE) if AGENTS_TABLE else None,
            # voc-agents itself for the plans its registry lists, each only once its META names this workspace
            # (sweeps.py Context.plans, W6).
            plans=resource.Table(AGENTS_TABLE) if AGENTS_TABLE else None,
            engineering_token_prefix=ENGINEERING_TOKEN_PARAMETER_PREFIX,
            engineering_kiro_key_parameter=ENGINEERING_KIRO_KEY_PARAMETER,
            counts=run.counts,
            time_left=lambda: has_time_left(context, TIME_RESERVE_MS))
        # M4's discard holds the migration lock page by page (discard_lock.py); any other delete holds nothing. The
        # lock's row is voc-aggregates' own: the settings readers' handle above.
        self.discard = discard_lock.for_job(row, self.ctx.settings, lambda: has_time_left(context, TIME_RESERVE_MS),
                                            lambda: datetime.now(UTC), sleep or time.sleep)
        self._take_phase_from_the_row()

    def _take_phase_from_the_row(self) -> None:
        """The job row decides where the run is (its checkpoint already is the run, ``RunState.from_row``): a row
        ``waiting`` or in the fence runs the fence, so nothing is deleted while a cancel can still win; a row past the
        fence whose checkpoint is still the fence's or missing (a job that stopped before its first hand-over past
        it) starts at the row's phase."""
        row_phase = self.row.get('phase')
        if self.row.get('status') == workspace_deletes.WAITING or row_phase == PHASE_FENCE:
            self.run.phase, self.run.cursor = PHASE_FENCE, None
        elif self.run.phase == PHASE_FENCE:
            self.run.phase = row_phase if row_phase in PHASES and row_phase != COMPLETE else SWEEP_NAMES[0]
            self.run.cursor = None

    # ── The run ─────────────────────────────────────────────────────────────────────────────────────────────

    def execute(self) -> dict[str, Any]:
        """The invocation's outcome; any AWS error or refusal fails the job (resumable from its checkpoint). A
        hand-over that cannot be written or sent fails the job too, then raises (``_hand_over``)."""
        # Each resume grants another MAX_GENERATIONS (shared/workspace_deletes.py bounds the resumes).
        if self.run.generation >= MAX_GENERATIONS * (1 + int(self.row.get('resumes') or 0)):
            return self.fail(TOO_MANY_HAND_OVERS)
        try:
            return self._execute()
        except OutOfTime:  # _HandOver too
            return self._hand_over()
        except _RowMovedOn:
            logger.warning('Workspace delete row moved on (cancelled, or another invocation holds it); this '
                           'invocation stops', extra={'workspace_id': self.scope.ws})
            return {'status': 'stopped', 'workspace_id': self.scope.ws}
        except _VerifyFailed as error:
            return self._failed('VerifyFailed', str(error))
        except (*_AWS_ERRORS, ValueError, RuntimeError) as error:
            return self._failed(type(error).__name__, f'The delete failed in {self.run.phase} ({type(error).__name__})')

    def _failed(self, failure: str, message: str) -> dict[str, Any]:
        # The error TYPE only in the log: a message (or a traceback) could quote a key back into the logs.
        logger.error('Workspace delete failed', extra={'workspace_id': self.scope.ws, 'phase': self.run.phase,
                                                       'error_type': failure})
        return self.fail(message)

    def _execute(self) -> dict[str, Any]:
        if self.run.phase == PHASE_FENCE and not self._past_fence():
            return {'status': 'stopped', 'workspace_id': self.scope.ws}
        if self._active_again():
            return self.fail('The workspace is active again: the delete stopped')
        while self.run.phase in SWEEP_NAMES or self.run.phase == VERIFY:
            self._sweeps()
            if self.run.phase == VERIFY:
                self._verify()
        if self.run.phase == WORK_PARTITION:
            self._delete_inventory()
            self._advance()
        return self._complete()

    def _check_time(self) -> None:
        """``_HandOver`` once less than ``TIME_RESERVE_MS`` of the invocation is left."""
        if not has_time_left(self.context, TIME_RESERVE_MS):
            raise _HandOver

    def _past_fence(self) -> bool:
        """Wait for the fence (sleeping toward it at most ``FENCE_STEP_SECONDS``, then ``_HandOver``), then end it:
        the row ``running`` in the first sweep; False when a cancel won the row first."""
        fence_at = parse_iso(self.row.get('fence_at'))
        if fence_at is None:
            raise ValueError('a delete job row without its fence')
        remaining = (fence_at - datetime.now(UTC)).total_seconds()
        if remaining > 0:
            budget = (self.context.get_remaining_time_in_millis() - TIME_RESERVE_MS) / 1000
            time.sleep(max(0.0, min(remaining, budget, FENCE_STEP_SECONDS)))
            if datetime.now(UTC) < fence_at:
                raise _HandOver
        if not workspace_deletes.begin_sweeps(self.workspaces, self.scope.ws, self.run.generation, SWEEP_NAMES[0],
                                              datetime.now(UTC)):
            logger.info('Workspace delete not begun (cancelled, or another invocation holds it)',
                        extra={'workspace_id': self.scope.ws})
            return False
        self.run.phase, self.run.cursor = SWEEP_NAMES[0], None
        return True

    def _active_again(self) -> bool:
        """Whether the workspace's ``META`` reads ``active`` (a delete never runs on an active workspace; one gone is
        the control rows' sweep done)."""
        page = control_query(self.scope, self.workspaces, 'meta', sort_condition='#sk = :meta',
                             ExpressionAttributeNames={'#sk': 'sk'},
                             ExpressionAttributeValues={':meta': LOOKUP_SORT_KEY}, ConsistentRead=True)
        found = items(page)
        return bool(found) and found[0].get('status') == ACTIVE

    def _sweeps(self) -> None:
        """Every sweep from the run's on, a page at a time; ``_HandOver`` when the time runs low."""
        while self.run.phase in SWEEP_NAMES:
            self._sweep(SWEEPS[SWEEP_NAMES.index(self.run.phase)])
            self._advance()

    def _sweep(self, sweep: Sweep) -> None:
        """One sweep from the run's cursor: each page noted, tombstoned, then deleted, in that order; a discard's
        page under the migration lock, let go after it (discard_lock.py)."""
        while True:
            self._check_time()
            if self.discard is not None:
                self.discard.before_page()
            try:
                batch = sweep.pages(self.ctx, self.run.cursor)
                for step in (sweep.note, sweep.tombstone):
                    if step is not None and batch.rows:
                        step(self.ctx, batch)
                self.ctx.count(sweep.name, sweep.delete(self.ctx, batch))
            finally:
                if self.discard is not None:
                    self.discard.after_page()
            self.run.cursor = batch.following
            if batch.following is None:
                return

    def _advance(self) -> None:
        self.run.phase = PHASES[PHASES.index(self.run.phase) + 1]
        self.run.cursor = None
        if self.run.phase == LATE_SWEPT_PHASES[0]:
            self._record_phase()

    def _record_phase(self) -> None:
        """The row's phase (and checkpoint) as the run reaches the import sweep: a late upload's claim reads the row's
        phase, which only a hand-over or the end wrote, so a delete that swept, verified and finished in one
        invocation read ``credentials`` throughout and a late upload landing after its import sweep was refused and
        left behind (8.00.00 review, D5). ``_RowMovedOn`` when the row is no longer this run's."""
        if not workspace_deletes.record_progress(self.workspaces, self.scope.ws, self.run.generation, {
                'progress_at': now_iso(), 'phase': self.run.phase, 'checkpoint': self._checkpoint(),
                'counts': dict(self.run.counts)}):
            raise _RowMovedOn

    # ── Verify ──────────────────────────────────────────────────────────────────────────────────────────────

    def _verify(self) -> None:
        """Every check in turn (``VERIFY_CHECKS``), one step at a time from the run's cursor (a long inventory hands
        over like a sweep); then on to the inventory's delete, or back to the first sweep, or a failure."""
        while True:
            cursor = self.run.cursor or {'check': 0, 'start': None}
            index = int(cursor['check'])
            if index >= len(VERIFY_CHECKS):
                break
            self._check_time()
            name, check = VERIFY_CHECKS[index]
            found, following = check(self, cursor.get('start'))
            # Every check is recorded, a 0 too: the pass's report names each sweep it checked (G109).
            self.run.leftovers[name] = self.run.leftovers.get(name, 0) + found
            self.run.cursor = {'check': index, 'start': following} if following else {'check': index + 1,
                                                                                         'start': None}
        leftovers, self.run.leftovers = dict(self.run.leftovers), {}
        self.run.verified = verified_by_sweep(leftovers)
        left = sorted(name for name, found in leftovers.items() if found)
        if not left:
            self._advance()
            return
        self.run.verify_rounds += 1
        logger.warning('Workspace delete verify found rows left', extra={'workspace_id': self.scope.ws,
                                                                         'families': left,
                                                                         'verified': dict(self.run.verified)})
        exhausted = self.run.verify_rounds >= VERIFY_ROUNDS
        # Every sweep is idempotent: once more, from the first. A job that fails here is checkpointed there too, its
        # rounds reset, so its resume sweeps again and verifies again, never completes past what was left.
        self.run.phase, self.run.cursor = SWEEP_NAMES[0], None
        if exhausted:
            self.run.verify_rounds = 0
            raise _VerifyFailed(f'The verify pass found rows left in {", ".join(left)}')

    # ── Hand-over and the end ───────────────────────────────────────────────────────────────────────────────

    def _checkpoint(self) -> dict[str, Any]:
        return self.run.checkpoint()

    def _hand_over(self) -> dict[str, Any]:
        """Record the checkpoint, then invoke the next generation with it. If either call fails, the row is failed
        first (resumable from its checkpoint, said now rather than an hour later), and then the error is raised."""
        generation = self.run.generation
        # The generation only: the next invocation reads where to resume from the checkpoint recorded here.
        following = {WORKSPACE_FIELD: self.scope.ws, 'run': {'generation': generation + 1}}
        try:
            if not workspace_deletes.record_progress(self.workspaces, self.scope.ws, generation, {
                    'progress_at': now_iso(), 'phase': self.run.phase,
                    'checkpoint': self._checkpoint(), 'counts': dict(self.run.counts)}):
                logger.warning('Workspace delete row moved on (cancelled, or another invocation holds it); this '
                               'invocation stops', extra={'workspace_id': self.scope.ws})
                return {'status': 'stopped', 'workspace_id': self.scope.ws}
            invoke_lambda_async(self.context.function_name, following)
        except _AWS_ERRORS as error:
            self.fail(f'The hand-over failed in {self.run.phase} ({type(error).__name__})')
            raise
        self.run.generation = generation + 1
        return {'status': 'continued', 'workspace_id': self.scope.ws, 'generation': self.run.generation}

    def _delete_inventory(self) -> None:
        """The inventory, then the export LOCK the delete held to the end (sweeps.py ``_export_pages``)."""
        partition = delete_work_pk(self.scope)
        while True:
            self._check_time()
            rows = items(self.ctx.aggregates.query('pk', partition, Limit=1000, ConsistentRead=True,
                                                   ProjectionExpression='pk, sk'))
            if not rows:
                break
            self.ctx.count(WORK_PARTITION, _remove_rows(self.ctx.aggregates, rows))
        _remove_rows(self.ctx.aggregates, [export_lock_key(self.scope)])

    def _end_discard(self) -> None:
        if self.discard is not None:
            self.discard.end()

    def _complete(self) -> dict[str, Any]:
        # Belt and braces, not a rule of its own: every sweep reads at least one page, and each page lets go in
        # ``_sweep``'s ``finally``, so a discard reaching here through its sweeps holds nothing (the request's hold
        # is taken over at the first page). It only matters if a future phase took the lock outside ``_sweep``.
        self._end_discard()
        now = datetime.now(UTC)
        texts = {**KEPT, **DISCARD_KEPT} if workspace_deletes.is_discard(self.row) else KEPT
        kept = {name: text.format(ws=self.scope.ws, slug=self.row.get('slug') or '') for name, text in texts.items()}
        workspace_deletes.audit_completed(self.workspaces, self.row, self.run.counts, kept, now.isoformat(),
                                          dropped=self.run.counts.get(DROPPED_MESSAGES, 0),
                                          verified=self.run.verified)
        written = workspace_deletes.finish_job(self.workspaces, self.scope.ws, self.run.generation,
                                               workspace_deletes.COMPLETED,
                                               {'completed_at': now.isoformat(), 'phase': COMPLETE,
                                                'counts': dict(self.run.counts), 'verified': dict(self.run.verified),
                                                'checkpoint': self._checkpoint()})
        logger.info('Workspace deleted', extra={'workspace_id': self.scope.ws, 'counts': dict(self.run.counts)})
        return {'status': workspace_deletes.COMPLETED if written else 'stopped', 'workspace_id': self.scope.ws}

    def fail(self, error: str) -> dict[str, Any]:
        """End the job ``failed`` with ``error`` (no row content), its checkpoint kept for a resume; a discard lets
        go of the migration lock (a resume takes it again at its first page)."""
        self._end_discard()
        written = workspace_deletes.finish_job(self.workspaces, self.scope.ws, self.run.generation,
                                               workspace_deletes.FAILED,
                                               {'error': error, 'progress_at': now_iso(),
                                                'phase': self.run.phase, 'checkpoint': self._checkpoint(),
                                                'counts': dict(self.run.counts),
                                                # (G109) what the last verify pass found left, per sweep ({}: none ran)
                                                'verified': dict(self.run.verified)})
        if written and int(self.row.get('resumes') or 0) >= workspace_deletes.MAX_RESUMES:
            workspace_deletes.needs_operator(self.scope.ws, discard=workspace_deletes.is_discard(self.row))
        return {'status': workspace_deletes.FAILED if written else 'stopped', 'workspace_id': self.scope.ws}


def _remove_rows(table_view: WorkspaceTable, rows: list[dict[str, Any]]) -> int:
    keys = [{'pk': row['pk'], 'sk': row['sk']} for row in rows]
    return unthrottled(lambda: table_view.batch_delete(keys))


# ── The verify pass: (family, one step from a cursor's start → (rows or partitions found, the next start)) ──────

Check = Callable[[DeleteRun, Any], tuple[int, Any]]


def _listed(kind: str, table: str) -> Check:
    """Each partition listed under ``kind``, one inventory page a step."""
    return lambda run, start: listed_left(run.ctx, getattr(run.ctx, table), kind, start)


def _watermark_listings_left(run: DeleteRun, _start: object) -> tuple[int, Any]:
    """Each watermark listing still holding a row (every plugin's, and since 8.00.00 the inbox senders' own)."""
    left = sum(int(partition_has_rows(run.ctx.aggregates, listing)) for listing in watermark_listings(run.scope))
    return left, None


def _owner_list_left(name: str, owners: OwnerList) -> Check:
    """(8.00.00, G109) Each partition an owner-list entry named (listed in the inventory under its name), one inventory
    page a step, then with the last page its list itself (deleted last, so a list still there means its sweep did
    not finish)."""
    def check(run: DeleteRun, start: Any) -> tuple[int, Any]:
        view = owners.view_of(run.ctx)
        left, following = listed_left(run.ctx, view, name, start)
        if following is None:
            left += int(partition_has_rows(view, owners.list_partition(run.scope)))
        return left, following
    return check


def _counters_left(run: DeleteRun, start: Any) -> tuple[int, Any]:
    """Each counter partition the sweep listed, one inventory page a step; with the last page (8.00.00, G109) any row
    still on the workspace's every-counter index (``WS#{ws}#COUNTERS``, keys only: one row is enough), the rows no
    item, setting or metric type named."""
    left, following = listed_left(run.ctx, run.ctx.aggregates, 'counter', start)
    if following is None:
        page = run.ctx.aggregates.query(WORKSPACE_COUNTER_ATTRIBUTE, workspace_counter_partition(run.scope),
                                        IndexName=AGGREGATES_BY_WORKSPACE_COUNTER_INDEX, Limit=1)
        left += len(items(page))
    return left, following


def _participant_tokens_left(run: DeleteRun, _start: object) -> tuple[int, Any]:
    """(8.00.00, G109) An index row still naming a token (``WS#{ws}#PARTICIPANTS`` / ``TOKEN#…``, keys only): the
    entry deletes each only once its token is released. A token's own row (``TOKEN#{sha}``) the role may delete but
    never read, so its release's condition is what holds it."""
    page = run.ctx.participants.query('pk', participants_index_pk(workspace=run.scope), Limit=1, ConsistentRead=True,
                                      sort_condition='begins_with(#sk, :token)',
                                      ExpressionAttributeValues={':token': TOKEN_INDEX_PREFIX}, **KEYS_ONLY)
    return len(items(page)), None


def _agents_on_left(run: DeleteRun, _start: object) -> tuple[int, Any]:
    """(8.00.00, G109) The heartbeat's registry row of the workspace, checked by the one call the role holds on it: a
    delete conditional on the row naming this workspace (``agents_on.release``), which removes one found (counted
    left, so the sweeps run again) and changes nothing otherwise; nothing without the table."""
    table = run.ctx.agents_on
    if table is None:
        return 0, None
    return int(bool(unthrottled(lambda: agents_on.release(table, run.scope.ws)))), None


def _memory_left(run: DeleteRun, _start: object) -> tuple[int, Any]:
    """Every memory row the memory sweep reads (its company partition, the personal status partitions of its
    index, its cursors and imports)."""
    left, cursor = 0, None
    while True:
        batch = memory_pages(run.ctx, cursor)
        left += len(batch.rows)
        if batch.following is None:
            return left, None
        cursor = batch.following


def _exports_left(run: DeleteRun, _start: object) -> tuple[int, Any]:
    """The export jobs' partition holds nothing but its LOCK (the delete's, deleted with the inventory, last)."""
    lock = export_lock_key(run.scope)
    rows = items(run.ctx.aggregates.query('pk', lock['pk'], Limit=2, ConsistentRead=True,
                                          ProjectionExpression='pk, sk'))
    return len([row for row in rows if row.get('sk') != lock['sk']]), None


def _objects_left(field: str) -> Check:
    """The versions, delete markers and open uploads left under ``ws/{ws}/`` of one bucket (its Context field)."""
    def check(run: DeleteRun, _start: object) -> tuple[int, Any]:
        bucket = getattr(run.ctx, field)
        return len(bucket.list_page(None).versions) + len(bucket.open_uploads()), None
    return check


def engineering_left(run: DeleteRun, start: Any) -> tuple[int, Any]:
    """The engineering scope's own workspace's rows left in voc-engineering (one keys-only Scan page a step, its
    position in ``start['rows']``), then its versions, delete markers and open uploads left in voc-eng-workspace; for
    any other workspace, or without the engineering agents, nothing (no call sent)."""
    if not engineering_reachable(run.ctx):
        return 0, None
    here = start if isinstance(start, Mapping) else {}
    if not here.get('rows_done'):
        keys, following = engineering_key_page(run.ctx, here.get('rows'))
        return len(keys), {'rows': following} if following else {'rows_done': True}
    bucket = run.ctx.engineering_objects
    if bucket is None:  # pragma: no cover - engineering_reachable says it is there
        return 0, None
    return len(bucket.list_page(None).versions) + len(bucket.open_uploads()), None


def engineering_agents_left(run: DeleteRun, start: Any) -> tuple[int, Any]:
    """The engineering scope's own workspace's voc-agents partitions that still hold a row: its five fixed ones, then
    each one the inventory lists (its connections' attestations), one inventory page a step, and with the last page
    (8.00.00, W7d) the parameters still listed under the workspace's own segments (sweeps.py
    ``engineering_segments_left``: names only, never a value); without the engineering agents, nothing (no call
    sent)."""
    if not engineering_agents_reachable(run.ctx):
        return 0, None
    here = start if isinstance(start, Mapping) else {}
    fixed = fixed_engineering_agents_partitions(run.scope.ws)
    if not here.get('fixed_done'):
        return sum(engineering_agents_partition_left(run.ctx, partition) for partition in fixed), {'fixed_done': True}
    listed, following = inventory_page(run.ctx, AGENTS_PARTITIONS_KIND, here.get('inv'))
    # The inventory lists the fixed ones too (the sweep's first page): each is read once, in the step above.
    left = sum(engineering_agents_partition_left(run.ctx, partition) for partition in listed if partition not in fixed)
    if following:
        return left, {'fixed_done': True, 'inv': following}
    return left + engineering_segments_left(run.ctx), None


def _credentials_left(run: DeleteRun, _start: object) -> tuple[int, Any]:
    return len(list_parameter_names(run.ctx.ssm, run.ctx.parameter_prefix, run.scope.ws)), None


def _projects_left(run: DeleteRun, start: Any) -> tuple[int, Any]:
    """(8.00.00, G109) Each project the sweep listed (its id, in the inventory): every partition ``project_partitions``
    names for it in its table, one inventory page a step; with the last page the registry (its rows go last, each
    after its project's partitions and its claim, so a registry still holding a row means the sweep did not
    finish)."""
    listed, following = inventory_page(run.ctx, PROJECTS_KIND, start)
    left = sum(partition_has_rows(run.ctx.project_table(part.table_env), part.partition)
               for project_id in listed for part in project_partitions(project_id, workspace=run.scope))
    if following is None:
        left += int(partition_has_rows(run.ctx.projects, project_registry_pk(workspace=run.scope)))
    return left, following


def _review_links_left(run: DeleteRun, _start: object) -> tuple[int, Any]:
    """The review link registry's rows go last, each after its link's routing row and its own row, so a registry
    still holding a row means the docshares sweep did not finish."""
    return int(partition_has_rows(run.ctx.projects, review_link_registry_pk(workspace=run.scope))), None


def _library_left(run: DeleteRun, _start: object) -> tuple[int, Any]:
    """The workspace's company persona library: no registry lists it, so each of its partitions is checked
    (``project_partitions`` of the container, in its table: voc-projects, voc-jobs, voc-participants)."""
    return sum(partition_has_rows(run.ctx.project_table(part.table_env), part.partition)
               for part in project_partitions(COMPANY_PERSONAS_CONTAINER, workspace=run.scope)), None


def _control_left(run: DeleteRun, _start: object) -> tuple[int, Any]:
    return len(items(control_query(run.scope, run.workspaces, 'meta', Limit=1, ConsistentRead=True))), None


#: The verify pass's checks, in order (8.00.00, G109: at least one for every sweep, by its name; test_verify.py holds
#: them to ``SWEEPS``).
VERIFY_CHECKS: Final[tuple[tuple[str, Check], ...]] = (
    ('credentials', _credentials_left),
    ('feedback', _listed('feedback', 'feedback')),
    ('counters', _counters_left),
    # (8.00.00, G112) the pins' own entry, its listing paged: each pin partition it listed
    (PIN_FAMILY, _listed(PIN_FAMILY, 'aggregates')),
    *((name, _listed(name, PARTITION_FAMILY_TABLES.get(name, 'aggregates'))) for name in PARTITION_FAMILIES),
    *((name, _owner_list_left(name, owners)) for name, owners in OWNER_LISTS.items()),
    ('watermarks', _watermark_listings_left),
    ('memory', _memory_left),
    ('exports', _exports_left),
    ('objects', _objects_left('objects')),
    ('import_objects', _objects_left('import_objects')),
    ('engineering', engineering_left),
    ('engineering_agents', engineering_agents_left),
    ('plans', lambda run, start: plans_left(run.ctx, start)),
    ('docshares', _review_links_left),
    ('projects', _projects_left),
    ('persona_library', _library_left),
    ('participant_tokens', _participant_tokens_left),
    ('agents_on', _agents_on_left),
    # (8.00.00, G111) the MCP credentials still naming the workspace, one page a step
    ('mcp_tokens', lambda run, start: mcp_tokens_left(run.ctx, start)),
    ('control_rows', _control_left),
)
#: A check that is part of a sweep's own, by the sweep it reports under (the company persona library is the projects
#: entry's last stage).
VERIFY_PART_OF: Final = {'persona_library': 'projects'}


def verified_by_sweep(found: Mapping[str, int]) -> dict[str, int]:
    """What one verify pass found left (``found``: per check), per sweep of ``SWEEPS``, every sweep named (0: checked
    and found empty). Counts only, never a key."""
    report = dict.fromkeys(SWEEP_NAMES, 0)
    for name, left in found.items():
        sweep = VERIFY_PART_OF.get(name, name)
        report[sweep] = report.get(sweep, 0) + int(left)
    return report


def handle_event(event: dict[str, Any], context: Any, *,
                 sleep: Callable[[float], None] | None = None) -> dict[str, Any]:
    """One invocation of a workspace's delete (see the module docstring). ``sleep``: a discard's waits for the
    migration lock (``DeleteRun``), injected for the tests."""
    if not workspace_deletes.hard_delete_enabled():
        # The deployment flag is off (lib/utils/workspace-hard-delete.ts): nothing is claimed, read or deleted.
        logger.error('Workspace hard delete is turned off in this deployment; the event is refused')
        return {'status': 'disabled'}
    if event.get(workspace_deletes.REPLAY_EVENT_FIELD) is True:
        # (8.00.00, G107) a cancelled delete's held messages, sent back to the processing queue (held_replay.py).
        return held_replay.handle(event, context)
    refused, scope = message_scope(event)
    if refused or scope is None:
        logger.error('Delete event without a valid workspace')
        return {'status': 'ignored'}
    try:
        late = late_upload_count(event)
    except ValueError:
        logger.warning('Late upload event without a valid count', extra={'workspace_id': scope.ws})
        return {'status': 'ignored'}
    if late is not None:
        return _late_upload_sweep(scope, context)
    try:
        generation = event_generation(event)
    except ValueError:
        logger.warning('Delete event without a valid generation', extra={'workspace_id': scope.ws})
        return {'status': 'ignored'}
    row = workspace_deletes.claim_generation(get_workspaces_table(), scope.ws, generation, datetime.now(UTC))
    if row is None:
        logger.info('Delete generation not claimed (missing, finished, a duplicate or late)',
                    extra={'workspace_id': scope.ws, 'generation': generation})
        return {'status': 'not_claimed', 'workspace_id': scope.ws}
    try:
        run, unreadable = RunState.from_row(row, generation), False
    except ValueError:
        run, unreadable = RunState(generation=generation), True
    delete = DeleteRun(scope, row, run, context, sleep=sleep)
    refusal = _refused_before_any_sweep(delete, unreadable=unreadable)
    return delete.fail(refusal) if refusal is not None else delete.execute()


def _late_upload_sweep(scope: WorkspaceScope, context: Any) -> dict[str, Any]:
    """A late upload's sweep (8.00.00, G108): it never claims a generation of the job (late_uploads.py)."""
    return handle_late_uploads(
        scope, get_workspaces_table(), WorkspaceObjectVersions(scope, get_s3_client(), S3_IMPORT_BUCKET),
        swept_phases=LATE_SWEPT_PHASES, time_left=lambda: has_time_left(context, TIME_RESERVE_MS), now=now_iso)


def _refused_before_any_sweep(delete: DeleteRun, *, unreadable: bool) -> str | None:
    """Why a claimed job fails before anything is deleted, or None: its row naming another workspace, a checkpoint
    it cannot read, a discard's row naming no lock holder of its own (discard_lock.py). (The engineering scope's own
    workspace is deleted like any other since 7.509.00.)"""
    row, ws = delete.row, delete.scope.ws
    if row.get(WORKSPACE_FIELD) != ws:
        return 'The job row names another workspace'
    if unreadable:
        return 'The job row holds a checkpoint this job cannot read'
    if workspace_deletes.is_discard(row) and delete.discard is None:
        return discard_lock.NO_HOLDER
    return None


# Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
warm_at_init(get_dynamodb_resource, get_s3_client)


@instrumented_handler
def lambda_handler(event: dict, context: Any) -> dict:
    return handle_event(event, context)

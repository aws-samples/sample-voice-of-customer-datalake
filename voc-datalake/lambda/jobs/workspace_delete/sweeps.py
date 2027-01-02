"""What a workspace's hard delete sweeps, in order: ``SWEEPS`` (docs/multi-workspace.md, "Export and delete", step 4;
the registry of slice 4d-2, the shape of the export's ``ENTITIES``).

Each ``Sweep(name, table, pages, delete, tombstone?, note?)`` is one named phase of the job (handler.py), run one
page at a time from a checkpointed cursor: ``pages(ctx, cursor)`` reads one page (a ``Batch``: its rows and the cursor
after them, None when the sweep is done), then ``note`` lists what a later sweep needs (the counter partitions a
feedback page touched, a form's id), then ``tombstone`` writes one tombstone per item (a conditional put of a new
key, before any delete), then ``delete`` deletes the page and answers how many rows or objects went. Every read is a
Query, a GetItem or a listing of ``ws/{ws}/``, never a Scan, with one exception: the ``engineering`` sweep's keys-only
Scan of voc-engineering (3g3-c part 3), which runs for every deleted workspace since 8.00.00 (W4: each workspace has
its own engineering agents, keyed by its id). That table holds no registry the delete could walk (about twenty key
families under ``WS#<ws>#``). The Scan reads every key of it, every other workspace's and the ``default`` originals M2
copies and leaves included (a load note: one keys-only pass of the table per workspace delete, a rare operator job), so
what holds it to the deleted workspace's own keys is the
prefix filter on ``WS#{ws}#`` and the check of every key before its delete (``_own_engineering_key``, and the layer's
own), not the table's contents; keys only, a rare operator job, paged and resumable. Since 3g3-c part 4 that
workspace is deleted like any other: its ``engineering_agents`` entry also takes the scope's voc-agents families,
which the engineering module keys by the scope's id outside ``WS#{ws}#`` (``CONNECTIONS#{ws}…``, ``ISSUE_RUN#{ws}``,
``ISSUE_TRIAGE#{ws}``), by Query of those exact partitions through voc-agents itself, each partition checked to be the
scope's before any call (``own_engineering_agents_partition``), and first the engineering SSM parameters their rows
name (paths with no workspace segment: the names come from the rows, never a listing), but none a ``default``
original's row names too (``shared_credential_names``: the deployment's, kept). The ``default`` originals M2
leaves are not deleted (they stay the deployment's for M4's cleanup, which verifies each against default's copy),
and no engineering row is tombstoned (none is feedback). Every other key goes through the workspace layer
(shared/ws_repo.py), which refuses one outside the workspace before any call.

``WORKSPACE_DELETE_GRANTS`` (lib/utils/workspace-delete-grants.ts) names the same sweeps, each with the grants it
needs, which each entry also declares beside its code (``Sweep.grants``); a test keeps the two equal and ties them to
the entry's table and hooks, and another keeps test/families.py ``FAMILIES`` (every key family of a workspace the code
builds, with its sweep or why it is kept or expires) in step with the code, seeding one row of each. Writes are
retried on a throttle (``unthrottled``) rather than failing the job.

The entry kinds: a fixed set of partitions listed once into the inventory, then each deleted in full
(``_partitions_sweep``); an owner list (``owner_list_sweep``: a partition of rows naming further partitions of the same
table, each deleted in full, then the list itself LAST, so a sweep stopped anywhere resumes from the list: the import
runs, the members' objectives, the people and lists, the conversations); and entries with their own pages (the feedback, the counters, the
memory, the objects of each bucket, the projects with each project's comments child, the review links, the engineering
scope's rows and objects, the control rows). ``Sweep.partitions`` is an entry's enumeration of what it reads, where it has
a fixed one; the memory's is shared/memory_partitions.py, the export's too.

What a tombstone or an audit row holds: counts and item ids only (a feedback id, a memory id: ``{ws}#{memory id}``),
never a member's sub, a session or a conversation id; the one sub on the platform's rows is the requester's (decision
17's "who").

The inventory (``delete_work_pk``, ``WS#{ws}#DELETE#PARTITIONS`` / ``{kind}#{name}``) holds what a sweep found for a
later one: the feedback's source partitions (``feedback``), the counter partitions its items touched (``counter``),
the sources and plugins it met (``source``, ``plugin``), the forms (``form``), and each partition family's
partitions (its sweep's name). It is deleted last, after the verify pass reads it.
"""
from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from itertools import islice
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.workspace_delete.engineering_credentials import listed_names, segment_paths, under_segments
from jobs.workspace_delete.engineering_routing import delete_routing, run_ids
from jobs.workspace_delete.mcp_tokens import MCP_TOKENS, release_tokens, token_page
from jobs.workspace_export.pages import TABLE_KEY, items, key, last_key, start
from shared import agents_on, erased_items, plans_store
from shared import email_intake_settings as inbox
from shared.adoption import rollup_partition
from shared.agent_decision_mail import partition as decision_mail_partition
from shared.agents_store import CONNECTION_ID_RE, META_SK
from shared.aggregates_check import check_partition
from shared.briefing_citations import workspace_partition as brief_citations_partition
from shared.briefing_store import brief_partition
from shared.categorization import allowed_category_names, load_categories_config
from shared.category_access import ACCESS_PK
from shared.company_context import my_context_key
from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.conversations import conversation_partition
from shared.dimension_config import allowed_values, load_dimensions_config
from shared.dynamo_paging import KEYS_ONLY
from shared.earliest_date import EARLIEST_DATE_ATTRIBUTE, earliest_date_key, meta_partition, parse_iso_date
from shared.engagement_config import PARTICIPANTS_TABLE_ENV
from shared.engineering_agent_runs import CONNECTION_ROW_PREFIX
from shared.engineering_agents_partitions import ENGINEERING_AGENTS, attestations_pk, checked_partition, connections_pk
from shared.engineering_kiro_listing import listing_partition as kiro_listing_partition
from shared.engineering_parameters import app_parameter, scoped_prefix
from shared.engineering_scope import DEFAULT_ENGINEERING_SCOPE
from shared.enrichment_pending import registry_partition as pending_registry_partition
from shared.erasure_jobs import WORKSPACE_LOCK_SK
from shared.export_jobs import mark_erased
from shared.feature_boards_store import boards_partition, is_slug, seeded_marker_key, slug_key
from shared.feature_requests_store import requests_partition
from shared.feedback_partitions import source_partition
from shared.feedback_rekey import mark_key as rekey_mark_key
from shared.feedback_rekey import moved_original_of
from shared.form_test_responses import TEST_RESPONSES_PK
from shared.github_rest import GITHUB_NUMBER
from shared.import_runs import LIST_PK
from shared.indexes import (
    AGGREGATES_BY_METRIC_TYPE_INDEX,
    AGGREGATES_BY_WORKSPACE_COUNTER_INDEX,
    FEATURE_REQUESTS_LISTING_INDEX,
    FEEDBACK_BY_DATE_INDEX,
)
from shared.library_keys import library_pk, listed_chunk_partitions
from shared.logging import logger
from shared.manual_import_jobs import MANUAL_IMPORT_JOBS_PK
from shared.memory_partitions import memory_partitions
from shared.metric_keys import (
    CATEGORY_PREFIX,
    DAILY_TOTAL_PK,
    DIMENSION_PREFIX,
    DIMENSION_SENTIMENT_PREFIX,
    METRIC_PARTITION_PREFIX,
    PROFILE_METRIC_TYPES,
    SENTIMENT_AVG_PK,
    SENTIMENT_PREFIX,
    SUBCATEGORY_PREFIX,
    URGENT_PK,
    USEFULNESS_METRIC_TYPE,
    WORKSPACE_COUNTER_ATTRIBUTE,
    metric_partition,
    metric_type_partition,
    workspace_counter_partition,
)
from shared.onboarding import FEEDBACK_FORM_PK
from shared.participants_asks import RESPONSE_SK, UNSUBSCRIBE_SK, release_token
from shared.participants_keys import TOKEN_INDEX_PREFIX, indexed_partitions, indexed_token, participants_index_pk
from shared.participants_settings import settings_partition as participant_settings_partition
from shared.plan_schema import is_plan_id
from shared.platform_costs import cost_partition
from shared.plugin_identity import is_valid_plugin_identifier
from shared.prioritization_keys import PRIORITIZATION_BALLOTS_PK, PRIORITIZATION_PK
from shared.project_keys import (
    COMMENT_SERIES_PREFIX,
    PROTOTYPE_SK_PREFIX,
    SERIES_ID_RE,
    ProjectPartition,
    comments_pk,
    project_partitions,
    project_pk,
    project_registry_key,
    project_registry_pk,
    review_link_key,
    review_link_registry_key,
    review_link_registry_pk,
)
from shared.project_tables import iter_registered_project_ids
from shared.prototype_pins import (
    PIN_FORM_FIELD,
    PIN_FORM_SK_PREFIX,
    is_pin_form_id,
    pin_form_ids_pk,
    pin_forms_pk,
    pins_pk,
    prototype_row_form,
)
from shared.radar_keys import radar_owned_pk, radar_settings_key, scan_key
from shared.radar_store import SENTIMENT_LABELS
from shared.retention import STORE_FEEDBACK, STORE_MEMORY, UNKNOWN_SOURCE, item_feedback_id, item_source
from shared.review_citations import FAMILIES as REVIEW_CITATION_FAMILIES
from shared.review_date_index import mark_key as review_index_mark_key
from shared.review_share_audience import is_stored_share_id
from shared.row_ids import LONG_OPAQUE_ID_RE
from shared.tables import JOBS_TABLE_ENV
from shared.voice_sessions import release_workspace_session, session_keys_of_pointers
from shared.voting_session_close import OPEN_ROW_SESSION_PK, VOTING_SESSION_PK
from shared.web_review_methods import methods_partition
from shared.workspace_credentials import delete_parameters, list_parameter_names
from shared.workspace_deletes import DISCARD_ENGINEERING_ENV, DROPPED_FIELD, DROPS_SORT_KEY, is_discard
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG, is_workspace_id
from shared.workspace_members import MEMBER_PREFIX
from shared.workspace_settings import WORKSPACE_SETTINGS_KINDS, settings_key
from shared.ws_repo import (
    LOOKUP_SORT_KEY,
    PROJECTS_TABLE_ENV,
    SENDER_DIRECTORY,
    WATERMARK_DIRECTORY,
    ExportObjects,
    ObjectVersion,
    OutOfScopeError,
    WorkspaceControlRows,
    WorkspaceObjectVersions,
    WorkspaceScope,
    WorkspaceTable,
    WorkspaceTombstones,
    agent_pk,
    agent_registry_pk,
    agent_run_pk,
    control_query,
    conversants_pk,
    date_pk,
    delete_work_pk,
    engineering_settings_pk,
    erasure_job_pk,
    export_job_pk,
    memory_event_pk,
    plugin_config_history_pk,
    plugin_config_pk,
    project_claim,
    radar_brand_guard_pk,
    release_project_claim,
    release_share_route,
    reprocess_job_pk,
    scheduled_run_pk,
    scraper_run_pk,
    source_run_pk,
    user_context_owners_pk,
    workflow_pk,
)

__all__ = [
    'OWNER_LISTS',
    'PARTITION_FAMILIES',
    'SWEEPS',
    'WORK_PARTITION',
    'Context',
    'OutOfTime',
    'OwnerList',
    'Sweep',
    'engineering_agents_partition_left',
    'engineering_agents_reachable',
    'engineering_key_page',
    'engineering_reachable',
    'engineering_segments_left',
    'fixed_engineering_agents_partitions',
    'inventory_page',
    'listed_left',
    'mcp_tokens_left',
    'memory_pages',
    'partition_has_rows',
    'unthrottled',
    'watermark_listings',
]

#: Rows one page reads (and so deletes, tombstones first) at most.
PAGE: Final = 100
#: The tombstone puts' pace: near 800 a second at most (a delete of millions of items stays far under a partition's
#: 1,000 writes a second on ``AUDIT#tombstone#<source>``, which voc-retention's tombstones share).
TOMBSTONES_PER_SECOND: Final = 800
#: How many tombstone puts go between two looks at the invocation's time (``_tombstone_each``).
TIME_CHECK_EVERY: Final = 25
#: The run's count holding the processor's drop counter as the control rows' sweep read it (the completed audit row's
#: ``dropped_messages``, shared/workspace_deletes.py ``audit_completed``).
DROPPED_MESSAGES: Final = 'dropped_messages'
#: What every tombstone of this job says it is.
MODE: Final = 'workspace_delete'
#: A memory tombstone's ``store`` and partition (``AUDIT#tombstone#memory``); a feedback item's is
#: shared/retention.py ``STORE_FEEDBACK``, as voc-retention writes it.
#: The feedback walk's days: from the workspace's first known day (or today) to the day after the sweep began.
_DAYS_AFTER: Final = 2
#: The counter partitions the aggregator writes whatever an item holds (the rest come from each item: ``note``).
_FIXED_COUNTERS: Final = (DAILY_TOTAL_PK, SENTIMENT_AVG_PK, URGENT_PK)
#: The ``metric_type`` index's fixed types (shared/metric_keys.py; ``dim_sentiment#<key>`` types come from items).
_METRIC_TYPES: Final = ('source', 'persona', 'tag', 'channel', USEFULNESS_METRIC_TYPE, *PROFILE_METRIC_TYPES.values())
#: The category and sentiment pair's counters (lambda/aggregator/handler.py ``counter_dimensions``).
_CATEGORY_SENTIMENT_PREFIX: Final = f'{METRIC_PARTITION_PREFIX}category_sentiment#'
#: The processor's log partitions per source (lambda/processor/handler.py ``_log_row_base``).
_LOG_KINDS: Final = ('validation', 'processing')


class Pacer:
    """Holds a run of calls to at most ``per_second`` (sleeping when it is ahead)."""

    def __init__(self, per_second: int = TOMBSTONES_PER_SECOND, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self._gap = 1.0 / per_second
        self._clock = clock
        self._sleep = sleep
        self._next = 0.0

    def wait(self) -> None:
        now = self._clock()
        if self._next > now:
            self._sleep(self._next - now)
            now = self._next
        self._next = now + self._gap


class OutOfTime(Exception):
    """The invocation reached its hand-over reserve inside a page: the page is done again from its cursor by the
    next invocation (its notes and tombstones are idempotent, its deletes not yet made)."""


@dataclass
class Context:
    """One invocation's handles on the workspace, every one of them scoped (shared/ws_repo.py)."""

    scope: WorkspaceScope
    feedback: WorkspaceTable
    aggregates: WorkspaceTable
    memory: WorkspaceTable
    watermarks: WorkspaceTable
    #: voc-radar: the workspace's Radar rows (settings, scan rows, every partition its owner list
    #: ``WS#{ws}#RADAR_OWNED`` names).
    radar: WorkspaceTable
    workspaces: Any
    #: The raw bucket's ``ws/{ws}/`` (the ``objects`` entry) and the S3 import's staging bucket's (the
    #: ``import_objects`` entry: the workspace's staged files, ``ws/{ws}/<source>/<file>``).
    objects: WorkspaceObjectVersions
    import_objects: WorkspaceObjectVersions
    exports: ExportObjects
    ssm: Any
    parameter_prefix: str
    plugin_ids: tuple[str, ...]
    job: Mapping[str, Any]
    #: voc-aggregates' handle the config readers take, each read through the workspace's own view (shared/
    #: workspace_config.py ``get_scoped_item`` with ``scope``): the workspace's category and dimension rows only,
    #: ``WS#{ws}#SETTINGS#…`` (``_closed_counters``), never the deployment's.
    settings: Any
    #: voc-projects, voc-jobs and voc-participants: a project's partitions (shared/project_keys.py
    #: ``project_partitions``), each through the workspace's own view; the registry (``WS#{ws}#PROJECT_IDS``) is in
    #: voc-projects. voc-participants also holds the workspace's people and lists (the ``participants`` entry).
    projects: WorkspaceTable
    jobs: WorkspaceTable
    participants: WorkspaceTable
    #: voc-projects itself, for the two reads and the one delete the layer makes by its own key builders: the
    #: registry's Query (shared/project_tables.py ``iter_registered_project_ids``, through its own view of the
    #: workspace) and a project id's claim, ``PROJECT_ID#{id}`` (shared/ws_repo.py ``project_claim``,
    #: ``release_project_claim``), which is outside every workspace by design, as is a review link's routing row,
    #: ``DOCSHARE#{id}`` (``release_share_route``, the docshares entry), and a voice session's own row,
    #: ``VOICE#{session}`` (shared/voice_sessions.py ``release_workspace_session``, the projects entry's).
    project_claims: Any
    #: voc-participants itself, for the one delete the layer cannot make by a workspace key: a workspace's token row,
    #: ``TOKEN#{sha}``, deployment-wide by design (the emailed link carries the token alone) and released only while
    #: it names this workspace (shared/participants_asks.py ``release_token``, the participant_tokens entry; 7.480.00).
    participant_tokens: Any
    #: voc-conversations: the workspace's list of conversation owners (``WS#{ws}#CONVERSANTS``) and each owner's
    #: ``WS#{ws}#USER#{sub}`` (the ``conversations`` entry), read for their keys alone.
    conversations: WorkspaceTable
    #: voc-agents (7.80.00): the workspace's registry of its agents' and workflows' partitions
    #: (``WS#{ws}#AGENT_REGISTRY``) and the partitions it names (the ``agents`` entry), read for their keys alone.
    agents: WorkspaceTable
    #: voc-feature-requests: the workspace's feedback boards, their slug guards and seed marker, and its requests with
    #: their +1s and kept enrichments (shared/feature_boards_store.py, shared/feature_requests_store.py; the
    #: ``feedback_boards`` entry).
    feature_requests: WorkspaceTable
    #: voc-engineering and voc-eng-workspace (3g3-c part 3, the ``engineering`` entry): the engineering scope's rows
    #: (``WS#{ws}#…``) and objects (``ws/{ws}/…``), each through the workspace's view; None without the engineering
    #: agents (the job is told neither table nor bucket).
    engineering: WorkspaceTable | None = None
    engineering_objects: WorkspaceObjectVersions | None = None
    #: voc-engineering itself (8.00.00): the workspace's runs' routing rows, keyed by no workspace (``RUN_SCOPE#<run>``,
    #: ``RUN_SCOPES``), each deleted only while it names this workspace (engineering_routing.py). None: not told.
    engineering_routing: Any = None
    #: voc-agents itself (3g3-c part 4, the ``engineering_agents`` entry): the engineering scope's families keyed by
    #: its id outside ``WS#{ws}#`` (``CONNECTIONS#{ws}…``, ``ISSUE_RUN#{ws}``, ``ISSUE_TRIAGE#{ws}``), which the
    #: workspace's view refuses by design; each partition is checked to be the scope's own before any call
    #: (``own_engineering_agents_partition``). With the engineering parameters' two paths (the connections' and the
    #: write tokens', ``/[<prefix>-]voc/engineering/`` and ``…/engineering-token/``). None and empty without the
    #: engineering agents.
    engineering_agents: Any = None
    engineering_parameter_prefix: str = ''
    engineering_token_prefix: str = ''
    #: (8.00.00, W5b) The Kiro API key's parameter (``/[<prefix>-]voc/engineering-kiro/api-key``, the deployment's
    #: name; since W7d told with the engineering agents whatever the harness): a workspace's own key,
    #: ``…/engineering-kiro/ws/{ws}/api-key``, is deleted with the rest of its segment (``own_segments``).
    engineering_kiro_key_parameter: str = ''
    #: voc-agents itself (W6, 7.617.00, the ``agents_on`` entry): the heartbeat's registry row of the workspace,
    #: ``AGENTS_ON`` / ``WS#{ws}`` (shared/agents_on.py), outside every workspace's keys by design and released only
    #: while it names this workspace. None: not told (counted, nothing done).
    agents_on: Any = None
    #: voc-agents itself (W6, 7.617.00, the ``plans`` entry): the plans the workspace's agents registry lists, keyed
    #: ``PLAN#{id}`` outside every workspace's keys, each read and written only once its ``META`` names this workspace
    #: (shared/plans_store.py ``workspace_plan``). None: not told (counted, nothing done).
    plans: Any = None
    #: voc-projects itself (8.00.00, G111, the ``mcp_tokens`` entry): the MCP tokens and OAuth grants that act in the
    #: workspace, in the deployment's one ``MCPGTOKEN`` partition by design (mcp_tokens.py), each deleted only while
    #: it names this workspace. None: not told (counted, nothing done).
    mcp_tokens: Any = None
    #: The parameters the deployment's own connections and Apps name (``CONNECTIONS#default``, the ``default``
    #: originals M2 leaves), read once per invocation by the first page that names any (``shared_credential_names``):
    #: kept, never deleted. None until then.
    shared_credentials: frozenset[str] | None = None
    counts: dict[str, int] = field(default_factory=dict)
    pacer: Pacer = field(default_factory=Pacer)
    #: Whether the invocation still has its hand-over reserve (handler.py): checked inside a page's tombstones, so
    #: a throttled page cannot eat the reserve (``OutOfTime``).
    time_left: Callable[[], bool] = field(default=lambda: True)
    now: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))

    @property
    def tombstones(self) -> WorkspaceTombstones:
        return WorkspaceTombstones(self.aggregates)

    @property
    def control(self) -> WorkspaceControlRows:
        return WorkspaceControlRows(self.scope, self.workspaces)

    def project_table(self, table_env: str) -> WorkspaceTable:
        """The view of the table a project partition is in, by the environment variable that names it
        (shared/project_keys.py ``ProjectPartition.table_env``); KeyError for any other."""
        return {PROJECTS_TABLE_ENV: self.projects, JOBS_TABLE_ENV: self.jobs,
                PARTICIPANTS_TABLE_ENV: self.participants}[table_env]

    def count(self, name: str, n: int = 1) -> None:
        if n:
            self.counts[name] = self.counts.get(name, 0) + n


@dataclass(frozen=True)
class Batch:
    """One page of a sweep: its rows (as read), and the cursor after them (None: the sweep is done)."""

    rows: list[dict[str, Any]]
    following: dict[str, Any] | None


Step = Callable[[Context, Batch], int]


@dataclass(frozen=True)
class Sweep:
    """One named phase of the delete (the module docstring).

    ``grants``: the grant groups of lib/utils/workspace-delete-grants.ts the entry's code needs, declared beside it
    (test_registry.py holds them equal to ``WORKSPACE_DELETE_GRANTS``, and to what the entry's table and hooks
    need). An entry's enumeration of what it reads is its pages function's own (the memory's is
    shared/memory_partitions.py, which the export reads too, so the two cannot drift)."""

    name: str
    table: str
    pages: Callable[[Context, dict[str, Any] | None], Batch]
    delete: Step
    tombstone: Step | None = None
    note: Step | None = None
    grants: tuple[str, ...] = ()


# ── Throttling ─────────────────────────────────────────────────────────────────────────────────────────────────

#: The codes a write is retried on, with a backoff, before it fails the job (a large delete beside other traffic).
THROTTLED: Final = frozenset({'ProvisionedThroughputExceededException', 'ThrottlingException',
                              'RequestLimitExceeded', 'SlowDown'})
#: How many tries a throttled write gets (the first included), and the backoff before the second (doubling, capped).
THROTTLE_ATTEMPTS: Final = 6
_THROTTLE_BACKOFF_SECONDS: Final = 0.2
_THROTTLE_BACKOFF_CAP_SECONDS: Final = 5.0


def unthrottled[T](call: Callable[[], T]) -> T:
    """``call()``, retried with a doubling backoff while DynamoDB or S3 answers a throttle (``THROTTLED``), at most
    ``THROTTLE_ATTEMPTS`` tries; any other error, or the last throttle, raises as it came."""
    for attempt in range(THROTTLE_ATTEMPTS):
        try:
            return call()
        except ClientError as error:
            if (error.response.get('Error', {}).get('Code') not in THROTTLED
                    or attempt == THROTTLE_ATTEMPTS - 1):
                raise
            time.sleep(min(_THROTTLE_BACKOFF_SECONDS * 2 ** attempt, _THROTTLE_BACKOFF_CAP_SECONDS))
    raise AssertionError('unreachable')  # pragma: no cover - the loop returns or raises


# ── Table calls, each on a parameter annotated as the layer's view (shared/test/test_ws_raw_access.py) ──────────


def _remove(table_view: WorkspaceTable, keys: Iterable[Mapping[str, Any]]) -> int:
    checked = list(keys)
    return unthrottled(lambda: table_view.batch_delete(checked))


def _remember(table_view: WorkspaceTable, rows: Iterable[Mapping[str, Any]]) -> None:
    with table_view.batch_writer() as writer:
        for row in rows:
            writer.put_item(Item=dict(row))


def _page(table_view: WorkspaceTable, attribute: str, partition: str, cursor_start: object, **kwargs: Any) -> dict:
    return table_view.query(attribute, partition, **start(cursor_start), **kwargs)


def _keys(rows: Iterable[Mapping[str, Any]], attributes: tuple[str, ...] = TABLE_KEY) -> list[dict[str, Any]]:
    return list({tuple(row[a] for a in attributes): key(row, attributes) for row in rows}.values())


# ── The inventory ──────────────────────────────────────────────────────────────────────────────────────────────

def note(ctx: Context, kind: str, values: Iterable[str]) -> None:
    """List ``values`` under ``kind`` in the workspace's inventory (puts of their keys alone: idempotent)."""
    partition = delete_work_pk(ctx.scope)
    unique = sorted({value for value in values if value})
    if unique:
        _remember(ctx.aggregates, ({'pk': partition, 'sk': f'{kind}#{value}'} for value in unique))


def inventory_page(ctx: Context, kind: str, cursor_start: object) -> tuple[list[str], dict[str, Any] | None]:
    """One page of the values listed under ``kind`` (strongly consistent), and where the next page starts."""
    page = _page(ctx.aggregates, 'pk', delete_work_pk(ctx.scope), cursor_start, ConsistentRead=True, Limit=PAGE,
                 sort_condition='begins_with(#sk, :kind)', ExpressionAttributeNames={'#sk': 'sk'},
                 ExpressionAttributeValues={':kind': f'{kind}#'})
    return [str(row['sk'])[len(kind) + 1:] for row in items(page)], last_key(page)


def inventory(ctx: Context, kind: str) -> Iterator[str]:
    """Every value listed under ``kind``, page by page."""
    following: dict[str, Any] | None = None
    while True:
        values, following = inventory_page(ctx, kind, following)
        yield from values
        if following is None:
            return


def _plugins(ctx: Context) -> list[str]:
    """Every plugin id the workspace may hold rows of: the deployment's plugins, and every one it met (credentials,
    config lists, watermarks), each a well-formed plugin id."""
    found = {*ctx.plugin_ids, *inventory(ctx, 'plugin')}
    found.update(str(row['sk']) for row in ctx.aggregates.iter_query('pk', plugin_config_pk(ctx.scope)))
    found.update(str(row['sk']).split('#', 1)[0] for listing in watermark_listings(ctx.scope)
                 for row in ctx.aggregates.iter_query('pk', listing))
    plugins = sorted(plugin for plugin in found if is_valid_plugin_identifier(plugin))
    # Listed, so a later sweep (the control rows', after the config lists and watermarks are gone) still finds them.
    note(ctx, 'plugin', plugins)
    return plugins


def _sources(ctx: Context) -> list[str]:
    """Every source the workspace's rows may be keyed by: the plugins, the sources its items named, ``unknown``."""
    return sorted({*_plugins(ctx), *inventory(ctx, 'source'), UNKNOWN_SOURCE})


# ── Partition families: listed once into the inventory, then each partition deleted page by page ─────────────────

def _partitions_sweep(name: str, partitions: Callable[[Context], Iterable[str]], *, table: str = 'aggregates',
                      note_rows: Step | None = None, grant: str | None = None,
                      query: Mapping[str, Any] | None = None, reads: tuple[str, ...] = ()) -> Sweep:
    """A sweep of every row of a set of partitions of ``table`` (a Context view, voc-aggregates by default; the
    inventory is always voc-aggregates'): the first step lists them (``partitions``,
    read while what they are found from still exists) under ``name`` in the inventory, then each is read and deleted
    a page at a time (``{inv, todo, start}``: the inventory page, the partitions of it still to do, the key within
    the first). ``reads``: the grants of the tables its listing reads beside its own."""
    def pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
        if cursor is None:
            note(ctx, name, (partition for partition in partitions(ctx) if ctx.scope.owns(partition)))
            return Batch([], {'inv': None, 'todo': [], 'inv_done': False, 'start': None})
        return walk_listed(ctx, getattr(ctx, table), name, cursor, **(query or {}))

    grants = (*(('aggregates',) if table == 'aggregates' else (grant or table, 'aggregates')), *reads)
    return Sweep(name, table, pages, delete_keys(lambda ctx: getattr(ctx, table)), note=note_rows, grants=grants)


@dataclass(frozen=True)
class OwnerList:
    """Where an owner-list entry's list is, and how to read its rows (``owner_list_sweep``)."""

    table: str
    view_of: Callable[[Context], WorkspaceTable]
    list_partition: Callable[[WorkspaceScope], str]
    listed: Callable[[WorkspaceScope, Mapping[str, Any]], Iterable[str]]
    #: What every Query of the entry adds (the conversations: their keys alone, ``KEYS_ONLY``).
    query: Mapping[str, Any] = field(default_factory=dict)


def owner_list_sweep(name: str, owners: OwnerList) -> Sweep:
    """An entry whose partitions an owner list names: a partition of rows, each naming one or more partitions of the
    same table (``owners.listed``). Stage ``list``: the list a page at a time, then each partition it names deleted
    in full, a page at a time (``{list_start, list_done, todo, start}``); stage ``drop``: the list itself, LAST, so a
    sweep stopped anywhere (a hand-over, a failure and its resume, a verify pass sending the job back) still finds
    every partition from it; each named partition is also listed in the inventory under the entry's name (8.00.00).
    The import runs use it (``IMPORT_RUN`` lists each run's ``IMPORT_RUN#{run}``), the
    members' objectives (``USERCTX_SUBS``), the people, lists and asks (``PARTICIPANTS`` lists each ``LIST#``,
    ``PERSON#``, ``EMAIL#`` and, since 7.454.00, ``ASK#`` partition) and the conversations (``CONVERSANTS`` lists each owner's
    ``WS#{ws}#USER#{sub}``, never the deployment's ``USER#{sub}``).
    The verify pass checks the list is gone and each partition it named is empty (``OWNER_LISTS``)."""
    def pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
        listed_view, owned = owners.view_of(ctx), owners.list_partition(ctx.scope)
        here = cursor or {'stage': 'list', **LIST_START}
        if here['stage'] == 'drop':
            # No cursor: what was read is deleted, so each page reads what is left of the list.
            rows = items(_page(listed_view, 'pk', owned, None, Limit=PAGE, ConsistentRead=True, **owners.query))
            return Batch(rows, {'stage': 'drop'} if rows else None)

        def named(rows: list[dict[str, Any]]) -> list[str]:
            partitions = sorted({partition for row in rows for partition in owners.listed(ctx.scope, row)
                                 if ctx.scope.owns(partition) and partition != owned})
            # (8.00.00, G109) Listed under the entry's name too, so the verify pass checks each one is empty, not only
            # that the list is gone.
            note(ctx, name, partitions)
            return partitions

        rows, following = list_stage(listed_view, owned, here, named, list_query=owners.query, row_query=owners.query)
        return Batch(rows, {'stage': 'drop'} if following is None else following)

    # The list's table (its grant group shares the table's name: the list and its partitions are all there), and
    # voc-aggregates for the inventory the named partitions are listed in.
    return Sweep(name, owners.table, pages, delete_keys(owners.view_of),
                 grants=tuple(dict.fromkeys((owners.table, 'aggregates'))))


#: Where an owner list's list stage starts (``list_stage``'s cursor).
LIST_START: Final[Mapping[str, Any]] = {'list_start': None, 'list_done': False, 'todo': [], 'start': None}


def list_stage(view: WorkspaceTable, listing: str, here: Mapping[str, Any],
               named: Callable[[list[dict[str, Any]]], list[str]], *, list_query: Mapping[str, Any],
               row_query: Mapping[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """One step of an owner list's list stage (``{list_start, list_done, todo, start}``, beside any other field of
    ``here``): a page of the partition each name in ``todo`` holds (``row_query``), then the next page of the list
    ``listing`` (``list_query``), whose rows ``named`` turns into the next ``todo``. The rows read and the cursor after
    them; None once the list and every partition it names are read. The list itself is left for its owner to delete
    last (``owner_list_sweep``'s drop stage; the projects entry's series list goes with the project's partition), so
    a stop anywhere resumes from it."""
    todo = list(here.get('todo') or [])
    if todo:
        page = _page(view, 'pk', todo[0], here.get('start'), Limit=PAGE, ConsistentRead=True, **row_query)
        following = last_key(page)
        return items(page), ({**here, 'start': following} if following else {**here, 'todo': todo[1:], 'start': None})
    if here.get('list_done'):
        return [], None
    page = _page(view, 'pk', listing, here.get('list_start'), Limit=PAGE, ConsistentRead=True, **list_query)
    following = last_key(page)
    return [], {**here, 'list_start': following, 'list_done': following is None, 'todo': named(items(page)),
                'start': None}


def walk_listed(ctx: Context, table_view: WorkspaceTable, kind: str, cursor: Mapping[str, Any],
                **query: Any) -> Batch:
    """One page of the next listed partition of ``kind`` (the cursor's ``todo``, refilled from the inventory)."""
    todo = list(cursor.get('todo') or [])
    if not todo:
        return refilled(ctx, kind, cursor)
    page = _page(table_view, 'pk', todo[0], cursor.get('start'), Limit=PAGE, ConsistentRead=True, **query)
    here = {'inv': cursor.get('inv'), 'inv_done': cursor.get('inv_done')}
    return Batch(items(page), past_page(here, todo, last_key(page)))


def refilled(ctx: Context, kind: str, cursor: Mapping[str, Any], **marks: Any) -> Batch:
    """A walk of the listed partitions of ``kind`` whose ``todo`` is empty: its end once the inventory is read, else the
    inventory's next page as its ``todo`` (``marks`` carried on the cursor)."""
    if cursor.get('inv_done'):
        return Batch([], None)
    listed, following = inventory_page(ctx, kind, cursor.get('inv'))
    return Batch([], {**marks, 'inv': following, 'todo': listed, 'inv_done': following is None, 'start': None})


def past_page(here: Mapping[str, Any], todo: list[str], following: object) -> dict[str, Any]:
    """The cursor ``here`` after one page of ``todo``'s first partition: its next page (``following``), else the next
    partition."""
    return {**here, 'todo': todo, 'start': following} if following else {**here, 'todo': todo[1:], 'start': None}


def partition_has_rows(table_view: WorkspaceTable, partition: str) -> bool:
    """Whether one partition still holds a row: one strongly consistent Query of one row's keys alone (``KEYS_ONLY``,
    which the role's Query on voc-participants, voc-conversations and the other keys-only tables requires: a
    ``Select`` of ``COUNT`` is refused there; 7.448.00, working, the review's finding)."""
    return bool(table_view.query('pk', partition, Limit=1, ConsistentRead=True, **KEYS_ONLY).get('Items'))


def listed_left(ctx: Context, table_view: WorkspaceTable, kind: str,
                cursor_start: object) -> tuple[int, dict[str, Any] | None]:
    """The verify pass's step over one inventory page of ``kind``: how many of its partitions still hold a row, and
    where the next page starts (None: done)."""
    listed, following = inventory_page(ctx, kind, cursor_start)
    return sum(partition_has_rows(table_view, partition) for partition in listed), following


def delete_keys(view_of: Callable[[Context], WorkspaceTable]) -> Step:
    """Delete a page's rows by their table key."""
    return lambda ctx, batch: _remove(view_of(ctx), _keys(batch.rows)) if batch.rows else 0


# ── credentials ────────────────────────────────────────────────────────────────────────────────────────────────

def _credential_pages(ctx: Context, _cursor: dict[str, Any] | None) -> Batch:
    names = list_parameter_names(ctx.ssm, ctx.parameter_prefix, ctx.scope.ws)
    return Batch([{'name': name} for name in names], {} if names else None)


def _note_credential_plugins(ctx: Context, batch: Batch) -> int:
    note(ctx, 'plugin', (str(row['name']).rsplit('/', 1)[-1] for row in batch.rows))
    return 0


def _delete_credentials(ctx: Context, batch: Batch) -> int:
    if not batch.rows:
        return 0
    return delete_parameters(ctx.ssm, ctx.parameter_prefix, ctx.scope.ws, [str(row['name']) for row in batch.rows])


# ── feedback ───────────────────────────────────────────────────────────────────────────────────────────────────

def _first_day(ctx: Context, today: date) -> date:
    """The earliest of the workspace's earliest-date watermark, its first daily counter and today."""
    known = [today]
    item = ctx.aggregates.get_item(earliest_date_key(ctx.scope), ConsistentRead=True).get('Item')
    if isinstance(item, Mapping) and (watermark := parse_iso_date(item.get(EARLIEST_DATE_ATTRIBUTE))) is not None:
        known.append(watermark)
    first = items(ctx.aggregates.query('pk', metric_partition(ctx.scope, DAILY_TOTAL_PK), Limit=1))
    if first and (counted := parse_iso_date(first[0].get('sk'))) is not None:
        known.append(counted)
    return min(known)


def _feedback_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """Two stages. ``days``: the ``gsi1-by-date`` partitions day by day, listing the source partition of every item
    found (and its source); nothing is deleted from an index page (it is eventually consistent). ``partitions``:
    a strongly consistent Query of each listed source partition (and of each plugin's, which a dateless item may be
    in alone), a page at a time: those rows are tombstoned and deleted."""
    if cursor is None:
        today = ctx.now().date()
        note(ctx, 'feedback', (source_partition(ctx.scope, plugin) for plugin in ctx.plugin_ids))
        return Batch([], {'stage': 'days', 'day': _first_day(ctx, today).isoformat(),
                          'last': (today + timedelta(days=_DAYS_AFTER)).isoformat(), 'start': None})
    if cursor.get('stage') == 'days':
        return _day_page(ctx, cursor)
    return walk_listed(ctx, ctx.feedback, 'feedback', cursor)


def _day_page(ctx: Context, cursor: Mapping[str, Any]) -> Batch:
    day, last = str(cursor['day']), str(cursor['last'])
    page = _page(ctx.feedback, 'gsi1pk', date_pk(ctx.scope, day), cursor.get('start'),
                 IndexName=FEEDBACK_BY_DATE_INDEX, Limit=PAGE * 5)
    found = items(page)
    note(ctx, 'feedback', (str(row.get('pk')) for row in found if ctx.scope.owns(row.get('pk'))))
    # (8.00.00, G22/G23) a re-key copy's moved original holds no index key: its partition is listed by its copy's
    # ``rekey_of`` (gsi1 projects every attribute), so no original outlives the workspace (D5).
    note(ctx, 'feedback', (original['pk'] for row in found
                           if (original := moved_original_of(row)) is not None and ctx.scope.owns(original['pk'])))
    note(ctx, 'source', (item_source(row) for row in found))
    following = last_key(page)
    if following is not None:
        return Batch([], {'stage': 'days', 'day': day, 'last': last, 'start': following})
    next_day = date.fromisoformat(day) + timedelta(days=1)
    if next_day > date.fromisoformat(last):
        return Batch([], {'stage': 'partitions', 'inv': None, 'todo': [], 'inv_done': False, 'start': None})
    return Batch([], {'stage': 'days', 'day': next_day.isoformat(), 'last': last, 'start': None})


def _counter_partitions(scope: WorkspaceScope, item: Mapping[str, Any]) -> list[str]:
    """The counter partitions the aggregator wrote for ``item`` in its workspace: its own key function, read as
    scripts/retention/rebuild_aggregates.py reads it (imported for its bucketing, never re-derived)."""
    from aggregator import handler as aggregator

    return [metric_partition(scope, pk) for pk, _field in aggregator.counter_dimensions(dict(item))]


def _note_counters(ctx: Context, batch: Batch) -> int:
    note(ctx, 'counter', (partition for row in batch.rows for partition in _counter_partitions(ctx.scope, row)))
    note(ctx, 'source', (item_source(row) for row in batch.rows))
    return 0


def _record(ctx: Context, store: str) -> dict[str, Any]:
    """What every tombstone of this job carries: no content, the job, the basis, the time, and which removal made it
    (7.604.00, ``kind``: the workspace's deletion request, so the processor's erased-item rule refuses its items
    after it as before it; voc-retention's record carries the same field for every store, jobs/retention/copies.py:
    a memory's tombstone carries it too, though the processor reads only the feedback stores')."""
    return {'store': store, 'mode': MODE, 'run_id': _run_id(ctx),
            'legal_basis': str(ctx.job.get('legal_basis') or ''), 'deleted_at': ctx.now().isoformat(),
            'kind': erased_items.KIND_REQUEST}


def _tombstone_each(ctx: Context, kind_and_ids: Iterable[tuple[str, str, Mapping[str, Any]]]) -> int:
    tombstones = ctx.tombstones
    written = 0
    for done, (kind, item_id, extra) in enumerate(kind_and_ids):
        # Every TIME_CHECK_EVERY puts (a throttled put may back off for seconds): never into the hand-over reserve.
        if done and done % TIME_CHECK_EVERY == 0 and not ctx.time_left():
            ctx.count('tombstones_written', written)
            raise OutOfTime
        ctx.pacer.wait()
        existing = unthrottled(lambda kind=kind, item_id=item_id, extra=extra: tombstones.put_new(kind, item_id, extra))
        if existing is None:
            written += 1
        elif existing.get('run_id') != _run_id(ctx):
            # Another job's (an erasure's): kept as it was. This job's own, from a page done again after a
            # hand-over, was counted when it was written.
            ctx.count('tombstones_kept')
    ctx.count('tombstones_written', written)
    return written


def _run_id(ctx: Context) -> str:
    """The run id every tombstone of this job carries (one per workspace: ``delete-{ws}``, the locks' holder)."""
    return f'delete-{ctx.scope.ws}'


def _tombstone_feedback(ctx: Context, batch: Batch) -> int:
    record = _record(ctx, STORE_FEEDBACK)
    return _tombstone_each(ctx, ((item_source(row), item_feedback_id(row),
                                  {**record, 'source': item_source(row), 'feedback_id': item_feedback_id(row)})
                                 for row in batch.rows if item_feedback_id(row)))


# ── counters ───────────────────────────────────────────────────────────────────────────────────────────────────

def _closed_counters(ctx: Context) -> Iterator[str]:
    """The counter partitions of the closed families, whatever an item still holds: every sentiment label, every
    category the workspace configures (with ``other``, the default) with each label and each of its
    subcategories, and every value of every configured dimension with each label. A workspace's messages are
    enriched with the workspace's own settings (7.08.00, shared/workspace_config.py: a workspace that saved none
    reads none, and the default categories apply), so a counter of a category whose items were all
    erased before the delete is listed here even though no stored item names it."""
    labels = SENTIMENT_LABELS
    yield from (f'{SENTIMENT_PREFIX}{label}' for label in labels)
    configured_categories = load_categories_config(ctx.settings, ctx.scope)
    # The names the model may answer with: the configured ones, or the defaults while none are saved.
    categories: dict[str, list[str]] = {name: [] for name in (*allowed_category_names(configured_categories), 'other')}
    for category in configured_categories:
        listed = category.get('subcategories')
        configured: list[Any] = listed if isinstance(listed, list) else []
        categories[str(category['name'])] = [str(sub.get('name')) for sub in configured
                                             if isinstance(sub, Mapping) and isinstance(sub.get('name'), str)]
    for name, subcategories in categories.items():
        yield f'{CATEGORY_PREFIX}{name}'
        yield from (f'{SUBCATEGORY_PREFIX}{name}#{sub}' for sub in subcategories)
        yield from (f'{_CATEGORY_SENTIMENT_PREFIX}{name}#{label}' for label in labels)
    for dimension in load_dimensions_config(ctx.settings, ctx.scope):
        for value in allowed_values(dimension):
            yield f'{DIMENSION_PREFIX}{dimension["key"]}#{value}'
            yield from (f'{DIMENSION_SENTIMENT_PREFIX}{dimension["key"]}#{value}#{label}' for label in labels)


def _counter_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """Stage ``types`` first: the fixed counters, the closed families' (``_closed_counters``), and every partition
    the ``metric_type`` index names for each fixed type, listed beside the ones the feedback pages listed; then
    (7.616.00, P3-3) stage ``ws``: every counter partition the aggregator wrote for the workspace, read through its
    keys-only ``gsi2-by-workspace-counter`` index (``ws_counter`` = ``WS#{ws}#COUNTERS``), so a counter no stored item, setting
    or metric type names any more (a free-text subcategory whose items were erased, a category an item left, rows at
    0: counter rows carry no TTL) goes too; then each listed partition's rows (``walk_listed``). A row written before
    7.616.00 carries no ``ws_counter`` until voc-retention's layout backfill sets it (8.00.00, G113: its mark,
    shared/plans_store.py ``COUNTERS_BACKFILL_MARK``, in the plans' key space this role reads); until then the sweep
    refuses by name (``CountersBackfillPending``: the job fails resumable, nothing of the counters deleted yet) instead
    of keeping such a row."""
    if cursor is None:
        if ctx.plans is None:
            ctx.count('counters_backfill_not_told')
        elif not unthrottled(lambda: plans_store.counters_backfill_done(ctx.plans)):
            raise plans_store.CountersBackfillPending('the counters backfill has not run yet')
        note(ctx, 'counter', (*(metric_partition(ctx.scope, pk) for pk in (*_FIXED_COUNTERS, *_closed_counters(ctx))),
                              meta_partition(ctx.scope)))
        return Batch([], {'stage': 'types', 'i': 0, 'start': None})
    if cursor.get('stage') == 'types':
        index = int(cursor['i'])
        if index >= len(_METRIC_TYPES):
            return Batch([], {'stage': 'ws', 'start': None})
        page = _page(ctx.aggregates, 'metric_type', metric_type_partition(ctx.scope, _METRIC_TYPES[index]),
                     cursor.get('start'), IndexName=AGGREGATES_BY_METRIC_TYPE_INDEX, Limit=PAGE * 5)
        note(ctx, 'counter', (str(row.get('pk')) for row in items(page) if ctx.scope.owns(row.get('pk'))))
        following = last_key(page)
        return Batch([], {'stage': 'types', 'i': index if following else index + 1, 'start': following})
    if cursor.get('stage') == 'ws':
        page = _page(ctx.aggregates, WORKSPACE_COUNTER_ATTRIBUTE, workspace_counter_partition(ctx.scope),
                     cursor.get('start'), IndexName=AGGREGATES_BY_WORKSPACE_COUNTER_INDEX, Limit=PAGE * 5)
        # (a page holds a row per partition and day: the partitions noted once each)
        note(ctx, 'counter', dict.fromkeys(str(row.get('pk')) for row in items(page) if ctx.scope.owns(row.get('pk'))))
        following = last_key(page)
        if following:
            return Batch([], {'stage': 'ws', 'start': following})
        return Batch([], {'stage': 'rows', 'inv': None, 'todo': [], 'inv_done': False, 'start': None})
    return walk_listed(ctx, ctx.aggregates, 'counter', cursor)


# ── the other aggregates families ──────────────────────────────────────────────────────────────────────────────

def _source_runs(ctx: Context) -> list[str]:
    """Each source's manual run rows and (since 8.00.00) its scheduled run rows, ``WS#{ws}#SCHEDULED_RUN#``
    (base_ingestor.py ``_record_scheduled_run``: kept a day by their ``ttl``, gone at once here). A source that is no
    plugin has no scheduled rows: its partition is one empty Query."""
    sources = _sources(ctx)
    return [*(source_run_pk(ctx.scope, source) for source in sources),
            *(scheduled_run_pk(ctx.scope, source) for source in sources)]


def _failures(ctx: Context) -> list[str]:
    return [ctx.scope.key('FAILURES', plugin) for plugin in _plugins(ctx)]


def _circuits(ctx: Context) -> list[str]:
    return [ctx.scope.key('CIRCUIT', plugin) for plugin in _plugins(ctx)]


def _logs(ctx: Context) -> list[str]:
    return [ctx.scope.key('LOGS', kind, source) for source in _sources(ctx) for kind in _LOG_KINDS]


def _scraper_ids(configs: object) -> set[str]:
    """The ``id`` of every entry of a stored config list (its JSON text); none for anything else."""
    try:
        entries = json.loads(configs) if isinstance(configs, str) else []
    except ValueError:
        return set()
    return {str(entry['id']) for entry in entries if isinstance(entries, list) and isinstance(entry, Mapping)
            and isinstance(entry.get('id'), str) and entry['id'] and '#' not in entry['id']}


def _scraper_runs(ctx: Context) -> list[str]:
    """``SCRAPER_RUN#{id}`` of every scraper the workspace's config lists name, now or in their history."""
    ids: set[str] = set()
    for partition in (plugin_config_pk(ctx.scope), plugin_config_history_pk(ctx.scope)):
        for row in ctx.aggregates.iter_query('pk', partition):
            ids |= _scraper_ids(row.get('configs'))
    return [scraper_run_pk(ctx.scope, scraper_id) for scraper_id in sorted(ids)]


#: A prototype row's key and the pin form id it stores (shared/prototype_pins.py ``PIN_FORM_FIELD``, 3h-S7). The
#: page's ``Limit`` and ``ConsistentRead`` are ``list_stage``'s.
_PROTOTYPE_FORM: Final = {'Select': 'SPECIFIC_ATTRIBUTES', 'ProjectionExpression': '#pk, #sk, #pf',
                          'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#pf': PIN_FORM_FIELD},
                          'sort_condition': 'begins_with(#sk, :prototype)',
                          'ExpressionAttributeValues': {':prototype': PROTOTYPE_SK_PREFIX}}
#: The pins entry's name, and its kind in the inventory.
PIN_FAMILY: Final = 'prototype_pins'
#: Its listing's stages, one Query a step: the forms partition's pages, then the project registry and each listed
#: project's ``PROTOTYPE#`` rows (``list_stage``), then the pin form registry's pages; then the listed pin partitions'
#: rows (``walk_listed``).
_PIN_FORMS_STAGE: Final = 'forms'
_PIN_PROTOTYPES_STAGE: Final = 'prototypes'
#: (8.00.00, G77) then the scope's pin form registry's pages (``_pin_pages``).
_PIN_REGISTRY_STAGE: Final = 'registry'


def _note_pin_forms(ctx: Context, forms: Iterable[object]) -> None:
    """``PINS#{form}`` of each pin form among ``forms`` listed under ``prototype_pins`` (only a pin form's id, the
    erasure's rule, jobs/retention/pins.py: a hand-made form id is no pin form)."""
    note(ctx, PIN_FAMILY, (pins_pk(form, workspace=ctx.scope) for form in forms if is_pin_form_id(form)))


def _registered_project_partitions(scope: WorkspaceScope) -> Callable[[list[dict[str, Any]]], list[str]]:
    """A page of the project registry's rows → each listed project's own partition (an id not shaped like one names
    no partition, skipped: the claim's own rule)."""
    def named(rows: list[dict[str, Any]]) -> list[str]:
        ids = (str(row.get('sk') or '') for row in rows)
        return [project_pk(project_id, workspace=scope) for project_id in ids
                if LONG_OPAQUE_ID_RE.fullmatch(project_id)]
    return named


def _pin_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """``PINS#{form}`` of every pin form the workspace has (7.98.00, 3g-pin: a pin form's pins live in a partition of
    their own, which no other row names), found three ways, before any goes, then each deleted in full. Stage
    ``forms``: the forms partition's ``FORM#pf_…`` rows a page at a time (before ``feedback_forms``, after this entry).
    Stage ``prototypes`` (8.00.00, G112: paged, so a registry of any size hands over like any other sweep instead of
    restarting its listing each try, M4's discard of the migration's default the largest): the pin form each
    prototype row names (``prototype_row_form``: its stored form since 3h-S7, else the deployment's ``pin_form_id`` of
    its document), as voc-retention's erasure finds them (jobs/retention/pins.py), from each project the registry
    ``WS#{ws}#PROJECT_IDS`` lists, a page of the registry or of one project's ``PROTOTYPE#`` rows (their key and
    stored form alone, strongly consistent) a step, before ``projects`` (``list_stage``: the registry is not this
    entry's to delete). Stage ``registry`` (8.00.00, G77): every form the workspace's pin form registry lists
    (``WS#{ws}#PIN_FORM_IDS``, shared/prototype_pins.py ``list_pin_form``: put before a form's first pin), a page a
    step, which reaches the pins of a form deleted from the forms page whose prototype row is gone too; the
    registry's own partition is listed with them and sorts after every ``PINS#`` partition, so it is the entry's last
    partition deleted and a retried listing still finds every form. The forms page's delete removes a form's row and
    keeps its pins, and a project's or a prototype's delete keeps its form and pins, so any one way alone leaves some
    behind (VBF-4). Then each listed partition's rows (``walk_listed``). A pin written before 8.00.00 under a form
    whose prototype row and form row are both gone is reached once scripts/workspaces/pin_form_ids_backfill.py has
    listed its form."""
    here = cursor or {'stage': _PIN_FORMS_STAGE, 'start': None}
    stage = here.get('stage')
    if stage == _PIN_FORMS_STAGE:
        page = _page(ctx.aggregates, 'pk', pin_forms_pk(workspace=ctx.scope), here.get('start'), Limit=PAGE,
                     ConsistentRead=True, **KEYS_ONLY)
        _note_pin_forms(ctx, (str(row.get('sk') or '').removeprefix('FORM#') for row in items(page)
                              if str(row.get('sk') or '').startswith(PIN_FORM_SK_PREFIX)))
        following = last_key(page)
        return Batch([], {'stage': _PIN_FORMS_STAGE, 'start': following} if following
                     else {'stage': _PIN_PROTOTYPES_STAGE, **LIST_START})
    if stage == _PIN_PROTOTYPES_STAGE:
        rows, following = list_stage(ctx.projects, project_registry_pk(workspace=ctx.scope), here,
                                     _registered_project_partitions(ctx.scope), list_query=KEYS_ONLY,
                                     row_query=_PROTOTYPE_FORM)
        _note_pin_forms(ctx, (prototype_row_form(row) for row in rows))
        if following is None:
            return Batch([], {'stage': _PIN_REGISTRY_STAGE, 'start': None})
        return Batch([], following)
    if stage == _PIN_REGISTRY_STAGE:
        registry = pin_form_ids_pk(workspace=ctx.scope)
        page = _page(ctx.aggregates, 'pk', registry, here.get('start'), Limit=PAGE, ConsistentRead=True, **KEYS_ONLY)
        _note_pin_forms(ctx, (str(row.get('sk') or '') for row in items(page)))
        following = last_key(page)
        if following:
            return Batch([], {'stage': _PIN_REGISTRY_STAGE, 'start': following})
        # The registry's own partition, listed last: it sorts after every ``PINS#`` partition (``PINS#`` <
        # ``PIN_FORM_IDS``), so the rows stage deletes it after the pins it names.
        note(ctx, PIN_FAMILY, [registry])
        return Batch([], {'inv': None, 'todo': [], 'inv_done': False, 'start': None})
    # The rows stage: a walk's cursor carries no ``stage`` (``walk_listed`` builds its own).
    return walk_listed(ctx, ctx.aggregates, PIN_FAMILY, here)


def _import_run_list(scope: WorkspaceScope) -> str:
    """The import runs' summary partition: one row per run (shared/import_runs.py)."""
    return scope.key(LIST_PK)


def _import_run_detail(scope: WorkspaceScope, row: Mapping[str, Any]) -> list[str]:
    """The detail partition a summary row names (``IMPORT_RUN#{run}``)."""
    run_id = row.get('run_id')
    return [scope.key(LIST_PK, run_id)] if isinstance(run_id, str) and run_id and '#' not in run_id else []


def _per_sub(partition_of: Callable[[str, WorkspaceScope], str]) -> Callable[[WorkspaceScope, Mapping[str, Any]],
                                                                             list[str]]:
    """An owner list whose rows are keyed by a person's sub (``sk``): each row names ``partition_of(sub, scope)``,
    inside the workspace whatever the sub holds (the scope's prefix is fixed); a row with no sub names nothing."""
    def listed(scope: WorkspaceScope, row: Mapping[str, Any]) -> list[str]:
        sub = row.get('sk')
        return [partition_of(sub, scope)] if isinstance(sub, str) and sub else []
    return listed


#: The partition each agents registry row names, by its ``sk``'s kind (shared/ws_repo.py's builders, which refuse an id
#: of the wrong shape): since 3g3-c also an engineering setting's (``ENGINEERING#engineering``,
#: ``ENGINEERING#engineering_setup``, shared/engineering_settings_rows.py), with its history.
_PLAN_REGISTRY_KIND: Final = plans_store.REGISTRY_SK_PREFIX.removesuffix('#')
_AGENT_REGISTRY_KINDS: Final[Mapping[str, Callable[[WorkspaceScope, str], str]]] = {
    'AGENT': agent_pk, 'WORKFLOW': workflow_pk, 'RUN': agent_run_pk, 'ENGINEERING': engineering_settings_pk}


def _agent_partitions(scope: WorkspaceScope, row: Mapping[str, Any]) -> list[str]:
    """The partition an agents registry row names (``AGENT#{id}``, ``WORKFLOW#{id}``, ``RUN#{run}``,
    ``ENGINEERING#{which}``), inside the workspace; a row of any other shape names nothing (logged by kind, never by
    value)."""
    kind, _, row_id = str(row.get('sk') or '').partition('#')
    if kind in (_PLAN_REGISTRY_KIND, 'SEED'):
        return []  # (W6) a plan's rows are the plans entry's, outside the workspace's keys; a seed marker names none
    build = _AGENT_REGISTRY_KINDS.get(kind)
    if build is None:
        logger.warning('agents registry row of an unknown kind left to the registry\'s own delete')
        return []
    try:
        return [build(scope, row_id)]
    except ValueError:
        logger.warning('agents registry row naming a malformed id left to the registry\'s own delete')
        return []


#: The owner-list entries, by name (``owner_list_sweep``; the verify pass checks each list is gone and each partition
#: it named is empty).
OWNER_LISTS: Final = {
    'import_runs': OwnerList('aggregates', lambda ctx: ctx.aggregates, _import_run_list, _import_run_detail),
    # Each member who saved objectives in the workspace, a former one too (shared/ws_repo.py user_context_owners_pk),
    # each naming their WS#{ws}#USERCTX#{sub} (shared/company_context.py).
    'user_contexts': OwnerList('aggregates', lambda ctx: ctx.aggregates, user_context_owners_pk,
                               _per_sub(lambda sub, scope: my_context_key(sub, workspace=scope)['pk'])),
    # Each person who ever kept a conversation in the workspace, a former member too (shared/ws_repo.py
    # conversants_pk; each writer lists its owner before it writes a conversation, shared/conversations.py), each
    # naming their WS#{ws}#USER#{sub} (its CONV# and RUNCANCEL# rows), never the deployment's USER#{sub}. Read for
    # keys alone, which the delete role's grant on voc-conversations also holds it to.
    'conversations': OwnerList('conversations', lambda ctx: ctx.conversations, conversants_pk,
                               _per_sub(conversation_partition), KEYS_ONLY),
    # voc-participants' index of the workspace's people and lists (7.31.00, shared/participants_keys.py
    # participants_index_pk; a list is listed before it is written, a person and its guard in their own transaction),
    # each row naming one LIST#, PERSON#, EMAIL#
    # or (7.454.00, an ask listed before its first row) ASK# partition of the workspace, never the deployment's. Read
    # for keys alone: no address or name is read.
    'participants': OwnerList('participants', lambda ctx: ctx.participants,
                              lambda scope: participants_index_pk(workspace=scope),
                              lambda scope, row: indexed_partitions(row, workspace=scope), KEYS_ONLY),
    # The workspace's Documents Library in voc-projects (7.62.00, shared/library_keys.py): WS#{ws}#LIBRARY's item rows
    # each name their passages' WS#{ws}#LIBRARY_CHUNKS#{item}, deleted in full, then the library itself (its items,
    # slug guards and count) LAST. Keys only; its objects are under ws/{ws}/library/, which the objects sweep takes.
    'library': OwnerList('projects', lambda ctx: ctx.projects, lambda scope: library_pk(workspace=scope),
                         lambda scope, row: listed_chunk_partitions(row, workspace=scope), KEYS_ONLY),
    # The workspace's agents and workflows in voc-agents (7.80.00, shared/agents_store.py): its registry names each
    # agent's partition (its META, pause history and runs), each workflow's (its CURRENT row and revisions) and, by a
    # run's own registry row, that run's journal, and (3g3-c) each engineering setting's partition with its history;
    # each deleted in full (the listing index's rows with them), then the registry LAST. Keys only.
    'agents': OwnerList('agents', lambda ctx: ctx.agents, agent_registry_pk, _agent_partitions, KEYS_ONLY),
}


def _note_forms(ctx: Context, batch: Batch) -> int:
    """Each form's id, for its ``FORM#{id}`` lookup row in voc-workspaces (the control rows' sweep): from the form rows
    (``FORM#{id}``) only. A form's own rows beside it (schema version 2, 7.55.00: ``FORMREV#``, ``FORMFUNNEL#``,
    ``FORMSESSION#``, and its test responses ``{id}#…`` in the test partition) name the same form, and the AI drafts'
    hourly counters (``FORMDRAFT#``) name none."""
    note(ctx, 'form', (str(row.get('form_id') or str(row.get('sk') or '').removeprefix('FORM#'))
                       for row in batch.rows if str(row.get('sk') or '').startswith('FORM#')))
    return 0


# ── watermarks ─────────────────────────────────────────────────────────────────────────────────────────────────

def watermark_listings(scope: WorkspaceScope) -> tuple[str, str]:
    """The partitions that list a workspace's voc-watermarks rows, walked in this order: every plugin's watermarks,
    then the inbox senders' counter rows (8.00.00, G164: listed apart, so their erasure's delete reaches nothing else)."""
    return scope.key(WATERMARK_DIRECTORY), scope.key(SENDER_DIRECTORY)


def _watermark_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """One page of the workspace's watermark listings, listing by listing (``watermark_listings``)."""
    listings = watermark_listings(ctx.scope)
    here = cursor or {'stage': 0, 'start': None}
    index = int(here.get('stage', 0))
    if index >= len(listings):
        return Batch([], None)
    page = _page(ctx.aggregates, 'pk', listings[index], here.get('start'), Limit=PAGE, ConsistentRead=True)
    following = last_key(page)
    if following:
        return Batch(items(page), {'stage': index, 'start': following})
    done = index + 1 >= len(listings)
    return Batch(items(page), None if done else {'stage': index + 1, 'start': None})


def _delete_watermarks(ctx: Context, batch: Batch) -> int:
    """Each listed watermark (``{prefix}{sk}``, shared/ws_repo.py ``watermark_directory_key``), then its row."""
    if not batch.rows:
        return 0
    deleted = _remove(ctx.watermarks, [{'source': f'{ctx.scope.prefix}{row["sk"]}'} for row in batch.rows])
    _remove(ctx.aggregates, _keys(batch.rows))
    return deleted


# ── memory ─────────────────────────────────────────────────────────────────────────────────────────────────────

def memory_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """One page of the workspace's memory rows, partition by partition of shared/memory_partitions.py (the company
    memories, each personal status partition of the index, the cursors, the imports: the ones the export reads);
    the verify pass reads them the same way. A memory's events are its own partition, deleted with it."""
    stages = memory_partitions(ctx.scope)
    here = cursor or {'stage': 0, 'start': None}
    index = int(here['stage'])
    if index >= len(stages):
        return Batch([], None)
    part = stages[index]
    # The table's own partitions strongly consistent; an index cannot be (the verify pass reads it again).
    consistency = {} if part.index else {'ConsistentRead': True}
    page = _page(ctx.memory, part.attribute, part.partition, here.get('start'), Limit=PAGE, **part.query_options(),
                 **consistency)
    following = last_key(page)
    return Batch(items(page), {'stage': index, 'start': following} if following else {'stage': index + 1, 'start': None})


def _memory_id(row: Mapping[str, Any]) -> str | None:
    memory_id = row.get('memory_id')
    return memory_id if isinstance(memory_id, str) and memory_id and str(row.get('sk', '')).startswith('MEM#') else None


def _tombstone_memories(ctx: Context, batch: Batch) -> int:
    record = _record(ctx, STORE_MEMORY)
    return _tombstone_each(ctx, ((STORE_MEMORY, memory_id, {**record, 'memory_id': memory_id,
                                                            'scope': str(row.get('scope') or '')})
                                 for row in batch.rows if (memory_id := _memory_id(row)) is not None))


def _delete_memories(ctx: Context, batch: Batch) -> int:
    """Each memory's events (``MEMEVT#{id}``, every page), then the page's rows by their table key (a personal
    memory's base row, as the status index projects it)."""
    deleted = 0
    for memory_id in sorted({memory_id for row in batch.rows if (memory_id := _memory_id(row)) is not None}):
        partition, cursor_start = memory_event_pk(ctx.scope, memory_id), None
        while True:
            page = _page(ctx.memory, 'pk', partition, cursor_start, Limit=PAGE, ConsistentRead=True, **KEYS_ONLY)
            if rows := items(page):
                deleted += _remove(ctx.memory, _keys(rows))
            cursor_start = last_key(page)
            if cursor_start is None:
                break
    ctx.count('memory_events', deleted)
    return _remove(ctx.memory, _keys(batch.rows)) if batch.rows else 0


# ── exports ────────────────────────────────────────────────────────────────────────────────────────────────────

def _export_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """First every export marked ``erased`` (shared/export_jobs.py ``mark_erased``: no link is signed for one again)
    and every open export upload aborted (the export job's own sweep, as voc-retention's exports phase does), then
    the export jobs' rows a page at a time. Their LOCK, held by the delete, stays until the job's last step
    (handler.py): while it holds ``delete-{ws}`` an erasure that meets the workspace cannot take it over and
    re-create the partition after this sweep (shared/export_jobs.py ``hold_for_erasure``)."""
    if cursor is None:
        mark_erased(ctx.aggregates, ctx.now())
        for upload_key, upload_id in ctx.exports.open_uploads():
            ctx.exports.abort_multipart_upload(upload_key, upload_id)
            ctx.count('export_uploads_aborted')
        return Batch([], {'start': None})
    page = _page(ctx.aggregates, 'pk', export_job_pk(ctx.scope), cursor.get('start'), Limit=PAGE, ConsistentRead=True)
    following = last_key(page)
    return Batch([row for row in items(page) if row.get('sk') != WORKSPACE_LOCK_SK],
                 {'start': following} if following else None)


# ── objects (the raw bucket's, then the import bucket's) ───────────────────────────────────────────────────────

#: Rounds a version S3 would not delete gets before the sweep fails (it resumes from the start of the prefix).
_OBJECT_RETRIES: Final = 5
#: A bucket's versions, by the Context field holding them.
Versions = Callable[[Context], WorkspaceObjectVersions]


def _object_pages_for(versions: Versions, aborted: str) -> Callable[[Context, dict[str, Any] | None], Batch]:
    """The pages of one bucket's ``ws/{ws}/``: every open upload there aborted first (each counted as ``aborted``),
    then the first page of versions and delete markers left (no listing cursor: what was listed is deleted, so each
    page lists what is left)."""
    def pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
        bucket = versions(ctx)
        if cursor is None:
            for upload_key, upload_id in bucket.open_uploads():
                bucket.abort_upload(upload_key, upload_id)
                ctx.count(aborted)
            return Batch([], {'failed_rounds': 0})
        page = bucket.list_page(None)
        rows = [{'key': version.key, 'version_id': version.version_id} for version in page.versions]
        return Batch(rows, {'failed_rounds': int(cursor.get('failed_rounds') or 0)} if rows else None)
    return pages


def _delete_objects_for(versions: Versions) -> Step:
    """A page's versions deleted by version id; a version S3 refuses is listed again with the next page, and fails
    the sweep after ``_OBJECT_RETRIES`` rounds."""
    def delete(ctx: Context, batch: Batch) -> int:
        if not batch.rows:
            return 0
        failures = versions(ctx).delete([ObjectVersion(str(row['key']), str(row['version_id'])) for row in batch.rows])
        if failures:
            rounds = int((batch.following or {}).get('failed_rounds') or 0) + 1
            if rounds > _OBJECT_RETRIES:
                raise RuntimeError(f'{len(failures)} object versions could not be deleted')
            if batch.following is not None:
                batch.following['failed_rounds'] = rounds
        return len(batch.rows) - len(failures)
    return delete


def _raw_objects(ctx: Context) -> WorkspaceObjectVersions:
    return ctx.objects


def _import_objects(ctx: Context) -> WorkspaceObjectVersions:
    return ctx.import_objects


# ── engineering (3g3-c part 3: the engineering scope's rows and objects) ──────────────────────────────────────────

#: The keys one page of the engineering Scan evaluates at most (DynamoDB applies it before the filter; a page of keys
#: alone stays far under its 1 MB): about 4.2k rows in all on a busy deployment, so a handful of pages.
ENGINEERING_SCAN_LIMIT: Final = 1000
#: Where an engineering page's rows come from (``_STAGE``, on each row and in the cursor): voc-engineering's rows, then
#: voc-eng-workspace's object versions.
_STAGE: Final = 'stage'
_ROWS: Final = 'rows'
_OBJECTS: Final = 'objects'
#: The counts of what the entry deleted, and of a workspace it did not reach.
ENGINEERING_ROWS: Final = 'engineering_rows'
ENGINEERING_OBJECTS: Final = 'engineering_objects'
NOT_ITS_SCOPE: Final = 'engineering_not_its_scope'
NOT_DEPLOYED: Final = 'engineering_not_deployed'
#: (8.00.00, the owner's decision #9) What follows ``WS#{ws}#`` in the workspace's audit partitions of voc-engineering.
ENGINEERING_AUDIT_PREFIX: Final = 'AUDIT#'


#: The id ``-c discardWorkspace`` names (``DISCARD_ENGINEERING_ENV``), or '' without it.
DISCARD_ENGINEERING_WORKSPACE: Final = os.environ.get(DISCARD_ENGINEERING_ENV, '')


def is_discard_of_engineering(ctx: Context) -> bool:
    """Whether the job is M4's discard of the one id ``-c discardWorkspace`` names (the variable is read once at import;
    the module attribute is read at each call, so a test patches it): the copies M2 made of the deployment's engineering data, under default's id, which only that discard's
    grants reach. A route's delete of that workspace, or a discard of any other, is not."""
    return bool(DISCARD_ENGINEERING_WORKSPACE) and ctx.scope.ws == DISCARD_ENGINEERING_WORKSPACE and is_discard(ctx.job)


def engineering_workspace(ctx: Context) -> bool:
    """Whether the workspace's engineering data is the job's to sweep: since 8.00.00 (W4) every workspace's (each has
    its own engineering agents, keyed by its id: ``WS#{ws}#…``, ``ws/{ws}/…``, ``CONNECTIONS#{ws}…``,
    ``ISSUE_RUN#{ws}``), the engineering scope's own included, and M4's discard of default
    (``is_discard_of_engineering``)."""
    if is_discard(ctx.job):
        return is_discard_of_engineering(ctx)   # (a discard's grants reach the one id it names alone)
    return is_workspace_id(ctx.scope.ws)


def engineering_reachable(ctx: Context) -> bool:
    """Whether the workspace's engineering data is the job's (``engineering_workspace``) and the deployment has the
    engineering agents (the job told their table and bucket). Read at each call, so a test sets the scope."""
    return engineering_workspace(ctx) and ctx.engineering is not None and ctx.engineering_objects is not None


def _engineering_table(ctx: Context) -> WorkspaceTable:
    if ctx.engineering is None:
        raise RuntimeError('the engineering table is not configured')
    return ctx.engineering


def _engineering_objects(ctx: Context) -> WorkspaceObjectVersions:
    if ctx.engineering_objects is None:
        raise RuntimeError('the engineering workspace bucket is not configured')
    return ctx.engineering_objects


def _own_engineering_key(ctx: Context, row: Mapping[str, Any]) -> dict[str, Any]:
    """``row``'s key, only when it is one of the workspace's partitions (``WS#{ws}#…``); ``OutOfScopeError`` for any
    other (the layer's Scan and batch delete refuse it too: held here once more, before anything is sent)."""
    if not ctx.scope.owns(row.get('pk')) or not isinstance(row.get('sk'), str):
        raise OutOfScopeError('an engineering key outside the workspace')
    return key(row, TABLE_KEY)


def _audit_partition(ctx: Context, pk: object) -> bool:
    """(8.00.00, the owner's decision #9) Whether ``pk`` is one of the workspace's audit partitions in voc-engineering
    (``WS#{ws}#AUDIT#…``: its host writes' audit rows, engineering/connectors/records.py ``hostwrite_pk``): kept for good
    as the workspace's audit trail is (``handler.KEPT``), and the audit-row guard denies this role their delete."""
    return isinstance(pk, str) and pk.startswith(f'{ctx.scope.prefix}{ENGINEERING_AUDIT_PREFIX}')


def engineering_key_page(ctx: Context, cursor_start: object) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """One page of the keys of the workspace's rows in voc-engineering, and where the next page starts (None: done): a
    keys-only, strongly consistent Scan (``KEYS_ONLY``: the delete role's Scan requires it) through the workspace's
    view, which filters on ``begins_with(pk, 'WS#{ws}#')`` and refuses any other row it is handed. The cursor is a
    position in the whole table (often another scope's key: ``Limit`` applies before the filter). Its audit
    partitions' rows are left out (``_audit_partition``): neither deleted nor counted as left."""
    page = _engineering_table(ctx).scan(Limit=ENGINEERING_SCAN_LIMIT, ConsistentRead=True, **KEYS_ONLY,
                                        **start(cursor_start))
    return ([_own_engineering_key(ctx, row) for row in items(page) if not _audit_partition(ctx, row.get('pk'))],
            last_key(page))


_engineering_object_pages = _object_pages_for(_engineering_objects, 'engineering_uploads_aborted')
_delete_engineering_versions = _delete_objects_for(_engineering_objects)


def _engineering_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """The engineering scope's own workspace's engineering data; for any other workspace nothing, counted
    (``NOT_ITS_SCOPE``; ``NOT_DEPLOYED`` for the scope's without the engineering agents), no call sent. Stage
    ``rows``: the keys of its rows in voc-engineering, a Scan page at a time (``engineering_key_page``, the cursor's
    ``start``); stage ``objects``: voc-eng-workspace under ``ws/{ws}/`` as the raw bucket's (its open uploads aborted,
    then every version and delete marker, the cursor's ``objects``)."""
    if cursor is None:
        if not engineering_workspace(ctx):
            ctx.count(NOT_ITS_SCOPE)
            return Batch([], None)
        if not engineering_reachable(ctx):
            ctx.count(NOT_DEPLOYED)
            return Batch([], None)
        return Batch([], {_STAGE: _ROWS, 'start': None})
    if cursor.get(_STAGE) == _ROWS:
        rows, following = engineering_key_page(ctx, cursor.get('start'))
        return Batch([{**row, _STAGE: _ROWS} for row in rows],
                     {_STAGE: _ROWS, 'start': following} if following else {_STAGE: _OBJECTS, _OBJECTS: None})
    if cursor.get(_STAGE) != _OBJECTS:
        raise ValueError('an engineering cursor names no stage')
    inner = _engineering_object_pages(ctx, cursor.get(_OBJECTS))
    if inner.following is None:
        return Batch([], None)
    return Batch([{**row, _STAGE: _OBJECTS} for row in inner.rows], {_STAGE: _OBJECTS, _OBJECTS: inner.following})


def delete_engineering(ctx: Context, batch: Batch) -> int:
    """A page of the engineering entry deleted: its rows by their keys (each one of the workspace's, checked first:
    one outside it refuses the whole page before anything is sent), or its object versions by version id (the layer
    refuses one outside ``ws/{ws}/``; one S3 would not delete is listed again, as the raw bucket's)."""
    if not batch.rows:
        return 0
    stages = {row.get(_STAGE) for row in batch.rows}
    if stages == {_ROWS}:
        keys = [_own_engineering_key(ctx, row) for row in batch.rows]
        # (8.00.00) The page's runs' routing rows first, while their META still names them (engineering_routing.py).
        if ctx.engineering_routing is not None:
            delete_routing(ctx.engineering_routing, ctx.scope.ws, run_ids(ctx.scope.ws, keys), ctx.count, unthrottled)
        deleted = _remove(_engineering_table(ctx), keys)
        ctx.count(ENGINEERING_ROWS, deleted)
        return deleted
    if stages != {_OBJECTS}:
        raise ValueError('an engineering page mixes its stages')
    inner = Batch([{'key': row['key'], 'version_id': row['version_id']} for row in batch.rows],
                  (batch.following or {}).get(_OBJECTS))
    deleted = _delete_engineering_versions(ctx, inner)
    ctx.count(ENGINEERING_OBJECTS, deleted)
    return deleted


# ── engineering_agents (3g3-c part 4: the engineering scope's voc-agents families and its SSM credentials) ──────────

#: The engineering module keys these voc-agents families by the scope's id, outside ``WS#{ws}#`` (engineering/
#: connectors/connections.py ``PARTITION``, attestations.py ``attestation_pk``, github_apps.py ``SETUP_PARTITION``,
#: shared/agents_store.py ``ISSUE_RUN_PK`` and ``ISSUE_TRIAGE_PK``): this bundle ships no engineering module, so the
#: keys are built here and test_engineering_agents_sweep.py holds them to those builders.
def setup_pk(ws: str) -> str:
    """The GitHub App setup's one-time states (``STATE#``)."""
    return f'{connections_pk(ws)}#SETUP'


def fixed_engineering_agents_partitions(ws: str) -> tuple[str, ...]:
    """The scope's fixed voc-agents partitions (deleted in the inventory's sort order, so the connections' own,
    ``CONNECTIONS#{ws}``, goes first of them: its rows' credentials and attestations are taken from each of its pages
    before that page's rows go, ``delete_engineering_agents``); since 8.00.00 (W7d) with its Kiro key's models
    listings, ``KIRO_LISTING#{ws}`` (shared/engineering_kiro_listing.py ``listing_partition``: the deployment's own,
    ``KIRO_LISTING#engineering``, is never one of them)."""
    listings = (kiro_listing_partition(ws),) if is_workspace_id(ws) else ()
    return setup_pk(ws), f'ISSUE_RUN#{ws}', f'ISSUE_TRIAGE#{ws}', *listings, connections_pk(ws)


#: A connection's id and a GitHub App's id (engineering/connectors/connections.py ``CONNECTION_ID``, ``APP_NUMBER``),
#: checked before either names a partition or a parameter: shared/agents_store.py ``CONNECTION_ID_RE`` and
#: shared/github_rest.py ``GITHUB_NUMBER`` (imported above); a connection row's prefix, shared/engineering_agent_runs.py
#: ``CONNECTION_ROW_PREFIX``.
CONNECTION_ID: Final = CONNECTION_ID_RE
APP_ID: Final = GITHUB_NUMBER
CONNECTION_ROW: Final = CONNECTION_ROW_PREFIX
APP_ROW: Final = 'GITHUB_APP#'
#: (The GitHub Apps' parameters are named by shared/engineering_parameters.py, the one builder of the engineering
#: credentials' names: ``engineering_parameter_names`` below.)
#: The inventory kind the entry lists its partitions under (``note``): the fixed ones and each connection's
#: attestations, which the verify pass reads.
AGENTS_PARTITIONS_KIND: Final = ENGINEERING_AGENTS
#: SSM's DeleteParameters takes at most this many names a call.
SSM_DELETE_BATCH: Final = 10
ENGINEERING_AGENTS_ROWS: Final = 'engineering_agents_rows'
ENGINEERING_CREDENTIALS: Final = 'engineering_credentials'
#: (8.00.00, W7d) The stage that lists each of the workspace's own segments of the engineering paths, after its
#: partitions (``own_segments``), and the rows it answers: one per parameter listed there.
SEGMENTS_STAGE: Final = 'segments'
SEGMENT_ROW: Final = 'segment'
AGENTS_NOT_ITS_SCOPE: Final = 'engineering_agents_not_its_scope'
AGENTS_NOT_DEPLOYED: Final = 'engineering_agents_not_deployed'
#: The parameter names a scope's row gives that a ``default`` original's row gives too (the paths carry no workspace
#: segment, so a copy M2 made names its original's): the deployment's, kept, the names counted here, at least that
#: many (a page read again after a hand-over counts its names again).
ENGINEERING_SHARED_CREDENTIALS_KEPT: Final = 'engineering_shared_credentials_kept'
#: How many connection and App rows ``CONNECTIONS#default`` holds (the ``default`` originals of those two kinds; the
#: rest of what M2 leaves, in voc-engineering, voc-eng-workspace and voc-agents, is not counted): not deleted by this
#: delete, set (0 included) at the entry's first page so the job does not read as if every engineering copy were gone.
ENGINEERING_DEFAULT_ORIGINALS_KEPT: Final = 'engineering_default_originals_kept'
#: At most this many pages of each kind of ``default`` row (connections, Apps) are read: past it the job fails rather
#: than delete a parameter one of them might name.
DEFAULT_ORIGINALS_PAGES: Final = 100


def engineering_agents_reachable(ctx: Context) -> bool:
    """Whether the workspace's engineering data is the job's (``engineering_workspace``: every workspace's) and the job was told
    voc-agents' engineering handle (with the engineering agents only). Told the handle but not the parameters' paths,
    it fails rather than leave the credentials behind."""
    if not engineering_workspace(ctx) or ctx.engineering_agents is None:
        return False
    if not (ctx.engineering_parameter_prefix and ctx.engineering_token_prefix):
        raise RuntimeError("the engineering parameters' paths are not configured")
    return True


def own_engineering_agents_partition(ctx: Context, partition: object) -> str:
    """``partition`` when it is one of the scope's own voc-agents partitions (a fixed one, or a connection's
    attestations with a well-formed id); ``OutOfScopeError`` for any other, before anything is sent
    (shared/engineering_agents_partitions.py ``checked_partition``, the export's check too)."""
    return checked_partition(ctx.scope.ws, partition, fixed_engineering_agents_partitions(ctx.scope.ws))


def _agents_page(ctx: Context, partition: str, cursor_start: object, *, limit: int | None = None) -> dict[str, Any]:
    """One strongly consistent keys-only Query page (``limit`` rows, ``PAGE`` as read at the call by default) of one
    of the scope's voc-agents partitions (checked first)."""
    table = ctx.engineering_agents
    if table is None:  # pragma: no cover - engineering_agents_reachable says it is there
        raise RuntimeError('voc-agents is not configured')
    request: dict[str, Any] = {
        'KeyConditionExpression': '#pk = :pk', 'ExpressionAttributeValues': {
            ':pk': own_engineering_agents_partition(ctx, partition)},
        'ConsistentRead': True, 'Limit': PAGE if limit is None else limit, **KEYS_ONLY, **start(cursor_start)}
    return unthrottled(lambda: table.query(**request))


def _ids_of(rows: Iterable[Mapping[str, Any]], prefix: str, pattern: re.Pattern[str]) -> list[str]:
    ids = (str(row.get('sk', '')).removeprefix(prefix) for row in rows if str(row.get('sk', '')).startswith(prefix))
    return sorted({one for one in ids if pattern.fullmatch(one)})


def engineering_parameter_names(ctx: Context, connections: Iterable[str], apps: Iterable[str] = (), *,
                                scope: str | None = None) -> list[str]:
    """The SSM parameters connections' and GitHub Apps' ids name, as the engineering module builds them in ``scope``
    (default: the deleted workspace's; shared/engineering_parameters.py: under its own segment, ``{prefix}ws/{ws}/``,
    unless it is the deployment's own engineering scope, whose names are the deployment's): a connection's
    ``{prefix}{id}`` and its write token's ``{token_prefix}{id}``; an App's ``{prefix}_github-app/{id}/key`` and
    ``…/webhook``. An id of the wrong shape names none."""
    ws = ctx.scope.ws if scope is None else scope
    prefix = scoped_prefix(ctx.engineering_parameter_prefix, ws)
    tokens = scoped_prefix(ctx.engineering_token_prefix, ws)
    return [*(name for one in connections if CONNECTION_ID.fullmatch(one)
              for name in (f'{prefix}{one}', f'{tokens}{one}')),
            *(app_parameter(ctx.engineering_parameter_prefix, one, leaf, ws) for one in apps if APP_ID.fullmatch(one)
              for leaf in ('key', 'webhook'))]


def own_segments(ctx: Context) -> tuple[str, ...]:
    """(8.00.00, W7d) The deleted workspace's own segment of each engineering path (engineering_credentials.py
    ``segment_paths``: ``…/engineering/ws/{ws}``, ``…/engineering-token/ws/{ws}``, ``…/engineering-kiro/ws/{ws}``),
    every parameter under which the sweep deletes; none for the deployment's own engineering scope (its names carry no
    segment: its key and the shared credentials are the deployment's) or in M4's discard (which deletes no
    credential)."""
    if is_discard_of_engineering(ctx):
        return ()
    return segment_paths(ctx.scope.ws, connections_prefix=ctx.engineering_parameter_prefix,
                         tokens_prefix=ctx.engineering_token_prefix, kiro_key=ctx.engineering_kiro_key_parameter)


def _default_originals(ctx: Context) -> list[dict[str, Any]]:
    """The deployment's own connection and App rows (``CONNECTIONS#default``'s ``CONNECTION#`` and ``GITHUB_APP#``
    rows, the ``default`` originals M2 leaves): keys only, strongly consistent, a page at a time, at most
    ``DEFAULT_ORIGINALS_PAGES`` pages of each (past it, a RuntimeError: the job fails rather than delete a parameter one
    of them might name). Read, never deleted."""
    table = ctx.engineering_agents
    if table is None:  # pragma: no cover - engineering_agents_reachable says it is there
        raise RuntimeError('voc-agents is not configured')
    rows: list[dict[str, Any]] = []
    for prefix in (CONNECTION_ROW, APP_ROW):
        following: dict[str, Any] | None = None
        for _page in range(DEFAULT_ORIGINALS_PAGES):
            request: dict[str, Any] = {
                'KeyConditionExpression': '#pk = :pk AND begins_with(#sk, :sk)', 'ExpressionAttributeValues': {
                    ':pk': connections_pk(DEFAULT_ENGINEERING_SCOPE), ':sk': prefix},
                'ConsistentRead': True, 'Limit': PAGE, **KEYS_ONLY, **start(following)}
            page = unthrottled(lambda request=request: table.query(**request))
            rows.extend(items(page))
            following = last_key(page)
            if following is None:
                break
        else:
            raise RuntimeError("the deployment's own connections run past the pages read")
    return rows


def _remember_shared_credentials(ctx: Context) -> int:
    """Read the ``default`` originals' connection and App rows and keep the parameters they name on ``ctx``
    (``shared_credentials``: the deployment's own names, ``default``'s); how many rows."""
    rows = _default_originals(ctx)
    ctx.shared_credentials = frozenset(engineering_parameter_names(
        ctx, _ids_of(rows, CONNECTION_ROW, CONNECTION_ID), _ids_of(rows, APP_ROW, APP_ID),
        scope=DEFAULT_ENGINEERING_SCOPE))
    return len(rows)


def shared_credential_names(ctx: Context) -> frozenset[str]:
    """The parameters the ``default`` originals name: the deployment's, never deleted. Cached on the invocation's
    ``ctx`` (``shared_credentials``) from its first read, so an original saved later in the same invocation is not
    seen; the next invocation (a hand-over) reads them again."""
    if ctx.shared_credentials is None:
        _remember_shared_credentials(ctx)
    return ctx.shared_credentials or frozenset()


def _engineering_agents_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """The engineering scope's own workspace's voc-agents families and credentials; for any other workspace nothing,
    counted (``AGENTS_NOT_ITS_SCOPE``; ``AGENTS_NOT_DEPLOYED`` without the engineering agents), no call sent. The first
    page reads the ``default`` originals' connection and App rows (their parameters kept) and lists the five fixed
    partitions in the inventory; then each listed partition is read and deleted a page at a time, by Query of that
    exact partition, never a Scan (``_agents_partitions_page``). The credentials: a page of ``CONNECTIONS#{ws}``
    deletes the parameters its rows name, but the shared ones, before its rows (``delete_engineering_agents``). The
    attestations partitions its connection rows name: queued in the cursor's ``todo`` by the page that read them, so
    the same pass drains them (the fixed partitions fit one inventory page, already read by then), and noted in the
    inventory too, for the verify pass (``engineering_agents_left``). Last (8.00.00, W7d), every parameter still under
    the workspace's own segments, a listing page at a time (``_segments_page``)."""
    if cursor is None:
        return _agents_first_page(ctx)
    if cursor.get(_STAGE) == SEGMENTS_STAGE:
        return _segments_page(ctx, cursor)
    if cursor.get(_STAGE) != 'partitions':
        raise ValueError('an engineering agents cursor names no stage')
    return _agents_partitions_page(ctx, cursor)


def _agents_first_page(ctx: Context) -> Batch:
    """The entry's start: nothing for another workspace or without the engineering agents (counted), else the
    ``default`` originals' connections and Apps counted as kept (``ENGINEERING_DEFAULT_ORIGINALS_KEPT``, their
    parameters remembered), the fixed partitions listed and the ``partitions`` stage next."""
    if not engineering_workspace(ctx):
        ctx.count(AGENTS_NOT_ITS_SCOPE)
        return Batch([], None)
    if not engineering_agents_reachable(ctx):
        ctx.count(AGENTS_NOT_DEPLOYED)
        return Batch([], None)
    # Set, not added (a run restarted from the entry's first page reads the same originals again), 0 included: the
    # job row says the scope's delete looked, whatever it found.
    ctx.counts[ENGINEERING_DEFAULT_ORIGINALS_KEPT] = _remember_shared_credentials(ctx)
    note(ctx, AGENTS_PARTITIONS_KIND, fixed_engineering_agents_partitions(ctx.scope.ws))
    return Batch([], {_STAGE: 'partitions', 'inv': None, 'todo': [], 'inv_done': False, 'start': None})


def _agents_partitions_page(ctx: Context, cursor: Mapping[str, Any]) -> Batch:
    """One page of the listed partitions: the next inventory page of them, or one Query page of the first. A page of
    ``CONNECTIONS#{ws}`` also queues and lists its connections' attestations partitions (``_attestations_of``). The
    cursor's ``todo`` so grows by one partition for every connection id read (uncapped; it travels in the job row's
    checkpoint: a deployment has tens of connections, far under the row's 400 KB)."""
    todo = list(cursor.get('todo') or [])
    if not todo:
        refill = refilled(ctx, AGENTS_PARTITIONS_KIND, cursor, **{_STAGE: 'partitions'})
        if refill.following is None and own_segments(ctx):
            return Batch([], {_STAGE: SEGMENTS_STAGE, 'path': 0})   # (the partitions done: the segments next)
        return refill
    page = _agents_page(ctx, todo[0], cursor.get('start'))
    rows = items(page)
    queued = [*todo, *(one for one in _attestations_of(ctx, todo[0], rows) if one not in todo)]
    here = {_STAGE: 'partitions', 'inv': cursor.get('inv'), 'inv_done': cursor.get('inv_done')}
    return Batch([{**key(row, TABLE_KEY), _STAGE: 'partitions'} for row in rows],
                 past_page(here, queued, last_key(page)))


def _attestations_of(ctx: Context, partition: str, rows: list[dict[str, Any]]) -> list[str]:
    """The attestations partitions a page of ``CONNECTIONS#{ws}`` names (its ``CONNECTION#`` rows), listed in the
    inventory for the verify pass; none for any other partition."""
    if partition != connections_pk(ctx.scope.ws):
        return []
    attestations = [attestations_pk(ctx.scope.ws, one) for one in _ids_of(rows, CONNECTION_ROW, CONNECTION_ID)]
    note(ctx, AGENTS_PARTITIONS_KIND, attestations)
    return attestations


def _segments_page(ctx: Context, cursor: Mapping[str, Any]) -> Batch:
    """(8.00.00, W7d) One listing page of the workspace's next own segment (engineering_credentials.py
    ``listed_names``): its names as rows, the cursor unchanged (they are deleted, so the next listing answers what is
    left); a segment listed empty moves the cursor to the next one, past the last the entry's end."""
    raw = cursor.get('path')   # (a whole number, a Decimal once the job row carried it across a hand-over)
    if isinstance(raw, bool) or not isinstance(raw, int | Decimal) or raw != int(raw) or raw < 0:
        raise ValueError('an engineering segments cursor names no segment')
    index, segments = int(raw), own_segments(ctx)
    if index >= len(segments):
        return Batch([], None)
    names = unthrottled(lambda: listed_names(ctx.ssm, segments[index]))
    if not names:
        return Batch([], {_STAGE: SEGMENTS_STAGE, 'path': index + 1})
    return Batch([{_STAGE: SEGMENT_ROW, 'name': name} for name in names], dict(cursor))


def engineering_segments_left(ctx: Context) -> int:
    """(W7d) The verify pass: how many parameters a listing still finds under the workspace's own segments (one page
    of each, at most ``engineering_credentials.SEGMENT_PAGE``: enough to tell the sweep did not finish)."""
    return sum(len(unthrottled(lambda one=one: listed_names(ctx.ssm, one))) for one in own_segments(ctx))


def delete_engineering_parameters(ctx: Context, names: list[str]) -> int:
    """The named parameters deleted, ``SSM_DELETE_BATCH`` a call (one already gone is fine); how many SSM deleted.
    Every name must be under one of the two configured paths, or under one of the workspace's own segments
    (``own_segments``: its Kiro key's among them): any other refuses the whole call (``OutOfScopeError``) before
    anything is sent."""
    paths = tuple(path for path in (ctx.engineering_parameter_prefix, ctx.engineering_token_prefix) if path)
    segments = own_segments(ctx)
    if not paths or any(not name.startswith(paths) and not under_segments(name, segments) for name in names):
        raise OutOfScopeError("a parameter outside the engineering parameters' paths")
    deleted = 0
    for first in range(0, len(names), SSM_DELETE_BATCH):
        chunk = names[first:first + SSM_DELETE_BATCH]
        answer = unthrottled(lambda chunk=chunk: ctx.ssm.delete_parameters(Names=chunk))
        deleted += len(answer.get('DeletedParameters') or [])
    return deleted


def delete_engineering_agents(ctx: Context, batch: Batch) -> int:
    """A page of the entry deleted, its rows one DeleteItem each, every row's partition checked to be one of the
    scope's own first (one outside refuses the whole page before anything is sent); a page of ``CONNECTIONS#{ws}``
    deletes the parameters its connection and App rows name first (``_credentials_of``), so no row goes before the
    credentials it names; but never one a ``default`` original also names (``shared_credential_names``: the
    deployment's, kept and counted, ``ENGINEERING_SHARED_CREDENTIALS_KEPT``), and in M4's discard none at all (every
    one counted kept: ``is_discard_of_engineering``). A page of the segments' stage (W7d) deletes the parameters it
    listed, each checked to be under one of the workspace's own segments first."""
    if not batch.rows:
        return 0
    if {row.get(_STAGE) for row in batch.rows} == {SEGMENT_ROW}:
        listed = [str(row.get('name') or '') for row in batch.rows]
        if not all(under_segments(name, own_segments(ctx)) for name in listed):
            raise OutOfScopeError("a parameter outside the workspace's engineering segments")
        ctx.count(ENGINEERING_CREDENTIALS, delete_engineering_parameters(ctx, listed))
        return 0
    if {row.get(_STAGE) for row in batch.rows} != {'partitions'}:
        raise ValueError('an engineering agents page names no stage')
    keys = [{'pk': own_engineering_agents_partition(ctx, row.get('pk')), 'sk': row['sk']} for row in batch.rows]
    table = ctx.engineering_agents
    if table is None:  # pragma: no cover - the pages read it
        raise RuntimeError('voc-agents is not configured')
    named = _credentials_of(ctx, keys)
    if named:
        # M4's discard keeps every one: default's copies name the deployment's own credentials (M2 copied the rows,
        # never a parameter), and the discard's role holds no SSM grant (lib/utils/discard-workspace.ts).
        shared = frozenset(named) if is_discard_of_engineering(ctx) else shared_credential_names(ctx)
        names = [name for name in named if name not in shared]
        ctx.count(ENGINEERING_SHARED_CREDENTIALS_KEPT, len(named) - len(names))
        if names:
            ctx.count(ENGINEERING_CREDENTIALS, delete_engineering_parameters(ctx, names))
    for one in keys:
        unthrottled(lambda one=one: table.delete_item(Key=one))
    ctx.count(ENGINEERING_AGENTS_ROWS, len(keys))
    return len(keys)


def _credentials_of(ctx: Context, keys: list[dict[str, Any]]) -> list[str]:
    """The parameters the ``CONNECTIONS#{ws}`` rows among ``keys`` name (``engineering_parameter_names``)."""
    own = [one for one in keys if one['pk'] == connections_pk(ctx.scope.ws)]
    return engineering_parameter_names(ctx, _ids_of(own, CONNECTION_ROW, CONNECTION_ID), _ids_of(own, APP_ROW, APP_ID))


def engineering_agents_partition_left(ctx: Context, partition: str) -> bool:
    """Whether one of the scope's voc-agents partitions still holds a row (one keys-only Query of one row)."""
    return bool(items(_agents_page(ctx, partition, None, limit=1)))


# ── projects ───────────────────────────────────────────────────────────────────────────────────────────────────

#: Which table a project page's row came from (its ``ProjectPartition.table_env``), kept beside its key.
_TABLE: Final = 'table'
#: The projects cursor's mark of its last stage: the workspace's company persona library (``_library_page``).
_LIBRARY: Final = 'library'
#: The projects cursor's per-project comments child (``_comment_page``): where it is, and whether it is done.
_COMMENTS: Final = 'comments'
_COMMENTS_DONE: Final = 'comments_done'
#: The project a row of its own partition was read for (the registry's id, never one read from a row), kept beside
#: its key, so the session rows its pointers name go before them (``_release_sessions``).
_PROJECT: Final = 'project'


#: The projects entry's kind in the inventory: each registered project id it met (8.00.00, G109).
PROJECTS_KIND: Final = 'projects'


def _project_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """The workspace's projects, from its registry ``WS#{ws}#PROJECT_IDS`` (shared/project_tables.py
    ``iter_registered_project_ids``: every id the workspace ever claimed, its project deleted or not), a page of ids
    at a time (``{todo, part, start}``). For each id, in order: its comments child (``_comment_page``: every series
    the project's partition lists, each series' comment partition in full); every partition ``project_partitions``
    names in the workspace (its own rows, the series list among them, and its document versions in voc-projects, its
    jobs in voc-jobs, its lists in voc-participants), a page at a time, each row deleted by its table's key (a page of
    its own partition first deletes the voice session rows its pointers name, ``_release_sessions``); then its
    claim released (``_release_claim``); then its registry row, LAST, so a sweep stopped anywhere (between the release
    and the registry row too) still finds the id in the registry and goes on from there. Only ids the registry lists
    are attempted: an id is never taken from a row or a key. A registry row whose id is not shaped like a project id
    (``LONG_OPAQUE_ID_RE``, the claim's own rule) names no claim and no partition the code writes: it is counted
    (``project_ids_malformed``) and its row deleted, nothing else touched, so it cannot stop every resume."""
    here = cursor or {'todo': [], 'part': 0, 'start': None}
    todo = [str(project_id) for project_id in here.get('todo') or []]
    library = bool(here.get(_LIBRARY))
    if not todo:
        if library:
            return Batch([], None)
        # No cursor into the registry: an id's row is deleted when it is done, so each page reads what is left.
        ids = list(islice(iter_registered_project_ids(ctx.project_claims, workspace=ctx.scope), PAGE))
        if ids:
            # (8.00.00, G109) Each id listed, so the verify pass checks its partitions are empty after the registry
            # row is gone (an id not shaped like one names no partition: never listed).
            note(ctx, PROJECTS_KIND, (project_id for project_id in ids if LONG_OPAQUE_ID_RE.fullmatch(project_id)))
            return Batch([], {'todo': ids, 'part': 0, 'start': None})
        # The registry done: the workspace's company persona library last, a fixed container no registry lists.
        return Batch([], {'todo': [COMPANY_PERSONAS_CONTAINER], 'part': 0, 'start': None, _LIBRARY: True})
    project_id, index = todo[0], int(here.get('part') or 0)
    if library:
        return _library_page(ctx, here, index)
    if not LONG_OPAQUE_ID_RE.fullmatch(project_id):
        # The workspace only in the log, never the id (a malformed value could be anything a writer put there).
        logger.warning('Workspace delete skipped a registry row not shaped like a project id',
                       extra={'workspace_id': ctx.scope.ws})
        _remove(ctx.projects, [project_registry_key(project_id, workspace=ctx.scope)])
        ctx.count('project_ids_malformed')
        return Batch([], {'todo': todo[1:], 'part': 0, 'start': None})
    if not here.get(_COMMENTS_DONE):
        return _comment_page(ctx, here, project_id)
    partitions = project_partitions(project_id, workspace=ctx.scope)
    if index < len(partitions):
        return _partition_page(ctx, here, partitions[index], index, pointers_of=project_id)
    _release_claim(ctx, project_id)
    _remove(ctx.projects, [project_registry_key(project_id, workspace=ctx.scope)])
    ctx.count('project_ids')
    return Batch([], {'todo': todo[1:], 'part': 0, 'start': None})


def _comment_page(ctx: Context, here: Mapping[str, Any], project_id: str) -> Batch:
    """One step of a project's comments child (``list_stage``'s cursor under ``comments``): the project's own
    partition is an owner list of its commented series (``COMMENT_SERIES#{series}`` rows, keys alone, shared/
    project_keys.py ``comment_series_key``), each naming its comment partition in the workspace (``comments_pk``: its
    threads and its review link's pointer), read a page at a time, each row deleted by its key. The list rows
    themselves go with the project's partition, after every series, so a stop anywhere resumes from the list. A
    listed series not shaped like a series id names no partition the code writes: counted
    (``comment_series_malformed``), nothing reached."""
    def named(rows: list[dict[str, Any]]) -> list[str]:
        listed = [str(row['sk']).removeprefix(COMMENT_SERIES_PREFIX) for row in rows]
        series = [each for each in listed if SERIES_ID_RE.fullmatch(each)]
        ctx.count('comment_series_malformed', len(listed) - len(series))
        ctx.count('comment_series', len(series))
        return [comments_pk(project_id, each, workspace=ctx.scope) for each in series]

    series_list = {**KEYS_ONLY, 'sort_condition': 'begins_with(#sk, :series)',
                   'ExpressionAttributeValues': {':series': COMMENT_SERIES_PREFIX}}
    rows, following = list_stage(ctx.projects, project_pk(project_id, workspace=ctx.scope),
                                 here.get(_COMMENTS) or LIST_START, named, list_query=series_list, row_query=KEYS_ONLY)
    if following is None:
        return Batch([], {**here, _COMMENTS: None, _COMMENTS_DONE: True})
    return Batch([{**key(row, TABLE_KEY), _TABLE: PROJECTS_TABLE_ENV} for row in rows], {**here, _COMMENTS: following})


def _partition_page(ctx: Context, here: Mapping[str, Any], part: ProjectPartition, index: int, *,
                    pointers_of: str | None) -> Batch:
    """One page of a project partition's rows, each with the table it is in; the cursor after it. A page of the own
    partition of the project ``pointers_of`` (the registry's id; None for the persona library, which holds no voice
    pointer), ``project_pk`` in voc-projects where its voice pointers are (shared/voice_sessions.py ``pointer_key``),
    carries that id on each row, for the session rows its pointers name (``_release_sessions``)."""
    page = _page(ctx.project_table(part.table_env), 'pk', part.partition, here.get('start'), Limit=PAGE,
                 ConsistentRead=True, **KEYS_ONLY)
    following = last_key(page)
    of: dict[str, str] = {}
    if (pointers_of is not None and part.table_env == PROJECTS_TABLE_ENV
            and part.partition == project_pk(pointers_of, workspace=ctx.scope)):
        of = {_PROJECT: pointers_of}
    rows = [{**key(row, TABLE_KEY), _TABLE: part.table_env, **of} for row in items(page)]
    return Batch(rows, {**here, 'start': following} if following else {**here, 'part': index + 1, 'start': None})


def _library_page(ctx: Context, here: Mapping[str, Any], index: int) -> Batch:
    """The workspace's company persona library (shared/company_personas.py ``COMPANY_PERSONAS_CONTAINER``: its META
    and its personas, written by a promote or a library job in the workspace, 7.31.00): every partition
    ``project_partitions`` names for it, page by page, like a project's; it has no id claim and no registry row."""
    partitions = project_partitions(COMPANY_PERSONAS_CONTAINER, workspace=ctx.scope)
    if index < len(partitions):
        return _partition_page(ctx, here, partitions[index], index, pointers_of=None)
    return Batch([], {'todo': [], 'part': 0, 'start': None, _LIBRARY: True})


def _release_claim(ctx: Context, project_id: str) -> None:
    """The id's claim, ``PROJECT_ID#{id}``, deleted only while it names this workspace (shared/ws_repo.py
    ``release_project_claim``'s condition: IAM reaches every claim, so this condition is what keeps the delete to
    the workspace's own). One naming another workspace is kept and counted; none (released before a stop, or never
    written) is done."""
    if unthrottled(lambda: release_project_claim(ctx.project_claims, project_id, workspace=ctx.scope)):
        ctx.count('project_claims_released')
        return
    holder = project_claim(ctx.project_claims, project_id)
    if holder is not None and holder.ws != ctx.scope.ws:
        ctx.count('project_claims_of_another_workspace')


def _release_sessions(ctx: Context, rows: list[dict[str, Any]]) -> None:
    """Each voice session row the pointers among ``rows`` name (``VOICE#{session}`` / ``SESSION``, shared/
    voice_sessions.py ``session_keys_of_pointers``; a pointer is a row of its project's own partition, ``_PROJECT``),
    deleted only while it names this workspace and that project (``release_workspace_session``'s condition: the row's
    key names no workspace, so IAM reaches every session row, the deployment's included, and this condition is what
    keeps the delete to the workspace's own; the project is the registry's id, never one read from a row). One not
    deleted is counted (``voice_sessions_not_released``), never read: the deployment's, another workspace's or another
    project's, and also one this job released before a stop, its page read again on the resume (gone already), so the
    count is no sign of tampering on its own. Only its pointers find a session row, so the rows go before them
    (``_delete_project_rows``). Every ``TIME_CHECK_EVERY`` deletes it looks at the invocation's time and raises
    ``OutOfTime`` within the hand-over reserve, as the tombstone puts do: the page's cursor has not moved, so the next
    invocation reads the page again and the rows already gone are refused by their condition."""
    done = 0
    for project_id in sorted({str(row[_PROJECT]) for row in rows if _PROJECT in row}):
        pointers = [row for row in rows if row.get(_PROJECT) == project_id]
        for session in session_keys_of_pointers(pointers):
            if done and done % TIME_CHECK_EVERY == 0 and not ctx.time_left():
                raise OutOfTime
            done += 1
            if unthrottled(lambda session=session, project_id=project_id: release_workspace_session(
                    ctx.project_claims, session, project_id, workspace=ctx.scope)):
                ctx.count('voice_sessions_released')
            else:
                ctx.count('voice_sessions_not_released')


def _delete_project_rows(ctx: Context, batch: Batch) -> int:
    """A page's rows, each by its table's key, in the table its partition is in; first the voice session rows its
    pointers name (``_release_sessions``), so a delete stopped between the two finds the pointers again, and through
    them the rows still left."""
    _release_sessions(ctx, batch.rows)
    deleted = 0
    for table_env in sorted({str(row[_TABLE]) for row in batch.rows}):
        rows = [row for row in batch.rows if row[_TABLE] == table_env]
        deleted += _remove(ctx.project_table(table_env), _keys(rows))
    return deleted


# ── review links ───────────────────────────────────────────────────────────────────────────────────────────────

def _review_link_pages(ctx: Context, _cursor: dict[str, Any] | None) -> Batch:
    """A page of the workspace's review link registry, ``WS#{ws}#DOCSHARE_IDS`` (keys alone; shared/project_keys.py
    ``review_link_registry_pk``). No cursor into it: each id's row is deleted when its link is done, so each page
    reads what is left, and a sweep stopped anywhere resumes from the registry."""
    rows = items(_page(ctx.projects, 'pk', review_link_registry_pk(workspace=ctx.scope), None, Limit=PAGE, ConsistentRead=True,
                       **KEYS_ONLY))
    return Batch(rows, {} if rows else None)


def _delete_review_links(ctx: Context, batch: Batch) -> int:
    """For each registered link id, in order: its deployment-wide routing row released (``_release_route``), then the
    link's own row in the workspace (``WS#{ws}#DOCSHARE#{id}``), then its registry row, LAST. Only ids the registry
    lists are attempted, by their stored id (the id's hash since 8.00.00, a link made before by its id: both shapes are
    released and deleted). A registry row whose id is not shaped like a link id names no routing row the code writes: it
    is counted (``share_ids_malformed``) and its row deleted, nothing else touched. The link's pointer in its series'
    comment partition went with the projects entry's comments child."""
    deleted = 0
    for row in batch.rows:
        share_id = str(row['sk'])
        if is_stored_share_id(share_id):   # either shape (8.00.00, G78): the id's hash, or a link made before
            _release_route(ctx, share_id)
            deleted += _remove(ctx.projects, [review_link_key(share_id, workspace=ctx.scope)])
            ctx.count('share_ids')
        else:
            # The workspace only in the log, never the id (a malformed value could be anything a writer put there).
            logger.warning('Workspace delete skipped a registry row not shaped like a review link id',
                           extra={'workspace_id': ctx.scope.ws})
            ctx.count('share_ids_malformed')
        deleted += _remove(ctx.projects, [review_link_registry_key(share_id, workspace=ctx.scope)])
    return deleted


def _release_route(ctx: Context, share_id: str) -> None:
    """The link's routing row, ``DOCSHARE#{id}``, deleted only while it names this workspace (shared/ws_repo.py
    ``release_share_route``'s condition: IAM reaches every ``DOCSHARE#`` row, the deployment's own links included, so
    this condition is what keeps the delete to the workspace's routes). One not released (none left after a stop, the
    deployment's link, or another workspace's route) is kept, counted, and never read."""
    if unthrottled(lambda: release_share_route(ctx.project_claims, share_id, workspace=ctx.scope)):
        ctx.count('share_routes_released')
    else:
        ctx.count('share_routes_not_released')


# ── participant tokens ─────────────────────────────────────────────────────────────────────────────────────────

def _token_pages(ctx: Context, _cursor: dict[str, Any] | None) -> Batch:
    """A page of the workspace's index rows naming a token (``WS#{ws}#PARTICIPANTS`` / ``TOKEN#{sha}``, keys alone;
    shared/participants_keys.py ``token_index_key``). No cursor into it: each row is deleted once its token is
    released, so each page reads what is left, and a sweep stopped anywhere resumes from the index."""
    rows = items(_page(ctx.participants, 'pk', participants_index_pk(workspace=ctx.scope), None, Limit=PAGE,
                       ConsistentRead=True, sort_condition='begins_with(#sk, :token)',
                       ExpressionAttributeValues={':token': TOKEN_INDEX_PREFIX}, **KEYS_ONLY))
    return Batch(rows, {} if rows else None)


def _release_one(ctx: Context, token_hash: str, kind: str) -> bool:
    """One kind of one listed token released (``release_token``'s condition), retried while throttled."""
    return unthrottled(lambda: release_token(ctx.participant_tokens, token_hash, kind, workspace=ctx.scope))


def _release_tokens(ctx: Context, batch: Batch) -> int:
    """For each listed token: its ``RESPONSE`` and ``UNSUB`` rows (``TOKEN#{sha}``, deployment-wide by design) each
    released only while it names this workspace (``release_token``'s condition: IAM reaches every ``TOKEN#`` row, the
    deployment's own included, so this condition is what keeps the delete to the workspace's tokens), then its index
    row. Counted once a token: released when either kind's row named the workspace (a hash is one token, of one
    kind: the other kind has no row), else ``participant_tokens_not_released`` (no row naming it: gone already, the
    deployment's or another workspace's). A row not shaped like a token's is counted
    (``participant_token_rows_malformed``) and deleted, nothing else touched. Runs before the participants entry,
    which drops the index."""
    for row in batch.rows:
        token_hash = indexed_token(row)
        if token_hash is None:
            logger.warning('Workspace delete skipped an index row not shaped like a token',
                           extra={'workspace_id': ctx.scope.ws})
            ctx.count('participant_token_rows_malformed')
            continue
        released = [_release_one(ctx, token_hash, kind) for kind in (RESPONSE_SK, UNSUBSCRIBE_SK)]   # both tried
        ctx.count('participant_tokens_released' if any(released) else 'participant_tokens_not_released')
    # The page's index rows in one batch, once every token they name was released (a stop before it reads them again).
    return _remove(ctx.participants, _keys(batch.rows))


# ── MCP credentials ────────────────────────────────────────────────────────────────────────────────────────────

def _mcp_token_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """(8.00.00, G111) A page of the ``MCPGTOKEN`` partition's credential rows naming the workspace (mcp_tokens.py
    ``token_page``: their keys, id, creator and workspace alone), from the cursor's ``start``: a page released keeps
    the next page's start (a key's position holds once its row is gone), so the other rows of the partition are read
    once a pass. Not told the table: counted, nothing read."""
    if ctx.mcp_tokens is None:
        ctx.count('mcp_tokens_not_told')
        return Batch([], None)
    rows, following = unthrottled(lambda: token_page(ctx.mcp_tokens, ctx.scope.ws, (cursor or {}).get('start'), PAGE))
    return Batch(rows, {'start': following} if following else None)


def _release_mcp_tokens(ctx: Context, batch: Batch) -> int:
    """Each of the page's credentials: its creator pointer, then its row, only while the row names this workspace
    (mcp_tokens.py ``release_tokens``)."""
    if not batch.rows or ctx.mcp_tokens is None:
        return 0
    return release_tokens(ctx.mcp_tokens, ctx.scope.ws, batch.rows, ctx.count, unthrottled)


def mcp_tokens_left(ctx: Context, start: object) -> tuple[int, Any]:
    """The verify pass's step: one page of the credentials still naming the workspace, and the next page's start
    (None: done); nothing without the table."""
    if ctx.mcp_tokens is None:
        return 0, None
    rows, following = unthrottled(lambda: token_page(ctx.mcp_tokens, ctx.scope.ws, start, PAGE))
    return len(rows), following


# ── control rows ───────────────────────────────────────────────────────────────────────────────────────────────

def _partition_rows(ctx: Context, cursor_start: object) -> dict[str, Any] | None:
    """One page of ``WS#{ws}`` but ``META`` (its own stage, last: the job's checks read it until then): each row
    deleted, a ``MEMBER#`` row with its member's ``USER#`` row first; the next page's start, or None."""
    rows = ctx.control
    page = control_query(ctx.scope, ctx.workspaces, 'meta', Limit=PAGE, ConsistentRead=True, **start(cursor_start))
    for row in items(page):
        sort_key = str(row['sk'])
        if sort_key == LOOKUP_SORT_KEY:
            continue
        if sort_key == DROPS_SORT_KEY:
            # The processor's drop counter: read for the completed audit row, then deleted like every other row
            # (a page read again after a hand-over finds it gone, and keeps the count already read).
            ctx.counts[DROPPED_MESSAGES] = max(ctx.counts.get(DROPPED_MESSAGES, 0), int(row.get(DROPPED_FIELD) or 0))
        if sort_key.startswith(MEMBER_PREFIX):
            rows.delete_user_row(sort_key.removeprefix(MEMBER_PREFIX))
        rows.delete_partition_row(sort_key)
        ctx.count('control_rows')
    return last_key(page)


def _form_lookups(ctx: Context) -> None:
    rows = ctx.control
    for form_id in inventory(ctx, 'form'):
        _control_change(ctx, lambda form=form_id: rows.delete_form_lookup(form))


def _plugin_rows(ctx: Context) -> None:
    plugins = _plugins(ctx)
    for plugin in plugins:
        ctx.control.delete_plugin_row(plugin)
    ctx.count('control_rows', len(plugins))


def _meta(ctx: Context) -> None:
    ctx.control.delete_meta()
    ctx.count('control_rows')


#: The keyed stages after the partition's rows, in order (each one step).
_CONTROL_STAGES: Final[tuple[Callable[[Context], None], ...]] = (
    _form_lookups,
    _plugin_rows,
    lambda ctx: _control_change(ctx, lambda: ctx.control.delete_listing_row(str(ctx.job.get('listing_sk') or ''))),
    _meta,
    lambda ctx: _control_change(ctx, lambda: _end_slug(ctx)),
)


def _end_slug(ctx: Context) -> None:
    """The slug guard, last: a discard of the migration's ``default`` releases it, so a later M2 can make a new
    ``default`` (the owner's decision, 2026-12-09); every other delete marks it and keeps it, never reused."""
    slug = str(ctx.job.get('slug') or '')
    if is_discard(ctx.job) and slug == DEFAULT_WORKSPACE_SLUG:
        ctx.control.release_slug(slug)
    else:
        ctx.control.mark_slug_deleted(slug, ctx.now().isoformat())


def _control_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """One stage a step: the rows of ``WS#{ws}`` but ``META`` a page at a time (stage 0); every listed form's lookup
    row; every plugin's ``PLUGIN#`` row; the listing row; ``META`` (only while it reads ``deleting``); the slug guard,
    marked and kept (a discard's ``default`` released: ``_end_slug``). The audit trail ``AUDIT#WS#{ws}`` stays."""
    here = cursor or {'stage': 0, 'start': None}
    index = int(here['stage'])
    if index == 0:
        following = _partition_rows(ctx, here.get('start'))
        return Batch([], {'stage': 0, 'start': following} if following else {'stage': 1, 'start': None})
    if index > len(_CONTROL_STAGES):
        return Batch([], None)
    _CONTROL_STAGES[index - 1](ctx)
    return Batch([], {'stage': index + 1, 'start': None})


def _control_change(ctx: Context, change: Callable[[], None]) -> None:
    """One keyed control row: a row of another workspace at that key is left and counted, never changed."""
    try:
        change()
    except OutOfScopeError:
        ctx.count('control_rows_of_another_workspace')
        return
    ctx.count('control_rows')


# ── The registry ───────────────────────────────────────────────────────────────────────────────────────────────

def _agents_on_pages(ctx: Context, _cursor: dict[str, Any] | None) -> Batch:
    """(W6) The heartbeat's registry row of the workspace, released in one keyed call (``agents_on.release``: only
    while it names this workspace). None there, or one naming another, is counted, never read."""
    if ctx.agents_on is None:
        ctx.count('agents_on_not_told')
    elif unthrottled(lambda: agents_on.release(ctx.agents_on, ctx.scope.ws)):
        ctx.count('agents_on_released')
    else:
        ctx.count('agents_on_none')
    return Batch([], None)


def _done_in_pages(_ctx: Context, _batch: Batch) -> int:
    """The control rows' step: each stage deletes its rows itself (one keyed call each), so there is no page left."""
    return 0


# ── The plans (W6, 7.617.00) ───────────────────────────────────────────────────────────────────────────────────────

#: Where a plans page's row is deleted: the plan's own row (voc-agents itself) or its registry row (the view).
_PLAN_PART: Final = '_plan_part'
#: The inventory kind of the plans checked as the workspace's (the rows stage and the verify pass read each one's).
PLANS_KIND: Final = 'plan'
_STAGE_KEY: Final = 'stage'


def _registry_plans(ctx: Context, start_key: object) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """A page of the registry's plan rows (``PLAN#{id}``, strongly consistent, keys only) and where the next starts."""
    page = _page(ctx.agents, 'pk', agent_registry_pk(ctx.scope), start_key, Limit=PAGE, ConsistentRead=True,
                 sort_condition='begins_with(#sk, :plan)',
                 ExpressionAttributeValues={':plan': plans_store.REGISTRY_SK_PREFIX}, **KEYS_ONLY)
    return items(page), last_key(page)


def _plan_partition_query(partition: str) -> dict[str, Any]:
    """A strongly consistent, keys-only Query of one plan's partition (``WS#{ws}#PLAN#{id}`` or ``PLAN#{id}``)."""
    return {'KeyConditionExpression': '#pk = :pk', 'ExpressionAttributeValues': {':pk': partition},
            'ConsistentRead': True, **KEYS_ONLY}


def _is_plan_partition(scope: WorkspaceScope, partition: str) -> bool:
    """Whether ``partition`` is a plan's own: this workspace's layer's ``WS#{ws}#PLAN#{id}`` (8.00.00, review cdk-08 #2),
    or ``PLAN#{id}`` (the deployment's and a workspace's approved before; the list stage took it only once its META
    named this workspace)."""
    plan_id = (partition.removeprefix(f'{scope.prefix}{plans_store.PLAN_PK_PREFIX}')
               if scope.owns(partition) else partition.removeprefix(plans_store.PLAN_PK_PREFIX))
    return plan_id != partition and is_plan_id(plan_id)


def _plan_partition(scope: WorkspaceScope, noted: str) -> str:
    """The partition of a plan the inventory lists: its key, as the list stage noted it since 8.00.00, or a plan id
    noted by a delete that began before (``PLAN#{id}``, where every plan was then). OutOfScopeError otherwise."""
    partition = plans_store.plan_key(noted)['pk'] if is_plan_id(noted) else noted
    if not _is_plan_partition(scope, partition):
        raise OutOfScopeError('a listed plan outside the plans')
    return partition


def _check_plans(ctx: Context, table: Any, rows: list[dict[str, Any]]) -> None:
    """The list stage's work on a registry page: each plan read by ``plans_store.workspace_plan`` (the one check the
    export makes too: both of its locations) and, only when its META names this workspace, cancelled if active (the
    store's transition, its slot given back in the same transaction) and its partition listed in the inventory; any
    other is counted, never read again."""
    ours = []
    for row in rows:
        plan_id = str(row['sk']).removeprefix(plans_store.REGISTRY_SK_PREFIX)
        meta = unthrottled(lambda plan_id=plan_id: plans_store.workspace_plan(table, ctx.scope.ws, plan_id))
        if meta is None:
            ctx.count('plans_not_this_workspaces')
            continue
        plan = plans_store.at_of(meta)
        ours.append(plan.pk)
        active = meta.get('status') in plans_store.ACTIVE_PLAN_STATUSES
        if active and unthrottled(lambda plan=plan: plans_store.cancel_plan(table, plan, now=ctx.now())):
            ctx.count('plans_cancelled')
    note(ctx, PLANS_KIND, ours)


def _plan_rows_page(ctx: Context, table: Any, here: Mapping[str, Any]) -> Batch:
    """The rows stage: one keys-only page of the next listed plan's partition, its ``META`` held back to the plan's
    last page (the journal's counter is conditioned on it, so no event row is written after it)."""
    todo = list(here.get('todo') or [])
    if not todo:
        if here.get('inv_done'):
            return Batch([], {_STAGE_KEY: 'drop'})
        listed, following = inventory_page(ctx, PLANS_KIND, here.get('inv'))
        return Batch([], {**here, 'inv': following, 'inv_done': following is None, 'todo': listed, 'start': None})
    partition = _plan_partition(ctx.scope, todo[0])
    page = unthrottled(lambda: table.query(**_plan_partition_query(partition), Limit=PAGE,
                                           **start(here.get('start'))))
    rows = [{**key(row, TABLE_KEY), _PLAN_PART: 'plan'} for row in items(page) if row.get('sk') != META_SK]
    following = last_key(page)
    if following:
        return Batch(rows, {**here, 'start': following})
    return Batch([*rows, {'pk': partition, 'sk': META_SK, _PLAN_PART: 'plan'}],
                 {**here, 'todo': todo[1:], 'start': None})


def _plans_pages(ctx: Context, cursor: dict[str, Any] | None) -> Batch:
    """(W6) The plans the workspace's agents registry lists (``WS#{ws}#AGENT_REGISTRY`` / ``PLAN#{id}``, put with the
    plan, shared/plans_store.py ``registry_row``), before the ``agents`` entry drops the registry. A plan's rows are
    outside the workspace's keys, so stage ``list`` reads each listed plan's ``META`` first and takes it only while it
    names this workspace (``_check_plans``): a row naming another workspace's plan, or one naming none, leaves that plan
    whole and unread. Stage ``rows`` deletes each taken plan's ``STEP#`` and ``EVT#`` rows, then its ``META``
    (``_plan_rows_page``); a conductor's step written after the cancel is refused by its status condition. Stage
    ``drop`` deletes the registry's plan rows, LAST, so a stop anywhere resumes from them. The taken plans stay listed
    in the inventory, so a second round after the verify pass reaches a row written late."""
    table = ctx.plans
    if table is None:
        ctx.count('plans_not_told')
        return Batch([], None)
    here = cursor or {_STAGE_KEY: 'list', 'reg': None}
    stage = here.get(_STAGE_KEY)
    if stage == 'list':
        if here.get('reg') is None and not unthrottled(lambda: plans_store.backfill_done(table)):
            # (8.00.00, G113) Plans approved before 7.617.00 may be in no registry until voc-retention's backfill has
            # written its mark: refused by name, resumable once it has (never a plan kept unseen).
            raise plans_store.PlansBackfillPending('the plans backfill has not run yet')
        rows, following = _registry_plans(ctx, here.get('reg'))
        _check_plans(ctx, table, rows)
        return Batch([], {_STAGE_KEY: 'list', 'reg': following} if following else {
            _STAGE_KEY: 'rows', 'inv': None, 'inv_done': False, 'todo': [], 'start': None})
    if stage == 'rows':
        return _plan_rows_page(ctx, table, here)
    if stage == 'drop':
        rows, _following = _registry_plans(ctx, None)
        return Batch([{**key(row, TABLE_KEY), _PLAN_PART: 'registry'} for row in rows],
                     {_STAGE_KEY: 'drop'} if rows else None)
    raise ValueError('a plans cursor names no stage')


def _delete_plans(ctx: Context, batch: Batch) -> int:
    """A plans page deleted in its order: a plan's own rows (each a ``PLAN#`` key of a plan the list stage took as
    this workspace's), or the registry's plan rows through the workspace's view."""
    table = ctx.plans
    for row in batch.rows:
        one = key(row, TABLE_KEY)
        if row.get(_PLAN_PART) == 'registry':
            _remove(ctx.agents, [one])
        elif table is not None and _is_plan_partition(ctx.scope, str(one['pk'])):
            unthrottled(lambda one=one: table.delete_item(Key=one))
        else:
            raise OutOfScopeError('a plans page row outside the plans')
    ctx.count('plans_rows', len(batch.rows))
    return len(batch.rows)


def plans_left(ctx: Context, start_key: object) -> tuple[int, Any]:
    """The verify pass: the taken plans whose partition still holds a row, one inventory page a step."""
    table = ctx.plans
    if table is None:
        return 0, None
    listed, following = inventory_page(ctx, PLANS_KIND, start_key)
    left = sum(bool(items(unthrottled(lambda one=one: table.query(
        **_plan_partition_query(_plan_partition(ctx.scope, one)), Limit=1)))) for one in listed)
    return left, following


# The kinds of settings a workspace keeps (``WORKSPACE_SETTINGS_KINDS``, shared/workspace_settings.py since 7.614.00,
# where its export reads the same list): the design system's ``config`` and ``REF#`` rows share one partition, so the
# partition sweep takes both.


def _settings(ctx: Context) -> Iterator[str]:
    """The workspace's settings partitions (``WORKSPACE_SETTINGS_KINDS``). Swept after every reader of them: the
    counters sweep lists the closed families' partitions from the categories and dimensions into the inventory once;
    a later round of it (a resume, or the verify pass sending the job back) re-derives only the defaults, and walks
    the inventory, which still lists round 1's partitions. With them, the workspace's cost rows (``WS#{ws}#COST``,
    shared/platform_costs.py: the daily rollup writes none for a workspace that is not active) and its leadership
    view's rollup items (``WS#{ws}#ADOPTION#ROLLUP``, shared/adoption.py, 7.70.00: the same)."""
    yield from (settings_key(ctx.scope.ws, kind)['pk'] for kind in WORKSPACE_SETTINGS_KINDS)
    # (E1) the inbox's daily counters, beside its settings row
    yield inbox.workspace_stats_key(ctx.scope.ws, '')['pk']
    yield cost_partition(ctx.scope)
    yield rollup_partition(ctx.scope)
    # (8.00.00, G134) the daily aggregates reconciliation's result rows (shared/aggregates_check.py): counts only.
    yield check_partition(ctx.scope)
    # (8.00.00, 3h-S10) its members' morning briefs, org layers, subscriber index and brief preferences: one
    # partition (shared/briefing_store.py ``brief_partition``), personal rows of the workspace's members (D5).
    yield brief_partition(ctx.scope)
    # (8.00.00, W7b) and their citation index, one partition (shared/briefing_citations.py): keys and review ids only.
    yield brief_citations_partition(ctx.scope)
    # (8.00.00, W7b item 6) and its conversations' and memories' citation index, one partition each
    # (shared/review_citations.py): keys, review ids and the erasure marks' hashed runs only.
    yield from (family.partition(ctx.scope) for family in REVIEW_CITATION_FAMILIES)
    # (8.00.00, G258) its members' agent decision email opt-ins and their send guards, one partition
    # (shared/agent_decision_mail.py): a sub, a username, a language and the app's address each, personal (D5).
    yield decision_mail_partition(workspace=ctx.scope)
    # (8.00.00) the review-date backfill's mark of the workspace (shared/review_date_index.py): one row, no content.
    yield review_index_mark_key(ctx.scope)['pk']
    # (8.00.00, G22/G23) and the feedback re-key's mark of the workspace (shared/feedback_rekey.py): one row, no content.
    yield rekey_mark_key(ctx.scope)['pk']


#: A board's listing row carries its slug, whose guard partition the sweep deletes with it (no other attribute read).
_BOARD_LISTING: Final = {'Select': 'SPECIFIC_ATTRIBUTES', 'ProjectionExpression': '#pk, #slug',
                         'ExpressionAttributeNames': {'#pk': 'pk', '#slug': 'slug'}}


def _board_partitions(ctx: Context) -> list[str]:
    """The workspace's feedback board partitions (shared/feature_boards_store.py, feature_requests_store.py): each board
    its listing names (``WS#{ws}#BOARDS``, gsi1) and its slug's guard, the seed marker, and each request the requests'
    listing names (``WS#{ws}#FRS``: META with its +1s and kept enrichments, one partition), read for their keys and a
    board's slug alone. A request's META is written in one transaction with its listing entry and deleted last of its
    rows, so a request partition is listed while any row of it is left. The rate counters expire in two days
    (``rate_key``, ``ttl``)."""
    table, index = ctx.feature_requests, FEATURE_REQUESTS_LISTING_INDEX
    boards = list(table.iter_query('gsi1pk', boards_partition(workspace=ctx.scope), IndexName=index,
                                   **_BOARD_LISTING))
    requests = table.iter_query('gsi1pk', requests_partition(workspace=ctx.scope), IndexName=index, **KEYS_ONLY)
    slugs = [slug_key(str(row['slug']), workspace=ctx.scope)['pk'] for row in boards if is_slug(row.get('slug'))]
    return sorted({*(str(row['pk']) for row in boards), *slugs, seeded_marker_key(workspace=ctx.scope)['pk'],
                   *(str(row['pk']) for row in requests)})


def _radar_partitions(ctx: Context) -> list[str]:
    """The workspace's Radar partitions: the fixed ones, each one its owner list names (read for keys alone; only
    the workspace's), then the list."""
    owned = radar_owned_pk(ctx.scope)
    listed = sorted({str(row['sk']) for row in ctx.radar.iter_query('pk', owned, **KEYS_ONLY)
                     if ctx.scope.owns(str(row.get('sk') or '')) and row['sk'] != owned})
    return [radar_settings_key('config', workspace=ctx.scope)['pk'], scan_key('LAST', workspace=ctx.scope)['pk'], *listed, owned]


#: The aggregates families swept partition by partition (``_partitions_sweep``), in order, with how each finds its
#: partitions: by source or plugin id, by the scraper ids of the config lists (before those lists go), or fixed.
PARTITION_FAMILIES: Final[dict[str, Callable[[Context], Iterable[str]]]] = {
    'source_runs': _source_runs,
    'failures': _failures,
    'circuits': _circuits,
    'logs': _logs,
    'scraper_runs': _scraper_runs,
    # (and, since the PR #606 review, cdk-08, the Radar brand guard's own partition beside them)
    'plugin_configs': lambda ctx: [plugin_config_pk(ctx.scope), plugin_config_history_pk(ctx.scope),
                                   radar_brand_guard_pk(ctx.scope)],
    # The forms partition and, beside it, the forms' test responses (7.55.00's AI review: their own partition, so
    # voc-retention's delete names it alone, shared/form_test_responses.py).
    'feedback_forms': lambda ctx: [ctx.scope.key(FEEDBACK_FORM_PK), ctx.scope.key(TEST_RESPONSES_PK)],
    # A workspace's paste parse jobs (8.00.00, G7, shared/manual_import_jobs.py): one partition, each job's pasted
    # text and its parsed reviews (their hour's ttl aside, the delete does not wait for it).
    'manual_import_jobs': lambda ctx: [ctx.scope.key(MANUAL_IMPORT_JOBS_PK)],
    'erasure_jobs': lambda ctx: [erasure_job_pk(ctx.scope)],
    # A workspace's category reprocess jobs and their LOCK (7.13.00, shared/reprocess_jobs.py).
    'reprocess_jobs': lambda ctx: [reprocess_job_pk(ctx.scope)],
    # (8.00.00, G177) The registry of its reviews stored pending on a Bedrock outage (WS#{ws}#ENRICH_PENDING,
    # shared/enrichment_pending.py): each row a review's key, source, date and outage cause, no content. After the
    # feedback sweep took the reviews it names.
    'enrichment_pending': lambda ctx: [pending_registry_partition(ctx.scope)],
    # What the workspace's web_reviews runs learned of each review site (7.44.00, shared/web_review_methods.py).
    'web_review_methods': lambda ctx: [methods_partition(ctx.scope)],
    # The workspace's prioritization board (3h-S3c): its room votes first (7.301.00, shared/voting_session_close.py:
    # the sessions, then the rows' open-vote pointers), then its rows, ballots, scoring setup and legacy scores, one
    # partition (WS#{ws}#PRIORITIZATION, api/projects_handler.py ``_board_pk``, shared/prioritization_axes.py). A
    # vote's routing row (VOTE#{id} / META, shared/workspace_routing.py) is not the workspace's partition: it expires
    # with its session, and routes nowhere once the workspace is not active. (8.00.00, G164) Then its ballots' own
    # partition (WS#{ws}#PRIORITIZATION_BALLOTS, shared/prioritization_ballots.py: every ballot written since, those
    # moved there, and the move's done marker), whether or not the move ran: the board's partition still holds the
    # ballots not moved yet, so both go.
    'board': lambda ctx: [ctx.scope.key(VOTING_SESSION_PK), ctx.scope.key(OPEN_ROW_SESSION_PK),
                          ctx.scope.key(PRIORITIZATION_PK), ctx.scope.key(PRIORITIZATION_BALLOTS_PK)],
    # voc-radar: the workspace's Radar settings (config, brands, version), its scan rows, every per-brand partition
    # its owner list names (releases, scan state; a review's when written; shared/radar_keys.py), then
    # the list itself, last.
    'radar': _radar_partitions,
    # voc-feature-requests: the workspace's feedback boards, their slug guards, the seed marker and every request
    # partition (META, +1s, kept enrichments), found through the two listings (``_board_partitions``).
    'feedback_boards': _board_partitions,
    # The workspace's own settings: after every reader of them (the counters).
    'settings': _settings,
    # voc-participants: the workspace's engagement settings and its boards' audience (WS#{ws}#SETTINGS / engagement,
    # board_audience; shared/participants_settings.py, 7.448.00), one fixed partition: after the people and
    # lists (whom the settings decided), so nothing that reads them is left.
    'participant_settings': lambda ctx: [participant_settings_partition(workspace=ctx.scope)],
    # Its members' category access rows (WS#{ws}#CATEGORY_ACCESS / USER#{sub}, shared/category_access.py
    # ``access_key``, 7.456.00): each names a person (D5).
    'category_access': lambda ctx: [ctx.scope.key(ACCESS_PK)],
}
#: The table each partition family is in, when not voc-aggregates (a Context view's name).
PARTITION_FAMILY_TABLES: Final = {'radar': 'radar', 'feedback_boards': 'feature_requests',
                                  'participant_settings': 'participants'}
#: The grant group of lib/utils/workspace-delete-grants.ts a family's table needs, when not the view's own name.
PARTITION_FAMILY_GRANTS: Final = {'feedback_boards': 'featureRequests'}
#: What each partition family's Query adds: voc-participants' rows are read by their keys alone (``KEYS_ONLY``: the
#: role's Query there requires it, and no address of the boards' audience is ever read).
PARTITION_FAMILY_QUERIES: Final[Mapping[str, Mapping[str, Any]]] = {'participant_settings': KEYS_ONLY}
#: The tables an entry's listing reads beside its own, by grant: the pins' through the projects' prototype rows
#: (``_pin_pages``, VBF-4; its own entry since 8.00.00, G112).
PARTITION_FAMILY_READS: Final[Mapping[str, tuple[str, ...]]] = {'prototype_pins': ('projects',)}


def _family(name: str) -> Sweep:
    return _partitions_sweep(name, PARTITION_FAMILIES[name], table=PARTITION_FAMILY_TABLES.get(name, 'aggregates'),
                             note_rows=_note_forms if name == 'feedback_forms' else None,
                             grant=PARTITION_FAMILY_GRANTS.get(name),
                             query=PARTITION_FAMILY_QUERIES.get(name), reads=PARTITION_FAMILY_READS.get(name, ()))


#: Every sweep, in the order the job runs them (docs/multi-workspace.md, "Export and delete", step 4).
SWEEPS: Final = (
    Sweep('credentials', 'ssm', _credential_pages, _delete_credentials, note=_note_credential_plugins,
          grants=('credentials', 'aggregates')),
    Sweep('feedback', 'feedback', _feedback_pages, delete_keys(lambda ctx: ctx.feedback),
          tombstone=_tombstone_feedback, note=_note_counters, grants=('feedback', 'aggregates', 'tombstones')),
    Sweep('counters', 'aggregates', _counter_pages, delete_keys(lambda ctx: ctx.aggregates),
          grants=('aggregates', 'metricTypeIndex', 'workspaceCounterIndex', 'plans')),   # plans: the G113 mark's read
    *(_family(name) for name in ('source_runs', 'failures', 'circuits', 'logs', 'scraper_runs', 'plugin_configs')),
    # The prototype pins of each pin form (7.98.00, 3g-pin), found through the forms partition and the projects'
    # prototype rows (VBF-4), so before either goes; its listing paged (8.00.00, G112).
    Sweep(PIN_FAMILY, 'aggregates', _pin_pages, delete_keys(lambda ctx: ctx.aggregates),
          grants=('aggregates', *PARTITION_FAMILY_READS[PIN_FAMILY])),
    _family('feedback_forms'),
    owner_list_sweep('import_runs', OWNER_LISTS['import_runs']),
    _family('manual_import_jobs'),
    _family('erasure_jobs'),
    _family('reprocess_jobs'),
    _family('enrichment_pending'),
    _family('web_review_methods'),
    _family('board'),
    Sweep('watermarks', 'watermarks', _watermark_pages, _delete_watermarks, grants=('aggregates', 'watermarks')),
    Sweep('memory', 'memory', memory_pages, _delete_memories, tombstone=_tombstone_memories,
          grants=('memory', 'tombstones')),
    Sweep('exports', 'aggregates', _export_pages, delete_keys(lambda ctx: ctx.aggregates),
          grants=('aggregates', 'exportJobs', 'objects')),
    Sweep('objects', 'bucket', _object_pages_for(_raw_objects, 'uploads_aborted'), _delete_objects_for(_raw_objects),
          grants=('objects',)),
    # The workspace's staged files in the S3 import's bucket (ws/{ws}/<source>/<file>), the same way as the raw
    # bucket's: its open uploads aborted, then every version and delete marker under ws/{ws}/.
    Sweep('import_objects', 'import_bucket', _object_pages_for(_import_objects, 'import_uploads_aborted'),
          _delete_objects_for(_import_objects), grants=('importObjects',)),
    _family('radar'),
    _family('feedback_boards'),
    _family('settings'),
    _family('category_access'),
    owner_list_sweep('user_contexts', OWNER_LISTS['user_contexts']),
    # The workspace's review links first, so every project's links go dark before its rows: for each link its
    # registry names, the deployment-wide routing row is released only while it names this workspace, then the
    # link's own row, then its registry row last.
    Sweep('docshares', 'docshares', _review_link_pages, _delete_review_links, grants=('docshares',)),
    # The registry WS#{ws}#PROJECT_IDS names each project's partitions in voc-projects, voc-jobs and voc-participants
    # (shared/project_keys.py project_partitions), found without a Scan: each project's comment partitions first (its
    # listed series, the comments child), then its own partitions; each id's claim is released, then its registry row
    # goes last (_project_pages).
    Sweep('projects', 'projects', _project_pages, _delete_project_rows, grants=('projects', 'aggregates')),
    # The workspace's people, lists and asks in voc-participants: the index WS#{ws}#PARTICIPANTS names each list's,
    # person's, address guard's and ask's partition, each deleted in full (its META, its members, recipients or mirrors),
    # then the index
    # LAST, so a stopped sweep resumes from it (a project's links to them went with its partition, above). Keys only.
    # The workspace's tokens (7.480.00): each one its index lists released (deployment-wide rows naming the
    # workspace, each only while it does), then its index row; before the participants entry drops the index.
    Sweep('participant_tokens', 'participants', _token_pages, _release_tokens,
          grants=('participants', 'participantTokens')),
    owner_list_sweep('participants', OWNER_LISTS['participants']),
    _family('participant_settings'),
    # The Documents Library (7.62.00): each item's passages, then the library partition LAST (OWNER_LISTS above).
    owner_list_sweep('library', OWNER_LISTS['library']),
    # (W6, 7.617.00) The plans the agents registry lists (``PLAN#{id}``, outside the workspace's keys), each only once
    # its META names this workspace, then its registry row; before the agents entry drops the registry.
    Sweep('plans', 'agents', _plans_pages, _delete_plans, grants=('agents', 'aggregates', 'plans')),
    # The agents and workflows (7.80.00): each partition the registry names, then the registry LAST (OWNER_LISTS above).
    owner_list_sweep('agents', OWNER_LISTS['agents']),
    # (W6, 7.617.00) The heartbeat's registry row of the workspace (shared/agents_on.py ``AGENTS_ON`` / ``WS#{ws}``),
    # after its agents: one conditional DeleteItem, only while the row names this workspace.
    Sweep('agents_on', 'agents', _agents_on_pages, _done_in_pages, grants=('agents', 'agentsOn')),
    # The engineering scope's rows in voc-engineering and objects in voc-eng-workspace (3g3-c part 3), only when the
    # deleted workspace is that scope (default's id): the one Scan of the delete, keys only, filtered to WS#{ws}# and
    # each key checked (the module docstring says why); for any other workspace a no-op, counted.
    Sweep('engineering', 'engineering', _engineering_pages, delete_engineering, grants=('engineering',)),
    # The same scope's voc-agents families (3g3-c part 4): CONNECTIONS#{ws} (its connections, audit, Apps and issues),
    # each connection's CONNECTIONS#{ws}#CI#<id>, CONNECTIONS#{ws}#SETUP, ISSUE_RUN#{ws} and ISSUE_TRIAGE#{ws}, by
    # Query of those exact partitions; first the SSM credentials their rows name. For any other workspace a no-op.
    Sweep('engineering_agents', 'engineering_agents', _engineering_agents_pages, delete_engineering_agents,
          grants=('engineeringAgents', 'aggregates')),
    # The members' conversations: the owner list in voc-conversations (conversants_pk, one row per sub) names each
    # owner's partition in the workspace, with their conversations and Stop markers. Each listed partition goes in
    # full, then the list LAST, so a stopped sweep resumes from it; every read is of keys alone (KEYS_ONLY, which the
    # role's Query grant there requires too). The deployment's partition of a person is never named, and the layer's
    # view refuses any key outside the workspace. Only partitions the list names are reached (see the docs' step 4).
    owner_list_sweep('conversations', OWNER_LISTS['conversations']),
    # (8.00.00, G111) The MCP tokens and OAuth grants acting in the workspace (their rows name it, shared/
    # mcp_global_tokens.py ``token_workspace``), in the deployment's MCPGTOKEN partition: each token's creator pointer,
    # then its row, only while the row names this workspace (mcp_tokens.py). Their audit trails (MCPAUDIT#{id}) are
    # kept.
    Sweep(MCP_TOKENS, 'mcp_tokens', _mcp_token_pages, _release_mcp_tokens, grants=('mcpTokens',)),
    Sweep('control_rows', 'workspaces', _control_pages, _done_in_pages, grants=('controlRows', 'aggregates')),
)
#: The last sweep: the inventory itself (and the export LOCK the delete held), after the verify pass (handler.py).
WORK_PARTITION: Final = 'work_partition'

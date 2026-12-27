"""The migration's dry run, M1b-2 (docs/multi-workspace.md "Quiescence", "The scheduled jobs" and "What moves: the S3
prefixes"): what of the deployment still runs, which schedules serve it, and its objects by prefix. It reads only, in
bounded pages; every count it cannot read is None, and a None never reads as quiet.

The pure parts (the verdicts, the bounded re-sample, the prefixes' kinds) take their readings as arguments; the
readers below them take a boto3 client or table and return counts only, never a key, an id or an object's name: the
report says how many, per kind of work, per schedule and per prefix.
"""
from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.import_runs import IMPORT_COMPLETED
from shared.import_runs import LIST_PK as IMPORT_RUN_PK  # the deployment's import-history summaries
from shared.scheduled_runs import RowsExceeded, live_runs  # the scheduled jobs' own run rows
from shared.source_erasure import last_moved  # the erasure's own reading of when a row last moved
from shared.voice_sessions import LIVE_KEY as VOICE_LIVE_KEY  # the voice relay's live streams
from shared.workspace_ids import is_workspace_id

#: A page of a Query, a Scan or a listing, and the error past a cap (the caller's check refuses, never a part count).
PAGE: Final = 1000


class CapReached(RuntimeError):
    """A reading reached its page cap: its check refuses."""


# ── What still runs (precondition 6) ─────────────────────────────────────────

#: voc-jobs' status index: ``STATUS#{status}`` is the deployment's (a workspace's is ``WS#{ws}#STATUS#…``),
#: shared/project_keys.py ``job_status_pk``; a job or an assist runs while ``pending`` or ``running`` (shared/jobs.py,
#: shared/assist_jobs.py).
JOB_STATUS_INDEX: Final = 'gsi1-by-status'
JOB_RUNNING: Final = ('pending', 'running')
#: voc-agents' listing index: the deployment's active runs under ``RUNS_ACTIVE`` (shared/agents_store.py).
AGENTS_INDEX: Final = 'gsi1-by-agents-listing'
RUNS_ACTIVE: Final = 'RUNS_ACTIVE'
#: A project's product extract lock (shared/product_proposals.py): held while ``lock_id`` is set and it started
#: within ``LOCK_STALE_SECONDS``; the deployment's projects are those its registry lists (``PROJECT_IDS`` / ``{id}``).
PROJECT_REGISTRY: Final = 'PROJECT_IDS'
EXTRACT_SK: Final = 'PRODUCT_EXTRACT'
EXTRACT_STALE_SECONDS: Final = 16 * 60
#: The deployment's erasure jobs and source locks (shared/retention.py, shared/source_erasure.py): a job ``er_…``
#: queued or running, a lock ``SRCLOCK#…`` not released and taken within the hour; a row naming a workspace is not
#: the deployment's.
ERASURE_PK: Final = 'JOB#erasure'
ERASURE_LIVE: Final = ('queued', 'running')
ERASURE_LOCK_STALE: Final = timedelta(hours=1)
#: The category reprocess lock (shared/reprocess_jobs.py): held while ``active_job_id`` is set.
REPROCESS_LOCK: Final = {'pk': 'JOB#category_reprocess', 'sk': 'LOCK'}
#: The state machines whose running executions are the deployment's work (lib/stacks: the document workflow, research,
#: the agents' and plans' runs), by the base names their ``stateMachineName`` gives ``uniqueName``.
STATE_MACHINES: Final = ('voc-document-workflow', 'voc-research-workflow', 'voc-agent-run')


def is_named(name: str, base: str, prefix: str = '') -> bool:
    """Whether a physical name is ``base``'s as lib/utils/naming.ts ``uniqueName`` builds it: the deployment's prefix,
    the base, then the account and the region (``b-voc-agent-run-111122223333-eu-west-1``)."""
    stem = f'{prefix}-{base}' if prefix else base
    return re.fullmatch(rf'{re.escape(stem)}-\d{{12}}-[a-z]{{2}}(-[a-z]+)+-\d+', name) is not None
#: A product document being extracted (lambda/product_doc_extractor/handler.py, run on each upload with no queue in
#: front of it): its record ``PRODUCT_DOC#…`` in its project's partition is ``pending`` or ``extracting`` meanwhile.
PRODUCT_DOC_SK: Final = 'PRODUCT_DOC#'
DOC_EXTRACTING: Final = ('pending', 'extracting')
#: A memory import still being read (shared/memory_store.py ``IMPORT_PK``; api/memory_handler.py writes it queued,
#: memory/extractor/handler.py processing): the deployment's in its partition, a workspace's under ``WS#{ws}#``.
MEMORY_IMPORT_PK: Final = 'MEMIMPORT'
MEMORY_IMPORT_LIVE: Final = ('queued', 'processing')
#: The assistant's plans approved and not finished (shared/plans_store.py ``ACTIVE_PLAN_STATUSES``): ``PLAN#{id}`` /
#: ``META`` in voc-agents. A plan's key names no workspace, so any counts, as an execution does.
PLAN_PK: Final = 'PLAN#'
PLAN_LIVE: Final = ('approved', 'running')
#: The engineering runs the supervisor still watches (lambda/engineering/runtime/runs.py ``WS#<ws>#RUNS`` /
#: ``RUN#<run>``, 3g3-c Option A's rest, slice 2): written in a run's start transaction, removed only once none of its
#: agents is live, so a run started any way (an engineering agent's run, ``POST /agents/engineering/runs``, a fork, a
#: restart) counts until it is quiet, a run waiting on a person (``needs_human``) included: the operator ends or stops
#: it before the cut-over. Its listing is also what switches the supervisor's schedule on. Before M3's step 7 the
#: scope is the literal ``default``.
ENGINEERING_RUNS_PK: Final = 'WS#default#RUNS'
#: The kinds of work, in the report's order. (7.603.00, precondition (c)) ``voice_sessions``: the voice relay's live
#: calls, any workspace's (one runtime and one live set for the deployment, and every call writes the deployment's
#: month meter): a call lives up to the relay's ``MaxLifetime`` (1,200 s, lib/stacks/voice-relay.ts), longer than the
#: freeze's wait, and writes its ``VOICE#`` session and the meter with no freeze read. Read from the one set the starts
#: keep (shared/voice_sessions.py ``LIVE_KEY``: ``live``, each session's expiry in epoch seconds; an entry the relay
#: could not remove expires on its own), never the per-session rows (no TTL).
WORK: Final = ('jobs', 'agent_runs', 'plans', 'product_extracts', 'product_docs', 'memory_imports', 'erasures',
               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'job_runs', 'engineering_runs',
               'voice_sessions')


def work_verdict(counts: Mapping[str, int | None]) -> tuple[bool, str]:
    """Quiet only when every kind of work was read and none runs; each kind running or not read is named."""
    unread = [kind for kind in WORK if counts.get(kind) is None]
    busy = [f'{kind}: {counts[kind]}' for kind in WORK if counts.get(kind)]
    if not unread and not busy:
        return True, 'nothing of the deployment runs (' + ', '.join(f'{kind} 0' for kind in WORK) + ')'
    parts = ([f'running: {", ".join(busy)}'] if busy else []) + ([f'not read: {", ".join(unread)}'] if unread else [])
    return False, '; '.join(parts)


def is_quiet(depths: Mapping[str, int | None], work: Mapping[str, int | None]) -> bool:
    """Every queue and every kind of work read and at zero."""
    return all(count == 0 for count in depths.values()) and all(work.get(kind) == 0 for kind in WORK)


def settle[T](sample: Callable[[], T], quiet: Callable[[T], bool], wait: float, interval: float,
              clock: Callable[[], float], sleep: Callable[[float], None]) -> tuple[T, int]:
    """The design's ``--wait``: sample, and while not quiet sample again every ``interval`` seconds until ``wait``
    seconds have passed; at most ``ceil(wait / interval)`` samples more, whatever the clock says. Returns the last
    sample and how many were taken."""
    deadline = clock() + wait  # from the start: a slow first reading spends the wait too
    current, taken = sample(), 1
    if wait <= 0 or interval <= 0:
        return current, taken
    for _ in range(math.ceil(wait / interval)):
        left = deadline - clock()
        if quiet(current) or left <= 0:
            break
        sleep(min(interval, left))
        current, taken = sample(), taken + 1
    return current, taken


def _count_pages(call: Callable[..., Mapping[str, Any]], kwargs: Mapping[str, Any], max_pages: int, name: str) -> int:
    """A Query's or a Scan's ``Count`` over its pages, at most ``max_pages`` (past them: CapReached)."""
    total, start = 0, None
    for _ in range(max_pages):
        response = call(**kwargs, **({'ExclusiveStartKey': start} if start is not None else {}))
        total += int(response.get('Count', 0))
        start = response.get('LastEvaluatedKey')
        if start is None:
            return total
    raise CapReached(f'more than {max_pages} pages of {name}')


def jobs_running(jobs: Any, max_pages: int) -> int:
    """The deployment's project jobs and assists pending or running, on voc-jobs' status index."""
    return sum(_count_pages(jobs.query, {'IndexName': JOB_STATUS_INDEX, 'Select': 'COUNT',
                                         'KeyConditionExpression': '#p = :p', 'ExpressionAttributeNames': {'#p': 'gsi1pk'},
                                         'ExpressionAttributeValues': {':p': f'STATUS#{state}'}}, max_pages, 'jobs')
               for state in JOB_RUNNING)


def agent_runs_active(agents: Any, max_pages: int) -> int:
    """The deployment's agent runs queued or running, on voc-agents' listing index."""
    return _count_pages(agents.query, {'IndexName': AGENTS_INDEX, 'Select': 'COUNT',
                                       'KeyConditionExpression': '#p = :p', 'ExpressionAttributeNames': {'#p': 'gsi1pk'},
                                       'ExpressionAttributeValues': {':p': RUNS_ACTIVE}}, max_pages, 'agent runs')


def engineering_runs_live(engineering: Any | None, max_pages: int) -> int:
    """The engineering runs the supervisor still watches (``ENGINEERING_RUNS_PK``): a strongly consistent, counting
    Query of their listing; none on a deployment without the engineering agents (no voc-engineering)."""
    if engineering is None:
        return 0
    return _count_pages(engineering.query, {
        'Select': 'COUNT', 'ConsistentRead': True, 'KeyConditionExpression': '#p = :p AND begins_with(#s, :run)',
        'ExpressionAttributeNames': {'#p': 'pk', '#s': 'sk'},
        'ExpressionAttributeValues': {':p': ENGINEERING_RUNS_PK, ':run': 'RUN#'}}, max_pages, 'the engineering runs')


def voice_sessions_live(aggregates: Any, now: datetime) -> int | None:
    """(7.603.00) The voice relay's calls still live at ``now``, any workspace's: one strongly consistent read of the
    live set (``VOICE_LIVE_KEY``), each entry whose expiry is ahead counted, and one whose expiry is not a number
    counted too (never quiet on a guess, as every reading here); None for a set off its shape (not read, so never
    quiet). No set: none live."""
    item = aggregates.get_item(Key=dict(VOICE_LIVE_KEY), ConsistentRead=True).get('Item') or {}
    live = item.get('live', {})
    if not isinstance(live, Mapping):
        return None
    epoch = now.timestamp()
    return sum(1 for expires in live.values()
               if isinstance(expires, bool) or not isinstance(expires, (int, Decimal)) or expires > epoch)


def plans_live(agents: Any, max_pages: int) -> int:
    """The assistant's plans approved or running: a filtered, counting Scan of voc-agents (it reads the table whole,
    as the families' Scan does)."""
    return _count_pages(agents.scan, {
        'Select': 'COUNT', 'FilterExpression': 'begins_with(#p, :plan) AND #k = :meta AND #s IN (:approved, :running)',
        'ExpressionAttributeNames': {'#p': 'pk', '#k': 'sk', '#s': 'status'},
        'ExpressionAttributeValues': {':plan': PLAN_PK, ':meta': 'META', ':approved': PLAN_LIVE[0],
                                      ':running': PLAN_LIVE[1]},
        'Limit': PAGE}, max_pages, 'the plans')


def memory_imports_live(memory: Any, max_pages: int) -> int:
    """The deployment's memory imports queued or still being read: a counting Query of its import partition."""
    return _count_pages(memory.query, {
        'Select': 'COUNT', 'KeyConditionExpression': '#p = :p', 'FilterExpression': '#s IN (:queued, :processing)',
        'ExpressionAttributeNames': {'#p': 'pk', '#s': 'status'},
        'ExpressionAttributeValues': {':p': MEMORY_IMPORT_PK, ':queued': MEMORY_IMPORT_LIVE[0],
                                      ':processing': MEMORY_IMPORT_LIVE[1]}}, max_pages, 'the memory imports')


def registry_ids(projects: Any, max_pages: int, registry: str = PROJECT_REGISTRY,
                 name: str = 'the project registry') -> list[str]:
    """A registry partition's sort keys, in bounded pages: the deployment's projects (``PROJECT_IDS``) by default, its
    review links (``DOCSHARE_IDS``) for M1b-3's reader (migration_people.py)."""
    return [str(item['sk']) for item in query_items(projects, {
        'KeyConditionExpression': '#p = :p', 'ProjectionExpression': '#s',
        'ExpressionAttributeNames': {'#p': 'pk', '#s': 'sk'}, 'ExpressionAttributeValues': {':p': registry}},
        max_pages, name)]


def query_items(table: Any, kwargs: Mapping[str, Any], max_pages: int, name: str) -> list[dict[str, Any]]:
    """A Query's items over its pages, at most ``max_pages`` (past them: CapReached, never a part)."""
    items: list[dict[str, Any]] = []
    start = None
    for _ in range(max_pages):
        response = table.query(**kwargs, **({'ExclusiveStartKey': start} if start is not None else {}))
        items += response.get('Items', [])
        start = response.get('LastEvaluatedKey')
        if start is None:
            return items
    raise CapReached(f'more than {max_pages} pages of {name}')


def extract_locks_held(dynamodb: Any, projects: Any, max_pages: int, now: datetime) -> int | None:
    """The deployment's projects whose product extract lock is held: one BatchGetItem per hundred registered projects
    (keys and two attributes); None when DynamoDB left a key unprocessed (then the check refuses)."""
    ids, held = registry_ids(projects, max_pages), 0  # one partition's sort keys: each id once
    floor = now.timestamp() - EXTRACT_STALE_SECONDS
    for first in range(0, len(ids), 100):
        keys = [{'pk': f'PROJECT#{project}', 'sk': EXTRACT_SK} for project in ids[first:first + 100]]
        response = dynamodb.batch_get_item(RequestItems={projects.name: {
            'Keys': keys, 'ProjectionExpression': '#l, #e',
            'ExpressionAttributeNames': {'#l': 'lock_id', '#e': 'started_epoch'}}})
        if response.get('UnprocessedKeys'):
            return None
        held += sum(1 for item in response.get('Responses', {}).get(projects.name, [])
                    if item.get('lock_id') and _started_since(item.get('started_epoch'), floor))
    return held


def product_docs_extracting(projects: Any, max_pages: int) -> int:
    """The deployment's product documents still being extracted: one counting Query per registered project, of its
    ``PRODUCT_DOC#`` records whose status is not terminal yet."""
    return sum(_count_pages(projects.query, {
        'Select': 'COUNT', 'KeyConditionExpression': '#p = :p AND begins_with(#k, :doc)',
        'FilterExpression': '#s IN (:pending, :extracting)',
        'ExpressionAttributeNames': {'#p': 'pk', '#k': 'sk', '#s': 'status'},
        'ExpressionAttributeValues': {':p': f'PROJECT#{project}', ':doc': PRODUCT_DOC_SK,
                                      ':pending': DOC_EXTRACTING[0], ':extracting': DOC_EXTRACTING[1]}},
        max_pages, "a project's documents") for project in registry_ids(projects, max_pages))


def _started_since(epoch: object, floor: float) -> bool:
    """A set lock started at or after ``floor``; one whose start cannot be read counts as held (never quiet on what
    was not read)."""
    try:
        return float(str(epoch)) >= floor
    except ValueError:
        return True


def erasures_live(aggregates: Any, max_pages: int, now: datetime) -> int:
    """The deployment's erasure jobs queued or running and its source locks held (rows naming a workspace left out)."""
    live, start = 0, None
    for _ in range(max_pages):
        response = aggregates.query(
            KeyConditionExpression='#p = :p', ExpressionAttributeValues={':p': ERASURE_PK},
            ProjectionExpression='#k, #s, #r, #t, #w, #g, #c',
            ExpressionAttributeNames={'#p': 'pk', '#k': 'sk', '#s': 'status', '#r': 'released_at', '#t': 'locked_at',
                                      '#w': 'workspace_id', '#g': 'progress_at', '#c': 'created_at'},
            **({'ExclusiveStartKey': start} if start is not None else {}))
        live += sum(1 for item in response.get('Items', []) if erasure_row_live(item, now))
        start = response.get('LastEvaluatedKey')
        if start is None:
            return live
    raise CapReached(f'more than {max_pages} pages of the erasure jobs')


def erasure_row_live(item: Mapping[str, Any], now: datetime) -> bool:
    """A deployment erasure job queued or running that moved within the hour, or a source lock taken within it and not
    released: shared/source_erasure.py's own rule (``blocking_job``, ``STALE_AFTER``), but a row whose time cannot be
    read stays live (never quiet on what was not read)."""
    if 'workspace_id' in item:
        return False
    key = str(item.get('sk', ''))
    if key.startswith('er_') and item.get('status') in ERASURE_LIVE:  # blocking_job: live while under the hour
        moved = last_moved(item)
        return moved is None or now - moved < ERASURE_LOCK_STALE
    if key.startswith('SRCLOCK#') and 'released_at' not in item:  # put_free_lock: held up to the hour itself
        moved = last_moved(item, ('locked_at',))
        return moved is None or now - moved <= ERASURE_LOCK_STALE
    return False


def reprocess_held(aggregates: Any) -> int:
    item = aggregates.get_item(Key=dict(REPROCESS_LOCK), ConsistentRead=True, ProjectionExpression='#a',
                               ExpressionAttributeNames={'#a': 'active_job_id'}).get('Item') or {}
    return 1 if item.get('active_job_id') else 0


#: A source's or a scraper's run still running, or a manual import still parsing (the deployment's: no workspace).
RUNS_FILTER: Final = ('((begins_with(#p, :source) OR begins_with(#p, :scraper)) AND #s = :running) OR '
                      '(begins_with(#p, :manual) AND #s = :processing AND attribute_not_exists(#w))')


def runs_running(aggregates: Any, max_pages: int) -> int:
    """The deployment's source, scraper and manual import runs still running: a filtered Scan of voc-aggregates,
    counting (it reads the table whole, as the families' Scan does)."""
    return _count_pages(aggregates.scan, {
        'Select': 'COUNT', 'FilterExpression': RUNS_FILTER,
        'ExpressionAttributeNames': {'#p': 'pk', '#s': 'status', '#w': 'workspace_id'},
        'ExpressionAttributeValues': {':source': 'SOURCE_RUN#', ':scraper': 'SCRAPER_RUN#', ':manual': 'MANUAL_IMPORT#',
                                      ':running': 'running', ':processing': 'processing'},
        'Limit': PAGE}, max_pages, 'the runs')


#: A deployment-wide scheduled ingestor run's own row (lambda/shared/run_rows.py ``SCHEDULED_RUN_PREFIX``, LOCKSTEP;
#: a workspace's, ``WS#{ws}#SCHEDULED_RUN#``, never matches the prefix),
#: ``running`` from before its fetch to its end; past ``SCHEDULED_RUN_STALE_AFTER`` (twice Lambda's 15-minute cap) a
#: ``running`` row is a run its timeout killed, never one under way.
SCHEDULED_RUN_PREFIX: Final = 'SCHEDULED_RUN#'
SCHEDULED_RUN_STALE_AFTER: Final = timedelta(minutes=30)


def scheduled_runs_running(aggregates: Any, max_pages: int, now: datetime) -> int:
    """The deployment's scheduled ingestor runs under way: a counting, filtered Scan of voc-aggregates (as
    ``runs_running``), the ``running`` rows started within the stale window."""
    since = (now - SCHEDULED_RUN_STALE_AFTER).astimezone(UTC).isoformat()
    return _count_pages(aggregates.scan, {
        'Select': 'COUNT', 'FilterExpression': 'begins_with(#p, :scheduled) AND #s = :running AND #t >= :since',
        'ExpressionAttributeNames': {'#p': 'pk', '#s': 'status', '#t': 'started_at'},
        'ExpressionAttributeValues': {':scheduled': SCHEDULED_RUN_PREFIX, ':running': 'running', ':since': since},
        'Limit': PAGE}, max_pages, 'the scheduled runs')


def job_runs_live(aggregates: Any, max_pages: int, now: datetime, page: int = PAGE) -> int:
    """The scheduled jobs' runs of the deployment's branch under way (the memory and briefing workers, the heartbeat,
    the rollups, the retention window and the Radar scan: shared/scheduled_runs.py ``RECORDED_JOBS``), each job's
    live rows summed (``live_runs``: a strongly consistent read of voc-aggregates' ``MIGRATION#job_runs#<job>``
    partitions, at most ``max_pages`` pages of ``page`` rows in all; past them, CapReached)."""
    try:
        return sum(live_runs(aggregates, now, max_rows=max_pages * page).values())
    except RowsExceeded as exceeded:
        raise CapReached(str(exceeded)) from exceeded


def executions_running(sfn: Any, resources: Iterable[Mapping[str, Any]], max_pages: int,
                       prefix: str = '') -> int | None:
    """Running executions of the deployment's state machines, whoever they serve (an execution's input names its
    workspace, and reading it reads its content: so any counts, as a queued message does); None when one of the
    machines is not in the stacks. Each is found by its physical name (its ARN's last part), not its logical id,
    which carries the path of the construct that made it."""
    arns = [str(r['PhysicalResourceId']) for r in resources if r.get('ResourceType') == 'AWS::StepFunctions::StateMachine']
    found = {base: next((arn for arn in arns if is_named(arn.rsplit(':', 1)[-1], base, prefix)), None)
             for base in STATE_MACHINES}
    if None in found.values():
        return None
    running = 0
    for arn in found.values():
        token = None
        for _ in range(max_pages):
            response = sfn.list_executions(stateMachineArn=arn, statusFilter='RUNNING', maxResults=PAGE,
                                           **({'nextToken': token} if token else {}))
            running += len(response.get('executions', []))
            token = response.get('nextToken')
            if not token:
                break
        else:
            raise CapReached(f'more than {max_pages} pages of executions')
    return running


# ── The schedules (precondition 6) ───────────────────────────────────────────

#: The schedules whose target skips the deployment's branch while the freeze row is set (M3's slices build each skip
#: and name its schedule here, by the logical id shown without its suffix; LOCKSTEP with the stacks' construct ids,
#: test_migration_schedule_skips.py):
#: - the Radar scan's (lambda/jobs/radar_scan/handler.py ``_deployment_frozen``, 3h-M3s-2): lib/stacks/radar-scan-
#:   worker.ts's `RadarScanSchedule` inside processing-stack-consolidated.ts's `RadarScanWorker`;
#: - the memory scanner's and memory retention's (lambda/memory/scanner/handler.py ``_unless_frozen``,
#:   lambda/memory/retention/handler.py ``sweep``, 3h-M3s-3): lib/stacks/memory-workers.ts's `MemoryScannerSchedule`
#:   and `MemoryRetentionSchedule` inside processing-stack-consolidated.ts's `MemoryWorkers`;
#: - the brief dispatch's (lambda/briefing/handler.py ``run_dispatch``, 3h-M3s-4): lib/stacks/briefing-worker.ts's
#:   `DispatchSchedule` inside processing-stack-consolidated.ts's `BriefingWorker`;
#: - the agents' heartbeat's (lambda/agents/heartbeat/handler.py ``run_heartbeat``, 3h-M3s-5):
#:   lib/stacks/agent-runtime.ts's `AgentHeartbeatSchedule` inside processing-stack-consolidated.ts's `AgentRuntime`;
#: - the cost and adoption rollups' (lambda/jobs/cost_rollup/handler.py and adoption_rollup/handler.py
#:   ``handle_event``, 3h-M3s-6): lib/utils/worker-lambda.ts's `${fnId}Schedule` inside daily-rollups.ts's
#:   `CostRollupWorker` and `AdoptionRollupWorker`;
#: - the daily aggregates reconciliation's (lambda/jobs/aggregates_check/handler.py ``handle_event``, 8.00.00):
#:   lib/utils/worker-lambda.ts's `${fnId}Schedule` inside daily-rollups.ts's `AggregatesCheckWorker`.
SCHEDULE_SKIPS: Final[frozenset[str]] = frozenset({
    'RadarScanWorkerRadarScanSchedule', 'MemoryWorkersMemoryScannerSchedule', 'MemoryWorkersMemoryRetentionSchedule',
    'BriefingWorkerDispatchSchedule', 'AgentRuntimeAgentHeartbeatSchedule', 'CostRollupWorkerCostRollupSchedule',
    'AdoptionRollupWorkerAdoptionRollupSchedule', 'AggregatesCheckWorkerAggregatesCheckSchedule',
})
#: The plugins' folders: each plugin's ingestion tick skips the deployment's branch while frozen
#: (plugins/_shared/base_ingestor.py ``run_in_workspace``, 3h-M3s-1).
PLUGINS_DIR: Final = Path(__file__).resolve().parents[2] / 'plugins'


def ingest_schedule_name(plugin_id: str) -> str:
    """The ingestion stack's schedule rule of *plugin_id* as M1 shows it: its construct id
    `Schedule${capitalize(plugin.id)}` (lib/plugin-loader.ts ``capitalize``: the first letter up, each ``_x`` to
    ``X``; LOCKSTEP, test_migration_schedule_skips.py), letters and digits only, as CloudFormation's logical id."""
    capitalized = plugin_id[:1].upper() + re.sub(r'_([a-z])', lambda match: match.group(1).upper(), plugin_id[1:])
    return 'Schedule' + re.sub(r'[^A-Za-z0-9]', '', capitalized)


def ingest_schedule_names(plugins_dir: Path = PLUGINS_DIR) -> frozenset[str]:
    """Each plugin folder's would-be tick rule name (a plugin: a folder with a ``manifest.json``, not ``_shared`` or
    ``_template``; one with no schedule has no rule, so its name matches nothing). By exact name, never a pattern, so
    no other schedule is taken for one; no plugins folder: none (M1 refuses on each tick, never passes one by
    default). From the checkout: it says what the deployed ticks do only because the release check
    (migrate_default.py ``release_check``, precondition 0) holds every deployed ingestor at the checkout's version."""
    if not plugins_dir.is_dir():
        return frozenset()
    return frozenset(ingest_schedule_name(folder.name) for folder in plugins_dir.iterdir()
                     if not folder.name.startswith('_') and (folder / 'manifest.json').is_file())


def default_skips() -> frozenset[str]:
    """The schedules that skip the deployment's branch while frozen: ``SCHEDULE_SKIPS`` and every plugin's tick
    (``ingest_schedule_names``)."""
    return SCHEDULE_SKIPS | ingest_schedule_names()


#: M3's schedule rule for the schedules of docs/multi-workspace.md's table that need no skip (LOCKSTEP with the
#: stacks' construct ids and the code that makes each safe, test_migration_schedule_rules.py). None reads the freeze
#: row. The schedules deferred, not skipped, while M3 holds the migration lock (from before its freeze to its last
#: step before writes open, renewed within shared/migration_lock.py's ``STALE_AFTER``, never yielded to a ``wanted``
#: mark: a stale or yielded lock can be taken):
#: - the retention window's (lambda/jobs/retention/handler.py ``_invocation``: it takes the lock before it runs; a
#:   daily window that cannot take it at its start runs nothing, ``skipped: migration_lock``, and a later invocation
#:   waits): lib/stacks/retention-worker.ts's `RetentionSchedule` inside processing-stack-consolidated.ts's
#:   `RetentionWorker`. The next day's window covers the windows a skipped one would have (TENETS.md D5 names the delay).
SCHEDULE_DEFERS: Final[frozenset[str]] = frozenset({'RetentionWorkerRetentionSchedule'})
#: The schedules whose target has no deployment branch at all, so nothing to skip:
#: - the trial expiry's (lambda/jobs/trial_expiry/handler.py: each tick pauses the platform listing's due trials, each
#:   a workspace, its forms through the workspace layer; its role reaches the listing and workspaces' own partitions
#:   only): lib/stacks/trial-expiry.ts's `Schedule` inside its `TrialExpiry`. The migration's default is no trial;
#: - the counters rebuild after cancelled workspace deletes (8.00.00, G114;
#:   lambda/jobs/aggregates_check/after_cancel.py: it reads the delete rows `WSDELETE` and rebuilds each cancelled delete's workspace, never the deployment's
#:   counters): lib/stacks/aggregates-check-worker.ts's `AggregatesRebuildAfterCancelSchedule` inside daily-rollups.ts's
#:   `AggregatesRebuildWorker`. The migration's default has no delete job row.
SCHEDULE_NO_DEPLOYMENT_BRANCH: Final[frozenset[str]] = frozenset({
    'TrialExpirySchedule', 'AggregatesRebuildWorkerAggregatesRebuildAfterCancelSchedule'})


def cleared_schedules() -> frozenset[str]:
    """Every schedule M1 lets stay on: the skips (``default_skips``), the deferred and those with no deployment
    branch."""
    return default_skips() | SCHEDULE_DEFERS | SCHEDULE_NO_DEPLOYMENT_BRANCH


@dataclass(frozen=True)
class Schedule:
    """A schedule of the stacks: its logical id (without CloudFormation's suffix) and whether it is on (None: its
    state was not read)."""

    name: str
    enabled: bool | None
    #: A schedule made at run time in a group listed by name (``stack_schedules``' ``named_groups``): its own name,
    #: for ``left_out_own``; None for every other schedule.
    made_for: str | None = None


def shown_logical(logical: str) -> str:
    """A logical id without CloudFormation's eight-character suffix (``RetentionSchedule1A2B3C4D`` -> its name)."""
    return re.sub(r'[0-9A-F]{8}$', '', logical) or logical


def schedules_verdict(schedules: Iterable[Schedule], skips: frozenset[str] | None = None) -> tuple[bool, str]:
    """Each schedule that is on refuses while its target has no deployment skip (its exact name in *skips*, default
    ``cleared_schedules``: the skips, the deferred and those with no deployment branch, the last two named apart);
    one not read refuses too; one that is off runs nothing and is named off."""
    listed = sorted(schedules, key=lambda schedule: schedule.name)
    skips = cleared_schedules() if skips is None else skips
    unread = [s.name for s in listed if s.enabled is None]
    unskipped = [s.name for s in listed if s.enabled and s.name not in skips]
    off = [s.name for s in listed if s.enabled is False]
    if not unread and not unskipped:
        on = {s.name for s in listed if s.enabled}
        notes = [f'{why}: {", ".join(sorted(on & names))}' for why, names in (
            ('deferred by the migration lock', SCHEDULE_DEFERS & skips),
            ('no deployment branch', SCHEDULE_NO_DEPLOYMENT_BRANCH & skips)) if on & names]
        notes += [f'off: {", ".join(off)}'] if off else []
        return True, f'{len(listed)} schedules, each skipping the deployment or off' + (f' ({"; ".join(notes)})'
                                                                                        if notes else '')
    parts = ([f'on with no deployment skip (M3 builds each): {", ".join(unskipped)}'] if unskipped else [])
    parts += [f'state not read: {", ".join(unread)}'] if unread else []
    return False, '; '.join(parts) + (f'; off: {", ".join(off)}' if off else '')


def stack_schedules(events: Any, scheduler: Any, resources: Iterable[Mapping[str, Any]],
                    max_pages: int, named_groups: frozenset[str] = frozenset()) -> list[Schedule]:
    """Every EventBridge rule with a schedule expression and every EventBridge Scheduler schedule of the stacks, with
    its state (a rule matching an event pattern is not a schedule), and the schedules made at run time in the stacks'
    schedule groups (the engineering agents' reactions: counted together, never named). A group whose logical id starts
    with one of ``named_groups`` (7.610.00: M3's hold group) gives one entry per schedule that is on, its own name in
    ``made_for``, so M1 can tell a run's own from another's (``left_out_own``)."""
    found: list[Schedule] = []
    for resource in resources:
        kind, name = resource.get('ResourceType'), str(resource.get('PhysicalResourceId', ''))
        shown = shown_logical(str(resource.get('LogicalResourceId', '')))
        if kind == 'AWS::Events::Rule':  # a custom bus's rule: CloudFormation's id is '<bus>|<rule>'
            bus, _, rule_name = name.rpartition('|')
            rule = events.describe_rule(Name=rule_name, **({'EventBusName': bus} if bus else {}))
            if rule.get('ScheduleExpression'):
                found.append(Schedule(shown, _state(rule.get('State'))))
        elif kind == 'AWS::Scheduler::Schedule':
            found.append(Schedule(shown, _state(scheduler.get_schedule(Name=name).get('State'))))
        elif kind == 'AWS::Scheduler::ScheduleGroup':  # the schedules code creates at run time (one per run)
            on = _group_schedules_on(scheduler, name, max_pages)
            if any(shown.startswith(group) for group in named_groups):
                found += [Schedule(shown, True, made_for=own) for own in on]
            elif on:
                found.append(Schedule(f'{shown} ({len(on)} made at run time)', True))
    return found


def _group_schedules_on(scheduler: Any, group: str, max_pages: int) -> list[str]:
    """The names of a schedule group's schedules that are on (a run's: never shown, but by ``left_out_own``)."""
    on: list[str] = []
    token = None
    for _ in range(max_pages):
        response = scheduler.list_schedules(GroupName=group, MaxResults=100, **({'NextToken': token} if token else {}))
        # on unless it says it is off: a state not read never reads as off
        on += [str(schedule.get('Name', '')) for schedule in response.get('Schedules', [])
               if schedule.get('State') != 'DISABLED']
        token = response.get('NextToken')
        if not token:
            return on
    raise CapReached(f'more than {max_pages} pages of a schedule group')


def left_out_own(schedules: Iterable[Schedule], own: frozenset[str]) -> tuple[list[Schedule], list[str]]:
    """``schedules`` without those made at run time whose own names are in ``own`` (7.610.00: M3's freeze check and
    hold's end for its own run, under its own lock), each named group's others counted again as one entry, never named;
    and the names left out, sorted."""
    kept: list[Schedule] = []
    left: list[str] = []
    others: dict[str, int] = {}
    for schedule in schedules:
        if schedule.made_for is None:
            kept.append(schedule)
        elif schedule.made_for in own:
            left.append(schedule.made_for)
        else:
            others[schedule.name] = others.get(schedule.name, 0) + 1
    kept += [Schedule(f'{group} ({count} made at run time)', True) for group, count in sorted(others.items())]
    return kept, sorted(left)


def _state(state: object) -> bool | None:
    return {'ENABLED': True, 'DISABLED': False}.get(str(state))


# ── The S3 prefixes (M1's counts) ────────────────────────────────────────────

MOVES, TTL, KEPT, BLOCKER, UNPLACED, WORKSPACES = 'moves', 'ttl', 'kept', 'blocker', 'unplaced', 'workspaces'
#: The raw data bucket's top-level prefixes (lib/stacks/core-buckets.ts ``RAW_LAYER_PREFIX``, the Silver history and
#: ``RAW_BUCKET_WORKSPACE_PREFIXES``), each with its kind for the migration: ``projects/`` moves only its product
#: documents (``projects/{id}/product_docs/``), so anything else under it is unplaced; ``scratch/`` is the workflows'
#: claim-checks, which expire; ``engineering/`` is the engineering agents' (3g3-c, a blocker), but for its checkout
#: cache (``engineering_split``); ``company-context/`` is
#: not in the design's table (unplaced until it is); ``ws/`` holds the workspaces' own.
RAW_PREFIXES: Final[Mapping[str, str]] = {
    'raw/': MOVES, 'silver/': MOVES, 'avatars/': MOVES, 'library/': MOVES, 'memory-imports/': MOVES,
    'prototypes/': MOVES, 'projects/': MOVES, 'scratch/': TTL, 'engineering/': BLOCKER, 'company-context/': UNPLACED,
    'ws/': WORKSPACES,
}
#: The prefixes an M2 step copies (migrate_copy.py's ``objects`` step, migration_objects.py ``COPY_PREFIXES``: the raw
#: bucket's ``raw/`` and ``silver/``), and the prefixes whose objects the projects' rows name, which the projects
#: step copies before the rows (the projects' wave, P2, migration_objects.py ``ROW_PREFIXES``; an object no row names
#: is deliberately not copied, listed for the cleanup; a finished draft nobody applied, named only by its expiring job
#: row, is one, and this list no longer holds M1 on it: M1 counting those drafts is the design's Open item, before
#: M3), and the library's files, which its step copies before each item's rows (P4; a file no item names is left for
#: the cleanup too); a test on M2's side holds the
#: lists equal. Any other prefix placed ``moves``, the import bucket's included (named ``import:…``), refuses as a
#: blocker's until its step lands with its name here.
STEPPED_PREFIXES: Final = frozenset({'raw/', 'silver/', 'avatars/', 'projects/', 'prototypes/', 'library/',
                                     # 7.436.00: migrate_copy.py's ``memory-imports`` and ``import-processed`` steps
                                     # (migration_objects.py ``MEMORY_IMPORTS_PREFIXES``, ``PROCESSED_PREFIXES``), the
                                     # import bucket's by the name M1 reports it under (migrate_default.py
                                     # ``object_counts``: ``import:``)
                                     'memory-imports/', 'import:processed/',
                                     # 3g3-c Option A: E2's ``engineering-objects`` step, the engineering workspace
                                     # bucket's ``ws/default/`` by M1's name for it (``engineering_bucket_counts``)
                                     'engineering workspace:ws/default/'})


def awaiting_step(name: str, kind: str) -> bool:
    """Whether a prefix placed ``moves`` has no M2 step to copy its objects yet (``STEPPED_PREFIXES``)."""
    return kind == MOVES and name not in STEPPED_PREFIXES
#: The import bucket: ``processed/`` moves, ``ws/`` is the workspaces'; any other top-level folder is a source's
#: (``<source>/<file>``), kept where it is (its waiting files are quiescence's: ``import_files_waiting``).
IMPORT_PREFIXES: Final[Mapping[str, str]] = {'processed/': MOVES, 'ws/': WORKSPACES}
IMPORT_SOURCE: Final = 'source folders'
#: Every top-level prefix the code does not list, counted together: a folder's name may be an id, an account or a
#: person's name, so a report names only the prefixes ``RAW_PREFIXES`` and ``IMPORT_PREFIXES`` list.
HIDDEN_PREFIX: Final = '<other prefixes>'


@dataclass
class PrefixCount:
    """A prefix's objects: current versions, noncurrent ones and delete markers (the design: only current versions
    are copied; the noncurrent are counted and go with the old keys)."""

    kind: str
    current: int = 0
    noncurrent: int = 0
    markers: int = 0


def top_prefixes(s3: Any, bucket: str, max_pages: int) -> tuple[list[str], PrefixCount]:
    """A bucket's top-level prefixes and the versions at its root (no ``/`` in their key), from the versions' listing:
    a prefix whose objects were all deleted still holds versions and markers, and is found too."""
    tops: list[str] = []
    root = PrefixCount(UNPLACED)
    key_marker = version_marker = None
    for _ in range(max_pages):
        response = s3.list_object_versions(Bucket=bucket, Delimiter='/', MaxKeys=PAGE,
                                           **({'KeyMarker': key_marker} if key_marker else {}),
                                           **({'VersionIdMarker': version_marker} if version_marker else {}))
        tops += [str(entry['Prefix']) for entry in response.get('CommonPrefixes', [])]
        for version in response.get('Versions', []):
            if version.get('IsLatest'):
                root.current += 1
            else:
                root.noncurrent += 1
        root.markers += len(response.get('DeleteMarkers', []))
        if not response.get('IsTruncated'):
            return list(dict.fromkeys(tops)), root
        key_marker, version_marker = response.get('NextKeyMarker'), response.get('NextVersionIdMarker')
    raise CapReached(f'more than {max_pages} pages of the top-level prefixes')


def count_versions(s3: Any, bucket: str, prefix: str, kind: str, max_pages: int,
                   split: Callable[[str], str] | None = None) -> dict[str, PrefixCount]:
    """Every version under ``prefix``, counted; ``split`` names the entry a key counts under (``projects/``'s product
    documents apart from the rest), else the prefix itself."""
    counts: dict[str, PrefixCount] = {}
    key_marker = version_marker = None
    for _ in range(max_pages):
        response = s3.list_object_versions(Bucket=bucket, Prefix=prefix, MaxKeys=PAGE,
                                           **({'KeyMarker': key_marker} if key_marker else {}),
                                           **({'VersionIdMarker': version_marker} if version_marker else {}))
        for version in response.get('Versions', []):
            entry = counts.setdefault(*_entry(prefix, kind, split, str(version['Key'])))
            if version.get('IsLatest'):
                entry.current += 1
            else:
                entry.noncurrent += 1
        for marker in response.get('DeleteMarkers', []):
            counts.setdefault(*_entry(prefix, kind, split, str(marker['Key']))).markers += 1
        if not response.get('IsTruncated'):
            return counts
        key_marker, version_marker = response.get('NextKeyMarker'), response.get('NextVersionIdMarker')
    raise CapReached(f'more than {max_pages} pages of versions under a prefix')


def _entry(prefix: str, kind: str, split: Callable[[str], str] | None, key: str) -> tuple[str, PrefixCount]:
    name = split(key) if split else prefix
    return name, PrefixCount(UNPLACED if name.endswith(':other') else kind)


def projects_split(key: str) -> str:
    """``projects/{id}/product_docs/…`` is the product documents; anything else under ``projects/`` is not placed."""
    parts = key.split('/')
    return 'projects/' if len(parts) > 3 and parts[2] == 'product_docs' else 'projects/:other'


#: The engineering agents' checkout cache in the raw bucket (lib/stacks/core-buckets.ts ``ENGINEERING_CACHE_PREFIX``):
#: a rebuildable copy of a repository's code at a commit (engineering/connectors/cache_layout.py), keyed by connection,
#: never by scope in its S3 key, that expires 30 days after it was written (its noncurrent versions a day later). Not
#: copied: left where it is, to its expiry, as ``scratch/`` is; the runs after the cut-over keep using it. It holds
#: committers' names and addresses, which expire with it. The expiry is the bucket's rule only with the engineering
#: agents on (core-buckets.ts ``engineeringExpiryRules``): a deployment that turned them off keeps its cache with no
#: expiry. So the cache is counted apart but stays the engineering agents' blocker (``bucket_counts``), and M1 makes
#: it ``ttl`` only once the bucket's lifecycle is read to expire it (``cache_expires``, ``cache_left_to_expiry``).
#: Either way it never awaits an M2 step (``awaiting_step`` is for ``moves`` only): refused as the blocker until
#: then, left to its expiry after.
ENGINEERING_CACHE_PREFIX: Final = 'engineering/cache/'
#: The longest expiries M1 takes for the cache's: of its current versions and, the raw bucket being versioned, of its
#: noncurrent ones (core-buckets.ts ``ENGINEERING_CACHE_EXPIRATION_DAYS``, ``ENGINEERING_NONCURRENT_DAYS``).
ENGINEERING_CACHE_EXPIRATION_DAYS: Final = 30
ENGINEERING_NONCURRENT_DAYS: Final = 1


def engineering_split(key: str) -> str:
    """The checkout cache apart from the rest of ``engineering/``, under its own name (the kind is still the prefix's,
    the blocker, until M1 reads the bucket's lifecycle)."""
    return ENGINEERING_CACHE_PREFIX if key.startswith(ENGINEERING_CACHE_PREFIX) else 'engineering/'


#: S3's answer for a bucket with no lifecycle rule at all.
NO_LIFECYCLE: Final = 'NoSuchLifecycleConfiguration'


def _rule_prefix(rule: Mapping[str, Any]) -> str | None:
    """A rule's prefix as S3 answers it: at the rule's top (the older form) or in its filter. A rule that filters by
    tags or size too (``Filter.And``) has none here: it expires only some objects, so it never counts."""
    top = rule.get('Prefix')
    return top if top is not None else (rule.get('Filter') or {}).get('Prefix')


def _within(value: object, most: int) -> bool:
    return isinstance(value, int) and 0 < value <= most


def _expires_every_version(rule: Mapping[str, Any]) -> bool:
    """Whether a rule expires every version: its current ones within ``ENGINEERING_CACHE_EXPIRATION_DAYS`` (an
    ``Expiration`` with ``Days``: ``ExpiredObjectDeleteMarker`` alone expires nothing, a ``Date`` is not the stack's
    form) and its noncurrent ones within ``ENGINEERING_NONCURRENT_DAYS``, every one of them (without it, or with
    ``NewerNoncurrentVersions``, which keeps that many for good, an expired version stays in the versioned bucket,
    the committers' names with it)."""
    noncurrent = rule.get('NoncurrentVersionExpiration') or {}
    return (_within((rule.get('Expiration') or {}).get('Days'), ENGINEERING_CACHE_EXPIRATION_DAYS)
            and _within(noncurrent.get('NoncurrentDays'), ENGINEERING_NONCURRENT_DAYS)
            and 'NewerNoncurrentVersions' not in noncurrent)


def cache_expires(s3: Any, bucket: str) -> bool:
    """Whether the raw bucket's lifecycle expires ``engineering/cache/``: an enabled rule on exactly that prefix that
    expires its current and noncurrent versions within the stack's days. A rule over the whole bucket would too, but
    none is the stack's, so it is not taken (the cache stays the blocker: the safe side)."""
    try:
        rules = s3.get_bucket_lifecycle_configuration(Bucket=bucket).get('Rules') or []
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') == NO_LIFECYCLE:
            return False
        raise
    return any(rule.get('Status') == 'Enabled' and _rule_prefix(rule) == ENGINEERING_CACHE_PREFIX
               and _expires_every_version(rule) for rule in rules)


def cache_left_to_expiry(counts: Mapping[str, PrefixCount]) -> dict[str, PrefixCount]:
    """A copy of ``counts`` with the cache counted as left to its expiry (``ttl``): its bucket expires it."""
    return {name: replace(entry, kind=TTL) if name == ENGINEERING_CACHE_PREFIX else entry
            for name, entry in counts.items()}


#: The raw bucket's prefixes counted per part (``bucket_counts``).
SPLITS: Final[Mapping[str, Callable[[str], str]]] = {'projects/': projects_split, 'engineering/': engineering_split}


#: The buckets that hold only one feature's objects, when that feature is on (lib/stacks/email-intake.ts,
#: core-buckets.ts): the inbound mail of email intake, a blocker's (any object refuses), and the engineering agents'
#: workspace, counted by key since 3g3-c Option A (``ENGINEERING_BUCKET``, ``engineering_bucket_counts``).
BLOCKER_BUCKETS: Final[Mapping[str, str]] = {'inbound email': 'InboundEmailBucket',
                                             'engineering workspace': 'EngineeringWorkspaceBucket'}
#: The engineering workspace bucket's name in M1's counts (and M2's, migrate_copy.py ``ENGINEERING_BUCKET``), and the
#: inbound mail's.
ENGINEERING_BUCKET: Final = 'engineering workspace'
INBOUND_EMAIL_BUCKET: Final = 'inbound email'
#: Its objects under the engineering agents' literal scope (lambda/engineering/connectors/identity.py ``WORKSPACE``),
#: which E2's ``engineering-objects`` step copies into ``ws/{d}/`` (migration_engineering_objects.py
#: ``SOURCE_PREFIX``).
ENGINEERING_SOURCE_PREFIX: Final = 'ws/default/'


def blocker_bucket_count(s3: Any, bucket: str, max_pages: int) -> PrefixCount:
    """Every version and marker of a blocker's bucket, counted together (its folders never named)."""
    tops, root = top_prefixes(s3, bucket, max_pages)
    total = PrefixCount(BLOCKER, root.current, root.noncurrent, root.markers)
    for top in tops:
        for entry in count_versions(s3, bucket, top, BLOCKER, max_pages).values():
            total.current, total.noncurrent = total.current + entry.current, total.noncurrent + entry.noncurrent
            total.markers += entry.markers
    return total


#: The engineering bucket's entries in M1's counts: its literal scope's objects (moving), every workspace's own
#: (``ws/<workspace id>/``: default's copies, and nothing else before the cut-over; counted and shown, kept where
#: they are, never refused), and anything else (unplaced, together, never by its name: ``_entry``'s ``:other``).
ENGINEERING_MOVES: Final = ENGINEERING_BUCKET + ':' + ENGINEERING_SOURCE_PREFIX
ENGINEERING_WORKSPACES: Final = ENGINEERING_BUCKET + ':ws/<workspace ids>/'
ENGINEERING_OTHER: Final = ENGINEERING_BUCKET + ':other'


def engineering_bucket_split(key: str) -> str:
    """Where one of the engineering workspace bucket's keys counts (3g3-c Option A: the agents' objects become
    default's, E2's ``engineering-objects`` step copying ``ws/default/…`` into ``ws/{d}/…``)."""
    if key.startswith(ENGINEERING_SOURCE_PREFIX):
        return ENGINEERING_MOVES
    parts = key.split('/')
    if len(parts) > 2 and parts[0] == 'ws' and is_workspace_id(parts[1]):
        return ENGINEERING_WORKSPACES
    return ENGINEERING_OTHER


def engineering_bucket_counts(s3: Any, bucket: str, max_pages: int) -> dict[str, PrefixCount]:
    """The engineering workspace bucket's versions and markers by key (``engineering_bucket_split``), from one walk
    of its versions (``count_versions`` over the whole bucket: its page cap covers the whole bucket, the
    workspaces' copies included)."""
    counts = count_versions(s3, bucket, '', MOVES, max_pages, engineering_bucket_split)
    return {name: replace(entry, kind=KEPT) if name == ENGINEERING_WORKSPACES else entry
            for name, entry in counts.items()}


def bucket_counts(s3: Any, bucket: str, kinds: Mapping[str, str], other: str, max_pages: int) -> dict[str, PrefixCount]:
    """A bucket's objects by prefix: each top-level prefix ``kinds`` names under its own name; any other under
    ``other``, all together and never by its name (UNPLACED: ``HIDDEN_PREFIX``; KEPT: the import bucket's source
    folders);
    the workspaces' ``ws/`` left out; the objects at the root counted with the others."""
    tops, root = top_prefixes(s3, bucket, max_pages)
    counts: dict[str, PrefixCount] = {}
    if root.current + root.noncurrent + root.markers:
        _add(counts, '(root)', PrefixCount(other, root.current, root.noncurrent, root.markers))
    for top in tops:
        kind = kinds.get(top, other)
        if kind == WORKSPACES:
            continue
        name = top if top in kinds else (HIDDEN_PREFIX if other == UNPLACED else IMPORT_SOURCE)
        split = SPLITS.get(top) if top in kinds else None  # the raw bucket's projects/ and engineering/ only
        found = count_versions(s3, bucket, top, kind, max_pages, split)
        for key, entry in found.items():
            _add(counts, name if key == top else key, entry)
    return counts


def _add(counts: dict[str, PrefixCount], name: str, entry: PrefixCount) -> None:
    total = counts.setdefault(name, PrefixCount(entry.kind))
    total.current += entry.current
    total.noncurrent += entry.noncurrent
    total.markers += entry.markers


def prefixes_verdict(counts: Mapping[str, PrefixCount]) -> tuple[bool, str]:
    """Placed only when no object sits under a prefix the design does not place, nor under a blocker's."""
    unplaced = [f'{name} ({entry.current + entry.noncurrent} versions)' for name, entry in sorted(counts.items())
                if entry.kind == UNPLACED and entry.current + entry.noncurrent + entry.markers]
    blocked = [f'{name} ({entry.current + entry.noncurrent} versions)' for name, entry in sorted(counts.items())
               if (entry.kind == BLOCKER or awaiting_step(name, entry.kind))
               and entry.current + entry.noncurrent + entry.markers]
    if not unplaced and not blocked:
        moving = sum(entry.current for entry in counts.values() if entry.kind == MOVES)
        return True, f'{moving} current objects to copy; noncurrent versions counted, never copied'
    parts = ([f'objects under prefixes the design does not place: {", ".join(unplaced)}'] if unplaced else [])
    parts += [f'objects of a family with no workspace form or no M2 step yet: {", ".join(blocked)}'] if blocked else []
    return False, '; '.join(parts)


# ── The import bucket's waiting files (precondition 6) ───────────────────────

#: The suffixes the import bucket's trigger watches (plugins/s3_import/manifest.json ``s3Trigger.suffixes``): only
#: such a file is ever ingested, so only such a file can be waiting.
IMPORT_SUFFIXES: Final = ('.csv', '.json', '.jsonl')
#: The S3 import's ``method`` in its import-history summaries (shared/import_runs.py ``METHODS``).
S3_IMPORT_METHOD: Final = 's3'
#: The import bucket's archive and its workspaces' folder (``IMPORT_PREFIXES``).
ARCHIVE_PREFIX: Final = 'processed/'
WORKSPACES_PREFIX: Final = 'ws/'
#: How long after a file was put its import may still be under way: the S3 notification invokes the ingestor
#: asynchronously with Lambda's defaults (two retries, an event kept six hours, the most Lambda allows), and an hour's
#: margin for the last run itself. ``processed/`` holds the operator's copies of files already imported, so past this
#: window no import of one can still run, and an old archive copy is not waiting.
IMPORT_RETRY_WINDOW: Final = timedelta(hours=7)


def import_files_waiting(s3: Any, bucket: str, aggregates: Any, max_pages: int, now: datetime) -> int:
    """The files waiting in the import bucket: each current object the trigger watches (``IMPORT_SUFFIXES``) unless the
    newest deployment S3 import run of its key (``_imports_started``) started at or after its last change and completed
    with no error. Read at the bucket's root, in its source folders, at ``ws/``'s own level (``ws/<file>``: the
    deployment-wide run reads it, handler.py ``_staged_key``; a workspace's ``ws/{ws}/…`` is its own runs'), and in
    ``processed/`` when it changed within ``IMPORT_RETRY_WINDOW`` of ``now``: the trigger watches suffixes only, so a
    file put there fires it. Since 7.522.00 the ingestor skips such a file unread (only a reprocess imports it), so
    it gets no run record and reads waiting until the window passes: conservative, the window now only delay (a
    follow-up may drop it); an older archived file's import has ended (and its record may have expired).

    The trigger leaves an ingested file where it was put, and the S3 import writes one history summary per file it
    reads, at the file's end, whatever the outcome (plugins/s3_import/ingestor/handler.py ``_record_file_run``). A file
    being read for the first time since its last change, one whose run was killed before its record (a timeout), one
    whose run did not complete or recorded an error (``failed``, ``partial``, or ``completed`` after a raise that
    followed a full batch: its retry pending), and one whose record an earlier release's 90-day ttl expired all read
    as waiting: never a pass on a file not known ingested, but for the four gaps docs/multi-workspace.md names ("How
    M1 tells one waiting": an overwrite overlapping a run, a delete during one, a mixed event, a re-read of a version
    already taken), which M3's freeze settles. Counts only. The operator's remedies are there too."""
    recent = now - IMPORT_RETRY_WINDOW
    watched = [(key, changed) for key, changed in _source_files(s3, bucket, max_pages)
               if key.endswith(IMPORT_SUFFIXES) and (not key.startswith(ARCHIVE_PREFIX) or changed >= recent)]
    if not watched:
        return 0
    taken = _imports_started(aggregates, bucket, max_pages, since=min(changed for _key, changed in watched))
    return sum(1 for key, changed in watched if not (key in taken and taken[key] >= changed))


def _imports_started(aggregates: Any, bucket: str, max_pages: int, *, since: datetime) -> dict[str, datetime]:
    """Each import-bucket key whose newest deployment S3 import run since ``since`` (a summary's ``sk`` starts with its
    ``started_at``, UTC: an older run covers no listed file) completed with no error, and that run's start.

    The newest run decides: the import writes its record in a ``finally``, so a run that raised (its retry still
    pending) or stopped recorded one too, and one that raised right after a full batch counts no failed row
    (``completed``, with its error); a later such run of a key an earlier run took leaves it untaken. Of two runs
    started at once, the one that did not complete cleanly decides. A legacy row past its ``ttl`` and not yet deleted
    still marks a real run, so this reading keeps it (unlike import_runs.py's own reads)."""
    from boto3.dynamodb.conditions import Attr, Key

    reading = {'KeyConditionExpression': Key('pk').eq(IMPORT_RUN_PK) & Key('sk').gte(since.astimezone(UTC).isoformat()),
               'FilterExpression': Attr('method').eq(S3_IMPORT_METHOD),
               'ProjectionExpression': 'raw_s3_key, started_at, #status, error_count',
               'ExpressionAttributeNames': {'#status': 'status'}}
    location = f's3://{bucket}/'
    newest: dict[str, tuple[datetime, bool]] = {}
    for row in query_items(aggregates, reading, max_pages, 'the import runs'):
        uri, started = str(row.get('raw_s3_key') or ''), _parsed(row.get('started_at'))
        if not uri.startswith(location) or started is None:
            continue
        key, clean = uri[len(location):], row.get('status') == IMPORT_COMPLETED and row.get('error_count') == 0
        if key not in newest or (started, not clean) > (newest[key][0], not newest[key][1]):
            newest[key] = (started, clean)
    return {key: started for key, (started, clean) in newest.items() if clean}


def _parsed(value: object) -> datetime | None:
    """A zoned ISO time, or None (a naive one cannot be held to S3's ``LastModified``: it reads as no record)."""
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _source_files(s3: Any, bucket: str, max_pages: int) -> list[tuple[str, datetime]]:
    """The current objects the deployment-wide run may read, each with its last change: at the import bucket's root,
    in every top-level folder (``processed/`` too) but ``ws/``, and at ``ws/``'s own level."""
    contents, folders = _objects(s3, bucket, '', max_pages, delimited=True)
    for folder in folders:
        # A workspace's folders are never listed whole: only ``ws/``'s own level.
        contents += _objects(s3, bucket, folder, max_pages, delimited=folder == WORKSPACES_PREFIX)[0]
    return [(str(entry['Key']), entry['LastModified']) for entry in contents]


def _objects(s3: Any, bucket: str, prefix: str, max_pages: int, *,
             delimited: bool) -> tuple[list[Mapping[str, Any]], list[str]]:
    """A listing's objects and its folders over its pages (``delimited``: one level only), at most ``max_pages`` (past
    them: CapReached)."""
    contents: list[Mapping[str, Any]] = []
    folders: list[str] = []
    token = None
    for _ in range(max_pages):
        more = {'ContinuationToken': token} if token else {}
        if delimited:
            more['Delimiter'] = '/'
        response = s3.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=PAGE, **more)
        contents += response.get('Contents', [])
        folders += [str(entry['Prefix']) for entry in response.get('CommonPrefixes', [])]
        if response.get('IsTruncated') is not True:  # S3 answers a bool: anything else is no further page
            return contents, folders
        token = response.get('NextContinuationToken')
    raise CapReached(f'more than {max_pages} pages of the import files')

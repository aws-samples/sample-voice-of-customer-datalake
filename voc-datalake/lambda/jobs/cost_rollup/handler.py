"""voc-cost-rollup: the daily rollup of the ``bedrock_usage`` lines into cost rows (docs/multi-workspace.md, "Cost
per workspace", slice B; the rows: shared/platform_costs.py).

Two ways in:

- ``{"mode": "scheduled"}``, the 02:15 UTC tick: yesterday and the day before (``SCHEDULED_DAYS_BACK``), so a line
  that reached CloudWatch late is counted by the second run.
- ``{"days": ["YYYY-MM-DD", ...]}``, a manual backfill (an async invoke by an operator): each day over, at most
  ``MAX_DAYS_BACK`` days back (the Lambda log groups keep 30 days).

Each day is read with CloudWatch Logs Insights over the deployment's ``voc-*`` Lambda log groups and the
product-document extractor's (8.00.00, ``SYSTEM_EXTRA_LOG_GROUPS``), listed as the System logs search lists them
(shared/system_log_sources.py ``discover``), less those created after the day's end (Insights refuses a query whose end is before a named group's creation, MalformedQueryException, which failed the
whole day; such a group holds nothing of the day), ``GROUPS_PER_QUERY`` groups a query and
``QUERIES_AT_ONCE`` queries at a time, each ``filter @timestamp`` in the day to the millisecond, then ``filter
message="bedrock_usage" and ispresent(model_id) and ispresent(operation) | stats …`` by workspace, model id and
service tier (``day_query``), the batches' rows summed. A day is written only when every one of its queries
completed under Insights' result cap; otherwise nothing of it is written and the run raises once the other days are
done (no async retry: the next tick or a backfill reruns it). A query still running past ``POLL_BUDGET_SECONDS`` is
stopped; a day whose read or write AWS refuses is recorded as failed with the error's code, and the others still run.

Then one whole-item PutItem per row and day (no ADD anywhere, so a rerun overwrites it): ``WS#{ws}#COST`` through the
workspace layer for each workspace that is active (``WorkspaceStatusCheck``), ``DEPLOYMENT#COST`` and
``UNATTRIBUTED#COST``. A workspace that is not active (deleting, deleted, or never was) gets no row: its calls are
added to ``DEPLOYMENT#COST``'s ``deleted_workspaces``, unless its own row of the day is still there (written while it
was active, kept until its hard delete sweeps it, and kept for good when the delete is cancelled), which counts it
already (8.00.00: one GetItem of that row; until then a day rolled up again during a delete's fence was counted twice). Each model's cost comes from shared/model_prices.py (None while
unpriced: its tokens are counted, the row is incomplete). The job calls no model.

(8.00.00) A model with a long-context tier is priced by call (shared/model_prices.py, "LONG CONTEXT"): while some
model's tier names a threshold (Haiku 5.5's: prompts over 100,000 tokens, from its Amazon Bedrock model card), each day
is read twice, every call and then only the calls past their model's threshold (``past_threshold_filter``, line by
line), the second part priced at the tier's figures and the rest at the standard ones; the two reads disagreeing fails
the day. A tier with no threshold (none today) needs no second read: every call of it is long-context.

Env: ``AGGREGATES_TABLE``, ``WORKSPACES_TABLE``, ``SYSTEM_LOG_GROUP_PATTERN``, ``SYSTEM_EXTRA_LOG_GROUPS``.
"""
from __future__ import annotations

import os
import re
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from functools import cache
from itertools import product
from typing import Any, Final

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from jobs.cost_rollup import days_left
from shared import usage_meter
from shared.aws import get_dynamodb_resource
from shared.exceptions import ConfigurationError
from shared.invocation_cost import instrumented_handler
from shared.logging import logger, metrics
from shared.migration_freeze import deployment_frozen
from shared.model_prices import INPUT_FIELDS, PRICE_LIST, PriceList, estimated_usd, is_estimate
from shared.platform_costs import (
    COST_ROW_SCHEMA,
    COUNT_FIELDS,
    DEPLOYMENT_COST_PARTITION,
    UNATTRIBUTED_COST_PARTITION,
    cost_partition,
)
from shared.scheduled_runs import recorded_run
from shared.system_log_sources import PATTERN_ENV, SOURCE_LAMBDA, LogGroupPattern, LogSources, LogTarget, discover
from shared.system_logs import (
    ROW_LIMIT,
    aws_error_code,
    log_group_batches,
    poll,
    result_row,
    start_queries,
    stop_queries,
)
from shared.usage_meter import DEPLOYMENT, UNATTRIBUTED
from shared.warm_init import warm_at_init
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, WorkspaceStatusCheck, scope_from_message, ws_table

AGGREGATES_TABLE, WORKSPACES_TABLE = (os.environ.get(name, '') for name in ('AGGREGATES_TABLE', 'WORKSPACES_TABLE'))
#: The scheduled run's days, as days back from today (UTC).
SCHEDULED_DAYS_BACK: Final = (1, 2)
#: The furthest back a backfill reaches: the Lambda log groups keep 30 days (lib/utils/log-retention.ts).
MAX_DAYS_BACK: Final = 29
#: Insights queries running at once (the account allows 30; the System logs search shares them) and how long a
#: round of them may take.
QUERIES_AT_ONCE: Final = 4
POLL_BUDGET_SECONDS: Final = 240.0
#: The end of the invocation no round polls into (the writes and the outcome's log line come after it).
RESERVE_SECONDS: Final = 60.0
SECONDS_PER_DAY: Final = 86400
#: What a day's query keeps: the usage line itself (its message, and the fields only it carries), never a line that
#: merely mentions it.
USAGE_FILTER: Final = (f'message = "{usage_meter.USAGE_LINE}" and ispresent(model_id) and ispresent(operation)')
#: What it counts, by workspace, model and tier (``ROW_LIMIT`` rows at most; a day that reaches it is not written).
_STATS: Final = ('stats count(*) as calls, sum(input_tokens) as input_tokens, sum(output_tokens) as output_tokens, '
                 'sum(cache_read_tokens) as cache_read_tokens, sum(cache_write_tokens) as cache_write_tokens '
                 f'by workspace_id, model_id, service_tier | limit {ROW_LIMIT}')


def day_query(start_ms: int, end_ms: int, past_filter: str = '') -> str:
    """The query of the day ``[start_ms, end_ms)``: the window filtered to the millisecond, whatever Insights rounds
    the query's own start and end to. Only integers go in: each bound passes through ``int`` (its callers hand it
    epoch milliseconds), so no text from an event or a request reaches the query. (8.00.00) ``past_filter``
    (``past_threshold_filter``): only the lines it keeps, the calls past their model's long-context threshold."""
    usage = f'{USAGE_FILTER} and ({past_filter})' if past_filter else USAGE_FILTER
    return f'filter @timestamp >= {int(start_ms)} and @timestamp < {int(end_ms)} | filter {usage} | {_STATS}'


#: A model id as it may go into a query (Bedrock's ids, inference profiles and ARNs: no quote, no space).
_QUERY_MODEL_ID: Final = re.compile(r'[A-Za-z0-9._:/-]{1,200}\Z')


def _input_over(threshold: int) -> str:
    """(8.00.00) A line whose input (shared/model_prices.py ``call_input_tokens``: the sum of ``INPUT_FIELDS``, an
    absent one 0) exceeds ``threshold``. Insights' arithmetic on an absent field gives no value, which no comparison
    keeps, so a line without a cache count would never be kept however large its input: each combination of the
    fields present is its own clause (``ispresent``), summing those alone. Every writer today logs all three
    (shared/usage_meter.py, the stream's and the extractor's mirrors); a line of another writer or release may not."""
    clauses = []
    for presence in product((True, False), repeat=len(INPUT_FIELDS)):
        fields = list(zip(INPUT_FIELDS, presence, strict=True))
        present = [name for name, here in fields if here]
        if not present:
            continue  # (no count at all: an input of 0, never over a threshold)
        checks = [f'{"" if here else "not "}ispresent({name})' for name, here in fields]
        clauses.append(f'({" and ".join(checks)} and ({" + ".join(present)}) > {int(threshold)})')
    return f'({" or ".join(clauses)})'


def past_threshold_filter(price_list: PriceList) -> str:
    """(8.00.00) What keeps a day's calls past their model's long-context threshold, line by line
    (shared/model_prices.py ``past_threshold``: a call's input over the threshold, exactly the threshold standard):
    one clause per model whose tier names a threshold (today Haiku 5.5's, 100,000), '' when none does (then no second
    query runs). The ids and the thresholds are the price list's own, checked before they go in."""
    clauses = []
    for model_id, tier in sorted(price_list.long_context.items()):
        if tier.from_tokens is None:
            continue
        if not _QUERY_MODEL_ID.fullmatch(model_id):
            raise ConfigurationError('a long-context model id cannot go into a log query')
        clauses.append(f'(model_id = "{model_id}" and {_input_over(tier.from_tokens)})')
    return ' or '.join(clauses)


#: A stored dollar figure's precision.
_STORED_USD_STEP: Final = Decimal('0.000000001')

#: (model id as sent, service tier) -> the counts of COUNT_FIELDS.
Usage = dict[tuple[str, str], dict[str, int]]


class IncompleteDay(Exception):
    """A day's queries did not all complete under the result cap: nothing of the day is written."""


class RollupIncomplete(RuntimeError):
    """At least one day of the run was not written (``days``: each with its reason)."""


@dataclass(frozen=True)
class Rollup:
    """What a run reaches, injected: the Logs client, voc-aggregates (a boto3 Table), the workspaces' status check,
    the clock (UTC), the migration's freeze read, and the polling's own clock and sleep."""

    logs: Any
    aggregates: Any
    is_active: Callable[[WorkspaceScope], bool]
    now: Callable[[], datetime]
    #: Whether the migration's freeze is set (shared/migration_freeze.py ``deployment_frozen``); a read that fails
    #: raises. The freeze alone, never the cut-over's mark (7.581.00): ``handle_event`` says why.
    frozen: Callable[[], bool]
    monotonic: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep
    price_list: PriceList = PRICE_LIST
    poll_budget: float = POLL_BUDGET_SECONDS
    #: Seconds left of the invocation (the Lambda context's); a round never polls into ``RESERVE_SECONDS``.
    remaining: Callable[[], float] = field(default=lambda: float('inf'))

    def round_budget(self) -> float:
        """How long the next round of queries may poll: the budget, or what is left before the reserve."""
        return min(self.poll_budget, self.remaining() - RESERVE_SECONDS)


# ── Which days ────────────────────────────────────────────────────────────────────────────────────────────────

def days_to_roll_up(event: Mapping[str, Any], today: date) -> list[date]:
    """The scheduled run's days, or a backfill's (``days``): each a date over (before today) and at most
    ``MAX_DAYS_BACK`` days back, without repeats. ValueError for anything else (nothing is run)."""
    if 'days' not in event:
        return [today - timedelta(days=back) for back in SCHEDULED_DAYS_BACK]
    raw = event['days']
    if not isinstance(raw, list) or not raw or len(raw) > MAX_DAYS_BACK:
        raise ValueError(f'days must list 1 to {MAX_DAYS_BACK} dates')
    days: list[date] = []
    for value in raw:
        day = date.fromisoformat(str(value))
        if not 1 <= (today - day).days <= MAX_DAYS_BACK:
            raise ValueError(f'each day must be over and at most {MAX_DAYS_BACK} days back')
        if day not in days:
            days.append(day)
    return days


def lambda_log_groups(logs: Any) -> list[LogTarget]:
    """The deployment's ``voc-*`` Lambda log groups (``SYSTEM_LOG_GROUP_PATTERN``) and (8.00.00) the app's own Lambdas'
    whose group CloudFormation named (``SYSTEM_EXTRA_LOG_GROUPS``: the product-document extractor's, VocCoreStack's),
    listed as the System logs search lists them, each with its creation time; ConfigurationError when the pattern is
    not set."""
    pattern = LogGroupPattern.parse(os.environ.get(PATTERN_ENV, ''))
    if pattern is None:
        raise ConfigurationError('The cost rollup has no log group pattern')
    sources = LogSources(lambdas=pattern, extras=LogSources.from_env().extras)
    return [target for target in discover(logs, sources) if target.source == SOURCE_LAMBDA]


def groups_of_day(groups: list[LogTarget], end_ms: int) -> list[str]:
    """The names of ``groups`` created before ``end_ms``, the window's exclusive end (a group listed without a creation
    time is kept). Insights refuses a query whose end is before a named group's creation; a group created at the end or
    later holds no line of the window but one logged in the moments before the group existed (the stacks create every
    group at deploy, before its function runs)."""
    return [group.name for group in groups if group.created_ms is None or group.created_ms < end_ms]


# ── Reading a day ─────────────────────────────────────────────────────────────────────────────────────────────

def _epoch(day: date) -> int:
    return int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp())


def query_day(rollup: Rollup, groups: list[LogTarget], day: date, past_filter: str = '') -> list[dict[str, str]]:
    """Every result row of ``day`` over the ``groups`` that existed by its end (``groups_of_day``; none: no rows):
    ``QUERIES_AT_ONCE`` queries a round, each round polled for at most the budget. IncompleteDay when a query fails,
    runs past the budget (it is stopped) or reaches the cap. (8.00.00) ``past_filter``: of the lines it keeps only
    (``day_query``)."""
    start = _epoch(day)
    end = start + SECONDS_PER_DAY
    query = day_query(start * 1000, end * 1000, past_filter)
    batches = list(log_group_batches(groups_of_day(groups, end * 1000)))
    rows: list[dict[str, str]] = []
    for first in range(0, len(batches), QUERIES_AT_ONCE):
        budget = rollup.round_budget()
        if budget <= 0:
            raise IncompleteDay('the invocation ran out of time')
        plan = [(batch, query) for batch in batches[first:first + QUERIES_AT_ONCE]]
        try:
            ids = start_queries(rollup.logs, plan, start, end)
            status, answers = poll(rollup.logs, ids, budget, rollup.sleep, rollup.monotonic)
        except (ClientError, BotoCoreError) as error:
            # Every query of the round is stopped first (shared/system_logs.py); the AWS text stays out of the row.
            raise IncompleteDay(f'the log search failed ({aws_error_code(error)})') from error
        if status == 'running':
            stop_queries(rollup.logs, ids)
            raise IncompleteDay('a query ran past its time budget')
        if status != 'complete':
            raise IncompleteDay('a query failed')
        for answer in answers:
            results = answer.get('results') or []
            if len(results) >= ROW_LIMIT:
                raise IncompleteDay('a query reached the result cap')
            rows.extend(result_row(fields) for fields in results)
    return rows


def _number(text: object) -> int:
    """A stats value: a whole, non-negative number ('' is 0, an absent sum); ValueError for anything else."""
    if text in (None, ''):
        return 0
    try:
        value = Decimal(str(text))
    except InvalidOperation as error:
        raise ValueError('a usage count is not a number') from error
    if not value.is_finite() or value < 0 or value != value.to_integral_value():
        raise ValueError('a usage count is not a whole non-negative number')
    return int(value)


def usage_by_attribution(rows: Iterable[Mapping[str, str]]) -> dict[str, Usage]:
    """The rows summed by what each is counted to (its ``workspace_id``; none: ``UNATTRIBUTED``), model and tier."""
    summed: dict[str, Usage] = {}
    for row in rows:
        attribution = row.get('workspace_id') or UNATTRIBUTED
        key = (row.get('model_id') or '', row.get('service_tier') or '')
        counts = summed.setdefault(attribution, {}).setdefault(key, dict.fromkeys(COUNT_FIELDS, 0))
        for name in COUNT_FIELDS:
            counts[name] += _number(row.get(name))
    return summed


# ── The rows ──────────────────────────────────────────────────────────────────────────────────────────────────

def _merge(target: Usage, more: Usage) -> None:
    for key, counts in more.items():
        into = target.setdefault(key, dict.fromkeys(COUNT_FIELDS, 0))
        for name in COUNT_FIELDS:
            into[name] += counts[name]


def priced(usage: Usage, price_list: PriceList, past: Usage | None = None) -> dict[str, Any]:
    """``by_model``, ``totals``, ``estimated_usd`` (the priced models' sum; None when none is priced), ``complete``
    and ``unpriced_models`` of one row's usage. An imported model's line is ``complete: false`` and so is its row: its
    figure is the registry's estimate, not what Custom Model Import bills (``model_prices.is_estimate``). (8.00.00)
    ``past``: of ``usage``, the calls past their model's long-context threshold, read line by line
    (``past_threshold_filter``; None: not read, no model's threshold is known), priced at its tier's figures
    (``estimated_usd``); one ``by_model`` entry per model and tier all the same."""
    by_model: list[dict[str, Any]] = []
    totals = dict.fromkeys(COUNT_FIELDS, 0)
    usd: Decimal | None = None
    unpriced: set[str] = set()
    estimates = False
    for (model_id, tier), counts in sorted(usage.items()):
        cost = estimated_usd(model_id, tier, counts, price_list,
                             past=None if past is None else past.get((model_id, tier), {}))
        stored = None if cost is None else cost.quantize(_STORED_USD_STEP)
        estimate = is_estimate(model_id)
        estimates = estimates or estimate
        by_model.append({'model_id': model_id, 'service_tier': tier, **counts, 'estimated_usd': stored,
                         **({'complete': False} if estimate else {})})
        for name in COUNT_FIELDS:
            totals[name] += counts[name]
        if stored is None:
            unpriced.add(model_id)
        else:
            usd = stored if usd is None else usd + stored
    return {'by_model': by_model, 'totals': totals, 'estimated_usd': usd, 'complete': not unpriced and not estimates,
            'unpriced_models': sorted(unpriced)}


def _item(partition: str, attribution: str, day: date, part: Mapping[str, Any], rollup: Rollup,
          rolled_up_at: str) -> dict[str, Any]:
    return {'pk': partition, 'sk': day.isoformat(), 'schema': COST_ROW_SCHEMA, 'workspace_id': attribution, **part,
            'price_as_of': rollup.price_list.as_of, 'rolled_up_at': rolled_up_at}


def _workspace_scope(attribution: str) -> WorkspaceScope | None:
    """The scope a usage line's ``workspace_id`` names (the line's own field, written by shared/usage_meter.py from
    a resolved scope), or None when it names none."""
    try:
        return scope_from_message({WORKSPACE_FIELD: attribution})
    except ValueError:
        return None


def _counted_in_own_row(rollup: Rollup, scope: WorkspaceScope, day: date) -> bool:
    """Whether a workspace that is no longer active still has its own row of ``day`` (one GetItem through the
    workspace layer; a read that fails raises, failing the day): its calls are counted there, not again."""
    key = {'pk': cost_partition(scope), 'sk': day.isoformat()}
    return 'Item' in ws_table(scope, rollup.aggregates).get_item(key)


@dataclass
class _Part:
    """One row's usage and, when the day was ``split``, its calls past their long-context threshold (``priced``)."""

    split: bool
    usage: Usage = field(default_factory=dict)
    past: Usage = field(default_factory=dict)

    def add(self, usage: Usage, past: Usage) -> None:
        _merge(self.usage, usage)
        _merge(self.past, past)

    def row_part(self, price_list: PriceList) -> dict[str, Any]:
        return priced(self.usage, price_list, self.past if self.split else None)


def _past_counted_in(by_attribution: Mapping[str, Usage], past_by: Mapping[str, Usage]) -> None:
    """(8.00.00) IncompleteDay when the day's read of the calls past a threshold counts more of a model than its read
    of every call (a line that reached the logs between the two reads): nothing of the day is written, a rerun reads
    both again."""
    for attribution, usage in past_by.items():
        for key, counts in usage.items():
            whole = by_attribution.get(attribution, {}).get(key, {})
            if any(counts[name] > whole.get(name, 0) for name in COUNT_FIELDS):
                raise IncompleteDay('the two reads of the day disagree')


def _read_day(rollup: Rollup, groups: list[LogTarget], day: date) -> tuple[dict[str, Usage], dict[str, Usage], bool]:
    """The day's usage by attribution, (8.00.00) the part of it past a long-context threshold (a second read, only
    while some model's threshold is known: ``past_threshold_filter``), and whether that read ran."""
    past_filter = past_threshold_filter(rollup.price_list)
    try:
        by_attribution = usage_by_attribution(query_day(rollup, groups, day))
        past_by = usage_by_attribution(query_day(rollup, groups, day, past_filter)) if past_filter else {}
    except ValueError as error:
        raise IncompleteDay(str(error)) from error
    _past_counted_in(by_attribution, past_by)
    return by_attribution, past_by, bool(past_filter)


def roll_up_day(rollup: Rollup, groups: list[LogTarget], day: date, *, deployment_left: bool = False) -> dict[str, int]:
    """Read ``day`` (``_read_day``), then write its rows; what was written, counted. ``deployment_left`` (the
    migration's freeze): ``DEPLOYMENT#COST`` (with its ``deleted_workspaces``) is not written; the workspaces' and
    ``UNATTRIBUTED#COST`` (the calls no handler named, no branch of the deployment's) are."""
    by_attribution, past_by, split = _read_day(rollup, groups, day)
    rolled_up_at = rollup.now().isoformat()
    deployment, unattributed, deleted = _Part(split), _Part(split), _Part(split)
    deleted_count = 0
    workspaces: list[tuple[WorkspaceScope, _Part]] = []
    for attribution, usage in sorted(by_attribution.items()):
        past = past_by.get(attribution, {})
        if attribution == DEPLOYMENT:
            deployment.add(usage, past)
            continue
        scope = _workspace_scope(attribution) if attribution != UNATTRIBUTED else None
        if scope is None:
            # UNATTRIBUTED, or a value that names no workspace: never counted to a guessed one.
            unattributed.add(usage, past)
        elif rollup.is_active(scope):
            workspaces.append((scope, _Part(split, usage, past)))
        elif _counted_in_own_row(rollup, scope, day):
            logger.info("A workspace that is no longer active is counted in its own row of the day",
                        extra={'workspace_id': scope.ws, 'day': day.isoformat()})
        else:
            deleted.add(usage, past)
            deleted_count += 1
    for scope, own in workspaces:
        ws_table(scope, rollup.aggregates).put_item(
            _item(cost_partition(scope), scope.ws, day, own.row_part(rollup.price_list), rollup, rolled_up_at))
    if (deployment.usage or deleted.usage) and not deployment_left:
        part = deployment.row_part(rollup.price_list)
        if deleted.usage:
            gone = deleted.row_part(rollup.price_list)
            del gone['by_model']
            part['deleted_workspaces'] = {**gone, 'workspaces': deleted_count}
        rollup.aggregates.put_item(Item=_item(DEPLOYMENT_COST_PARTITION, DEPLOYMENT, day, part, rollup, rolled_up_at))
    if unattributed.usage:
        rollup.aggregates.put_item(Item=_item(UNATTRIBUTED_COST_PARTITION, UNATTRIBUTED, day,
                                              unattributed.row_part(rollup.price_list), rollup, rolled_up_at))
    return {'workspaces': len(workspaces), 'deleted_workspaces': deleted_count,
            'deployment': int(bool(deployment.usage or deleted.usage) and not deployment_left),
            'unattributed': int(bool(unattributed.usage))}


def handle_event(event: Mapping[str, Any], rollup: Rollup) -> dict[str, Any]:
    """Roll up each day of the run; RollupIncomplete (after the others are written) when a day could not be. A day
    whose read or write AWS refused is recorded with the error's code only; the outcome line is always logged.

    While the migration's freeze is set (M3's cut-over: docs/multi-workspace.md "The scheduled jobs") the
    deployment's row is left (``CostRollupDeploymentFrozen``); the workspaces' and the unattributed are written.
    Each day so left is recorded (days_left.py, 8.00.00), and the first run that is not frozen rolls them up beside its
    own days, at most ``MAX_DAYS_BACK`` back (the log groups' retention; an older one is dropped and counted,
    ``CostRollupDaysLost``), keeping only those it could not write. A freeze that cannot be read leaves them too,
    then fails the run (RollupIncomplete), never read as not frozen; so does the record that cannot be read or
    written (the run's own days are written all the same).

    The freeze alone, never the cut-over's mark (7.581.00, unlike the other scheduled skips): ``DEPLOYMENT#COST`` is
    kept, a platform row default never reads (scripts/workspaces/migration_families.py), so the move never leaves it
    and the deployment's own calls after the move and the workspaces deleted after it are still counted there. A mark
    read would only add a failure (one that fails leaves the row and fails the run for a value then ignored) and a
    grant the job does not need."""
    today = rollup.now().date()
    days = days_to_roll_up(event, today)
    try:
        left, unread = rollup.frozen(), None
    except (ClientError, BotoCoreError) as error:  # raised below, once the workspaces' rows are written
        left, unread = True, error
    if left and unread is None:
        logger.info("The deployment's cost rows are left: the migration's freeze is set")
        metrics.add_metric(name='CostRollupDeploymentFrozen', unit='Count', value=1)
    recorded, owed, lost, record_unread = _days_left_of_run(rollup, today, left)
    days += [day for day in owed if day not in days]
    written: dict[str, dict[str, int]] = {}
    failed: dict[str, str] = {}
    # (per day, the listed groups created after its end: left out of its queries, ``groups_of_day``)
    left_out: dict[str, int] = {}
    outcome: dict[str, Any] = {'log_groups': None, 'written': written, 'failed': failed, 'groups_left_out': left_out,
                               'deployment_left': left, 'days_owed': [day.isoformat() for day in owed]}
    try:
        groups = lambda_log_groups(rollup.logs)
        outcome['log_groups'] = len(groups)
        for day in days:
            if skipped := len(groups) - len(groups_of_day(groups, (_epoch(day) + SECONDS_PER_DAY) * 1000)):
                left_out[day.isoformat()] = skipped
            try:
                written[day.isoformat()] = roll_up_day(rollup, groups, day, deployment_left=left)
            except IncompleteDay as error:
                failed[day.isoformat()] = str(error)
            except (ClientError, BotoCoreError) as error:
                failed[day.isoformat()] = f'AWS refused a call ({aws_error_code(error)})'
        if unread is not None:
            failed['freeze'] = f"the migration's freeze could not be read ({aws_error_code(unread)})"
        if record_unread is not None:
            failed['days_left'] = f'the days the freeze left could not be read ({aws_error_code(record_unread)})'
        else:
            outcome['days_left'] = _record_days_left(rollup, recorded, days if left else owed, failed, left, lost)
    finally:
        logger.info('cost_rollup', extra=outcome)
    if failed:
        raise RollupIncomplete(f'days not written: {", ".join(sorted(failed))}')
    return outcome


def _days_left_of_run(rollup: Rollup, today: date, left: bool) -> tuple[
        list[date], list[date], list[date], ClientError | BotoCoreError | None]:
    """The days the freeze left as recorded, those this run rolls up again (none while it leaves the deployment's row
    itself), those past the logs' retention, and the record's read error (then nothing of it is owed or written)."""
    try:
        recorded = days_left.read_days_left(rollup.aggregates)
    except (ClientError, BotoCoreError) as error:  # failed below, once the run's own days are written
        return [], [], [], error
    if left:
        return recorded, [], [], None
    owed, lost = days_left.owed_days(recorded, today, MAX_DAYS_BACK)
    return recorded, owed, lost, None


def _record_days_left(rollup: Rollup, recorded: list[date], reached: list[date], failed: dict[str, str], left: bool,
                      lost: list[date]) -> list[str]:
    """Write what is still left: while the deployment's row is left, the record and every day of the run; otherwise
    the owed days it could not write (``reached``: the run's days, or the owed ones). Written only when it changed; a
    write that fails is the run's failure (``failed['days_left']``). Returns the days still left."""
    if left:
        still = set(recorded) | set(reached)
    else:
        days_left.count_lost(lost)
        still = {day for day in reached if day.isoformat() in failed}
    if still != set(recorded):
        try:
            days_left.write_days_left(rollup.aggregates, still, rollup.now().isoformat())
        except (ClientError, BotoCoreError) as error:
            failed['days_left'] = f'the days the freeze left could not be recorded ({aws_error_code(error)})'
    return sorted(day.isoformat() for day in still)


@cache
def _logs_client() -> Any:
    # Standard retries back off on Insights' throttles (10 requests a second each for StartQuery and GetQueryResults).
    return boto3.client('logs', config=Config(retries={'mode': 'standard', 'max_attempts': 5}))


def _rollup(remaining: Callable[[], float]) -> Rollup:
    resource = get_dynamodb_resource()
    # The deployment's and the unattributed rows are no workspace's (shared/platform_costs.py); a workspace's go
    # through ws_table. voc-workspaces: a workspace's META status only (the control plane).
    # voc-workspaces also holds the migration's freeze row (its keys only).
    workspaces = resource.Table(WORKSPACES_TABLE)
    return Rollup(logs=_logs_client(), aggregates=resource.Table(AGGREGATES_TABLE),
                  is_active=WorkspaceStatusCheck(workspaces), now=lambda: datetime.now(UTC),
                  frozen=lambda: deployment_frozen(workspaces), remaining=remaining)


# Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
warm_at_init(get_dynamodb_resource, _logs_client)


@instrumented_handler
def lambda_handler(event: dict, context: Any) -> dict:
    rollup = _rollup(lambda: context.get_remaining_time_in_millis() / 1000)
    # The run is recorded in voc-aggregates before ``handle_event`` reads the freeze, and ended after it, whatever
    # happened (shared/scheduled_runs.py): so the migration sees a rollup already under way when its freeze lands.
    with recorded_run(rollup.aggregates if AGGREGATES_TABLE else None, 'cost_rollup', context, datetime.now(UTC)):
        return handle_event(event, rollup)

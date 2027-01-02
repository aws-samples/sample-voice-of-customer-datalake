"""Agent heartbeat: every 15 minutes, start the autonomous-agent runs that are due.

EventBridge (``rate(15 minutes)``) invokes this Lambda with no payload. For each
enabled, non-archived agent an administrator has not paused (7.52.00) it:

1. heals the run lock — a lock pointing at a finished or missing run is cleared,
   and a run active for longer than ``STALE_RUN_HOURS`` is failed as stale;
2. skips the agent while it has an active run (one active run per agent), when it
   has no owner to run as (7.467.01: ``no_owner``, before any trigger is read; no
   run of it could start, agents_store.start_run), when the month's model calls
   reached ``budget.monthly_call_cap``, or when today's scheduled runs reached
   ``budget.max_scheduled_runs_per_day`` (≤ 2);
3. evaluates every trigger — ``new_reviews`` (reviews in scope processed since the
   agent's ``last_run_cursor``, read from the feedback date GSI, with a cooldown
   after the last run), ``schedule`` (12h / 24h / cron in the trigger's time zone)
   and ``threshold`` (N reviews of one category or subcategory since the last
   heartbeat-started run, from the aggregator's ``METRIC#daily_category#`` and
   ``METRIC#daily_subcategory#`` counters; with ``scope.sources``, 8.00.00, the bucket's per-source counters
   summed over the scope's sources, ``agents/heartbeat/sourced_threshold.py``);
4. starts a run for the first due trigger through ``shared.agents_store`` — the
   lock and the daily counter are taken in the same transaction as the run write,
   so overlapping ticks cannot double-start — then the ``voc-agent-run`` execution.

Manual "Run now" runs (agents API) are not counted against the daily cap.

An engineering agent (7.47.00, ``agents/heartbeat/engineering.py``) runs its engineering flow through
voc-engineering-start instead: its ``new_reviews`` counts only in-scope reviews of its kind (``feedback_type`` ``bug`` or
``feature_request``) and its runs carry up to 50 of their ids (ids, top category and count, never text); a
``threshold`` that fires with none of its kind in the window skips (``no_bug_reports``, ``no_feature_requests``); a
``schedule`` goes ahead with what it finds; its ``github_issue`` trigger starts one run per issue, ever
(``agents/heartbeat/issues.py``). Its lock is held while the engineering run is live, read from that run's ``META``.

Bundled as ``handler.py`` + ``shared/`` (like the category-reprocess worker), so it
imports ``shared.*`` from the asset root; tests import it as
``agents.heartbeat.handler``.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import BotoCoreError, ClientError

from agents.heartbeat import engineering, issues
from agents.heartbeat import sourced_threshold as sourced
from shared import agents_on, usage_meter, workflow_schema
from shared import agents_store as store
from shared import engineering_agent_runs as eng_runs
from shared.agent_runs_scope import runs_workspace
from shared.api import get_raw_categories_config
from shared.aws import get_dynamodb_resource
from shared.engineering_runs_scope import engineering_runs_in_scope
from shared.engineering_scope import scope_of, use_scope
from shared.exceptions import ApiError
from shared.feedback_types import FEEDBACK_TYPE_KEY
from shared.indexes import FEEDBACK_BY_DATE_INDEX
from shared.invocation_cost import instrumented_handler
from shared.item_filters import NO_ITEM_FILTERS
from shared.logging import logger, metrics
from shared.metric_keys import CATEGORY_PREFIX, SUBCATEGORY_PREFIX
from shared.migration_freeze import deployment_frozen
from shared.migration_mark import (
    BranchClosed,
    branch_closed_because,
    branch_skip,
    deployment_branch_closed,
    marked_workspace,
)
from shared.request_workspace import is_current_member, is_live_workspace
from shared.review_quotes import REVIEW_TEXT_FIELDS
from shared.scheduled_runs import recorded_run
from shared.scoped_query import SortRange, query_partition
from shared.timestamps import parse_iso
from shared.warm_init import warm_at_init
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, date_pk, metric_pk, scope_from_message

FEEDBACK_TABLE = os.environ.get('FEEDBACK_TABLE', '')
AGGREGATES_TABLE = os.environ.get('AGGREGATES_TABLE', '')
# voc-workspaces: the migration's freeze row and the cut-over's mark only (``_deployment_frozen``).
WORKSPACES_TABLE = os.environ.get('WORKSPACES_TABLE', '')

STALE_RUN_HOURS: Final = 24
# A cursor older than this is clamped: the heartbeat never walks more history.
MAX_NEW_REVIEW_DAYS: Final = 30
# Per agent, per tick: the most counter partitions a threshold trigger may read.
MAX_THRESHOLD_BUCKETS: Final = 200
# Stop starting work with this much of the invocation left.
TIME_RESERVE_MS: Final = 20_000
# (7.617.00) A registry row is rested only once its `since` is older than this before the tick's start: the Agents API
# puts the row before the agent's own write (shared/agents_store.py `_mark_on`), so a tick that listed the workspace's
# agents before that write landed saw none on; one tick's interval later its row is walked again, the agent on.
REST_AFTER: Final = timedelta(minutes=15)
# (7.617.00) A workspace's status that could not be read before its pass: that workspace fails for this tick, counted.
WORKSPACE_STATUS_UNREAD: Final = "The workspace's status could not be read"
# EventBridge ticks are ~15 min apart, not exactly: a 12h schedule may fire this early.
SCHEDULE_TOLERANCE: Final = timedelta(minutes=7, seconds=30)
# A cron minute missed by a failed tick is still honoured this long afterwards.
CRON_LOOKBACK: Final = timedelta(hours=3)
EVERY_PERIODS: Final = {'12h': timedelta(hours=12), '24h': timedelta(hours=24)}


@dataclass
class Decision:
    """The trigger that fired (None when nothing is due) and the agent state to record; for an engineering agent,
    what its run starts from (``issue``, ``feedback``) or why it does not (``skip``)."""

    trigger: str | None = None
    detail: dict[str, Any] = field(default_factory=dict)
    agent_sets: dict[str, Any] = field(default_factory=dict)
    issue: eng_runs.IssueRef | None = None
    #: The claim the issue's run takes (7.50.00): its trigger's stage, ``act`` or ``triage``.
    issue_stage: str = store.ISSUE_STAGE_ACT
    feedback: eng_runs.Feedback | None = None
    skip: str | None = None


# --------------------------------------------------------------------------
# Pure trigger rules.
# --------------------------------------------------------------------------

def cooldown_elapsed(trigger: Mapping[str, Any], agent: Mapping[str, Any], now: datetime) -> bool:
    last = parse_iso(agent.get('last_run_at'))
    hours = int(store.plain(trigger.get('cooldown_hours')) or 0)
    return last is None or now - last >= timedelta(hours=hours)


def schedule_due(trigger: Mapping[str, Any], agent: Mapping[str, Any], now: datetime) -> bool:
    """True when a 12h/24h period has elapsed, or a cron minute passed since the last fire."""
    last_fired = parse_iso(agent.get('last_schedule_fired_at'))
    created = parse_iso(agent.get('created_at')) or now
    every = trigger.get('every')
    if every in EVERY_PERIODS:
        anchor = last_fired or created
        return now - anchor >= EVERY_PERIODS[every] - SCHEDULE_TOLERANCE
    if every != 'cron':
        return False
    try:
        spec = store.parse_cron(trigger.get('cron'))
    except ValueError:
        logger.warning('Agent has an unreadable cron trigger', extra={'agent_id': agent.get('agent_id')})
        return False
    zone = store.resolve_timezone(trigger.get('timezone'))
    floor = max(filter(None, [last_fired, created, now - CRON_LOOKBACK]))
    minute = now.replace(second=0, microsecond=0)
    while minute > floor:
        if spec.matches(minute.astimezone(zone)):
            return True
        minute -= timedelta(minutes=1)
    return False


def threshold_buckets(per: str, scope: Mapping[str, Any], categories_config: list[dict]) -> list[str]:
    """Counter partitions a threshold watches: ``cat`` or ``cat#sub`` keys, capped."""
    configured = {c['name']: c for c in categories_config if isinstance(c.get('name'), str)}
    categories = list(configured) if scope.get('all') is True else list(scope.get('categories') or [])
    explicit_subs = [f"{s['category']}#{s['name']}" for s in scope.get('subcategories') or []
                     if isinstance(s, Mapping) and isinstance(s.get('category'), str) and isinstance(s.get('name'), str)]
    if per == 'category':
        buckets = categories + explicit_subs
    else:
        buckets = [f'{name}#{sub}' for name in categories for sub in store.subcategory_names(configured.get(name, {}))]
        buckets += explicit_subs
    return list(dict.fromkeys(buckets))[:MAX_THRESHOLD_BUCKETS]


def bucket_pk(bucket: str, workspace: WorkspaceScope | None = None) -> str:
    """The aggregator's daily counter partition of ``bucket`` (``cat`` or ``cat#sub``): the deployment's
    ``METRIC#daily_category#…``, or the workspace's ``WS#{ws}#METRIC#daily_category#…`` (shared/ws_repo.py
    ``metric_pk``)."""
    category, _, subcategory = bucket.partition('#')
    if workspace is not None:
        return (metric_pk(workspace, 'daily_subcategory', category, subcategory) if subcategory
                else metric_pk(workspace, 'daily_category', category))
    return f'{SUBCATEGORY_PREFIX}{category}#{subcategory}' if subcategory else f'{CATEGORY_PREFIX}{category}'


def count_since_baseline(daily: Mapping[str, int], since_day: str | None, baseline: int) -> int:
    """Reviews counted after the baseline: whole days after ``since_day``, plus that day's growth."""
    total = 0
    for day, count in daily.items():
        if since_day is None or day > since_day:
            total += count
        elif day == since_day:
            total += max(count - baseline, 0)
    return total


def _window_first_day(trigger: Mapping[str, Any], now: datetime) -> str:
    days = int(store.plain(trigger.get('window_days')) or 7)
    return (now - timedelta(days=days - 1)).strftime('%Y-%m-%d')


# --------------------------------------------------------------------------
# Reads.
# --------------------------------------------------------------------------

def _counted(scope: Mapping[str, Any], item: Mapping[str, Any], feedback_type: str | None) -> bool:
    """In scope, a customer's (never the VoC app's own micro-feedback, shared/item_filters.py), and (for an engineering
    agent) of its kind."""
    if not store.item_in_scope(scope, item) or not NO_ITEM_FILTERS.admits(item):
        return False
    dimensions = item.get('dimensions')
    return feedback_type is None or (isinstance(dimensions, Mapping) and dimensions.get(FEEDBACK_TYPE_KEY) == feedback_type)


def walk_reviews(feedback_table: Any, scope: Mapping[str, Any], since: datetime, now: datetime, needed: int, *,
                 feedback_type: str | None = None, workspace: WorkspaceScope | None = None) -> tuple[int, list[dict]]:
    """Reviews in scope (of ``feedback_type``, when given) processed after ``since``, counted until ``needed``, and
    the first ``eng_runs.MAX_FEEDBACK_IDS`` of them (their id and category: what an engineering run carries)."""
    since = max(since, now - timedelta(days=MAX_NEW_REVIEW_DAYS))
    cursor_key = store.iso(since)
    count, kept = 0, []
    # (only what the scope and the kind read: an agent's source scope its sources, an engineering agent its ids and,
    # 8.00.00, the texts its run keeps the sentence hashes of, never the texts themselves)
    texts = {f'#text{n}': field for n, field in enumerate(REVIEW_TEXT_FIELDS)}   # (``text`` is a reserved word)
    fields = ['category', 'subcategory', 'tags', *(['source_platform'] if scope.get('sources') else []),
              *(['feedback_id', '#dims', *texts] if feedback_type else [])]
    for day in store.iter_days(since.strftime('%Y-%m-%d'), now.strftime('%Y-%m-%d')):
        partition = f'DATE#{day}' if workspace is None else date_pk(workspace, day)
        kwargs: dict[str, Any] = {'IndexName': FEEDBACK_BY_DATE_INDEX, 'ProjectionExpression': ', '.join(fields)}
        if feedback_type:
            kwargs['ExpressionAttributeNames'] = {'#dims': 'dimensions', **texts}
        while True:
            page = query_partition(workspace, feedback_table, 'gsi1pk', partition,
                                   sort=SortRange('gsi1sk', 'gt', cursor_key), **kwargs)
            for item in page.get('Items', []):
                if _counted(scope, item, feedback_type):
                    count += 1
                    if len(kept) < eng_runs.MAX_FEEDBACK_IDS:
                        kept.append(item)
            if count >= needed:
                return count, kept
            if not page.get('LastEvaluatedKey'):
                break
            kwargs['ExclusiveStartKey'] = page['LastEvaluatedKey']
    return count, kept


def _since_cursor(cursor: object, now: datetime) -> datetime:
    return parse_iso(cursor) or now - timedelta(days=1)


def count_new_reviews(feedback_table: Any, scope: Mapping[str, Any], cursor: object, now: datetime,
                      needed: int, workspace: WorkspaceScope | None = None) -> int:
    """Reviews in scope processed after ``cursor`` (stops counting at ``needed``), in ``workspace``'s keys."""
    return walk_reviews(feedback_table, scope, _since_cursor(cursor, now), now, needed, workspace=workspace)[0]


def daily_counts(aggregates_table: Any, pk: str, first_day: str, last_day: str,
                 workspace: WorkspaceScope | None = None) -> dict[str, int]:
    """``{YYYY-MM-DD: count}`` of one aggregator counter partition over a window (``pk`` in ``workspace``'s keys:
    the deployment's query as before, a workspace's through its view)."""
    if workspace is None:
        page = aggregates_table.query(
            KeyConditionExpression=Key('pk').eq(pk) & Key('sk').between(first_day, last_day),
            FilterExpression=Attr('count').exists(),
        )
    else:
        page = query_partition(workspace, aggregates_table, 'pk', pk,
                               sort=SortRange('sk', 'between', first_day, last_day),
                               FilterExpression='attribute_exists(#count)', ExpressionAttributeNames={'#count': 'count'})
    counts: dict[str, int] = {}
    for item in page.get('Items', []):
        value = item.get('count')
        if isinstance(value, Decimal | int) and not isinstance(value, bool):
            counts[str(item['sk'])] = int(value)
    return counts


# --------------------------------------------------------------------------
# Evaluation.
# --------------------------------------------------------------------------

@dataclass
class Context:
    feedback_table: Any
    aggregates_table: Any
    categories_config: list[dict]
    now: datetime
    #: The invocation's remaining time (Lambda's): an engineering start needs ``engineering.TIME_NEEDED_MS`` of it.
    remaining_ms: Callable[[], int] = field(default=lambda: 900_000, compare=False, repr=False)
    #: The connections an enabled Issue triage agent watches this tick (7.50.00, ``issues.triage_connections``): there
    #: an act trigger's ``requires_triage`` reads the issue's trusted triage row.
    triage_connections: frozenset[str] = frozenset()
    #: The scope this pass of the tick wakes (3g3-r2b): None, the deployment's; or default's workspace
    #: (shared/agent_runs_scope.py ``runs_workspace``), whose triggers read its own feedback and counters.
    workspace: WorkspaceScope | None = None


def _threshold(trigger: Mapping[str, Any], agent: Mapping[str, Any], ctx: Context,
               decision: Decision) -> dict[str, Any] | None:
    """Detail when one bucket crossed ``count``; records today's counts as the next baseline. With ``scope.sources``
    (8.00.00) a bucket is its category's or subcategory's per-source counters summed over the scope's sources
    (agents/heartbeat/sourced_threshold.py), and a fire says when they are not whole for the days it counted."""
    today = ctx.now.strftime('%Y-%m-%d')
    first_day = _window_first_day(trigger, ctx.now)
    # Before the first heartbeat-started run, count from the agent's creation day,
    # never the whole window of history it was created into.
    since_day = agent.get('threshold_since')
    if not isinstance(since_day, str):
        created = parse_iso(agent.get('created_at'))
        since_day = created.strftime('%Y-%m-%d') if created else None
    baselines = store.plain(agent.get('threshold_baseline') or {})
    needed = int(store.plain(trigger.get('count')) or 1)
    fired = None
    today_counts: dict[str, int] = dict(decision.agent_sets.get('threshold_baseline') or {})
    reads = _threshold_reads(trigger, agent, ctx, first_day, today)
    for bucket in reads.buckets:
        daily = reads.daily(bucket)
        if daily.get(today):
            today_counts[bucket] = daily[today]
        baseline = int(baselines.get(bucket, 0)) if isinstance(baselines, Mapping) else 0
        seen = count_since_baseline(daily, since_day, baseline)
        if fired is None and seen >= needed:
            fired = {'bucket': bucket, 'count': seen}
    decision.agent_sets.update({'threshold_since': today, 'threshold_baseline': today_counts})
    if fired is not None and reads.sources:
        fired.update(_sourced_detail(reads, ctx, sourced.first_counted_day(first_day, since_day), agent))
    return fired


@dataclass(frozen=True)
class _ThresholdReads:
    """The buckets a threshold reads this tick, how one bucket's daily counts are read, the scope's sources (none:
    the counters of every source) and the buckets left unread past ``sourced.MAX_SOURCED_READS``."""

    buckets: list[str]
    daily: Callable[[str], Mapping[str, int]]
    sources: list[str] = field(default_factory=list)
    unread: int = 0


def _threshold_reads(trigger: Mapping[str, Any], agent: Mapping[str, Any], ctx: Context, first_day: str,
                     today: str) -> _ThresholdReads:
    """Without sources, each bucket's own counter (as before 8.00.00); with them, each bucket's per-source counters
    (a category's per source and label, a subcategory's per source), capped."""
    scope = agent.get('scope') or {}
    buckets = threshold_buckets(str(trigger.get('per')), scope, ctx.categories_config)
    sources = sourced.scope_sources(scope)

    def read(pk: str) -> dict[str, int]:
        return daily_counts(ctx.aggregates_table, pk, first_day, today, ctx.workspace)

    if not sources:
        return _ThresholdReads(buckets, lambda bucket: read(bucket_pk(bucket, ctx.workspace)))
    kept, unread = sourced.capped(buckets, sources)
    if unread:
        logger.warning('Threshold over sources reads its first buckets only',
                       extra={'agent_id': agent.get('agent_id'), 'buckets': len(buckets), 'read': len(kept)})
    return _ThresholdReads(kept, lambda bucket: sourced.summed_daily(read, bucket, sources, ctx.workspace),
                           sources, unread)


def _sourced_detail(reads: _ThresholdReads, ctx: Context, first_counted: str,
                    agent: Mapping[str, Any]) -> dict[str, Any]:
    """What a fire over sources records beside its bucket and count: the sources it summed, the day its counts are
    whole from when it counted a day before (``counts_start``, never a silent partial count), the buckets unread."""
    start = sourced.counts_start(ctx.aggregates_table, ctx.workspace, ctx.now.date())
    partial = sourced.partial_detail(first_counted, start)
    if partial:
        logger.info('Threshold over sources fired on a partial count',
                    extra={'agent_id': agent.get('agent_id'), 'counted_from': first_counted, 'counts_start': start})
    return {'sources': list(reads.sources), **partial, **({'unread_buckets': reads.unread} if reads.unread else {})}


#: Why an engineering agent's threshold or new-reviews trigger fired with none of its kind to work on.
NOTHING_OF_ITS_KIND: Final[Mapping[str, str]] = {'bug': 'no_bug_reports', 'feature_request': 'no_feature_requests'}


def _kind(agent: Mapping[str, Any]) -> str | None:
    """An engineering agent's ``feedback_type`` (what it works on), None for any other agent."""
    settings = agent.get('engineering')
    return str(settings.get('feedback_type')) if isinstance(settings, Mapping) else None


def _engineering_feedback(trigger: Mapping[str, Any], agent: Mapping[str, Any], ctx: Context,
                          kind: str) -> eng_runs.Feedback:
    """The reviews of the agent's kind an engineering run of ``trigger`` carries: since the agent's cursor (a
    schedule), or within the threshold's window; in the pass's own keys (7.618.00), as the threshold's counters are."""
    if trigger.get('kind') == store.TRIGGER_THRESHOLD:
        days = int(store.plain(trigger.get('window_days')) or 7)
        since = ctx.now - timedelta(days=days)
    else:
        since = _since_cursor(agent.get('last_run_cursor'), ctx.now)
    count, items = walk_reviews(ctx.feedback_table, agent.get('scope') or {}, since, ctx.now,
                                eng_runs.MAX_FEEDBACK_IDS, feedback_type=kind, workspace=ctx.workspace)
    return eng_runs.feedback_of(items, count)


def _new_reviews_due(trigger: Mapping[str, Any], agent: Mapping[str, Any], ctx: Context,
                     decision: Decision) -> dict[str, Any] | None:
    """``new_reviews``: in-scope reviews since the cursor (an engineering agent: of its kind, with their ids), in the
    pass's own keys (7.618.00: an engineering agent's too)."""
    needed, of_kind = int(store.plain(trigger.get('min_new')) or 1), _kind(agent)
    if of_kind is None:
        found = count_new_reviews(ctx.feedback_table, agent.get('scope') or {}, agent.get('last_run_cursor'),
                                  ctx.now, needed, ctx.workspace)
        return {'new_reviews': found} if found >= needed else None
    found, items = walk_reviews(ctx.feedback_table, agent.get('scope') or {},
                                _since_cursor(agent.get('last_run_cursor'), ctx.now), ctx.now, needed,
                                feedback_type=of_kind, workspace=ctx.workspace)
    if found < needed:
        return None
    if decision.trigger is None:
        decision.feedback = eng_runs.feedback_of(items, found)
    return {'new_reviews': found}


def _threshold_due(trigger: Mapping[str, Any], agent: Mapping[str, Any], ctx: Context,
                   decision: Decision) -> dict[str, Any] | None:
    """``threshold``; for an engineering agent, only with reviews of its kind in the window (else ``decision.skip``)."""
    fired, of_kind = _threshold(trigger, agent, ctx, decision), _kind(agent)
    if fired is None or of_kind is None or decision.trigger is not None:
        return fired
    feedback = _engineering_feedback(trigger, agent, ctx, of_kind)
    if not feedback.count:   # (crossed, but none of the agent's kind: no run, unless another trigger is due)
        decision.skip = NOTHING_OF_ITS_KIND.get(of_kind, 'no_bug_reports')
        return None
    decision.feedback = feedback
    return fired


def _evaluate_one(trigger: Mapping[str, Any], agent: Mapping[str, Any], ctx: Context, decision: Decision,
                  prepared: engineering.Ready | None) -> dict[str, Any] | None:
    """One trigger's detail when it is due (None otherwise), recording on ``decision`` what an engineering run of it
    would start from."""
    kind, of_kind = trigger.get('kind'), _kind(agent)
    if kind == store.TRIGGER_NEW_REVIEWS and cooldown_elapsed(trigger, agent, ctx.now):
        return _new_reviews_due(trigger, agent, ctx, decision)
    if kind == store.TRIGGER_SCHEDULE and schedule_due(trigger, agent, ctx.now):
        decision.agent_sets['last_schedule_fired_at'] = store.iso(ctx.now)
        if of_kind is not None and decision.trigger is None:
            decision.feedback = _engineering_feedback(trigger, agent, ctx, of_kind)
        return {'every': trigger.get('every')}
    if kind == store.TRIGGER_THRESHOLD:
        return _threshold_due(trigger, agent, ctx, decision)
    if kind == store.TRIGGER_GITHUB_ISSUE and prepared is not None and decision.trigger is None:
        return _issue_due(trigger, agent, ctx, decision, prepared)
    return None


def _issue_due(trigger: Mapping[str, Any], agent: Mapping[str, Any], ctx: Context, decision: Decision,
               prepared: engineering.Ready) -> dict[str, Any] | None:
    """A ``github_issue`` trigger's detail when an issue may start the agent's run (``issues.find_issue``)."""
    found = issues.find_issue(ctx.feedback_table, prepared.agents_table, agent, trigger, prepared.connection, ctx.now,
                              workspace=ctx.workspace, triage_watched=ctx.triage_connections)
    if found is None:
        return None
    decision.issue = found
    decision.issue_stage = store.issue_stage(trigger)
    return {'issue': found.number, 'repository': found.repository,
            **({'stage': decision.issue_stage} if decision.issue_stage != store.ISSUE_STAGE_ACT else {})}


def evaluate(agent: Mapping[str, Any], ctx: Context, prepared: engineering.Ready | None = None) -> Decision:
    """Every trigger is evaluated (threshold baselines and schedule marks are recorded
    for the run that starts); the first due one names the run (an engineering agent's ``prepared`` connection and
    flow: its ``github_issue`` trigger reads the repository's issues)."""
    decision = Decision()
    for trigger in agent.get('triggers') or []:
        detail = _evaluate_one(trigger, agent, ctx, decision, prepared)
        if detail is not None and decision.trigger is None:
            decision.trigger, decision.detail = str(trigger.get('kind')), detail
    return decision


def daily_cap(agent: Mapping[str, Any]) -> int:
    """The agent's scheduled runs a day: its own, else its kind's default (an engineering agent's
    ``DEFAULT_ENGINEERING_RUNS_PER_DAY``, every other's ``MAX_SCHEDULED_RUNS_PER_DAY``), the one number the skip and
    the start both read (8.00.00 review)."""
    budget = store.plain(agent.get('budget') or {})
    default = (store.DEFAULT_ENGINEERING_RUNS_PER_DAY if store.is_engineering_agent(agent)
               else store.MAX_SCHEDULED_RUNS_PER_DAY)
    return int(budget.get('max_scheduled_runs_per_day', default))


def _skip_reason(agent: Mapping[str, Any], now: datetime) -> str | None:
    budget = store.plain(agent.get('budget') or {})
    stats = store.agent_stats(agent, now)
    cap = budget.get('monthly_call_cap', store.DEFAULT_MONTHLY_CALL_CAP)
    if cap is not None and stats['model_calls_this_month'] >= int(cap):
        return 'monthly_cap'
    if stats['scheduled_runs_today'] >= daily_cap(agent):
        return 'daily_cap'
    return None


def _heal_lock(table: Any, agent: Mapping[str, Any], now: datetime, *, workspace: WorkspaceScope | None) -> bool:
    """True when the agent is (still) busy with a live run (both read and healed in the agent's scope)."""
    run_id = agent.get('active_run_id')
    if not isinstance(run_id, str):
        return False
    run = store.get_run(table, agent['agent_id'], run_id, workspace=workspace)
    if run is None or run.get('status') not in store.ACTIVE_RUN_STATUSES:
        store.clear_lock(table, agent['agent_id'], run_id, workspace=workspace)
        return False
    if run.get('kind') == store.RUN_KIND_ENGINEERING:
        # (its engineering run's status, never the 24 hours: a run may wait days for a person, holding the lock)
        return engineering.heal(table, agent, run, now)
    # A resumed run is judged from its resume, not from when it first started.
    started = parse_iso(run.get('resumed_at')) or parse_iso(run.get('started_at'))
    if started and now - started > timedelta(hours=STALE_RUN_HOURS):
        store.finish_run(table, agent['agent_id'], run_id, store.RUN_FAILED, now=now,
                         error=f'No progress for {STALE_RUN_HOURS} hours', workspace=workspace)
        logger.warning('Stale agent run failed', extra={'agent_id': agent['agent_id'], 'run_id': run_id})
    return True


def _engineering_tick(table: Any, agent: Mapping[str, Any], ctx: Context) -> str:
    """An engineering agent's tick once its lock and caps allow a run: set up, due, then started through
    voc-engineering-start (``engineering.start``)."""
    prepared = engineering.ready(table, agent)
    if prepared is None:
        return store.record_skip(table, agent, 'not_set_up', workspace=ctx.workspace)
    if eng_runs.stored_flow_reviews(prepared.workflow):
        # (8.00.00: an automation saved on a flow that reviews a pull request before its save was refused: only an
        # administrator starts one, so a named skip on every due tick, never an error)
        return store.record_skip(table, agent, eng_runs.REVIEW_FLOW_SKIP, workspace=ctx.workspace)
    decision = evaluate(agent, ctx, prepared)
    if decision.trigger is None:
        if decision.skip:
            # (the threshold's baselines move on, so it waits for new reviews rather than firing every tick)
            store.set_agent_attributes(table, agent['agent_id'], {**decision.agent_sets,
                                                                  'last_skip_reason': decision.skip},
                                       workspace=ctx.workspace)
            return decision.skip
        return 'not_due'
    if ctx.remaining_ms() < engineering.TIME_NEEDED_MS:
        return 'out_of_time'
    issue = decision.issue
    feedback_type = str((agent.get('engineering') or {}).get('feedback_type'))
    repository = str(prepared.connection.get('repository') or '')
    if issue is not None:
        sentence = eng_runs.issue_sentence(feedback_type, issue.repository, issue.number, decision.issue_stage)
    elif decision.feedback is not None and decision.feedback.count:
        sentence = eng_runs.reviews_sentence(feedback_type, decision.feedback.count, agent.get('scope') or {})
    else:
        sentence = eng_runs.hunt_sentence(repository)
    return engineering.start(table, agent, prepared, eng_runs.AgentStart(
        trigger=decision.trigger, requested_by='heartbeat', actor=str(agent.get('owner_sub') or ''),
        sentence=sentence, trigger_detail=decision.detail, issue=issue, feedback=decision.feedback,
        stage=decision.issue_stage, counts_against_daily_cap=True,
        daily_cap=daily_cap(agent),
        extra_agent_sets={**decision.agent_sets, 'last_skip_reason': None}), ctx.now)


#: The deployment's pass meeting an engineering agent once the engineering agents are default's (3g3-c slice 3a):
#: M2's original, which nothing changes.
ENGINEERING_IN_DEFAULT: Final = 'engineering_in_default'


def _engineering_agents_here(workspace: WorkspaceScope | None) -> bool:
    """Whether the pass's scope is the current engineering scope (8.00.00, W4: ``_tick_scope`` entered the pass's
    own, so a workspace's pass always is; the deployment's pass is not once the migration moved its engineering
    agents into default)."""
    return engineering_runs_in_scope(workspace.ws if workspace is not None else None)


def _engineering_elsewhere(table: Any, agent: Mapping[str, Any], workspace: WorkspaceScope | None) -> str | None:
    """The outcome of an engineering agent met outside its scope (``_engineering_agents_here``), else None: the
    engineering agents run in their scope only (3g3-c slice 3a). In a workspace pass the skip is recorded; in the
    deployment's pass after the step 7 deploy (M2's original, which M4's cleanup removes) nothing is written: the
    deployment's old keys are no longer anyone's to change."""
    if not store.is_engineering_agent(agent) or _engineering_agents_here(workspace):
        return None
    if workspace is None:
        return ENGINEERING_IN_DEFAULT
    return store.record_skip(table, agent, ENGINEERING_NOT_IN_WORKSPACE, workspace=workspace)


#: A workspace agent whose runs would act as someone no longer one of its members (3g3-r2b: as Run now refuses).
OWNER_NOT_A_MEMBER: Final = 'owner_not_member'


def process_agent(table: Any, agent: Mapping[str, Any], ctx: Context) -> str:
    """One agent's tick, in the pass's scope (``ctx.workspace``); the outcome (``started`` or a skip reason)."""
    workspace = ctx.workspace
    elsewhere = _engineering_elsewhere(table, agent, workspace)
    if elsewhere is not None:
        return elsewhere
    if _heal_lock(table, agent, ctx.now, workspace=workspace):
        return 'active_run'
    skipped = _recorded_skip(table, agent, ctx)
    if skipped:
        return skipped
    if store.is_engineering_agent(agent):
        return _engineering_tick(table, agent, ctx)
    decision = evaluate(agent, ctx)
    if decision.trigger is None:
        return 'not_due'
    workflow = store.get_workflow(table, str(agent.get('workflow_id') or workflow_schema.DEFAULT_WORKFLOW_ID),
                                  workspace=workspace)
    if workflow is None:
        logger.warning('Agent workflow missing; not starting', extra={'agent_id': agent['agent_id']})
        return 'workflow_missing'
    run = store.start_run(table, agent, store.RunStart(
        trigger=decision.trigger, requested_by='heartbeat', trigger_detail=decision.detail,
        workflow_revision=int(store.plain(workflow.get('revision')) or 1),
        counts_against_daily_cap=True,
        daily_cap=daily_cap(agent),
        extra_agent_sets={**decision.agent_sets, 'last_skip_reason': None}, workspace=workspace,
    ), now=ctx.now)
    if run is None:
        return 'lock_or_cap'
    store.launch_run(table, run, now=ctx.now)
    logger.info('Agent run started', extra={'agent_id': agent['agent_id'], 'run_id': run['run_id'],
                                            'trigger': decision.trigger})
    return 'started'


def _recorded_skip(table: Any, agent: Mapping[str, Any], ctx: Context) -> str | None:
    """The skip recorded before any trigger is read (in the pass's scope), or None to go on."""
    workspace = ctx.workspace
    if not _has_owner(agent):
        # (7.467.01, VBF-2 part b2's follow-up) no run starts without an owner (agents_store.start_run), so its trigger would stay
        # due and be read again every tick: skipped, named, before any trigger is read.
        return store.record_skip(table, agent, NO_OWNER, workspace=workspace)
    reason = _skip_reason(agent, ctx.now) or _owner_left(agent, workspace)
    return store.record_skip(table, agent, reason, workspace=workspace) if reason else None


def _owner_left(agent: Mapping[str, Any], workspace: WorkspaceScope | None) -> str | None:
    """``owner_not_member`` for a workspace agent whose ``owner_sub`` (whom its runs act as) is no longer one of the
    workspace's current members (shared/request_workspace.py ``is_current_member``, strongly consistent); None for the
    deployment's agents, as before."""
    if workspace is None:
        return None
    owner = agent.get('owner_sub')
    return None if isinstance(owner, str) and owner and is_current_member(workspace.ws, owner) else OWNER_NOT_A_MEMBER


#: (7.467.01) The skip of an agent that is on with no owner to run as (an erasure of its owner raced its turn-off, or an
#: agent older than owners): the administrator who turns it on again owns it (api/agents_handler.py).
NO_OWNER: Final = 'no_owner'
#: (3g3-r2d) The skip of an engineering agent found in a pass outside the current engineering scope (since 8.00.00 a
#: workspace's pass is always in its own scope, so only a stray row would meet it: skipped, named, never run).
ENGINEERING_NOT_IN_WORKSPACE: Final = 'engineering_not_in_workspace'


def _has_owner(agent: Mapping[str, Any]) -> bool:
    owner = agent.get('owner_sub')
    return isinstance(owner, str) and bool(owner)


def _eligible(agent: Mapping[str, Any]) -> bool:
    """An agent the tick wakes: enabled, not paused by an administrator (7.52.00: ``agents_store.set_paused``, no run
    starts by itself until it is resumed) and not archived."""
    return agent.get('enabled') is True and agent.get('paused') is not True \
        and agent.get('status') != store.AGENT_STATUS_ARCHIVED and store.is_agent_id(agent.get('agent_id'))


def _heal_disabled(table: Any, agent: Mapping[str, Any], now: datetime, workspace: WorkspaceScope | None) -> None:
    """A disabled, paused or archived engineering agent's run still ends when its engineering run does (nothing else
    ends it: the agents' interpreter never runs it). Best effort: logged, never stopping the others' wakes."""
    if not (store.is_engineering_agent(agent) and isinstance(agent.get('active_run_id'), str)
            and store.is_agent_id(agent.get('agent_id'))):
        return
    try:
        _heal_lock(table, agent, now, workspace=workspace)
    except (ApiError, ClientError, BotoCoreError):
        logger.exception('Engineering agent run lock not healed', extra={'agent_id': agent.get('agent_id')})


def run_heartbeat(context: Any, now: datetime | None = None) -> dict[str, Any]:
    """One tick over every agent; ``{evaluated, started, outcomes: {reason: n}}``.

    It wakes the deployment's agents, then, with the engineering scope set (3g3-r2b: default's id after the
    cut-over), default's in default's workspace (``_tick_scope``: a second listing, whatever the number of
    workspaces), then every workspace its registry lists with an agent on, product and engineering agents alike, each
    in its own scope (``_walk_registry``; 8.00.00: a workspace's engineering agents are its own); while the migration's
    freeze is set (``_deployment_frozen``, M3's cut-over: docs/multi-workspace.md "The scheduled jobs") the tick
    reads no agent, heals none and starts none (``AgentHeartbeatDeploymentFrozen``); once the deployment moved (a
    mark and no freeze, 7.581.00) only the deployment's pass is skipped, counted the same and named
    ``deployment_moved``, and default's runs (with the engineering scope set: the hold's runbook sets it to default's
    id) only when that scope is the workspace the mark names (``_wakes_in_the_marked``); with no scope set, or
    another, no agent is woken until a redeploy with the right one, warned and counted
    (``AgentHeartbeatDefaultPassSkipped``). A freeze or a mark that cannot be read fails the tick, and the next one,
    15 minutes later, tries again. A run already started, and a run started by hand, are not this schedule's (the
    freeze's write refusals are M3's own slices)."""
    now = now or datetime.now(UTC)
    table = store.get_agents_table()
    if table is None or not store.state_machine_arn() or not FEEDBACK_TABLE or not AGGREGATES_TABLE:
        logger.warning('Agent heartbeat not configured; nothing to do')
        return {'evaluated': 0, 'started': 0, 'outcomes': {}}
    closed = _deployment_frozen()
    if closed and closed != 'moved':
        logger.info(f'Agent heartbeat skipped: {branch_closed_because(closed)}')
        metrics.add_metric(name='AgentHeartbeatDeploymentFrozen', unit='Count', value=1)
        return {'evaluated': 0, 'started': 0, 'outcomes': {}, 'skipped': branch_skip(closed)}
    if closed:
        logger.info(f"Agent heartbeat: the deployment's pass skipped: {branch_closed_because(closed)}")
        metrics.add_metric(name='AgentHeartbeatDeploymentFrozen', unit='Count', value=1)
    outcomes: dict[str, int] = {}
    default = runs_workspace()
    scopes: list[WorkspaceScope | None] = [] if closed else [None]
    if default is not None and (not closed or _wakes_in_the_marked(default)):
        scopes.append(default)
    elif closed and default is None:
        logger.warning("Agent heartbeat: default's agents wake nowhere: redeploy with -c engineeringWorkspace="
                       "<default's workspace id> (at the hold, or now)")
        metrics.add_metric(name='AgentHeartbeatDefaultPassSkipped', unit='Count', value=1)
    for workspace in scopes:
        _tick_scope(table, context, now, workspace, outcomes, moved=default is not None)
    _walk_registry(table, context, now, outcomes, walked=default)
    started = outcomes.get('started', 0)
    metrics.add_metric(name='AgentRunsStarted', unit='Count', value=started)
    if outcomes.get('error'):
        metrics.add_metric(name='AgentHeartbeatErrors', unit='Count', value=outcomes['error'])
    summary: dict[str, Any] = {'evaluated': sum(outcomes.values()), 'started': started, 'outcomes': outcomes}
    if closed:
        summary['skipped'] = branch_skip(closed)
    logger.info('Agent heartbeat finished', extra=summary)
    return summary


def _wakes_in_the_marked(default: WorkspaceScope) -> bool:
    """Once moved: whether default's pass may run in the engineering scope ``default``, the workspace the cut-over's
    mark names (``migrated_to``: shared/migration_mark.py ``marked_workspace``, one more strongly consistent GetItem,
    read only here). Any other scope, or a mark naming no workspace id, skips the pass, warned and counted
    (``AgentHeartbeatDefaultPassSkipped``; the warning names the flag to set, or for a mark naming no workspace id the
    mark's ``migrated_to`` to correct): no agent is woken in a workspace the deployment did not move into. A
    failed read raises: the tick fails before any agent is woken."""
    marked = marked_workspace(_table(WORKSPACES_TABLE))
    if marked == default.ws:
        return True
    # The fix the warning names: a mark naming no workspace id is the mark's to correct, never the flag's to follow.
    fix = ("the cut-over's mark names no workspace id; ask the operator running the cut-over to correct the mark's "
           "migrated_to to default's workspace id" if marked is None else
           "the engineering scope is not the workspace the cut-over's mark names; redeploy with "
           '-c engineeringWorkspace=<its migrated_to>')
    logger.warning(f"Agent heartbeat: default's pass skipped: {fix}",
                   extra={'engineering_workspace': default.ws, 'marked': marked})
    metrics.add_metric(name='AgentHeartbeatDefaultPassSkipped', unit='Count', value=1)
    return False


def _walk_registry(table: Any, context: Any, now: datetime, outcomes: dict[str, int], *,
                   walked: WorkspaceScope | None) -> None:
    """(W1, 7.617.00) Every other workspace with an agent on (shared/agents_on.py: one Query of the registry, never a
    scan), each one's pass (``_tick_scope``) in turn, starting where the last tick stopped. ``walked``: the engineering
    scope's workspace, whose pass the tick has made already. A workspace with no agent on has its row rested (kept
    active if an enable came meanwhile; the next enable wakes it; one marked within ``REST_AFTER`` of the tick's start
    is never rested, since its agent's write may not have landed when the tick listed them). A workspace that is not
    active (a delete under way) is skipped before its pass, counted ``workspaces_not_active``: no listing, no lock healed,
    its row neither rested nor released (the delete releases it). Out of time before a workspace, the tick stops there
    and the next starts there; (7.618.00) out of time inside a workspace's pass (``ScopePass.cut_short``), the same, at
    that workspace, never after it, so under steady load a workspace cut short is not sent to the end of the order each
    time. One workspace's failure is logged and counted, and the others' still wake."""
    rows, cursor = agents_on.listed(table)
    if len(rows) > agents_on.MAX_LISTED:
        logger.warning('Agent heartbeat: more workspaces with an agent on than one tick reads',
                       extra={'listed': len(rows), 'read': agents_on.MAX_LISTED})
        metrics.add_metric(name='AgentHeartbeatRegistryOverCap', unit='Count', value=1)
        rows = rows[:agents_on.MAX_LISTED]
    for ws, since in agents_on.walk_order(rows, cursor):
        if walked is not None and ws == walked.ws:
            continue
        if context.get_remaining_time_in_millis() < TIME_RESERVE_MS:
            agents_on.save_cursor(table, ws)
            outcomes['workspaces_left'] = outcomes.get('workspaces_left', 0) + 1
            return
        with usage_meter.attributed(ws):  # this workspace's iteration logs as that workspace's (TENETS.md D8)
            try:
                # A workspace being deleted (or gone) gets no pass: a lock healed there would write its agent's row
                # back after the delete's agents sweep. Its row stays for the delete to release.
                if not is_live_workspace(ws, WORKSPACE_STATUS_UNREAD):
                    outcomes['workspaces_not_active'] = outcomes.get('workspaces_not_active', 0) + 1
                    continue
                passed = _tick_scope(table, context, now, scope_from_message({WORKSPACE_FIELD: ws}), outcomes,
                                     moved=False)
                if passed.cut_short:
                    agents_on.save_cursor(table, ws)
                    outcomes['workspaces_left'] = outcomes.get('workspaces_left', 0) + 1
                    return
                if passed.on == 0 and _settled(since, now):
                    agents_on.rest_if_unchanged(table, ws, since, now.isoformat())
            except (ApiError, ClientError, BotoCoreError):
                logger.exception("Agent heartbeat failed for one workspace's pass", extra={'workspace_id': ws})
                outcomes['error'] = outcomes.get('error', 0) + 1
    if cursor is not None:
        agents_on.save_cursor(table, None)


@dataclass(frozen=True)
class ScopePass:
    """One scope's pass (``_tick_scope``): how many of its agents are on, and (7.618.00) whether the tick ran out of
    time inside it, an agent of it left for the next tick."""

    on: int
    cut_short: bool = False


def _settled(since: str, now: datetime) -> bool:
    """Whether a registry row marked at ``since`` may be rested by a tick started at ``now`` (``REST_AFTER``); a
    ``since`` no time can be read from is rested as before."""
    marked = parse_iso(since)
    return marked is None or marked <= now - REST_AFTER


#: A deployment's general agent once the cut-over gave its runs to default's workspace (3g3-r2b): skipped, counted.
MOVED_TO_DEFAULT: Final = 'moved_to_default'


def _tick_scope(table: Any, context: Any, now: datetime, workspace: WorkspaceScope | None,
                outcomes: dict[str, int], *, moved: bool) -> ScopePass:
    """``_tick_in_scope`` inside the pass's own engineering scope (8.00.00, W4: shared/engineering_scope.py
    ``use_scope``): a workspace's engineering agents start and heal their runs on that workspace's keys; and the
    pass's lines are that scope's (shared/usage_meter.py ``attributed``, TENETS.md D8)."""
    ws = workspace.ws if workspace is not None else None
    with use_scope(scope_of(ws)), usage_meter.attributed(ws):
        return _tick_in_scope(table, context, now, workspace, outcomes, moved=moved)


def _tick_in_scope(table: Any, context: Any, now: datetime, workspace: WorkspaceScope | None,
                   outcomes: dict[str, int], *, moved: bool) -> ScopePass:
    """One scope's pass of the tick: its agents (one listing Query), its categories, each eligible agent's tick in
    it; how many of its agents are on (``_eligible``: the registry's walk drops a workspace with none), and whether the
    tick ran out of time inside it (the registry's walk starts the next tick there). ``moved``: the engineering scope is default's workspace, so the deployment's pass wakes none of its agents:
    its general agents count ``moved_to_default`` (their runs are default's copies', never run twice) and its
    engineering agents ``engineering_in_default`` (3g3-c slice 3: default's pass runs them, its triage gate and its
    disabled agents' lock heal with it)."""
    aggregates = _table(AGGREGATES_TABLE)
    agents = store.list_agents(table, workspace=workspace)
    ctx = Context(_table(FEEDBACK_TABLE), aggregates, list(get_raw_categories_config(aggregates, workspace=workspace)),
                  now, remaining_ms=context.get_remaining_time_in_millis,
                  triage_connections=(issues.triage_connections(agents) if _engineering_agents_here(workspace)
                                      else frozenset()),
                  workspace=workspace)
    on, cut_short = 0, False
    for agent in agents:
        if not _eligible(agent):
            if _engineering_agents_here(workspace):
                _heal_disabled(table, agent, now, workspace)
            continue
        on += 1
        if moved and workspace is None and not store.is_engineering_agent(agent):
            outcomes[MOVED_TO_DEFAULT] = outcomes.get(MOVED_TO_DEFAULT, 0) + 1
            continue
        if context.get_remaining_time_in_millis() < TIME_RESERVE_MS:
            outcomes['out_of_time'] = outcomes.get('out_of_time', 0) + 1
            cut_short = True
            continue
        try:
            outcome = process_agent(table, agent, ctx)
        except engineering.DirectoryUnavailable:
            logger.warning('Engineering agent owner not checked; not starting', extra={'agent_id': agent.get('agent_id')})
            outcome = 'error'
        except (ApiError, ClientError, BotoCoreError):
            # One agent's failure must not stop the others' wakes.
            logger.exception('Agent heartbeat failed for one agent', extra={'agent_id': agent.get('agent_id')})
            outcome = 'error'
        outcomes[outcome] = outcomes.get(outcome, 0) + 1
    return ScopePass(on, cut_short)


def _table(name: str) -> Any:
    """The DynamoDB table ``name`` (one resource, built at INIT)."""
    return get_dynamodb_resource().Table(name)


def _deployment_frozen() -> BranchClosed | None:
    """Why the deployment's pass is closed, else None: ``'frozen'`` while the migration's freeze is set, ``'moved'``
    once the cut-over's mark stands with no freeze (shared/migration_mark.py ``deployment_branch_closed``: the freeze
    row, then the mark, each one strongly consistent GetItem in voc-workspaces; the name kept from before the mark,
    7.581.00). Without ``WORKSPACES_TABLE`` nothing can tell, so it raises, as a failed read does: never read as
    open."""
    if not WORKSPACES_TABLE:
        raise RuntimeError("WORKSPACES_TABLE is not configured: the migration's freeze or the mark cannot be read")
    return deployment_branch_closed(_table(WORKSPACES_TABLE), read_freeze=deployment_frozen)


# Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
warm_at_init(get_dynamodb_resource)


@instrumented_handler
def lambda_handler(_event: dict, context: Any) -> dict:
    # The tick's run is recorded in voc-aggregates before ``run_heartbeat`` reads the freeze, and ended after it,
    # whatever happened (shared/scheduled_runs.py): so the migration sees a tick already under way when its freeze
    # lands. Without ``AGGREGATES_TABLE`` the tick fails before it reads an agent.
    aggregates = _table(AGGREGATES_TABLE) if AGGREGATES_TABLE else None
    with recorded_run(aggregates, 'agent_heartbeat', context, datetime.now(UTC)):
        return run_heartbeat(context)

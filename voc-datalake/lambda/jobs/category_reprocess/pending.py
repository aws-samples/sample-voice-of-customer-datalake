"""The re-enrich pass (8.01.00, G177; TENETS.md tenet 1, D1): the category reprocess worker's ``pending`` mode.

The processor stores a review unenriched on an enrichment outage's last SQS receive (``enrichment: 'pending'``, its
registry row in voc-aggregates: shared/enrichment_pending.py). This pass enriches it later, on the worker's hourly
EventBridge schedule (``{mode: 'pending'}``, lib/stacks/category-reprocess-worker.ts; a scheduled rule costs nothing,
each tick one invocation and one Query per registry partition, a model call only per pending review):

1. One pass at a time: a lease row (``ENRICH_PENDING`` / ``LEASE``, ``token`` and ``until``) claimed by the schedule's
   invocation, renewed by each hand-over, freed at the end; a tick that finds it held does nothing.
2. The registry partitions in order: the deployment's (``ENRICH_PENDING``), then each active workspace's
   (``WS#{ws}#ENRICH_PENDING``, by workspace id), from the ``WORKSPACES`` listing of voc-workspaces (ids and status
   only). A workspace not active (deleting) is passed over: its hard delete sweeps its rows.
3. Each row's item, read strongly consistent through the item's own scope (``ScopedUpdates``: a key outside it is
   refused). Gone: its row is deleted. No longer pending (enriched meanwhile): its row is deleted. Pending: its input
   is the archived raw item when it links one, else its stored text (handler.py ``raw_input_for``); a
   ``summary_only`` review's stored text is only a placeholder, so it is enriched from its raw object alone, and left
   pending (counted ``no_text``) without one.
4. Its enrichment is the processor's (handler.py ``enrichment_steps``, the scope's categories and dimensions): the
   fields the outage left out, the ``gsi2`` / ``gsi3`` keys, the dimensions re-inferred, the usefulness band, the
   provenance (``llm``, or ``defaults`` for a failed call that is no outage: the processor's rule), and under
   ``summary_only`` the model's summary as its text. Written in place, the review AS IT WAS kept first (Silver
   history, reason ``enrichment_retry``), conditional on ``enrichment = 'pending'``, which it REMOVEs; stamped
   ``updated_by`` ``{sub: enrichment_retry, kind: job}``, ``change_reason`` ``enrichment_retry``. The aggregator's
   MODIFY then counts it in every family it skipped.
5. Then its registry row goes (a DeleteItem held by ``dynamodb:LeadingKeys`` to the registry's partitions).

An outage again (Bedrock throttled or unavailable, a model not ready, a read timeout, the model check passing no
model of enrichment's walk) ends the pass where it is: every row left in place, the next tick tries again. Any other
error leaves that row and goes on. Before its time runs out the pass hands over to a new invocation of the worker
from the row after the last one done, at most ``MAX_GENERATIONS`` times.
"""
from __future__ import annotations

import secrets
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Final

from boto3.dynamodb.conditions import Key
from botocore.exceptions import BotoCoreError, ClientError

from jobs.category_reprocess import handler
from jobs.category_reprocess.pending_lease import claim_lease, release_lease
from shared import reprocess_jobs as jobs
from shared import silver_provenance
from shared.aws import invoke_lambda_async, is_conditional_check_failure
from shared.categorization import (
    Enrichment,
    build_categories_instruction,
    invoke_enrichment_llm,
    load_categories_config,
    run_enrichment,
)
from shared.converse import converse_detailed
from shared.dimension_config import load_dimensions_config
from shared.dynamo_paging import iter_query
from shared.enrichment_outage import outage_cause, outages_raised
from shared.enrichment_pending import (
    ENRICHMENT_FIELD,
    PENDING,
    REGISTRY_SORT_PREFIX,
    UNENRICHED_FIELDS,
    delete_registry_row,
    is_pending,
    registry_partition,
)
from shared.feedback_dimensions import category_product, reinfer_dimensions
from shared.ingest_tables import ScopedUpdates, table_view
from shared.jobs import has_time_left
from shared.logging import logger, metrics
from shared.platform_workspaces import LISTING_PK
from shared.source_profiles import PII_SUMMARY_ONLY, SUMMARY_ONLY_DROPPED_FIELDS
from shared.tables import get_workspaces_table
from shared.timestamps import now_iso
from shared.usefulness import USEFULNESS_FIELD, item_usefulness
from shared.workspace_ids import ACTIVE, is_workspace_id
from shared.ws_repo import WorkspaceScope, is_workspace_key

#: Registry rows per Query page.
PAGE: Final = 25
#: Hand over when less than this remains of the invocation (the job's own reserve).
TIME_RESERVE_MS: Final = handler.TIME_RESERVE_MS
#: Hand-overs one pass may make; past them the next tick goes on.
MAX_GENERATIONS: Final = 24
#: The actor and the reason of the pass's writes (``updated_by``, ``change_reason``, the Silver version's).
ACTOR: Final = {'sub': 'enrichment_retry', 'kind': 'job'}
REASON: Final = silver_provenance.REASON_ENRICHMENT_RETRY
#: What a ``summary_only`` review stores as its text when the model gave no summary (the processor's ``WITHHELD_TEXT``).
WITHHELD_TEXT: Final = '[withheld]'
#: The deployment's place in a cursor (a workspace's is its id).
DEPLOYMENT: Final = ''

#: One row's outcome.
ENRICHED: Final = 'enriched'
GONE: Final = 'gone'
ALREADY_ENRICHED: Final = 'already_enriched'
NO_TEXT: Final = 'no_text'
FAILED: Final = 'failed'
REFUSED: Final = 'refused'
OUTCOMES: Final = (ENRICHED, GONE, ALREADY_ENRICHED, NO_TEXT, FAILED, REFUSED)


class _Outage(Exception):
    """An outage stopped the pass (``cause``: shared/enrichment_pending.py ``CAUSES``)."""

    def __init__(self, cause: str) -> None:
        super().__init__(cause)
        self.cause = cause


# ── the scopes ────────────────────────────────────────────────────────────────────────────────────────────────────


def active_workspaces(workspaces: Any) -> list[WorkspaceScope]:
    """Every active workspace of the ``WORKSPACES`` listing (its id and status read, nothing else), by id."""
    rows = iter_query(workspaces, {
        'KeyConditionExpression': Key('pk').eq(LISTING_PK), 'Select': 'SPECIFIC_ATTRIBUTES',
        'ProjectionExpression': '#pk, #sk, #ws, #status',
        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#ws': 'workspace_id', '#status': 'status'}})
    ids = {str(row['workspace_id']) for row in rows
           if row.get('status') == ACTIVE and is_workspace_id(row.get('workspace_id'))}
    return [WorkspaceScope(ws) for ws in sorted(ids)]


def _place(scope: WorkspaceScope | None) -> str:
    return DEPLOYMENT if scope is None else scope.ws


def scopes_from(scopes: list[WorkspaceScope | None], cursor: Mapping[str, Any] | None) -> list[WorkspaceScope | None]:
    """``scopes`` (the deployment first, then the workspaces by id) from the cursor's place on."""
    place = cursor.get('ws') if cursor else None
    if not isinstance(place, str):
        return scopes
    return [scope for scope in scopes if _place(scope) >= place]


# ── one row ───────────────────────────────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Configs:
    """One scope's categories and dimensions, read once per partition."""

    categories: list[dict]
    dimensions: list[dict]


def _llm(configs: Configs) -> Callable[[dict], dict]:
    """The enrichment call: a job's (the model check may refuse it), an outage raised (never stored as a failure)."""
    instruction = build_categories_instruction(configs.categories)
    converse_fn = outages_raised(converse_detailed)
    return lambda record: invoke_enrichment_llm(record, instruction, converse_fn=converse_fn,
                                                dimensions_config=configs.dimensions)


def enriched_fields(item: Mapping[str, Any], enrichment: Enrichment, raw_record: Mapping[str, Any],
                    configs: Configs, at: str) -> dict[str, Any]:
    """What the pending ``item`` gets from ``enrichment`` (None REMOVEs), as the processor would have stored it."""
    attributes = {name: enrichment.attributes.get(name) for name in UNENRICHED_FIELDS}
    category = str(attributes.get('category') or 'other')
    urgency = str(attributes.get('urgency') or 'low')
    processed_at = str(item.get('processed_at') or at)
    dimensions, sources = reinfer_dimensions(configs.dimensions, item, product=category_product(
        configs.categories, category), ai=enrichment.ai_dimensions)
    fields: dict[str, Any] = {
        **attributes,
        'gsi2pk': handler.category_partition(dict(item), category),
        'gsi2sk': f"{attributes.get('sentiment_score')}#{processed_at}",
        'gsi3pk': handler.urgency_partition(dict(item), urgency),
        'gsi3sk': processed_at,
        'dimensions': dimensions or None,
        'dimension_sources': sources or None,
        **silver_provenance.provenance('defaults' if enrichment.llm_failed else 'llm',
                                       llm_metadata=enrichment.llm_result.get('metadata') or {}, at=at),
        **silver_provenance.change_stamp(ACTOR, REASON, at),
    }
    # The band is read off the customer's own words and the enrichment, before a summary-only text is reduced (the
    # processor's order).
    fields[USEFULNESS_FIELD] = item_usefulness({**item, **{k: v for k, v in fields.items() if v is not None},
                                                'original_text': raw_record.get('text', '')})
    if item.get('pii_policy') == PII_SUMMARY_ONLY:
        fields.update(dict.fromkeys(SUMMARY_ONLY_DROPPED_FIELDS))
        fields['original_text'] = attributes.get('problem_summary') or WITHHELD_TEXT
    return fields


def pending_update(item: Mapping[str, Any], fields: Mapping[str, Any]) -> dict[str, Any]:
    """``update_item`` kwargs SETting ``fields`` (REMOVing the None ones) and REMOVing the pending mark, conditional on
    the item existing and still pending."""
    names: dict[str, str] = {'#pk': 'pk', '#mark': ENRICHMENT_FIELD}
    values: dict[str, Any] = {':pending': PENDING}
    sets: list[str] = []
    removes: list[str] = ['#mark']
    for index, (name, value) in enumerate(fields.items()):
        names[f'#f{index}'] = name
        if value is None:
            removes.append(f'#f{index}')
        else:
            values[f':v{index}'] = value
            sets.append(f'#f{index} = :v{index}')
    return {
        'Key': {'pk': item['pk'], 'sk': item['sk']},
        'UpdateExpression': f"SET {', '.join(sets)} REMOVE {', '.join(removes)}",
        'ConditionExpression': 'attribute_exists(#pk) AND #mark = :pending',
        'ExpressionAttributeNames': names,
        'ExpressionAttributeValues': values,
    }


def _belongs(scope: WorkspaceScope | None, item_pk: object) -> bool:
    """Whether a registry row's item key is its partition's scope's (a deployment row never names a workspace's)."""
    if not isinstance(item_pk, str) or not item_pk:
        return False
    if scope is None:
        return not is_workspace_key(item_pk)
    return scope.owns(item_pk)


@dataclass
class Pass:
    """What one invocation reaches: the tables, and the scope's configuration read once per partition."""

    feedback: Any
    aggregates: Any
    configs: Callable[[WorkspaceScope | None], Configs]
    counts: dict[str, int] = field(default_factory=lambda: dict.fromkeys(OUTCOMES, 0))

    def retry(self, scope: WorkspaceScope | None, row: Mapping[str, Any]) -> str:
        """One registry row's outcome (``OUTCOMES``); ``_Outage`` when an outage stops the pass."""
        if not _belongs(scope, row.get('item_pk')) or not isinstance(row.get('item_sk'), str):
            logger.warning('A pending row names an item outside its scope; left', extra={'sk': str(row.get('sk'))})
            return REFUSED
        items = ScopedUpdates(scope, self.feedback)
        key = {'pk': row['item_pk'], 'sk': row['item_sk']}
        item = items.get_item(Key=key, ConsistentRead=True).get('Item')
        if item is None or not is_pending(item):
            self._forget(scope, row)
            return GONE if item is None else ALREADY_ENRICHED
        raw_record, archived = handler.raw_input_for(item)
        if (item.get('pii_policy') == PII_SUMMARY_ONLY and not archived) or not raw_record.get('text'):
            return NO_TEXT
        configs = self.configs(scope)
        try:
            enrichment = run_enrichment(raw_record, handler.enrichment_steps(_llm(configs)), handler.PRIMARY_LANGUAGE,
                                        configs.categories)
        except Exception as error:
            cause = outage_cause(error)
            if cause is not None:
                raise _Outage(cause) from error
            raise
        fields = enriched_fields(item, enrichment, raw_record, configs, now_iso())
        silver_provenance.keep_silver_version(item, actor=ACTOR, reason=REASON, scope=scope,
                                              changed_fields=sorted([*fields, ENRICHMENT_FIELD]))
        try:
            items.update_item(**pending_update(item, fields))
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
            return self._after_refused(scope, row, items, key)
        self._forget(scope, row)
        return ENRICHED

    def _after_refused(self, scope: WorkspaceScope | None, row: Mapping[str, Any], items: ScopedUpdates,
                       key: Mapping[str, Any]) -> str:
        """An update refused: the item went or was enriched meanwhile (its row goes), or it is still pending (left)."""
        now = items.get_item(Key=dict(key), ConsistentRead=True).get('Item')
        if now is not None and is_pending(now):
            return FAILED
        self._forget(scope, row)
        return GONE if now is None else ALREADY_ENRICHED

    def _forget(self, scope: WorkspaceScope | None, row: Mapping[str, Any]) -> None:
        delete_registry_row(table_view(scope, self.aggregates), scope, str(row.get('feedback_id') or ''))


# ── the pass ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _rows(aggregates: Any, scope: WorkspaceScope | None, start: Mapping[str, Any] | None) -> Iterator[dict]:
    """The partition's registry rows from ``start`` (exclusive), a page at a time (the lease row is no registry row:
    ``FEEDBACK#`` sort keys only)."""
    view = table_view(scope, aggregates)
    cursor = dict(start) if start else None
    while True:
        options: dict[str, Any] = {'Limit': PAGE, 'ConsistentRead': True,
                                   'ExpressionAttributeNames': {'#sk': 'sk'},
                                   'ExpressionAttributeValues': {':prefix': REGISTRY_SORT_PREFIX}}
        if cursor:
            options['ExclusiveStartKey'] = cursor
        page = view.query('pk', registry_partition(scope), sort_condition='begins_with(#sk, :prefix)', **options)
        yield from page.get('Items') or []
        cursor = page.get('LastEvaluatedKey')
        if not cursor:
            return


def _configs_reader(aggregates: Any) -> Callable[[WorkspaceScope | None], Configs]:
    """The scope's categories and dimensions, read once per scope this invocation."""
    read: dict[str, Configs] = {}

    def configs(scope: WorkspaceScope | None) -> Configs:
        place = _place(scope)
        if place not in read:
            option = jobs.scope_option(scope)
            read[place] = Configs(load_categories_config(aggregates, **option),
                                  load_dimensions_config(aggregates, **option))
        return read[place]
    return configs


def _generation(event: Mapping[str, Any]) -> int:
    raw = event.get('generation')
    return raw if isinstance(raw, int) and not isinstance(raw, bool) and raw >= 0 else 0


def _hand_over(context: Any, token: str, generation: int, scope: WorkspaceScope | None,
               start: Mapping[str, Any] | None) -> bool:
    """Start the next invocation from ``start`` in ``scope``'s partition; False past ``MAX_GENERATIONS``."""
    if generation >= MAX_GENERATIONS:
        logger.warning('The re-enrich pass stopped after its last hand-over; the next tick goes on')
        return False
    cursor: dict[str, Any] = {'ws': _place(scope)}
    if start:
        cursor['start'] = {'pk': start['pk'], 'sk': start['sk']}
    invoke_lambda_async(context.function_name, {'mode': handler.PENDING_MODE, 'token': token,
                                                'generation': generation + 1, 'cursor': cursor})
    return True


def _outcome(state: Pass, scope: WorkspaceScope | None, row: Mapping[str, Any]) -> str:
    """One row's outcome; an error that is no outage leaves the row (``failed``), an outage raises ``_Outage``."""
    try:
        return state.retry(scope, row)
    except (ClientError, BotoCoreError, silver_provenance.SilverVersionNotKept, ValueError) as error:
        logger.warning('A pending review was not enriched; its row is left', extra={
            'feedback_id': str(row.get('feedback_id')), 'error_type': type(error).__name__})
        return FAILED


#: Starts the next invocation from a scope's row (None: the partition's first); False when it may not.
HandOver = Callable[[WorkspaceScope | None, Mapping[str, Any] | None], bool]


def _walk_scope(state: Pass, scope: WorkspaceScope | None, start: Mapping[str, Any] | None,
                time_left: Callable[[], bool], hand_over: HandOver) -> str | None:
    """Every row of one scope's partition from ``start``: None when done, else ``handed_over`` or ``stopped``."""
    done = start
    for row in _rows(state.aggregates, scope, start):
        if not time_left():
            return 'handed_over' if hand_over(scope, done) else 'stopped'
        state.counts[_outcome(state, scope, row)] += 1
        done = {'pk': row['pk'], 'sk': row['sk']}
    return None


def walk(state: Pass, scopes: list[WorkspaceScope | None], cursor: Mapping[str, Any] | None,
         time_left: Callable[[], bool], hand_over: HandOver) -> str:
    """Every row of ``scopes`` from ``cursor`` (its ``start`` read in its own scope's partition only):
    ``completed``, ``handed_over``, ``stopped`` (past the last hand-over) or ``outage``."""
    place = cursor.get('ws') if cursor else None
    start = cursor.get('start') if cursor else None
    try:
        for scope in scopes:
            if scope is not None and not handler.workspace_active(scope):
                continue
            here = start if isinstance(start, Mapping) and place == _place(scope) else None
            ended = _walk_scope(state, scope, here, time_left, hand_over)
            if ended is not None:
                return ended
    except _Outage as outage:
        logger.warning('The re-enrich pass met an outage again; every row left', extra={'cause': outage.cause})
        return 'outage'
    return 'completed'


def run_pass(event: Mapping[str, Any], context: Any) -> dict[str, Any]:
    """The schedule's tick, or a hand-over (``token``, ``generation``, ``cursor``): the module docstring."""
    feedback, aggregates = handler.tables()
    handed = event.get('token')
    token = handed if isinstance(handed, str) and handed else secrets.token_hex(16)
    if not claim_lease(aggregates, token, datetime.now(UTC), renew=token == handed):
        logger.info('A re-enrich pass is already running; nothing to do')
        return {'status': 'busy'}
    generation = _generation(event)
    raw_cursor = event.get('cursor')
    cursor = raw_cursor if isinstance(raw_cursor, Mapping) else None
    state = Pass(feedback, aggregates, _configs_reader(aggregates))
    scopes = scopes_from([None, *active_workspaces(get_workspaces_table())], cursor)
    status = walk(state, scopes, cursor, lambda: has_time_left(context, TIME_RESERVE_MS),
                  lambda scope, start: _hand_over(context, token, generation, scope, start))
    if status != 'handed_over':
        release_lease(aggregates, token)
    for outcome, count in state.counts.items():
        if count:
            metrics.add_metric(name=f"PendingEnrichment{outcome.title().replace('_', '')}", unit='Count', value=count)
    logger.info('Re-enrich pass done', extra={'status': status, 'generation': generation, **state.counts})
    return {'status': status, **state.counts}

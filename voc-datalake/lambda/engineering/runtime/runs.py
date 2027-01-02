"""A run's start and end in the ``voc-engineering`` table, and the registry of the runs the supervisor watches.

``WS#<ws>#RUN#<run>`` / ``META`` is the run's own row: the board counts its tasks on it (``task_count``, under
the run's ``max_tasks``), the inbox router numbers its conversation on it (``msg_seq``), the delivery function
numbers its inbox on it (``inbox_seq``, ``delivery.py``), the reports read its
goal, repository, flow, status, times and the issue it was started from (``issue``, 7.09.00), the supervisor its caps and its start, and the connector's broker its
status, connection, commit and ``started_by`` (the person who started it, whose way of working its dial reads:
``connectors/records.py``). The run's start writes it,
once; its end sets its status and end time. Nothing else here ever writes over the board's, the router's or the
inbox's counters: after the first write every change is an update of this module's own attributes. The start
takes the run's first agent number (``agent_count`` 1, the board's counter of ``<role>-<n>`` ids) for its
coordinator, ``coordinator-1`` (the one ``BoardStore.coordinate_items`` records), so the board numbers the agents it
launches from 2.

Every change of a run's status (its start, its end, a decision point, a person's resume) records who made it and
when (D4): a row of its own, ``RUNLOG#<at>#<status>#<hex>`` (the status, the actor, the reason, the time), written in
the same transaction as META's change, so the run's history is never only its last state. A person's signal to the
run or one of its agents (7.51.02) has its own ``RUNLOG#<at>#signal#<hex>`` row, ``kind`` ``signal`` (``record_signal``). A decision point the run
already waits at, for the same reason, changes nothing and writes no row (the supervisor asks for it on every tick
while a budget stays spent). A change that loses a race with another write of META is tried again.

``WS#<ws>#RUNLIST#<yyyy-mm>`` (7.51.00) holds one row per run started that month, ``RUN#<started_at>#<run>``
(``{run_id, flow, goal, status, started_at, ended_at?, parent?}``), written in the start's own transaction and kept
current at each change of the run's status (best effort, after it: a row that cannot be updated is logged, and META
stays the record), so the run workspace lists a month's runs with one query (the table has no index).

``WS#<ws>#RUNS`` holds one row per run the supervisor still watches (``RUN#<run>``), written in the same
transaction as the run's ``META`` (the table has no index, so this is how the supervisor lists them). A run's end
does not remove it: the run stays listed until none of its agents is live (``release``), so the supervisor ends
every session of an ended run, even when the end's caller died halfway. Whether any run is listed is what
switches the supervisor's schedule.

(8.00.00) A run started in a workspace's own scope also writes, in that transaction, its routing row
``RUN_SCOPE#<run>`` (where it lives, by its id alone: create-only) and its ``RUN_SCOPES`` row (the supervisor's walk
of every scope's watched runs, removed with its ``WS#<ws>#RUNS`` row at the release): shared/engineering_run_scopes.py.
The deployment's own scope's runs write neither (a run with no routing row is the deployment's), as before.
"""
from __future__ import annotations

import json
import math
import re
import secrets
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Final

from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import BotoCoreError, ClientError

from engineering.board.model import Task
from engineering.board.store import BoardStore
from engineering.budget_holds import FlowMonth, HoldRaced, flow_month, take_hold
from engineering.connectors.gitlab_instance import HostRefused, is_default, parse_host
from engineering.connectors.identity import current_ws
from engineering.flow.conductor import DECISION_PREFIX, FINISHED, GO, HUMAN, NO_GO, Flow, FlowError, Plan, conduct
from engineering.flow.dial_steps import run_dial
from engineering.flow.ledger import FINAL_GO_ROLE, ReadRecord, newest_ended
from engineering.flow.record import (
    CACHED_FLOWS,
    FLOW_SK,
    STEP_PREFIX,
    ReadReview,
    board_state,
    cap_reached,
    copied_definition,
    decision_item,
    draft_pull_request,
    flow_item,
    gate_verdicts,
    parse_flow,
    plan_round_items,
    plan_rounds,
    recorded_plan_rounds,
    recorded_verdicts,
    started_on_pull_request,
    verdict_item,
)
from engineering.run_history import plain_rows
from engineering.run_links import issue_link, review_link
from engineering.runtime.checkout import COMMIT_RE
from engineering.runtime.egress import REGISTRY_HOSTS
from engineering.runtime.interface import RuntimeRefused, check_id, check_run_id
from engineering.runtime.outputs import PULL_REQUEST_DRAFT, PULL_REQUEST_READY
from engineering.runtime.ports import Budget, BudgetAlert, FlowStop
from engineering.spend import (
    ALERT_CLAIM_SECONDS,
    alert_levels,
    alert_sent,
    claim_alert,
    flow_month_usd,
    keyable,
    month_of,
    release_alert,
)
from shared import agents_store, workflow_schema
from shared.ai_mode import MODES
from shared.aws import TRANSACTION_CONFLICT, cancellation_codes, consistent_item, is_conditional_check_failure
from shared.dynamo_paging import iter_query
from shared.engineering_people import ENDED
from shared.engineering_run_scopes import active_item, active_key, route_item
from shared.engineering_scope import ENGINEERING_SCOPE
from shared.ids import is_key_collision
from shared.logging import logger
from shared.pii_redaction import without_emails
from shared.review_sentences import MAX_HASHED_SENTENCES, REVIEW_HASHES_FIELD, SENTENCE_HASH_RE
from shared.workflow_engineering import BUDGET_RULE, budget_of, flow_settings
from shared.write_audit import UNATTRIBUTED_SCOPE

#: A person's Stop of the whole run (7.50.03): ``stop`` (each agent saves a checkpoint, then stops) or ``stop_now``.
STOP, STOP_NOW = 'stop', 'stop_now'
STOP_MODES: Final = frozenset({STOP, STOP_NOW})
MAX_TEXT: Final = 500
MAX_TASKS_LIMIT: Final = 10_000
#: Who changed a run's status when its caller named nobody (D4 keeps the gap visible rather than guessing).
UNATTRIBUTED: Final = UNATTRIBUTED_SCOPE
#: The supervisor, as the actor of the decision points it sets.
SUPERVISOR: Final = 'supervisor'
#: Why the supervisor ends a run done (7.71.02), on its ``RUNLOG#`` row.
FLOW_FINISHED: Final = 'the flow finished and its coordinator with it'
MAX_ACTOR: Final = 200
#: How often a status change is tried when another write of META races it (a transaction conflict).
STATUS_TRIES: Final = 3
STATUS_PAUSE_S: Final = 0.05


#: Learn's spend row in the run's partition (learning/budget.py, which writes it).
LEARN_SPEND_SK: Final = 'LEARN#spend'


def run_pk(run_id: str) -> str:
    """The run's partition, as the board and the router key it (``WS#<ws>#RUN#<run>``)."""
    return f'WS#{current_ws()}#RUN#{check_run_id(run_id)}'


def meta_key(run_id: str) -> dict[str, str]:
    return {'pk': run_pk(run_id), 'sk': 'META'}


def _registry_key(run_id: str) -> dict[str, str]:
    return {'pk': f'WS#{current_ws()}#RUNS', 'sk': f'RUN#{check_run_id(run_id)}'}


def _in_a_workspace_scope() -> bool:
    """Whether the current scope is a workspace's own, not the deployment's (whose runs need no routing row: a run
    with none is the deployment's, whatever its scope becomes at the migration's cut-over)."""
    return current_ws() != ENGINEERING_SCOPE


def _scope_rows(table: str, run_id: str, now: int) -> list[dict[str, Any]]:
    """(8.00.00) A workspace's run's routing row (where it lives, by its id alone: create-only) and its row in the
    supervisor's walk of every scope's watched runs (shared/engineering_run_scopes.py), as the start's puts."""
    if not _in_a_workspace_scope():
        return []
    return [{'Put': {'TableName': table, 'Item': route_item(run_id, current_ws(), _iso(now)),
                     'ConditionExpression': 'attribute_not_exists(pk)'}},
            {'Put': {'TableName': table, 'Item': active_item(current_ws(), run_id)}}]


#: The runs list's partitions (7.51.00): one per month a run started in.
def runlist_prefix() -> str:
    """In the current engineering scope (engineering/connectors/identity.py ``current_ws``)."""
    return f'WS#{current_ws()}#RUNLIST#'


#: A run's goal as its list row keeps it at most.
MAX_LIST_GOAL: Final = 200


def runlist_key(run_id: str, started_epoch: int) -> dict[str, str]:
    """The run's row in its month's runs list: ``WS#<ws>#RUNLIST#<yyyy-mm>`` / ``RUN#<started_at>#<run>``."""
    started = utc(started_epoch)
    return {'pk': f'{runlist_prefix()}{started.strftime("%Y-%m")}',
            'sk': f'RUN#{started.strftime("%Y-%m-%dT%H:%M:%SZ")}#{check_run_id(run_id)}'}

@dataclass(frozen=True)
class RunCaps:
    """What a person set for the run: its task cap (the board's), and its hard caps on model use."""

    max_tasks: int
    max_tokens: int | None = None
    max_cost_usd: float | None = None

    def __post_init__(self) -> None:
        if not 0 < self.max_tasks <= MAX_TASKS_LIMIT:
            raise RuntimeRefused(f'max_tasks is 1-{MAX_TASKS_LIMIT}')
        if self.max_tokens is not None and self.max_tokens <= 0:
            raise RuntimeRefused('max_tokens is a positive whole number')
        # NaN compares false with everything: a cap of NaN would never trip.
        if self.max_cost_usd is not None and not (math.isfinite(self.max_cost_usd) and self.max_cost_usd > 0):
            raise RuntimeRefused('max_cost_usd is a positive amount')


@dataclass(frozen=True)
class Run:
    run_id: str
    status: str
    started_at: int
    caps: RunCaps
    #: The run's repository connection and its base commit (the board launches the run's agents on them).
    connection: str = ''
    commit: str = ''
    #: The repository's toolchain (an ``egress.REGISTRY_HOSTS`` language): the coordinator's session image.
    language: str = ''
    #: The run's workflow and repository, as its start recorded them (the spend ledger's grouping).
    flow: str = ''
    repo: str = ''
    #: Its flow's monthly budget as the start gave it (copied from the flow: a change applies to the next run), and the
    #: highest alert level the flow passed in ``budget_alert_month`` (the run's flag; 0 for none).
    budget_usd: float | None = None
    budget_alert: int = 0
    budget_alert_month: str = ''
    #: When a person last resumed the whole run (epoch seconds; 0 for never).
    resumed_at: int = 0
    #: The decision point the run waits at ('' when it waits at none): ``budget``, ``coordinator``, ``flow:<step>``…
    waiting_at: str = ''
    #: When a fill of the run's checkout last began before a coordinator's launch (epoch seconds; 0 for never).
    cache_fill_at: int = 0
    #: When the run came to wait at a person (epoch seconds; 0 for never, or before 7.50.00), and when Learn's sweep
    #: took it there (0 for not yet): a run left at a person past its flow's hours learns once (7.50.00).
    needs_human_at: int = 0
    learn_swept_at: int = 0
    #: A person's Stop of the whole run (7.50.03, ``request_stop``): when it was asked (epoch seconds; 0 for none),
    #: how (``stop``: each agent saves a checkpoint, then the run ends; ``stop_now``: at once) and by whom. A run
    #: with one is stopping: it launches no agent and takes no Resume, and it ends once no agent of it is live.
    stop_requested_at: int = 0
    stop_mode: str = ''
    stop_requested_by: str = ''
    #: (7.58.00) The model its start chose for every role ('' for none: each role's own), and each role's choice as the
    #: Registry held it at the start (``harness/model_choice.py``): what its launches apply.
    model_choice: str = ''
    role_models: Mapping[str, str] = field(default_factory=dict)
    #: (8.00.00, G256) The connection's self-managed GitLab instance as the start copied it from the stored connection
    #: ('' for gitlab.com and GitHub): the one extra host the run's dependency steps reach (runtime/egress.py).
    gitlab_host: str = ''

    @property
    def stopping(self) -> bool:
        """A person's Stop is under way: asked, and the run not ended yet."""
        return bool(self.stop_requested_at) and self.status not in ENDED


#: (8.00.00) The reads a hard-capped start makes of its flow's month at most while other starts' holds keep landing.
HOLD_ATTEMPTS: Final = 4


class StartReadFailed(RuntimeRefused):
    """A read a budgeted first start needs (the hard cap's setting, the flow's month total) failed: nothing was
    written, and the start can be asked again. Its own type, so a caller answers it as a passing fault (503), never
    as a refusal a person must act on."""


def _nothing_left(flow: str, month: str, budget: Decimal, state: FlowMonth) -> str:
    """The refusal of a start with nothing left of its flow's month (what was spent, and held by its live runs)."""
    if not state.held:
        return (f'the flow {flow} has spent its monthly budget for {month} (${state.spent:,.2f} of ${budget:,.2f}): '
                'raise its budget, or turn the hard cap off, to start a run of it')
    return (f'the flow {flow} has spent or holds for its live runs its monthly budget for {month} (${state.spent:,.2f} '
            f'spent and ${state.held:,.2f} held, of ${budget:,.2f}): wait for its runs to end, raise its budget, or turn '
            'the hard cap off, to start a run of it')


def hard_capped(caps: RunCaps, *, budget_usd: float, flow: str, run_id: str, table: Any, now: int) -> RunCaps:
    """The administrators' hard cap on a start (settings.py): the run's cost cap is what is left of its flow's month
    (its budget less what the flow spent and what its live hard-capped runs hold), or the cap it was given if smaller,
    held on the flow's month for this run before the run is written (engineering/budget_holds.py, 8.00.00: runs of the
    flow started at once never pass its budget together; the run's settle gives the hold back); ``RuntimeRefused``
    with nothing left, before anything is written. A start that read the month just before another's hold landed
    reads it again (``HOLD_ATTEMPTS``). The month total counts session time and each model's tokens at its price
    (spend.py)."""
    # (the start's own checks first: a budget off its rule, or a flow that cannot key one, is refused for that)
    if budget_of({'monthly_usd': budget_usd})[1]:
        raise RuntimeRefused(BUDGET_RULE)
    if not keyable(flow):
        raise RuntimeRefused('a budget is a flow\'s: the run names its workflow id')
    month = month_of(utc(now))
    budget = Decimal(str(budget_usd))
    for _ in range(HOLD_ATTEMPTS):
        try:
            state = flow_month(table, month, flow)
        except (ClientError, BotoCoreError) as error:   # (as an unreadable setting: the start is refused, saying so)
            raise StartReadFailed(f'the flow {flow}\'s spend this month could not be read: start the run again') from error
        left = budget - state.spent - state.held
        if left <= 0:
            raise RuntimeRefused(_nothing_left(flow, month, budget, state))
        cap = float(left) if caps.max_cost_usd is None else min(caps.max_cost_usd, float(left))
        try:
            held = take_hold(table, month, flow, run_id, Decimal(str(cap)), rev=state.rev, now=utc(now))
        except HoldRaced:
            continue
        except (ClientError, BotoCoreError) as error:
            raise StartReadFailed(f'the flow {flow}\'s budget could not be held: start the run again') from error
        return replace(caps, max_cost_usd=float(held))
    raise StartReadFailed(f'the flow {flow}\'s month kept changing: start the run again')


class RunExists(RuntimeRefused):
    """The run was started already."""


class RunNotActive(RuntimeRefused):
    """The run is not active (never started, or ended)."""


def utc(epoch: float) -> datetime:
    """``epoch`` as an aware UTC time: every time this module writes or measures a month by is read through it."""
    return datetime.fromtimestamp(epoch, UTC)


def _iso(epoch: int) -> str:
    return utc(epoch).isoformat().replace('+00:00', 'Z')


def _text(value: str) -> str:
    return value[:MAX_TEXT]


def _actor(actor: str) -> str:
    """Who made a change, as recorded: its printable characters, at most ``MAX_ACTOR``; ``UNATTRIBUTED`` for none. Never
    refused: a stop never fails over its audit label."""
    return ''.join(char for char in actor if char.isprintable())[:MAX_ACTOR] or UNATTRIBUTED


def _role_models(raw: object) -> dict[str, str]:
    """META's ``role_models`` (7.58.00) as written: each role's choice, text only ({} for none)."""
    if not isinstance(raw, Mapping):
        return {}
    return {str(role): value for role, value in raw.items() if isinstance(value, str) and value}


def transaction_conflict(error: ClientError) -> bool:
    """The transaction lost a race with another write of one of its items (worth one more try)."""
    return TRANSACTION_CONFLICT in cancellation_codes(error)


def _history(run_id: str, *, status: str, actor: str, now: int, reason: str = '',
             via: Mapping[str, str] | None = None, detail: str = '') -> list[dict[str, Any]]:
    """The change's own row (D4) and its actor row: a random suffix keeps two changes in one second apart, so a
    history write never fails the change it records. ``via``: an engineering agent's start, the agent, its run and its
    trigger. ``detail``: what happened, in plain words, beside a decision point's ``reason`` (7.51.03). (8.00.00,
    streams A5 and R3A) The row in the run's audit partition, who made the change on an actor row of the run's own
    partition (engineering/run_history.py ``plain_rows``)."""
    at = _iso(now)
    item: dict[str, Any] = {'pk': run_pk(check_run_id(run_id)), 'sk': f'RUNLOG#{at}#{status}#{secrets.token_hex(4)}',
                            'kind': 'run_status', 'status': status, 'actor': _actor(actor), 'at': at}
    if reason:
        item['reason'] = reason
    if detail:
        item['detail'] = detail
    if via:
        item['via'] = dict(via)
    return plain_rows(item, None, current_ws(), run_id)


def pull_request_mode(definition: str) -> str:
    """``draft`` when the flow's settings (the start step's ``data.params``: ``{memory, learn, pr}``) say ``pr:
    draft``, else ``ready``: a run with no flow, a flow that says nothing, or one whose text does not read. Read from
    the flow's text as the start was handed it, the definition the run's copy is made of."""
    try:
        parsed = json.loads(definition) if definition else None
    except ValueError:
        return PULL_REQUEST_READY
    return PULL_REQUEST_DRAFT if flow_settings(parsed)['pr'] == PULL_REQUEST_DRAFT else PULL_REQUEST_READY


def _flow_copy(run_id: str, flow: str, definition: str, revision: object, now: int) -> list[dict[str, Any]]:
    """The run's ``FLOW`` row: the flow's definition, checked again here (the server's own rules, an engineering
    flow, one the conductor can follow) and written as the stored form of what passed; ``RuntimeRefused`` before
    anything is written otherwise."""
    if not keyable(flow):
        raise RuntimeRefused('a flow\'s copy is a flow\'s: the run names its workflow id')
    if type(revision) is not int or revision < 1:   # (never a bool, which is an int too)
        raise RuntimeRefused('the flow\'s revision is a whole number from 1')
    checked = workflow_schema.validate_definition(workflow_schema.decode_definition(definition))
    if checked.definition is None or checked.definition.get('schema') != workflow_schema.SCHEMA_V2:
        raise RuntimeRefused('the run\'s flow is not an engineering flow the server\'s rules pass: save it again')
    try:
        Flow.from_definition(checked.definition)
    except FlowError as error:
        raise RuntimeRefused(str(error)) from error
    return [flow_item(run_pk(run_id), workflow_id=flow, revision=revision,
                      definition=workflow_schema.encode_definition(checked.definition), at=_iso(now))]


_SERIALIZER: Final = TypeSerializer()


def _typed(item: Mapping[str, Any]) -> dict[str, Any]:
    """A resource table's item in the low-level shape (``{'S': ...}``), as the board's and the flow's readers take it."""
    return {name: _SERIALIZER.serialize(value) for name, value in item.items()}


def _failure_count(item: Mapping[str, Any], now: int) -> tuple[int, int]:
    """``(cache_failures, cache_failing_since)`` of a META row's attributes (a row without them: the first, now)."""
    return int(item.get('cache_failures', 1)), int(item.get('cache_failing_since', now))


def _check_gitlab_host(host: str) -> None:
    """(8.00.00, G256) A start's ``gitlab_host``: a self-managed instance's name as the stored connection holds it
    (``gitlab_instance.parse_host``'s rule, already in its stored form, never gitlab.com); else ``RuntimeRefused``."""
    try:
        if parse_host(host) == host and not is_default(host):
            return
    except HostRefused:
        pass
    raise RuntimeRefused('gitlab_host is the connection\'s self-managed GitLab instance, as its row stores it')


def _issue_item(issue: int, host: str, repo: str, verified: bool = False, instance: str = '') -> dict[str, Any] | None:
    """META's ``issue`` for the issue a run starts from (``run_links.py``), None for none (0); ``verified`` once the
    host confirmed it (an engineering agent's start, 7.47.00); on the connection's self-managed GitLab ``instance``
    when it names one (8.00.00); ``RuntimeRefused``, before anything is written, for a number off the rule or a
    repository or host it cannot be addressed on."""
    if not issue:
        return None
    link = issue_link(host, repo, issue, instance)
    if link is None:
        raise RuntimeRefused('an issue is a number from 1, of the repository of a connection on a known host')
    return replace(link, verified=verified).item()


def _review_item(review: Mapping[str, Any] | None, repo: str, commit: str,
                 instance: str = '') -> dict[str, Any] | None:
    """(8.00.00) META's ``review`` for the pull request a review run was started on (``run_links.ReviewLink``: its
    host, number, head commit and base branch, as the start read them through the broker, or a restart copied them;
    its address rebuilt on the connection's self-managed GitLab ``instance`` when the run names one, never one the
    review itself names), None for none; ``RuntimeRefused``, before anything is written, for one off the rule, on
    another repository's address, or whose head is not the run's commit (a review runs on its pull request's head)."""
    if not review:
        return None
    number = review.get('number')
    whole = int(number) if isinstance(number, int | Decimal) and not isinstance(number, bool) else 0
    link = review_link(str(review.get('host', '')), repo, whole, str(review.get('commit', '')),
                       str(review.get('base', '')), instance)
    if link is None or link.commit != commit:
        raise RuntimeRefused('a review is a pull request of the run\'s repository on a known host, its head commit '
                             'the run\'s commit')
    return link.item()


#: An engineering agent's run (7.47.00): the agent, its run and the trigger that started it, and what it carries of the
#: reviews it starts from (ids, their top category and count; never text) or the PRD it builds from (its ids).
_VIA_TRIGGERS: Final = frozenset({'manual', 'schedule', 'new_reviews', 'threshold', 'github_issue'})
_ROW_ID: Final = re.compile(r'[A-Za-z0-9_.:-]{1,128}')
_FEEDBACK_ID: Final = re.compile(r'[\x21-\x7e]{1,256}')
MAX_FEEDBACK_IDS: Final = 50
_MAX_CATEGORY: Final = 200


def _via(raw: object) -> dict[str, str] | None:
    if raw is None:
        return None
    if not (isinstance(raw, Mapping) and set(raw) == {'agent_id', 'agent_run_id', 'trigger'}
            and agents_store.is_agent_id(raw['agent_id']) and agents_store.is_run_id(raw['agent_run_id'])
            and raw['trigger'] in _VIA_TRIGGERS):
        raise RuntimeRefused('via is {agent_id, agent_run_id, trigger}: the agent, its run and its trigger')
    return {key: str(raw[key]) for key in ('agent_id', 'agent_run_id', 'trigger')}


def _feedback_ok(raw: Mapping[str, Any]) -> bool:
    ids, count, category = raw.get('ids'), raw.get('count'), raw.get('category')
    if (not set(raw) <= {'ids', 'count', 'category', REVIEW_HASHES_FIELD} or not isinstance(ids, list)
            or len(ids) > MAX_FEEDBACK_IDS):
        return False
    if not all(isinstance(each, str) and _FEEDBACK_ID.fullmatch(each) for each in ids):
        return False
    if type(count) is not int or not len(ids) <= count <= 10_000_000:
        return False
    if REVIEW_HASHES_FIELD in raw and not _review_hashes_ok(raw[REVIEW_HASHES_FIELD], ids):
        return False
    return category is None or (isinstance(category, str) and 0 < len(category) <= _MAX_CATEGORY)


def _review_hashes_ok(raw: object, ids: list[str]) -> bool:
    """(8.00.00) ``review_hashes``: per cited id, at most ``MAX_HASHED_SENTENCES`` sentence hashes of their form
    (shared/review_sentences.py), never text."""
    return isinstance(raw, Mapping) and set(raw) <= set(ids) and all(
        isinstance(found, list) and 0 < len(found) <= MAX_HASHED_SENTENCES
        and all(isinstance(one, str) and SENTENCE_HASH_RE.fullmatch(one) for one in found)
        for found in raw.values())


def _feedback(raw: object) -> dict[str, Any] | None:
    if raw is None:
        return None
    if not isinstance(raw, Mapping) or not _feedback_ok(raw):
        raise RuntimeRefused(f'feedback is {{ids (at most {MAX_FEEDBACK_IDS} feedback ids), count, category, '
                             f'review_hashes?}}')
    kept: dict[str, Any] = {'ids': list(raw['ids']), 'count': raw['count'], 'category': raw.get('category')}
    if raw.get(REVIEW_HASHES_FIELD):
        kept[REVIEW_HASHES_FIELD] = {str(review): list(found) for review, found in raw[REVIEW_HASHES_FIELD].items()}
    return kept


def _prd(raw: object) -> dict[str, str] | None:
    if raw is None:
        return None
    if not (isinstance(raw, Mapping) and set(raw) == {'project_id', 'document_id'}
            and all(isinstance(raw[k], str) and _ROW_ID.fullmatch(raw[k]) for k in raw)):
        raise RuntimeRefused('prd is {project_id, document_id}')
    return {'project_id': str(raw['project_id']), 'document_id': str(raw['document_id'])}


@dataclass(frozen=True)
class RunOrigin:
    """Where an engineering agent's run came from (7.47.00), each checked before anything is written: ``via`` (on its
    first ``RUNLOG#`` row, D4), ``feedback`` and ``prd`` (on META)."""

    via: dict[str, str] | None = None
    feedback: dict[str, Any] | None = None
    prd: dict[str, str] | None = None

    @classmethod
    def of(cls, event: Mapping[str, Any]) -> RunOrigin:
        return cls(via=_via(event.get('via')), feedback=_feedback(event.get('feedback')), prd=_prd(event.get('prd')))


def flow_step(reason: str) -> str:
    """The flow's step a decision point names (``flow:<step>``), '' for any other decision point."""
    return reason.removeprefix(DECISION_PREFIX) if reason.startswith(DECISION_PREFIX) else ''


class RunStore:
    def __init__(self, table: Any, gate_records: ReadRecord | None = None, reviews: ReadReview | None = None) -> None:
        """``gate_records``: a gate record by its key, the GO ledger's read of a flow's quality gate verdict (None:
        the verdicts the board recorded, else none taken for a GO); ``reviews`` (7.608.00): a plan reviewer's
        ``voc-review/1`` record by its key, a plan check's round (None: every round unread, never a pass)."""
        self._table = table
        self._gate_records = gate_records
        self._reviews = reviews
        #: The runs' copies of their flows, once read (create-only: never changed), at most ``CACHED_FLOWS``.
        self._flow_copies: dict[str, Flow] = {}
        #: The gate verdicts and (7.608.00) plan check rounds a plan read at a decision point, to keep once the run is
        #: there (``keep_verdicts``).
        self._unkept: dict[str, tuple[Plan, list[Task], Mapping[tuple[str, str], str],
                                      Mapping[tuple[str, str], str]]] = {}

    def start(self, run_id: str, *, caps: RunCaps, now: int, goal: str = '', repo: str = '', flow: str = '',
              connection: str = '', commit: str = '', language: str = '', actor: str = '',
              budget_usd: float | None = None, flow_definition: str = '', flow_revision: int = 0,
              default_branch: str = '', issue: int = 0, host: str = '', issue_verified: bool = False,
              issue_repo: str = '', review: Mapping[str, Any] | None = None,
              origin: RunOrigin | None = None, parent: Mapping[str, Any] | None = None,
              extra: tuple[Mapping[str, Any], ...] = (), coordinator_seed: str = '', model_choice: str = '',
              role_models: Mapping[str, str] | None = None, gitlab_host: str = '', dial: str = '') -> None:
        """Write the run's ``META`` and list it for the supervisor; ``RunExists`` when it was started already.

        ``connection`` and ``commit`` (a full object id), when given, are what the board's ``launch`` op starts the
        run's agents on: read from here, never from the agent asking; ``language``, the repository's toolchain,
        is the image its coordinator runs in. ``budget_usd``, the flow's monthly budget (its ``budget.monthly_usd``,
        under the flow's own rule), is what the alerts measure the flow's month against. ``flow_definition``, the
        stored flow's definition as its JSON text (at ``flow_revision``), is copied into the run's own ``FLOW`` row in
        the same transaction, create-only (``engineering/flow/record.py``): the run follows that copy, whatever the
        flow becomes; refused before anything is written when it is not an engineering flow the conductor can
        follow. ``issue``, the issue the run was started from (0 for none), on ``repo`` (a fork's: its upstream,
        ``issue_repo``, 7.57.00) at ``host`` (the stored
        connection's kind), goes into META's ``issue`` with its address, once, as given: not read from the host
        (``engineering/run_links.py``), unless the start read it through the broker (``issue_verified``: an
        engineering agent's run, 7.47.00). ``review`` (8.00.00): the pull request a review run was started on
        (``_review_item``), into META's ``review``, once. ``origin``: an engineering agent's run, its ``via`` on the
        first ``RUNLOG#`` row (D4) and its ``feedback`` and ``prd`` on META. A child run (7.51.00, ``runtime/restart.py``):
        ``parent`` (``{run_id, mode, by, at}``) on META and its list row, ``extra`` (the parent's ``CHILD#`` row, the
        inherited steps' rows) create-only in the same transaction, and ``coordinator_seed`` the seed its coordinate
        task names. Every start writes its runs list row (``runlist_key``) in the transaction too. ``model_choice`` and
        ``role_models`` (7.58.00, checked by the caller: ``harness/model_choice.py``): the model chosen for every role
        of the run, and each role's choice the Registry held, on META as given (none: nothing written). ``gitlab_host``
        (8.00.00, G256): the connection's self-managed GitLab instance, as its stored row names it ('' for gitlab.com
        and GitHub), on META: the run's issue and review links and its dependency step's egress (``Run.gitlab_host``)
        are there. ``dial`` (8.00.00, G173): the way of working of the person who started it, as the start read it
        (``connectors/dial.py``, failing closed: one of ``shared.ai_mode.MODES``), on META: what the conductor makes of
        its committing steps (``flow/dial_steps.py``); '' writes none (the run is held by the broker alone, as a run
        started before 8.00.00)."""
        if dial and dial not in MODES:
            raise RuntimeRefused(f'a run\'s way of working is one of {", ".join(MODES)}')
        if connection:
            check_id('connection', connection)
        if gitlab_host:
            _check_gitlab_host(gitlab_host)
        issue_item = _issue_item(issue, host, issue_repo or repo, issue_verified, gitlab_host)
        review_item = _review_item(review, repo, commit, gitlab_host)
        origin = origin or RunOrigin()
        if commit and not COMMIT_RE.match(commit):
            raise RuntimeRefused('a commit is a full hexadecimal object id')
        if language and language not in REGISTRY_HOSTS:
            raise RuntimeRefused(f'no toolchain image for language {language!r}')
        if budget_usd is not None and budget_of({'monthly_usd': budget_usd})[1]:
            raise RuntimeRefused(BUDGET_RULE)
        if budget_usd is not None and not keyable(flow):
            # (its alerts and its cap are keyed by the flow: one that cannot be a key would measure nothing)
            raise RuntimeRefused('a budget is a flow\'s: the run names its workflow id')
        copy = _flow_copy(run_id, flow, flow_definition, flow_revision, now) if flow_definition else []
        name = self._table.name
        meta: dict[str, Any] = {**meta_key(run_id), 'run_id': run_id, 'status': 'active', 'started_at': _iso(now),
                                'started_epoch': now, 'max_tasks': caps.max_tasks, 'goal': _text(goal),
                                # The connection's stored default branch at the start: the broker's, once the host
                                # confirms it has it (connectors/records.py); '' for the host's own.
                                'repo': _text(repo), 'default_branch': _text(default_branch), 'flow': _text(flow), 'connection': connection, 'commit': commit,
                                'language': language, 'agent_count': 1,
                                'pull_request': pull_request_mode(flow_definition),
                                # Whose way of working the broker's dial reads (connectors/dial.py): the person
                                # who started the run, '' for none (then nothing is pushed: Human-driven).
                                'started_by': _actor(actor) if actor else ''}
        optional = {'max_tokens': caps.max_tokens,
                    'max_cost_usd': None if caps.max_cost_usd is None else str(caps.max_cost_usd),
                    'budget_usd': None if budget_usd is None else str(budget_usd), 'issue': issue_item,
                    'review': review_item,
                    # (7.57.00: a fork run's issue is its upstream's, run_links.py issue_of)
                    'issue_repo': issue_repo if issue_item is not None and issue_repo else None,
                    'feedback': origin.feedback, 'prd': origin.prd, 'parent': dict(parent) if parent else None,
                    'model_choice': model_choice or None, 'role_models': dict(role_models) if role_models else None,
                    'gitlab_host': gitlab_host or None, 'dial': dial or None}
        meta.update({key: value for key, value in optional.items() if value is not None})
        listed: dict[str, Any] = {**runlist_key(run_id, now), 'kind': 'run_list', 'run_id': run_id, 'flow': _text(flow),
                                  'goal': _text(goal)[:MAX_LIST_GOAL], 'status': 'active', 'started_at': _iso(now)}
        if parent:
            listed['parent'] = dict(parent)
        # The run coordinator's task, open for it alone (the board's: it claims it like any agent, so the supervisor
        # watches it by its lease).
        coordinate = BoardStore.coordinate_items(current_ws(), run_id, at=_iso(now), seed_key=coordinator_seed)
        try:
            self._table.meta.client.transact_write_items(TransactItems=[
                {'Put': {'TableName': name, 'Item': meta, 'ConditionExpression': 'attribute_not_exists(pk)'}},
                {'Put': {'TableName': name, 'Item': {**_registry_key(run_id), 'run_id': run_id}}},
                *_scope_rows(name, run_id, now),
                *({'Put': {'TableName': name, 'Item': item, 'ConditionExpression': 'attribute_not_exists(sk)'}}
                  for item in (*coordinate, *copy, listed, *extra)),
                *({'Put': {'TableName': name, 'Item': row, 'ConditionExpression': 'attribute_not_exists(sk)'}}
                  for row in _history(run_id, status='active', actor=actor, now=now, via=origin.via)),  # (D1)
            ])
        except ClientError as error:
            if is_key_collision(error, put_index=0):
                raise RunExists(f'run {run_id} was started already') from error
            raise

    def _update_status(self, run_id: str, history: Sequence[dict[str, Any]], expression: str, condition: str,
                       values: dict[str, Any], also: tuple[dict[str, Any], ...] = ()) -> None:
        """META's status change and its ``history`` rows (``_history``: the log row and its actor row; and the
        create-only rows ``also``), together:
        ``RunNotActive`` when META's condition fails, tried again (``STATUS_TRIES`` in all) when another write of META
        raced it."""
        name = self._table.name
        update = {'TableName': name, 'Key': meta_key(run_id), 'ConditionExpression': condition,
                  'UpdateExpression': expression, 'ExpressionAttributeNames': {'#status': 'status'},
                  'ExpressionAttributeValues': {**values, ':human': 'needs_human'}}
        lost: ClientError | None = None   # (the last try's lost race, raised once the tries are spent)
        for tries in range(STATUS_TRIES):   # (the count is the loop's only bound)
            if lost is not None:
                time.sleep(STATUS_PAUSE_S * tries)   # the racing write is in flight: give it time to land
            try:
                self._table.meta.client.transact_write_items(TransactItems=[
                    {'Update': update},
                    *({'Put': {'TableName': name, 'Item': item, 'ConditionExpression': 'attribute_not_exists(sk)'}}
                      for item in (*history, *also))])   # (D1)
            except ClientError as error:
                if is_key_collision(error, put_index=0):
                    raise RunNotActive(f'run {run_id} is not active') from error
                if not transaction_conflict(error):
                    raise
                lost = error
            else:
                return
        if lost is not None:
            raise lost

    def end(self, run_id: str, status: str, *, now: int, actor: str = '', reason: str = '') -> None:
        """End a live run with ``status`` (it stays listed until ``release``); ``RunNotActive`` when it is not live.
        ``reason``: why, on its ``RUNLOG#`` row (a person's Stop says how they stopped it)."""
        if status not in ENDED:
            raise RuntimeRefused(f'a run ends as one of {sorted(ENDED)}')
        self._update_status(run_id, _history(run_id, status=status, actor=actor, now=now, reason=_text(reason)),
                            'SET #status = :status, ended_at = :ended', '#status IN (:active, :human)',
                            {':status': status, ':ended': _iso(now), ':active': 'active'})
        self._listed(run_id, status, ended_at=_iso(now))

    def _listed(self, run_id: str, status: str, *, ended_at: str = '') -> None:
        """The run's list row kept current (7.51.00): its status, and at its end its time and cost (``cost_usd``, its
        agents' and Learn's, and ``learn_cost_usd``, Learn's alone). Best effort after the change itself (META is the
        record): a run started before the list existed has no row, and one that cannot be updated now is logged."""
        run = self.get(run_id)
        if run is None:
            return
        expression, values = 'SET #status = :status', {':status': status}
        if ended_at:
            learn = self._table.get_item(Key={'pk': run_pk(run_id), 'sk': LEARN_SPEND_SK},
                                         ConsistentRead=True).get('Item') or {}
            expression += ', ended_at = :ended, cost_usd = :cost, learn_cost_usd = :learn'
            values |= {':ended': ended_at, ':cost': Decimal(str(round(self.spend(run_id)[1], 6))),
                       ':learn': Decimal(str(learn.get('cost_usd', 0)))}
        try:
            self._table.update_item(Key=runlist_key(run_id, run.started_at), UpdateExpression=expression,
                                    ConditionExpression='attribute_exists(pk)',
                                    ExpressionAttributeNames={'#status': 'status'}, ExpressionAttributeValues=values)
        except ClientError as error:
            if not is_conditional_check_failure(error):
                logger.warning('engineering runs: a run\'s list row was not updated',
                               extra={'run_id': run_id, 'status': status})
        except BotoCoreError:
            logger.warning('engineering runs: a run\'s list row was not updated', extra={'run_id': run_id})

    def request_stop(self, run_id: str, *, mode: str, now: int, actor: str) -> None:
        """A person's Stop of the whole run (7.50.03), recorded on META before anything else moves: when it was first
        asked (a second Stop keeps that time, so its grace is never extended), how (``stop`` or ``stop_now``: a Stop
        now after a Stop outranks it) and by whom. From then on the run launches no agent (``SessionStore.create``) and
        takes no Resume; it ends once no agent of it is live (``runtime/stop.py``). ``RunNotActive`` when the run is
        not live (never started, or ended)."""
        if mode not in STOP_MODES:
            raise RuntimeRefused(f'a stop is one of {sorted(STOP_MODES)}')
        try:
            self._table.update_item(
                Key=meta_key(run_id),
                UpdateExpression=('SET stop_requested_at = if_not_exists(stop_requested_at, :now), stop_mode = :mode, '
                                  'stop_requested_by = :actor'),
                ConditionExpression='#status IN (:active, :human)',
                ExpressionAttributeNames={'#status': 'status'},
                ExpressionAttributeValues={':now': now, ':mode': mode, ':actor': _actor(actor), ':active': 'active',
                                           ':human': 'needs_human'})
        except ClientError as error:
            if is_conditional_check_failure(error):
                raise RunNotActive(f'run {run_id} is not live') from error
            raise

    def record_signal(self, run_id: str, signal: str, *, actor: str, now: int, agent_id: str = '', task_id: str = '',
                      attempt: int = 0, restart_from: str = '', note: str = '') -> str:
        """A person's signal to the run or to one of its agents (7.51.02: voc-engineering-start's ``signal_run``,
        runtime/run_signals.py), on a ``RUNLOG#`` row of its own, ``kind`` ``signal`` (D4: who asked what of whom, when
        and, with their ``note``, why), written before it is handed on, as a person's Stop is recorded with its change.
        Create-only; its random suffix keeps two in one second apart. (8.00.00, stream A5) The note is a row of its own,
        written with it (engineering/run_history.py). Answers the row's sort key."""
        at = _iso(now)
        item: dict[str, Any] = {'pk': run_pk(run_id), 'sk': f'RUNLOG#{at}#signal#{secrets.token_hex(4)}',
                                'kind': 'signal', 'signal': signal, 'actor': _actor(actor), 'at': at}
        if agent_id:
            item |= {'agent_id': agent_id, 'task_id': task_id, 'attempt': attempt}
        if restart_from:
            item['restart_from'] = restart_from
        if note:
            item['note'] = _text(note)
        rows = plain_rows(item, 'note', current_ws(), run_id)
        # (the resource's client serialises plain values itself, as this module's other transactions on it)
        self._table.meta.client.transact_write_items(TransactItems=[
            {'Put': {'TableName': self._table.name, 'Item': row, 'ConditionExpression': 'attribute_not_exists(sk)'}}
            for row in rows])
        return str(item['sk'])

    def needs_human(self, run_id: str, reason: str, *, now: int, actor: str = SUPERVISOR, detail: str = '') -> None:
        """The run waits at a human decision point (its agents are held, and none is launched, meanwhile). One it
        already waits at for the same reason changes nothing; the 30-day one is never replaced by another. ``actor``
        is the history's: the supervisor's own, or the start's or Resume's whose coordinator did not launch.
        ``detail`` (7.51.03): what sent it there, in plain words (a checkout that failed: its step, exit code and
        stderr), on its ``RUNLOG#`` row and on META (``needs_human_detail``, until the run is resumed). (8.00.00, Q7)
        Its email addresses are replaced before it is written (shared/pii_redaction.py ``without_emails``): the
        history row is create-only in the run's audit partition, so no erasure could take out an address a host
        echoed into it."""
        reason, detail = _text(reason), _text(without_emails(detail))
        values: dict[str, Any] = {':reason': reason, ':active': 'active', ':thirty': 'thirty_days', ':at': now}
        expression = 'SET #status = :human, needs_human = :reason, needs_human_at = :at'
        if detail:
            expression += ', needs_human_detail = :detail'
            values[':detail'] = detail
        else:
            expression += ' REMOVE needs_human_detail'
        try:
            self._update_status(run_id, _history(run_id, status='needs_human', actor=actor, now=now,
                                                 reason=reason, detail=detail),
                                expression,
                                '#status = :active OR (#status = :human AND needs_human <> :reason '
                                'AND needs_human <> :thirty)',
                                values)
            self._listed(run_id, 'needs_human')
        except RunNotActive:
            run = consistent_item(self._table, meta_key(run_id))
            if run is not None and run.get('status') == 'needs_human':
                return   # at a decision point already: this one's reason, or the 30-day one, which only a stop ends
            raise

    def resume(self, run_id: str, *, now: int, actor: str = '', only_from: str = '') -> str:
        """A person resumed the run from its decision point: active again; ``RunNotActive`` when it was not waiting.
        ``resumed_epoch`` records when, in whole seconds (the supervisor gives a Resume's new coordinator its own launch
        window, and a coordinate task its coordinator ended done before it is reopened:
        ``BoardLeases.coordinator_to_start``). At a flow step's decision point (``flow:<step>``) it is also that
        person's decision on the step, a create-only ``STEP#<step>#decision#…`` row in the same transaction, held to
        the decision point read (D4: who and when; the conductor passes the step, or gives a blocked one another try:
        7.104.00, every task of it that ended unfinished by the end of the decision's second, ``now``:
        ``conductor.decided_since``, which states that window and why it is accepted).
        ``only_from``: only off that decision point (``RunNotActive`` at any other: a Resume a fill
        carries on never passes a point the person did not see). The step decided on, '' for none (7.71.04: the
        Resume then tries it again, ``step_retry.py``)."""
        waiting = self.get(run_id)
        if waiting is None:   # (never started: refused before any write, as META's condition would refuse it)
            raise RunNotActive(f'run {run_id} is not active')
        step = flow_step(waiting.waiting_at)
        condition, values = '#status = :human AND needs_human <> :thirty', {':active': 'active',
                                                                             ':thirty': 'thirty_days', ':now': now}
        also: tuple[dict[str, Any], ...] = ()
        if only_from:
            condition += ' AND needs_human = :only'
            values[':only'] = only_from
            step = ''
        if step:
            condition += ' AND needs_human = :point'
            values[':point'] = f'{DECISION_PREFIX}{step}'
            also = (decision_item(run_pk(run_id), step, actor=_actor(actor), at=_iso(now),
                                  nonce=secrets.token_hex(4)),)
        # Never off the 30-day decision point, which offers only "stop".
        self._update_status(run_id, _history(run_id, status='active', actor=actor, now=now, reason='resumed'),
                            'SET #status = :active, resumed_epoch = :now REMOVE needs_human, needs_human_detail',
                            condition, values, also)
        self._listed(run_id, 'active')
        return step

    def release(self, run_id: str) -> None:
        """No agent of the ended run is live: the supervisor stops watching it (idempotent): its scope's row and its
        row in every scope's list, together (8.00.00), so the tick never loses a scope whose run is still listed."""
        name = self._table.name
        if not _in_a_workspace_scope():
            self._table.delete_item(Key=_registry_key(run_id))
            return
        self._table.meta.client.transact_write_items(TransactItems=[
            {'Delete': {'TableName': name, 'Key': _registry_key(run_id)}},
            {'Delete': {'TableName': name, 'Key': active_key(current_ws(), run_id)}}])

    def get(self, run_id: str) -> Run | None:
        item = consistent_item(self._table, meta_key(run_id))
        if item is None:
            return None
        cost = item.get('max_cost_usd')
        caps = RunCaps(max_tasks=int(item['max_tasks']),
                       max_tokens=int(item['max_tokens']) if item.get('max_tokens') is not None else None,
                       max_cost_usd=float(cost) if cost is not None else None)
        budget = item.get('budget_usd')
        return Run(run_id=run_id, status=str(item['status']), started_at=int(item['started_epoch']), caps=caps,
                   connection=str(item.get('connection', '')), commit=str(item.get('commit', '')),
                   language=str(item.get('language', '')), flow=str(item.get('flow', '')),
                   repo=str(item.get('repo', '')), budget_usd=float(budget) if budget is not None else None,
                   budget_alert=int(item.get('budget_alert', 0)),
                   budget_alert_month=str(item.get('budget_alert_month', '')),
                   resumed_at=int(item.get('resumed_epoch', 0)),
                   cache_fill_at=int(item.get('cache_fill_at', 0)),
                   waiting_at=str(item.get('needs_human', '')) if item.get('status') == 'needs_human' else '',
                   needs_human_at=int(item.get('needs_human_at', 0)),
                   learn_swept_at=int(item.get('learn_swept_at', 0)),
                   stop_requested_at=int(item.get('stop_requested_at', 0)),
                   stop_mode=str(item.get('stop_mode', '')), stop_requested_by=str(item.get('stop_requested_by', '')),
                   model_choice=str(item.get('model_choice', '')), role_models=_role_models(item.get('role_models')),
                   gitlab_host=str(item.get('gitlab_host', '')))

    def flag_budget(self, run_id: str, month: str, level: int) -> None:
        """Flag the run with the highest alert level its flow passed in ``month`` (for the run monitor and its
        reports): only ever upward within a month, never on a run that is gone."""
        try:
            self._table.update_item(
                Key=meta_key(run_id),
                UpdateExpression='SET budget_alert = :level, budget_alert_month = :month',
                ConditionExpression=('attribute_exists(pk) AND (attribute_not_exists(budget_alert) '
                                     'OR budget_alert_month < :month '
                                     'OR (budget_alert_month = :month AND budget_alert < :level))'),
                ExpressionAttributeValues={':level': level, ':month': month})
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise

    def mark_learn_swept(self, run_id: str, *, now: int) -> bool:
        """Learn's sweep takes the run, left at a person (7.50.00): ``learn_swept_at`` set once, only while it still
        waits there; False when it was taken already, or has moved on."""
        try:
            self._table.update_item(Key=meta_key(run_id), UpdateExpression='SET learn_swept_at = :now',
                                    ConditionExpression='#status = :human AND attribute_not_exists(learn_swept_at)',
                                    ExpressionAttributeNames={'#status': 'status'},
                                    ExpressionAttributeValues={':now': now, ':human': 'needs_human'})
        except ClientError as error:
            if is_conditional_check_failure(error):
                return False
            raise
        return True

    def mark_cache_fill(self, run_id: str, *, now: int) -> None:
        """A fill of the run's checkout began before its coordinator's launch (``cache_fill_at``): the supervisor
        gives that launch the fill's longer window (``supervisor.COORDINATOR_FILL_LAUNCH_SECONDS``)."""
        try:
            self._table.update_item(Key=meta_key(run_id), UpdateExpression='SET cache_fill_at = :now',
                                    ConditionExpression='attribute_exists(pk)', ExpressionAttributeValues={':now': now})
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise

    def count_cache_failure(self, run_id: str, *, now: int, window: int, reset_after: int) -> tuple[int, int]:
        """One more transient checkout-cache failure on the run's META (``cache_failures``, a fill a board launch
        handed on while the coordinator works): how many there have been in a row, and when the streak began
        (``cache_failing_since``: its first failure, kept until a fill lands or a launch finds the entry ready, so a
        streak of failures far apart is still seen as long). Failures within ``window`` seconds of the last one
        counted are one spell (one host outage, met by several racing fills): they are not counted again
        (``cache_failed_at``); one more than ``reset_after`` seconds after the last starts the count again at 1."""
        values = {':one': 1, ':now': now}
        try:   # (a first failure, or one long after the last: the count starts again; the streak's start stays)
            answer = self._table.update_item(
                Key=meta_key(run_id),
                UpdateExpression='SET cache_failures = :one, cache_failed_at = :now, '
                                 'cache_failing_since = if_not_exists(cache_failing_since, :now)',
                ConditionExpression='attribute_exists(pk) AND (attribute_not_exists(cache_failed_at) '
                                    'OR cache_failed_at <= :stale)',
                ExpressionAttributeValues={**values, ':stale': now - reset_after}, ReturnValues='ALL_NEW')
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
        else:
            return _failure_count(answer.get('Attributes', {}), now)
        try:
            answer = self._table.update_item(
                Key=meta_key(run_id),
                UpdateExpression='ADD cache_failures :one SET cache_failed_at = :now, '
                                 'cache_failing_since = if_not_exists(cache_failing_since, :now)',
                ConditionExpression='attribute_exists(pk) AND (attribute_not_exists(cache_failed_at) '
                                    'OR cache_failed_at <= :before)',
                ExpressionAttributeValues={**values, ':before': now - window}, ReturnValues='ALL_NEW')
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
            item = self._table.get_item(Key=meta_key(run_id), ConsistentRead=True,
                                        ProjectionExpression='cache_failures, cache_failing_since').get('Item') or {}
            return _failure_count(item, now)
        return _failure_count(answer.get('Attributes', {}), now)

    def clear_cache_failures(self, run_id: str) -> None:
        """The run's count of transient checkout-cache failures back to none (a fill landed)."""
        try:
            self._table.update_item(Key=meta_key(run_id),
                                    UpdateExpression='REMOVE cache_failures, cache_failed_at, cache_failing_since',
                                    ConditionExpression='attribute_exists(cache_failures)')
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise

    def typed_rows(self, run_id: str, prefix: str) -> list[dict[str, Any]]:
        """The run's rows of a kind, in the low-level shape the board's and the flow's readers take."""
        query = {'KeyConditionExpression': 'pk = :run AND begins_with(sk, :p)', 'ConsistentRead': True,
                 'ExpressionAttributeValues': {':run': run_pk(run_id), ':p': prefix}}
        return [_typed(item) for item in iter_query(self._table, query)]

    def flow_revision(self, run_id: str) -> int:
        """The revision of the flow the run's start copied (0: it was started without one)."""
        item = consistent_item(self._table, {'pk': run_pk(run_id), 'sk': FLOW_SK})
        revision = (item or {}).get('revision', 0)
        return int(revision) if isinstance(revision, int | Decimal) and not isinstance(revision, bool) else 0

    def flow_definition(self, run_id: str) -> dict[str, Any] | None:
        """The run's own copy of its flow, as stored (None: it was started without one): what a launch reads a
        step's skill pin from, and the run's end its ``learn`` settings (7.50.00). One consistent read of its
        ``FLOW`` row; FlowError for a copy that cannot be read."""
        item = consistent_item(self._table, {'pk': run_pk(run_id), 'sk': FLOW_SK})
        return None if item is None else copied_definition(_typed(item))

    def flow_plan(self, run_id: str, *, keep_verdicts: bool = False) -> Plan | None:
        """The conductor's plan for the run (None: it was started without a flow): its copy of its flow, kept once
        read (it never changes), then its tasks, its step rows and META read now (engineering/flow/record.py).
        ``keep_verdicts``: at a decision point, each gate verdict read from its record is kept, create-only, as the
        board keeps it (``STEP#<gate>#verdict#<task>``), so the run monitor, which reads no gate record, shows the
        run at the gate's decision point rather than the gate still running."""
        flow = self._flow_copies.get(run_id)
        if flow is None:
            item = consistent_item(self._table, {'pk': run_pk(run_id), 'sk': FLOW_SK})
            if item is None:
                return None
            flow = parse_flow(_typed(item))
            if len(self._flow_copies) >= CACHED_FLOWS:
                self._flow_copies.pop(next(iter(self._flow_copies)))
            self._flow_copies[run_id] = flow
        meta = consistent_item(self._table, meta_key(run_id))
        tasks = [Task.from_item(item) for item in self.typed_rows(run_id, 'TASK#')]
        rows = self.typed_rows(run_id, STEP_PREFIX)
        recorded = recorded_verdicts(rows)
        rounds = recorded_plan_rounds(rows)
        verdicts = gate_verdicts(flow, tasks, current_ws(), run_id, self._gate_records, recorded)
        typed = _typed(meta) if meta else None
        plan = conduct(flow, board_state(tasks, rows, cap_reached=cap_reached(typed), verdicts=verdicts,
                                         draft_pr=draft_pull_request(typed), review=started_on_pull_request(typed),
                                         dial=run_dial(typed),
                                         plan_rounds=plan_rounds(flow, tasks, current_ws(), run_id, self._reviews,
                                                                 rounds)))
        if keep_verdicts and plan.decision_point and (self._gate_records is not None or self._reviews is not None):
            # (kept once the run is at its decision point: ``keep_verdicts``, best effort, never before it)
            self._unkept[run_id] = (plan, tasks, recorded, rounds)
        return plan

    def keep_verdicts(self, run_id: str) -> None:
        """Keep the gate verdicts the last ``flow_plan(keep_verdicts=True)`` of the run read at its decision point
        (nothing when it read none)."""
        unkept = self._unkept.pop(run_id, None)
        if unkept is not None:
            self._keep_verdicts(run_id, *unkept)

    def _keep_verdicts(self, run_id: str, plan: Plan, tasks: list[Task], recorded: Mapping[tuple[str, str], str],
                       rounds: Mapping[tuple[str, str], str]) -> None:
        """Each gate verdict the plan read from its record, for its deciding final-go task, and (7.608.00) each plan
        check round it read from its review, create-only (one already kept is never written over), as the
        supervisor."""
        at = _iso(int(time.time()))
        for item in plan_round_items(current_ws(), run_id, plan, tasks, rounds, actor=SUPERVISOR, at=at):
            self._put_once(item)
        for step, verdict in plan.verdicts.items():
            # (the deciding task alone: which of its records the plan read is the plan's, never needed here)
            latest = newest_ended([task for task in tasks if task.flow_step == step], FINAL_GO_ROLE)
            if verdict not in (GO, NO_GO) or latest is None or (step, latest.task_id) in recorded:
                continue
            self._put_once(verdict_item(run_pk(run_id), step, latest.task_id, verdict, actor=SUPERVISOR, at=at))

    def _put_once(self, item: Mapping[str, Any]) -> None:
        """A step row, create-only (one already there is kept)."""
        try:
            self._table.put_item(Item=item, ConditionExpression='attribute_not_exists(sk)')
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise

    @property
    def table(self) -> Any:
        """The engineering table (the spend ledger's month partitions are in it too)."""
        return self._table

    def listed(self) -> list[str]:
        """The runs the supervisor watches (live, or ended with a live agent), oldest first (a ULID sorts by time)."""
        query = {'KeyConditionExpression': 'pk = :runs AND begins_with(sk, :run)', 'ConsistentRead': True,
                 'ExpressionAttributeValues': {':runs': f'WS#{current_ws()}#RUNS', ':run': 'RUN#'}}
        return [str(item['run_id']) for item in iter_query(self._table, query)]

    def spend(self, run_id: str) -> tuple[int, float]:
        """The run's tokens (its agents' totals) and cost (what the brokers and the runtime priced on its agents), with
        Learn's (its ``LEARN#spend`` row, 7.50.00: learning/budget.py)."""
        query = {'KeyConditionExpression': 'pk = :run AND begins_with(sk, :agent)', 'ConsistentRead': True,
                 'ExpressionAttributeValues': {':run': run_pk(run_id), ':agent': 'AGENT#'}}
        tokens, cost = 0, 0.0
        for item in iter_query(self._table, query):
            tokens += int(item.get('input_tokens', 0)) + int(item.get('output_tokens', 0))
            cost += float(item.get('cost_usd', 0))
        learn = consistent_item(self._table, {'pk': run_pk(run_id), 'sk': LEARN_SPEND_SK}) or {}
        tokens += int(learn.get('tokens_in', 0)) + int(learn.get('tokens_out', 0))
        return tokens, cost + float(learn.get('cost_usd', 0))


#: How far into a month the month before is still checked, past an alert claim's time: two ticks more, so a claim
#: left in its last minute is taken over.
LOOK_BACK_TICKS_SECONDS: Final = 120


class TableRunControl:
    """The supervisor's ``RunControl`` on the run's own rows: its caps, its start, its stop, its decision point."""

    def __init__(self, runs: RunStore, clock: Callable[[], float] = time.time,
                 on_approval: Callable[[str], None] | None = None) -> None:
        """``on_approval`` (7.149.00): called with the run's id when it is sent to its flow's approval step (an ``end``
        step at a person, reached: ``conductor.HUMAN``), once per arrival; the runtime hands an Understand run's pack
        draft on from it. Settable: the runtime function's ``tick`` sets it on its supervisor's control, the one place
        that sends a run to its flow's decision points."""
        self._runs = runs
        self._clock = clock
        self.on_approval = on_approval
        #: (8.00.00) Called with the run's id and its ready memory or learning loop steps when the tick finds any
        #: (``flow_stop``): the runtime hands each on to its ``flow_step`` action. Settable, as ``on_approval``.
        self.on_platform_steps: Callable[[str, Sequence[str]], None] | None = None

    def _run(self, run_id: str) -> Run:
        run = self._runs.get(run_id)
        if run is None:
            raise RunNotActive(f'no run {run_id}')
        return run

    def budget(self, run_id: str) -> Budget:
        caps = self._run(run_id).caps
        tokens, cost = self._runs.spend(run_id)
        return Budget(tokens=tokens, cost_usd=cost, max_tokens=caps.max_tokens, max_cost_usd=caps.max_cost_usd)

    def started_at(self, run_id: str) -> int:
        return self._run(run_id).started_at

    def stop_requested(self, run_id: str) -> bool:
        """The run ended (done, failed, or a person's stop): every session of it is ended, none gets a new session."""
        return self._run(run_id).status in ENDED

    def needs_human(self, run_id: str, reason: str, detail: str = '') -> None:
        """The run at its decision point (``detail``: why, in plain words); at a flow step's, the gate verdicts the
        supervisor read are then kept for the run monitor, best effort: a write that fails is logged and never delays
        or fails the decision point. At the flow's approval step, ``on_approval`` too, once per arrival (not for a run
        that waited there already), best effort the same way."""
        arriving = self.on_approval is not None and bool(flow_step(reason)) and not self._waiting_at(run_id, reason)
        self._runs.needs_human(run_id, reason, now=int(self._clock()), detail=detail)
        if not flow_step(reason):
            return
        try:
            self._runs.keep_verdicts(run_id)
        except Exception:
            logger.exception('engineering runtime: a gate verdict for the run monitor was not kept',
                             extra={'run_id': run_id, 'decision_point': reason})
        if arriving:
            self._approval(run_id, reason)

    def _waiting_at(self, run_id: str, reason: str) -> bool:
        """Whether the run waits at ``reason`` already. A read that fails counts as not waiting, logged, never raised
        (7.180.00): the decision point is written all the same, and the hook may fire once more than needed, which
        costs one handed-on invocation and drafts nothing (the draft is once per run, its ``KPACKRUN#`` claim); a run
        waiting at its approval step never ends, so a hook skipped here would leave it with no draft."""
        try:
            run = self._runs.get(run_id)
        except (ClientError, BotoCoreError):
            logger.exception('engineering runtime: the run could not be read before its decision point',
                             extra={'run_id': run_id, 'decision_point': reason})
            return False
        return run is not None and run.status == 'needs_human' and run.waiting_at == reason

    def _approval(self, run_id: str, reason: str) -> None:
        """``on_approval`` when the plan has the run at an ``end`` step at a person (HUMAN), not a blocked or stopped
        step; whatever fails is logged, never raised."""
        try:
            plan = self._runs.flow_plan(run_id)
            state = None if plan is None else plan.steps.get(flow_step(reason))
            if state is not None and state.status == HUMAN and self.on_approval is not None:
                self.on_approval(run_id)
        except Exception:
            logger.exception('engineering runtime: the approval step\'s hand-on failed',
                             extra={'run_id': run_id, 'decision_point': reason})

    def is_active(self, run_id: str) -> bool:
        """Active, and not stopping (a person's Stop under way never sends the run back to a person)."""
        run = self._runs.get(run_id)
        return run is not None and run.status == 'active' and not run.stopping

    def end_done(self, run_id: str) -> None:
        """The run ended done by the supervisor (7.71.02: its flow finished), its ``RUNLOG#`` row saying so."""
        self._runs.end(run_id, 'done', now=int(self._clock()), actor=SUPERVISOR, reason=FLOW_FINISHED)

    def flow_finished(self, run_id: str) -> bool:
        plan = self._runs.flow_plan(run_id)
        return plan is not None and plan.outcome == FINISHED

    def flow_stop(self, run_id: str) -> FlowStop | None:
        """The decision point the run's flow waits at (``flow:<step>``: a human decision point reached, a step blocked
        or one the runtime cannot do and the flow cannot go on without), else None. A run waiting at one already
        answers it as ``waiting`` (its agents stay held, and nothing is asked again); a run without a flow, at another
        decision point or ended, None."""
        run = self._runs.get(run_id)
        if run is None or run.status != 'active':
            waiting = run is not None and bool(flow_step(run.waiting_at))
            return FlowStop(run.waiting_at, waiting=True) if run is not None and waiting else None
        plan = self._runs.flow_plan(run_id, keep_verdicts=True)
        ready = [state.step for state in plan.platform_ready()] if plan is not None else []
        if ready and self.on_platform_steps is not None:
            self.on_platform_steps(run_id, ready)
        return FlowStop(plan.decision_point) if plan is not None and plan.decision_point else None

    def coordinator_awaited(self, run_id: str) -> tuple[int, bool] | None:
        run = self._runs.get(run_id)
        if run is None or run.status != 'active' or run.stopping or not (run.connection and run.commit
                                                                          and run.language):
            return None   # (a stopping run waits for no coordinator: it ends instead)
        since = max(run.started_at, run.resumed_at)   # (a Resume's new coordinator gets its own window)
        return since, run.cache_fill_at >= since

    def budget_alert(self, run_id: str, now: int) -> BudgetAlert | None:
        """One GetItem of the flow's month total; each level passed above the run's flag is claimed for this run
        (spend.claim_alert). Claims to say: the alert, flagged once said (``alert_sent``); none: the run is flagged now.
        Nothing without a budget (only a run with a flow has one)."""
        run = self._run(run_id)
        if run.budget_usd is None:
            return None
        at = utc(now)
        # In a month's first minutes, the month before too: a level it passed, or a claim it left unsaid, in its last
        # minute is said then, never lost to the turn of the month.
        before = utc(now - ALERT_CLAIM_SECONDS - LOOK_BACK_TICKS_SECONDS)
        # (the month before only while the run's flag does not name a later one yet: once it does, it was looked at)
        months = [month for month in dict.fromkeys((month_of(before), month_of(at)))
                  if month == month_of(at) or run.budget_alert_month <= month]
        for month in months:
            alert = self._month_alert(run, run_id, month, at, Decimal(str(run.budget_usd)))
            if alert is not None:
                return alert
        return None

    def _month_alert(self, run: Run, run_id: str, month: str, at: datetime, budget: Decimal) -> BudgetAlert | None:
        seen = run.budget_alert if run.budget_alert_month == month else 0
        spent = flow_month_usd(self._runs.table, month, run.flow)
        levels = [level for level in alert_levels(spent, budget) if level > seen]
        if not levels:
            return None
        found = {level: claim_alert(self._runs.table, month, run.flow, level, run_id=run_id, spent=spent,
                                    budget=budget, at=at) for level in levels}
        # The run's flag rises only past levels said (or said by this tick): one another run holds unsaid stays
        # above it, so this run's later ticks try it again and may take it over.
        held = [level for level, claim in found.items() if claim == 'held']
        flag = max((level for level in levels if not held or level < held[0]), default=seen)
        claimed = tuple(level for level, claim in found.items() if claim == 'claimed')
        if not claimed:
            if flag > seen:
                self._runs.flag_budget(run_id, month, flag)
            return None
        return BudgetAlert(flow=run.flow, month=month, levels=claimed, flag=flag, spent_usd=float(spent),
                           budget_usd=float(budget))

    def alert_not_sent(self, run_id: str, alert: BudgetAlert) -> None:
        budget = Decimal(str(alert.budget_usd))
        for level in alert.levels:
            release_alert(self._runs.table, alert.month, alert.flow, level, run_id=run_id, budget=budget)

    def alert_sent(self, run_id: str, alert: BudgetAlert, now: int) -> None:
        at = utc(now)
        budget = Decimal(str(alert.budget_usd))
        for level in alert.levels:
            alert_sent(self._runs.table, alert.month, alert.flow, level, run_id=run_id, budget=budget, at=at)
        self._runs.flag_budget(run_id, alert.month, alert.flag)

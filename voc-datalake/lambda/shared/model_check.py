"""Which models this deployment can call: one stored check per deployment (7.618.00, S1; voc-lead's 02:56 rulings).

The owner's rule: every picker shows only the models the deployment can call, the newest that passes its default. The
deploy subscribes them (``BedrockModelAgreements``, best effort); this module checks them and keeps the result; the
pickers read it (S2, S3).

**The check**, per model a picker can offer (``offered``):

- a Claude model (the Settings allowlist, and the engineering agents' own under the global scope): its access
  (``bedrock:GetFoundationModelAvailability``, shared/model_agreements.py ``with_access``) is ``available`` and its
  tokens-per-minute quota (Service Quotas, shared/model_capacity.py ``fresh_quotas``) is above 0. No model call. The
  worker reads both afresh for each check: every quota re-read from Service Quotas (by code, or the full listing when
  a checked model has no stored code, so a quota that appeared since is learned) and each model matched against that
  reading itself, never a read back of the stored row; the access cache forgotten. When the re-read fails, every
  quota is read as not read (``quota_unknown``, transient), never the stored values as fresh, and the row says so
  (``quotas_read``); when it succeeds, a model the reading names no quota for is ``quota_not_listed``, a lasting
  status a call may still run (shared/model_pick.py ``NOT_LISTED``: no evidence the model cannot be called).
- a GPT model of the web search surface, only while a plugin reads with it: no quota is read for these, so ONE probe
  per model (shared/web_search_model_probe.py: 16 output tokens, no tool; five models today) and its ``ok``.

A status that says nothing lasting (``TRANSIENT``: access or the quota not read, a throttle, the GPT probe's
``no_capacity``, a model not ready, an error) keeps the model's last lasting verdict once (``carried``), so a throttled
read does not empty every picker; a second one in a row fails open (ruling F3): the model is usable on the call path
and in the pickers, Bedrock judges the call, and the page says so, keeping the last lasting failure, with when it was
read, as history (``last_failure``, ``last_failure_at``). A check holding such a read is read again
after ``RETRY_SECONDS``, not after a day: a Claude model's (no model call: its access and quota) every hour while one
stays transient; a GPT model's probe once (a retry keeps every other GPT verdict as it stands, and a retry's own
transient probe waits for the day).

**The row**, ``SETTINGS#model_check`` / ``current`` in the aggregates table (the settings API and its worker twin are
its one writer): ``{checked_at, full_at, release, by, trigger, quotas_read, models: {id: {family, status, read,
carried}}}``, rewritten whole by each check (``full_at``: the last check that was not a retry, which a retry carries;
the day's re-read is judged from it), and each check's every verdict also logged ("Model check stored"), so a model's leaving the
pickers can be traced after the row is rewritten. Its words are given at read time (``WHYS``), never stored.

**When it runs**, in the settings worker twin (``CHECK_ACTION``), never on a request:

- an admin's Check again (``POST /settings/model/check``), its ask audited before the check is handed over;
- the first read once the row is stale (``_stale_by``): no check yet; another release's (the row's ``release`` is not
  this Lambda's ``APP_VERSION``); a check of other models than those offered now (a scope or a web search plugin
  changed); a full check ``STALE_SECONDS`` old (``full_at``: hourly retries never put the day off); or
  ``RETRY_SECONDS`` old holding a transient read. The reads that start it: an admin's ``GET /settings/model/check``
  and every picker load (``GET /settings/model``); the row and the logs keep the starter's kind (``STARTERS``:
  ``admin`` or ``member``), never who (8.01.00).

So a check costs one probe per web search GPT model (five today), and checks run at most: one a day; one per release,
per change of the offered models, and per admin's ask; and the hour's retries: a Claude model's reads every hour while
one stays transient (no model call), a transient GPT model's probe once. A check that fails is tried again at most once
per claim (its claim stands to its cap).

One at a time per deployment, and none over a check that just landed: ``start`` claims the row with ONE conditional
UpdateItem for ``CLAIM_SECONDS``: no claim standing, and (for a read's start) the row's ``checked_at`` still the one
the read saw. It fails closed on a DynamoDB error. The event carries the claim's time and the starter's release: the
worker runs only an event of its own release (during a rolling deploy, or with the two apart, an event of the other's
is skipped and its claim stands to its cap, so a mismatch costs at most one start per claim). Before any read the
worker checks that its claim still stands, under its cap: an event that waited past it (the twin keeps a queued event
up to an hour) or one delivered again after its check landed pays nothing; and its put stands only while that claim
does. A start whose hand-over fails gives the claim back; a run that fails on an AWS error keeps it to its cap, so a
failing check is not paid for again at every read. The twin runs with Lambda's async retries off and a 15-minute
timeout (lib/stacks/api-assist-workers.ts, ``retryAttempts: 0``).

The row is a cache of the AWS account's state (as ``SETTINGS#model_quotas`` is), not primary data (TENETS.md D1, D2):
rebuilt by every check but a retry, which keeps the GPT verdicts it does not probe, and fully at least daily; its
history is the "Model check stored" log lines, kept as the Lambda's logs are (30 days). ``view`` says when a row is
past its day (``expired``): a reader keeps its passes, flagged as old, and fails what it says failed (ruling 2).

The table, clock and every read are passed in, so each rule has its test (shared/test/test_model_check.py).
"""
from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import image_model_status, model_capacity
from shared.aws import is_conditional_check_failure
from shared.logging import logger
from shared.model_agreements import with_access
from shared.model_capacity import STATUS_MESSAGES, ProbeResult, Quota
from shared.model_config import (
    AGENT_ONLY_MODELS,
    ALLOWED_MODELS,
    WEB_SEARCH_MODELS,
    inference_scope,
    web_search_offered,
)
from shared.model_pick import CHECK_KEY as ROW_KEY  # (the row's one home: model_config reads it too)
from shared.model_pick import PASSES, TRANSIENT, release_now, status_usable
from shared.model_quota_store import error_code
from shared.start_outcome import NOT_STARTED, STARTED, UNDER_WAY
from shared.web_search_model_probe import probe_web_search_model

#: A check older than this is read again on the next read (voc-lead's 02:56: 24 h).
STALE_SECONDS: Final = 24 * 3600
#: A check holding a transient read is read again sooner, once: an hour, as the stored quotas are.
RETRY_SECONDS: Final = 3600
#: One check at a time: a claim stands this long (the cap), whatever the worker does.
CLAIM_SECONDS: Final = 15 * 60
#: The async event the settings worker twin answers by running the check.
CHECK_ACTION: Final = 'model_check'
#: At most this many probes at once (the web search surface has five models).
MAX_PROBES: Final = 5

#: The families a picker offers: the Settings surfaces' Claude models, the engineering agents' own, the web search's.
CLAUDE_FAMILY: Final = 'claude'
AGENT_FAMILY: Final = 'agent'
WEB_SEARCH_FAMILY: Final = 'web_search'

#: What started a check.
ADMIN: Final = 'admin'
NEW_RELEASE: Final = 'release'
OFFER: Final = 'offer'
AGE: Final = 'age'
RETRY: Final = 'retry'
FIRST: Final = 'first'
#: An event that named no starter or trigger.
NOT_NAMED: Final = 'unknown'
#: (8.01.00, G86) Who started a check, as the row, its event and its logs keep it: the starter's kind, never a person's
#: id (TENETS.md D5: this cache row and its log lines are no erasure's; an admin's Check again names its admin in its
#: audit row, ``AUDIT#model_check``, D4). ``admin``: an admin's ask or read; ``member``: a picker's load, any signed-in
#: reader. Any other value (an event from before 8.01.00 named the reader's ``sub``) is kept as ``NOT_NAMED``.
BY_ADMIN: Final = 'admin'
BY_MEMBER: Final = 'member'
STARTERS: Final = frozenset({BY_ADMIN, BY_MEMBER})

#: An admin's start: no condition on the row's ``checked_at`` (Check again checks again, whatever the row says).
ANY_ROW: Final = object()


#: A stored entry with no readable status (not a mapping, or its status not a string): not usable, as
#: shared/model_pick.py ``verdicts_of`` reads it; it starts a check (``_stale_by``) and is never carried over a
#: transient read (``_entry``), so the check never writes it back.
MALFORMED: Final = 'malformed'

#: Each status in words (the probe's own from shared/model_capacity.py).
WHYS: Final[Mapping[str, str]] = {
    **STATUS_MESSAGES,
    PASSES: 'The model passed: it is reachable from this deployment.',
    'not_subscribed': "The model's agreement or Marketplace subscription is not in place in this account.",
    'no_quota': 'The tokens-per-minute quota for this model is 0 in this account.',
    'quota_unknown': 'The tokens-per-minute quota could not be read.',
    'quota_not_listed': 'Service Quotas lists no tokens-per-minute quota for this model in this account.',
    # (in this check a no_capacity is only a GPT probe's 429 or 503 naming capacity or a quota: a busy moment)
    'no_capacity': 'The model is busy right now (its capacity or quota was reached); it is checked again within the '
                   'hour.',
    'access_unknown': "The model's access could not be read.",
    MALFORMED: "The stored check holds no readable verdict for this model: check again.",
}

Access = Callable[[list[str]], Mapping[str, str]]
QuotaOf = Callable[[str], Quota | None]
Probe = Callable[[str], ProbeResult]
Invoke = Callable[[dict[str, Any]], object]
Record = Callable[[str], None]


@dataclass(frozen=True)
class Entry:
    """One model's verdict: its family, the status it stands at, the status this check read, and whether it is the
    last check's, kept over a transient read."""

    family: str
    status: str
    read: str
    carried: bool = False
    #: The last lasting failure this entry keeps as history over transient reads, and the check time that read it.
    last_failure: str | None = None
    last_failure_at: int | None = None

    @property
    def passes(self) -> bool:
        """Whether a call may run the model: the call path's and the pickers' rule (shared/model_pick.py), so no page
        says it fails while calls run it (ruling F3)."""
        return status_usable(self.status)


@dataclass(frozen=True)
class Check:
    """The stored check: when (epoch seconds, None before the first ends), under which release and why it ran, each
    model's entry, and whether one is under way (claimed under the cap)."""

    checked_at: int | None
    release: str | None
    models: dict[str, Entry]
    under_way: bool
    trigger: str | None = None
    claimed_at: int | None = None
    full_at: int | None = None
    quotas_read: bool | None = None

    @property
    def verdicts(self) -> dict[str, bool]:
        """``{model id: usable}``, by shared/model_pick.py's rule (a malformed entry not usable): what
        ``verdicts_of`` reads of the same row, which the call path uses."""
        return {model_id: status_usable(entry.status) for model_id, entry in self.models.items()}

    @property
    def full(self) -> int | None:
        """When the last full check (not a retry) ran: ``full_at``, else ``checked_at`` (a row from before it)."""
        return self.full_at if self.full_at is not None else self.checked_at


def offered(*, scope: str, web_search: bool) -> list[tuple[str, str]]:
    """``(model id, family)`` of every model a picker can offer: the Claude allowlist; the agents' own under the global
    scope (none has an eu. profile: model_config.agent_model_ids); the web search's GPT models while offered."""
    models = [(m['id'], CLAUDE_FAMILY) for m in ALLOWED_MODELS]
    if scope == 'global':
        models += [(m['id'], AGENT_FAMILY) for m in AGENT_ONLY_MODELS]
    if web_search:
        models += [(m['id'], WEB_SEARCH_FAMILY) for m in WEB_SEARCH_MODELS]
    return models


def offered_now() -> list[tuple[str, str]]:
    """``offered`` under this Lambda's inference scope and web search switch."""
    return offered(scope=inference_scope(), web_search=web_search_offered())


def claude_status(access: str, quota: Quota | None, *, quotas_read: bool = False) -> str:
    """A Claude model's status: its access first, then its quota (``available`` only with both). A quota served stale
    (Service Quotas failed, the last stored reading answered) is not read; no quota after a listing that was read
    (``quotas_read``) is ``quota_not_listed``, which a call may still run (``NOT_LISTED``)."""
    if access == 'unknown':
        return 'access_unknown'
    if access != PASSES:
        return access
    if quota is None:
        return 'quota_not_listed' if quotas_read else 'quota_unknown'
    if quota.get('stale'):
        return 'quota_unknown'
    return PASSES if quota['tokens_per_minute'] > 0 else 'no_quota'


def _entry(family: str, read: str, before: Entry | None, before_at: int | None = None) -> Entry:
    """This check's entry: the read, or the last lasting verdict kept once over a transient read (a malformed entry
    is no verdict: never carried). Over transient reads it keeps the last lasting failure as history (``before_at``: the
    check time that read ``before``)."""
    if read in TRANSIENT and before is not None and before.read not in TRANSIENT and not _unreadable(before):
        return Entry(family=family, status=before.status, read=read, carried=True, **_history(before, before_at))
    if read in TRANSIENT and before is not None:  # (a second transient in a row: fails open, its history kept)
        return Entry(family=family, status=read, read=read, **_history(before, before_at))
    return Entry(family=family, status=read, read=read)


def _history(before: Entry, before_at: int | None) -> dict[str, Any]:
    """The last lasting failure an entry keeps over a transient read: ``before`` itself when it read one, else what
    ``before`` kept."""
    if not before.carried and not _unreadable(before) and not status_usable(before.status):
        return {'last_failure': before.status, 'last_failure_at': before_at}
    return {'last_failure': before.last_failure, 'last_failure_at': before.last_failure_at}


def _probes(ids: list[str], probe: Probe) -> dict[str, str]:
    if not ids:
        return {}
    with ThreadPoolExecutor(max_workers=min(MAX_PROBES, len(ids))) as pool:
        return dict(zip(ids, (result['status'] for result in pool.map(probe, ids)), strict=True))


def _to_probe(model_id: str, trigger: str, before: Check | None) -> bool:
    """Whether this check probes the GPT model ``model_id``: always, but in a retry, which probes only one whose last
    read was transient, once (not after a retry)."""
    if trigger != RETRY:
        return True
    last = before.models.get(model_id) if before is not None else None
    return last is None or (last.read in TRANSIENT and before is not None and before.trigger != RETRY)


def run_check(table: Any, *, now: int, release: str, by: str, trigger: str, models: list[tuple[str, str]],
              access: Access, quota: QuotaOf, probe: Probe, claimed_at: int | None,
              quotas_read: bool = False) -> dict[str, Entry]:
    """Check ``models`` (``offered``) and store the result whole (which clears the claim). ``claimed_at``: the claim the
    check runs under: nothing is read unless it still stands, under its cap, and the put stands only while it does;
    ``{}`` says it does not (another start has the row); None only for a put with no claim (the tests'). A retry keeps
    the GPT verdicts it does not probe and the last full check's time. ``quotas_read``: the quotas were re-read."""
    before = stored(table, now=now)
    if claimed_at is not None and not _holds(before, claimed_at, now):
        logger.warning('Model check event skipped: its claim no longer stands', extra={'trigger': trigger})
        return {}
    previous = before.models if before is not None else {}
    claude_ids = [model_id for model_id, family in models if family != WEB_SEARCH_FAMILY]
    reads = {model_id: claude_status(status, quota(model_id), quotas_read=quotas_read)
             for model_id, status in _complete(access(claude_ids) if claude_ids else {}, claude_ids).items()}
    gpt = [model_id for model_id, family in models if family == WEB_SEARCH_FAMILY]
    probed = [model_id for model_id in gpt if _to_probe(model_id, trigger, before)]
    reads |= _probes(probed, probe)
    before_at = before.checked_at if before is not None else None
    entries = {model_id: _entry(family, reads[model_id], previous.get(model_id), before_at) for model_id, family in models
               if model_id in reads}
    entries |= {model_id: previous[model_id] for model_id in gpt if model_id not in reads}
    full_at = before.full if trigger == RETRY and before is not None and before.full is not None else now
    by = starter(by)
    item = {**ROW_KEY, 'checked_at': now, 'full_at': full_at, 'release': release, 'by': by, 'trigger': trigger,
            'quotas_read': quotas_read, 'models': {model_id: _stored_entry(e) for model_id, e in entries.items()}}
    try:
        if claimed_at is None:
            table.put_item(Item=item)
        else:
            table.put_item(Item=item, ConditionExpression='refresh_requested_at = :mine',
                           ExpressionAttributeValues={':mine': Decimal(claimed_at)})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        logger.warning('Model check not stored: another start has the row', extra={'trigger': trigger})
        return {}
    logger.info('Model check stored', extra={
        'trigger': trigger, 'by': by, 'release': release, 'passed': sum(e.passes for e in entries.values()),
        'models': {model_id: {'status': e.status, 'read': e.read} for model_id, e in entries.items()}})
    return entries


def _stored_entry(entry: Entry) -> dict[str, Any]:
    """An entry as the row holds it (its history only when it keeps one)."""
    stored: dict[str, Any] = {'family': entry.family, 'status': entry.status, 'read': entry.read, 'carried': entry.carried}
    if entry.last_failure is not None:
        stored |= {'last_failure': entry.last_failure, 'last_failure_at': entry.last_failure_at}
    return stored


def _complete(statuses: Mapping[str, str], ids: Iterable[str]) -> dict[str, str]:
    """Every id's access status, ``unknown`` for one the read did not answer."""
    return {model_id: str(statuses.get(model_id) or 'unknown') for model_id in ids}


def _holds(check: Check | None, claimed_at: int, now: int) -> bool:
    """Whether the claim taken at ``claimed_at`` still stands on the row, under its cap."""
    return check is not None and check.claimed_at == claimed_at and now - claimed_at <= CLAIM_SECONDS


def _seconds(value: object) -> int | None:
    return int(value) if isinstance(value, int | Decimal) and not isinstance(value, bool) else None


def starter(by: object) -> str:
    """A check's starter as it is kept (``STARTERS``): a kind, else ``NOT_NAMED``, never an id."""
    return by if isinstance(by, str) and by in STARTERS else NOT_NAMED


def _text(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _entries(raw: object) -> dict[str, Entry]:
    if not isinstance(raw, Mapping):
        return {}
    entries: dict[str, Entry] = {}
    for model_id, value in raw.items():
        fields = value if isinstance(value, Mapping) else {}
        family, status, read = (fields.get(name) for name in ('family', 'status', 'read'))
        # (a malformed entry is kept, as model_pick.verdicts_of reads it: its status, else MALFORMED, never usable)
        kept = status if isinstance(status, str) else MALFORMED
        entries[str(model_id)] = Entry(family=family if isinstance(family, str) else '', status=kept,
                                       read=read if isinstance(read, str) else kept,
                                       carried=fields.get('carried') is True,
                                       last_failure=_text(fields.get('last_failure')),
                                       last_failure_at=_seconds(fields.get('last_failure_at')))
    return entries


def stored(table: Any, *, now: int) -> Check | None:
    """The stored check (None: no row). A row holding only a claim is a check under way with no result yet."""
    item = table.get_item(Key=dict(ROW_KEY), ConsistentRead=True).get('Item')
    if not isinstance(item, Mapping):
        return None
    claimed = _seconds(item.get('refresh_requested_at'))
    return Check(checked_at=_seconds(item.get('checked_at')), release=_text(item.get('release')),
                 models=_entries(item.get('models')),
                 # (held as the claim's own condition holds it: through its CLAIM_SECONDS-th second)
                 under_way=claimed is not None and now - claimed <= CLAIM_SECONDS, trigger=_text(item.get('trigger')),
                 claimed_at=claimed, full_at=_seconds(item.get('full_at')),
                 quotas_read=item.get('quotas_read') if isinstance(item.get('quotas_read'), bool) else None)


def _unreadable(entry: Entry) -> bool:
    """Whether ``entry`` holds no verdict the check writes: malformed, or a status it never writes (both not usable)."""
    return entry.status == MALFORMED or entry.status not in WHYS


def _stale_by(check: Check | None, *, now: int, release: str, offered_ids: frozenset[str]) -> str | None:
    """Why the next read starts a check (the module docstring), or None: it needs none."""
    if check is None or check.checked_at is None:
        return FIRST
    if check.release != release:
        return NEW_RELEASE
    if frozenset(check.models) != offered_ids or any(_unreadable(e) for e in check.models.values()):
        return OFFER  # (a malformed entry is a model the row did not check: read again, as a new offer is)
    if now - (check.full or check.checked_at) >= STALE_SECONDS:
        return AGE
    if now - check.checked_at >= RETRY_SECONDS and _retry_due(check):
        return RETRY
    return None


def _retry_due(check: Check) -> bool:
    """Whether the hour's retry is due: a Claude model's read transient (every hour: no model call), or a GPT model's
    probe transient in a check that was not itself a retry (once)."""
    transient = [e for e in check.models.values() if e.read in TRANSIENT]
    return any(e.family != WEB_SEARCH_FAMILY for e in transient) or (
        check.trigger != RETRY and any(e.family == WEB_SEARCH_FAMILY for e in transient))


def _claim(table: Any, now: int, seen: object) -> str:
    """Take the row's claim: ``STARTED`` (taken), ``UNDER_WAY`` (one stands, or the row changed since it was read:
    another start took it), ``NOT_STARTED`` (a DynamoDB error: never a start without a claim)."""
    free = '(attribute_not_exists(refresh_requested_at) OR refresh_requested_at < :cutoff)'
    values: dict[str, Any] = {':now': Decimal(now), ':cutoff': Decimal(now - CLAIM_SECONDS)}
    if seen is ANY_ROW:
        condition = free
    elif seen is None:
        condition = f'{free} AND attribute_not_exists(checked_at)'
    else:
        condition, values[':seen'] = f'{free} AND checked_at = :seen', Decimal(str(seen))
    try:
        table.update_item(Key=dict(ROW_KEY), UpdateExpression='SET refresh_requested_at = :now',
                          ConditionExpression=condition, ExpressionAttributeValues=values)
    except (ClientError, BotoCoreError) as error:
        if is_conditional_check_failure(error):
            return UNDER_WAY
        logger.warning('Model check not claimed; not started', extra={'error': error_code(error)})
        return NOT_STARTED
    return STARTED


def _give_back(table: Any, claimed_at: int) -> None:
    """Remove the claim taken at ``claimed_at`` (a start whose hand-over failed), unless another has taken it since."""
    try:
        table.update_item(Key=dict(ROW_KEY), UpdateExpression='REMOVE refresh_requested_at',
                          ConditionExpression='refresh_requested_at = :mine',
                          ExpressionAttributeValues={':mine': Decimal(claimed_at)})
    except (ClientError, BotoCoreError) as error:
        if not is_conditional_check_failure(error):
            logger.warning('Model check claim not given back', extra={'error': error_code(error)})


def start(table: Any, *, now: int, by: str, trigger: str, invoke: Invoke, seen: object = ANY_ROW,
          record: Record | None = None) -> str:
    """Start a check in the worker (``STARTED``), or say one is ``UNDER_WAY``, or ``NOT_STARTED`` (no claim could be
    written, or the hand-over failed: the claim given back). ``seen``: the row's ``checked_at`` as its reader saw it
    (``ANY_ROW`` for an admin's ask). ``record`` (the admin's audit) is told the outcome, and a start's BEFORE the
    hand-over: a record that fails gives the claim back and raises, so no check runs unrecorded; a hand-over that
    fails after it is recorded again, ``NOT_STARTED`` (that second record failing is logged, never raised: the ask's
    answer stays the truth; so is a refused ask's). The event names the claim's time and this Lambda's release. Logs who
    started it and why: ``by`` as its kind (``starter``)."""
    by = starter(by)
    outcome = _claim(table, now, seen)
    if outcome != STARTED:
        _record_safely(record, outcome, by)
        return outcome
    if record is not None:
        try:
            record(STARTED)
        except Exception:
            _give_back(table, now)
            raise
    try:
        invoke({'action': CHECK_ACTION, 'by': by, 'trigger': trigger, 'release': release_now(), 'claimed_at': now})
    except (ClientError, BotoCoreError) as error:
        logger.warning('Model check not started', extra={'by': by, 'trigger': trigger, 'error': error_code(error)})
        _give_back(table, now)
        _record_safely(record, NOT_STARTED, by)
        return NOT_STARTED
    logger.info('Model check started', extra={'by': by, 'trigger': trigger})
    return STARTED


def _record_safely(record: Record | None, outcome: str, by: str) -> None:
    """Record an outcome that is already the ask's answer (a refusal, a failed hand-over): a record that fails is logged,
    never raised, so the answer stays the truth."""
    if record is None:
        return
    try:
        record(outcome)
    except (ClientError, BotoCoreError) as error:
        logger.exception('Model check: an outcome not recorded', extra={'by': by, 'outcome': outcome,
                                                                        'error': error_code(error)})


def start_if_stale(table: Any, *, now: int, release: str, by: str, invoke: Invoke,
                   offered_ids: frozenset[str]) -> tuple[Check | None, str | None]:
    """The stored check, and the outcome of the start it needed (None when it needed none: fresh, or under way). The
    claim holds the row's ``checked_at`` as read, so a check that landed meanwhile is never checked again; a claim
    refused is answered from the row as it is then."""
    check = stored(table, now=now)
    trigger = _stale_by(check, now=now, release=release, offered_ids=offered_ids)
    if trigger is None or (check is not None and check.under_way):
        return check, None
    seen = check.checked_at if check is not None else None
    outcome = start(table, now=now, by=by, trigger=trigger, invoke=invoke, seen=seen)
    if outcome != UNDER_WAY:
        return check, outcome
    try:
        now_stored = stored(table, now=now)
    except (ClientError, BotoCoreError):  # (the re-read failed: the first read stands, with the claim that refused ours)
        return check, UNDER_WAY
    return now_stored, UNDER_WAY if now_stored is not None and now_stored.under_way else None


def is_expired(check: Check | None, *, now: int) -> bool:
    """Whether the row is past its day and the claim's cap (none yet counts): its passes are kept, flagged as old, and
    it fails what it says failed (ruling 2)."""
    full = check.full if check is not None else None
    return full is None or now - full > STALE_SECONDS + CLAIM_SECONDS


def view(check: Check | None, *, now: int, order: Iterable[str] = ()) -> dict[str, Any]:
    """What ``GET /settings/model/check`` answers: when, the release, whether one is under way, whether the row is past
    its day (``expired``) and its quotas were read, and each model with its verdict in words, in ``order`` (the offered
    models'), then any other the row holds."""
    expired = is_expired(check, now=now)
    if check is None:
        return {'checked_at': None, 'release': None, 'under_way': False, 'expired': expired, 'quotas_read': None,
                'models': []}
    rank = {model_id: i for i, model_id in enumerate(order)}
    ids = sorted(check.models, key=lambda model_id: (rank.get(model_id, len(rank)), model_id))
    return {'checked_at': check.checked_at, 'release': check.release, 'under_way': check.under_way, 'expired': expired,
            'quotas_read': check.quotas_read,
            'models': [{'model_id': model_id, 'family': e.family, 'passes': e.passes, 'status': e.status,
                        'why': _why(e), 'carried': e.carried, 'last_failure': _last_failure(e)}
                       for model_id, e in ((model_id, check.models[model_id]) for model_id in ids)]}


#: A transient read's words beside its own (ruling F3): the model is usable meanwhile, as the pickers offer it.
USABLE_MEANWHILE: Final = 'Not read now: the model is usable meanwhile, and Bedrock judges each call.'


def _why(entry: Entry) -> str:
    """An entry's verdict in words: a transient read not carried says it is usable meanwhile."""
    words = WHYS.get(entry.status, WHYS[MALFORMED])
    return f'{words} {USABLE_MEANWHILE}' if entry.status in TRANSIENT else words


def _last_failure(entry: Entry) -> dict[str, Any] | None:
    """The last lasting failure an entry keeps as history, with its words and when it was read (None: none)."""
    if entry.last_failure is None:
        return None
    return {'status': entry.last_failure, 'why': WHYS.get(entry.last_failure, WHYS[MALFORMED]),
            'at': entry.last_failure_at}


def account_access(ids: list[str]) -> dict[str, str]:
    """Each model's access status, read as Administration -> AI models reads it (never raises; ``unknown`` unread), but
    an agreement still being accepted (``PENDING``, a deploy's own say) is ``unknown``: no lasting verdict yet, read
    again within the hour (S2a's S16-1; the shared reading, which image models and readiness use, says not_subscribed)."""
    rows = with_access([{'model_id': model_id, 'label': '', 'quota': None} for model_id in ids])
    return {row['model_id']: _check_access(row['access']) for row in rows}


def _check_access(access: Mapping[str, Any]) -> str:
    status = access['status']
    return 'unknown' if status == 'not_subscribed' and access.get('agreement') == 'PENDING' else status


def fresh_reads(model_ids: list[str]) -> dict[str, Quota | None] | None:
    """Before a check: each Claude model's quota read afresh from Service Quotas and matched against that reading itself
    (shared/model_capacity.py ``fresh_quotas``: by code, or the full listing when a model has no stored code), and the
    access cache forgotten, so an admin's Check again sees a quota or an agreement changed since. None when Service
    Quotas could not be read."""
    image_model_status.clear_access_cache()
    return model_capacity.fresh_quotas(model_ids)


def _not_read(_model_id: str) -> Quota | None:
    """Every quota as not read: the re-read failed, and the stored values may be up to an hour old."""
    return None


def run_check_event(event: Mapping[str, Any], table: Any) -> dict[str, int]:
    """The worker side of ``CHECK_ACTION``: run the check with the deployment's own reads, as its starter asked, under
    its claim, only for an event of this Lambda's release (else its claim stands to its cap). An AWS error is caught
    and logged, the claim left to its cap."""
    by, trigger, claimed_at = starter(event.get('by')), _text(event.get('trigger')), _seconds(event.get('claimed_at'))
    if claimed_at is None or event.get('release') != release_now():
        logger.warning('Model check event skipped: another release, or no claim', extra={
            'event_release': _text(event.get('release')), 'release': release_now(), 'trigger': trigger})
        return {'models': 0, 'passed': 0}
    now = epoch_now()
    try:
        check = stored(table, now=now)
        if not _holds(check, claimed_at, now):
            logger.warning('Model check event skipped: its claim no longer stands', extra={'trigger': trigger})
            return {'models': 0, 'passed': 0}
        models = offered_now()
        quotas = fresh_reads([model_id for model_id, family in models if family != WEB_SEARCH_FAMILY])
        entries = run_check(
            table, now=now, release=release_now(), by=by, trigger=trigger or NOT_NAMED,
            models=models, access=account_access, quota=quotas.get if quotas is not None else _not_read,
            probe=probe_web_search_model, claimed_at=claimed_at, quotas_read=quotas is not None)
    except (ClientError, BotoCoreError) as error:
        logger.warning('Model check failed; its claim stands to its cap', extra={
            'by': by, 'trigger': trigger, 'error': error_code(error)})
        return {'models': 0, 'passed': 0}
    return {'models': len(entries), 'passed': sum(e.passes for e in entries.values())}


def epoch_now() -> int:
    return int(time.time())

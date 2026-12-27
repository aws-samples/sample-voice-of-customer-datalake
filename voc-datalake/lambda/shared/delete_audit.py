"""Workspace delete records: one audit row per deleted artifact (TENETS.md D4, D5).

When an owner deletes a workspace artifact (a project, persona, document, revision,
product doc, board, request, list, conversation, company-context file …) the delete is
real, and it is RECORDED in the table that held the artifact:

- ``pk 'AUDIT#delete'`` / ``sk '{iso}#{uuid4 hex}'`` (newest last, never collides); a delete that may be run
  again until it finishes (a participant's erasure, since 7.31.00) uses ``record_delete_once``'s deterministic
  ``sk '{kind}#{id}'`` instead, so it has exactly one row;
- ``kind`` (what was deleted, e.g. ``persona``), ``target`` (ids only, never content),
  ``actor`` (``{sub, kind}``; kind is ``user | admin | agent | mcp | plan | system``, or since 7.72.00 ``erasure``
  with the erasure job's ``job_id``: a participant erased by an erasure by email, jobs/retention/participants.py;
  since 7.202.00 ``operator``, the id an operator gave a one-off script's ``--apply``, scripts/projects/one_off_cli.py,
  not a signed-in admin's sub, and since 7.206.00 the same for an operator's run of
  scripts/retention/redrive_csv_links.py, kind ``csv_links_redrive``: the id given with ``--operator`` (one_off_cli's
  rule), and only the AWS role the run is made as in ``reason``; never an email), ``reason`` (optional), ``count``
  (optional: how many rows one delete removes, e.g. a form's test responses), ``deleted_at``; and ``recorded_at`` on
  a row written after its delete (a project's lost row, 7.199.00), whose ``deleted_at`` is the delete's own, or
  ``unknown`` when its project kept no time (a reader parses ``deleted_at`` with ``shared.timestamps.parse_iso``,
  None for that).

The row carries no ``ttl``: an audit trail never expires. It is written with
``attribute_not_exists(pk)`` so an existing row is never overwritten.

A workspace's delete (its target names the workspace in ``workspace``: ``delete_target``, and the routes that spell it
so) is also copied into that workspace's own audit partition, ``AUDIT#WS#{ws}`` in voc-workspaces (8.00.00, G18:
before, only the deployment's partition held it), so the workspace's export carries it (its ``audit`` entity,
jobs/workspace_export/entities.py) and its hard delete keeps it (as every ``AUDIT#WS#`` row). The copy holds the
record's fields, ``record`` (``AUDIT#delete``) and ``record_sk`` (the record's own sort key), and ``at``; its sort
key is derived from the record (its time and a digest of its key), so a retried delete writes the same copy once
(shared/audit_rows.py ``put_new_audit_row``). A copy that cannot be written never fails its delete, whichever record
it copies: the record itself, in the deployment's partition, is the delete's proof (written first by the strict
pair); the failure is logged by its kind and type and counted (``DeleteRecordCopyFailures``, namespace ``VoC``), so a
missing copy can be found. A target that names its workspace in ``workspace_id`` instead (a
participant's erasure and an ask's delete, also run by voc-retention, whose grants reach only the participants'
audit partitions) is left as it was: the erasure keeps the workspace's own tombstone already.

Every delete is recorded BEFORE it runs (8.01.00, G115: until then most kinds were recorded after their delete, best
effort, so a failed write left a delete without its row). ``record_delete_once`` and ``record_delete_first`` raise when
their record cannot be written; ``record_before_delete`` is what a route calls: with a ``record_id`` once (a delete that
may be retried until it finishes keeps one row), without one a new row each time (a +1 or a list member removed, which
can come back), and a record that cannot be written is logged by its kind and type, counted (``DeleteRecordFailures``,
namespace ``VoC``) and refused as ``DeleteNotRecorded``: the route's 503 ``DELETE_NOT_RECORDED``, with nothing
deleted, so a retry is safe. The one row written after its delete: a project's late row (7.199.00), written by a
retry after its delete finished without one.
"""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Final, NoReturn

from botocore.exceptions import BotoCoreError, ClientError

from shared.actor_stamp import PLAN_ACTOR_KIND, PLAN_ID_FIELD
from shared.ai_writing import PLAN_PRINCIPAL_CLAIM, PLAN_PRINCIPAL_PREFIX
from shared.api import get_caller_groups
from shared.audit_rows import put_new_audit_row
from shared.aws import is_conditional_check_failure
from shared.exceptions import ServiceUnavailableError
from shared.logging import logger, metrics
from shared.project_access import (
    ADMIN_GROUP,
    AGENT_SUBJECT_PREFIX,
    DELEGATED_SUBJECT_PREFIX,
    claim_text,
    claims_from_event,
)
from shared.silver_provenance import SYSTEM_ACTOR
from shared.tables import configured_table, get_workspaces_table
from shared.timestamps import now_iso
from shared.workspace import audit_key

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

__all__ = ['DELETE_NOT_RECORDED', 'DELETE_NOT_RECORDED_CODE', 'TARGET_WORKSPACE', 'DeleteNotRecorded',
           'actor_from_event', 'delete_target', 'record_before_delete', 'record_delete', 'record_delete_first',
           'record_delete_once', 'refuse_unrecorded_delete', 'scoped_record_id', 'workspace_of', 'workspace_twin']

AUDIT_PK: Final = 'AUDIT#delete'
#: The target field a workspace's delete names its workspace in (``delete_target``): its record is copied into that
#: workspace's own audit partition (the module docstring).
TARGET_WORKSPACE: Final = 'workspace'
#: How many hex digits of the record key's digest end a copy's sort key (``audit_sort_key``'s random part's length).
_TWIN_DIGEST_CHARS: Final = 16
#: Each target id / actor field / reason is cut to this many characters.
_MAX_TEXT: Final = 300
#: The one answer of a delete whose record could not be written first (TENETS.md D5): a retryable 503, nothing
#: deleted (8.01.00, G115).
DELETE_NOT_RECORDED: Final = 'The delete could not be recorded, so nothing was deleted. Try again.'
#: Its machine-readable word, the answer's ``code``.
DELETE_NOT_RECORDED_CODE: Final = 'delete_not_recorded'


class DeleteNotRecorded(ServiceUnavailableError):
    """A delete refused because its record could not be written first: the 503 ``DELETE_NOT_RECORDED``."""

    def __init__(self) -> None:
        super().__init__(DELETE_NOT_RECORDED, code=DELETE_NOT_RECORDED_CODE)


def actor_from_event(event: Mapping[str, Any], *, admin: bool | None = None) -> dict[str, str]:
    """``{sub, kind}`` of an API Gateway event's caller (never an email).

    ``agent`` / ``mcp`` for those synthetic subjects, ``plan`` for a plan step acting
    for its approver (the sub is the approver's, ``plan_id`` the plan's: shared/actor_stamp.py),
    ``admin`` / ``user`` for a person,
    ``system`` when the event carries no subject. ``admin`` overrides the groups claim
    when the route decided it itself (a board-pool token's groups are never honoured).
    """
    claims = claims_from_event(event)
    sub = claim_text(claims, 'sub')
    if not sub:
        return dict(SYSTEM_ACTOR)
    if sub.startswith(AGENT_SUBJECT_PREFIX):
        return {'sub': sub, 'kind': 'agent'}
    if sub.startswith(DELEGATED_SUBJECT_PREFIX):
        return {'sub': sub, 'kind': 'mcp'}
    principal = claim_text(claims, PLAN_PRINCIPAL_CLAIM)
    if principal.startswith(PLAN_PRINCIPAL_PREFIX):
        return _plan_actor(sub, principal.removeprefix(PLAN_PRINCIPAL_PREFIX))
    is_admin = ADMIN_GROUP in get_caller_groups(dict(event)) if admin is None else admin
    return {'sub': sub, 'kind': 'admin' if is_admin else 'user'}


def _plan_actor(sub: str, plan_id: str) -> dict[str, str]:
    """A plan step's actor: the approver's ``sub``, ``kind: plan`` and the plan's id when it is one (``pl_…``)."""
    # Imported here: only a plan step's write reads the plan contract (shared/plan_contract.json), not every route.
    from shared.plan_schema import is_plan_id
    actor = {'sub': sub, 'kind': PLAN_ACTOR_KIND}
    if is_plan_id(plan_id):
        actor[PLAN_ID_FIELD] = plan_id
    return actor


def _texts(values: Mapping[str, object]) -> dict[str, str]:
    """The non-empty string values, each cut to a bounded length."""
    return {str(k): v[:_MAX_TEXT] for k, v in values.items() if isinstance(v, str) and v}


def record_delete_once(
    table: Any,
    *,
    kind: str,
    record_id: str,
    target: Mapping[str, str],
    actor: Mapping[str, str] | None,
    reason: str | None = None,
    counts: Mapping[str, int] | None = None,
    deleted_at: str | None = None,
) -> bool:
    """The ``AUDIT#delete`` row of a delete that may be run again until it finishes (a participant's erasure, a
    feedback form's): ``sk`` ``{kind}#{record_id}``, deterministic, put only if absent, so every attempt writes it
    and one delete has exactly one row, never two and never none. True when this call wrote it, False when an earlier
    attempt had. ``counts``: what else the delete is about to remove, by name (a form's ``test_responses_deleted``),
    as the first attempt counted it. ``deleted_at``: a row written after its delete (a project's lost row, since
    7.199.00) gives the delete's own time, and the row's ``recorded_at`` says when it was written. Unlike
    ``record_delete`` it RAISES on any other failure: the delete is not done until its record is."""
    item = _record_item(lambda _now: f'{kind}#{record_id}', kind=kind, target=target, actor=actor, reason=reason,
                        counts=counts, deleted_at=deleted_at)
    try:
        _put_new(table, item)
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        # An earlier attempt wrote the record: its copy is the stored record's (the same key, the same fields), put
        # again in case that attempt stopped between the two.
        if workspace_of(item) is not None:
            _copy_stored(table, item)
        return False
    _put_twin(item)
    return True


def record_delete_first(
    table: Any,
    *,
    kind: str,
    target: Mapping[str, str],
    actor: Mapping[str, str] | None,
    count: int | None = None,
    reason: str | None = None,
) -> None:
    """The ``AUDIT#delete`` row of a delete that is recorded BEFORE it runs and may happen again later (a form's test
    responses, since 7.55.00: each delete is its own event; since 8.01.00 a +1 or a list member removed, a
    conversation, a board): a new row each time (``sk`` ``{iso}#{uuid4 hex}``), with ``count`` when given, the rows
    the delete is about to remove. It RAISES on any failure: the caller deletes nothing without its record."""
    item = _record_item(lambda now: f'{now}#{uuid.uuid4().hex}', kind=kind, target=target, actor=actor,
                        reason=reason, count=count)
    _put_new(table, item)
    _put_twin(item)


def record_before_delete(
    table: Any,
    *,
    kind: str,
    target: Mapping[str, str],
    actor: Mapping[str, str] | None,
    record_id: str | None = None,
    reason: str | None = None,
) -> None:
    """Record a delete BEFORE it runs (8.01.00, G115), in ``table``'s ``AUDIT#delete`` (and its workspace's copy when
    ``target`` names one): with ``record_id`` once (``record_delete_once``: a delete retried until it finishes keeps
    one row; ``scoped_record_id`` builds it), without one a new row each time (``record_delete_first``: something that
    can come back and be deleted again). A record that cannot be written raises ``DeleteNotRecorded`` (the route's
    503, ``refuse_unrecorded_delete``): the caller deletes nothing."""
    try:
        if record_id is None:
            record_delete_first(table, kind=kind, target=target, actor=actor, reason=reason)
        else:
            record_delete_once(table, kind=kind, record_id=record_id, target=target, actor=actor, reason=reason)
    except (ClientError, BotoCoreError) as error:
        refuse_unrecorded_delete(kind, error)


def refuse_unrecorded_delete(kind: str, error: Exception) -> NoReturn:
    """Log (``kind`` and the error's type only) and count (``DeleteRecordFailures``) a delete whose record could not be
    written first, and refuse it: ``DeleteNotRecorded``, the 503 ``DELETE_NOT_RECORDED``. Also for a record a route
    writes in its workspace's own audit (an agent's or a workflow's, shared/agents_delete.py)."""
    logger.warning('A delete was refused: its record could not be written',
                   extra={'kind': kind, 'error_type': type(error).__name__})
    metrics.add_metric(name='DeleteRecordFailures', unit='Count', value=1)
    raise DeleteNotRecorded() from error


#: The fields every ``AUDIT#delete`` row has or may have; a ``counts`` name is never one of them.
_ROW_FIELDS: Final = frozenset({'pk', 'sk', 'kind', 'target', 'actor', 'deleted_at', 'recorded_at', 'reason',
                                 'count'})


def _record_item(sort_key: Callable[[str], str], *, kind: str, target: Mapping[str, str],
                 actor: Mapping[str, str] | None, reason: str | None, count: int | None = None,
                 counts: Mapping[str, int] | None = None, deleted_at: str | None = None) -> dict[str, Any]:
    """One ``AUDIT#delete`` row (``sort_key`` given the time). ``counts`` adds whole-number fields by name, never one
    of the row's own. ``deleted_at`` given: the row's, with ``recorded_at`` the time it is written."""
    now = now_iso()
    item: dict[str, Any] = {
        'pk': AUDIT_PK,
        'sk': sort_key(now),
        'kind': kind,
        'target': _texts(target),
        'actor': _texts(actor) if actor else dict(SYSTEM_ACTOR),
        'deleted_at': deleted_at or now,
    }
    if deleted_at:
        item['recorded_at'] = now
    if reason:
        item['reason'] = reason[:_MAX_TEXT]
    if count is not None:
        item['count'] = count
    for name, value in (counts or {}).items():
        if name in _ROW_FIELDS:
            raise ValueError(f'{name!r} is one of the audit row\'s own fields')
        item[name] = value
    return item


def _put_new(table: Any, item: Mapping[str, Any]) -> None:
    """Put ``item`` only if its key is new; errors propagate (a taken key is the conditional check's failure)."""
    table.put_item(Item=dict(item), ConditionExpression='attribute_not_exists(pk)')


def workspace_of(record: Mapping[str, Any]) -> str | None:
    """The workspace id a record's target names in ``workspace`` (``delete_target``), or None (the deployment's)."""
    target = record.get('target')
    ws = target.get(TARGET_WORKSPACE) if isinstance(target, Mapping) else None
    return ws if isinstance(ws, str) and ws else None


def workspace_twin(record: Mapping[str, Any]) -> dict[str, Any] | None:
    """The copy of ``record`` (an ``AUDIT#delete`` row) for its workspace's own audit partition, ``AUDIT#WS#{ws}``, or
    None when its target names no workspace. Its sort key is ``{at}#{digest}``: ``at`` the record's time (its
    ``recorded_at`` for a late row, else its ``deleted_at``) and the first hex digits of a SHA-256 of the record's sort
    key, so the same record always gives the same copy. ValueError for a target naming no well-formed workspace id."""
    ws = workspace_of(record)
    if ws is None:
        return None
    at = str(record.get('recorded_at') or record['deleted_at'])
    digest = hashlib.sha256(str(record['sk']).encode('utf-8')).hexdigest()[:_TWIN_DIGEST_CHARS]
    fields = {name: value for name, value in record.items() if name not in ('pk', 'sk')}
    return {**fields, 'pk': audit_key(ws), 'sk': f'{at}#{digest}', 'record': AUDIT_PK, 'record_sk': record['sk'],
            'at': at}


def _put_twin(record: Mapping[str, Any]) -> None:
    """Copy ``record`` into its workspace's audit partition (``workspace_twin``), when its target names one; never
    raises: a failure is logged and counted (the module docstring)."""
    try:
        twin = workspace_twin(record)
        if twin is not None:
            put_new_audit_row(configured_table(get_workspaces_table(), 'Workspaces'), twin)
    except Exception as exc:  # noqa: BLE001 - a record's copy never fails the delete its record proves
        _copy_failed(record, exc)


def _copy_stored(table: Any, item: Mapping[str, Any]) -> None:
    """The copy of the record an earlier attempt stored at ``item``'s key (read strongly), when there is one; never
    raises."""
    try:
        stored = table.get_item(Key={'pk': AUDIT_PK, 'sk': item['sk']}, ConsistentRead=True).get('Item')
    except Exception as exc:  # noqa: BLE001 - a record's copy never fails the delete its record proves
        _copy_failed(item, exc)
        return
    if isinstance(stored, dict):
        _put_twin(stored)


def _copy_failed(record: Mapping[str, Any], error: Exception) -> None:
    """Log (the record's kind and the error's type only) and count a copy that could not be written."""
    logger.warning("Could not copy a delete's record into its workspace's audit",
                   extra={'kind': record.get('kind'), 'error_type': type(error).__name__})
    metrics.add_metric(name='DeleteRecordCopyFailures', unit='Count', value=1)


def delete_target(workspace: WorkspaceScope | None, **ids: str) -> dict[str, str]:
    """A delete record's target: the ids, and the workspace's id when the delete was a workspace's (the record is in
    the deployment's ``AUDIT#delete`` partition, naming it, as a product document's delete is since 7.106.00, and,
    since 8.00.00, copied into the workspace's own ``AUDIT#WS#{ws}``: ``workspace_twin``); a deployment's delete names
    none, as before."""
    return {**ids, TARGET_WORKSPACE: workspace.ws} if workspace is not None else dict(ids)


def scoped_record_id(workspace: WorkspaceScope | None, *ids: str) -> str:
    """The ``record_id`` of a ``record_delete_once`` row (its key ``{kind}#{record_id}``) for the ids of a delete:
    ``{id}#{id}…`` for the deployment's, as before; ``{ws}#{id}#{id}…`` for a workspace's (since 3h-S4 part 2: a
    project's, a comment series'), so a workspace's row never meets the deployment's of the same ids in the one
    ``AUDIT#delete`` partition (a workspace id holds no ``#``)."""
    joined = '#'.join(ids)
    return joined if workspace is None else f'{workspace.ws}#{joined}'


def record_delete(
    table: Any,
    *,
    kind: str,
    target: Mapping[str, str],
    actor: Mapping[str, str] | None,
    reason: str | None = None,
) -> None:
    """Write one ``AUDIT#delete`` row to ``table``, and its copy in its workspace's audit when its target names one;
    never raises (see the module docstring)."""
    try:
        item = _record_item(lambda now: f'{now}#{uuid.uuid4().hex}', kind=kind, target=target, actor=actor,
                            reason=reason)
        _put_new(table, item)
    except Exception as exc:  # noqa: BLE001 - recording a delete never fails the delete
        logger.warning('Could not record a delete', extra={'kind': kind, 'error_type': type(exc).__name__})
        # Visible, not silent: a delete that went through without its record can be found and backfilled.
        metrics.add_metric(name='DeleteRecordFailures', unit='Count', value=1)
        return
    _put_twin(item)

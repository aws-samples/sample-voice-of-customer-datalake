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

Recording a delete never fails the delete: ``record_delete`` logs a warning (the kind
only), counts the ``DeleteRecordFailures`` metric (namespace ``VoC``) so a missing record is visible, and
returns. ``record_delete_once`` and ``record_delete_first`` are the strict pair: their record is written BEFORE the
delete and raises when it cannot be, so nothing is deleted without its row (the one exception: a project's late row,
7.199.00, written by a retry after its delete finished without one).
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Final

from botocore.exceptions import ClientError

from shared.actor_stamp import PLAN_ACTOR_KIND, PLAN_ID_FIELD
from shared.ai_writing import PLAN_PRINCIPAL_CLAIM, PLAN_PRINCIPAL_PREFIX
from shared.api import get_caller_groups
from shared.aws import is_conditional_check_failure
from shared.logging import logger, metrics
from shared.project_access import (
    ADMIN_GROUP,
    AGENT_SUBJECT_PREFIX,
    DELEGATED_SUBJECT_PREFIX,
    claim_text,
    claims_from_event,
)
from shared.silver_provenance import SYSTEM_ACTOR
from shared.timestamps import now_iso

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

__all__ = ['actor_from_event', 'delete_target', 'record_delete', 'record_delete_first', 'record_delete_once',
           'scoped_record_id']

AUDIT_PK: Final = 'AUDIT#delete'
#: Each target id / actor field / reason is cut to this many characters.
_MAX_TEXT: Final = 300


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
    try:
        _put_record(table, lambda _now: f'{kind}#{record_id}', kind=kind, target=target, actor=actor, reason=reason,
                    counts=counts, deleted_at=deleted_at)
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def record_delete_first(
    table: Any,
    *,
    kind: str,
    target: Mapping[str, str],
    actor: Mapping[str, str] | None,
    count: int,
    reason: str | None = None,
) -> None:
    """The ``AUDIT#delete`` row of a delete that is recorded BEFORE it runs and may happen again later (a form's test
    responses, since 7.55.00: each delete is its own event): a new row each time (``sk`` ``{iso}#{uuid4 hex}``, as
    ``record_delete``), with ``count``, the rows the delete is about to remove. Unlike ``record_delete`` it RAISES on
    any failure: the caller deletes nothing without its record."""
    _put_record(table, lambda now: f'{now}#{uuid.uuid4().hex}', kind=kind, target=target, actor=actor, reason=reason,
                count=count)


#: The fields every ``AUDIT#delete`` row has or may have; a ``counts`` name is never one of them.
_ROW_FIELDS: Final = frozenset({'pk', 'sk', 'kind', 'target', 'actor', 'deleted_at', 'recorded_at', 'reason',
                                 'count'})


def _put_record(table: Any, sort_key: Callable[[str], str], *, kind: str, target: Mapping[str, str],
                actor: Mapping[str, str] | None, reason: str | None, count: int | None = None,
                counts: Mapping[str, int] | None = None, deleted_at: str | None = None) -> None:
    """One ``AUDIT#delete`` row (``sort_key`` given the time), put only if its key is new; errors propagate.
    ``counts`` adds whole-number fields by name, never one of the row's own. ``deleted_at`` given: the row's, with
    ``recorded_at`` the time it is written."""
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
    table.put_item(Item=item, ConditionExpression='attribute_not_exists(pk)')


def delete_target(workspace: WorkspaceScope | None, **ids: str) -> dict[str, str]:
    """A delete record's target: the ids, and the workspace's id when the delete was a workspace's (the record stays in
    the deployment's ``AUDIT#delete`` partition, naming it, as a product document's delete does since 7.106.00); a
    deployment's delete names none, as before."""
    return {**ids, 'workspace': workspace.ws} if workspace is not None else dict(ids)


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
    """Write one ``AUDIT#delete`` row to ``table``; never raises (see the module docstring)."""
    try:
        _put_record(table, lambda now: f'{now}#{uuid.uuid4().hex}', kind=kind, target=target, actor=actor,
                    reason=reason)
    except Exception as exc:  # noqa: BLE001 - recording a delete never fails the delete
        logger.warning('Could not record a delete', extra={'kind': kind, 'error_type': type(exc).__name__})
        # Visible, not silent: a delete that went through without its record can be found and backfilled.
        metrics.add_metric(name='DeleteRecordFailures', unit='Count', value=1)

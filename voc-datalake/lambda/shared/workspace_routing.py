"""The workspace of a public, non-user entry point, from a server-side record (docs/multi-workspace.md, "Public and
non-user entry points"), and the one writer of a workspace on an asynchronous payload or message.

A public route has no signed-in caller, so no membership to resolve: its workspace comes from a row the platform
wrote in ``voc-workspaces``, never from what the caller sent (a header, a body or query field):

* a feedback form created in a workspace has a lookup row ``FORM#{form id}`` / ``META`` naming it (``workspace_id``,
  ``created_at``), written when the form is created (``claim_lookup``) and removed with it (``release_lookup``); a
  prototype version's pin form made in a workspace holds one too (``hold_lookup``, idempotent for a replayed save,
  3h-S7);
  the public config, iframe and submit routes read it first (``route_public_id``). No row: a deployment form, as
  before;
* a webhook ``POST /webhooks/{plugin}/{ws}``: the ``{ws}`` path value is only the key of the workspace's own
  ``WS#{ws}`` / ``META`` row (``route_workspace_id``); the scope is built from the row read, not from the path;
* a workspace's public board page (7.514.00): its ``X-Board-Workspace`` slug is only the key of the platform's slug
  guard ``SLUG#{slug}`` / ``META`` (shared/platform_workspaces.py), whose ``workspace_id`` names the workspace
  (``route_workspace_slug``); a deleted guard (``deleted_at``) routes nowhere;
* a room vote opened in a workspace has a routing row ``VOTE#{session id}`` / ``META`` in voc-aggregates naming it
  (``workspace_id``, ``created_at``, and the session's own ``ttl``), written when the vote is opened
  (``claim_vote_route``); the ballot page's public config and submit read it first (``route_vote_id``). No row: the
  deployment's vote, as before. It lives in voc-aggregates, beside the session it routes to, so it expires with it;
* a workspace inbox's address has a claim ``EMAIL_INBOX#{local}`` / ``META`` in voc-aggregates naming it
  (``workspace_id`` alone), written and released by its admins' settings (``claim_inbox``, ``release_inbox``, E1);
  the email intake worker reads it (``route_inbox``: ``claimed_by``, then the workspace's status, E2). No claim: the
  deployment's mail, as before;
* the deployment's own address (a webhook's ``/webhooks/{plugin}``, the inbox's aliases) once M3's cut-over moved the
  deployment: the mark ``MIGRATION#mark`` / ``mark`` in voc-workspaces names default (``route_marked``, 7.586.00).

Either way the workspace must be ``active``: a row naming a malformed, unknown or ``deleting`` workspace raises
``Unroutable``, which each route answers exactly as it answers an unknown id (no oracle for which workspace owns
what). The scope is built by the layer (shared/ws_repo.py ``scope_from_lookup``) from the item this module read
itself (shared/aws.py ``consistent_item``), and a payload or message names the workspace only through
``workspace_payload``: from a request's resolved membership (a ``WorkspaceContext``) or from a ``RoutedWorkspace``,
which only this module builds. shared/test/test_ws_raw_access.py pins all three.

Reads are strongly consistent, so a deleted form or a workspace set to ``deleting`` is refused at once.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import consistent_item, is_conditional_check_failure
from shared.migration_freeze import deployment_frozen
from shared.migration_mark import MARK_KEY, MARK_READ_ATTRIBUTES, MIGRATED_TO
from shared.workspace import ACTIVE, WorkspaceContext
from shared.workspace_ids import is_workspace_id, is_workspace_slug, ws_key
from shared.ws_repo import (
    FORM_LOOKUP_PREFIX,
    INBOX_LOOKUP_PREFIX,
    LOOKUP_SORT_KEY,
    SLUG_GUARD_READ_ATTRIBUTES,
    SLUG_PARTITION_PREFIX,
    STATUS_READ_ATTRIBUTES,
    VOTE_LOOKUP_PREFIX,
    WORKSPACE_FIELD,
    WorkspaceScope,
    scope_from_lookup,
)

__all__ = [
    'RoutedWorkspace',
    'Unroutable',
    'claim_inbox',
    'claim_lookup',
    'claim_vote_route',
    'claimed_by',
    'hold_lookup',
    'release_inbox',
    'release_lookup',
    'route_inbox',
    'route_marked',
    'route_public_id',
    'route_vote_id',
    'route_workspace_id',
    'route_workspace_slug',
    'workspace_payload',
]



class Unroutable(Exception):
    """A lookup row, or a webhook's workspace, that routes nowhere: a malformed id, an unknown workspace or one that is
    not ``active``. The caller answers as for an unknown id, so the answer confirms nothing."""


@dataclass(frozen=True)
class RoutedWorkspace:
    """The active workspace a public entry point acts in, from a stored row. Built only by this module."""

    scope: WorkspaceScope

    @property
    def ws(self) -> str:
        return self.scope.ws


def lookup_key(form_id: str) -> dict[str, str]:
    """``{pk: 'FORM#{form id}', sk: 'META'}``: a workspace form's lookup row in voc-workspaces."""
    if not form_id:
        raise ValueError('not a lookup key')
    return {'pk': f'{FORM_LOOKUP_PREFIX}{form_id}', 'sk': LOOKUP_SORT_KEY}


def _routed(table: Any, ws: str) -> RoutedWorkspace:
    """The workspace ``ws`` names as a ``RoutedWorkspace``, from its own stored ``META`` row (the scope built from
    that row, never from ``ws``), when the row is there and ``active``; ``Unroutable`` otherwise."""
    # Its key and status only (shared/ws_repo.py STATUS_READ_ATTRIBUTES): the webhook role's GetItem on ``WS#*`` is
    # held to exactly these (lib/utils/workspace-resolution-grants.ts grantWorkspaceStatusRead), so it never reads a
    # ``MEMBER#`` row's email or name.
    meta = consistent_item(table, {'pk': ws_key(ws), 'sk': LOOKUP_SORT_KEY}, STATUS_READ_ATTRIBUTES)
    if meta is None or meta.get('status') != ACTIVE:
        raise Unroutable
    try:
        scope = scope_from_lookup(meta)
    except ValueError as error:
        raise Unroutable from error
    return RoutedWorkspace(scope)


def route_public_id(table: Any, form_id: str) -> RoutedWorkspace | None:
    """The workspace a form id belongs to: None when it has no lookup row (a deployment form, served as before), the
    ``RoutedWorkspace`` of an active workspace, else ``Unroutable``."""
    row = consistent_item(table, lookup_key(form_id))
    if row is None:
        return None
    try:
        scope = scope_from_lookup(row)
    except ValueError as error:
        raise Unroutable from error
    return _routed(table, scope.ws)


def route_workspace_id(table: Any, ws: object) -> RoutedWorkspace:
    """The active workspace whose own ``META`` row ``ws`` is the key of (a webhook's path value: only a lookup key),
    else ``Unroutable``."""
    if not isinstance(ws, str) or not is_workspace_id(ws):
        raise Unroutable
    return _routed(table, ws)


def route_workspace_slug(table: Any, slug: object) -> RoutedWorkspace:
    """The active workspace a public board page names by its slug (``X-Board-Workspace``, 7.514.00): the slug is only
    the key of the platform's guard ``SLUG#{slug}`` / ``META``, read projected to ``SLUG_GUARD_READ_ATTRIBUTES``, and
    the workspace is the one its ``workspace_id`` names. A slug no workspace may have (never read), no guard, a deleted
    guard, a guard naming no workspace id, or a workspace not ``active`` raise ``Unroutable``."""
    if not is_workspace_slug(slug):
        raise Unroutable
    guard = consistent_item(table, {'pk': f'{SLUG_PARTITION_PREFIX}{slug}', 'sk': LOOKUP_SORT_KEY},
                            SLUG_GUARD_READ_ATTRIBUTES)
    ws = None if guard is None or 'deleted_at' in guard else guard.get(WORKSPACE_FIELD)
    if not isinstance(ws, str) or not is_workspace_id(ws):
        raise Unroutable
    return _routed(table, ws)


def claim_lookup(table: Any, form_id: str, scope: WorkspaceScope, at: str) -> None:
    """Write the lookup row of a new form of ``scope`` (a conditional put: an id already routed raises the
    ``ConditionalCheckFailedException``, nothing overwritten)."""
    table.put_item(Item={**lookup_key(form_id), WORKSPACE_FIELD: scope.ws, 'created_at': at},
                   ConditionExpression='attribute_not_exists(pk)')


def hold_lookup(table: Any, form_id: str, scope: WorkspaceScope, at: str) -> None:
    """``claim_lookup`` for an id a retry may claim again (a prototype version's pin form, 3h-S7: its id is a pure
    function of the workspace and the version, so a replayed save claims it twice): a row already naming ``scope`` is
    kept as it is; one naming another workspace raises ``Unroutable`` (it cannot happen for a scoped pin form id, and
    nothing is overwritten if it ever does)."""
    try:
        claim_lookup(table, form_id, scope, at)
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        row = consistent_item(table, lookup_key(form_id))
        if row is None or row.get(WORKSPACE_FIELD) != scope.ws:
            raise Unroutable from error


def release_lookup(table: Any, form_id: str, scope: WorkspaceScope) -> None:
    """Remove the lookup row of a form of ``scope``: only one that names ``scope`` (another workspace's row, or none,
    is left as it is, silently, so the answer confirms nothing)."""
    try:
        table.delete_item(Key=lookup_key(form_id), ConditionExpression='#ws = :ws',
                          ExpressionAttributeNames={'#ws': WORKSPACE_FIELD},
                          ExpressionAttributeValues={':ws': scope.ws})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def inbox_claim_key(local: str) -> dict[str, str]:
    """``{pk: 'EMAIL_INBOX#{local}', sk: 'META'}`` (``local`` case folded): a workspace inbox's claim of its address's
    local part in voc-aggregates (E1), naming its workspace; routing configuration, not customer data. ValueError for
    an empty part or one holding ``#`` or ``@``."""
    folded = local.casefold()
    if not folded or '#' in folded or '@' in folded:
        raise ValueError('not an inbox local part')
    return {'pk': f'{INBOX_LOOKUP_PREFIX}{folded}', 'sk': LOOKUP_SORT_KEY}


#: ``claim_inbox``'s answers: this call wrote the claim, or the workspace held it already (None: another holds it).
CLAIMED: Final = 'claimed'
ALREADY_OURS: Final = 'already_ours'


def claim_inbox(aggregates: Any, local: str, scope: WorkspaceScope) -> str | None:
    """Claim ``local`` for ``scope``'s inbox (a put of a new key): ``CLAIMED`` when this call wrote it,
    ``ALREADY_OURS`` when the workspace held it already, None when another workspace holds it (nothing overwritten either way; the row there
    read from the failed condition, no extra read). The row names its workspace and nothing else (who turned the
    address on is its settings row's ``updated_by``)."""
    try:
        aggregates.put_item(Item={**inbox_claim_key(local), WORKSPACE_FIELD: scope.ws},
                            ConditionExpression='attribute_not_exists(pk)',
                            ReturnValuesOnConditionCheckFailure='ALL_OLD')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        held = (error.response.get('Item') or {}).get(WORKSPACE_FIELD)
        return ALREADY_OURS if held in (scope.ws, {'S': scope.ws}) else None
    return CLAIMED


def claimed_by(aggregates: Any, local: str) -> str | None:
    """The workspace id the claim of ``local`` names (a consistent read of its key and workspace alone), else None (no
    claim, or a part no claim can have)."""
    try:
        key = inbox_claim_key(local)
    except ValueError:
        return None
    row = consistent_item(aggregates, key, ('pk', 'sk', WORKSPACE_FIELD))
    ws = (row or {}).get(WORKSPACE_FIELD)
    return ws if isinstance(ws, str) else None


def route_inbox(aggregates: Any, local: str, workspaces: Any) -> RoutedWorkspace | None:
    """The workspace a local part at the inbound domain is claimed by (E2): None when no workspace claims it (the
    deployment's mail, as before), the ``RoutedWorkspace`` of an active workspace (its ``META`` status read in
    ``workspaces``, as a room vote's route is), else ``Unroutable``. Whether its address is on is its settings row's
    (the caller checks both, never the claim alone)."""
    ws = claimed_by(aggregates, local)
    if ws is None:
        return None
    if not is_workspace_id(ws):
        raise Unroutable
    return _routed(workspaces, ws)


def release_inbox(aggregates: Any, local: str, scope: WorkspaceScope) -> None:
    """Release ``scope``'s claim of ``local``: only one that names ``scope`` (another workspace's, or none, is left as
    it is, silently)."""
    try:
        aggregates.delete_item(Key=inbox_claim_key(local), ConditionExpression='#ws = :ws',
                               ExpressionAttributeNames={'#ws': WORKSPACE_FIELD},
                               ExpressionAttributeValues={':ws': scope.ws})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def vote_route_key(session_id: str) -> dict[str, str]:
    """``{pk: 'VOTE#{session id}', sk: 'META'}``: a workspace room vote's routing row in voc-aggregates."""
    if not session_id:
        raise ValueError('not a vote route key')
    return {'pk': f'{VOTE_LOOKUP_PREFIX}{session_id}', 'sk': LOOKUP_SORT_KEY}


def claim_vote_route(aggregates: Any, session_id: str, scope: WorkspaceScope, at: str, ttl: int) -> None:
    """Write the routing row of a room vote opened in ``scope`` (a conditional put: a session id already routed raises
    the ``ConditionalCheckFailedException``, nothing overwritten). It expires with its session (``ttl``, the session's
    own deadline): a room vote lives at most a day, so its route needs no release. DynamoDB removes the two expired
    rows separately (each up to about two days late), so a dead vote whose route went first reads as an unknown
    session rather than as expired: the vote was over either way."""
    aggregates.put_item(Item={**vote_route_key(session_id), WORKSPACE_FIELD: scope.ws, 'created_at': at, 'ttl': ttl},
                        ConditionExpression='attribute_not_exists(pk)')


def route_marked(workspaces: Any, *, frozen: bool | None = None) -> RoutedWorkspace | None:
    """Where a delivery to the deployment's own address goes once M3's cut-over moved the deployment (the webhooks'
    old address, 7.465.00; the email intake's aliases, 7.586.00, the route split's slice C3): None while it has not
    moved (no mark row, or M3's freeze row still standing: the deployment's still, as before), else the
    ``RoutedWorkspace`` of the active workspace the mark names (default, read from its own ``META``). Once writes are
    open a mark naming no workspace id, or a default missing or not active, is ``Unroutable``: never the deployment's.
    The mark, then the freeze row only when a mark exists (not at all when ``frozen`` is given), then default's
    ``META``, each strongly consistent and uncached, so a rollback's cleared mark takes effect at the next delivery; a
    failed read raises, never read as not moved. ``frozen``: the freeze row's answer when the caller has just read it
    itself, in the same delivery, before the mark (the email intake's ``deployment_context``, 7.595.00), so the row is
    read once; None reads it here (and ``frozen=True`` answers None, still the deployment's). Read first, it leaves no
    window a second read would close: M3's mark is written under its own freeze row (the mark's transaction requires
    it), and under a mark only the close lifts that row, so "no freeze row" then a mark is the closed move."""
    mark = consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES)
    if mark is None or (deployment_frozen(workspaces) if frozen is None else frozen):
        return None
    return route_workspace_id(workspaces, mark.get(MIGRATED_TO))


def route_vote_id(aggregates: Any, session_id: str, workspaces: Callable[[], Any]) -> RoutedWorkspace | None:
    """The workspace a room vote's session id belongs to: None when it has no routing row (the deployment's session,
    served as before), the ``RoutedWorkspace`` of an active workspace (its ``META`` read in ``workspaces()``, opened
    only for a routed id), else ``Unroutable``. The row is the server's, written when the vote was opened; the caller
    sends only the id."""
    row = consistent_item(aggregates, vote_route_key(session_id))
    if row is None:
        return None
    try:
        scope = scope_from_lookup(row)
    except ValueError as error:
        raise Unroutable from error
    return _routed(workspaces(), scope.ws)


def workspace_payload(payload: Mapping[str, Any], source: object) -> dict[str, Any]:
    """An asynchronous payload or message on either path: an operator route's invoke payload (Run now, a web
    scraper's run), a form's submission, a webhook's delivery, an erasure job's row and invoke event.

    A ``workspace_id`` among ``payload``'s fields (one a body or a source payload carried) is dropped first, so
    deployment-wide (``source`` None) it names no workspace, and otherwise ``workspace_id`` is the server's workspace,
    set after every other field. ``source`` must be a ``WorkspaceContext`` (a request's resolved membership, built only
    by shared/workspace.py and shared/workspace_members.py) or a ``RoutedWorkspace`` (a stored row's, built only
    here): anything else is a ``TypeError``, never a workspace (typed ``object`` so the check is also a type guard).
    """
    fields = {name: value for name, value in payload.items() if name != WORKSPACE_FIELD}
    if source is None:
        return fields
    if not isinstance(source, WorkspaceContext | RoutedWorkspace):
        raise TypeError('a workspace payload needs a resolved or a stored-row workspace')
    return {**fields, WORKSPACE_FIELD: source.ws}

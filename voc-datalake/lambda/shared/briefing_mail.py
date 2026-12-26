"""Which scopes mail a person their morning brief, on the one subscription of their address (8.00.00).

SNS keeps one subscription per address and topic (a second Subscribe of it answers the same one), so a person in
several workspaces has one subscription whatever the number of scopes that mail them. Each scope's choice stays its
own through the subscription's filter policy, ``{"sub": [<sub>], "scope": [<scope>, …]}``: the scopes whose brief is
mailed to them, ``deployment`` for the deployment's brief and a workspace's id for its own. Every message the worker
publishes carries its ``scope`` (briefing/mailer.py), so a scope that turned email off is not delivered even when its
build raced the change, and the last scope to turn email off removes the subscription.

The list lives on the person's own row, ``USERCTX#{sub}`` / ``briefing_email`` in voc-aggregates (a sibling of their
deployment preferences; the migration keeps it deployment-wide, scripts/workspaces/migration_families.py
``person_preferences``): the subscription's ARN, a hash of its address (never the address) and the scopes. It is
written conditionally on its ``version``, so two saves at once never lose a scope (the loser reads again). A workspace
request reads and writes only this row of the person's, never another workspace's preferences.

A subscription made before 8.00.00 (the deployment's brief, its filter ``{"sub": [<sub>]}``) has no row: the first
save that meets it adopts it, with ``deployment`` while the deployment's own preferences mail the brief. After the
cut-over the deployment's preferences were copied into default (scripts/workspaces/migration_briefs.py), so default's
brief is published under ``deployment`` too (``message_scopes``): a subscription the deployment's brief made keeps
carrying default's copy, and default's own email off also lets go of ``deployment``.
"""
from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.company_context import user_context_pk
from shared.dynamo_values import as_count
from shared.ws_repo import WorkspaceScope

if TYPE_CHECKING:
    from shared.deployment_freeze import FreezeState

MAIL_SK: Final = 'briefing_email'
#: The message attribute (and the filter policy's key) naming the scope a brief belongs to.
SCOPE_ATTRIBUTE: Final = 'scope'
#: The deployment's brief's scope (a workspace's is its id, ``ws_…``, never this word).
DEPLOYMENT_SCOPE: Final = 'deployment'
#: How many times a save that lost a race reads the row again before it gives up.
MAX_ATTEMPTS: Final = 3


class MailRowContended(RuntimeError):
    """The person's row kept changing under every attempt (``MAX_ATTEMPTS``): the save is answered as a retry."""


def scope_name(workspace: WorkspaceScope | None) -> str:
    """The scope of the brief of ``workspace`` (``deployment`` for None)."""
    return DEPLOYMENT_SCOPE if workspace is None else workspace.ws


def mail_key(sub: str) -> dict[str, str]:
    """The person's row: ``USERCTX#{sub}`` / ``briefing_email``."""
    return {'pk': user_context_pk(sub), 'sk': MAIL_SK}


def filter_policy(sub: str, scopes: Iterable[str]) -> str:
    """The subscription's filter policy: the person's own messages, of the scopes that mail them."""
    return json.dumps({'sub': [sub], SCOPE_ATTRIBUTE: sorted(set(scopes))})


def message_scopes(workspace: WorkspaceScope | None, state: FreezeState | None) -> list[str]:
    """The scopes a brief's message is published under: its own, and ``deployment`` too for the workspace the
    deployment moved into (``state``: shared/deployment_freeze.py ``move_state``, the cut-over's mark), whose
    preferences are the deployment's copy. While the move cannot be told (``state`` None, or its ``moved`` None), a
    workspace's brief is published under both: a scope too many costs no mail (the worker mails only a scope whose
    own preferences say so), a missing one would."""
    own = scope_name(workspace)
    if workspace is None:
        return [own]
    unknown = state is None or state.moved is None
    moved_here = state is not None and state.moved is True and state.marked == workspace.ws
    return [own, DEPLOYMENT_SCOPE] if unknown or moved_here else [own]


@dataclass(frozen=True)
class Mail:
    """The person's row: the subscription (``arn``, ``endpoint_hash``), the scopes it mails, whether its filter still
    waits to be applied (``filter_stale``: SNS refused the change, the next save or read tries again) and the row's
    ``version`` (0: no row yet)."""

    arn: str | None = None
    endpoint_hash: str | None = None
    scopes: frozenset[str] = frozenset()
    filter_stale: bool = False
    version: int = 0

    def joined(self, scope: str) -> Mail:
        return replace(self, scopes=self.scopes | {scope})

    def left(self, scopes: Iterable[str]) -> Mail:
        return replace(self, scopes=self.scopes - set(scopes))


def _text(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


def _scopes(value: object) -> frozenset[str]:
    """The stored scopes (a list; anything else reads as none)."""
    return frozenset(scope for scope in value if isinstance(scope, str)) if isinstance(value, list) else frozenset()


def read(table: Any, sub: str) -> Mail | None:
    """The person's row, read strongly; None when there is none."""
    item = table.get_item(Key=mail_key(sub), ConsistentRead=True).get('Item')
    if not isinstance(item, Mapping):
        return None
    return Mail(arn=_text(item.get('subscription_arn')), endpoint_hash=_text(item.get('endpoint_hash')),
                scopes=_scopes(item.get('scopes')), filter_stale=item.get('filter_stale') is True,
                version=as_count(item.get('version')))


def save(table: Any, sub: str, before: Mail, after: Mail, now_iso: str) -> bool:
    """Write ``after`` over ``before`` (its version, or no row for version 0); False when another save came first."""
    condition = 'attribute_not_exists(pk)' if before.version == 0 else '#version = :seen'
    values: dict[str, Any] = {':scopes': sorted(after.scopes), ':stale': after.filter_stale,
                              ':next': before.version + 1, ':now': now_iso}
    if before.version:
        values[':seen'] = before.version
    sets = ['scopes = :scopes', 'filter_stale = :stale', '#version = :next', 'updated_at = :now']
    removes = []
    for attribute, value in (('subscription_arn', after.arn), ('endpoint_hash', after.endpoint_hash)):
        if value:
            sets.append(f'{attribute} = :{attribute}')
            values[f':{attribute}'] = value
        else:
            removes.append(attribute)
    expression = f"SET {', '.join(sets)}" + (f" REMOVE {', '.join(removes)}" if removes else '')
    try:
        table.update_item(Key=mail_key(sub), UpdateExpression=expression, ConditionExpression=condition,
                          ExpressionAttributeNames={'#version': 'version'}, ExpressionAttributeValues=values)
    except ClientError as exc:
        if is_conditional_check_failure(exc):
            return False
        raise
    return True

"""An admin's lift of a person's refusal to the engineering agents' memory (8.00.00; TENETS.md D4, D5;
docs/source-policies.md, "The engineering agents"): ``POST /settings/erasure/agent-memory-lift``.

An erasure by email refuses the erased person to the agents' memory for good (engineering/agent_memory/erasure.py: a
tombstone). When the person may be remembered again (they asked for it, a wrong address was erased), an admin of the
tombstone's scope lifts it: the deployment's admins its deployment-wide tombstone (no ``X-Workspace-Id``), a
workspace's admins that workspace's own (with it), never a delegated caller. The body is ``{email, reason}``:

1. the address is resolved in the user pool as the erasure resolves it (one ``AdminGetUser`` as typed, then the
   address lower-cased; jobs/retention/directory.py's rule): only an account whose VERIFIED email it is, else 404
   (the lift is keyed by the account's ``sub``, as the tombstone is);
2. the lift is recorded first (shared/agent_memory_lifts.py ``lift_refusal``): the deployment's in voc-aggregates'
   ``AUDIT#erasure_resolutions`` (beside the erasures' other resolutions, kind ``agent_memory_lift``), a workspace's in
   its own audit ``AUDIT#WS#{ws}``; the row holds the person's hash, the tombstone's key and time, the reason, who and
   when, never the address;
3. then the lift row is put once in voc-engineering, so the memory may learn the person again; a later erasure of the
   address refuses them again (a new tombstone).

404 also without the engineering agents (no ``ENGINEERING_TABLE``) and for a person no tombstone refuses; 409
``already_lifted``. The reason follows the legal basis's rules (no personal data): it lands on rows kept for good.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.agent_memory_lifts import AUDIT_KIND, lift_refusal, tombstone_sk
from shared.api import get_caller_subject
from shared.audit_rows import put_new_audit_row
from shared.aws import get_cognito_idp_client, get_dynamodb_client
from shared.engineering_agents import ENGINEERING_TABLE_ENV
from shared.erasure_accounts import NO_SUCH_USER
from shared.erasure_resolution import AUDIT_PK
from shared.exceptions import AuthorizationError, ConfigurationError, NotFoundError, ValidationError
from shared.legal_basis import required_legal_basis
from shared.project_gate import caller_from_event
from shared.tables import get_workspaces_table
from shared.workspace import WorkspaceContext, put_workspace_audit_row
from shared.ws_repo import WorkspaceScope, scope_of

__all__ = ['lift_requested']

#: An address as the erasure takes one: something@something.something, at most 254 characters, no spaces.
_EMAIL: Final = re.compile(r'\A[^@\s]{1,64}@[^@\s]{1,189}\.[^@\s]{1,63}\Z')
#: A Cognito ``sub`` (a UUID): the person key of the agents' memory.
SUB: Final = re.compile(r'\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\Z')
_NO_ACCOUNT: Final = 'No account has this verified email'
_NO_AGENTS: Final = 'The engineering agents are not on in this deployment'


def _verified_sub(cognito: Any, pool_id: str, email: str) -> str | None:
    """The ``sub`` of the one account whose verified email ``email`` is (as typed, then lower-cased), or None."""
    address = email.strip().lower()
    for spelled in dict.fromkeys((email.strip(), address)):
        try:
            user = cognito.admin_get_user(UserPoolId=pool_id, Username=spelled)
        except ClientError as error:
            if error.response.get('Error', {}).get('Code') == NO_SUCH_USER:
                continue
            raise
        attributes = {item.get('Name'): item.get('Value') for item in user.get('UserAttributes') or []}
        sub = str(attributes.get('sub') or '')
        if (str(attributes.get('email') or '').strip().lower() == address
                and attributes.get('email_verified') == 'true' and SUB.fullmatch(sub)):
            return sub
        return None
    return None


def _recorder(aggregates: Any, workspaces: Any, scope: WorkspaceScope | None):
    """The audit row's writer of ``scope``: it raises when the row cannot be written, so nothing is lifted unrecorded."""
    def record(fields: dict[str, str]) -> None:
        if scope is not None:
            put_workspace_audit_row(workspaces, scope.ws, AUDIT_KIND, fields)
            return
        put_new_audit_row(aggregates, {'pk': AUDIT_PK, 'sk': f"{AUDIT_KIND}#{fields['lifted_at']}#{fields['lift_id']}",
                                       'kind': AUDIT_KIND, **fields})
    return record


def lift_requested(body: Mapping[str, Any], event: dict, context: WorkspaceContext | None, aggregates: Any, *,
                   now: str) -> dict[str, str]:
    """The route's work once its gate passed (``require_erasure_admin``): the caller is the admin themselves (403 for
    a delegated caller, on both paths), the body ``{email, reason}`` is checked (400), then the lift (the module
    docstring)."""
    if caller_from_event(event).delegated:
        raise AuthorizationError("A refusal to the agents' memory is lifted by an admin, never a delegated caller")
    email = body.get('email')
    if not isinstance(email, str) or not _EMAIL.fullmatch(email.strip()):
        raise ValidationError('email is required: the erased address')
    try:
        reason = required_legal_basis(body.get('reason'), 'reason')
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    pool_id = os.environ.get('USER_POOL_ID', '')
    if not pool_id:
        raise ConfigurationError('User pool not configured')
    scope = scope_of(context) if context is not None else None
    return lift_agent_memory_refusal(
        engineering=get_dynamodb_client(), cognito=get_cognito_idp_client(), pool_id=pool_id, aggregates=aggregates,
        workspaces=get_workspaces_table() if scope is not None else None, scope=scope, email=email,
        by_sub=get_caller_subject(event), reason=reason, now=now)


def lift_agent_memory_refusal(*, engineering: Any, cognito: Any, pool_id: str, aggregates: Any, workspaces: Any,
                              scope: WorkspaceScope | None, email: str, by_sub: str, reason: str,
                              now: str) -> dict[str, str]:
    """Lift ``email``'s person's refusal in ``scope`` (the module docstring): the lift's fields. ``engineering`` is a
    low-level DynamoDB client (shared/aws.py ``get_dynamodb_client``); ``reason`` is checked by the caller."""
    table = os.environ.get(ENGINEERING_TABLE_ENV, '')
    if not table:
        raise NotFoundError(_NO_AGENTS)
    person = _verified_sub(cognito, pool_id, email)
    if person is None:
        raise NotFoundError(_NO_ACCOUNT)

    def get(pk: str, sk: str) -> dict[str, Any] | None:
        item = engineering.get_item(TableName=table, Key={'pk': {'S': pk}, 'sk': {'S': sk}},
                                    ConsistentRead=True).get('Item')
        return item if isinstance(item, dict) else None

    base = tombstone_sk(person, scope.ws if scope is not None else None)
    return lift_refusal(engineering, table, get, base, by_sub=by_sub, reason=reason, now=now,
                        record=_recorder(aggregates, workspaces, scope))

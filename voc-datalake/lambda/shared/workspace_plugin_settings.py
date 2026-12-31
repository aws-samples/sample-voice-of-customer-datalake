"""A workspace's plugins: which of the deployment's plugins run for it (docs/multi-workspace.md, "Per-workspace
configuration": the deployment's plugins are the ceiling, each workspace picks a subset at run time).

The ceiling is what the deployment offers: the plugins ``cdk.context.json`` enables, rendered into the Lambda's
``ENABLED_SOURCES`` at synth time (shared/enabled_sources.py). A workspace enables one of them with a row in
voc-workspaces::

    PLUGIN#{plugin_id} / WS#{ws}    enabled_by, enabled_at

present = enabled. The plugin's scheduled ingestor reads its own ``PLUGIN#{plugin_id}`` partition to fan its tick out
over the workspaces that enabled it (the data path, phase 2), so the partition is per plugin and the sort key per
workspace. Reading a workspace's plugins is one GetItem per plugin of the ceiling (a handful).

A change is a workspace admin's (the route calls ``require_workspace_admin``) and is audited first, like a membership
change (``AUDIT#WS#{ws}``, kind ``plugin_enabled`` or ``plugin_disabled``: the plugin, the actor, ``platform_admin``),
so a row that cannot be written refuses the change; then ONE transaction writes the row (a put conditional on a new
key, or a delete conditional on an existing one) with a check that the workspace is still ``active`` and, for a member
admin, that they are still admin. Asking for what already holds changes and records nothing. A plugin outside the
ceiling is answered like an unknown one (404): the deployment does not offer it.

Since 7.14.00 a workspace's admins enable plugins (the workspaces role's PutItem on ``PLUGIN#*``,
lib/stacks/api-workspaces-lambda.ts): the row is what the plugin's scheduled ingestor fans its tick out over, into the
workspace's own raw data, processing, counters, erasure and replay (the data path, phase 2); disabling deletes it, so
the next tick no longer reaches the workspace. A run the operator routes start in a workspace (Run now, a scraper's
run) runs only a plugin the workspace enabled (``require_plugin_enabled``: 409 ``PLUGIN_NOT_ENABLED`` otherwise), and a
workspace webhook takes a delivery only for one (plugins/_shared/base_webhook.py, the bad signature's 401 otherwise).
The deployment-only plugins (``DEPLOYMENT_ONLY_PLUGINS``) are neither listed for a workspace nor enabled in one: one runs
in every active workspace that is not a paused trial while the deployment enables it (``plugin_is_enabled``, 8.00.00).

A trial workspace (7.71.00, shared/trials.py): its expiry turns its plugins off through the same change
(``set_trial_plugin``: the audit row, kind ``plugin_disabled`` with ``reason`` ``trial_paused`` and the job as the actor,
then the same transaction, whose check of ``META`` also needs the trial still at the ``rev`` the pause saved, 7.71.04)
and an extension or a conversion turns those back on (``plugin_enabled``, the platform admin's, ``reason`` the
route's). While the trial is paused, a workspace admin's enable is refused (409 ``trial_paused``,
shared/trial_state.py): the transaction's check of ``META`` then also needs ``trial.paused_at`` absent, so a pause that
lands between the read and the commit still wins.
"""
from __future__ import annotations

import secrets
from collections.abc import Sequence
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.audit_rows import put_new_audit_row
from shared.aws import CONDITION_FAILED, TRANSACTION_CONFLICT, cancellation_codes
from shared.enabled_sources import enabled_plugin_ids
from shared.exceptions import AuthorizationError, ConflictError, NotFoundError, ValidationError
from shared.plugin_capabilities import s3_trigger_plugins
from shared.plugin_identity import is_valid_plugin_identifier
from shared.request_body import reject_unknown_fields
from shared.timestamps import now_iso
from shared.trial_state import (
    TRIAL,
    TRIAL_PAUSED,
    TRIAL_PAUSED_CODE,
    is_paused,
    stored_trial,
    unchanged_check,
    unpaused_check,
)
from shared.workspace import ACTIVE, NOT_FOUND, WorkspaceContext, audit_key, audit_sort_key, ws_key
from shared.workspace_ids import MIGRATING
from shared.workspace_members import NO_LONGER_ADMIN, VIA_MIGRATION
from shared.workspace_plugins import plugin_partition

__all__ = ['offered_plugin', 'parse_plugin_change', 'plugin_is_enabled', 'require_plugin_enabled', 'set_plugin_enabled', 'set_trial_plugin',
           'workspace_plugins']

PLUGIN_ENABLED: Final = 'plugin_enabled'
PLUGIN_DISABLED: Final = 'plugin_disabled'
#: A run in a workspace of a plugin the workspace has not enabled (``require_plugin_enabled``).
PLUGIN_NOT_ENABLED: Final = 'Enable this plugin for the workspace first'
#: The plugins of the ceiling a workspace is neither shown nor allowed to enable, as they have no scheduled or Run now
#: run there: the S3 import (it runs on an upload, not a schedule: a workspace's runs come from its uploads under
#: ``ws/{ws}/`` of the import bucket and its reprocesses, through the S3 import API, lambda/api/s3_import_handler.py).
DEPLOYMENT_ONLY_PLUGINS: Final = frozenset(s3_trigger_plugins())
#: One answer for a plugin outside the ceiling and an id that is not a plugin's.
PLUGIN_NOT_FOUND: Final = 'Plugin not found'
CHANGED_MEANWHILE: Final = "The workspace's plugins changed meanwhile: reload them and try again"


def plugin_key(plugin_id: str, ws: str) -> dict[str, str]:
    """``PLUGIN#{plugin_id}`` / ``WS#{ws}``: the row that says the workspace enabled the plugin (its partition is
    the one the ingestors' fan-out reads, shared/workspace_plugins.py ``plugin_partition``)."""
    return {'pk': plugin_partition(plugin_id), 'sk': ws_key(ws)}


def workspace_ceiling(ceiling: Sequence[str]) -> list[str]:
    """The plugins of the deployment's ceiling a workspace can run, in its order: all but the deployment-only ones
    (``DEPLOYMENT_ONLY_PLUGINS``)."""
    return [plugin_id for plugin_id in ceiling if plugin_id not in DEPLOYMENT_ONLY_PLUGINS]


def offered_plugin(plugin_id: object, ceiling: Sequence[str]) -> str:
    """``plugin_id`` when the deployment offers it to workspaces; the one 404 otherwise (a deployment-only plugin
    included: it is not a workspace's to enable)."""
    if (not isinstance(plugin_id, str) or plugin_id not in workspace_ceiling(ceiling)
            or not is_valid_plugin_identifier(plugin_id)):
        raise NotFoundError(PLUGIN_NOT_FOUND)
    return plugin_id


def parse_plugin_change(body: dict[str, Any]) -> bool:
    """``{enabled: true|false}`` -> the asked state; 400 for anything else."""
    reject_unknown_fields(body, {'enabled'})
    enabled = body.get('enabled')
    if not isinstance(enabled, bool):
        raise ValidationError('enabled must be true or false')
    return enabled


#: What a deployment-only plugin's check reads of a workspace's ``META``: the keys, its status and its trial (LOCKSTEP
#: with lib/utils/workspace-resolution-grants.ts ``WORKSPACE_PAUSE_ATTRIBUTES``).
PAUSE_READ_ATTRIBUTES: Final = ('pk', 'sk', 'status', TRIAL)


def _workspace_unpaused(table: Any, ws: str) -> bool:
    """Whether workspace ``ws`` is ``active`` and not a paused trial (one strongly consistent GetItem of
    ``PAUSE_READ_ATTRIBUTES``)."""
    names = {f'#a{index}': name for index, name in enumerate(PAUSE_READ_ATTRIBUTES)}
    meta = table.get_item(Key={'pk': ws_key(ws), 'sk': 'META'}, ConsistentRead=True,
                          ProjectionExpression=', '.join(names), ExpressionAttributeNames=names).get('Item')
    return isinstance(meta, dict) and meta.get('status') == ACTIVE and not is_paused(meta.get(TRIAL))


def plugin_is_enabled(table: Any, ws: str, plugin_id: str) -> bool:
    """Whether ``plugin_id`` is on in workspace ``ws`` now. A deployment-only plugin (``DEPLOYMENT_ONLY_PLUGINS``, which
    no workspace enables, so no ``PLUGIN#`` row says so) is on when the deployment enables it (``ENABLED_SOURCES``,
    shared/enabled_sources.py) and the workspace is active and not a paused trial (``_workspace_unpaused``); any other
    plugin when its ``PLUGIN#{plugin_id}`` / ``WS#{ws}`` row exists (one strongly consistent GetItem of ``pk`` alone, as
    the attribute-limited grants of the roles that call it require). DynamoDB errors propagate."""
    if plugin_id in DEPLOYMENT_ONLY_PLUGINS:
        return plugin_id in enabled_plugin_ids() and _workspace_unpaused(table, ws)
    found = table.get_item(Key=plugin_key(plugin_id, ws), ConsistentRead=True, ProjectionExpression='pk')
    return 'Item' in found


def require_plugin_enabled(table: Any, ws: str, plugin_id: str) -> None:
    """409 ``PLUGIN_NOT_ENABLED`` unless workspace ``ws`` enabled ``plugin_id`` (``plugin_is_enabled``). A run in a
    workspace (Run now, a scraper's run) and a workspace webhook's delivery take in only a plugin its admins turned on
    there, the rows the scheduled tick fans out over too. DynamoDB errors propagate."""
    if not plugin_is_enabled(table, ws, plugin_id):
        raise ConflictError(PLUGIN_NOT_ENABLED)


def _stored(table: Any, plugin_id: str, ws: str) -> dict | None:
    return table.get_item(Key=plugin_key(plugin_id, ws), ConsistentRead=True).get('Item')


def workspace_plugins(table: Any, ws: str, ceiling: Sequence[str]) -> list[dict[str, Any]]:
    """Every plugin the deployment offers to workspaces (``workspace_ceiling``), in its order, with whether the
    workspace enabled it (and when, by whom)."""
    plugins = []
    for plugin_id in workspace_ceiling(ceiling):
        row = _stored(table, plugin_id, ws)
        entry: dict[str, Any] = {'id': plugin_id, 'enabled': row is not None}
        if row is not None:
            entry.update({key: row[key] for key in ('enabled_at', 'enabled_by') if isinstance(row.get(key), str)})
        plugins.append(entry)
    return plugins


def _active_check(table_name: str, ws: str, *, unpaused: bool) -> dict[str, Any]:
    """The workspace is still active (and, with ``unpaused``, no paused trial: shared/trial_state.py
    ``unpaused_check``)."""
    if unpaused:
        return unpaused_check(table_name, ws)
    return {'ConditionCheck': {
        'TableName': table_name, 'Key': {'pk': ws_key(ws), 'sk': 'META'},
        'ConditionExpression': '#status = :active', 'ExpressionAttributeNames': {'#status': 'status'},
        'ExpressionAttributeValues': {':active': ACTIVE}}}


def _checks(table_name: str, context: WorkspaceContext, actor: str, *, enabling: bool) -> list[dict[str, Any]]:
    """The workspace is still active (an enable: and no paused trial); a member admin is still admin (a platform admin
    acts by the group)."""
    checks: list[dict[str, Any]] = [_active_check(table_name, context.ws, unpaused=enabling)]
    if not context.platform_admin:
        checks.append({'ConditionCheck': {
            'TableName': table_name, 'Key': {'pk': ws_key(context.ws), 'sk': f'MEMBER#{actor}'},
            'ConditionExpression': '#role = :admin', 'ExpressionAttributeNames': {'#role': 'role'},
            'ExpressionAttributeValues': {':admin': 'admin'}}})
    return checks


def _commit(table: Any, ws: str, plugin_id: str, enabled: bool, audit: dict[str, Any],
            checks: list[dict[str, Any]]) -> str:
    """The audit row first (``audit``: the actor and what else it records), then ONE transaction of the row's put or
    delete and ``checks``; the change's time. A cancelled transaction's error propagates (the callers read its codes)."""
    at = now_iso()
    actor = audit['actor']
    put_new_audit_row(table, {'pk': audit_key(ws), 'sk': audit_sort_key(at),
                              'kind': PLUGIN_ENABLED if enabled else PLUGIN_DISABLED, 'plugin': plugin_id,
                              'at': at, **audit})
    key = plugin_key(plugin_id, ws)
    change = ({'Put': {'TableName': table.name, 'Item': {**key, 'enabled_by': actor, 'enabled_at': at},
                       'ConditionExpression': 'attribute_not_exists(pk)'}}
              if enabled else
              {'Delete': {'TableName': table.name, 'Key': key, 'ConditionExpression': 'attribute_exists(pk)'}})
    # A token per request: botocore's retry of a transaction whose answer was lost succeeds (idempotent 10 min).
    table.meta.client.transact_write_items(TransactItems=[change, *checks], ClientRequestToken=secrets.token_hex(16))
    return at


def set_plugin_enabled(table: Any, context: WorkspaceContext, plugin_id: str, enabled: bool,
                       actor: str) -> dict[str, Any]:
    """Enable or disable ``plugin_id`` (already checked against the ceiling) for the workspace; the plugin's entry.

    The audit row first, then one transaction (the row's put or delete and the checks). 409 when the row changed
    meanwhile, or (an enable) while the workspace is a paused trial; 403 when the acting member admin stopped being
    admin; the one workspace 404 when it stopped being active."""
    ws = context.ws
    stored = _stored(table, plugin_id, ws)
    if (stored is not None) == enabled:
        # Nothing to change: the entry as GET shows it.
        return {'id': plugin_id, 'enabled': enabled,
                **{key: stored[key] for key in ('enabled_at', 'enabled_by') if stored and isinstance(stored.get(key), str)}}
    if enabled and is_paused(stored_trial(table, ws)):
        # Refused before its audit row: nothing is about to change.
        raise ConflictError(TRIAL_PAUSED, code=TRIAL_PAUSED_CODE)
    try:
        at = _commit(table, ws, plugin_id, enabled, {'actor': actor, 'platform_admin': context.platform_admin},
                     _checks(table.name, context, actor, enabling=enabled))
    except ClientError as exc:
        codes = cancellation_codes(exc)
        if codes[2:3] == [CONDITION_FAILED]:
            raise AuthorizationError(NO_LONGER_ADMIN) from exc
        if codes[1:2] == [CONDITION_FAILED]:
            if enabled and is_paused(stored_trial(table, ws)):
                raise ConflictError(TRIAL_PAUSED, code=TRIAL_PAUSED_CODE) from exc
            raise NotFoundError(NOT_FOUND) from exc
        if codes[:1] == [CONDITION_FAILED] or TRANSACTION_CONFLICT in codes:
            raise ConflictError(CHANGED_MEANWHILE) from exc
        raise
    return {'id': plugin_id, 'enabled': enabled, **({'enabled_at': at, 'enabled_by': actor} if enabled else {})}


def set_trial_plugin(table: Any, ws: str, plugin_id: str, enabled: bool, actor: dict[str, Any], reason: str, *,
                     rev: object = None) -> bool:
    """A trial's pause (``enabled`` False) or its resume (True) of ``plugin_id`` (shared/trial_pause.py): the same change
    as a workspace admin's, recorded with ``actor`` (``{'actor': sub, …}``: the expiry job, or the platform admin who
    extended or converted) and ``reason``, and checked only for the workspace being active (no member's role: nobody
    acts as a member). True when it changed the row, False when it already held or the workspace is not active.

    ``rev`` (a pause's turn-off, 7.71.04): the transaction's check of ``META`` is shared/trial_state.py
    ``unchanged_check`` instead, the workspace active and its trial still at that ``rev``; when that check refuses,
    the cancelled transaction's error propagates (the pause stops), its audit row written first as for every change."""
    if (_stored(table, plugin_id, ws) is not None) == enabled:
        return False
    check = _active_check(table.name, ws, unpaused=False) if rev is None else unchanged_check(table.name, ws, rev)
    try:
        _commit(table, ws, plugin_id, enabled, {**actor, 'reason': reason}, [check])
    except ClientError as exc:
        codes = cancellation_codes(exc)
        if CONDITION_FAILED in codes and (rev is None or codes[-1:] != [CONDITION_FAILED]):
            # Changed meanwhile (the row: already what was asked) or, without ``rev``, no longer active: nothing for
            # the trial to do. A conflict with another transaction propagates: the caller runs again (an expiry is
            # retried).
            return False
        raise
    return True


#: ``enable_migration_plugin``'s answers: the row was written, or it was there already (a rerun).
MIGRATION_PLUGIN_ENABLED: Final = 'enabled'
MIGRATION_PLUGIN_ALREADY: Final = 'already'


def enable_migration_plugin(table: Any, ws: str, plugin_id: str, actor: str) -> str:
    """M2's plugins step (docs/multi-workspace.md, "Plugins, credentials and watermarks"): enable ``plugin_id`` (a
    plugin the deployment runs) in ``default`` while it is the migration's own ``migrating`` workspace, as an admin's
    enable is made (the ``plugin_enabled`` audit row first, then ONE transaction of the row's put on a new key), but
    checked against ``META`` reading ``migrating`` and created by ``actor`` (the migration), never ``active``, and
    acting as ``actor``. ``MIGRATION_PLUGIN_ALREADY`` for a row already there (a rerun: nothing recorded), else
    ``MIGRATION_PLUGIN_ENABLED``. NotFoundError when ``default`` is not the migration's migrating workspace;
    ValueError, before anything is read or written, for an id that is no plugin id or a deployment-only plugin (never a
    workspace's: ``DEPLOYMENT_ONLY_PLUGINS``). The audit row records ``via`` ``migration``
    (shared/workspace_members.py ``VIA_MIGRATION``, the member pass's)."""
    if plugin_id in DEPLOYMENT_ONLY_PLUGINS or not is_valid_plugin_identifier(plugin_id):
        raise ValueError('not a plugin a workspace can enable')
    if _stored(table, plugin_id, ws) is not None:
        return MIGRATION_PLUGIN_ALREADY
    check = {'ConditionCheck': {'TableName': table.name, 'Key': {'pk': ws_key(ws), 'sk': 'META'},
                                'ConditionExpression': '#status = :migrating AND created_by = :actor',
                                'ExpressionAttributeNames': {'#status': 'status'},
                                'ExpressionAttributeValues': {':migrating': MIGRATING, ':actor': actor}}}
    try:
        _commit(table, ws, plugin_id, True, {'actor': actor, 'via': VIA_MIGRATION}, [check])
    except ClientError as exc:
        codes = cancellation_codes(exc)
        if codes[1:2] == [CONDITION_FAILED]:
            raise NotFoundError(NOT_FOUND) from exc
        if codes[:1] == [CONDITION_FAILED] and _stored(table, plugin_id, ws) is not None:
            return MIGRATION_PLUGIN_ALREADY  # written meanwhile (a second run)
        raise
    return MIGRATION_PLUGIN_ENABLED

"""A workspace's plugin credentials in SSM Parameter Store (docs/multi-workspace.md, decision 19).

Each plugin of each workspace has at most one SecureString parameter (standard tier: no monthly fee, 4 KB),
encrypted with the deployment's customer-managed KMS key, named by shared/workspace_ids.py only::

    {prefix}/{ws}/credentials/{plugin}   its keys as one JSON object of strings ({"api_key": "…", "webhook_secret":
                                         "…", "app_name": "…"}): every ``<plugin>_<key>`` the shared secret holds for
                                         that plugin but its ``configs`` list (a row: shared/plugin_configs.py,
                                         whose ``read_plugin_values`` merges the two)

So no parameter grows with the number of plugins. Beside them, ``{prefix}/{ws}/credentials/_design_tools``: the
workspace's design-tool tokens (``{"figma_token": "…", "github_token": "…"}``; company context per workspace, part 2b),
the settings API's alone, read and saved by ``read_design_tools`` / ``save_design_tools``; no plugin id names it, and
``read_workspace`` leaves it out. And ``{prefix}/{ws}/credentials/_radar_exa``: the workspace's own Radar Exa key
(``{"api_key": "…"}``, docs/radar.md "Exa"), the Radar API's (``save_radar_exa_key``, ``delete_radar_exa_key``,
``radar_exa_key_stored`` without decryption) and its scan's (``read_radar_exa_key``), under the same rule. Nothing is
made when a workspace is created: a parameter exists once
something is saved in it, and one that does not exist means "nothing saved" (``ParameterNotFound`` reads as no keys).
A value over 4096 bytes (UTF-8, not characters) is refused before anything is written (``ValidationError``, a 400).

The values handed back are the plugin's bare keys, what plugins/_shared/plugin_secrets.py ``filter_plugin_secrets``
hands a plugin from the shared secret. Which workspace and which plugin is the caller's (a request's resolved
membership, a run's verified scope, a webhook's routed workspace), never a field a client sent.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.exceptions import ValidationError
from shared.logging import logger, metrics
from shared.plugin_identity import is_valid_plugin_identifier
from shared.workspace_ids import (
    credentials_parameter_name,
    credentials_path,
    design_tools_parameter_name,
    radar_exa_parameter_name,
)

__all__ = ['DESIGN_TOOLS_CREDENTIALS', 'DESIGN_TOOLS_TOKENS', 'MalformedCredentials', 'checked_credentials',
           'delete_credentials', 'delete_design_tools', 'delete_parameters',
           'delete_radar_exa_key', 'list_parameter_names', 'radar_exa_key_stored', 'read_credentials',
           'read_design_tools', 'read_object_parameter', 'read_radar_exa_key', 'read_workspace', 'save_credentials',
           'save_design_tools', 'save_object_parameter', 'save_radar_exa_key']

#: The standard tier's limit on one parameter's value, in bytes.
_MAX_BYTES: Final = 4096
#: What the size check calls the design-tool tokens (``checked_credentials``'s first argument, in its message): one
#: name for every check of them (the settings route's, ``save_design_tools``'s, the migration's).
DESIGN_TOOLS_CREDENTIALS: Final = 'design-tool'
#: The design-tool tokens a workspace (and the deployment's design integrations secret) holds, each with the flag the
#: settings route answers for it: the one list the settings route and the migration read.
DESIGN_TOOLS_TOKENS: Final[Mapping[str, str]] = MappingProxyType({'figma_token': 'figma', 'github_token': 'github'})


class MalformedCredentials(ValueError):
    """A stored credentials parameter that is not a JSON object (a hand-edited one): a misconfiguration, which a run
    counts; told apart from a ``ValueError`` of a name that cannot be built (a bad prefix or id)."""


def _not_found(error: ClientError) -> bool:
    return error.response.get('Error', {}).get('Code') == 'ParameterNotFound'


def _read_parameter(client: Any, name: str) -> str | None:
    """One SecureString's decrypted value, or None when it does not exist. Every other failure raises as boto3 raised
    it (the caller decides: a route answers 500, a run is not counted against its breaker)."""
    try:
        return client.get_parameter(Name=name, WithDecryption=True)['Parameter']['Value']
    except ClientError as error:
        if _not_found(error):
            return None
        raise


def _keys_of(raw: str | None) -> dict:
    """A credentials parameter's JSON object (``{}`` for none); ``MalformedCredentials`` for one that is not."""
    if raw is None:
        return {}
    try:
        keys = json.loads(raw)
    except ValueError as error:
        raise MalformedCredentials('a credentials parameter is not a JSON object') from error
    if not isinstance(keys, dict):
        raise MalformedCredentials('a credentials parameter is not a JSON object')
    return keys


def read_credentials(client: Any, prefix: str, ws: str, plugin: str) -> dict:
    """``plugin``'s bare keys in workspace ``ws``, ``{}`` when nothing is saved: one GetParameter of that plugin's own
    name. The name is built first, so a bad prefix or id is a plain ``ValueError`` before any call."""
    return _keys_of(_read_parameter(client, credentials_parameter_name(prefix, ws, plugin)))


def _listed_plugins(client: Any, path: str) -> list[str]:
    """The plugin ids among the names directly under ``path``: one paged GetParametersByPath WITHOUT decryption (names
    only, no key use), so a parameter that is no plugin's (``_design_tools``, ``_radar_exa``) is never decrypted here."""
    plugins: list[str] = []
    for page in client.get_paginator('get_parameters_by_path').paginate(
            Path=path, Recursive=False, WithDecryption=False):
        for parameter in page.get('Parameters', []):
            plugin = str(parameter.get('Name') or '')[len(path) + 1:]
            if is_valid_plugin_identifier(plugin):
                plugins.append(plugin)
    return plugins


def read_workspace(client: Any, prefix: str, ws: str) -> dict[str, dict]:
    """Every plugin's bare keys in workspace ``ws``, by plugin id (only plugins with something saved): the plugin names
    under that workspace's credentials path (``_listed_plugins``, never decrypted), then one decrypted GetParameter of
    each plugin's own name (the integrations status). Since 8.00.00 (G15) the operator roles are denied the
    ``credentials/_*`` names and their key use (lib/utils/workspace-secrets.ts), so the path is no longer read
    decrypted whole: that read would decrypt them too. A plugin whose parameter is not a JSON object is left out, with
    a warning naming the plugin and the error type, so one hand-edited value does not hide every other plugin's
    status; one removed between the listing and its read is left out as nothing saved."""
    path = credentials_path(prefix, ws)
    found: dict[str, dict] = {}
    for plugin in _listed_plugins(client, path):
        raw = _read_parameter(client, credentials_parameter_name(prefix, ws, plugin))
        if raw is None:
            continue
        try:
            found[plugin] = _keys_of(raw)
        except MalformedCredentials as error:
            logger.warning("A workspace's credentials parameter is not a JSON object: left out",
                           extra={'plugin_id': plugin, 'error_type': type(error).__name__})
            # The metric the webhooks count for the same fault (plugins/_shared/base_webhook.py).
            metrics.add_metric(name='WorkspaceCredentialsMalformed', unit='Count', value=1)
    return found


def read_object_parameter(client: Any, name: str) -> dict:
    """The JSON object one SecureString holds, by its full name, ``{}`` when it does not exist: a workspace's design
    tokens below, and the deployment's own (8.00.00: ``/[<prefix>-]voc/design/integrations``, which CDK hands the
    settings API; lib/utils/deployment-parameters.ts). ``MalformedCredentials`` for a value that is not a JSON object;
    every other failure raises as boto3 raised it."""
    return _keys_of(_read_parameter(client, name))


def save_object_parameter(client: Any, name: str, *, what: str, stored: Mapping[str, Any], values: Mapping[str, Any],
                          key_id: str) -> None:
    """Write ``values`` (a read-modify-write of ``stored``) to the SecureString ``name`` when they changed: under
    ``key_id``, standard tier, whole; over 4096 bytes a ``ValidationError`` naming ``what`` and nothing is written."""
    if dict(values) == dict(stored):
        return
    value = checked_credentials(what, values)
    client.put_parameter(Name=name, Value=value, Type='SecureString', KeyId=key_id, Overwrite=True, Tier='Standard')


def read_design_tools(client: Any, prefix: str, ws: str) -> dict:
    """Workspace ``ws``'s design-tool tokens (``{figma_token?, github_token?}``), ``{}`` when none is saved: one
    GetParameter of shared/workspace_ids.py ``design_tools_parameter_name``. ``MalformedCredentials`` for a value that
    is not a JSON object; every other failure raises as boto3 raised it."""
    return read_object_parameter(client, design_tools_parameter_name(prefix, ws))


def save_design_tools(client: Any, prefix: str, ws: str, *, stored: Mapping[str, Any], values: Mapping[str, Any],
                      key_id: str) -> None:
    """Write ``values`` (the tokens after a read-modify-write of ``stored``) to the workspace's design-tool tokens when
    they changed, as ``save_credentials`` writes a plugin's: a SecureString under ``key_id``, standard tier, whole;
    over 4096 bytes a ``ValidationError`` and nothing is written."""
    save_object_parameter(client, design_tools_parameter_name(prefix, ws), what=DESIGN_TOOLS_CREDENTIALS,
                          stored=stored, values=values, key_id=key_id)


#: What a workspace's Radar Exa key parameter holds: ``{"api_key": "<the key>"}`` (one JSON object, as every
#: credentials parameter).
_EXA_FIELD: Final = 'api_key'


def _exa_key_of(raw: str) -> str:
    """The key of a stored ``{"api_key": text}``; ``MalformedCredentials`` for anything else (a hand-edited value is
    never sent to Exa)."""
    try:
        key = _keys_of(raw).get(_EXA_FIELD)
    except MalformedCredentials:
        key = None
    if not isinstance(key, str) or not key:
        raise MalformedCredentials('the Radar Exa key parameter is not {"api_key": text}')
    return key


def read_radar_exa_key(client: Any, prefix: str, ws: str) -> str | None:
    """Workspace ``ws``'s own Radar Exa key, decrypted (its scan's one read), or None when none is saved: one
    GetParameter of shared/workspace_ids.py ``radar_exa_parameter_name``. ``MalformedCredentials`` for a value that is
    not ``{"api_key": text}``; every other failure raises as boto3 raised it."""
    raw = _read_parameter(client, radar_exa_parameter_name(prefix, ws))
    return None if raw is None else _exa_key_of(raw)


def radar_exa_key_stored(client: Any, prefix: str, ws: str) -> bool:
    """Whether workspace ``ws`` has saved a Radar Exa key: one GetParameter WITHOUT decryption (the settings' status;
    the key never leaves SSM in clear for it). A missing parameter is False; every other failure raises."""
    try:
        client.get_parameter(Name=radar_exa_parameter_name(prefix, ws), WithDecryption=False)
    except ClientError as error:
        if _not_found(error):
            return False
        raise
    return True


def save_radar_exa_key(client: Any, prefix: str, ws: str, key: str, *, key_id: str) -> None:
    """Store (or replace) workspace ``ws``'s Radar Exa key (already checked by shared/radar_exa_key.py
    ``validate_exa_key``): a SecureString under ``key_id`` (the deployment's customer-managed key), standard tier,
    overwritten whole. The name is built first, so a bad prefix or id is a ``ValueError`` before any call."""
    name = radar_exa_parameter_name(prefix, ws)
    client.put_parameter(Name=name, Value=json.dumps({_EXA_FIELD: key}), Type='SecureString', KeyId=key_id,
                         Overwrite=True, Tier='Standard')


def _delete_parameter(client: Any, name: str) -> None:
    """Delete one parameter; one that is not there is already deleted. Every other failure raises as boto3 raised it."""
    try:
        client.delete_parameter(Name=name)
    except ClientError as error:
        if not _not_found(error):
            raise


def delete_credentials(client: Any, prefix: str, ws: str, plugin: str) -> None:
    """Delete ``plugin``'s credentials parameter in workspace ``ws`` (M3's delta mirroring a plugin whose settings the
    deployment cleared, the 2026-12-10 "mirror" decision): that one name only, built first (a bad prefix, id or plugin id
    is a ``ValueError`` before any call)."""
    _delete_parameter(client, credentials_parameter_name(prefix, ws, plugin))


def delete_design_tools(client: Any, prefix: str, ws: str) -> None:
    """Delete workspace ``ws``'s design-tool tokens (M3's delta mirroring tokens the deployment cleared): that one name
    only, built first."""
    _delete_parameter(client, design_tools_parameter_name(prefix, ws))


def delete_radar_exa_key(client: Any, prefix: str, ws: str) -> None:
    """Remove workspace ``ws``'s Radar Exa key; one that is not there is already removed. Every other failure raises
    as boto3 raised it."""
    _delete_parameter(client, radar_exa_parameter_name(prefix, ws))


def save_credentials(client: Any, prefix: str, ws: str, plugin: str, *, stored: Mapping[str, Any],
                     values: Mapping[str, Any], key_id: str) -> None:
    """Write ``values`` (``plugin``'s bare keys, the result of a read-modify-write of ``stored``) to the plugin's
    parameter in ``ws`` when they changed: a SecureString under ``key_id`` (the customer-managed key), standard tier,
    overwritten whole. Over 4096 bytes is a ``ValidationError`` and nothing is written."""
    if dict(values) == dict(stored):
        return
    name = credentials_parameter_name(prefix, ws, plugin)
    value = checked_credentials(plugin, values)
    client.put_parameter(Name=name, Value=value, Type='SecureString', KeyId=key_id, Overwrite=True, Tier='Standard')


#: SSM's ceilings: GetParametersByPath answers at most 10 a page, DeleteParameters takes at most 10 names a call.
PARAMETERS_PAGE: Final = 10


def list_parameter_names(client: Any, prefix: str, ws: str) -> list[str]:
    """The names of the first page (at most ``PARAMETERS_PAGE``) of the workspace's credentials parameters, never
    their values: one GetParametersByPath of ``{prefix}/{ws}/credentials`` with ``WithDecryption=False`` (the hard
    delete, lambda/jobs/workspace_delete/, holds no decrypt). Every name answered is checked to be directly under that
    path (``ValueError`` otherwise, before any delete). No cursor: what was listed is deleted, so the next call lists
    what is left."""
    path = credentials_path(prefix, ws)
    response = client.get_parameters_by_path(Path=path, Recursive=False, WithDecryption=False,
                                             MaxResults=PARAMETERS_PAGE)
    names = [str(parameter.get('Name') or '') for parameter in response.get('Parameters') or []]
    _refuse_outside(path, names)
    return names


def _refuse_outside(path: str, names: list[str]) -> None:
    """ValueError unless every name is one parameter directly under ``path`` (``{path}/{plugin}``)."""
    if any(not name.startswith(f'{path}/') or not name[len(path) + 1:] or '/' in name[len(path) + 1:]
           for name in names):
        raise ValueError("a parameter outside the workspace's credentials")


def delete_parameters(client: Any, prefix: str, ws: str, names: list[str]) -> int:
    """Delete 1 to ``PARAMETERS_PAGE`` of the workspace's credentials parameters (each a name ``list_parameter_names``
    answered: directly under the workspace's credentials path, ``ValueError`` otherwise, before the call); how many
    SSM deleted. A name already gone (``InvalidParameters``) is done."""
    path = credentials_path(prefix, ws)
    if not 1 <= len(names) <= PARAMETERS_PAGE:
        raise ValueError(f'a parameter delete takes 1 to {PARAMETERS_PAGE} names, not {len(names)}')
    _refuse_outside(path, names)
    response = client.delete_parameters(Names=list(names))
    return len(response.get('DeletedParameters') or [])


def checked_credentials(plugin: str, values: Mapping[str, Any]) -> str:
    """``values`` as the parameter's JSON text when it fits in 4096 bytes (UTF-8), else a ``ValidationError`` (400):
    the check a caller makes before writing anything else of the same save."""
    value = json.dumps(dict(values), ensure_ascii=False)
    size = len(value.encode('utf-8'))
    if size > _MAX_BYTES:
        raise ValidationError(
            f"The {plugin} credentials of this workspace would take {size} bytes, over the {_MAX_BYTES}-byte limit "
            "of one stored value. Shorten or remove some values and retry.")
    return value

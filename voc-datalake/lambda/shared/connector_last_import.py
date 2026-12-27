"""When each connector and web scraper last finished a run, scheduled or by hand (7.253.00 working; the owner's "make
sure the agent can read and see what's running").

A scheduled import writes no ``SOURCE_RUN#`` row (plugins/_shared/base_ingestor.py: only a run with an execution id
does), so its time lives only in the ingestor's ``_last_run`` watermark in voc-watermarks, one row per connector,
written when a run finishes reading that source, whatever it found:

- app reviews (iOS, Android): ``{plugin}#{app_name}_last_run`` (plugins/_shared/app_reviews_utils.py, at the end of a
  collection, none after a failed one; the config's ``app_name`` stripped, plugins/_shared/app_reviews_config.py);
- a review page: ``web_reviews#target_{id}_last_run``, or ``target_{16 hex of the stripped URL's sha256}`` for a config
  with no id (plugins/web_reviews/ingestor/web_items.py ``watermark_prefix``; also after a blocked or empty read);
- a web scraper: ``webscraper#scraper_{id}_last_run`` (plugins/webscraper/ingestor/handler.py, after its pages, even
  when every page failed).

In a workspace each is ``WS#{ws}#{plugin}#{key}`` (shared/ws_repo.py ``watermark_key``). ``last_imports`` reads only the
keys it builds, through the workspace layer (shared/ingest_tables.py ``ingest_table``: a workspace's view refuses a key
outside it), in BatchGetItems of up to 100 keys with the layer's backoff (shared/batch_get.py), each projected to its key
and value; a key with no row answers None, and keys left unprocessed raise ``UnprocessedKeysError`` (never a None).

Every key ends in ``_last_run``: the scrapers role's grant is held to those (lib/stacks/api-data-lambdas.ts).
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping
from typing import Any, Final

from shared.plugin_capabilities import connector_of, scraper_configs_plugin
from shared.ws_repo import WATERMARK_PARTITION, WorkspaceScope, WorkspaceTable, watermark_key

__all__ = ['WATERMARK_PARTITION_KEY', 'last_imports', 'last_run_key']

#: Every key this module reads ends so (the grant's LeadingKeys patterns, lib/stacks/api-data-lambdas.ts).
LAST_RUN_SUFFIX: Final = '_last_run'
#: The watermarks table's partition key.
WATERMARK_PARTITION_KEY: Final = WATERMARK_PARTITION


def _ident(config: Mapping[str, Any], field: str) -> str:
    """A config's id or name as its ingestor reads it: text or a whole number, stripped ('' for anything else)."""
    value = config.get(field)
    if isinstance(value, bool) or not isinstance(value, str | int):
        return ''
    return str(value).strip()


def last_run_key(source: str, config: object) -> str | None:
    """The ``_last_run`` watermark key of a connector or scraper config (without the plugin), or None when the
    ingestor would name none (not a config object, an app with no name, a page with neither id nor URL, a scraper
    with no id)."""
    if not isinstance(config, Mapping):
        return None
    # (each plugin by what its manifest declares, shared/plugin_capabilities.py: never by its id, TENETS.md tenet 5)
    connectors = connector_of(source)
    if connectors is not None and connectors.kind != 'review_page':
        name = _ident(config, 'app_name')
        return f'{name}{LAST_RUN_SUFFIX}' if name else None
    if connectors is not None:
        key = _ident(config, 'id')
        url = _ident(config, 'url')
        if not key and not url:
            return None
        return f'target_{key or hashlib.sha256(url.encode()).hexdigest()[:16]}{LAST_RUN_SUFFIX}'
    if source == scraper_configs_plugin():
        # The webscraper ingestor uses the stored id as it is (its save route allows only an opaque id).
        key = config.get('id')
        return f'scraper_{key}{LAST_RUN_SUFFIX}' if isinstance(key, str) and key else None
    return None


_READ: Final = {'ConsistentRead': False, 'ProjectionExpression': '#s, #v',
                'ExpressionAttributeNames': {'#s': WATERMARK_PARTITION_KEY, '#v': 'value'}}


def _workspace_rows(view: WorkspaceTable, keys: list[dict[str, str]]) -> list[dict]:
    """A workspace's rows, through its view of the table (every key checked to be in it)."""
    return view.batch_get_item(keys, **_READ)


def _rows(table: Any, keys: list[dict[str, str]]) -> list[dict]:
    if isinstance(table, WorkspaceTable):
        return _workspace_rows(table, keys)
    # The deployment-wide path (shared/ingest_tables.py DeploymentTable), kept for a deployment not on workspaces yet,
    # raw as every deployment-wide data-path read (shared/test/test_ws_raw_access.py ALLOWED).
    return table.batch_get_item(keys, **_READ)


def _table_key(scope: WorkspaceScope | None, plugin: str, key: str) -> str:
    return f'{plugin}#{key}' if scope is None else watermark_key(scope, plugin, key)


def last_imports(table: Any, wanted: Iterable[tuple[str, str]]) -> dict[tuple[str, str], str | None]:
    """Each ``(plugin, key)``'s ``_last_run`` watermark (an ISO time) in ``table``'s scope (``ingest_table(scope, …,
    key='source')``), None for one with no row. ``key`` is ``last_run_key``'s; a key not ending ``_last_run`` is
    refused (ValueError); keys left unprocessed raise the layer's ``UnprocessedKeysError``."""
    pairs = list(dict.fromkeys(wanted))
    for _, key in pairs:
        if not key.endswith(LAST_RUN_SUFFIX):
            raise ValueError(f'not a last-run watermark key: {key!r}')
    table_keys = {pair: _table_key(table.scope, *pair) for pair in pairs}
    ordered = list(dict.fromkeys(table_keys.values()))
    rows = _rows(table, [{WATERMARK_PARTITION_KEY: key} for key in ordered]) if ordered else []
    found = {row[WATERMARK_PARTITION_KEY]: row['value'] for row in rows
             if isinstance(row.get(WATERMARK_PARTITION_KEY), str) and isinstance(row.get('value'), str)}
    return {pair: found.get(table_key) for pair, table_key in table_keys.items()}

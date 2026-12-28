"""A workspace's own brand name, for the feedback it ingests (8.00.00, G22; docs/data-lake-structure.md, "The feedback
key").

Before 8.00.00 every producer stamped the deployment's CDK ``brandName`` on a message, a workspace's included, and the
processor keyed the item by it. Since then the key names the source alone (shared/feedback_partitions.py), and a
workspace's message and item carry the workspace's own brand (Workspace settings → Brand, ``WS#{ws}#SETTINGS#brand`` /
``config`` in voc-aggregates, ``brand_name``), or none when it set none: the producers' ``brand_name`` and
``brand_handles_matched`` (plugins/_shared/base_ingestor.py, base_webhook.py) and the stored item's ``brand_name``
(lambda/processor/handler.py). A deployment-wide message keeps the deployment's brand, as before.

Read once per container and workspace every ``TTL_SECONDS`` (a saved brand reaches new items within that).
"""
from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.logging import logger
from shared.tables import get_aggregates_table
from shared.workspace_config import get_scoped_item
from shared.workspace_settings import settings_key
from shared.ws_repo import WorkspaceScope

__all__ = ['TTL_SECONDS', 'reset_cache', 'workspace_brand_name']

#: How long a warm container keeps a workspace's brand name.
TTL_SECONDS: Final = 300
#: The settings kind a workspace's brand is saved under (lambda/api/settings_handler.py's BRAND_KIND).
_BRAND_KIND: Final = 'brand'

_cache: dict[str, tuple[float, str]] = {}


def reset_cache() -> None:
    """Forget the brands read (tests; a container never needs it)."""
    _cache.clear()


def _read(table: Any, scope: WorkspaceScope) -> str:
    item = get_scoped_item(table, settings_key(scope.ws, _BRAND_KIND), scope,
                           ProjectionExpression='#b', ExpressionAttributeNames={'#b': 'brand_name'})
    name = item.get('brand_name')
    return name.strip() if isinstance(name, str) else ''


def workspace_brand_name(scope: WorkspaceScope, *, table: Any = None,
                         clock: Callable[[], float] = time.monotonic) -> str:
    """The workspace's own brand name, '' when it set none (or voc-aggregates is not configured). A failed read is
    '' and logged, never cached: the brand is a label, never a key, so no write waits on it."""
    now = clock()
    cached = _cache.get(scope.ws)
    if cached is not None and now < cached[0]:
        return cached[1]
    aggregates = table if table is not None else get_aggregates_table()
    if aggregates is None:
        return ''
    try:
        name = _read(aggregates, scope)
    except (ClientError, BotoCoreError) as error:
        logger.warning("[BRAND] could not read the workspace's brand; the label is left out",
                       extra={'error': type(error).__name__, 'workspace_id': scope.ws})
        return ''
    _cache[scope.ws] = (now + TTL_SECONDS, name)
    return name

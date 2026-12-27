"""What the platform does for each bundled plugin, as its manifest declares it (TENETS.md tenet 5, 8.00.00).

Platform code never names a plugin id: it asks this module which plugin has a capability. The table is
``plugin_capabilities.json`` beside this file, which the manifest generator (scripts/generate-manifests.ts,
lib/plugin-capabilities.ts) writes from ``plugins/*/manifest.json`` and every Lambda bundle carries with
``lambda/shared``; lib/plugin-capabilities.test.ts holds it equal to the manifests. It lists every bundled plugin,
deployed or not: whether one is deployed is ``ENABLED_SOURCES``' (shared/enabled_sources.py), never this table's.

A table that cannot be read is a deploy fault: ``PluginCapabilitiesUnreadable`` is raised, never an empty table read
as "no plugin does anything".
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Final, Literal

__all__ = [
    'Connectors',
    'PluginCapabilitiesUnreadable',
    'connector_of',
    'connector_plugins',
    'github_app_sign_in_plugin',
    'issue_analytics_plugin',
    's3_trigger_plugins',
    'scraper_configs_plugin',
]

_TABLE_FILE: Final = Path(__file__).with_name('plugin_capabilities.json')
ConnectorKind = Literal['app_store', 'google_play', 'review_page']
#: Each kind the table may name, as its literal type.
_KINDS: Final[dict[str, ConnectorKind]] = {'app_store': 'app_store', 'google_play': 'google_play',
                                            'review_page': 'review_page'}
_FLAGS: Final = ('ingestor', 'scheduled', 's3Trigger', 'updatesItems', 'issueAnalytics', 'scraperConfigs',
                 'githubAppSignIn', 'browser', 'webSearch')


class PluginCapabilitiesUnreadable(RuntimeError):
    """The bundled capability table is missing or not the generator's shape (a deploy fault)."""


@dataclass(frozen=True)
class Connectors:
    """A multi-instance plugin's connectors: the config field naming one, what one reads, and the suffix an app's
    reviews are stored under (``<app_name><suffix>``; None for a review page, whose source id the route mints)."""

    identity_field: str
    kind: ConnectorKind
    source_suffix: str | None


@dataclass(frozen=True)
class _Plugin:
    flags: frozenset[str]
    connectors: Connectors | None


def _connectors(value: object, plugin: str) -> Connectors | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise PluginCapabilitiesUnreadable(f'{plugin}: connectors is not an object')
    field, raw_kind, suffix = value.get('identityField'), value.get('kind'), value.get('sourceSuffix')
    kind = _KINDS.get(raw_kind) if isinstance(raw_kind, str) else None
    if not isinstance(field, str) or not field or kind is None or not (suffix is None or isinstance(suffix, str)):
        raise PluginCapabilitiesUnreadable(f'{plugin}: connectors is malformed')
    return Connectors(field, kind, suffix)


@cache
def _table() -> dict[str, _Plugin]:
    try:
        raw = json.loads(_TABLE_FILE.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise PluginCapabilitiesUnreadable(f'{_TABLE_FILE.name} cannot be read: {type(error).__name__}') from error
    plugins = raw.get('plugins') if isinstance(raw, dict) else None
    if not isinstance(plugins, dict):
        raise PluginCapabilitiesUnreadable(f'{_TABLE_FILE.name} names no plugins')
    table: dict[str, _Plugin] = {}
    for plugin, entry in plugins.items():
        if not isinstance(plugin, str) or not isinstance(entry, dict):
            raise PluginCapabilitiesUnreadable(f'{_TABLE_FILE.name}: a malformed plugin entry')
        table[plugin] = _Plugin(frozenset(flag for flag in _FLAGS if entry.get(flag) is True),
                                _connectors(entry.get('connectors'), plugin))
    return table


def _with(flag: str) -> tuple[str, ...]:
    """The plugins declaring ``flag``, in id order."""
    return tuple(sorted(plugin for plugin, entry in _table().items() if flag in entry.flags))


def _the_one(flag: str) -> str | None:
    """The plugin declaring ``flag`` (at most one does: the synth refuses a second where that matters), or None."""
    declaring = _with(flag)
    return declaring[0] if declaring else None


def issue_analytics_plugin() -> str | None:
    """The plugin whose records are issues with releases and labels (``capabilities.issueAnalytics``): the source
    ``GET /metrics/github``, the release watch and the engineering agents' issue triggers read. None without one."""
    return _the_one('issueAnalytics')


def github_app_sign_in_plugin() -> str | None:
    """The plugin whose ingestor signs in with a GitHub App (``infrastructure.ingestor.githubAppSignIn``): the
    engineering agents' issues source, whose settings they write. None without one."""
    return _the_one('githubAppSignIn')


def scraper_configs_plugin() -> str | None:
    """The plugin whose settings are a list of scrapers (``capabilities.scraperConfigs``): ``/scrapers`` writes its
    ``configs``, and its reviews carry each scraper's own name. None without one."""
    return _the_one('scraperConfigs')


def s3_trigger_plugins() -> tuple[str, ...]:
    """The plugins the S3 import bucket's object-created events run (``infrastructure.s3Trigger``): their runs start
    from an upload or a reprocess, never from Run now in a workspace."""
    return _with('s3Trigger')


def connector_plugins() -> tuple[str, ...]:
    """The multi-instance plugins (``capabilities.connectors``), in the order the lists show them: App Store apps,
    Google Play apps, review pages, each kind in id order."""
    order = list(_KINDS)
    with_connectors = [(order.index(entry.connectors.kind), plugin) for plugin, entry in _table().items()
                       if entry.connectors is not None]
    return tuple(plugin for _, plugin in sorted(with_connectors))


def connector_of(plugin: str) -> Connectors | None:
    """``plugin``'s connectors, or None for a plugin that has none (or no such plugin)."""
    entry = _table().get(plugin)
    return None if entry is None else entry.connectors

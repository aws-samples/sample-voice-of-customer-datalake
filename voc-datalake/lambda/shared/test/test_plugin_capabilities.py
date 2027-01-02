"""The platform finds each plugin by what its manifest declares (TENETS.md tenet 5, 8.00.00).

``shared/plugin_capabilities.py`` reads the generated ``plugin_capabilities.json`` (lib/plugin-capabilities.test.ts
holds it equal to the manifests). Here: each capability names the plugins whose manifests declare it, read from the
manifests themselves, and a table that cannot be read is a deploy fault, never "no plugin does anything".
"""
from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from shared import plugin_capabilities as capabilities

PLUGINS = Path(__file__).resolve().parents[3] / 'plugins'
MANIFESTS = {path.parent.name: json.loads(path.read_text(encoding='utf-8'))
             for path in PLUGINS.glob('*/manifest.json') if not path.parent.name.startswith('_')}


def declaring(test: Callable[[dict], bool]) -> list[str]:
    """The bundled plugins whose manifest passes ``test``, in id order."""
    return sorted(plugin for plugin, manifest in MANIFESTS.items() if test(manifest))


def ingestor(manifest: dict) -> dict:
    return manifest['infrastructure'].get('ingestor') or {}


def test_each_one_plugin_capability_is_the_manifests():
    assert [capabilities.issue_analytics_plugin()] == declaring(
        lambda m: (m.get('capabilities') or {}).get('issueAnalytics') is True)
    assert [capabilities.github_app_sign_in_plugin()] == declaring(lambda m: ingestor(m).get('githubAppSignIn') is True)
    assert [capabilities.scraper_configs_plugin()] == declaring(
        lambda m: (m.get('capabilities') or {}).get('scraperConfigs') is True)
    assert list(capabilities.s3_trigger_plugins()) == declaring(
        lambda m: (m['infrastructure'].get('s3Trigger') or {}).get('enabled') is True)


def test_the_connectors_are_the_manifests_in_the_lists_order():
    with_connectors = declaring(lambda m: 'connectors' in (m.get('capabilities') or {}))
    assert sorted(capabilities.connector_plugins()) == with_connectors
    kinds = [connectors.kind for plugin in capabilities.connector_plugins()
             if (connectors := capabilities.connector_of(plugin)) is not None]
    assert kinds == sorted(kinds, key=['app_store', 'google_play', 'review_page'].index)
    for plugin in with_connectors:
        declared = MANIFESTS[plugin]['capabilities']['connectors']
        assert capabilities.connector_of(plugin) == capabilities.Connectors(
            declared['identityField'], declared['kind'], declared.get('sourceSuffix'))


def test_a_plugin_without_connectors_has_none():
    assert capabilities.connector_of('no_such_plugin') is None


@pytest.mark.parametrize('content', ['', 'not json', '[]', '{"plugins": []}', '{"plugins": {"a": {"connectors": 3}}}',
                                     '{"plugins": {"a": {"connectors": {"identityField": "x", "kind": "forum"}}}}'])
def test_a_table_that_cannot_be_read_is_a_deploy_fault(tmp_path, monkeypatch, content):
    table = tmp_path / 'plugin_capabilities.json'
    table.write_text(content, encoding='utf-8')
    monkeypatch.setattr(capabilities, '_TABLE_FILE', table)
    capabilities._table.cache_clear()
    try:
        with pytest.raises(capabilities.PluginCapabilitiesUnreadable):
            capabilities.connector_plugins()
    finally:
        capabilities._table.cache_clear()

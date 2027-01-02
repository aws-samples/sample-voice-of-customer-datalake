"""A deployment-only plugin in a workspace (8.00.00; shared/workspace_plugin_settings.py ``plugin_is_enabled``).

No workspace enables the S3 import (``DEPLOYMENT_ONLY_PLUGINS``), so no ``PLUGIN#`` row says it is on: it is on while
the deployment enables it (``ENABLED_SOURCES``) and the workspace is active and not a paused trial. The read's
projection is the grant's attribute list (lib/utils/plugin-pause-grants.ts ``WORKSPACE_PAUSE_ATTRIBUTES``).
"""
import re
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from shared.exceptions import ConflictError
from shared.workspace_plugin_settings import (
    DEPLOYMENT_ONLY_PLUGINS,
    PAUSE_READ_ATTRIBUTES,
    PLUGIN_NOT_ENABLED,
    plugin_is_enabled,
    require_plugin_enabled,
)

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
S3_IMPORT = 's3_import'


def test_the_s3_import_is_deployment_only():
    assert S3_IMPORT in DEPLOYMENT_ONLY_PLUGINS


def test_the_projection_is_the_grants_attribute_list():
    source = (Path(__file__).resolve().parents[3] / 'lib/utils/plugin-pause-grants.ts').read_text('utf-8')
    match = re.search(r"WORKSPACE_PAUSE_ATTRIBUTES = \[([^\]]*)\]", source)
    assert match is not None
    assert tuple(re.findall(r"'([a-z_]+)'", match.group(1))) == PAUSE_READ_ATTRIBUTES


@pytest.fixture
def table(monkeypatch):
    monkeypatch.setenv('ENABLED_SOURCES', '["webscraper", "s3_import"]')
    return MagicMock()


def _meta(table: MagicMock, **meta) -> None:
    table.get_item.return_value = {'Item': {'pk': f'WS#{WS}', 'sk': 'META', **meta}}


def test_an_active_workspace_without_a_row_has_it_on(table):
    _meta(table, status='active')
    assert plugin_is_enabled(table, WS, S3_IMPORT) is True
    require_plugin_enabled(table, WS, S3_IMPORT)


def test_a_paused_trial_refuses_it(table):
    _meta(table, status='active', trial={'days': 30, 'paused_at': '2026-12-01T00:00:00+00:00'})
    with pytest.raises(ConflictError, match=PLUGIN_NOT_ENABLED):
        require_plugin_enabled(table, WS, S3_IMPORT)


def test_a_deployment_that_does_not_enable_it_refuses_it_unread(table, monkeypatch):
    monkeypatch.setenv('ENABLED_SOURCES', '["webscraper"]')
    _meta(table, status='active')
    with pytest.raises(ConflictError, match=PLUGIN_NOT_ENABLED):
        require_plugin_enabled(table, WS, S3_IMPORT)
    table.get_item.assert_not_called()

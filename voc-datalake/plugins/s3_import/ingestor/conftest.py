"""The S3 import ingestor's suites: every workspace a run names has the plugin on (``handler._plugin_paused``, a
voc-workspaces read these suites do not configure), unless a test says otherwise
(``test_s3_import_plugin_paused.py``)."""
import pytest


@pytest.fixture(autouse=True)
def every_workspace_has_the_plugin_on(monkeypatch):
    from s3_import.ingestor import handler

    monkeypatch.setattr(handler, 'plugin_enabled_in', lambda _scope, _plugin_id: True)

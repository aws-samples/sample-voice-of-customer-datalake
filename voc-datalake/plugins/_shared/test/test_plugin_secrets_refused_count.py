"""(8.00.00) A run that could not read or use its plugin's credentials is counted (``PluginSecretsRefused``), so
alerting's ``plugin-secrets-refused`` alarm (shared/ops_alerts.py) pages for a scheduled run, which leaves no run row.

Until 8.00.00 the only signals were the log line and the ``plugin.failed`` audit event (docs/plugin-architecture.md).
A workspace's nothing-saved (``WorkspaceCredentialsNotSet``) is a person's to fix where they ran it, never counted.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from _shared import base_ingestor
from shared import ops_alerts
from shared.exceptions import ConfigurationError, SecretUnreadableError, WorkspaceCredentialsNotSet


class _Ingestor(base_ingestor.BaseIngestor):
    def fetch_new_items(self):
        yield from []


def _bare_ingestor() -> _Ingestor:
    """An ingestor whose construction stopped at its secret: only what the failure report reads is set."""
    ingestor = object.__new__(_Ingestor)
    # (the instance's own attributes, as __init__ would set them before the secret's read; the run row's write a double)
    vars(ingestor).update(source_platform='webscraper', scope=None, execution_id=None, circuit_breaker=MagicMock(),
                          _update_source_run_status=MagicMock())
    return ingestor


@pytest.mark.parametrize('error', [
    ConfigurationError("Cannot load plugin secrets for 'webscraper': no 'webscraper_*' keys"),
    SecretUnreadableError("Cannot load plugin secrets for 'webscraper': the secret is empty or unreadable"),
])
def test_a_refused_secret_is_counted_once(error):
    with patch.object(base_ingestor, 'metrics') as metrics, patch.object(base_ingestor, 'emit_audit_event'):
        _bare_ingestor()._report_construction_failure(error)
    metrics.add_metric.assert_called_once_with(name=ops_alerts.PLUGIN_SECRETS_REFUSED_METRIC, unit='Count', value=1)
    assert ops_alerts.PLUGIN_SECRETS_REFUSED_METRIC == 'PluginSecretsRefused'


def test_nothing_saved_in_a_workspace_is_not_counted():
    with patch.object(base_ingestor, 'metrics') as metrics, patch.object(base_ingestor, 'emit_audit_event'):
        _bare_ingestor()._report_construction_failure(WorkspaceCredentialsNotSet('nothing saved'))
    metrics.add_metric.assert_not_called()


def test_a_count_that_fails_never_masks_the_failure_being_reported():
    with patch.object(base_ingestor, 'metrics') as metrics, patch.object(base_ingestor, 'emit_audit_event') as audit:
        metrics.add_metric.side_effect = RuntimeError('metrics broken')
        _bare_ingestor()._report_construction_failure(ConfigurationError('no keys'))
    audit.assert_called_once()

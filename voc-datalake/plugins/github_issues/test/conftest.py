"""The github_issues tests' stand-ins: the one webhook plugin's deliveries on the deployment's address read M3's mark
(plugins/_shared/base_webhook.py ``_marked_delivery``, 7.465.00), which reads voc-workspaces; none here."""
import pytest


@pytest.fixture(autouse=True)
def the_deployment_has_not_moved(monkeypatch):
    """No mark names a workspace: a delivery on ``/webhooks/github_issues`` is the deployment's, as before, unless a
    test restores the real read (test_github_issues_webhook_workspace.py, its old address's cases)."""
    from _shared import base_webhook

    monkeypatch.setattr(base_webhook, '_marked_delivery', lambda: (False, None))

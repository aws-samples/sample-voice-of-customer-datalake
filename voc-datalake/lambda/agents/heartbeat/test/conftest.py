"""The agents' heartbeat tests' shared stand-in (3h-M3s-5)."""
import pytest


@pytest.fixture(autouse=True)
def the_deployment_is_not_frozen(monkeypatch):
    """The migration's freeze is not set and the deployment has not moved (handler.py ``_deployment_frozen``, which
    reads voc-workspaces: none in these worlds), unless a test restores the real read (test_heartbeat_freeze.py)."""
    from agents.heartbeat import handler

    monkeypatch.setattr(handler, '_deployment_frozen', lambda: False)

"""One heartbeat tick's world for the heartbeat suites: the agents' moto tables (shared/test/agents_fixtures.py
``agents_env``) with the heartbeat reading its feedback and aggregates tables, and its DynamoDB resource, from them."""
from collections.abc import Generator
from contextlib import contextmanager
from unittest.mock import patch

from agents.heartbeat import handler as hb
from shared.test.agents_fixtures import AgentsEnv, agents_env


@contextmanager
def tick_env() -> Generator[AgentsEnv, None, None]:
    """``agents_env`` with the heartbeat module pointed at its tables (``FEEDBACK_TABLE``, ``AGGREGATES_TABLE``,
    ``get_dynamodb_resource``) while the block runs."""
    with agents_env() as env, \
            patch.object(hb, 'FEEDBACK_TABLE', env.feedback.name), \
            patch.object(hb, 'AGGREGATES_TABLE', env.aggregates.name), \
            patch.object(hb, 'get_dynamodb_resource', return_value=env.resource):
        yield env

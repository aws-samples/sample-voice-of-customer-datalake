"""Test support: an agent's shard key as the harness writes it, for the suites' fixtures.

No Lambda builds one: the agent's session does, in its image (runtime/harness/role_tools.py ``shard_key``, the
image's own copy of the rule); the Lambdas only read them (workspace/layout.py ``parse_agent_key``). So the builder
lives here, and every key it gives is one ``parse_agent_key`` reads (8.00.00: out of layout.py, where only tests
called it).
"""
from __future__ import annotations

from engineering.workspace.layout import LayoutError, encode_package, parse_agent_key


def agent_shard_key(ws: str, run_id: str, agent: str, sha: str, package: str, attempt: int, name: str) -> str:
    """An agent's object for one shard of ``package`` (a finding shard, a mapper's notes): ``LayoutError`` for any
    part off the layout."""
    key = f'ws/{ws}/runs/{run_id}/{agent}/commits/{sha}/{encode_package(package)}/attempt-{attempt}/{name}'
    if parse_agent_key(key) is None:
        raise LayoutError(f'not an agent shard key: {key[:120]!r}')
    return key

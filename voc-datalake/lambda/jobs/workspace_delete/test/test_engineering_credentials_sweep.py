"""voc-workspace-delete's engineering credentials of an ordinary workspace (8.00.00, W5b; D8): its connections', write
tokens' and GitHub Apps' parameters sit under its own segment (``/voc/engineering/ws/{ws}/…``,
``/voc/engineering-token/ws/{ws}/…``, shared/engineering_parameters.py) and its Kiro key at
``/voc/engineering-kiro/ws/{ws}/api-key``: the delete removes those, and never the deployment's or another
workspace's parameter of the same id."""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Final
from unittest.mock import patch

import pytest

from jobs.workspace_delete import handler, sweeps
from jobs.workspace_delete.test import test_engineering_agents_sweep as agents
from jobs.workspace_delete.test.conftest import OTHER, WS, World

PREFIX: Final = agents.PARAMETER_PREFIX
TOKENS: Final = agents.TOKEN_PREFIX
KIRO: Final = '/voc/engineering-kiro/api-key'
engineering = agents.engineering


def _own(ws: str) -> list[str]:
    """Every parameter ``ws``'s rows name (agents.py ``_families``: each connection's and its token's, the App's two)
    under its own segment, and its Kiro key."""
    return sorted([*(f'{prefix}ws/{ws}/{one}' for one in agents.CONNECTIONS for prefix in (PREFIX, TOKENS)),
                   *(f'{PREFIX}ws/{ws}/_github-app/{agents.APP}/{leaf}' for leaf in ('key', 'webhook')),
                   f'/voc/engineering-kiro/ws/{ws}/api-key'])


#: The deployment's own parameters of the same ids (named as before, no segment) and its Kiro key.
DEPLOYMENTS: Final = sorted([*(f'{prefix}{one}' for one in agents.CONNECTIONS for prefix in (PREFIX, TOKENS)),
                             *(f'{PREFIX}_github-app/{agents.APP}/{leaf}' for leaf in ('key', 'webhook')), KIRO])


@pytest.fixture
def credentials(world: World, engineering: Any) -> Any:
    """``WS``'s and ``OTHER``'s engineering rows (the same ids) and their own parameters, the deployment's of the
    same ids, and the job told the Kiro key's parameter."""
    del engineering
    for ws in (WS, OTHER):
        for row in agents._families(ws):
            world.agents.put_item(Item=row)
    for name in (*_own(WS), *_own(OTHER), *DEPLOYMENTS):
        world.ssm.put_parameter(Name=name, Value='{"key": "app"}', Type='SecureString')
    with patch.object(handler, 'ENGINEERING_KIRO_KEY_PARAMETER', KIRO):
        yield


def _names(world: World) -> list[str]:
    return sorted(parameter['Name'] for page in world.ssm.get_paginator('describe_parameters').paginate()
                  for parameter in page['Parameters'] if parameter['Name'].startswith('/voc/engineering'))


@pytest.mark.usefixtures('credentials')
class TestAnOrdinaryWorkspacesDelete:
    def test_deletes_every_parameter_of_its_own_and_its_kiro_key(self, world):
        agents._delete(world)

        assert [name for name in _own(WS) if name in _names(world)] == []

    def test_leaves_the_deployments_and_another_workspaces_parameters_of_the_same_ids(self, world):
        agents._delete(world)

        assert _names(world) == sorted([*_own(OTHER), *DEPLOYMENTS])

    def test_counts_its_credentials_and_keeps_none_as_shared(self, world):
        agents._delete(world)

        counts = agents._job(world)['counts']
        assert counts['engineering_credentials'] == len(_own(WS))
        assert counts.get('engineering_shared_credentials_kept', 0) == 0


def test_the_kiro_key_is_none_of_the_deployments_own_scope_or_a_discards(world: World) -> None:
    ctx = replace(agents._ctx(world), engineering_kiro_key_parameter=KIRO)
    assert sweeps.own_kiro_key(ctx) == f'/voc/engineering-kiro/ws/{WS}/api-key'
    with patch.object(sweeps, 'credentials_workspace_id', return_value=None):
        assert sweeps.own_kiro_key(ctx) == ''   # (the engineering scope's own workspace: the deployment's key)
    with patch.object(sweeps, 'is_discard_of_engineering', return_value=True):
        assert sweeps.own_kiro_key(ctx) == ''
    assert sweeps.own_kiro_key(replace(ctx, engineering_kiro_key_parameter='')) == ''


def test_a_name_outside_the_paths_is_refused_even_beside_the_kiro_key(world: World) -> None:
    ctx = replace(agents._ctx(world), engineering_kiro_key_parameter=KIRO)
    with pytest.raises(sweeps.OutOfScopeError):
        sweeps.delete_engineering_parameters(ctx, [f'/voc/engineering-kiro/ws/{OTHER}/api-key'])

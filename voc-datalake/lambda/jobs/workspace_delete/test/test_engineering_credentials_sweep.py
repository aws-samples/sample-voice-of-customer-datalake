"""voc-workspace-delete's engineering credentials of an ordinary workspace (8.00.00, W5b; D8): its connections', write
tokens' and GitHub Apps' parameters sit under its own segment (``/voc/engineering/ws/{ws}/…``,
``/voc/engineering-token/ws/{ws}/…``, shared/engineering_parameters.py) and its Kiro key at
``/voc/engineering-kiro/ws/{ws}/api-key``: the delete removes those, and never the deployment's or another
workspace's parameter of the same id."""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Final
from unittest.mock import MagicMock, patch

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


@pytest.mark.usefixtures('engineering')
def test_its_own_segments_are_none_of_the_deployments_own_scope_or_a_discards(world: World) -> None:
    ctx = replace(agents._ctx(world), engineering_kiro_key_parameter=KIRO)
    assert sweeps.own_segments(ctx) == (f'/voc/engineering/ws/{WS}', f'/voc/engineering-token/ws/{WS}',
                                        f'/voc/engineering-kiro/ws/{WS}')
    with patch.object(sweeps, 'is_discard_of_engineering', return_value=True):
        assert sweeps.own_segments(ctx) == ()
    from shared import engineering_parameters
    with patch.object(engineering_parameters, 'ENGINEERING_SCOPE', WS):   # (the engineering scope's own workspace)
        assert sweeps.own_segments(ctx) == ()
    assert sweeps.own_segments(replace(ctx, engineering_kiro_key_parameter='')) == (
        f'/voc/engineering/ws/{WS}', f'/voc/engineering-token/ws/{WS}')


def test_a_name_outside_the_paths_is_refused_even_beside_its_own_kiro_key(world: World) -> None:
    ctx = replace(agents._ctx(world), engineering_kiro_key_parameter=KIRO)
    with pytest.raises(sweeps.OutOfScopeError):
        sweeps.delete_engineering_parameters(ctx, [f'/voc/engineering-kiro/ws/{WS}/api-key',
                                                   f'/voc/engineering-kiro/ws/{OTHER}/api-key'])


#: (W7d) Parameters under the workspace's own segments that no row names: a lost row's, one written after its row went,
#: an App's leftovers and a key at a depth the builders never use.
UNNAMED: Final = sorted([f'{PREFIX}ws/{WS}/lost-connection', f'{TOKENS}ws/{WS}/lost-connection',
                         f'{PREFIX}ws/{WS}/_github-app/999/key', f'/voc/engineering-kiro/ws/{WS}/old/api-key',
                         *(f'{PREFIX}ws/{WS}/many-{n:02d}' for n in range(12))])   # (more than one listing page)


@pytest.mark.usefixtures('credentials')
class TestEveryParameterUnderItsSegments:
    @pytest.fixture(autouse=True)
    def unnamed(self, world: World) -> None:
        for name in UNNAMED:
            world.ssm.put_parameter(Name=name, Value='{"key": "app"}', Type='SecureString')

    def test_deletes_the_ones_no_row_names_too(self, world):
        agents._delete(world)

        assert [name for name in _names(world) if f'/ws/{WS}/' in name] == []
        assert agents._job(world)['counts']['engineering_credentials'] == len(_own(WS)) + len(UNNAMED)

    def test_leaves_the_deployments_and_another_workspaces_as_they_were(self, world):
        agents._delete(world)

        assert _names(world) == sorted([*_own(OTHER), *DEPLOYMENTS])

    def test_its_kiro_key_goes_with_its_segment_named_by_no_row(self, world):
        agents._delete(world)

        assert [name for name in _names(world) if name.startswith(f'/voc/engineering-kiro/ws/{WS}/')] == []

    def test_lists_each_segment_by_path_names_only_and_never_above_it(self, world):
        with patch.object(world.ssm, 'get_parameters_by_path', wraps=world.ssm.get_parameters_by_path) as listed:
            agents._delete(world)

        asked = {(call.kwargs['Path'], call.kwargs['Recursive'], call.kwargs['WithDecryption'])
                 for call in listed.call_args_list}
        assert {path for path, _, _ in asked if 'engineering' in path} == {
            f'{PREFIX}ws/{WS}', f'{TOKENS}ws/{WS}', f'/voc/engineering-kiro/ws/{WS}'}
        assert {(recursive, decrypted) for path, recursive, decrypted in asked if 'engineering' in path} == {
            (True, False)}

    def test_the_verify_pass_finds_one_written_after_the_sweep(self, world):
        ctx = replace(agents._ctx(world), engineering_kiro_key_parameter=KIRO)
        assert sweeps.engineering_segments_left(ctx) > 0
        for segment in sweeps.own_segments(ctx):
            for name in [parameter['Name'] for page in world.ssm.get_paginator('get_parameters_by_path').paginate(
                    Path=segment, Recursive=True) for parameter in page['Parameters']]:
                world.ssm.delete_parameter(Name=name)
        assert sweeps.engineering_segments_left(ctx) == 0


def test_a_listed_name_outside_its_segment_refuses_the_page() -> None:
    """engineering_credentials.py ``listed_names``: an answer naming another path (never sent by SSM, but held) stops
    before any delete."""
    from jobs.workspace_delete.engineering_credentials import listed_names
    ssm = MagicMock()
    ssm.get_parameters_by_path.return_value = {'Parameters': [{'Name': f'{PREFIX}ws/{OTHER}/conn'}]}
    with pytest.raises(sweeps.OutOfScopeError):
        listed_names(ssm, f'{PREFIX}ws/{WS}')


@pytest.mark.usefixtures('credentials')
def test_deletes_its_kiro_listings_and_keeps_the_deployments_and_another_workspaces(world: World) -> None:
    """(W7d) ``KIRO_LISTING#<ws>`` goes with the workspace (sweeps.py ``fixed_engineering_agents_partitions``); the
    deployment's ``KIRO_LISTING#engineering`` and another workspace's stay as they are."""
    for pk in (f'KIRO_LISTING#{WS}', f'KIRO_LISTING#{OTHER}', 'KIRO_LISTING#engineering'):
        world.agents.put_item(Item={'pk': pk, 'sk': '01KDK3Q8Z6W9R4T2Y7V5N3M1BC', 'models': ['claude-opus-5.5']})

    agents._delete(world)

    left = sorted(row['pk'] for row in world.agents.scan()['Items'] if str(row['pk']).startswith('KIRO_LISTING#'))
    assert left == sorted([f'KIRO_LISTING#{OTHER}', 'KIRO_LISTING#engineering'])

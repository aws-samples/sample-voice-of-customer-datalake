"""A call attributed to a workspace runs that workspace's AI-model picks (8.00.00, shared/model_config.py).

The picks of workspace ``ws`` are ``WS#{ws}#SETTINGS#model``; below them a surface on Automatic runs the deployment's
default (the deployment's pick for all surfaces, else the pin made at deploy), never the deployment's per-surface
picks. A call attributed to the deployment or to no one reads the deployment's rows, as before.
"""
from collections.abc import Generator, Iterator
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

import pytest

from shared import model_config, usage_meter
from shared.model_config import clear_model_cache, get_active_model_id, picks_key, resolved_model_id
from shared.ws_repo import event_scope

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_7ZZZZZZZZZZZZZZZZZZZZZZZZZ'
OPUS55 = 'global.anthropic.claude-opus-5-5'
SONNET55 = 'global.anthropic.claude-sonnet-5-5'
SONNET5 = 'global.anthropic.claude-sonnet-5'
HAIKU55 = 'global.anthropic.claude-haiku-5-5'
HAIKU45 = 'global.anthropic.claude-haiku-4-5-20251001-v1:0'


@pytest.fixture(autouse=True)
def _fresh() -> Iterator[None]:
    clear_model_cache()
    usage_meter.reset()
    yield
    clear_model_cache()
    usage_meter.reset()


@contextmanager
def _table(monkeypatch: pytest.MonkeyPatch, rows: dict[str, object]) -> Generator[MagicMock]:
    monkeypatch.setenv('AGGREGATES_TABLE', 'agg')
    monkeypatch.setattr('shared.model_config._LAST_CHECK', {})
    table = MagicMock()

    def get_item(Key: dict, **_kwargs: object) -> dict:
        row = rows.get(Key['pk'])
        return {'Item': row} if row else {}

    table.get_item.side_effect = get_item
    resource = MagicMock()
    resource.Table.return_value = table
    with patch('shared.model_config.get_dynamodb_resource', return_value=resource):
        yield table


@pytest.fixture
def rows() -> dict[str, object]:
    return {
        'SETTINGS#model': {'surfaces': {'chat': OPUS55, 'documents': HAIKU45}},
        'SETTINGS#model_default': {'model_id': SONNET5},
        f'WS#{WS_A}#SETTINGS#model': {'surfaces': {'chat': HAIKU55}},
        f'WS#{WS_B}#SETTINGS#model': {'surfaces': {'chat': SONNET5}, 'model_id': HAIKU45},
    }


@pytest.fixture
def table(monkeypatch: pytest.MonkeyPatch, rows: dict[str, object]) -> Iterator[MagicMock]:
    with _table(monkeypatch, rows) as stored:
        yield stored


def _read_keys(table: MagicMock) -> list[str]:
    return [call.kwargs['Key']['pk'] for call in table.get_item.call_args_list]


@pytest.mark.usefixtures('table')
def test_two_workspaces_each_run_their_own_pick() -> None:
    usage_meter.attribute(WS_A)
    assert get_active_model_id('chat') == HAIKU55
    usage_meter.attribute(WS_B)
    assert get_active_model_id('chat') == SONNET5
    usage_meter.attribute(WS_A)
    assert get_active_model_id('chat') == HAIKU55  # (its own cache slot, not the last workspace's)


def test_a_workspace_never_reads_another_workspace_s_picks(table: MagicMock) -> None:
    usage_meter.attribute(WS_A)
    get_active_model_id('chat')
    assert f'WS#{WS_B}#SETTINGS#model' not in _read_keys(table)
    assert f'WS#{WS_A}#SETTINGS#model' in _read_keys(table)


@pytest.mark.usefixtures('table')
def test_a_workspace_on_automatic_runs_the_deployment_default_not_its_per_surface_picks() -> None:
    usage_meter.attribute(WS_A)
    # The deployment picked Haiku 4.5 for documents; the workspace picked nothing there: the pin made at deploy runs.
    assert resolved_model_id('documents') == SONNET5


@pytest.mark.usefixtures('table')
def test_a_workspace_s_pick_for_all_surfaces_outranks_the_deployment_default() -> None:
    usage_meter.attribute(WS_B)
    assert resolved_model_id('documents') == HAIKU45


def test_the_deployment_s_pick_for_all_surfaces_is_a_workspace_s_floor(monkeypatch: pytest.MonkeyPatch,
                                                                      rows: dict[str, object]) -> None:
    rows['SETTINGS#model'] = {'model_id': OPUS55, 'surfaces': {'chat': HAIKU45}}
    with _table(monkeypatch, rows):
        usage_meter.attribute(WS_A)
        assert resolved_model_id('documents') == OPUS55
        assert resolved_model_id('chat') == HAIKU55


@pytest.mark.parametrize('attribution', [None, usage_meter.UNATTRIBUTED])
def test_a_call_naming_no_workspace_runs_the_deployment_s_picks(table: MagicMock, attribution: str | None) -> None:
    usage_meter.attribute(attribution)
    assert get_active_model_id('chat') == OPUS55
    assert resolved_model_id('documents') == HAIKU45
    assert not any(key.startswith('WS#') for key in _read_keys(table))


def test_a_workspace_with_no_picks_runs_the_deployment_default(monkeypatch: pytest.MonkeyPatch,
                                                              rows: dict[str, object]) -> None:
    del rows[f'WS#{WS_A}#SETTINGS#model']
    with _table(monkeypatch, rows):
        usage_meter.attribute(WS_A)
        assert resolved_model_id('chat') == SONNET5


def test_each_workspace_is_cached_on_its_own(table: MagicMock) -> None:
    with patch('shared.model_config.time.time', return_value=1000.0):
        usage_meter.attribute(WS_A)
        get_active_model_id('chat')
        get_active_model_id('chat')
        usage_meter.attribute(WS_B)
        get_active_model_id('chat')
    keys = _read_keys(table)
    assert keys.count(f'WS#{WS_A}#SETTINGS#model') == 1
    assert keys.count(f'WS#{WS_B}#SETTINGS#model') == 1
    clear_model_cache()
    assert model_config._WORKSPACE_CACHE == {}


def test_a_failed_workspace_read_keeps_the_floor_for_the_error_window(monkeypatch: pytest.MonkeyPatch,
                                                                     rows: dict[str, object]) -> None:
    with _table(monkeypatch, rows) as table:
        found = table.get_item.side_effect

        def throttled(Key: dict, **kwargs: object) -> dict:
            if Key['pk'] == f'WS#{WS_A}#SETTINGS#model':
                raise Exception('Throttled')  # noqa: TRY002 - the boto error the lookup must absorb
            return found(Key=Key, **kwargs)

        table.get_item.side_effect = throttled
        with patch('shared.model_config.time.time', return_value=1000.0):
            usage_meter.attribute(WS_A)
            assert resolved_model_id('chat') == SONNET5
        assert model_config._WORKSPACE_CACHE[WS_A]['expires'] == 1010.0


@pytest.mark.usefixtures('table')
def test_a_job_event_naming_a_workspace_resolves_in_it() -> None:
    event_scope({'workspace_id': WS_B, 'project_id': 'p1'})
    assert get_active_model_id('chat') == SONNET5
    event_scope({'run_scope': {'workspace_id': WS_A}})
    assert get_active_model_id('chat') == HAIKU55
    event_scope({'project_id': 'p1'})
    assert get_active_model_id('chat') == OPUS55


@pytest.mark.usefixtures('table')
def test_a_refused_job_event_counts_to_no_one() -> None:
    usage_meter.attribute(WS_A)
    with pytest.raises(ValueError, match='not a workspace id'):
        event_scope({'workspace_id': 'not a workspace'})
    assert usage_meter.current_attribution() == usage_meter.UNATTRIBUTED


def test_the_picks_key_is_the_workspace_s_settings_row() -> None:
    assert picks_key(WS_A) == {'pk': f'WS#{WS_A}#SETTINGS#model', 'sk': 'config'}
    assert picks_key(None) == {'pk': 'SETTINGS#model', 'sk': 'config'}

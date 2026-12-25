"""The engineering agents' scope switch (docs/multi-workspace.md "3g3-c"): ``ENGINEERING_WORKSPACE`` unset keeps every
name byte for byte ``default``'s; set to the default workspace's id, every name is the id's; anything else fails closed.

The scope is read once, at shared/engineering_scope.py's import (``ENGINEERING_SCOPE``), and the modules bind it at
theirs, so the switched cases reload them inside ``monkeypatch.setenv`` and put each module's original namespace back
afterwards (its classes and functions the very objects other modules and tests already hold), so nothing leaks into the
rest of the run.
"""
from __future__ import annotations

import importlib
import sys
from collections.abc import Iterator
from types import ModuleType

import pytest

from engineering import readiness_aws
from engineering.connectors import identity
from engineering.learning import cross_run_input
from engineering.registry import gate_records
from engineering.runtime import interface, manifest, outputs, runs, unit_runner
from engineering.runtime.harness import gate_tools, seed
from jobs.retention import agent_memory, engineering_lineage
from shared import (
    agents_engineering_knowledge_routes,
    agents_engineering_run_routes,
    agents_store,
    engineering_agent_runs,
    engineering_scope,
)

#: A well-formed workspace id (``ws_`` + a ULID's 26 Crockford base32 characters), made up.
WORKSPACE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
RUN_ID = '01JD8X6V3KQ0Z5R7T9W2M4N6PB'
COMMIT = 'a' * 40
#: The modules a scope reaches, in import order: the one reader first, identity next, then those that bind its value
#: at import.
SCOPED: tuple[ModuleType, ...] = (engineering_scope, identity, interface, outputs, manifest, runs, seed, gate_records,
                                  gate_tools, cross_run_input, readiness_aws, agents_store, engineering_agent_runs,
                                  agents_engineering_knowledge_routes, agents_engineering_run_routes,
                                  engineering_lineage, agent_memory)


def _session_env() -> dict[str, str]:
    """What the runtime hands an agent's session (``AgentSpec.environment``)."""
    return interface.AgentSpec(run_id=RUN_ID, agent_id='fixer-1', role='fixer', task_id='t-1', language='python',
                               egress=(), connection='c-1').environment()


def _gate_record_key(ws: str) -> str:
    return f'ws/{ws}/runs/{RUN_ID}/gate-runner-1/commits/{COMMIT}/_gate/attempt-1/record.json'


@pytest.fixture
def switched(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Every scoped module reloaded with ``ENGINEERING_WORKSPACE`` set to ``WORKSPACE_ID``; restored afterwards."""
    saved = [(module, dict(module.__dict__)) for module in SCOPED]
    monkeypatch.setenv(engineering_scope.ENGINEERING_WORKSPACE_ENV, WORKSPACE_ID)
    try:
        for module in SCOPED:
            importlib.reload(module)
        yield
    finally:
        for module, namespace in saved:
            module.__dict__.clear()
            module.__dict__.update(namespace)


def _names() -> dict[str, str]:
    """A sample of the names the scope is spelled in, as the modules hold them now."""
    return {
        'scope': identity.current_ws(),
        'the one read': engineering_scope.ENGINEERING_SCOPE,
        'run partition': runs.run_pk(RUN_ID),
        'seeds': seed.seed_prefix(RUN_ID),
        'manifest': manifest.manifest_key(RUN_ID, 1),
        'index entry': manifest.index_key('bug-fixer', '2026-12-06', RUN_ID),
        'index prefix': manifest.transcripts_index_prefix(),
        'issue run': agents_store.issue_run_pk(),
        'issue triage': agents_store.issue_triage_pk(),
        'connections': engineering_agent_runs.connections_partition(),
        'agent runs scope': engineering_agent_runs.engineering_workspace(),
        'readiness probe': readiness_aws.probe_key(),
        'current scope': engineering_scope.current_scope(),
        'run routes scope': agents_engineering_run_routes._ws(),
        # The walk's last scope (``ERASURE_SCOPES``: ``default``, then the id with the setting), keys as it builds them.
        'retention claims': engineering_lineage._claims_partition(engineering_lineage.ERASURE_SCOPES[-1]),
        'retention runs': engineering_lineage._run_prefix(engineering_lineage.ERASURE_SCOPES[-1]),
        'retention agent memory scope': engineering_lineage.fixed_scopes({})[-1],
    }


# ── unset: byte for byte today's ────────────────────────────────────────────────────────────────────────────────────

def test_with_no_variable_the_scope_is_default(monkeypatch):
    monkeypatch.delenv(engineering_scope.ENGINEERING_WORKSPACE_ENV, raising=False)
    assert engineering_scope.engineering_workspace() == 'default'


def test_an_empty_variable_is_the_scope_default():
    assert engineering_scope.engineering_workspace({engineering_scope.ENGINEERING_WORKSPACE_ENV: ''}) == 'default'


def test_identity_names_the_variable_it_reads():
    assert identity.WORKSPACE_ENV == engineering_scope.ENGINEERING_WORKSPACE_ENV == 'ENGINEERING_WORKSPACE'


def test_with_no_variable_every_sampled_name_is_todays():
    assert _names() == {
        'scope': 'default',
        'the one read': 'default',
        'run partition': f'WS#default#RUN#{RUN_ID}',
        'seeds': f'ws/default/runs/{RUN_ID}/_seed/',
        'manifest': f'ws/default/runs/{RUN_ID}/_manifest/v0001.json',
        'index entry': f'ws/default/transcripts-index/bug-fixer/2026-12-06/{RUN_ID}.json',
        'index prefix': 'ws/default/transcripts-index/',
        'issue run': 'ISSUE_RUN#default',
        'issue triage': 'ISSUE_TRIAGE#default',
        'connections': 'CONNECTIONS#default',
        'agent runs scope': 'default',
        'readiness probe': 'ws/default/_readiness/probe.json',
        'current scope': 'default',
        'run routes scope': 'default',
        'retention claims': 'ISSUE_RUN#default',
        'retention runs': 'WS#default#RUN#',
        'retention agent memory scope': 'default',
    }


def test_with_no_variable_the_gate_records_regex_matches_a_default_key():
    assert gate_records._record_key().fullmatch(_gate_record_key('default'))


def test_with_no_variable_the_harness_gate_regex_matches_a_default_key():
    assert gate_tools._record_key().fullmatch(_gate_record_key('default'))


def test_with_no_variable_an_agents_session_is_handed_no_scope():
    assert engineering_scope.ENGINEERING_WORKSPACE_ENV not in _session_env()


# ── set to the default workspace's id ───────────────────────────────────────────────────────────────────────────────

@pytest.mark.usefixtures('switched')
def test_with_the_variable_every_sampled_name_is_the_workspaces():
    # (exactly the id's names: so none of them still says default either)
    assert _names() == {
        'scope': WORKSPACE_ID,
        'the one read': WORKSPACE_ID,
        'run partition': f'WS#{WORKSPACE_ID}#RUN#{RUN_ID}',
        'seeds': f'ws/{WORKSPACE_ID}/runs/{RUN_ID}/_seed/',
        'manifest': f'ws/{WORKSPACE_ID}/runs/{RUN_ID}/_manifest/v0001.json',
        'index entry': f'ws/{WORKSPACE_ID}/transcripts-index/bug-fixer/2026-12-06/{RUN_ID}.json',
        'index prefix': f'ws/{WORKSPACE_ID}/transcripts-index/',
        'issue run': f'ISSUE_RUN#{WORKSPACE_ID}',
        'issue triage': f'ISSUE_TRIAGE#{WORKSPACE_ID}',
        'connections': f'CONNECTIONS#{WORKSPACE_ID}',
        'agent runs scope': WORKSPACE_ID,
        'readiness probe': f'ws/{WORKSPACE_ID}/_readiness/probe.json',
        'current scope': WORKSPACE_ID,
        'run routes scope': WORKSPACE_ID,
        'retention claims': f'ISSUE_RUN#{WORKSPACE_ID}',
        'retention runs': f'WS#{WORKSPACE_ID}#RUN#',
        'retention agent memory scope': WORKSPACE_ID,
    }


@pytest.mark.usefixtures('switched')
def test_with_the_variable_the_gate_records_regex_takes_the_workspaces_key_only():
    assert (bool(gate_records._record_key().fullmatch(_gate_record_key(WORKSPACE_ID))),
            bool(gate_records._record_key().fullmatch(_gate_record_key('default')))) == (True, False)


@pytest.mark.usefixtures('switched')
def test_with_the_variable_the_harness_regexes_take_the_workspaces_keys_only():
    shard = f'ws/{{}}/runs/{RUN_ID}/hunter-1/commits/{COMMIT}/security/attempt-1/shard-1.jsonl'
    patch = f'ws/{{}}/runs/{RUN_ID}/fixer-1/commits/{COMMIT}/_patches/attempt-1/work.diff'
    found = [(bool(pattern.fullmatch(key.format(WORKSPACE_ID))), bool(pattern.fullmatch(key.format('default'))))
             for pattern, key in ((gate_tools._record_key(), _gate_record_key('{}')), (gate_tools._shard_key(), shard),
                                  (outputs.submitted_patch(), patch))]
    assert found == [(True, False)] * 3


@pytest.mark.usefixtures('switched')
def test_with_the_variable_an_agents_session_is_handed_the_scope():
    assert _session_env()[engineering_scope.ENGINEERING_WORKSPACE_ENV] == WORKSPACE_ID


def test_the_agents_runner_passes_the_scope_to_the_harness():
    # (the runner hands a session's start only AGENT_ENV's names, and the harness's tool server only TOOL_ENV's)
    from engineering.runtime.harness.main import TOOL_ENV
    assert (engineering_scope.ENGINEERING_WORKSPACE_ENV in unit_runner.AGENT_ENV,
            engineering_scope.ENGINEERING_WORKSPACE_ENV in TOOL_ENV) == (True, True)


def test_the_buses_and_the_layouts_workspace_shape_takes_a_workspace_id():
    # (the bus's ``ws`` and every workspace key builder check the scope against bus/schema.py WS)
    from engineering.bus.schema import WS
    from engineering.workspace.layout import report_key
    assert ([bool(WS.fullmatch(ws)) for ws in ('default', WORKSPACE_ID, 'ws_bad', 'WS_01JD8X6V3KQ0Z5R7T9W2M4N6PA')],
            report_key(WORKSPACE_ID, RUN_ID, 'commit', COMMIT, 1)) == (
        [True, True, False, False], f'ws/{WORKSPACE_ID}/reports/{RUN_ID}/commit/{COMMIT}/v0001.json')


# ── anything else fails closed ──────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('value', ['default', 'ws_01jd8x6v3kq0z5r7t9w2m4n6pa', 'ws_81JD8X6V3KQ0Z5R7T9W2M4N6PA',
                                   f'{WORKSPACE_ID} ', 'ws/x', 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6P'])
def test_a_malformed_value_raises(value):
    with pytest.raises(ValueError, match='not a workspace id'):
        engineering_scope.engineering_workspace({engineering_scope.ENGINEERING_WORKSPACE_ENV: value})


def test_a_malformed_value_fails_identity_at_import(monkeypatch):
    """identity.py loaded afresh on a wrong scope fails at its import: it takes the one checked read
    (shared/engineering_scope.py's ENGINEERING_SCOPE, imported anew here), never a read of its own."""
    saved = [(module, dict(module.__dict__)) for module in (engineering_scope, identity)]
    monkeypatch.setenv(engineering_scope.ENGINEERING_WORKSPACE_ENV, 'ws_not-an-id')
    # (the reader dropped from the module cache, so identity's own import runs it again on the wrong value)
    monkeypatch.delitem(sys.modules, engineering_scope.__name__)
    try:
        with pytest.raises(ValueError, match='not a workspace id'):
            importlib.reload(identity)
    finally:
        sys.modules[engineering_scope.__name__] = engineering_scope
        for module, namespace in saved:
            module.__dict__.clear()
            module.__dict__.update(namespace)
    assert identity.current_ws() == engineering_scope.ENGINEERING_SCOPE == 'default'


# ── 8.00.00: the scope of the request or run (every workspace's own engineering agents) ─────────────────────────────

OTHER_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PC'


def test_inside_a_workspace_every_sampled_name_is_that_workspaces_without_a_reload():
    with engineering_scope.use_scope(WORKSPACE_ID):
        names = _names()
    assert {key: names[key] for key in ('scope', 'current scope', 'run partition', 'seeds', 'index prefix',
                                        'issue run', 'issue triage', 'connections', 'agent runs scope',
                                        'readiness probe', 'run routes scope')} == {
        'scope': WORKSPACE_ID, 'current scope': WORKSPACE_ID, 'run partition': f'WS#{WORKSPACE_ID}#RUN#{RUN_ID}',
        'seeds': f'ws/{WORKSPACE_ID}/runs/{RUN_ID}/_seed/', 'index prefix': f'ws/{WORKSPACE_ID}/transcripts-index/',
        'issue run': f'ISSUE_RUN#{WORKSPACE_ID}', 'issue triage': f'ISSUE_TRIAGE#{WORKSPACE_ID}',
        'connections': f'CONNECTIONS#{WORKSPACE_ID}', 'agent runs scope': WORKSPACE_ID,
        'readiness probe': f'ws/{WORKSPACE_ID}/_readiness/probe.json', 'run routes scope': WORKSPACE_ID}


def _fail() -> None:
    raise RuntimeError('boom')


def test_the_deployments_own_scope_comes_back_after_a_workspaces_block_even_on_an_error():
    with pytest.raises(RuntimeError), engineering_scope.use_scope(WORKSPACE_ID):
        _fail()
    assert (identity.current_ws(), runs.run_pk(RUN_ID)) == ('default', f'WS#default#RUN#{RUN_ID}')


def test_two_workspaces_keys_never_mix():
    with engineering_scope.use_scope(WORKSPACE_ID):
        mine = (runs.run_pk(RUN_ID), gate_records._record_key().fullmatch(_gate_record_key(OTHER_ID)))
        with engineering_scope.use_scope(OTHER_ID):
            theirs = runs.run_pk(RUN_ID)
        back = runs.run_pk(RUN_ID)
    assert (mine, theirs, back) == ((f'WS#{WORKSPACE_ID}#RUN#{RUN_ID}', None), f'WS#{OTHER_ID}#RUN#{RUN_ID}',
                                    f'WS#{WORKSPACE_ID}#RUN#{RUN_ID}')


def test_a_workspaces_run_hands_its_agents_session_that_workspace():
    with engineering_scope.use_scope(WORKSPACE_ID):
        assert _session_env()[engineering_scope.ENGINEERING_WORKSPACE_ENV] == WORKSPACE_ID


@pytest.mark.parametrize('value', ['ws_bad', '', 'WS#x', 'ws_01jd8x6v3kq0z5r7t9w2m4n6pa'])
def test_a_scope_that_is_no_workspace_id_is_refused(value):
    with pytest.raises(ValueError, match='default or a workspace id'), engineering_scope.use_scope(value):
        pass


def test_a_request_naming_no_workspace_keeps_the_deployments_scope():
    assert (engineering_scope.scope_of(None), engineering_scope.scope_of(WORKSPACE_ID)) == ('default', WORKSPACE_ID)


def test_a_hand_off_carries_a_workspaces_scope_and_the_receiver_runs_in_it():
    with engineering_scope.use_scope(WORKSPACE_ID):
        sent = engineering_scope.scoped_request({'action': 'launch_coordinator', 'run_id': RUN_ID})
    with engineering_scope.use_scope(engineering_scope.scope_of_event(sent)):
        received = runs.run_pk(RUN_ID)
    assert (sent[engineering_scope.SCOPE_FIELD], received) == (WORKSPACE_ID, f'WS#{WORKSPACE_ID}#RUN#{RUN_ID}')


def test_a_hand_off_in_the_deployments_scope_is_as_before():
    sent = engineering_scope.scoped_request({'action': 'tick'})
    assert (sent, engineering_scope.scope_of_event(sent)) == ({'action': 'tick'}, 'default')


def test_an_event_naming_a_malformed_scope_is_refused():
    with pytest.raises(ValueError, match='neither default nor a workspace id'):
        engineering_scope.scope_of_event({engineering_scope.SCOPE_FIELD: 'ws_bad'})

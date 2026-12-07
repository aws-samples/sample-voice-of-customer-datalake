"""The agents' conductor builds a run's claims with no workspace, and two refusals keep every run the deployment's.

The conductor's two calls with an agent run's claims, its resolve of a passed review's addressed tester pins
(``_resolve_reviewed_pins``) and its ``verify`` of a step's claimed result (``_advance``), build them with
``principal.agent_claims(agent)``: no workspace, so they read the deployment's pins and check the claimed artifacts
with the deployment's claims. That is right only while no run carries a workspace, which two refusals hold: the
conductor's own ``_scope_gate`` (``require_deployment(event_scope(event), AGENT_RUNS_STORE)``, before anything is
read) and the runtime's ``build_context`` for the nodes (agents/runtime.py). 3g3-r passes the run's workspace to both
calls when it lifts the refusals (docs/multi-workspace.md's 3g3-r plan); then this test fails, and the migration dry
run's blocker clause "the agents' runs until 3g3-r" (voc-datalake/scripts/workspaces/migrate_default.py) is revisited
with it. The code is read as parsed calls, so a comment or a docstring naming them does not count.
"""
import ast

from agents import principal
from agents.plan_identity import WORKSPACE_CLAIM
from shared.test.repo_paths import repo_root


def _parsed(relative: str) -> ast.Module:
    return ast.parse((repo_root() / relative).read_text('utf-8'))


def _calls(node: ast.AST, name: str) -> list[ast.Call]:
    """The calls in ``node`` of ``name`` (``require_deployment``) or of a dotted ``module.name``."""
    def called(call: ast.Call) -> str:
        func = call.func
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            return f'{func.value.id}.{func.attr}'
        return func.id if isinstance(func, ast.Name) else ''
    return [c for c in ast.walk(node) if isinstance(c, ast.Call) and called(c) == name]


def _function(module: ast.Module, name: str) -> ast.FunctionDef:
    return next(n for n in ast.walk(module) if isinstance(n, ast.FunctionDef) and n.name == name)


def _names_no_workspace(call: ast.Call) -> bool:
    """``principal.agent_claims(agent)``: the agent alone, and no ``workspace=``."""
    return ([ast.unparse(a) for a in call.args] == ['agent']
            and all(k.arg not in ('workspace', None) for k in call.keywords))


def _refuses_a_workspace(call: ast.Call) -> bool:
    """``require_deployment(<scope>, AGENT_RUNS_STORE)``."""
    return len(call.args) == 2 and ast.unparse(call.args[1]) == 'AGENT_RUNS_STORE'


def test_the_conductors_pin_calls_name_no_workspace_while_runs_carry_none():
    conductor = _parsed('lambda/agents/conductor/handler.py')
    runtime = _parsed('lambda/agents/runtime.py')
    claims_calls = _calls(conductor, 'principal.agent_claims')
    held = {
        'two claims calls in the conductor': len(claims_calls),
        'resolve names no workspace': [
            _names_no_workspace(c) for c in _calls(_function(conductor, '_resolve_reviewed_pins'), 'principal.agent_claims')],
        'verify names no workspace': [
            _names_no_workspace(c) for c in _calls(_function(conductor, '_advance'), 'principal.agent_claims')],
        # what each call is handed, exactly: claims merged with a workspace, or built in a variable, fail here
        'the resolve is handed those claims': [
            ast.unparse(c.args[0]) if c.args else '' for c in
            _calls(_function(conductor, '_resolve_reviewed_pins'), 'pins.resolve_addressed')],
        'the verify is handed those claims': [
            ast.unparse(c.args[1]) if len(c.args) > 1 else '' for c in _calls(_function(conductor, '_advance'), 'verify')],
        'the conductor refuses a workspace run': any(
            _refuses_a_workspace(c) for c in _calls(_function(conductor, '_scope_gate'), 'require_deployment')),
        'the runtime refuses a workspace run': any(
            _refuses_a_workspace(c) for c in _calls(_function(runtime, 'build_context'), 'require_deployment')),
        'such claims carry no workspace': WORKSPACE_CLAIM in principal.agent_claims({'agent_id': 'agent-1'}),
    }
    assert held == {
        'two claims calls in the conductor': 2,
        'resolve names no workspace': [True],
        'verify names no workspace': [True],
        'the resolve is handed those claims': ['principal.agent_claims(agent)'],
        'the verify is handed those claims': ['principal.agent_claims(agent)'],
        'the conductor refuses a workspace run': True,
        'the runtime refuses a workspace run': True,
        'such claims carry no workspace': False,
    }

"""The agents' conductor builds a run's claims in the run's own scope, and both gates hold a run to the scopes it may be
in (3g3-r2a).

The conductor's two calls with an agent run's claims, its resolve of a passed review's addressed tester pins
(``_resolve_reviewed_pins``) and its ``verify`` of a step's claimed result (``_advance``), build them with
``principal.agent_claims(agent, workspace=store.bound_scope())``: the scope the conductor's ``_scope_gate`` checked and
bound for this invocation, so they read the run's own workspace's pins and check its claimed artifacts with its claims
(``voc:workspace``), the deployment's for a deployment run, as before. The two gates, the conductor's ``_scope_gate``
and the runtime's ``build_context`` for the nodes (agents/runtime.py), each check the run's scope with
shared/agent_runs_scope.py ``run_scope`` (the deployment's, or the one workspace a run may be in; any other refused
before anything is read) and bind it (``store.bind_scope``). The code is read as parsed calls, so a comment or a
docstring naming them does not count.
"""
import ast

from agents import principal
from agents.plan_identity import WORKSPACE_CLAIM
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'


def _parsed(relative: str) -> ast.Module:
    return ast.parse((repo_root() / relative).read_text('utf-8'))


def _calls(node: ast.AST, name: str) -> list[ast.Call]:
    """The calls in ``node`` of ``name`` (``run_scope``) or of a dotted ``module.name``."""
    def called(call: ast.Call) -> str:
        func = call.func
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            return f'{func.value.id}.{func.attr}'
        return func.id if isinstance(func, ast.Name) else ''
    return [c for c in ast.walk(node) if isinstance(c, ast.Call) and called(c) == name]


def _function(module: ast.Module, name: str) -> ast.FunctionDef:
    return next(n for n in ast.walk(module) if isinstance(n, ast.FunctionDef) and n.name == name)


def _names_the_bound_scope(call: ast.Call) -> bool:
    """``principal.agent_claims(agent, workspace=store.bound_scope())``: the agent, and the bound scope."""
    return ([ast.unparse(a) for a in call.args] == ['agent']
            and [(k.arg, ast.unparse(k.value)) for k in call.keywords] == [('workspace', 'store.bound_scope()')])


def _binds_the_checked_scope(function: ast.FunctionDef) -> bool:
    """The function checks the event's scope with ``run_scope(event_scope(event))`` and binds what it allows."""
    checked = [ast.unparse(c) for c in _calls(function, 'run_scope')]
    bound = [ast.unparse(c) for c in _calls(function, 'store.bind_scope')]
    return 'run_scope(event_scope(event))' in checked and bool(bound)


def test_the_conductors_claims_name_the_runs_bound_scope_and_both_gates_check_it():
    conductor = _parsed('lambda/agents/conductor/handler.py')
    runtime = _parsed('lambda/agents/runtime.py')
    held = {
        'two claims calls in the conductor': len(_calls(conductor, 'principal.agent_claims')),
        'resolve names the bound scope': [
            _names_the_bound_scope(c) for c in
            _calls(_function(conductor, '_resolve_reviewed_pins'), 'principal.agent_claims')],
        'verify names the bound scope': [
            _names_the_bound_scope(c) for c in _calls(_function(conductor, '_advance'), 'principal.agent_claims')],
        'the conductor checks and binds the scope': _binds_the_checked_scope(_function(conductor, '_scope_gate')),
        'the runtime checks and binds the scope': _binds_the_checked_scope(_function(runtime, 'build_context')),
        'no gate is the deployment-only refusal any more': [
            ast.unparse(c) for f in (_function(conductor, '_scope_gate'), _function(runtime, 'build_context'))
            for c in _calls(f, 'require_deployment')],
    }
    assert held == {
        'two claims calls in the conductor': 2,
        'resolve names the bound scope': [True],
        'verify names the bound scope': [True],
        'the conductor checks and binds the scope': True,
        'the runtime checks and binds the scope': True,
        'no gate is the deployment-only refusal any more': [],
    }


def test_claims_carry_the_workspace_only_when_one_is_named():
    """The deployment's run's claims carry none, as before; a workspace run's carry its id (principal.call sends it
    as ``X-Workspace-Id``)."""
    assert WORKSPACE_CLAIM not in principal.agent_claims({'agent_id': 'agent-1'}, workspace=None)
    assert principal.agent_claims({'agent_id': 'agent-1'}, workspace=WorkspaceScope(WS))[WORKSPACE_CLAIM] == WS

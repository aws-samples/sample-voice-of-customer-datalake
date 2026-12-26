"""Every production thread pool carries its caller's context, or is named here with why it need not (8.00.00).

A worker of a bare ``ThreadPoolExecutor`` starts in an EMPTY ``contextvars`` context: it loses the workspace a model
call is counted to and reads its picks from (shared/usage_meter.py ``current_attribution``), and the engineering scope
(shared/engineering_scope.py), so inside a workspace it reads the deployment's picks, or the deployment's GitHub App
(the label workers' leak, W7c). A pool is safe when its work runs through ``shared.concurrency.ordered_map`` (each item
in a copy of the caller's context) or ``contextvars.copy_context().run``; anything else must be listed in ``BARE``
with the reason its workers read no context."""
from __future__ import annotations

import ast
from pathlib import Path

from shared.test.repo_paths import repo_root

LAMBDA = repo_root() / 'lambda'
#: The one module that builds the context-carrying pool.
HELPER = 'shared/concurrency.py'
#: Pools whose workers read no context: each is the deployment's own check of the AWS account or a CLI, never a
#: workspace's call.
BARE: dict[str, str] = {
    'api/integrations_handler.py': "the deployment's EventBridge rule statuses (DescribeRule): no model call, no scope",
    'engineering/orchestration/validate.py': 'the orchestration CLI runs the kiro validator binary on files: no scope',
    'shared/model_agreements.py': "the deployment's Bedrock model agreements (the AWS account's): no workspace",
    'shared/model_check.py': "the deployment's model availability probes (the AWS account's access): no workspace",
    'shared/model_quota_store.py': "the deployment's Service Quotas reads: no model call, no workspace",
}


def _production_files() -> list[Path]:
    return [path for path in sorted(LAMBDA.rglob('*.py'))
            if not {'test', 'tests', 'layers'} & set(path.relative_to(LAMBDA).parts)
            and not path.name.startswith('test_')]


def _is_pool(call: ast.AST) -> bool:
    func = call.func if isinstance(call, ast.Call) else None
    return ((isinstance(func, ast.Name) and func.id == 'ThreadPoolExecutor')
            or (isinstance(func, ast.Attribute) and func.attr == 'ThreadPoolExecutor'))


def _pool_names(tree: ast.AST) -> set[str]:
    """The names a pool is bound to: ``with ThreadPoolExecutor(...) as pool`` or ``pool = ThreadPoolExecutor(...)``."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.withitem) and _is_pool(node.context_expr) and isinstance(node.optional_vars, ast.Name):
            names.add(node.optional_vars.id)
        if isinstance(node, ast.Assign) and _is_pool(node.value):
            names |= {target.id for target in node.targets if isinstance(target, ast.Name)}
    return names


def _bare_calls(source: str) -> list[str]:
    """Each ``<pool>.submit`` / ``<pool>.map`` (in source order) whose work does not run in a copied context (``….run``: a
    ``copy_context().run`` submitted, or a mapped lambda calling a copied context's ``run``), as source text."""
    tree = ast.parse(source)
    pools = _pool_names(tree)
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
             and node.func.attr in {'submit', 'map'} and isinstance(node.func.value, ast.Name)
             and node.func.value.id in pools]
    bare = [call for call in calls if not call.args or '.run' not in ast.unparse(call.args[0])]
    return [ast.unparse(call) for call in sorted(bare, key=lambda call: (call.lineno, call.col_offset))]


def pool_modules() -> dict[str, list[str]]:
    """Each production module that makes a ``ThreadPoolExecutor``, with its pool calls that carry no context."""
    found: dict[str, list[str]] = {}
    for path in _production_files():
        source = path.read_text(encoding='utf-8')
        if 'ThreadPoolExecutor' in source and _pool_names(ast.parse(source)):
            found[str(path.relative_to(LAMBDA))] = _bare_calls(source)
    return found


def test_every_pool_carries_its_callers_context_or_is_named_bare_with_why():
    bare = {module for module, calls in pool_modules().items() if calls}
    assert bare == set(BARE), (
        'a ThreadPoolExecutor whose workers start in an empty context: run the work through '
        'shared.concurrency.ordered_map (or contextvars.copy_context().run), or name it in BARE with why its workers '
        'read no workspace or engineering scope')


def test_the_shared_helper_carries_the_context():
    assert pool_modules()[HELPER] == []


def test_the_check_sees_each_bare_pool_call_even_beside_a_carried_one():
    """The check is per call, not per module: a module with one carried pool and one bare one is still caught."""
    source = ('from contextvars import copy_context\nfrom concurrent.futures import ThreadPoolExecutor\n'
              'with ThreadPoolExecutor() as carried:\n    carried.submit(copy_context().run, f, x)\n'
              'with ThreadPoolExecutor() as bare:\n    bare.map(f, xs)\n'
              'loose = ThreadPoolExecutor()\nloose.submit(g, y)\n')
    assert _bare_calls(source) == ['bare.map(f, xs)', 'loose.submit(g, y)']

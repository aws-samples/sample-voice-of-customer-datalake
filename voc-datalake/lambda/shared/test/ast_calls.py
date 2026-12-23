"""Read the calls out of Python source, for the tests that pin call sites by AST rather than by grep."""
from __future__ import annotations

import ast
from collections.abc import Iterator


def named_calls(tree: ast.AST) -> Iterator[tuple[str, ast.Call]]:
    """Every call under ``tree`` with the name it calls: ``f(...)`` → ``f``, ``obj.f(...)`` → ``f``,
    anything else (a call of a call, a subscript) → ``''``."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            yield (func.id if isinstance(func, ast.Name) else getattr(func, 'attr', '')), node

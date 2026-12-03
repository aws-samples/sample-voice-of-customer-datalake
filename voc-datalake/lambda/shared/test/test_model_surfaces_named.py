"""Every AI surface the Lambdas name is one ``shared.model_config`` knows.

A surface outside ``SURFACE_DEFAULTS`` never reaches an administrator's pick for it: ``get_active_model_id`` falls
through to the legacy global pick, the pinned default, else ``BEDROCK_MODEL_ID``, so a misspelt name (the Radar release extract's ``'utilities'`` for ``'utility'``)
runs silently on the wrong model. This reads the source, so it catches the name before it ships:

- every ``surface='…'`` keyword argument given a string literal;
- every string literal given positionally where a ``shared.model_config`` or ``shared.converse`` function takes its
  ``surface`` parameter (``get_active_model_id('documents')``, ``anthropic_model(model, 'utility')``): the position is
  read from the function's own signature, so a new resolver is covered as soon as it exists;
- every ``{'surface': '…'}`` entry of a dict literal (a ``converse_chain`` step), and the default of a
  ``step.get('surface', '…')``;
- each branch of a conditional (``'chat' if fast else 'documents'``) in any of these;
- every module constant named ``…SURFACE`` / ``…SURFACES`` (``MEMORY_SURFACE = 'memory'``,
  ``ROLE_SURFACES = {role: 'agent_worker', …}``): its string, or each string in its tuple, list, set or dict values.

A name computed at runtime is out of its reach: ``model_config.warn_unknown_surface`` logs that one once.
``model_config.py`` itself is left out: it defines the surfaces.
"""
from __future__ import annotations

import ast
import inspect
import re
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from shared import converse, model_config
from shared.model_config import SURFACE_DEFAULTS

LAMBDA_ROOT = Path(__file__).resolve().parents[2]
_CONSTANT_NAME = re.compile(r'(^|_)SURFACES?$')
_SKIPPED_PARTS = frozenset({'test', 'tests', '__pycache__', '.venv', 'node_modules'})


def _surface_positions() -> dict[str, int]:
    """The positional index of ``surface`` in every function of model_config and converse that takes one."""
    positions: dict[str, int] = {}
    for module in (model_config, converse):
        for name, function in inspect.getmembers(module, inspect.isfunction):
            if function.__module__ != module.__name__:
                continue
            parameters = [p for p in inspect.signature(function).parameters.values()
                          if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
            index = next((i for i, parameter in enumerate(parameters) if parameter.name == 'surface'), None)
            if index is not None:
                positions[name] = index
    return positions


SURFACE_POSITIONS = _surface_positions()


def _call_surfaces(node: ast.Call) -> Iterator[tuple[int, str]]:
    """A resolver's positional surface, and the default of a ``.get('surface', '…')`` (a chain step's)."""
    # (a plain call names its function `id`, a module or method call `attr`)
    name = str(getattr(node.func, 'id', '') or getattr(node.func, 'attr', ''))
    index = SURFACE_POSITIONS.get(name)
    if index is not None and index < len(node.args):
        for surface in _strings(node.args[index]):
            yield node.lineno, surface
    if name == 'get' and len(node.args) == 2 and isinstance(node.args[0], ast.Constant) \
            and node.args[0].value == 'surface':
        for surface in _strings(node.args[1]):
            yield node.lineno, surface


def _sources() -> Iterator[Path]:
    for path in sorted(LAMBDA_ROOT.rglob('*.py')):
        relative = path.relative_to(LAMBDA_ROOT)
        if _SKIPPED_PARTS.intersection(relative.parts) or relative.name.startswith('test_'):
            continue
        if relative.as_posix() == 'shared/model_config.py':
            continue
        yield path


def _strings(node: ast.AST | None) -> Iterator[str]:
    """The string literals a constant's value names: itself, or those in a tuple / list / set, or a dict's values."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.value
    elif isinstance(node, ast.IfExp):
        yield from _strings(node.body)
        yield from _strings(node.orelse)
    elif isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        for element in node.elts:
            yield from _strings(element)
    elif isinstance(node, ast.Dict):
        for value in node.values:
            yield from _strings(value)


def _assigned_names(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Assign):
        return [target.id for target in node.targets if isinstance(target, ast.Name)]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    return []


def named_surfaces(tree: ast.AST) -> Iterator[tuple[int, str]]:
    """``(line, surface)`` for every surface name ``tree`` gives as a literal."""
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == 'surface':
            for name in _strings(node.value):
                yield node.value.lineno, name
        if isinstance(node, ast.Call):
            yield from _call_surfaces(node)
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=True):
                if isinstance(key, ast.Constant) and key.value == 'surface':
                    for name in _strings(value):
                        yield value.lineno, name
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and any(_CONSTANT_NAME.search(name)
                                                                  for name in _assigned_names(node)):
            for name in _strings(node.value):
                yield node.lineno, name


def _unknown() -> list[str]:
    found = []
    for path in _sources():
        tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
        found.extend(f'{path.relative_to(LAMBDA_ROOT)}:{line}: {name!r}' for line, name in named_surfaces(tree)
                     if name not in SURFACE_DEFAULTS)
    return found


def test_every_surface_the_lambdas_name_is_one_model_config_knows():
    assert _unknown() == []


def test_the_scan_finds_the_surfaces_it_is_meant_to():
    """The scan itself: a keyword, the positional surface of a resolver, a step dict's key, the constant forms, and
    nothing else (a variable, another keyword or argument, a lower-case name, a function without a surface)."""
    source = '\n'.join([
        "converse(prompt=p, surface='utilities', step_name='x')",
        "MEMORY_SURFACE = 'memory'",
        "SURFACE: Final = 'documents'",
        "ROLE_SURFACES = {'worker': 'agent_worker', 'reviewer': 'agent_reviewr'}",
        "PICKED_SURFACES = ('chat', 'utility')",
        "get_active_model_id('documentz')",
        "model_config.anthropic_model(model, 'utilty')",
        "steps = [{'prompt': p, 'surface': 'protoype'}]",
        "step.get('surface', 'documets')",
        "converse(prompt=p, surface='chat' if fast else 'documenst')",
        "step.get('model', 'utilities')",
        "converse(prompt=p, surface=SURFACE)",
        "converse(prompt=p, step_name='utilities')",
        "anthropic_model('utilities', surface)",
        "print('utilities')",
        "surface_label = 'utilities'",
        "NOT_A_SURFACE_NAME = 'utilities'",
    ])
    assert sorted(named_surfaces(ast.parse(source))) == [
        (1, 'utilities'), (2, 'memory'), (3, 'documents'), (4, 'agent_reviewr'), (4, 'agent_worker'), (5, 'chat'),
        (5, 'utility'), (6, 'documentz'), (7, 'utilty'), (8, 'protoype'), (9, 'documets'), (10, 'chat'),
        (10, 'documenst')]


def test_a_surface_name_the_resolver_does_not_know_is_warned_about_once_and_still_resolves():
    """A computed name the source check cannot read: logged once per process, never raised."""
    with patch.object(model_config, '_WARNED_SURFACES', set()), \
            patch.object(model_config, '_load_settings', return_value={}), \
            patch.object(model_config, 'profile_model_id', return_value=None), \
            patch.object(model_config, 'logger', MagicMock()) as logger:
        first = model_config.get_active_model_id('utilities')
        model_config.get_active_model_id('utilities')
        model_config.get_active_model_id('utility')
    assert first == model_config.BEDROCK_MODEL_ID
    logger.warning.assert_called_once_with('Unknown AI surface: no surface pick reaches it; it falls through to the '
                                           'global pick, the pinned default, else BEDROCK_MODEL_ID',
                                           extra={'surface': 'utilities'})


def test_the_resolvers_surface_positions_come_from_their_signatures():
    assert {name: SURFACE_POSITIONS[name] for name in ('get_active_model_id', 'anthropic_model', 'answering_model',
                                                       'surface_context_window_tokens')} == {
        'get_active_model_id': 0, 'anthropic_model': 1, 'answering_model': 1, 'surface_context_window_tokens': 0}


@pytest.mark.parametrize('name', ['utilities', 'Utility', 'agent-worker', ''])
def test_a_name_model_config_does_not_know_is_reported(name: str):
    tree = ast.parse(f"converse(prompt=p, surface={name!r})")
    assert [(line, found) for line, found in named_surfaces(tree) if found not in SURFACE_DEFAULTS] == [(1, name)]

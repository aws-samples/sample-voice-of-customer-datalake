"""Import a self-contained Lambda bundle the way the runtime would: from a copy of exactly its files.

The self-contained bundles (lib/utils/self-contained-trigger.ts) ship a handler and the stdlib-only shared
modules it imports, with no layer. A bundle test copies those files into a temporary directory, puts only
that directory and the interpreter's own paths (stdlib and site-packages, standing in for the runtime's
boto3) on ``sys.path``, forgets every app module, and imports the handler.
"""
from __future__ import annotations

import importlib
import shutil
import sys
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType

import pytest

LAMBDA_ROOT = Path(__file__).resolve().parents[2]


def _outside_the_repo(entry: str) -> bool:
    return not str(Path(entry or '.').resolve()).startswith(str(LAMBDA_ROOT.parent))


def _in(packages: tuple[str, ...], name: str) -> bool:
    return any(name == package or name.startswith(f'{package}.') for package in packages)


@contextmanager
def imported_from_bundle(files: tuple[str, ...], module: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                         ) -> Generator[tuple[ModuleType, list[str]]]:
    """``(module, the app files it loaded, relative to the bundle)`` with only ``files`` (relative to
    ``lambda/``) importable; the copies' modules are forgotten again on exit."""
    packages = tuple({file.split('/')[0] for file in files})
    for relative in files:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(LAMBDA_ROOT / relative, target)
    before = {name for name in sys.modules if _in(packages, name)}
    monkeypatch.setattr(sys, 'path', [str(tmp_path), *filter(_outside_the_repo, sys.path)])
    for name in before:
        monkeypatch.delitem(sys.modules, name)
    importlib.invalidate_caches()
    try:
        imported = importlib.import_module(module)
        loaded = [getattr(mod, '__file__', None) for name, mod in list(sys.modules.items()) if _in(packages, name)]
        yield imported, sorted(str(Path(file).relative_to(tmp_path)) for file in loaded if isinstance(file, str))
    finally:
        for name in [name for name in sys.modules if _in(packages, name) and name not in before]:
            del sys.modules[name]

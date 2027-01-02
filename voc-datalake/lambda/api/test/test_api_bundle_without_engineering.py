"""Every API handler loads in a bundle without the ``engineering`` package (8.00.00 review, agents-03).

`createApiLambdaCode` (lib/stacks/api-stack.ts) copies ``lambda/engineering/`` only into the Agents API's bundle and
only with the engineering agents on (``-c engineeringAgents=false`` leaves it out). Tests run with all of ``lambda/``
on the path, so a top-level ``from engineering import …`` anywhere a handler reaches passes every test and then fails
the cold start with ``Runtime.ImportModuleError`` (every ``/agents/*`` route a 502). This imports each handler in a
fresh interpreter where ``engineering`` cannot be found, as the deployed bundle has it.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

LAMBDA_DIR = Path(__file__).resolve().parents[2]
API_DIR = LAMBDA_DIR / 'api'

_PROBE = '''
import importlib, importlib.abc, sys, traceback

class NoEngineering(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name == 'engineering' or name.startswith('engineering.'):
            raise ModuleNotFoundError(f"No module named {name!r}")
        return None

sys.meta_path.insert(0, NoEngineering())
failed = []
for module in sys.argv[1:]:
    try:
        importlib.import_module(module)
    except Exception as exc:
        failed.append(f"{module}: {type(exc).__name__}: {exc}")
print("\\n".join(failed))
'''


def unloadable_without_engineering(modules: list[str], paths: tuple[Path, ...] = (API_DIR, LAMBDA_DIR)) -> list[str]:
    """``<module>: <error>`` for each module (found on ``paths``) that cannot be imported without the engineering
    package; one interpreter for them all."""
    env = {**os.environ, 'PYTHONPATH': os.pathsep.join(str(path) for path in paths)}
    done = subprocess.run(  # noqa: S603 (this interpreter, a fixed program)
        [sys.executable, '-c', _PROBE, *modules], capture_output=True, text=True, env=env,
        cwd=paths[0], timeout=300, check=False)
    assert done.returncode == 0, done.stderr
    return [line for line in done.stdout.splitlines() if line.strip()]


def test_every_handler_loads_without_the_engineering_package():
    handlers = sorted(path.stem for path in API_DIR.glob('*_handler.py'))

    assert unloadable_without_engineering(handlers) == []


def test_the_probe_reports_a_top_level_engineering_import(tmp_path):
    (tmp_path / 'leaky_probe_module.py').write_text('from engineering import judgement_fable\n', encoding='utf-8')

    assert unloadable_without_engineering(['leaky_probe_module'], (tmp_path, LAMBDA_DIR)) == [
        "leaky_probe_module: ModuleNotFoundError: No module named 'engineering'"]

"""The operator's command lines start from a clean checkout (7.605.00): every script in scripts/workspaces/ (M3's
cut-over and the migration around it) and scripts/retention/ that runs as a script answers ``--help`` from
``voc-datalake/`` with no PYTHONPATH, as the runbooks run it (``.venv/bin/python scripts/workspaces/<x>.py``), never
``ModuleNotFoundError``. The scripts are found by their ``__main__``, so a new one is covered by itself."""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from shared.test.repo_paths import repo_root

#: The folders whose scripts an operator runs by path (the M3 and retention runbooks).
OPERATOR_FOLDERS: tuple[str, ...] = ('scripts/workspaces', 'scripts/retention')

#: A script's own guard, at the start of a line, in either quote.
MAIN_GUARD: re.Pattern[str] = re.compile(r'''^if __name__ == (['"])__main__\1:''', re.MULTILINE)


def operator_scripts() -> list[Path]:
    """Each script in ``OPERATOR_FOLDERS`` that runs as a script, relative to ``voc-datalake/``."""
    root = repo_root()
    return sorted(path.relative_to(root) for folder in OPERATOR_FOLDERS for path in (root / folder).glob('*.py')
                  if MAIN_GUARD.search(path.read_text(encoding='utf-8')))


def test_the_operator_folders_hold_the_scripts_the_runbooks_name():
    """The discovery finds M3's cut-over and a retention script, so the test below cannot pass over nothing."""
    found = {path.as_posix() for path in operator_scripts()}
    assert {'scripts/workspaces/migrate_cutover.py', 'scripts/workspaces/migrate_copy.py',
            'scripts/retention/remove_ttl.py'} <= found


@pytest.mark.parametrize('script', operator_scripts(), ids=lambda path: path.as_posix())
def test_an_operator_script_answers_help_from_a_clean_checkout(script: Path):
    # No PYTHONPATH (the defect), and no way to an AWS account: a script that ever ran past its arguments reaches none.
    env = {name: value for name, value in os.environ.items() if name != 'PYTHONPATH' and not name.startswith('AWS_')}
    env |= {'AWS_CONFIG_FILE': os.devnull, 'AWS_SHARED_CREDENTIALS_FILE': os.devnull,
            'AWS_EC2_METADATA_DISABLED': 'true'}
    done = subprocess.run(  # noqa: S603 (this interpreter, on the repository's own script)
        [sys.executable, script.as_posix(), '--help'], cwd=repo_root(), env=env, capture_output=True,
        text=True, timeout=120, stdin=subprocess.DEVNULL, check=False)
    assert 'ModuleNotFoundError' not in done.stderr, done.stderr[-2000:]
    assert done.returncode == 0, done.stderr[-2000:]
    assert done.stdout.lower().startswith('usage:'), done.stdout[:500]

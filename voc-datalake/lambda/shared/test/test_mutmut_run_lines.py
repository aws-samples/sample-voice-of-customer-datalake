"""scripts/mutmut_run.py's --lines hook under mutmut 3.9 (main's 9fdd31afd, taken with main's 7.07.00 pins)."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / 'scripts' / 'mutmut_run.py'


def _load_mutmut_run() -> ModuleType:
    spec = importlib.util.spec_from_file_location('mutmut_run_lines', SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_limit_mutations_to_answers_only_the_chosen_lines_keyed_the_way_mutmut_reads_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """mutmut 3.9 reads a file's covered lines under the RESOLVED path of its copy in the mutants directory, and
    the stage's `mutants` is a symlink (scripts/mutate-python.sh), so the path resolves to its target; the
    absolute, unresolved key of mutmut 3.8 matched nothing there, and a `--lines` run made no mutant at all."""
    # mutmut 3.9 reads its config once, at import (mutmut/utils/safe_setproctitle.py calls config()), from the cwd:
    # pyproject.toml's [tool.mutmut], else setup.cfg's [mutmut], else a guess of the source paths there (lib/, src/,
    # a folder or .py named after the cwd), which raises where none exists: the repository root, where train 23's
    # landing run found this test red on 2026-12-07. So the test gives its own cwd a config before mutmut is
    # imported, and runs on a fresh config, restored after it.
    from mutmut import configuration

    monkeypatch.chdir(tmp_path)
    (tmp_path / 'setup.cfg').write_text('[mutmut]\nsource_paths=lambda\n', encoding='utf-8')
    monkeypatch.setattr(configuration, '_config', None)
    import mutmut.__main__ as mutmut_main
    from mutmut.code_coverage import get_covered_lines_for_file

    # As scripts/mutate-python.sh builds the stage: `mutants` is a symlink to the copy of the import root.
    copy_root = tmp_path / 'repo' / 'voc-datalake'
    (copy_root / 'lambda' / 'shared').mkdir(parents=True)
    (copy_root / 'lambda' / 'shared' / 'llm_json.py').write_text('', encoding='utf-8')
    (tmp_path / 'mutants').symlink_to(copy_root, target_is_directory=True)
    monkeypatch.setitem(mutmut_main.__dict__, 'gather_coverage', mutmut_main.__dict__['gather_coverage'])

    _load_mutmut_run().limit_mutations_to('lambda/shared/llm_json.py', {3, 4})
    info = mutmut_main.__dict__['gather_coverage'](None, [Path('lambda/shared/llm_json.py'), Path('lambda/other.py')])

    assert get_covered_lines_for_file('lambda/shared/llm_json.py', info.covered_lines) == {3, 4}
    assert get_covered_lines_for_file('lambda/other.py', info.covered_lines) == set()

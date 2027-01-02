"""The images' KB check: every grammar loads and parses with this binding, FTS5 opens, anything else fails it."""
import json
import subprocess
import sys
from pathlib import Path

from engineering.codekb import check
from engineering.codekb.index import grammars
from engineering.codekb.languages import LANGUAGES

KB_PY = Path(__file__).resolve().parents[4] / 'templates' / 'orchestration' / 'images' / 'common' / 'kb' / 'kb.py'


def test_every_grammar_loads_and_parses_its_snippet():
    ok, report = check.run()
    assert report['problems'] == []
    assert ok
    assert report['fts5']
    assert report['languages'] == len(LANGUAGES) == 16


def test_there_is_a_snippet_for_exactly_the_languages():
    assert set(check.SNIPPETS) == {language.name for language in LANGUAGES}


def test_a_grammar_that_does_not_load_fails_the_check(monkeypatch):
    real = grammars.load

    def broken(name):
        if name == 'kotlin':
            raise grammars.GrammarError('kotlin: ValueError: Incompatible Language version')
        return real(name)
    monkeypatch.setattr(check, 'load', broken)
    ok, report = check.run()
    assert not ok
    assert report['problems'] == ['kotlin: ValueError: Incompatible Language version']


def test_the_check_prints_the_installed_versions():
    _ok, report = check.run()
    assert report['versions']['tree-sitter'] == '0.27.0'
    assert 'missing' not in report['versions'].values()


def _kb_py_index(root, out, workers, seed='0'):
    """kb.py index in a fresh interpreter: the lambda root and the installed packages only on its path (never a test
    folder another test put on sys.path, whose modules would shadow the standard library's)."""
    lambda_root = str(Path(__file__).resolve().parents[3])
    packages = [entry for entry in sys.path if entry.endswith('site-packages') or 'site' in Path(entry).name]
    done = subprocess.run([sys.executable, str(KB_PY), 'index', '--repo', str(root), '--out', str(out),
                           '--connection', 'c1', '--branch', 'main', '--commit', 'b' * 40, '--built-at', '1',
                           '--workers', str(workers)], capture_output=True, text=True, check=False,
                          env={'PATH': '/usr/bin:/bin', 'PYTHONPATH': ':'.join([lambda_root, *packages]),
                               'PYTHONHASHSEED': seed})
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout)


def _checkout(root, files):
    from engineering.codekb.test import repo
    repo.checkout(root, files)


def test_kb_py_indexes_a_checkout_and_prints_its_summary(tmp_path):
    _checkout(tmp_path / 'repo', {'a.py': 'def f():\n    return 1\n'})
    out = tmp_path / 'kb' / 'kb.sqlite'
    summary = _kb_py_index(tmp_path / 'repo', out, workers=2)
    assert (summary['status'], summary['counts']['files'], summary['counts']['symbols']) == ('built', 1, 2)
    assert out.is_file()


def test_a_pool_of_workers_writes_the_same_rows_as_one(tmp_path):
    from engineering.codekb.test import repo
    files = repo.manifest('jvm_app')['files']
    one, _ = repo.build(tmp_path / 'one', files, workers=1)   # in this process: the reference
    pool, _ = repo.build(tmp_path / 'pool', files, workers=2)
    assert repo.dump_digest(one) == repo.dump_digest(pool)
    assert repo.rows(pool, "SELECT count(*) FROM files WHERE parse_status = 'ok'") == [(4,)]   # build.gradle: no grammar


def test_two_interpreters_with_different_hash_seeds_write_the_same_rows(tmp_path):
    from engineering.codekb.test import repo
    _checkout(tmp_path / 'repo', repo.manifest('monorepo')['files'])
    first, second = tmp_path / 'a.sqlite', tmp_path / 'b.sqlite'
    _kb_py_index(tmp_path / 'repo', first, workers=2, seed='1')
    _kb_py_index(tmp_path / 'repo', second, workers=2, seed='4242')
    assert repo.dump_digest(first) == repo.dump_digest(second)


def test_kb_py_exits_1_when_the_build_is_refused(tmp_path):
    root = tmp_path / 'repo'
    root.mkdir()   # not a git checkout: the listing fails, the build is refused
    done = subprocess.run([sys.executable, str(KB_PY), 'index', '--repo', str(root), '--out', str(tmp_path / 'kb'),
                           '--connection', 'c1', '--branch', 'main', '--commit', 'b' * 40], capture_output=True,
                          text=True, check=False, env={'PATH': '/usr/bin:/bin', 'PYTHONPATH': ':'.join(
                              [str(Path(__file__).resolve().parents[3]),
                               *[e for e in sys.path if 'site' in Path(e).name]])})
    assert done.returncode == 1
    assert json.loads(done.stdout)['status'] == 'refused'

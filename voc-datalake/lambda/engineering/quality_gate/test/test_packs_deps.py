"""The gate packs' offline install from the dependency caches (8.00.00): the ``deps_cache`` condition, ``{deps}``,
and the shipped packs' dependency steps with and without an entry."""
from __future__ import annotations

from typing import Any

import pytest

from engineering.quality_gate.packs import PackError, RepoView, detect, load_packs, parse_pack, plan
from engineering.quality_gate.test.gate_fakes import PACKS_DIR

PACKS = load_packs(PACKS_DIR)
STORE = '/mnt/voc-cache/deps/' + 'a' * 64 + '/g1488/store'
#: The rust pack's online fetch: it removes cargo's home config only when it is the offline fetch's own (`# voc-deps`).
ONLINE_FETCH = ('f="${CARGO_HOME:-$HOME/.cargo}/config.toml"; if grep -qs \'# voc-deps\' "$f"; then rm -f "$f"; fi; '
                'exec "$@"')


def _repo(files: dict[str, str], cached: frozenset[str] = frozenset()) -> RepoView:
    """An in-memory repository whose lock files in ``cached`` have a usable dependency cache entry."""
    return RepoView(frozenset(files), files.get, lambda path: STORE if path in cached else None)


def _argv(files: dict[str, str], cached: frozenset[str] = frozenset(), **kwargs: Any) -> dict[str, tuple[str, ...]]:
    repo = _repo(files, cached)
    return {c.key: c.argv for c in plan(detect(PACKS, repo), repo, **kwargs).checks}


NPM = {'package.json': '{}', 'package-lock.json': '{}', 'a.ts': ''}


def test_an_npm_lock_file_with_an_entry_installs_offline_from_it() -> None:
    argv = _argv(NPM, frozenset({'package-lock.json'}))['ts.install@.']
    assert argv[:2] == ('sh', '-c')
    assert argv[-2:] == ('sh', STORE)
    assert 'npm ci --offline' in argv[2]
    assert '--ignore-scripts' in argv[2]
    assert 'cp -R "$1/_cacache/."' in argv[2]


def test_without_an_entry_the_registry_install_runs_as_before() -> None:
    assert _argv(NPM)['ts.install@.'] == ('npm', 'ci', '--ignore-scripts', '--no-audit', '--no-fund',
                                          '--registry=https://registry.npmjs.org/')


def test_an_entry_is_looked_up_by_the_roots_own_lock_file() -> None:
    files = {'web/package.json': '{}', 'web/package-lock.json': '{}', 'web/a.ts': '', 'api/package.json': '{}',
             'api/package-lock.json': '{}', 'api/b.ts': ''}
    argv = _argv(files, frozenset({'web/package-lock.json'}))
    assert argv['ts.install@web'][-1] == STORE
    assert argv['ts.install@api'][0] == 'npm'


def test_a_hashed_requirements_file_with_an_entry_installs_from_its_wheels_with_no_index() -> None:
    files = {'requirements.txt': 'a==1 --hash=sha256:' + 'b' * 64, 'a.py': ''}
    argv = _argv(files, frozenset({'requirements.txt'}), python='/py')['py.install@.']
    assert argv == ('/py', '-I', '-m', 'pip', 'install', '--isolated', '--quiet', '--only-binary=:all:', '--no-index',
                    '--find-links', STORE, '--require-hashes', '-r', 'requirements.txt')
    online = _argv(files, python='/py')['py.install@.']
    assert '--index-url' in online
    assert '--no-index' not in online


def test_the_dev_requirements_keep_their_precedence_over_a_cached_requirements_file() -> None:
    files = {'requirements.txt': '', 'requirements-dev.txt': '', 'a.py': ''}
    argv = _argv(files, frozenset({'requirements.txt'}), python='/py')['py.install@.']
    assert argv[-1] == 'requirements-dev.txt'
    assert '--index-url' in argv


def test_a_cargo_lock_with_an_entry_replaces_crates_io_with_its_local_registry_and_fetches_offline() -> None:
    files = {'Cargo.toml': '', 'Cargo.lock': '', 'src/lib.rs': ''}
    argv = _argv(files, frozenset({'Cargo.lock'}))['rust.fetch@.']
    assert argv[-2:] == ('sh', STORE)
    assert 'replace-with = \\"voc-deps\\"' not in argv[2]   # (TOML's escapes are read: plain quotes reach sh)
    assert 'replace-with = "voc-deps"' in argv[2]
    assert 'local-registry = "%s"' in argv[2]
    assert 'fetch --locked --offline' in argv[2]
    assert "build.rustc-wrapper=''" in argv[2]
    # (it marks the config it writes, and never overwrites one of cargo's home it did not write: a developer's own)
    assert "printf '# voc-deps\\n" in argv[2]
    assert '! grep -qs \'# voc-deps\' "$f"; then' in argv[2]
    online = _argv(files)['rust.fetch@.']
    assert online[2] == ONLINE_FETCH
    assert online[-1] == '--locked'
    assert _argv({'Cargo.toml': '', 'src/lib.rs': ''})['rust.fetch@.'][2] == ONLINE_FETCH


def test_the_python_packs_node_tools_install_offline_from_the_lock_files_entry() -> None:
    files = {'requirements.txt': '', 'a.py': '', 'package-lock.json': '{"packages": {"node_modules/pyright": {}}}'}
    assert 'npm ci --offline' in _argv(files, frozenset({'package-lock.json'}), python='/py')['py.node-tools@.'][2]


def test_every_cache_alternative_is_a_setup_steps_and_installs_offline() -> None:
    cached = [(pack.id, step) for pack in PACKS for step in pack.steps
              if any(cond.deps_cache for alt in step.prefer for cond in alt.when)]
    assert sorted(step.id for _pack, step in cached) == ['py.install', 'py.node-tools', 'rust.fetch', 'ts.install']
    for _pack, step in cached:
        assert step.kind == 'setup'
        for alt in step.prefer:
            if any(cond.deps_cache for cond in alt.when):
                words = ' '.join(alt.argv)
                assert '{deps}' in alt.argv
                assert any(flag in words for flag in ('--offline', '--no-index')), step.id


def _manifest(alternative: dict[str, Any], kind: str = 'setup') -> dict[str, Any]:
    return {'schema': 'voc-gate-pack/1', 'id': 'demo', 'name': 'Demo',
            'languages': {'js': {'markers': ['package.json'], 'extensions': ['.js']}},
            'steps': [{'id': 'js.install', 'language': 'js', 'name': 'install', 'kind': kind, 'argv': ['npm', 'ci'],
                       'prefer': [alternative]}]}


@pytest.mark.parametrize(('alternative', 'kind', 'said'), [
    ({'when': [{'file': 'package-lock.json'}], 'argv': ['x', '{deps}']}, 'setup', 'needs exactly one "deps_cache"'),
    ({'when': [{'deps_cache': 'a.lock'}, {'deps_cache': 'b.lock'}], 'argv': ['x', '{deps}']}, 'setup',
     'needs exactly one "deps_cache"'),
    ({'when': [{'deps_cache': 'package-lock.json'}], 'argv': ['x', '{deps}']}, 'test', 'in a setup step'),
    ({'when': [{'deps_cache': 'package-lock.json'}], 'argv': ['npm', 'ci']}, 'setup', 'installs from "{deps}"'),
    ({'when': [{'deps_cache': 'package-lock.json', 'contains': 'x'}], 'argv': ['x', '{deps}']}, 'setup',
     'a "deps_cache" condition takes no'),
    ({'when': [{'deps_cache': '../package-lock.json'}], 'argv': ['x', '{deps}']}, 'setup', 'inside the repository'),
])
def test_a_cache_alternative_off_its_rules_is_refused(alternative: dict[str, Any], kind: str, said: str) -> None:
    with pytest.raises(PackError, match=r'demo\.toml') as raised:
        parse_pack(_manifest(alternative, kind), 'demo.toml')
    assert said in str(raised.value)


def test_a_steps_own_argv_never_names_deps() -> None:
    manifest = _manifest({'when': [{'file': 'x'}], 'argv': ['y']})
    manifest['steps'][0]['argv'] = ['npm', '{deps}']
    with pytest.raises(PackError, match='only an alternative'):
        parse_pack(manifest, 'demo.toml')


def test_a_repository_view_from_a_directory_has_no_cache_unless_given_a_reader(tmp_path: Any) -> None:
    (tmp_path / 'package-lock.json').write_text('{}')
    assert RepoView.from_dir(tmp_path).deps_entry('package-lock.json') is None
    assert RepoView.from_dir(tmp_path, deps_entry=lambda _path: STORE).deps_entry('package-lock.json') == STORE

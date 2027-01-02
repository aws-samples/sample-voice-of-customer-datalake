"""The dependency caches' pure rules (8.00.00): their layout and manifest, the registries' allowlist, the lock files'
parsers. A lock file the caches cannot honour, an artifact without its pinned hash or off a public registry, is
refused whole: the gate then installs online."""
from __future__ import annotations

import base64
import hashlib
import json
from typing import Any

import pytest

from engineering.connectors.cache_layout import (
    MAX_DEPS_FILES,
    EntryFile,
    EntryRefused,
    check_deps_size,
    deps_claim_key,
    deps_lockfile_key,
    deps_manifest,
    deps_ready_key,
    deps_store_key,
)
from engineering.connectors.deps_layout import kind_of, ready_names, usable_until
from engineering.connectors.lockfiles import (
    Artifact,
    CrateIndex,
    Pin,
    index_lines,
    index_path,
    parse,
    wheels_of,
)
from engineering.connectors.registries import REGISTRY_HOSTS, check_url

CONNECTION = 'conn-1'
LOCK = 'a' * 64
NOW = 1_800_000_000.0
GEN = 1488
DAY = 86_400


def _integrity(body: bytes) -> str:
    return 'sha512-' + base64.b64encode(hashlib.sha512(body).digest()).decode()


def _npm(packages: dict[str, Any], version: int = 3) -> bytes:
    return json.dumps({'name': 'app', 'lockfileVersion': version,
                       'packages': {'': {'name': 'app'}, **packages}}).encode()


PAD = b'left-pad tarball'
PAD_URL = 'https://registry.npmjs.org/left-pad/-/left-pad-1.3.0.tgz'


# --- the layout ------------------------------------------------------------------------------------------------------


def test_an_entry_is_one_prefix_per_connection_lock_file_and_generation_beside_the_checkouts() -> None:
    prefix = f'engineering/cache/default/{CONNECTION}/deps/{LOCK}/g{GEN}/'
    assert deps_ready_key(CONNECTION, LOCK, GEN, 'npm') == f'{prefix}READY'
    assert deps_lockfile_key(CONNECTION, LOCK, GEN, 'npm') == f'{prefix}LOCKFILE'
    assert deps_store_key(CONNECTION, LOCK, GEN, 'pypi', 'a-1-py3-none-any.whl') == f'{prefix}store/a-1-py3-none-any.whl'
    assert deps_claim_key(CONNECTION, LOCK, GEN, 'cargo') == {'pk': {'S': 'WS#default#CACHE#conn-1'},
                                                             'sk': {'S': f'DEPS#{LOCK}#G#{GEN}'}}


@pytest.mark.parametrize(('connection', 'lockfile', 'generation', 'kind', 'said'), [
    ('Conn', LOCK, GEN, 'npm', 'connection'), (CONNECTION, 'A' * 64, GEN, 'npm', 'sha256'),
    (CONNECTION, 'a' * 63, GEN, 'npm', 'sha256'), (CONNECTION, '../' + 'a' * 61, GEN, 'npm', 'sha256'),
    (CONNECTION, LOCK, -1, 'npm', 'generation'), (CONNECTION, LOCK, GEN, 'maven', 'dependency cache is one of'),
])
def test_an_entry_off_its_shape_is_refused(connection: str, lockfile: str, generation: int, kind: str,
                                          said: str) -> None:
    with pytest.raises(EntryRefused, match=said):
        deps_ready_key(connection, lockfile, generation, kind)


@pytest.mark.parametrize('path', ['', '/etc/passwd', '../READY', 'index/../../x', 'a//b', '.hidden', 'a b', 'a\\b'])
def test_an_artifact_never_leaves_the_entrys_store(path: str) -> None:
    with pytest.raises(EntryRefused, match='plain path'):
        deps_store_key(CONNECTION, LOCK, GEN, 'npm', path)


def test_the_manifest_lists_every_file_with_its_hash_and_says_until_when_it_is_used() -> None:
    body = deps_manifest(CONNECTION, LOCK, GEN, 'pypi', [EntryFile('b.whl', 2, 'b' * 64),
                                                         EntryFile('a.whl', 1, 'c' * 64)], NOW)
    assert json.loads(body) == {
        'format': 1, 'connection': CONNECTION, 'lockfile': LOCK, 'kind': 'pypi', 'generation': GEN, 'bytes': 3,
        'files': [{'path': 'store/a.whl', 'size': 1, 'sha256': 'c' * 64},
                  {'path': 'store/b.whl', 'size': 2, 'sha256': 'b' * 64}],
        'written_at': '2027-01-15T08:00:00Z', 'usable_until': usable_until(NOW)}
    assert usable_until(NOW) == '2027-02-12T08:00:00Z'


@pytest.mark.parametrize(('age_days', 'usable'), [(0, True), (27.99, True), (28, False), (40, False)])
def test_the_reader_takes_an_entry_of_its_lock_file_and_kind_under_28_days_old(age_days: float, usable: bool) -> None:
    body = deps_manifest(CONNECTION, LOCK, GEN, 'npm', [], NOW)
    assert ready_names(body, LOCK, 'npm', NOW + age_days * DAY) is usable


def test_the_reader_takes_no_manifest_of_another_lock_file_kind_or_format() -> None:
    body = deps_manifest(CONNECTION, LOCK, GEN, 'npm', [], NOW)
    assert not ready_names(body, 'b' * 64, 'npm', NOW)
    assert not ready_names(body, LOCK, 'cargo', NOW)
    assert not ready_names(b'not json', LOCK, 'npm', NOW)
    assert not ready_names(json.dumps({**json.loads(body), 'format': 2}).encode(), LOCK, 'npm', NOW)
    assert not ready_names(json.dumps({**json.loads(body), 'usable_until': 'soon'}).encode(), LOCK, 'npm', NOW)


def test_the_caps_count_files_and_bytes() -> None:
    assert check_deps_size([EntryFile('a', 5, '')]) == 5
    with pytest.raises(EntryRefused, match=f'more than {MAX_DEPS_FILES} artifacts'):
        check_deps_size([EntryFile(str(i), 1, '') for i in range(MAX_DEPS_FILES + 1)])
    with pytest.raises(EntryRefused, match='over the dependency cache\'s cap'):
        check_deps_size([EntryFile('a', 3 * 1024 ** 3, '')])


@pytest.mark.parametrize(('path', 'kind'), [
    ('package-lock.json', 'npm'), ('web/package-lock.json', 'npm'), ('requirements.txt', 'pypi'),
    ('svc/requirements-dev.txt', 'pypi'), ('Cargo.lock', 'cargo'), ('pnpm-lock.yaml', None), ('poetry.lock', None),
    ('package.json', None), ('Cargo.lock.bak', None),
])
def test_only_the_lock_files_the_gate_installs_from_make_entries(path: str, kind: str | None) -> None:
    assert kind_of(path) == kind


# --- the registries' allowlist ---------------------------------------------------------------------------------------


def test_the_allowlist_is_the_public_registries_only() -> None:
    assert {'registry.npmjs.org', 'pypi.org', 'files.pythonhosted.org', 'index.crates.io',
                              'static.crates.io', 'proxy.golang.org', 'repo1.maven.org', 'repo.maven.apache.org'} == REGISTRY_HOSTS
    assert check_url(PAD_URL) == ('registry.npmjs.org', '/left-pad/-/left-pad-1.3.0.tgz')
    assert check_url('https://pypi.org/pypi/a/1/json?x=1') == ('pypi.org', '/pypi/a/1/json?x=1')


@pytest.mark.parametrize('url', [
    'http://registry.npmjs.org/a.tgz', 'https://registry.npmjs.org.evil.example/a.tgz', 'https://evil.example/a.tgz',
    'https://user:pass@registry.npmjs.org/a.tgz', 'https://registry.npmjs.org:8443/a.tgz',
    'https://registry.npmjs.org/a.tgz#x', 'file:///etc/passwd', 'git+https://registry.npmjs.org/a',
    'https://registry.npmjs.org/a b.tgz', 'https://[::1]/a', 'https://registry.yarnpkg.com/a.tgz', 'packages/web',
])
def test_a_url_off_the_allowlist_is_refused_before_any_connection(url: str) -> None:
    with pytest.raises(EntryRefused):
        check_url(url)


# --- npm -------------------------------------------------------------------------------------------------------------


def test_an_npm_lock_file_names_each_installed_tarball_by_its_url_and_sha512() -> None:
    digest = hashlib.sha512(PAD).hexdigest()
    wanted = parse('npm', _npm({
        'node_modules/left-pad': {'version': '1.3.0', 'resolved': PAD_URL, 'integrity': _integrity(PAD)},
        'node_modules/a/node_modules/left-pad': {'resolved': PAD_URL, 'integrity': _integrity(PAD)},
        'packages/web': {'name': 'web'},
        'node_modules/web': {'resolved': 'packages/web', 'link': True},
        'node_modules/x/node_modules/inner': {'inBundle': True},
    }))
    assert wanted.artifacts == (Artifact(url=PAD_URL, sha512=digest,
                                         path=f'_cacache/content-v2/sha512/{digest[:2]}/{digest[2:4]}/{digest[4:]}'),)


def test_a_package_for_another_platform_is_left_out_as_npm_leaves_it_out() -> None:
    other = {'resolved': 'https://registry.npmjs.org/w/-/w-1.tgz', 'integrity': _integrity(b'w')}
    wanted = parse('npm', _npm({
        'node_modules/left-pad': {'resolved': PAD_URL, 'integrity': _integrity(PAD)},
        'node_modules/@esbuild/win32-x64': {**other, 'os': ['win32'], 'cpu': ['x64']},
        'node_modules/fsevents': {**other, 'os': ['darwin']},
        'node_modules/not-linux': {**other, 'os': ['!linux']},
        'node_modules/@esbuild/linux-arm64': {'resolved': 'https://registry.npmjs.org/l/-/l-1.tgz',
                                              'integrity': _integrity(b'l'), 'os': ['linux'], 'cpu': ['arm64']},
    }))
    assert [artifact.url for artifact in wanted.artifacts] == [PAD_URL, 'https://registry.npmjs.org/l/-/l-1.tgz']


@pytest.mark.parametrize(('entry', 'said'), [
    ({'resolved': PAD_URL}, 'no sha512'),
    ({'resolved': PAD_URL, 'integrity': 'sha1-' + base64.b64encode(b'x' * 20).decode()}, 'no sha512'),
    ({'resolved': PAD_URL, 'integrity': 'sha512-not*base64'}, 'no sha512'),
    ({'integrity': _integrity(PAD)}, 'no URL'),
    ({'resolved': 'git+https://github.com/example-org/pad.git', 'integrity': _integrity(PAD)}, 'public registry'),
    ({'resolved': 'https://registry.yarnpkg.com/pad/-/pad-1.tgz', 'integrity': _integrity(PAD)}, 'public registry'),
])
def test_an_npm_package_without_its_hash_or_off_the_registry_refuses_the_lock_file(entry: dict[str, str],
                                                                                   said: str) -> None:
    with pytest.raises(EntryRefused, match=said):
        parse('npm', _npm({'node_modules/pad': entry}))


@pytest.mark.parametrize('body', [b'{', _npm({}, version=1), json.dumps({'lockfileVersion': 3}).encode(), b'\xff'])
def test_an_npm_lock_file_of_another_shape_is_refused(body: bytes) -> None:
    with pytest.raises(EntryRefused):
        parse('npm', body)


def test_a_lock_file_that_names_nothing_to_download_makes_no_entry() -> None:
    with pytest.raises(EntryRefused, match='names no artifact'):
        parse('npm', _npm({'packages/web': {'name': 'web'}}))


# --- pip -------------------------------------------------------------------------------------------------------------

SHA_A, SHA_B = 'a1' * 32, 'b2' * 32


def test_a_hashed_requirements_file_pins_each_requirement_by_its_sha256s() -> None:
    text = (f'# compiled\n--require-hashes\nRequests[socks]==2.32.3 ; python_version >= "3.8" \\\n'
            f'    --hash=sha256:{SHA_A} \\\n    --hash=sha256:{SHA_B.upper()}\nzope.interface===7.0 '
            f'--hash sha256:{SHA_A}  # a comment\n')
    assert parse('pypi', text.encode()).pins == (Pin('requests', '2.32.3', frozenset({SHA_A, SHA_B})),
                                                Pin('zope-interface', '7.0', frozenset({SHA_A})))
    assert Pin('zope-interface', '7.0+local', frozenset()).metadata_url == \
        'https://pypi.org/pypi/zope-interface/7.0%2Blocal/json'


@pytest.mark.parametrize(('text', 'said'), [
    ('requests==2.32.3\n', 'pins no sha256'),
    (f'requests>=2 --hash=sha256:{SHA_A}\n', 'not pinned'),
    (f'requests @ https://example.org/r.whl --hash=sha256:{SHA_A}\n', 'not pinned'),
    (f'requests==2.* --hash=sha256:{SHA_A}\n', 'not pinned'),
    (f'requests==2.32.3 --hash=md5:{SHA_A[:32]}\n', 'pins no sha256'),
    (f'requests==2.32.3 --hash=sha256:{SHA_A} --hash=sha512:{SHA_A * 2}\n', 'another hash'),
    ('--index-url https://example.org/simple\n', 'an option'),
    ('-r other.txt\n', 'an option'), ('-e .\n', 'an option'), ('--find-links ./wheels\n', 'an option'),
    ('', 'names no artifact'),
])
def test_a_requirements_file_the_cache_cannot_honour_is_refused(text: str, said: str) -> None:
    with pytest.raises(EntryRefused, match=said):
        parse('pypi', text.encode())


def _file(name: str, digest: str, kind: str = 'bdist_wheel') -> dict[str, Any]:
    return {'filename': name, 'url': f'https://files.pythonhosted.org/packages/ab/{name}', 'packagetype': kind,
            'digests': {'sha256': digest}}


def test_the_wheels_kept_are_the_pinned_ones_for_linux_on_arm64_or_any_platform() -> None:
    pin = Pin('demo', '1.0', frozenset({SHA_A, SHA_B}))
    metadata = {'urls': [
        _file('demo-1.0-py3-none-any.whl', SHA_A),
        _file('demo-1.0-cp312-cp312-manylinux_2_17_aarch64.manylinux2014_aarch64.whl', SHA_B),
        _file('demo-1.0-cp312-cp312-manylinux_2_17_x86_64.whl', SHA_B),
        _file('demo-1.0-cp312-cp312-win_amd64.whl', SHA_A),
        _file('demo-1.0-cp312-cp312-musllinux_1_2_aarch64.whl', SHA_A),
        _file('demo-1.0-py2-none-any.whl', SHA_A),
        _file('demo-1.0.tar.gz', SHA_A, 'sdist'),
        _file('demo-1.0-py3-none-any.whl', 'c3' * 32),
        _file('../../evil-1.0-py3-none-any.whl', SHA_A),
    ]}
    assert [artifact.path for artifact in wheels_of(pin, metadata)] == [
        'demo-1.0-py3-none-any.whl', 'demo-1.0-cp312-cp312-manylinux_2_17_aarch64.manylinux2014_aarch64.whl']
    assert wheels_of(pin, {'urls': 'none'}) == []


def test_a_wheel_off_the_registrys_files_host_is_refused() -> None:
    item = {**_file('demo-1.0-py3-none-any.whl', SHA_A), 'url': 'https://evil.example/demo-1.0-py3-none-any.whl'}
    with pytest.raises(EntryRefused, match='public registry'):
        wheels_of(Pin('demo', '1.0', frozenset({SHA_A})), {'urls': [item]})


# --- Cargo -----------------------------------------------------------------------------------------------------------

CHECKSUM = 'c' * 64
CARGO_LOCK = f'''version = 4

[[package]]
name = "app"
version = "0.1.0"

[[package]]
name = "Serde"
version = "1.0.210"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "{CHECKSUM}"

[[package]]
name = "serde"
version = "1.0.100"
source = "sparse+https://index.crates.io/"
checksum = "{'d' * 64}"
'''


def test_a_cargo_lock_names_each_crate_by_its_checksum_and_its_index_file() -> None:
    wanted = parse('cargo', CARGO_LOCK.encode())
    assert wanted.artifacts == (
        Artifact('https://static.crates.io/crates/Serde/Serde-1.0.210.crate', 'Serde-1.0.210.crate', sha256=CHECKSUM),
        Artifact('https://static.crates.io/crates/serde/serde-1.0.100.crate', 'serde-1.0.100.crate', sha256='d' * 64))
    assert wanted.indexes == (CrateIndex('serde', 'index/se/rd/serde', 'https://index.crates.io/se/rd/serde',
                                         {'1.0.210': CHECKSUM, '1.0.100': 'd' * 64}),)


@pytest.mark.parametrize(('name', 'path'), [('a', '1/a'), ('ab', '2/ab'), ('abc', '3/a/abc'), ('Tokio', 'to/ki/tokio')])
def test_a_crates_index_path_is_crates_ios(name: str, path: str) -> None:
    assert index_path(name) == path


@pytest.mark.parametrize(('extra', 'said'), [
    ('source = "git+https://github.com/example-org/x?rev=1#abc"\nchecksum = "' + 'e' * 64 + '"', 'another source'),
    ('source = "registry+https://example.org/index"\nchecksum = "' + 'e' * 64 + '"', 'another source'),
    ('source = "registry+https://github.com/rust-lang/crates.io-index"', 'pins no sha256'),
])
def test_a_crate_of_another_source_or_without_its_checksum_refuses_the_lock_file(extra: str, said: str) -> None:
    with pytest.raises(EntryRefused, match=said):
        parse('cargo', f'{CARGO_LOCK}\n[[package]]\nname = "x"\nversion = "1.0.0"\n{extra}\n'.encode())


def test_a_first_format_cargo_lock_is_refused() -> None:
    with pytest.raises(EntryRefused, match='first format'):
        parse('cargo', b'[[package]]\nname = "a"\nversion = "1.0.0"\n\n[metadata]\n"checksum a" = "x"\n')


def test_the_index_file_keeps_the_locked_versions_with_their_checksum_and_yanked_false() -> None:
    crate = CrateIndex('serde', 'index/se/rd/serde', 'https://index.crates.io/se/rd/serde', {'1.0.210': CHECKSUM})
    lines = [{'name': 'serde', 'vers': '1.0.209', 'cksum': 'f' * 64, 'deps': []},
             {'name': 'serde', 'vers': '1.0.210', 'cksum': CHECKSUM, 'deps': [], 'yanked': True}]
    body = '\n'.join(json.dumps(line) for line in lines).encode() + b'\nnot json\n'
    assert index_lines(crate, body) == (json.dumps({**lines[1], 'yanked': False}, sort_keys=True,
                                                   separators=(',', ':')) + '\n').encode()


def test_an_index_that_lacks_a_locked_version_or_gives_another_checksum_refuses() -> None:
    crate = CrateIndex('serde', 'index/se/rd/serde', 'https://index.crates.io/se/rd/serde', {'1.0.210': CHECKSUM})
    with pytest.raises(EntryRefused, match=r'has no serde 1\.0\.210'):
        index_lines(crate, b'')
    with pytest.raises(EntryRefused, match='another checksum'):
        index_lines(crate, json.dumps({'vers': '1.0.210', 'cksum': 'f' * 64}).encode())

"""The dependency caches' filler (8.00.00, deps_fill.py, deps_store.py): the fill's order, its refusals, its hand-on,
the checkout fill's trigger, and the S3 keys written create-only. Through fakes: no registry, no git."""
from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, BinaryIO

import boto3
import pytest
from moto import mock_aws

from engineering.connectors import cache, deps_fill
from engineering.connectors.cache import FAILED_HOLD_SECONDS, CacheFailed
from engineering.connectors.cache_layout import (
    EntryFile,
    EntryRefused,
    deps_lockfile_key,
    deps_ready_key,
    deps_store_key,
)
from engineering.connectors.deps_fill import MAX_HAND_OVERS, DepsFiller, DepsTrigger, find_lockfiles
from engineering.connectors.deps_store import S3DepsStore, deps_event
from engineering.connectors.lockfiles import Lockfile
from engineering.connectors.registries import DeadlinePassed, Digests, RegistryBusy

CONNECTION = 'conn-1'
NOW = 1_800_000_000.0
GEN = 1488
TARBALL = b'left-pad tarball bytes'
TARBALL_URL = 'https://registry.npmjs.org/left-pad/-/left-pad-1.3.0.tgz'


def _npm_lock(body: bytes = TARBALL, url: str = TARBALL_URL) -> bytes:
    integrity = 'sha512-' + base64.b64encode(hashlib.sha512(body).digest()).decode()
    return json.dumps({'lockfileVersion': 3, 'packages': {
        '': {'name': 'app'}, 'node_modules/left-pad': {'resolved': url, 'integrity': integrity}}}).encode()


def _hash(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


@dataclass
class FakeStore:
    objects: dict[str, bytes] = field(default_factory=dict)
    puts: list[str] = field(default_factory=list)

    def stat(self, key: str) -> EntryFile | None:
        body = self.objects.get(key)
        return None if body is None else EntryFile(key, len(body), _hash(body))

    def read(self, key: str, limit: int) -> bytes | None:
        body = self.objects.get(key)
        if body is not None and len(body) > limit:
            raise EntryRefused('over')
        return body

    def put_file(self, key: str, path: str, sha256: str) -> bool:
        with open(path, 'rb') as stream:
            body = stream.read()
        assert _hash(body) == sha256   # (what S3 checks of each put)
        return self.put_bytes(key, body)

    def put_bytes(self, key: str, body: bytes, content_type: str = '') -> bool:
        del content_type
        self.puts.append(key)
        if key in self.objects:
            return False
        self.objects[key] = body
        return True


@dataclass
class FakeFetcher:
    answers: dict[str, bytes] = field(default_factory=dict)
    raises: dict[str, Exception] = field(default_factory=dict)
    asked: list[str] = field(default_factory=list)

    def download(self, url: str, sink: BinaryIO, *, limit: int, deadline: float) -> Digests:
        del limit, deadline
        self.asked.append(url)
        if url in self.raises:
            raise self.raises[url]
        body = self.answers[url]
        sink.write(body)
        return Digests(len(body), _hash(body), hashlib.sha512(body).hexdigest())


@dataclass
class FakeClaims:
    held: dict[str, tuple[str, float]] = field(default_factory=dict)
    released: list[tuple[str, float]] = field(default_factory=list)

    def take(self, key: dict[str, dict[str, str]], holder: str, now: float) -> float | None:
        other = self.held.get(key['sk']['S'])
        if other is not None and other[1] > now:
            return other[1]
        self.held[key['sk']['S']] = (holder, now + 300)
        return None

    def release(self, key: dict[str, dict[str, str]], holder: str, until: float) -> None:
        if self.held.get(key['sk']['S'], ('', 0.0))[0] == holder:
            self.held[key['sk']['S']] = (holder, until)
            self.released.append((holder, until))


def _filler(store: FakeStore, fetcher: FakeFetcher, claims: FakeClaims | None = None,
            handed: list[Mapping[str, Any]] | None = None, tmp_path: Any = None, **change: Any) -> DepsFiller:
    sink = handed if handed is not None else []
    return DepsFiller(fetcher=fetcher, store=store, claims=claims or FakeClaims(), hand_on=sink.append,
                      clock=lambda: NOW, holder=lambda: 'me', scratch=str(tmp_path), **change)


def _stashed(lock: bytes, kind: str = 'npm') -> tuple[FakeStore, str]:
    digest = _hash(lock)
    return FakeStore({deps_lockfile_key(CONNECTION, digest, GEN, kind): lock}), digest


# --- the fill --------------------------------------------------------------------------------------------------------


def test_a_fill_downloads_each_pinned_artifact_stores_it_by_its_hash_then_writes_ready_last(tmp_path: Any) -> None:
    store, digest = _stashed(_npm_lock())
    fetcher = FakeFetcher({TARBALL_URL: TARBALL})
    assert _filler(store, fetcher, tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'npm') == 'filled'
    sha512 = hashlib.sha512(TARBALL).hexdigest()
    path = f'_cacache/content-v2/sha512/{sha512[:2]}/{sha512[2:4]}/{sha512[4:]}'
    assert store.objects[deps_store_key(CONNECTION, digest, GEN, 'npm', path)] == TARBALL
    ready = deps_ready_key(CONNECTION, digest, GEN, 'npm')
    assert store.puts[-1] == ready
    manifest = json.loads(store.objects[ready])
    assert (manifest['lockfile'], manifest['kind'], manifest['bytes']) == (digest, 'npm', len(TARBALL))
    assert manifest['files'] == [{'path': f'store/{path}', 'size': len(TARBALL), 'sha256': _hash(TARBALL)}]
    assert fetcher.asked == [TARBALL_URL]


def test_an_entry_already_ready_or_refused_is_left_as_it_is(tmp_path: Any) -> None:
    store, digest = _stashed(_npm_lock())
    store.objects[deps_ready_key(CONNECTION, digest, GEN, 'npm')] = b'{}'
    fetcher = FakeFetcher()
    assert _filler(store, fetcher, tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'npm') == 'ready'
    refused_store, refused_digest = _stashed(_npm_lock())
    refused_store.objects[f'engineering/cache/{CONNECTION}/deps/{refused_digest}/g{GEN}/REFUSED'] = b'why'
    assert _filler(refused_store, fetcher, tmp_path=tmp_path).fill(CONNECTION, refused_digest, GEN, 'npm') == 'refused'
    assert fetcher.asked == []


def test_another_fill_holding_the_claim_makes_this_one_busy(tmp_path: Any) -> None:
    store, digest = _stashed(_npm_lock())
    claims = FakeClaims({f'DEPS#{digest}#G#{GEN}': ('other', NOW + 100)})
    assert _filler(store, FakeFetcher(), claims, tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'npm') == 'busy'


def test_bytes_that_are_not_the_pinned_hash_refuse_the_entry_for_its_generation(tmp_path: Any) -> None:
    store, digest = _stashed(_npm_lock())
    fetcher = FakeFetcher({TARBALL_URL: b'something else'})
    assert _filler(store, fetcher, tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'npm') == 'refused'
    refused = f'engineering/cache/{CONNECTION}/deps/{digest}/g{GEN}/REFUSED'
    assert b'not the hash its lock file pins' in store.objects[refused]
    assert deps_ready_key(CONNECTION, digest, GEN, 'npm') not in store.objects
    assert not any('/store/' in key for key in store.objects)


def test_a_stashed_lock_file_that_is_not_the_one_its_hash_names_is_refused(tmp_path: Any) -> None:
    store, digest = _stashed(_npm_lock())
    store.objects[deps_lockfile_key(CONNECTION, digest, GEN, 'npm')] = _npm_lock(b'other')
    assert _filler(store, FakeFetcher(), tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'npm') == 'refused'


def test_a_fill_out_of_time_hands_itself_on_and_the_next_keeps_what_was_stored(tmp_path: Any) -> None:
    store, digest = _stashed(_npm_lock())
    fetcher, handed, claims = FakeFetcher({TARBALL_URL: TARBALL}), list[Mapping[str, Any]](), FakeClaims()
    late = _filler(store, fetcher, claims, handed, tmp_path, deadline_seconds=10)
    assert late.fill(CONNECTION, digest, GEN, 'npm') == 'handed_on'
    assert handed == [deps_event(CONNECTION, digest, GEN, 'npm', 1)]
    assert claims.released == [('me', NOW)]   # (freed before the hand-on: the next fill takes it)
    assert fetcher.asked == []
    assert _filler(store, fetcher, claims, tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'npm', hand_overs=1) \
        == 'filled'
    assert _filler(store, fetcher, tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'npm') == 'ready'
    assert fetcher.asked == [TARBALL_URL]


def test_a_fill_handed_on_too_often_fails_and_one_past_the_cap_is_refused(tmp_path: Any) -> None:
    store, digest = _stashed(_npm_lock())
    late = _filler(store, FakeFetcher({TARBALL_URL: TARBALL}), tmp_path=tmp_path, deadline_seconds=10)
    with pytest.raises(CacheFailed, match='did not finish'):
        late.fill(CONNECTION, digest, GEN, 'npm', hand_overs=MAX_HAND_OVERS)
    with pytest.raises(EntryRefused, match='handed on at most'):
        late.fill(CONNECTION, digest, GEN, 'npm', hand_overs=MAX_HAND_OVERS + 1)


def test_a_deadline_during_a_download_hands_on_and_a_registry_outage_holds_the_claim(tmp_path: Any) -> None:
    store, digest = _stashed(_npm_lock())
    handed = list[Mapping[str, Any]]()
    passed = FakeFetcher({TARBALL_URL: TARBALL}, raises={TARBALL_URL: DeadlinePassed('late')})
    assert _filler(store, passed, handed=handed, tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'npm') == 'handed_on'
    claims = FakeClaims()
    down = FakeFetcher(raises={TARBALL_URL: RegistryBusy('registry.npmjs.org answered 503')})
    with pytest.raises(CacheFailed, match='503'):
        _filler(store, down, claims, tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'npm')
    assert claims.released == [('me', NOW + FAILED_HOLD_SECONDS)]


def test_a_generation_not_the_current_one_is_refused(tmp_path: Any) -> None:
    store, digest = _stashed(_npm_lock())
    with pytest.raises(EntryRefused, match='current one'):
        _filler(store, FakeFetcher(), tmp_path=tmp_path).fill(CONNECTION, digest, GEN - 2, 'npm')


SHA_WHEEL = _hash(b'wheel bytes')
WHEEL = 'demo-1.0-py3-none-any.whl'
WHEEL_URL = f'https://files.pythonhosted.org/packages/ab/{WHEEL}'


def test_a_requirements_file_is_filled_from_pypis_file_list_of_each_pinned_version(tmp_path: Any) -> None:
    store, digest = _stashed(f'demo==1.0 --hash=sha256:{SHA_WHEEL}\n'.encode(), 'pypi')
    metadata = {'urls': [{'filename': WHEEL, 'url': WHEEL_URL, 'packagetype': 'bdist_wheel',
                          'digests': {'sha256': SHA_WHEEL}}]}
    fetcher = FakeFetcher({'https://pypi.org/pypi/demo/1.0/json': json.dumps(metadata).encode(),
                           WHEEL_URL: b'wheel bytes'})
    assert _filler(store, fetcher, tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'pypi') == 'filled'
    assert store.objects[deps_store_key(CONNECTION, digest, GEN, 'pypi', WHEEL)] == b'wheel bytes'


CRATE = b'crate bytes'
CARGO_LOCK = (f'version = 4\n\n[[package]]\nname = "serde"\nversion = "1.0.210"\n'
              f'source = "registry+https://github.com/rust-lang/crates.io-index"\nchecksum = "{_hash(CRATE)}"\n').encode()


def test_a_cargo_lock_is_filled_as_a_local_registry_of_its_crates_and_their_index_lines(tmp_path: Any) -> None:
    store, digest = _stashed(CARGO_LOCK, 'cargo')
    line = json.dumps({'name': 'serde', 'vers': '1.0.210', 'cksum': _hash(CRATE), 'deps': []})
    fetcher = FakeFetcher({'https://index.crates.io/se/rd/serde': f'{line}\n'.encode(),
                           'https://static.crates.io/crates/serde/serde-1.0.210.crate': CRATE})
    assert _filler(store, fetcher, tmp_path=tmp_path).fill(CONNECTION, digest, GEN, 'cargo') == 'filled'
    assert store.objects[deps_store_key(CONNECTION, digest, GEN, 'cargo', 'serde-1.0.210.crate')] == CRATE
    index = store.objects[deps_store_key(CONNECTION, digest, GEN, 'cargo', 'index/se/rd/serde')]
    assert json.loads(index) == {'name': 'serde', 'vers': '1.0.210', 'cksum': _hash(CRATE), 'deps': [], 'yanked': False}


# --- the trigger and the discovery ---------------------------------------------------------------------------------


def test_the_trigger_stashes_each_lock_file_once_and_starts_its_fill_unless_its_entry_is_ready() -> None:
    store, handed = FakeStore(), list[Mapping[str, Any]]()
    lock, ready_lock = _npm_lock(), _npm_lock(b'ready')
    store.objects[deps_ready_key(CONNECTION, _hash(ready_lock), GEN, 'npm')] = b'{}'
    found = [Lockfile('package-lock.json', 'npm', lock), Lockfile('web/package-lock.json', 'npm', lock),
             Lockfile('api/package-lock.json', 'npm', ready_lock)]
    assert DepsTrigger(store, handed.append)(CONNECTION, GEN, found) == 1
    assert store.objects[deps_lockfile_key(CONNECTION, _hash(lock), GEN, 'npm')] == lock
    assert handed == [deps_event(CONNECTION, _hash(lock), GEN, 'npm')]


@dataclass
class FakeGitReader:
    blobs: dict[str, bytes]
    listing: bytes
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def read(self, args: Sequence[str], *, env: Mapping[str, str], timeout: float, limit: int) -> bytes:
        del env, timeout, limit
        self.calls.append(tuple(args))
        return self.listing if 'ls-tree' in args else self.blobs[args[-1]]


def _entry(path: str, oid: str, size: int, kind: str = 'blob') -> bytes:
    return f'100644 {kind} {oid} {size:>7}\t{path}'.encode()


def test_the_lock_files_are_found_in_the_bare_repository_by_reading_objects_only() -> None:
    lock, unhashed = _npm_lock(), b'requests==2.0\n'
    oids = {'a' * 40: lock, 'b' * 40: unhashed, 'c' * 40: lock}
    listing = b'\0'.join([
        _entry('web/package-lock.json', 'a' * 40, len(lock)), _entry('requirements.txt', 'b' * 40, len(unhashed)),
        _entry('node_modules/x/package-lock.json', 'c' * 40, len(lock)), _entry('src/main.rs', 'd' * 40, 9),
        _entry('package-lock.json', 'e' * 40, 0, 'commit'), _entry('empty/Cargo.lock', 'f' * 40, 0)]) + b'\0'
    git = FakeGitReader(oids, listing)
    found = find_lockfiles(git, '/work/w/repo.git', 'c' * 40, {'HOME': '/work/w'})
    assert found == [Lockfile('web/package-lock.json', 'npm', lock)]   # (the unhashed requirements: refused)
    assert git.calls[0] == ('--git-dir=/work/w/repo.git', 'ls-tree', '-r', '-l', '-z', '--full-tree', 'c' * 40)
    assert {call[1] for call in git.calls} == {'ls-tree', 'cat-file'}


# --- the checkout fill's hand-on -----------------------------------------------------------------------------------


@dataclass
class Recorder:
    calls: list[tuple[Any, ...]] = field(default_factory=list)
    fail: bool = False

    def lockfiles(self, repository: str, commit: str, env: Mapping[str, str]) -> list[Lockfile]:
        self.calls.append(('lockfiles', repository.endswith('/repo.git'), commit, env.get('GIT_CONFIG_NOSYSTEM')))
        if self.fail:
            raise CacheFailed('boom')
        return [Lockfile('package-lock.json', 'npm', _npm_lock())]

    def deps(self, connection: str, generation: int, found: Sequence[Lockfile]) -> int:
        self.calls.append(('deps', connection, generation, len(found)))
        return len(found)


def test_a_checkout_fill_that_made_its_entry_hands_on_its_lock_files_after_ready(tmp_path: Any) -> None:
    from engineering.connectors.test.test_cache import COMMIT, READY, filler
    from engineering.connectors.test.test_cache import FakeStore as CheckoutStore

    store, recorder = CheckoutStore(), Recorder()
    made = filler(tmp_path, store=store, lockfiles=recorder.lockfiles, deps=recorder.deps)
    assert made.fill(CONNECTION, COMMIT, GEN) == 'filled'
    assert store.order[-1] == READY
    assert recorder.calls == [('lockfiles', True, COMMIT, '1'), ('deps', CONNECTION, GEN, 1)]
    again = Recorder()
    assert filler(tmp_path, store=store, lockfiles=again.lockfiles, deps=again.deps).fill(CONNECTION, COMMIT, GEN) \
        == 'ready'
    assert again.calls == []   # (an entry already there: its commit's lock files were handed on when it was made)


def test_the_hand_on_never_fails_the_checkout_and_needs_time_left(tmp_path: Any) -> None:
    from engineering.connectors.test.test_cache import COMMIT, filler

    failing = Recorder(fail=True)
    assert filler(tmp_path, lockfiles=failing.lockfiles, deps=failing.deps).fill(CONNECTION, COMMIT, GEN) == 'filled'
    hurried = Recorder()
    short = filler(tmp_path, lockfiles=hurried.lockfiles, deps=hurried.deps)
    # (the fill's deadline, NOW + its seconds, closer than the reserve: the hand-on is skipped, said in the log)
    short._hand_on_dependencies(str(tmp_path / 'repo.git'), CONNECTION, COMMIT, GEN, str(tmp_path),
                                NOW + cache.DEPS_DISCOVERY_RESERVE_SECONDS - 1)
    assert hurried.calls == []


def test_the_cache_function_routes_a_dependency_event_to_the_dependency_fill(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[Any, ...]] = []

    class Filler:
        @staticmethod
        def clock() -> float:
            return NOW

        @staticmethod
        def fill(*args: Any, **kwargs: Any) -> str:
            seen.append((*args, kwargs['hand_overs']))
            return 'filled'

    monkeypatch.setattr(deps_fill, '_filler', Filler)
    event = deps_event(CONNECTION, 'a' * 64, GEN, 'npm', 2)
    assert cache.lambda_handler(event, None)['status'] == 'filled'
    assert seen == [(CONNECTION, 'a' * 64, GEN, 'npm', 2)]
    with pytest.raises(EntryRefused, match='whole number'):
        cache.lambda_handler({**event, 'generation': '1488'}, None)


# --- the S3 keys -----------------------------------------------------------------------------------------------------


@mock_aws
def test_the_store_writes_create_only_with_the_sha256_and_reads_a_missing_key_as_absent(tmp_path: Any) -> None:
    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket='voc-raw-test')
    store = S3DepsStore(s3, 'voc-raw-test')
    key = deps_store_key(CONNECTION, 'a' * 64, GEN, 'npm', 'x.tgz')
    assert store.stat(key) is None
    assert store.read(key, 10) is None
    assert store.put_bytes(key, b'tarball') is True
    assert store.put_bytes(key, b'tarball') is False   # (412: the key holds the same bytes)
    assert store.stat(key) is not None
    assert store.read(key, 10) == b'tarball'
    with pytest.raises(EntryRefused):
        store.read(key, 3)
    path = tmp_path / 'artifact'
    path.write_bytes(b'artifact')
    other = deps_store_key(CONNECTION, 'a' * 64, GEN, 'npm', 'y.tgz')
    assert store.put_file(other, str(path), _hash(b'artifact')) is True
    assert s3.get_object(Bucket='voc-raw-test', Key=other)['Body'].read() == b'artifact'


def test_every_put_is_create_only_with_its_sha256_and_a_stat_reads_s3s_checksum_back() -> None:
    sent: list[dict[str, Any]] = []
    checksum = base64.b64encode(hashlib.sha256(b'tarball').digest()).decode()

    class Recording:
        def put_object(self, **kwargs: Any) -> None:
            sent.append({key: value for key, value in kwargs.items() if key != 'Body'})

        def head_object(self, **kwargs: Any) -> dict[str, Any]:
            assert kwargs['ChecksumMode'] == 'ENABLED'
            return {'ContentLength': 7, 'ChecksumSHA256': checksum}

    store = S3DepsStore(Recording(), 'voc-raw-test')
    store.put_bytes('k', b'tarball', 'application/json')
    assert sent == [{'Bucket': 'voc-raw-test', 'Key': 'k', 'IfNoneMatch': '*', 'ContentType': 'application/json',
                     'ChecksumAlgorithm': 'SHA256', 'ChecksumSHA256': checksum}]
    assert store.stat('k') == EntryFile('k', 7, _hash(b'tarball'))

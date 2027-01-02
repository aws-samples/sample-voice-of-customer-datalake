"""What a lock file asks the dependency caches for (docs/autonomous-engineering.md, "The dependency caches").

The filler parses a lock file as data and never runs anything of the repository: no install, no build script, no
resolver. Every artifact it may download is pinned by the lock file to a URL (or a name and version that make one on
a public registry) and to an integrity hash; one without a hash, of another source (a git dependency, a path outside
the public registries, another registry), or on a URL ``registries.check_url`` refuses makes the whole lock file
refused (``EntryRefused``), and the gate then installs online as without a cache. Per kind (``deps_layout``):

- ``npm``: ``package-lock.json`` of lockfileVersion 2 or 3, every installed package's ``resolved`` URL on npm's
  registry and its ``integrity`` sha512; workspace links and bundled packages come with their parents, and a package
  for another platform (its ``os`` and ``cpu``: the sandbox is Linux on arm64) is left out, as npm leaves it out;
- ``pypi``: a requirements file whose every requirement is ``name==version`` with at least one ``--hash=sha256:``;
  its wheels are found in PyPI's file list of that version (``wheels_of``: those whose sha256 is pinned, for Linux
  on arm64 or any platform), since a requirements file names no URL;
- ``cargo``: ``Cargo.lock`` with inline checksums (format 2 and later), every package from crates.io with its
  sha256; its index lines are read from the sparse index and kept only for the locked versions, each checked to carry
  the lock file's checksum (``index_lines``).
"""
from __future__ import annotations

import base64
import binascii
import json
import re
import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Final
from urllib.parse import quote

from engineering.connectors.cache_layout import MAX_DEPS_FILES, EntryRefused
from engineering.connectors.deps_layout import LOCKFILE_HASH_RE
from engineering.connectors.registries import check_url
from engineering.connectors.transport import dig

#: The sandbox the gate's install runs in: Linux on arm64 (AgentCore's runtime).
NPM_OS: Final = 'linux'
NPM_CPU: Final = 'arm64'
#: A Cargo.lock's sources of crates.io (the git index's name, which Cargo keeps for the sparse protocol too, and the
#: sparse name a lock file written with an explicit sparse registry holds).
CRATES_IO_SOURCES: Final = frozenset({'registry+https://github.com/rust-lang/crates.io-index',
                                      'sparse+https://index.crates.io/'})
CRATE_FILES: Final = 'https://static.crates.io/crates/'
CRATES_INDEX: Final = 'https://index.crates.io/'
PYPI_JSON: Final = 'https://pypi.org/pypi/'
_HEX64: Final = LOCKFILE_HASH_RE
_CRATE_NAME: Final = re.compile(r'[A-Za-z0-9_-]{1,64}\Z')
_CRATE_VERSION: Final = re.compile(r'[0-9A-Za-z.+-]{1,64}\Z')
#: ``name[extras]==version`` (``===`` too), an environment marker after ``;`` allowed (pip judges it at install).
_REQUIREMENT: Final = re.compile(
    r'(?P<name>[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)\s*(?:\[[A-Za-z0-9._,\s-]*\])?\s*'
    r'===?\s*(?P<version>[A-Za-z0-9.!+_-]{1,64})\s*(?:;.*)?\Z')
_HASH: Final = re.compile(r'--hash[=\s]+(?P<algorithm>[A-Za-z0-9]+):(?P<digest>[0-9A-Fa-f]+)')
#: The only option line a hashed requirements file may hold: the rest name an index, a link, another file or a build.
_ALLOWED_OPTIONS: Final = frozenset({'--require-hashes'})
#: A wheel's file name (PEP 427), and what is safe as a file name in the store.
_WHEEL: Final = re.compile(r'[A-Za-z0-9_.+]+-[A-Za-z0-9_.+!]+(?:-\d[A-Za-z0-9_.]*)?-(?P<python>[A-Za-z0-9_.]+)-'
                           r'(?P<abi>[A-Za-z0-9_.]+)-(?P<platform>[A-Za-z0-9_.]+)\.whl\Z')


@dataclass(frozen=True)
class Lockfile:
    """A lock file as the commit holds it: its path in the repository, its entry kind and its bytes."""

    path: str
    kind: str
    body: bytes


@dataclass(frozen=True)
class Artifact:
    """One file of an entry's store: where it is downloaded from, its path under ``store/`` and the hash its lock
    file pins (sha256 or sha512, lower-case hex; one of them at least)."""

    url: str
    path: str
    sha256: str = ''
    sha512: str = ''


@dataclass(frozen=True)
class Pin:
    """A pinned requirement of a requirements file: its normalised name, its version and the sha256s it allows."""

    name: str
    version: str
    sha256s: frozenset[str]

    @property
    def metadata_url(self) -> str:
        """PyPI's JSON of this version: its files, with their sha256."""
        return f'{PYPI_JSON}{quote(self.name)}/{quote(self.version)}/json'


@dataclass(frozen=True)
class CrateIndex:
    """One crate's index file in the local registry: its path under ``store/`` (``index/<path>``), the sparse
    index's URL of it, and the locked versions with their checksums."""

    name: str
    path: str
    url: str
    versions: Mapping[str, str]


@dataclass(frozen=True)
class Wanted:
    """What one lock file asks for: the artifacts pinned by URL, the requirements to find in PyPI's file lists and the
    crates' index files to read."""

    artifacts: tuple[Artifact, ...] = ()
    pins: tuple[Pin, ...] = ()
    indexes: tuple[CrateIndex, ...] = ()


def parse(kind: str, body: bytes) -> Wanted:
    """What the lock file ``body`` of ``kind`` asks for, or ``EntryRefused`` in words saying why the cache cannot
    honour it."""
    try:
        text = body.decode('utf-8')
    except UnicodeDecodeError:
        raise EntryRefused('the lock file is not UTF-8 text') from None
    parsers = {'npm': _npm, 'pypi': _pypi, 'cargo': _cargo}
    if kind not in parsers:
        raise EntryRefused(f'a dependency cache is one of {sorted(parsers)}')
    wanted = parsers[kind](text)
    if len(wanted.artifacts) + len(wanted.pins) + len(wanted.indexes) > MAX_DEPS_FILES:
        raise EntryRefused(f'the lock file names more than {MAX_DEPS_FILES} artifacts')
    if not (wanted.artifacts or wanted.pins):
        raise EntryRefused('the lock file names no artifact of a public registry')
    return wanted


# --- npm -------------------------------------------------------------------------------------------------------------


def _npm(text: str) -> Wanted:
    try:
        data = json.loads(text)
    except ValueError:
        raise EntryRefused('the package-lock.json is not JSON') from None
    version = data.get('lockfileVersion') if isinstance(data, dict) else None
    packages = data.get('packages') if isinstance(data, dict) else None
    if not isinstance(version, int) or isinstance(version, bool) or version < 2 or not isinstance(packages, dict):
        raise EntryRefused('the package-lock.json is not of lockfileVersion 2 or 3 (with its "packages")')
    found: dict[str, Artifact] = {}
    for key, entry in packages.items():
        if not _installed(str(key), entry) or not _fits(entry.get('os'), NPM_OS) or not _fits(entry.get('cpu'), NPM_CPU):
            continue
        resolved, digest = entry.get('resolved'), _sha512(entry.get('integrity'))
        if not isinstance(resolved, str) or not resolved:
            raise EntryRefused(f'the package-lock.json names no URL for {str(key)[:200]}')
        if digest is None:
            raise EntryRefused(f'the package-lock.json pins no sha512 integrity for {str(key)[:200]}')
        check_url(resolved)
        path = f'_cacache/content-v2/sha512/{digest[:2]}/{digest[2:4]}/{digest[4:]}'
        found.setdefault(path, Artifact(url=resolved, path=path, sha512=digest))
    return Wanted(artifacts=tuple(found.values()))


def _installed(key: str, entry: object) -> bool:
    """A package npm downloads: one under a ``node_modules`` directory that is neither a link (a workspace's own
    package) nor bundled inside its parent's tarball."""
    if not isinstance(entry, dict) or not (key.startswith('node_modules/') or '/node_modules/' in key):
        return False
    return entry.get('link') is not True and entry.get('inBundle') is not True


def _fits(values: object, wanted: str) -> bool:
    """Whether a package's ``os`` or ``cpu`` list lets ``wanted`` install it (``!name`` excludes): no list, yes."""
    if not isinstance(values, list):
        return True
    names = [value for value in values if isinstance(value, str)]
    if f'!{wanted}' in names:
        return False
    allowed = [name for name in names if not name.startswith('!')]
    return not allowed or wanted in allowed


def _sha512(integrity: object) -> str | None:
    """The sha512 of an npm integrity string (several hashes may be listed, space-separated), as hex."""
    if not isinstance(integrity, str):
        return None
    for part in integrity.split():
        algorithm, _, encoded = part.partition('-')
        if algorithm != 'sha512':
            continue
        try:
            raw = base64.b64decode(encoded.split('?', 1)[0], validate=True)
        except (binascii.Error, ValueError):
            return None
        return raw.hex() if len(raw) == 64 else None
    return None


# --- pip -------------------------------------------------------------------------------------------------------------


def _pypi(text: str) -> Wanted:
    pins: dict[tuple[str, str], Pin] = {}
    for line in _logical_lines(text):
        hashes = list(_HASH.finditer(line))
        requirement = _HASH.sub('', line).strip()
        if requirement.startswith('-'):
            option = requirement.split()[0].split('=', 1)[0]
            if option not in _ALLOWED_OPTIONS or hashes:
                raise EntryRefused(f'the requirements file holds an option the cache cannot honour ({option[:40]})')
            continue
        match = _REQUIREMENT.match(requirement)
        if match is None:
            raise EntryRefused(f'a requirement is not pinned to one version (name==version): {requirement[:120]}')
        sha256s = frozenset(found['digest'].lower() for found in hashes if found['algorithm'].lower() == 'sha256')
        if not sha256s or any(found['algorithm'].lower() != 'sha256' for found in hashes):
            raise EntryRefused(f'a requirement pins no sha256, or another hash only: {requirement[:120]}')
        name = re.sub(r'[-_.]+', '-', match['name']).lower()
        key = (name, match['version'])
        pins[key] = Pin(name, match['version'], sha256s | (pins[key].sha256s if key in pins else frozenset()))
    return Wanted(pins=tuple(pins.values()))


def _logical_lines(text: str) -> Iterable[str]:
    """The file's lines with continuations joined and comments (``#`` at a line's start or after a space) cut."""
    joined = re.sub(r'\\\r?\n', ' ', text)
    for raw in joined.splitlines():
        line = re.split(r'(?:^|\s)#', raw, maxsplit=1)[0].strip()
        if line:
            yield line


def wheels_of(pin: Pin, metadata: object) -> list[Artifact]:
    """The wheels of ``pin`` in PyPI's JSON of its version (``metadata``) that the store keeps: a sha256 the pin allows,
    a file name of a wheel's shape, for Linux on arm64 or any platform, of Python 3. Nothing for a pin with only other
    platforms' wheels (pip leaves it out by its marker, or fails offline as it would online, wheels only)."""
    files = metadata.get('urls') if isinstance(metadata, dict) else None
    kept: dict[str, Artifact] = {}
    for item in files if isinstance(files, list) else []:
        digest = dig(item, 'digests', 'sha256')
        name, url = dig(item, 'filename'), dig(item, 'url')
        if dig(item, 'packagetype') != 'bdist_wheel' or not isinstance(digest, str) or digest.lower() not in pin.sha256s:
            continue
        if not isinstance(name, str) or not isinstance(url, str) or not _wheel_fits(name):
            continue
        check_url(url)
        kept.setdefault(name, Artifact(url=url, path=name, sha256=digest.lower()))
    return list(kept.values())


def _wheel_fits(filename: str) -> bool:
    match = _WHEEL.match(filename)
    if match is None:
        return False
    platforms = match['platform'].split('.')
    pythons = match['python'].split('.')
    return (any(tag == 'any' or (tag.startswith('manylinux') and tag.endswith('_aarch64')) for tag in platforms)
            and any(tag.startswith(('py3', 'cp3')) for tag in pythons))


# --- Cargo -----------------------------------------------------------------------------------------------------------


def _cargo(text: str) -> Wanted:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        raise EntryRefused('the Cargo.lock is not TOML') from None
    if 'metadata' in data:
        raise EntryRefused('the Cargo.lock is of the first format (checksums under [metadata]): cargo update '
                           'writes the current one')
    packages = data.get('package', [])
    artifacts: dict[str, Artifact] = {}
    versions: dict[str, dict[str, str]] = {}
    for package in packages if isinstance(packages, list) else []:
        source = package.get('source') if isinstance(package, dict) else None
        if source is None:
            continue   # (a workspace member or a path dependency: the checkout's own)
        name, version, checksum = (str(package.get(key) or '') for key in ('name', 'version', 'checksum'))
        if source not in CRATES_IO_SOURCES:
            raise EntryRefused(f'the Cargo.lock names {name[:64]} of another source than crates.io (a git '
                               'dependency, or another registry)')
        if not _CRATE_NAME.match(name) or not _CRATE_VERSION.match(version) or not _HEX64.match(checksum):
            raise EntryRefused(f'the Cargo.lock pins no sha256 checksum, or no plain name and version, for {name[:64]}')
        path = f'{name}-{version}.crate'
        artifacts.setdefault(path, Artifact(url=f'{CRATE_FILES}{name}/{path}', path=path, sha256=checksum))
        versions.setdefault(name.lower(), {})[version] = checksum
    indexes = tuple(CrateIndex(name=name, path=f'index/{index_path(name)}', url=f'{CRATES_INDEX}{index_path(name)}',
                               versions=locked) for name, locked in sorted(versions.items()))
    return Wanted(artifacts=tuple(artifacts.values()), indexes=indexes)


def index_path(name: str) -> str:
    """A crate's place in the crates.io index (and in a local registry's ``index/``), its name lower-cased."""
    lower = name.lower()
    if len(lower) <= 2:
        return f'{len(lower)}/{lower}'
    if len(lower) == 3:
        return f'3/{lower[0]}/{lower}'
    return f'{lower[:2]}/{lower[2:4]}/{lower}'


def index_lines(crate: CrateIndex, body: bytes) -> bytes:
    """The local registry's index file of ``crate``: the sparse index's lines (``body``) of the locked versions only,
    each with the lock file's checksum, ``yanked`` set false (a lock file may hold a version yanked since; Cargo
    installs it from a lock file) so one lock file always makes one file. ``EntryRefused`` when a locked version is not
    there, or its checksum is another."""
    kept: dict[str, str] = {}
    for line in body.decode('utf-8', 'replace').splitlines():
        try:
            row: Any = json.loads(line)
        except ValueError:
            continue
        version = row.get('vers') if isinstance(row, dict) else None
        if not isinstance(version, str) or version not in crate.versions:
            continue
        if row.get('cksum') != crate.versions[version]:
            raise EntryRefused(f'the crates.io index gives {crate.name} {version[:64]} another checksum than the '
                               'Cargo.lock pins')
        kept[version] = json.dumps({**row, 'yanked': False}, sort_keys=True, separators=(',', ':'))
    missing = sorted(set(crate.versions) - set(kept))
    if missing:
        raise EntryRefused(f'the crates.io index has no {crate.name} {missing[0][:64]}, which the Cargo.lock locks')
    return ''.join(f'{kept[version]}\n' for version in sorted(kept)).encode()

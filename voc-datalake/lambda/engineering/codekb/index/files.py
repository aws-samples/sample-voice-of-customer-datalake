"""A checkout's files as the KB lists them: path, blob, kind, language, and what is parsed.

The listing is git's index (``git ls-files -s -z``): every tracked path with its mode and blob sha, never a walk of the
disk (an untracked or ignored file is not the commit's). Each path gets one kind:

- ``skipped``: a symlink, a submodule or a binary file (a NUL in its first 8 KB). Never read further.
- ``vendored``: under ``node_modules/``, ``vendor/``, ``third_party/``, or marked ``linguist-vendored``.
- ``generated``: under ``dist/`` or ``build/``, a ``*.min.js``/``*.min.css``, a lockfile, or ``linguist-generated``.
- ``secret_suspect``: a key or environment file by its name (``*.pem``, ``id_rsa*``, ``.env*``, …), or a file whose
  text holds a credential (``quality_gate.text``'s patterns). Its symbols are kept; it is never summarised.
- ``infra``: what the deployment section reads (Dockerfiles, Terraform, CDK and SAM templates, k8s manifests, CI).
- ``test``: by convention (``test_*.py``, ``*_test.go``, ``*.test.ts``, ``*.spec.*``, ``tests/``, ``src/test/``, …).
- ``source``: a file of one of ``languages.LANGUAGES``.
- ``doc`` and ``config``: by extension; anything else is ``skipped`` (``no_grammar``).

Vendored and generated files are listed and counted, never parsed. A file over ``limits.MAX_FILE_BYTES`` is
``too_large``. Everything skipped is counted by reason in the KB's ``meta.skipped``.
"""
from __future__ import annotations

import os
import re
import stat
import subprocess
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from engineering.codekb import languages, limits
from engineering.codekb.text import unlisted
from engineering.quality_gate.text import redact

_VENDORED_DIRS = frozenset({'node_modules', 'vendor', 'third_party', 'bower_components'})
_GENERATED_DIRS = frozenset({'dist', 'build', 'out', '__generated__'})
_LOCKFILES = frozenset({'package-lock.json', 'yarn.lock', 'pnpm-lock.yaml', 'Cargo.lock', 'poetry.lock',
                        'Pipfile.lock', 'composer.lock', 'Gemfile.lock', 'go.sum', 'uv.lock', 'gradle.lockfile'})
_SECRET_NAME = re.compile(r'(?i)(?:^|/)(?:\.env(?:\..*)?|id_(?:rsa|dsa|ecdsa|ed25519)(?:\..*)?|[^/]*\.(?:pem|key|p12|pfx|'
                          r'jks|keystore|ppk)|\.netrc|\.npmrc|\.pypirc|credentials(?:\.json)?)\Z')
_INFRA_NAME = re.compile(r'(?i)(?:^|/)(?:Dockerfile(?:\.[^/]*)?|[^/]*\.dockerfile|docker-compose[^/]*\.ya?ml|'
                         r'compose\.ya?ml|[^/]*\.tf|[^/]*\.tfvars|cdk\.json|template\.ya?ml|serverless\.ya?ml|'
                         r'samconfig\.toml|Chart\.yaml|values\.ya?ml|kustomization\.ya?ml|Jenkinsfile|'
                         r'\.gitlab-ci\.yml|buildspec\.ya?ml|azure-pipelines\.ya?ml|Procfile|app\.ya?ml)\Z')
_INFRA_DIR = re.compile(r'(?i)(?:^|/)(?:\.github/workflows|\.circleci|k8s|kubernetes|helm|deploy|infra|'
                        r'infrastructure|terraform|cdk)/')
_TEST = re.compile(r'(?:^|/)(?:tests?|__tests__|spec|specs|src/test|testing)/|(?:^|/)test_[^/]*\.py\Z|'
                   r'(?:^|/)[^/]*_test\.(?:py|go|rs|rb|cc|cpp|c|kt|scala)\Z|(?:^|/)[^/]*\.(?:test|spec)\.[cm]?[jt]sx?\Z|'
                   r'(?:^|/)[^/]*(?:Test|Tests|Spec|IT)\.(?:java|kt|scala|cs|swift)\Z|(?:^|/)[^/]*_spec\.rb\Z|'
                   r'(?:^|/)conftest\.py\Z')
_DOC_EXT = frozenset({'.md', '.mdx', '.rst', '.txt', '.adoc', '.org', '.textile'})
_CONFIG_EXT = frozenset({'.json', '.jsonc', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf', '.xml', '.properties',
                         '.gradle', '.editorconfig', '.env.example', '.lock', '.mod', '.sum', '.sql', '.graphql',
                         '.proto', '.csv', '.html', '.css', '.scss', '.less', '.svg'})
_CONFIG_NAMES = frozenset({'Makefile', 'CMakeLists.txt', 'BUILD', 'BUILD.bazel', 'WORKSPACE', 'MODULE.bazel',
                           'CODEOWNERS', '.gitignore', '.gitattributes', '.dockerignore', 'LICENSE', 'NOTICE'})


@dataclass(frozen=True)
class Entry:
    path: str
    mode: str
    blob_sha: str


@dataclass(frozen=True)
class File:
    path: str
    blob_sha: str
    kind: str
    language: str | None
    #: What the build does with it: ``parse`` (read and parse), or the parse_status it is listed with.
    status: str
    bytes: int = 0
    lines: int = 0


class ListingError(RuntimeError):
    """git's listing could not be read or is past the caps: no KB is built."""


def _git(repo: Path, *args: str) -> list[str]:
    """git on the checkout with none of its own or the machine's configuration in play: the checkout belongs to
    another user than the indexer's (``safe.directory``), and its ``.git/config`` is the repository's to write, so no
    fsmonitor or hook it names ever runs."""
    return ['git', '-c', f'safe.directory={repo.resolve()}', '-c', 'core.fsmonitor=', '-c', 'core.hooksPath=/dev/null',
            '-C', str(repo.resolve()), *args]


#: git's environment for the listing: no system or user configuration either.
GIT_ENV = {'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null', 'PATH': '/usr/local/bin:/usr/bin:/bin'}


def ls_files(repo: Path, run: Callable[..., subprocess.CompletedProcess[bytes]] = subprocess.run) -> list[Entry]:
    """The checkout's tracked paths (``git ls-files -s -z``), at most ``limits.MAX_FILES``."""
    done = run(_git(repo, 'ls-files', '-s', '-z', '--full-name'), capture_output=True, timeout=300, check=False,
               env=GIT_ENV)
    if done.returncode != 0:
        raise ListingError('git ls-files failed')
    return parse_listing(done.stdout)


def parse_listing(raw: bytes) -> list[Entry]:
    entries: dict[str, Entry] = {}
    for record in raw.split(b'\0'):
        if not record:
            continue
        head, _, path_bytes = record.partition(b'\t')
        fields = head.split()
        if len(fields) != 3 or not path_bytes:
            raise ListingError('a listing line not in git ls-files -s form')
        path = path_bytes.decode('utf-8', 'surrogateescape')
        if fields[2] != b'0' and path in entries:   # a conflicted index lists stages 1-3: keep the first
            continue
        entries[path] = Entry(path, fields[0].decode('ascii', 'replace'), fields[1].decode('ascii', 'replace'))
        if len(entries) > limits.MAX_FILES:
            raise ListingError(f'more than {limits.MAX_FILES} files')
    return [entries[path] for path in sorted(entries)]


def check_attrs(repo: Path, paths: list[str]) -> dict[str, set[str]]:
    """The paths git marks ``linguist-generated`` or ``linguist-vendored`` (``.gitattributes``, set or true)."""
    if not paths:
        return {}
    # A fixed git argv: the paths go on stdin, never into the argv.
    done = subprocess.run(_git(repo, 'check-attr', '-z', '--stdin', 'linguist-generated', 'linguist-vendored'),  # noqa: S603 — fixed argv
                          input=b'\0'.join(p.encode('utf-8', 'surrogateescape') for p in paths) + b'\0',
                          capture_output=True, timeout=300, check=False, env=GIT_ENV)
    if done.returncode != 0:
        return {}
    fields = done.stdout.split(b'\0')
    marked: dict[str, set[str]] = {}
    for index in range(0, len(fields) - 2, 3):
        path, attribute, value = (part.decode('utf-8', 'surrogateescape') for part in fields[index:index + 3])
        if value in {'set', 'true'}:
            marked.setdefault(path, set()).add(attribute.removeprefix('linguist-'))
    return marked


def _ext(base: str) -> str:
    dot = base.rfind('.')
    return base[dot:].lower() if dot > 0 else ''


def kind_of(path: str, marked: Iterable[str] = ()) -> str:
    """The kind a path has by its name alone (``classify`` may still make it ``skipped`` or ``secret_suspect``)."""
    parts = path.split('/')
    base = parts[-1]
    marks = set(marked)
    if 'vendored' in marks or any(part in _VENDORED_DIRS for part in parts[:-1]):
        return 'vendored'
    if ('generated' in marks or any(part in _GENERATED_DIRS for part in parts[:-1]) or base in _LOCKFILES
            or base.endswith(('.min.js', '.min.css', '.map', '.pb.go', '_pb2.py', '.g.dart', '.designer.cs'))):
        return 'generated'
    if _SECRET_NAME.search(path):
        return 'secret_suspect'
    if _INFRA_NAME.search(path) or (_INFRA_DIR.search(path) and _ext(base) in {'.yaml', '.yml', '.json', '.tf'}):
        return 'infra'
    language = languages.for_path(path)
    if language is not None:
        return 'test' if _TEST.search(path) else 'source'
    if _ext(base) in _DOC_EXT or base.upper().startswith(('README', 'CHANGELOG', 'CONTRIBUTING')):
        return 'doc'
    if _ext(base) in _CONFIG_EXT or base in _CONFIG_NAMES or base.startswith('.'):
        return 'config'
    return 'skipped'


def _holds_secret(text: str) -> bool:
    """The gate's own credential patterns find something in ``text`` (its redaction would change it)."""
    if '-----BEGIN' in text and 'PRIVATE KEY-----' in text:   # a key block spans more than one window
        return True
    step = _SECRET_WINDOW - _SECRET_OVERLAP
    return any(redact(text[start:start + _SECRET_WINDOW]) != text[start:start + _SECRET_WINDOW]
               for start in range(0, max(1, len(text)), step))


#: The credential patterns run on windows of the text, never on all of it at once: their cost grows faster than the
#: text (a run of the keyword's letters backtracks), so a window bounds it. The overlap keeps a credential that
#: straddles two windows whole in one.
_SECRET_WINDOW = 1024
_SECRET_OVERLAP = 192


def _lines(data: bytes) -> int:
    return data.count(b'\n') + (1 if data and not data.endswith(b'\n') else 0)


def _classify_one(entry: Entry, kind: str, data: bytes, room: int) -> tuple[File, str]:
    """A readable, non-binary entry as a ``File``, and the reason it is counted as skipped ('' when it is not)."""
    language = languages.for_path(entry.path)
    record = File(entry.path, entry.blob_sha, kind, language.name if language else None, 'parse', len(data),
                  _lines(data))
    if kind in {'vendored', 'generated'}:
        return replace(record, language=None, status='not_parsed'), kind
    if kind != 'secret_suspect' and _holds_secret(data[:limits.MAX_FILE_BYTES].decode('utf-8', 'replace')):
        record = replace(record, kind='secret_suspect')   # a config or doc file's key as much as a source file's
    if len(data) > limits.MAX_FILE_BYTES or (language is not None and len(data) > room):
        return replace(record, status='too_large', lines=0), 'too_large'
    if language is None:
        return replace(record, status='no_grammar'), 'no_grammar' if kind == 'skipped' else ''
    return record, ''


def classify(entries: list[Entry], marked: Mapping[str, set[str]], read: Callable[[str, int], bytes | None],
             expired: Callable[[], bool] = lambda: False) -> tuple[list[File], dict[str, bytes], Counter[str]]:
    """Every listed entry as a ``File``, the bytes of those to parse (path -> bytes), and the skipped counts by
    reason.

    ``read(path, limit)`` returns at most ``limit`` bytes of the checkout's file (None when it cannot be read).
    Bytes parsed in all stay within ``limits.MAX_TOTAL_BYTES``: files past it are ``too_large``. Once ``expired()``
    (the build's deadline), the entries left are listed ``timeout``, never read.
    """
    files: list[File] = []
    sources: dict[str, bytes] = {}
    skipped: Counter[str] = Counter()
    total = 0
    for entry in entries:
        left_out = unlisted(entry.path)
        if left_out:
            skipped[left_out] += 1
            continue
        if entry.mode in {'120000', '160000'}:
            files.append(File(entry.path, entry.blob_sha, 'skipped', None, 'not_parsed'))
            skipped['symlink' if entry.mode == '120000' else 'submodule'] += 1
            continue
        kind = kind_of(entry.path, marked.get(entry.path, ()))
        if expired():
            files.append(File(entry.path, entry.blob_sha, kind, None, 'timeout'))
            skipped['timeout'] += 1
            continue
        data = read(entry.path, limits.MAX_FILE_BYTES + 1)
        if data is None:
            files.append(File(entry.path, entry.blob_sha, kind, None, 'error'))
            skipped['unreadable'] += 1
            continue
        if b'\0' in data[:limits.BINARY_SNIFF_BYTES]:
            files.append(File(entry.path, entry.blob_sha, 'skipped', None, 'binary', len(data)))
            skipped['binary'] += 1
            continue
        record, reason = _classify_one(entry, kind, data, limits.MAX_TOTAL_BYTES - total)
        files.append(record)
        if reason:
            skipped[reason] += 1
        if record.status == 'parse':
            sources[entry.path] = data
            total += len(data)
    return files, sources, skipped


def reader(repo: Path) -> Callable[[str, int], bytes | None]:
    """Reads a tracked path inside ``repo``, at most ``limit`` bytes: a regular file only, never through a link
    (``O_NOFOLLOW`` on the file, every directory resolved inside the checkout) and never blocking on a FIFO or a
    device repository code may have put in its place."""
    root = repo.resolve()

    def read(path: str, limit: int) -> bytes | None:
        target = root / path
        try:
            if root not in target.parent.resolve().parents and target.parent.resolve() != root:
                return None
            descriptor = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except OSError:
            return None
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                return None
            with os.fdopen(descriptor, 'rb', closefd=False) as handle:
                return handle.read(limit)
        except OSError:
            return None
        finally:
            os.close(descriptor)
    return read

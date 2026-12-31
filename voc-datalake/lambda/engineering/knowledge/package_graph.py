"""The packages' dependency graph, and a change's impact on it: which packages a change reaches (large repositories).

Two kinds of edge, ``src`` depends on ``dst``, both between packages of one ``workspaces.Layout``:

- **declared** (``declared_edges``): what each package's own manifest names among its siblings: npm's
  ``dependencies``, ``devDependencies``, ``peerDependencies`` and ``optionalDependencies`` (by name), Cargo's
  ``[dependencies]``, ``[dev-dependencies]`` and ``[build-dependencies]`` (by name, its ``package`` rename, or its
  ``path``), Python's ``[project] dependencies`` and ``[project.optional-dependencies]`` (by their normalised name) and
  Poetry's dependency tables, Go's ``require`` (by module path), Gradle's ``project(':a:b')`` (by directory) and
  Maven's ``<dependency><artifactId>`` (by the module's directory name). A name no sibling has is a registry's
  package, never an edge.
- **imports**: the code knowledge base's resolved imports between files of two packages (``codekb/impact.py``),
  read from a KB; this module only takes them as pairs.

``impacted(changed, edges)``: the packages holding the changed paths, then every package that depends on one of them,
transitively (each once, with the edge it was reached by and how far), at most ``MAX_IMPACTED``. Pure and bounded: a
manifest is read only when it is under ``workspaces.MAX_MANIFEST_BYTES``, and one that does not read is no edge.
"""
from __future__ import annotations

import json
import re
import tomllib
from collections import deque
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from engineering.knowledge.workspaces import MAX_MANIFEST_BYTES, ROOT, Layout, Package

#: The edges a graph keeps at most (2,000 packages each naming a handful of siblings), and the packages an impact
#: lists at most.
MAX_EDGES: Final = 20_000
MAX_IMPACTED: Final = 2_000
DECLARED, IMPORTS = 'manifest', 'imports'
_NPM_TABLES: Final = ('dependencies', 'devDependencies', 'peerDependencies', 'optionalDependencies')
_CARGO_TABLES: Final = ('dependencies', 'dev-dependencies', 'build-dependencies')
_PEP508_NAME: Final = re.compile(r'\s*([A-Za-z0-9][A-Za-z0-9._-]*)')
#: A Go module path (8.00.00 review: matched whole on one token, never searched for in a line, so a hostile go.mod
#: cannot make it backtrack: ``_go``).
_GO_MODULE: Final = re.compile(r'[A-Za-z0-9][\w.~/-]*')
#: The longest manifest line read as a requirement (a module path and its version are far shorter).
MAX_LINE_CHARS: Final = 1_000
_GRADLE_PROJECT: Final = re.compile(r'project\(\s*(?:path\s*[:=]\s*)?["\']:([A-Za-z0-9_.:-]{1,200})["\']')
_MAVEN_ARTIFACT: Final = re.compile(r'<artifactId>\s*([^<\s]{1,200})\s*</artifactId>')
_MANIFESTS: Final = ('package.json', 'Cargo.toml', 'pyproject.toml', 'go.mod', 'build.gradle', 'build.gradle.kts',
                     'pom.xml')


@dataclass(frozen=True)
class Edge:
    src: str
    dst: str
    reason: str


@dataclass(frozen=True)
class Reached:
    """A package a change reaches: ``via`` the package it depends on that the change reached first (None for one
    the change is in), ``reason`` that edge's kind, ``depth`` the edges from a changed package."""

    package: str
    via: str | None
    reason: str | None
    depth: int


def _python_name(name: str) -> str:
    """A Python distribution's name as PEP 503 compares them."""
    return re.sub(r'[-_.]+', '-', name).lower()


def _toml(text: str) -> dict[str, Any]:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return {}


def _strings(value: Any) -> list[str]:
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def _keys(table: Any) -> list[str]:
    return [key for key in table if isinstance(key, str)] if isinstance(table, dict) else []


def _npm(text: str) -> list[str]:
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return []
    return [name for table in _NPM_TABLES for name in _keys(data.get(table))] if isinstance(data, dict) else []


def _cargo(text: str, directory: str) -> list[str]:
    """The names a crate depends on, and (as ``path:<dir>``) the directories its path dependencies point at."""
    data = _toml(text)
    found: list[str] = []
    for table in _CARGO_TABLES:
        entries = data.get(table)
        for name, spec in (entries.items() if isinstance(entries, dict) else ()):
            if isinstance(spec, dict) and isinstance(spec.get('path'), str):
                joined = _relative(directory, spec['path'])
                if joined is not None:
                    found.append(f'path:{joined}')
            found.append(spec['package'] if isinstance(spec, dict) and isinstance(spec.get('package'), str)
                         else str(name))
    return found


def _relative(directory: str, relative: str) -> str | None:
    """``relative`` (``../core``) from ``directory``, as a repository path; None when it leaves the repository."""
    parts = [] if directory == ROOT else directory.split('/')
    for part in relative.strip().strip('/').split('/'):
        if part in ('', '.'):
            continue
        if part == '..':
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(part)
    return '/'.join(parts) or ROOT


def _pyproject(text: str) -> list[str]:
    data = _toml(text)
    project = data.get('project')
    project = project if isinstance(project, dict) else {}
    specs = _strings(project.get('dependencies'))
    optional = project.get('optional-dependencies')
    if isinstance(optional, dict):
        specs += [spec for group in optional.values() for spec in _strings(group)]
    names = [match.group(1) for spec in specs if (match := _PEP508_NAME.match(spec))]
    tool = data.get('tool')
    poetry = tool.get('poetry') if isinstance(tool, dict) else None
    if isinstance(poetry, dict):
        names += _keys(poetry.get('dependencies')) + _keys(poetry.get('dev-dependencies'))
        groups = poetry.get('group')
        if isinstance(groups, dict):
            names += [name for group in groups.values() if isinstance(group, dict)
                      for name in _keys(group.get('dependencies'))]
    return [f'py:{_python_name(name)}' for name in names]


def _go(text: str) -> list[str]:
    """The modules a go.mod requires: each line ``[require] <module path> v<version>``, its path holding a dot, read
    token by token (linear in the file: a line past ``MAX_LINE_CHARS`` is skipped)."""
    found: list[str] = []
    for line in text.splitlines():
        if len(line) > MAX_LINE_CHARS:
            continue
        tokens = line.split()
        if tokens[:1] == ['require']:
            tokens = tokens[1:]
        # (a dot past the path's first character and before its last, as the module path's own rule had it)
        if len(tokens) >= 2 and tokens[1].startswith('v') and len(tokens[1]) > 1 and '.' in tokens[0][1:-1] \
                and _GO_MODULE.fullmatch(tokens[0]):
            found.append(tokens[0])
    return found


def _maven(text: str) -> list[str]:
    """The artifacts a pom.xml's ``<dependency>`` elements name, each element found with ``str.find`` and its
    ``<artifactId>`` searched within it alone (linear in the file: no pattern spans the document)."""
    found: list[str] = []
    at = text.find('<dependency>')
    while at != -1:
        end = text.find('</dependency>', at)
        if end == -1:
            break
        artifact = _MAVEN_ARTIFACT.search(text, at, end)
        if artifact is not None:
            found.append(artifact.group(1))
        at = text.find('<dependency>', end)
    return found


def _named_by(manifest: str, text: str, directory: str) -> list[str]:
    """What one manifest names: package names, ``py:<name>`` for Python, ``path:<dir>`` and ``dir:<dir>`` for a
    directory, ``base:<name>`` for a Maven module's directory name."""
    if manifest == 'package.json':
        return _npm(text)
    if manifest == 'Cargo.toml':
        return _cargo(text, directory)
    if manifest == 'pyproject.toml':
        return _pyproject(text)
    if manifest == 'go.mod':
        return _go(text)
    if manifest == 'pom.xml':
        return [f'base:{name}' for name in _maven(text)]
    return [f'dir:{name.replace(":", "/")}' for name in _GRADLE_PROJECT.findall(text)]


def _index(packages: Sequence[Package]) -> dict[str, str]:
    """Each way a manifest may name a package of the layout, to the package's path."""
    names: dict[str, str] = {}
    for package in packages:
        if package.path == ROOT:
            continue
        for key in (package.name, f'py:{_python_name(package.name)}', f'path:{package.path}', f'dir:{package.path}',
                    f'base:{package.path.rsplit("/", 1)[-1]}'):
            names.setdefault(key, package.path)
    return names


def declared_edges(layout: Layout, manifests: Mapping[str, str]) -> list[Edge]:
    """The layout's declared edges (``manifests``: path -> text, as ``workspaces.detect`` read them), sorted, each
    once, at most ``MAX_EDGES``."""
    names = _index(layout.packages)
    edges: set[tuple[str, str]] = set()
    for package in layout.packages:
        for manifest in _MANIFESTS:
            path = manifest if package.path == ROOT else f'{package.path}/{manifest}'
            text = manifests.get(path)
            if text is None or len(text.encode()) > MAX_MANIFEST_BYTES:
                continue
            for named in _named_by(manifest, text, package.path):
                target = names.get(named)
                if target is not None and target != package.path:
                    edges.add((package.path, target))
    return [Edge(src, dst, DECLARED) for src, dst in sorted(edges)[:MAX_EDGES]]


def holder(path: str, packages: Iterable[str]) -> str:
    """The package holding ``path``: the deepest package directory above it, else the root."""
    under = [p for p in packages if p != ROOT and (path == p or path.startswith(f'{p}/'))]
    return max(under, key=len) if under else ROOT


def impacted(changed: Iterable[str], edges: Iterable[Edge]) -> list[Reached]:
    """The changed packages (depth 0), then their dependents breadth first (an import edge before a declared one
    for the same pair), each once, at most ``MAX_IMPACTED``."""
    dependents: dict[str, list[Edge]] = {}
    for edge in sorted(edges, key=lambda e: (e.dst, e.src, e.reason != IMPORTS)):
        dependents.setdefault(edge.dst, []).append(edge)
    reached: dict[str, Reached] = {}
    queue: deque[str] = deque()
    for package in sorted(set(changed)):
        reached[package] = Reached(package, None, None, 0)
        queue.append(package)
    while queue and len(reached) < MAX_IMPACTED:
        current = queue.popleft()
        for edge in dependents.get(current, ()):
            if edge.src in reached:
                continue
            reached[edge.src] = Reached(edge.src, current, edge.reason, reached[current].depth + 1)
            queue.append(edge.src)
            if len(reached) >= MAX_IMPACTED:
                break
    return sorted(reached.values(), key=lambda r: (r.depth, r.package))

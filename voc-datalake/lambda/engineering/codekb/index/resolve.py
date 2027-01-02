"""Imports to files, and calls to symbols: approximate, name-based, deterministic, and labelled as such.

Imports (tier 1 only; tier 2's are kept as written, unresolved):
- Python: dotted modules from package roots (``a/b/c.py`` and ``a/b/c/__init__.py`` are ``a.b.c``, and ``b.c`` and
  ``c`` under deeper roots), relative imports from the importer's package; ``from a import b`` reaches ``a/b.py``
  when it is a module.
- JavaScript and TypeScript: relative specifiers with the usual extensions and ``index`` files, and the root
  ``tsconfig.json``'s ``baseUrl`` and ``paths`` (one ``*`` each, bounded).
- Java and Kotlin: a class import to its file (``a.b.C`` → ``…/a/b/C.java`` or ``.kt``).
- Rust: ``mod x;`` to ``x.rs`` or ``x/mod.rs``; ``use crate::``, ``self::`` and ``super::`` paths to the longest
  module file they name.
- Go: an import path under ``go.mod``'s module to that package's first file.
A path that resolves to several files takes the one sharing the longest directory prefix with the importer, then the
first by path.

Calls, in order: ``local`` (a symbol of that name in the same file), ``import`` (a name the file imports from a
resolved file, or a symbol of that name in a file it imports), ``unique`` (one symbol of that name in the
repository), ``ambiguous`` (2 to ``limits.MAX_CALL_CANDIDATES``: no callee chosen), else ``unresolved``. Every
answer built on them says ``approximate``.
"""
from __future__ import annotations

import json
import posixpath
import re
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from engineering.codekb import limits
from engineering.codekb.index.parse import Import, Parsed

_JS_EXTENSIONS = ('.ts', '.tsx', '.d.ts', '.js', '.jsx', '.mjs', '.cjs', '.mts', '.cts')
_JS_LANGUAGES = frozenset({'javascript', 'typescript', 'tsx'})
_CALLABLE = frozenset({'function', 'method', 'class', 'struct', 'constant', 'type', 'enum', 'interface', 'trait'})
_CONFIDENCE = {'local': 0.9, 'import': 0.8, 'import_any': 0.7, 'unique': 0.6, 'unresolved': 0.0}
_JSON_COMMENTS = re.compile(r'//[^\n]*|/\*.*?\*/', re.DOTALL)


@dataclass(frozen=True)
class Resolution:
    callee: tuple[str, int] | None   # (path, symbol index in that file)
    resolution: str
    confidence: float


def _common_prefix(a: str, b: str) -> int:
    count = 0
    for left, right in zip(a.split('/')[:-1], b.split('/')[:-1], strict=False):   # the shorter path's directories
        if left != right:
            break
        count += 1
    return count


def _nearest(importer: str, candidates: Sequence[str]) -> str | None:
    if not candidates:
        return None
    return sorted(candidates, key=lambda path: (-_common_prefix(importer, path), path))[0]


class Resolver:
    def __init__(self, files: Mapping[str, str | None], manifests: Mapping[str, str]) -> None:
        """``files``: every listed path -> its language (None when not parsed); ``manifests``: path -> text of
        ``tsconfig.json``, ``go.mod`` and ``Cargo.toml`` files, as read."""
        self.files = files
        self.paths = frozenset(files)
        self.python: dict[str, list[str]] = defaultdict(list)
        self.jvm: dict[str, list[str]] = defaultdict(list)
        self.go_dirs: dict[str, list[str]] = defaultdict(list)
        for path, language in sorted(files.items()):
            if language == 'python':
                self._index_python(path)
            elif language in {'java', 'kotlin'}:
                stem = path.rsplit('.', 1)[0]
                parts = stem.split('/')
                for start in range(len(parts)):
                    self.jvm['.'.join(parts[start:])].append(path)
            elif language == 'go' and not path.endswith('_test.go'):
                self.go_dirs[posixpath.dirname(path)].append(path)
        self.go_modules = sorted(((posixpath.dirname(p), m.group(1)) for p, text in manifests.items()
                                  if p.rsplit('/', 1)[-1] == 'go.mod'
                                  for m in [re.search(r'^module\s+(\S+)', text, re.MULTILINE)] if m),
                                 key=lambda pair: (-len(pair[1]), pair[0]))
        self.ts_paths = self._tsconfig(manifests.get('tsconfig.json'))

    def _index_python(self, path: str) -> None:
        stem = path[:-len('/__init__.py')] if path.endswith('/__init__.py') else path.rsplit('.', 1)[0]
        if stem == '__init__':
            return
        parts = stem.split('/')
        for start in range(len(parts)):
            self.python['.'.join(parts[start:])].append(path)

    @staticmethod
    def _tsconfig(text: str | None) -> tuple[str, list[tuple[str, list[str]]]]:
        if not text or len(text) > 256 * 1024:
            return '', []
        try:
            data = json.loads(_JSON_COMMENTS.sub('', text))
        except ValueError:
            return '', []
        options = data.get('compilerOptions') if isinstance(data, dict) else None
        if not isinstance(options, dict):
            return '', []
        base_url = options.get('baseUrl')
        base = base_url if isinstance(base_url, str) else ''
        paths = options.get('paths')
        mapped: dict = paths if isinstance(paths, dict) else {}
        pairs = [(key, [v for v in value if isinstance(v, str)][:10]) for key, value in list(mapped.items())[:100]
                 if isinstance(key, str) and isinstance(value, list)]
        return posixpath.normpath(base) if base else '', pairs

    # -- imports ------------------------------------------------------------------------------------------------

    def resolve_import(self, importer: str, language: str, item: Import) -> str | None:
        """The file ``item`` names, or None (external, tier 2, or not found)."""
        target = item.target
        if language == 'python':
            return self._python(importer, target, item.names)
        if language in _JS_LANGUAGES:
            return self._js(importer, target)
        if language in {'java', 'kotlin'}:
            return None if target.endswith('*') else _nearest(importer, self.jvm.get(target, []))
        if language == 'rust':
            return self._rust(importer, target)
        if language == 'go':
            return self._go(target)
        return None

    def _python(self, importer: str, target: str, names: tuple[str, ...]) -> str | None:
        if target.startswith('.'):
            dots = len(target) - len(target.lstrip('.'))
            base = posixpath.dirname(importer).split('/') if '/' in importer else []
            if dots - 1 > len(base):   # more dots than packages above the importer: outside the repository
                return None
            base = base[:len(base) - (dots - 1)] if dots > 1 else base
            rest = target[dots:]
            absolute = '.'.join([*base, *([rest] if rest else [])])
            candidates = [absolute] if absolute else []
        else:
            candidates = [target]
        for module in candidates:
            for name in names:   # `from a import b`: b may be a module of its own
                found = _nearest(importer, self.python.get(f'{module}.{name}', []))
                if found and len(names) == 1:
                    return found
            found = _nearest(importer, self.python.get(module, []))
            if found:
                return found
        return None

    def _js_file(self, base: str) -> str | None:
        base = posixpath.normpath(base)
        if base in self.paths:
            return base
        # A TypeScript import written with the emitted extension (./x.js) names ./x.ts.
        stem = next((base[:-len(ext)] for ext in ('.js', '.jsx', '.mjs', '.cjs') if base.endswith(ext)), base)
        for extension in _JS_EXTENSIONS:
            for candidate in (f'{base}{extension}', f'{stem}{extension}', f'{base}/index{extension}'):
                if candidate in self.paths:
                    return candidate
        return None

    def _js(self, importer: str, target: str) -> str | None:
        if target.startswith(('./', '../')) or target in {'.', '..'}:
            return self._js_file(posixpath.join(posixpath.dirname(importer), target))
        base_url, pairs = self.ts_paths
        for pattern, replacements in pairs:
            prefix, star, suffix = pattern.partition('*')
            if star and target.startswith(prefix) and target.endswith(suffix):
                middle = target[len(prefix):len(target) - len(suffix) if suffix else None]
            elif not star and target == pattern:
                middle = ''
            else:
                continue
            for replacement in replacements:
                found = self._js_file(posixpath.join(base_url or '.', replacement.replace('*', middle)))
                if found:
                    return found
        if base_url:
            return self._js_file(posixpath.join(base_url, target))
        return None

    def _rust_module_file(self, directory: str, parts: Sequence[str]) -> str | None:
        """The longest prefix of ``parts`` that is a module file under ``directory``."""
        for end in range(len(parts), 0, -1):
            joined = posixpath.join(directory, *parts[:end]) if directory else '/'.join(parts[:end])
            for candidate in (f'{joined}.rs', f'{joined}/mod.rs'):
                if candidate in self.paths:
                    return candidate
        return None

    def _rust(self, importer: str, target: str) -> str | None:
        directory = posixpath.dirname(importer)
        base = posixpath.basename(importer)
        own = directory if base in {'lib.rs', 'main.rs', 'mod.rs'} else posixpath.join(directory, base[:-3])
        if target.startswith('mod '):
            return self._rust_module_file(own, [target[4:].strip()])
        parts = [part for part in re.split(r'::', target.split('{', 1)[0]) if part]
        if not parts:
            return None
        if parts[0] == 'crate':
            root = directory
            while root and not any(f'{root}/{name}' in self.paths for name in ('lib.rs', 'main.rs')):
                root = posixpath.dirname(root)
            return self._rust_module_file(root, parts[1:])
        if parts[0] == 'self':
            return self._rust_module_file(own, parts[1:])
        if parts[0] == 'super':
            return self._rust_module_file(posixpath.dirname(own) if base not in {'lib.rs', 'main.rs'} else directory,
                                          parts[1:])
        return None

    def _go(self, target: str) -> str | None:
        for directory, module in self.go_modules:
            if target == module or target.startswith(module + '/'):
                rest = target[len(module):].lstrip('/')
                package = posixpath.join(directory, rest) if directory else rest
                files = self.go_dirs.get(package, [])
                return files[0] if files else None
        return None


class CallResolver:
    """Calls to symbols, over every parsed file (``parsed``: path -> Parsed) and its resolved imports."""

    def __init__(self, parsed: Mapping[str, Parsed], imports: Mapping[str, Sequence[tuple[Import, str | None]]]):
        self.parsed = parsed
        self.by_name: dict[str, list[tuple[str, int]]] = defaultdict(list)
        self.local: dict[str, dict[str, list[int]]] = {}
        for path in sorted(parsed):
            names: dict[str, list[int]] = defaultdict(list)
            for index, symbol in enumerate(parsed[path].symbols):
                if symbol.kind in _CALLABLE:
                    names[symbol.name].append(index)
                    self.by_name[symbol.name].append((path, index))
            self.local[path] = names
        self.imported: dict[str, dict[str, str]] = {}
        self.imported_files: dict[str, list[str]] = {}
        for path, items in imports.items():
            named: dict[str, str] = {}
            files: list[str] = []
            for item, resolved in items:
                if resolved is None:
                    continue
                files.append(resolved)
                for name in item.names:
                    named.setdefault(name, resolved)
            self.imported[path] = named
            self.imported_files[path] = sorted(set(files))

    def resolve(self, path: str, caller: int | None, name: str) -> Resolution:
        local = self.local.get(path, {}).get(name, [])
        if local:
            symbols = self.parsed[path].symbols
            parent = symbols[caller].parent if caller is not None else None
            chosen = next((index for index in local if symbols[index].parent == parent), local[0])
            return Resolution((path, chosen), 'local', _CONFIDENCE['local'])
        source = self.imported.get(path, {}).get(name)
        if source is not None:
            found = self.local.get(source, {}).get(name, [])
            if found:
                return Resolution((source, found[0]), 'import', _CONFIDENCE['import'])
        for source in self.imported_files.get(path, []):
            found = self.local.get(source, {}).get(name, [])
            if len(found) == 1:
                return Resolution((source, found[0]), 'import', _CONFIDENCE['import_any'])
        candidates = self.by_name.get(name, [])
        if len(candidates) == 1:
            return Resolution(candidates[0], 'unique', _CONFIDENCE['unique'])
        if 1 < len(candidates) <= limits.MAX_CALL_CANDIDATES:
            return Resolution(None, 'ambiguous', round(1 / len(candidates), 3))
        return Resolution(None, 'unresolved', _CONFIDENCE['unresolved'])

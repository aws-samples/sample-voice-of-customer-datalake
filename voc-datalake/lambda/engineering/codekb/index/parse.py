"""One file's parse: tree-sitter's tree read through the language's tags and imports queries into compact records.

Run in a worker process (``build.py``'s pool), so it returns plain, picklable tuples, and the parent writes every row
in one transaction. A parse is bounded: ``deadline`` seconds through the parser's and the query cursor's progress
callbacks (past it: ``timeout``, no rows); ERROR or MISSING nodes make it ``partial`` (the rows found are kept).

What a symbol keeps: its kind, name, qualified name (the enclosing definitions' names and its own, dotted), lines,
a signature (the definition up to its body, one line, at most ``limits.MAX_SIGNATURE_CHARS``) and a docstring (a
Python docstring, else the comments right above it), both through ``text.kb_text``; whether it is exported (the
language's own rule); a hash of its interface and one of its body. Never the body itself.
"""
from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass, field
from typing import Any

from engineering.codekb import limits
from engineering.codekb.index.grammars import Grammar, binding
from engineering.codekb.text import kb_text

#: Definitions that hold methods: a function directly inside one of these is a method.
_TYPE_KINDS = frozenset({'class', 'interface', 'struct', 'enum', 'trait'})
#: Words that make a definition not exported, per language (a modifier among its children).
_HIDDEN = {
    'kotlin': {'private', 'internal'}, 'swift': {'private', 'fileprivate'}, 'scala': {'private', 'protected'},
    'php': {'private', 'protected'}, 'c': {'static'}, 'cpp': {'static'},
}
#: Words a definition needs to be exported, per language.
_SHOWN = {'java': {'public'}, 'c_sharp': {'public'}}
_MODIFIER_HOLDERS = frozenset({'modifiers', 'modifier', 'visibility_modifier', 'storage_class_specifier',
                               'accessibility_modifier'})
_COMMENT_MARKS = re.compile(r'^\s*(?:/\*\*?|\*/|\*|///?|#+|--)\s?|\s*\*/\s*(?=\n|\Z)', re.MULTILINE)
_SPACE = re.compile(r'\s+')
_CHUNK = 64 * 1024
_CALL_NAME = re.compile(r'\w')
#: What one text of a file may cost to read: a name or comment (``_TEXT_BYTES``), a signature's head.
_TEXT_BYTES = 8 * 1024
_SIGNATURE_BYTES = 4 * limits.MAX_SIGNATURE_CHARS
_DOC_BYTES = 4 * limits.MAX_DOC_CHARS
#: The deadline is checked every this many steps of the indexer's loops over a tree.
_CHECK_EVERY = 64


@dataclass(frozen=True)
class Symbol:
    kind: str
    name: str
    qualname: str
    start_line: int
    end_line: int
    signature: str
    doc: str
    exported: bool
    #: The index of its enclosing definition in the same file's list, or None (the file's top level).
    parent: int | None
    sig_hash: str
    body_hash: str


@dataclass(frozen=True)
class Call:
    #: The index of the innermost definition around the call, or None (the file's top level).
    caller: int | None
    line: int
    name: str


@dataclass(frozen=True)
class Import:
    line: int
    target: str
    names: tuple[str, ...] = ()


@dataclass(frozen=True)
class Parsed:
    status: str   # ok | partial | timeout | error
    symbols: tuple[Symbol, ...] = ()
    calls: tuple[Call, ...] = ()
    imports: tuple[Import, ...] = ()
    detail: str = ''


@dataclass
class _Clock:
    deadline: float
    expired: bool = field(default=False)

    def __call__(self, *_args: Any) -> bool:   # tree-sitter's progress callback: True stops the work
        if time.monotonic() > self.deadline:
            self.expired = True
        return self.expired


class _Expired(Exception):
    """The file's deadline passed during the indexer's own work on its tree."""


@dataclass
class _File:
    """The file being read: its bytes (every text is a bounded slice of them, never a node's whole text) and its
    deadline, checked every ``_CHECK_EVERY`` steps of each loop over its tree."""
    source: bytes
    clock: _Clock
    steps: int = 0

    def text(self, node: Any, limit: int = _TEXT_BYTES) -> str:
        if node is None:
            return ''
        return self.source[node.start_byte:min(node.end_byte, node.start_byte + limit)].decode('utf-8', 'replace')

    def tick(self) -> None:
        self.steps += 1
        if self.steps % _CHECK_EVERY == 0 and self.clock():
            raise _Expired


_FILE = _File(b'', _Clock(0.0))   # replaced at each parse (one parse at a time in a worker process)


def _text(node: Any) -> str:
    return _FILE.text(node)


def _hash(*parts: str) -> str:
    return hashlib.sha256('\x1f'.join(parts).encode('utf-8', 'replace')).hexdigest()[:16]


def _signature(node: Any, kind: str) -> str:
    """The definition from its start to its body (or its first line), on one line; a constant's name and type only,
    never its value."""
    body = node.child_by_field_name('body')
    end = body.start_byte if body is not None and body.start_byte > node.start_byte else node.end_byte
    head = _FILE.source[node.start_byte:min(end, node.start_byte + _SIGNATURE_BYTES)].decode('utf-8', 'replace')
    if body is None:
        head = head.split('\n', 1)[0]
    if kind == 'constant':
        head = re.split(r':?=', head, maxsplit=1)[0]
    head = '\n'.join(line for line in head.split('\n') if not line.strip().startswith(('#', '//', '/*', '*')))
    return kb_text(_SPACE.sub(' ', head).strip().rstrip('{:').strip(), limits.MAX_SIGNATURE_CHARS)


def _python_docstring(node: Any) -> str:
    body = node.child_by_field_name('body')
    first = body.named_children[0] if body is not None and body.named_children else None
    if first is not None and first.type == 'expression_statement' and first.named_children:
        string = first.named_children[0]
        if string.type == 'string':
            content = [c for c in string.named_children if c.type == 'string_content']
            return _text(content[0]) if content else _text(string).strip('\'"')
    return ''


def _comments_above(node: Any) -> str:
    """The comments right above the definition (or above the export or decorator that wraps it)."""
    anchor = node
    while anchor.parent is not None and anchor.parent.type in {'export_statement', 'decorated_definition',
                                                               'lexical_declaration', 'variable_declaration'}:
        anchor = anchor.parent
    lines: list[str] = []
    line = anchor.start_point[0]
    sibling = anchor.prev_sibling
    size = 0
    while sibling is not None and 'comment' in sibling.type and sibling.end_point[0] >= line - 1:
        _FILE.tick()
        text = _text(sibling)
        if text.startswith(('//!', '/*!', '#!')) or size > _DOC_BYTES:   # a file's own doc, or enough already
            break
        lines.append(text)
        size += len(text)
        line = sibling.start_point[0]
        sibling = sibling.prev_sibling
    lines.reverse()
    if not lines and node.type in {'class', 'module'}:   # Ruby: the comment is the body's first child
        first = node.named_children[1] if len(node.named_children) > 1 else None
        if first is not None and first.type == 'comment':
            lines.append(_text(first))
    return _COMMENT_MARKS.sub('', '\n'.join(lines)).strip()


def _doc(language: str, node: Any) -> str:
    raw = _python_docstring(node) if language == 'python' else ''
    return kb_text(raw or _comments_above(node), limits.MAX_DOC_CHARS)


def _modifiers(node: Any) -> set[str]:
    words: set[str] = set()
    for child in node.children:
        if child.type in _MODIFIER_HOLDERS:
            words |= {_text(part) for part in child.children} | {_text(child)}
        elif not child.is_named:
            words.add(_text(child))
    return words


def _script_exported(node: Any, name: str, parent: Symbol | None) -> bool:
    """JavaScript and TypeScript: a top-level definition under ``export``; a member unless private."""
    if 'private' in _modifiers(node) or name.startswith('#'):
        return False
    if parent is not None:
        return True
    ancestor = node.parent
    while ancestor is not None and ancestor.type not in {'program', 'export_statement'}:
        ancestor = ancestor.parent
    return ancestor is not None and ancestor.type == 'export_statement'


def _modifier_exported(language: str, node: Any, parent: Symbol | None) -> bool:
    """The languages of modifiers: public by a word some require (Java, C#: an interface's or enum's members are
    public), or unless a word others hide by (Kotlin, Swift, Scala, PHP; C and C++ `static`)."""
    words = _modifiers(node)
    if language in _SHOWN:
        return bool(words & _SHOWN[language]) or (parent is not None and parent.kind in {'interface', 'enum'})
    return not words & _HIDDEN.get(language, set())


_EXPORT_RULES: dict[str, Any] = {
    'python': lambda _node, name, _parent: not name.startswith('_'),
    'go': lambda _node, name, _parent: name[:1].isupper(),
    # Rust: `pub`, or an item of a trait (as visible as the trait).
    'rust': lambda node, _name, parent: (parent is not None and parent.kind == 'trait') or any(
        child.type == 'visibility_modifier' for child in node.children),
    'javascript': _script_exported, 'typescript': _script_exported, 'tsx': _script_exported,
}


def _exported(language: str, kind: str, node: Any, name: str, parent: Symbol | None) -> bool:
    """Whether a definition is visible outside its file, by its language's own rule; never when its parent is not."""
    if kind == 'module' and language != 'rust':   # a namespace or module block is as visible as what it holds
        return True
    if parent is not None and not parent.exported:
        return False
    rule = _EXPORT_RULES.get(language)
    return bool(rule(node, name, parent)) if rule else _modifier_exported(language, node, parent)


def _refined(language: str, kind: str, node: Any, parent: Symbol | None) -> str:
    if kind == 'function' and parent is not None and parent.kind in _TYPE_KINDS:
        return 'method'
    if kind == 'class' and language in {'kotlin', 'swift'}:
        keywords = {_text(child) for child in node.children if not child.is_named}
        for keyword, refined in (('interface', 'interface'), ('struct', 'struct'), ('enum', 'enum')):
            if keyword in keywords:
                return refined
    return kind


def _receiver(language: str, node: Any) -> str:
    """The type a Go method or a Rust impl's function belongs to ('' for anything else): their definitions sit
    outside the type's own, so nesting alone would not name it."""
    if language == 'go' and node.type == 'method_declaration':
        receiver = node.child_by_field_name('receiver')
        names = re.findall(r'[A-Za-z_]\w*', _text(receiver))
        return names[-1] if names else ''
    if language == 'rust' and node.type == 'function_item':
        ancestor = node.parent
        while ancestor is not None and ancestor.type == 'declaration_list':
            ancestor = ancestor.parent
        if ancestor is not None and ancestor.type == 'impl_item':
            kind = ancestor.child_by_field_name('type')
            names = re.findall(r'[A-Za-z_]\w*', _text(kind).split('<', 1)[0])
            return names[-1] if names else ''
    return ''


def _definitions(matches: list[tuple[int, dict[str, list[Any]]]]) -> list[tuple[Any, Any, str]]:
    """(definition node, name node, kind) once per definition node, in source order (outer before inner)."""
    seen: dict[tuple[int, int], tuple[Any, Any, str]] = {}
    for _pattern, captures in matches:
        kinds = [key for key in captures if key.startswith('definition.')]
        names = captures.get('name') or []
        if not kinds or not names:
            continue
        node = captures[kinds[0]][0]
        seen.setdefault((node.start_byte, node.end_byte), (node, names[0], kinds[0].split('.', 1)[1]))
    return sorted(seen.values(), key=lambda item: (item[0].start_byte, -item[0].end_byte))


def _symbols(grammar: Grammar, matches: list[tuple[int, dict[str, list[Any]]]]) -> tuple[list[Symbol], list[Any]]:
    language = grammar.language.name
    symbols: list[Symbol] = []
    nodes: list[Any] = []
    stack: list[int] = []
    for node, name_node, captured in _definitions(matches):
        _FILE.tick()
        if len(symbols) >= limits.MAX_SYMBOLS:
            break
        while stack and nodes[stack[-1]].end_byte <= node.start_byte:
            stack.pop()
        parent_index = stack[-1] if stack else None
        parent = symbols[parent_index] if parent_index is not None else None
        name = kb_text(_text(name_node), limits.MAX_NAME_CHARS) or '?'
        receiver = _receiver(language, node) if parent is None else ''
        kind = 'method' if receiver else _refined(language, captured, node, parent)
        prefix = parent.qualname if parent else kb_text(receiver, limits.MAX_NAME_CHARS)
        qualname = kb_text(f'{prefix}.{name}' if prefix else name, limits.MAX_QUALNAME_CHARS)
        signature = _signature(node, kind)
        exported = _exported(language, kind, node, name, parent)
        symbols.append(Symbol(kind, name, qualname, node.start_point[0] + 1, node.end_point[0] + 1, signature,
                              _doc(language, node), exported, parent_index,
                              _hash(kind, name, signature, str(exported)),
                              hashlib.sha256(memoryview(_FILE.source)[node.start_byte:node.end_byte]).hexdigest()[:16]))
        nodes.append(node)
        stack.append(len(symbols) - 1)
    return symbols, nodes


def _calls(matches: list[tuple[int, dict[str, list[Any]]]], nodes: list[Any]) -> list[Call]:
    """The calls, each with its innermost enclosing definition: one sweep over the calls and the definitions, both
    in source order (``nodes`` is, outer before inner), with a stack of the definitions still open."""
    found: dict[tuple[int, str], tuple[int, int]] = {}
    for _pattern, captures in matches:
        _FILE.tick()
        if 'reference.call' not in captures or not captures.get('name'):
            continue
        node, name = captures['reference.call'][0], kb_text(_text(captures['name'][0]), limits.MAX_NAME_CHARS)
        if not _CALL_NAME.search(name):   # `.` (a shell's source) is no name
            continue
        found.setdefault((node.start_byte, name), (node.start_byte, node.start_point[0] + 1))
    calls: list[Call] = []
    stack: list[int] = []
    following = 0
    for (byte, name), (_start, line) in sorted(found.items()):
        _FILE.tick()
        while following < len(nodes) and nodes[following].start_byte <= byte:
            while stack and nodes[stack[-1]].end_byte <= nodes[following].start_byte:
                stack.pop()
            stack.append(following)
            following += 1
        while stack and nodes[stack[-1]].end_byte <= byte:
            stack.pop()
        calls.append(Call(stack[-1] if stack else None, line, name))
    return calls


def _unquote(text: str) -> str:
    text = text.strip()
    if len(text) >= 2 and text[0] in '"\'<`' and text[-1] in '"\'>`':
        return text[1:-1]
    return text


def _imports(matches: list[tuple[int, dict[str, list[Any]]]]) -> list[Import]:
    found: dict[tuple[int, str], Import] = {}
    for _pattern, captures in matches:
        _FILE.tick()
        if captures.get('import.mod_item'):
            item = captures['import.mod_item'][0]
            if item.child_by_field_name('body') is None and captures.get('import.mod'):
                target = f'mod {_text(captures["import.mod"][0])}'
                found.setdefault((item.start_byte, target), Import(item.start_point[0] + 1, target))
            continue
        if not captures.get('import'):
            continue
        node = captures['import'][0]
        target = kb_text(_SPACE.sub(' ', _unquote(_text(node))), limits.MAX_IMPORT_TARGET_CHARS)
        if not target:
            continue
        names = tuple(sorted({_text(n) for n in captures.get('import.name', []) if _text(n)}))
        key = (node.start_byte, target)
        previous = found.get(key)
        merged = tuple(sorted(set(previous.names) | set(names))) if previous else names
        found[key] = Import(node.start_point[0] + 1, target, merged)
    return [found[key] for key in sorted(found)]


#: What the binding raises on input it cannot take (a parse it refuses, a query cursor past its limits, text it
#: cannot decode): the file's error, never the build's.
_PARSE_ERRORS = (RuntimeError, ValueError, TypeError, MemoryError, RecursionError, UnicodeError)


def _records(grammar: Grammar, source: bytes, clock: _Clock) -> Parsed:
    global _FILE   # the one file a worker parses at a time
    _FILE = _File(source, clock)
    # A parser halted by its progress callback resumes that parse on its next call unless it is reset: a file after
    # a timed-out one would be read as the rest of it.
    grammar.parser.reset()
    # A read callback, not the bytes: the binding honours the progress callback (the deadline) only then.
    tree = grammar.parser.parse(lambda offset, _point: source[offset:offset + _CHUNK], progress_callback=clock)
    if tree is None or clock.expired:
        return Parsed('timeout')
    root = tree.root_node
    ts = binding()
    tags = ts.QueryCursor(grammar.tags).matches(root, progress_callback=clock)
    imports = ts.QueryCursor(grammar.imports).matches(root, progress_callback=clock)
    if clock.expired:
        return Parsed('timeout')
    symbols, nodes = _symbols(grammar, tags)
    calls = _calls(tags, nodes)[:limits.MAX_CALLS]
    status = 'partial' if root.has_error else 'ok'
    return Parsed(status, tuple(symbols), tuple(calls), tuple(_imports(imports)[:limits.MAX_IMPORTS]))


def parse(grammar: Grammar, source: bytes, seconds: float = limits.PARSE_SECONDS) -> Parsed:
    """``source`` (one file's bytes) as records, within ``seconds``; never raises for the file's sake."""
    clock = _Clock(time.monotonic() + seconds)
    try:
        return _records(grammar, source, clock)
    except _Expired:
        return Parsed('timeout')
    except _PARSE_ERRORS as error:
        # The binding raises "Parsing failed" when the progress callback stops it: that is the deadline's timeout.
        return Parsed('timeout') if clock.expired else Parsed('error', detail=type(error).__name__)

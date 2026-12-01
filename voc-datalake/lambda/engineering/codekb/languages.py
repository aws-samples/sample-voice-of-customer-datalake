"""The 16 languages the code knowledge base parses: the one list the indexer, the images and their tests read.

Tier 1 has definitions, resolved imports, calls and tests: the four images' toolchains and what their repositories
hold. Tier 2 has definitions and calls by name; its imports are recorded as written, never resolved. Any other file
is listed by its kind and not parsed (``no_grammar``).

Each grammar is its own wheel on PyPI (``package``), imported as ``module``, whose ``function`` returns the language
pointer the binding wraps. The pins are ``templates/orchestration/images/common/kb/requirements.txt``'s; a test holds
the two lists equal.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    name: str
    tier: int
    #: File name endings, lowercase, with their dot (``.py``); a name in ``filenames`` matches whole.
    extensions: tuple[str, ...]
    package: str
    module: str
    function: str = 'language'
    filenames: tuple[str, ...] = ()
    #: The folder under ``codekb/queries/`` with its ``tags.scm`` and ``imports.scm``.
    queries: str = ''

    @property
    def query_dir(self) -> str:
        return self.queries or self.name


LANGUAGES: tuple[Language, ...] = (
    Language('python', 1, ('.py', '.pyi'), 'tree-sitter-python', 'tree_sitter_python'),
    Language('javascript', 1, ('.js', '.jsx', '.mjs', '.cjs'), 'tree-sitter-javascript', 'tree_sitter_javascript'),
    Language('typescript', 1, ('.ts', '.mts', '.cts'), 'tree-sitter-typescript', 'tree_sitter_typescript',
             'language_typescript'),
    Language('tsx', 1, ('.tsx',), 'tree-sitter-typescript', 'tree_sitter_typescript', 'language_tsx',
             queries='typescript'),
    Language('java', 1, ('.java',), 'tree-sitter-java', 'tree_sitter_java'),
    Language('kotlin', 1, ('.kt', '.kts'), 'tree-sitter-kotlin', 'tree_sitter_kotlin'),
    Language('go', 1, ('.go',), 'tree-sitter-go', 'tree_sitter_go'),
    Language('rust', 1, ('.rs',), 'tree-sitter-rust', 'tree_sitter_rust'),
    Language('c', 2, ('.c', '.h'), 'tree-sitter-c', 'tree_sitter_c'),
    Language('cpp', 2, ('.cc', '.cpp', '.cxx', '.hh', '.hpp', '.hxx'), 'tree-sitter-cpp', 'tree_sitter_cpp'),
    Language('c_sharp', 2, ('.cs',), 'tree-sitter-c-sharp', 'tree_sitter_c_sharp'),
    Language('ruby', 2, ('.rb', '.rake', '.gemspec'), 'tree-sitter-ruby', 'tree_sitter_ruby',
             filenames=('Rakefile', 'Gemfile')),
    Language('php', 2, ('.php',), 'tree-sitter-php', 'tree_sitter_php', 'language_php'),
    Language('scala', 2, ('.scala', '.sc'), 'tree-sitter-scala', 'tree_sitter_scala'),
    Language('swift', 2, ('.swift',), 'tree-sitter-swift', 'tree_sitter_swift'),
    Language('bash', 2, ('.sh', '.bash'), 'tree-sitter-bash', 'tree_sitter_bash'),
)
BY_NAME = {language.name: language for language in LANGUAGES}
_BY_EXTENSION = {extension: language for language in LANGUAGES for extension in language.extensions}
_BY_FILENAME = {filename: language for language in LANGUAGES for filename in language.filenames}
#: The grammar wheels, once each (TypeScript's serves TSX too).
PACKAGES = tuple(sorted({language.package for language in LANGUAGES}))


def for_path(path: str) -> Language | None:
    """The language a repository path is parsed as, or None (a file listed by its kind only)."""
    base = path.rsplit('/', 1)[-1]
    if base in _BY_FILENAME:
        return _BY_FILENAME[base]
    dot = base.rfind('.')
    return _BY_EXTENSION.get(base[dot:].lower()) if dot > 0 else None

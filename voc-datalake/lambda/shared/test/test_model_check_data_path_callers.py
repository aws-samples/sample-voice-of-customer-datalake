"""Who walks the data path. The data path (ingestion) is never refused by the model check, only re-ordered and counted:
its one walk is never cut and Bedrock is the judge there. Jobs and runs that call a model stay refused by the check
(the callers that send their own request, the persona importer and the logo pick, meet Bedrock's own refusal when
nothing passes, and their refusal is counted at their resolution). So each way onto the data path is held to the
callers allowed:

* ``never_refused`` (shared/converse.py, keyword only): ``converse``'s and ``converse_blocks``' data-path walk;
* ``run_on_data_path`` and ``data_path_chain``: that walk, built in converse; the manual import walks its request
  with ``run_on_data_path`` and the web reviews ingestor's web search read with ``data_path_chain``;
* ``fallback_chain(..., verdicts=...)``: a walk by verdicts given, not the cached check's, which counts nothing (the
  AI models page's reads and the data path's own walk);
* ``invoke_bedrock_llm`` (processor/handler.py), ``summarise_attachments``, ``_parse_job``, ``_model_completion`` and
  ``_web_search``: the functions that walk it, each held to its one caller on ingestion's path (the processor's
  enrichment step, email intake's summaries, the manual import's job, the ingestor's page read and its web search
  step), so a job or a run cannot reach the walk one call removed; and ``WebReviewsIngestor``, whose default
  completion is the page read's walk, held to the Lambda's own handler.

This scans every production module of lambda/ and plugins/ (never a test), the whole of each: functions, class bodies
and module-level code (a ``functools.partial``, a dict of options). A use is any load of one of the names (called,
passed on as a value, bound anew; an imported alias resolved), a constant string equal to one of them or to the
keyword anywhere (a key, ``setdefault('never_refused', ...)``, ``dict.fromkeys``, ``getattr``; such a string has no
other use, and a module's ``__all__`` list is skipped), a keyword set to anything but a plain ``False``, and
``fallback_chain`` given ``verdicts=``, ``**`` keywords, passed on as a value or named as a string; each is named
by the top-level function it is in, a class's method by ``Class.method`` (the rest of a class by the class), and
``<module>`` outside any. A use anywhere else fails here.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Final

REPO: Final = Path(__file__).resolve().parents[3]
SCANNED: Final = ('lambda', 'plugins')
KEYWORDS: Final = frozenset({'never_refused'})
CALLS: Final = frozenset({'data_path_chain', 'run_on_data_path', 'invoke_bedrock_llm', 'summarise_attachments',
                          '_parse_job', '_model_completion', '_web_search', 'WebReviewsIngestor'})
#: ``fallback_chain`` with ``verdicts=`` (any value) is a use too, and so is ``fallback_chain`` given verdicts another
#: way: passed on as a value (a ``partial``, a rebinding), called with ``**`` keywords, or named as a string.
GIVEN_VERDICTS: Final = 'fallback_chain(verdicts=)'
CHAIN: Final = 'fallback_chain'
#: (module, top-level function or class, the use): each the one allowed.
ALLOWED: Final = frozenset({
    ('lambda/shared/converse.py', 'converse', 'never_refused'),                   # (its hand-on to converse_detailed)
    ('lambda/shared/converse.py', 'converse_detailed', 'run_on_data_path'),        # (the data path's walk, converse's)
    ('lambda/shared/converse.py', 'converse_blocks', 'run_on_data_path'),          # (the same for one blocks request)
    ('lambda/shared/converse.py', 'run_on_data_path', 'data_path_chain'),          # (the walk, built once)
    ('lambda/shared/model_config.py', 'data_path_chain', GIVEN_VERDICTS),         # (its capacity chain, unordered)
    ('lambda/api/settings_handler.py', '_fallback_of', GIVEN_VERDICTS),           # (the page's read of a row)
    ('lambda/api/settings_handler.py', '_default_of', GIVEN_VERDICTS),
    ('lambda/processor/handler.py', 'invoke_bedrock_llm', 'never_refused'),       # (the processor's enrichment)
    ('lambda/processor/handler.py', '_enrichment_steps', 'invoke_bedrock_llm'),   # (its workspace's model step)
    ('lambda/email_intake/model_calls.py', 'summarise_attachments', 'never_refused'),  # (ingestion: the summaries)
    ('lambda/api/manual_import_processor.py', '_parse_job', 'run_on_data_path'),   # (a person's import: ingestion)
    ('plugins/web_reviews/ingestor/handler.py', '_model_completion', 'never_refused'),  # (reviews read off a page)
    ('plugins/web_reviews/ingestor/handler.py', 'WebReviewsIngestor._web_search', 'data_path_chain'),  # (a web read)
    # (and who calls each function above that walks it: only ingestion's own path)
    ('lambda/email_intake/intake.py', '_summaries', 'summarise_attachments'),             # (an email's attachments)
    ('lambda/api/manual_import_processor.py', 'process_job', '_parse_job'),               # (the import's job)
    ('plugins/web_reviews/ingestor/handler.py', 'WebReviewsIngestor.__init__', '_model_completion'),  # (a page's read)
    ('plugins/web_reviews/ingestor/handler.py', 'WebReviewsIngestor._bedrock_step', '_web_search'),   # (its step)
    ('plugins/web_reviews/ingestor/handler.py', 'lambda_handler', 'WebReviewsIngestor'),  # (the ingestor built: its run)
})


def _modules() -> list[Path]:
    paths = []
    for top in SCANNED:
        for path in sorted((REPO / top).rglob('*.py')):
            parts = path.relative_to(REPO).parts
            if any(part in ('test', 'tests', '__pycache__') for part in parts) or path.name.startswith('test_'):
                continue
            paths.append(path)
    return paths


def _aliases(tree: ast.Module) -> dict[str, str]:
    """Each name an import binds to one of ``CALLS`` or ``fallback_chain`` under another name (``as``)."""
    wanted = CALLS | {CHAIN}
    return {alias.asname: alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
            for alias in node.names if alias.name in wanted and alias.asname}


def _called(node: ast.Call, aliases: dict[str, str]) -> str | None:
    func = node.func
    name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
    return aliases.get(name, name) if name else None


def _found_in(node: ast.AST, aliases: dict[str, str], called: set[int]) -> set[str]:
    """The uses ``node`` itself makes (not its children's); ``called``: the ids of the nodes some call calls."""
    found: set[str] = set()
    if isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, ast.Load):
        # (called, passed on as a value, bound anew: ``partial(run_on_data_path, ...)``, ``walk = ...``, ``submit(...)``)
        name = aliases.get(*(node.id,) * 2) if isinstance(node, ast.Name) else node.attr
        if name in CALLS:
            found.add(name)
        elif name == CHAIN and id(node) not in called:  # (fallback_chain passed on: a partial or a rebinding)
            found.add(GIVEN_VERDICTS)
    elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in KEYWORDS | CALLS | {CHAIN}:
        # (a name spelled as a string: a key, ``fromkeys``, ``getattr``; it has no other use)
        found.add(GIVEN_VERDICTS if node.value == CHAIN else node.value)
    elif isinstance(node, ast.Call):
        for keyword in node.keywords:
            plain_false = isinstance(keyword.value, ast.Constant) and keyword.value.value is False
            if keyword.arg in KEYWORDS and not plain_false:
                found.add(keyword.arg)
            if _called(node, aliases) == CHAIN and keyword.arg in ('verdicts', None):  # (None: a ** keyword)
                found.add(GIVEN_VERDICTS)
    return found


def _owned(top: ast.stmt) -> list[tuple[str, ast.AST]]:
    """``top`` split by who owns each part: a function its name; a class each method by ``Class.method``, the rest of
    its body by the class; anything else ``<module>``."""
    if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return [(top.name, top)]
    if isinstance(top, ast.ClassDef):
        return [(f'{top.name}.{part.name}' if isinstance(part, (ast.FunctionDef, ast.AsyncFunctionDef)) else top.name,
                 part) for part in [*top.decorator_list, *top.bases, *top.keywords, *top.body]]
    return [('<module>', top)]


def _exports(top: ast.stmt) -> bool:
    """``__all__ = [...]``: a module's export list names its functions as strings, which is no use of them."""
    return isinstance(top, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '__all__' for t in top.targets)


def _uses(path: Path, root: Path = REPO) -> set[tuple[str, str, str]]:
    """Each (module, its owner: the top-level function, the class's method or the class, or ``<module>``, the use)."""
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    module, aliases = path.relative_to(root).as_posix(), _aliases(tree)
    called = {id(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
    uses: set[tuple[str, str, str]] = set()
    for top in tree.body:
        if _exports(top):
            continue
        for owner, part in _owned(top):
            for node in ast.walk(part):
                uses |= {(module, owner, use) for use in _found_in(node, aliases, called)}
    return uses


def _all_uses() -> set[tuple[str, str, str]]:
    uses: set[tuple[str, str, str]] = set()
    for path in _modules():
        uses |= _uses(path)
    return uses


def test_only_the_data_path_walks_past_the_model_check():
    assert _all_uses() - ALLOWED == set(), (
        'only the data path (ingestion) may walk past the model check (never refused, only re-ordered and counted; '
        'Bedrock the judge): jobs and runs stay refused')


def test_every_allowed_use_is_still_there():
    assert ALLOWED - _all_uses() == set()  # (a stale entry would let a new caller in under its name)


def test_a_use_outside_any_function_an_alias_and_a_string_key_are_seen(tmp_path):
    # (a module-level partial or options dict, an aliased import, a key set by name, a walk passed on as a value or
    # looked up by name: how a new caller would slip in; an export list is no use)
    lib = tmp_path / 'lambda'
    lib.mkdir()
    (lib / 'job.py').write_text("import functools\nfrom shared import converse\n"
                                "from shared.converse import converse_detailed, run_on_data_path as walk\n"
                                "__all__ = ['data_path_chain']\n"
                                "JUDGED = functools.partial(converse_detailed, never_refused=True)\n"
                                "PASSED = functools.partial(walk, 'utility')\n"
                                "def go(options):\n    options.setdefault('never_refused', True)\n"
                                "    return walk('utility', print)\n"
                                "def keys():\n    return dict.fromkeys(('never_refused',), True)\n"
                                "def looked_up():\n    return getattr(converse, 'data_path_chain')\n"
                                "def submitted(pool):\n    return pool.submit(converse.run_on_data_path, 'utility', print)\n"
                                "from shared.model_config import fallback_chain\n"
                                "UNCHECKED = functools.partial(fallback_chain, verdicts=None)\n"
                                "def rebound(p, s):\n    chain = fallback_chain\n    return chain(p, s, verdicts=None)\n"
                                "def unpacked(p, s):\n    return fallback_chain(p, s, **{'verdicts': None})\n"
                                "def by_name(module):\n    return getattr(module, 'fallback_chain')\n"
                                "def checked(p, s):\n    return fallback_chain(p, s)\n"
                                "class Job:\n    def walked(self):\n        return walk('utility', print)\n"
                                "from shared import model_config\n"
                                "from shared.model_config import fallback_chain as fc\n"
                                "def aliased(p, s):\n    return fc(p, s, verdicts=None)\n"
                                "def by_attribute():\n"
                                "    return functools.partial(model_config.fallback_chain, verdicts=None)\n",
                                encoding='utf-8')
    uses = {(owner, use) for _module, owner, use in _uses(lib / 'job.py', tmp_path)}
    assert uses == {('<module>', 'never_refused'), ('<module>', 'run_on_data_path'), ('go', 'never_refused'),
                    ('go', 'run_on_data_path'), ('keys', 'never_refused'), ('looked_up', 'data_path_chain'),
                    ('submitted', 'run_on_data_path'), ('<module>', GIVEN_VERDICTS), ('rebound', GIVEN_VERDICTS),
                    ('unpacked', GIVEN_VERDICTS), ('by_name', GIVEN_VERDICTS), ('Job.walked', 'run_on_data_path'),
                    ('aliased', GIVEN_VERDICTS), ('by_attribute', GIVEN_VERDICTS)}

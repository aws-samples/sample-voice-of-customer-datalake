"""Who walks the data path. The data path (ingestion) is never refused by the model check, only re-ordered and counted:
its one walk is never cut and Bedrock is the judge there. Jobs and runs that call a model stay refused by the check
(every ``converse_blocks`` call off the data path, the persona importer, the logo pick, the design references' and
design vision's image reads and the library worker, is refused in the check's words before any model call when nothing
passes, 8.01.00; the persona importer's and the logo pick's refusal counted at their resolution). So each way onto the
data path is held to the
callers allowed:

* ``never_refused`` (shared/converse.py, keyword only): ``converse``'s and ``converse_blocks``' data-path walk;
* ``run_on_data_path`` and ``data_path_chain``: that walk, built in converse; the manual import walks its request
  with ``run_on_data_path``, and so does the web reviews ingestor's web search read (``read_on_data_path``);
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
``fallback_chain`` given ``verdicts=``, ``**`` keywords, passed on as a value or named as a string. ``model_pick.walk``
is a use however it is reached: imported by name (any alias), as an attribute of any name the ``model_pick`` module is
bound to or of a dotted ``....model_pick``, or by ``getattr`` on it; and so is any import of the web reviews ingestor's
handler module (by its dotted path, ``from ...ingestor import handler``, a string naming it as
``importlib.import_module`` takes, or a bare ``handler`` inside the ingestor's own folder, its Lambda's path). Each
is named by the top-level function it is in, a class's method by ``Class.method`` (the rest of a class by the class),
and ``<module>`` outside any. A use anywhere else fails here.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Final

import pytest

from shared.test.source_trees import FileScan

#: One worker runs this module's tests, so its scans share one parse or scan of each file (shared/test/source_trees.py).
pytestmark = pytest.mark.xdist_group(__name__)

REPO: Final = Path(__file__).resolve().parents[3]
SCANNED: Final = ('lambda', 'plugins')
KEYWORDS: Final = frozenset({'never_refused'})
CALLS: Final = frozenset({'data_path_chain', 'run_on_data_path', 'invoke_bedrock_llm', 'summarise_attachments',
                          '_parse_job', '_model_completion', '_web_search', 'read_on_data_path', 'WebReviewsIngestor'})
#: ``fallback_chain`` with ``verdicts=`` (any value) is a use too, and so is ``fallback_chain`` given verdicts another
#: way: passed on as a value (a ``partial``, a rebinding), called with ``**`` keywords, or named as a string.
GIVEN_VERDICTS: Final = 'fallback_chain(verdicts=)'
CHAIN: Final = 'fallback_chain'
#: ``shared.model_pick.walk``: a walk by verdicts a caller gives (None: every model), the same way past the check.
PICK_WALK: Final = 'model_pick.walk'
#: The web reviews ingestor's handler module: its Lambda entry point runs the ingestor, which walks the data path.
INGESTOR_HANDLER: Final = 'web_reviews.ingestor.handler'
INGESTOR_PACKAGE: Final = 'web_reviews.ingestor'
#: The ingestor's own folder, where its Lambda runs with the folder on the path (a bare ``handler`` is its module).
INGESTOR_DIR: Final = 'plugins/web_reviews/ingestor/'
PICK_MODULE: Final = 'model_pick'
#: (module, top-level function or class, the use): each the one allowed.
ALLOWED: Final = frozenset({
    ('lambda/shared/converse.py', 'converse', 'never_refused'),                   # (its hand-on to converse_detailed)
    ('lambda/shared/converse.py', 'converse_detailed', 'run_on_data_path'),        # (the data path's walk, converse's)
    ('lambda/shared/converse.py', 'converse_blocks', 'run_on_data_path'),          # (the same for one blocks request)
    ('lambda/shared/converse.py', 'run_on_data_path', 'data_path_chain'),          # (the walk, built once)
    ('lambda/shared/model_config.py', 'data_path_chain', GIVEN_VERDICTS),         # (its capacity chain, unordered)
    ('lambda/shared/model_config.py', 'fallback_chain', PICK_WALK),               # (the call path's one walk)
    # (an engineering run's start: the stored check's verdicts, a failing model within its own line)
    ('lambda/engineering/runtime/model_check_start.py', '_passing_in_line', PICK_WALK),
    # (8.01.00, G178: the product-doc extractor, a stdlib bundle, judges its image call by the stored check's verdicts
    # and refuses when nothing passes: off the data path, never a way past the check)
    ('lambda/product_doc_extractor/handler.py', '_checked_model_id', PICK_WALK),
    ('lambda/api/settings_handler.py', '_fallback_of', GIVEN_VERDICTS),           # (the page's read of a row)
    ('lambda/api/settings_handler.py', '_default_of', GIVEN_VERDICTS),
    ('lambda/processor/handler.py', 'invoke_bedrock_llm', 'never_refused'),       # (the processor's enrichment)
    ('lambda/processor/handler.py', '_enrichment_steps', 'invoke_bedrock_llm'),   # (its workspace's model step)
    ('lambda/email_intake/model_calls.py', 'summarise_attachments', 'never_refused'),  # (ingestion: the summaries)
    ('lambda/api/manual_import_processor.py', '_parse_job', 'run_on_data_path'),   # (a person's import: ingestion)
    ('plugins/web_reviews/ingestor/handler.py', '_model_completion', 'never_refused'),  # (reviews read off a page)
    ('plugins/web_reviews/ingestor/web_search_reader.py', 'read_on_data_path', 'run_on_data_path'),  # (a web read)
    ('plugins/web_reviews/ingestor/handler.py', 'WebReviewsIngestor._web_search', 'read_on_data_path'),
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
    """Each name an import binds to one of ``CALLS`` or ``fallback_chain`` under another name (``as``), each name
    ``shared.model_pick``'s ``walk`` is bound to (as ``PICK_WALK``), and each name the ``model_pick`` module itself is
    bound to (as ``PICK_MODULE``: ``from shared import model_pick as mp``, ``import shared.model_pick as mp``)."""
    wanted = CALLS | {CHAIN}
    bound = {alias.asname: alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
             for alias in node.names if alias.name in wanted and alias.asname}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and (node.module or '').endswith(PICK_MODULE):
            bound.update({alias.asname or alias.name: PICK_WALK for alias in node.names if alias.name == 'walk'})
        elif isinstance(node, ast.ImportFrom):
            bound.update({alias.asname or alias.name: PICK_MODULE for alias in node.names
                          if alias.name == PICK_MODULE})
        elif isinstance(node, ast.Import):
            bound.update({alias.asname: PICK_MODULE for alias in node.names
                          if alias.asname and alias.name.split('.')[-1] == PICK_MODULE})
    return bound


def _is_pick_module(node: ast.AST, aliases: dict[str, str]) -> bool:
    """Whether ``node`` names the ``model_pick`` module: a name bound to it, the bare name, or a dotted
    ``....model_pick``."""
    if isinstance(node, ast.Name):
        return node.id == PICK_MODULE or aliases.get(node.id) == PICK_MODULE
    return isinstance(node, ast.Attribute) and node.attr == PICK_MODULE


def _imports_the_handler(node: ast.Import | ast.ImportFrom, in_ingestor: bool) -> bool:
    """Whether the import loads the ingestor's handler module (``in_ingestor``: the importing module is in its folder,
    so a bare ``handler`` is it)."""
    if isinstance(node, ast.Import):
        return any(alias.name.endswith(INGESTOR_HANDLER) or (in_ingestor and alias.name == 'handler')
                   for alias in node.names)
    module = node.module or ''
    if module.endswith(INGESTOR_HANDLER) or (in_ingestor and node.level == 0 and module == 'handler'):
        return True
    from_package = module.endswith(INGESTOR_PACKAGE) or (in_ingestor and node.level == 1 and not module)
    return from_package and any(alias.name == 'handler' for alias in node.names)


def _called(node: ast.Call, aliases: dict[str, str]) -> str | None:
    func = node.func
    name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
    return aliases.get(name, name) if name else None


def _found_in_call(node: ast.Call, aliases: dict[str, str]) -> set[str]:
    """The uses a call itself makes: ``getattr`` of ``walk`` on the ``model_pick`` module, the keyword set to anything
    but a plain ``False``, ``fallback_chain`` given ``verdicts=`` or ``**`` keywords."""
    found: set[str] = set()
    if isinstance(node.func, ast.Name) and node.func.id == 'getattr' and len(node.args) >= 2 \
            and _is_pick_module(node.args[0], aliases) \
            and isinstance(node.args[1], ast.Constant) and node.args[1].value == 'walk':
        found.add(PICK_WALK)  # (``getattr(model_pick, 'walk')``)
    for keyword in node.keywords:
        plain_false = isinstance(keyword.value, ast.Constant) and keyword.value.value is False
        if keyword.arg in KEYWORDS and not plain_false:
            found.add(keyword.arg)
        if _called(node, aliases) == CHAIN and keyword.arg in ('verdicts', None):  # (None: a ** keyword)
            found.add(GIVEN_VERDICTS)
    return found


def _found_in(node: ast.AST, aliases: dict[str, str], called: set[int], *, in_ingestor: bool = False) -> set[str]:
    """The uses ``node`` itself makes (not its children's); ``called``: the ids of the nodes some call calls;
    ``in_ingestor``: the module is in the ingestor's own folder."""
    found: set[str] = set()
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        if _imports_the_handler(node, in_ingestor):
            found.add(INGESTOR_HANDLER)
    elif isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, ast.Load):
        # (called, passed on as a value, bound anew: ``partial(run_on_data_path, ...)``, ``walk = ...``, ``submit(...)``)
        name = aliases.get(*(node.id,) * 2) if isinstance(node, ast.Name) else node.attr
        if isinstance(node, ast.Attribute) and name == 'walk' and _is_pick_module(node.value, aliases):
            name = PICK_WALK
        if name in CALLS | {PICK_WALK}:
            found.add(name)
        elif name == CHAIN and id(node) not in called:  # (fallback_chain passed on: a partial or a rebinding)
            found.add(GIVEN_VERDICTS)
    elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.endswith(INGESTOR_HANDLER):
        found.add(INGESTOR_HANDLER)  # (the module named as a string: ``importlib.import_module``)
    elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in KEYWORDS | CALLS | {CHAIN}:
        # (a name spelled as a string: a key, ``fromkeys``, ``getattr``; it has no other use)
        found.add(GIVEN_VERDICTS if node.value == CHAIN else node.value)
    elif isinstance(node, ast.Call):
        found |= _found_in_call(node, aliases)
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


def _uses(path: Path, root: Path = REPO, source: str | None = None) -> set[tuple[str, str, str]]:
    """Each (module, its owner: the top-level function, the class's method or the class, or ``<module>``, the use)."""
    tree = ast.parse(path.read_text(encoding='utf-8') if source is None else source, filename=str(path))
    module, aliases = path.relative_to(root).as_posix(), _aliases(tree)
    called = {id(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
    in_ingestor = module.startswith(INGESTOR_DIR)
    uses: set[tuple[str, str, str]] = set()
    for top in tree.body:
        if _exports(top):
            continue
        for owner, part in _owned(top):
            for node in ast.walk(part):
                uses |= {(module, owner, use) for use in _found_in(node, aliases, called, in_ingestor=in_ingestor)}
    return uses


#: Each production module's uses, once for the two tests that read every module.
_USES: Final = FileScan(lambda path, source: _uses(path, REPO, source))


def _all_uses() -> set[tuple[str, str, str]]:
    uses: set[tuple[str, str, str]] = set()
    for path in _modules():
        uses |= _USES(path)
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
                                "    return functools.partial(model_config.fallback_chain, verdicts=None)\n"
                                "from shared import model_pick\n"
                                "from shared.model_pick import walk as unchecked\n"
                                "def own_walk(p):\n    return unchecked(p, (), None, {}, None, home=None)\n"
                                "def own_walk_attr(p):\n    return model_pick.walk(p, (), None, {}, None, home=None)\n"
                                "def runs_the_ingestor(event):\n"
                                "    from web_reviews.ingestor.handler import lambda_handler\n"
                                "    return lambda_handler(event, None)\n"
                                "from shared import model_pick as mp\n"
                                "import shared.model_pick as picks\n"
                                "import shared.model_pick\n"
                                "def walk_by_alias(p):\n    return mp.walk(p, (), None, {}, None, home=None)\n"
                                "def walk_by_import_alias(p):\n    return picks.walk(p, (), None, {}, None, home=None)\n"
                                "def walk_dotted(p):\n    return shared.model_pick.walk(p, (), None, {}, None, home=None)\n"
                                "def walk_looked_up():\n    return getattr(mp, 'walk')\n"
                                "def walk_of_another_module(steps):\n    return steps.walk()\n"
                                "def ingestor_by_package():\n    from web_reviews.ingestor import handler\n"
                                "    return handler\n"
                                "def ingestor_by_name(importlib):\n"
                                "    return importlib.import_module('plugins.web_reviews.ingestor.handler')\n"
                                "def another_handler():\n    import handler\n    return handler\n",
                                encoding='utf-8')
    uses = {(owner, use) for _module, owner, use in _uses(lib / 'job.py', tmp_path)}
    assert uses == {('<module>', 'never_refused'), ('<module>', 'run_on_data_path'), ('go', 'never_refused'),
                    ('go', 'run_on_data_path'), ('keys', 'never_refused'), ('looked_up', 'data_path_chain'),
                    ('submitted', 'run_on_data_path'), ('<module>', GIVEN_VERDICTS), ('rebound', GIVEN_VERDICTS),
                    ('unpacked', GIVEN_VERDICTS), ('by_name', GIVEN_VERDICTS), ('Job.walked', 'run_on_data_path'),
                    ('aliased', GIVEN_VERDICTS), ('by_attribute', GIVEN_VERDICTS), ('own_walk', PICK_WALK),
                    ('own_walk_attr', PICK_WALK), ('runs_the_ingestor', INGESTOR_HANDLER),
                    ('walk_by_alias', PICK_WALK), ('walk_by_import_alias', PICK_WALK), ('walk_dotted', PICK_WALK),
                    ('walk_looked_up', PICK_WALK), ('ingestor_by_package', INGESTOR_HANDLER),
                    ('ingestor_by_name', INGESTOR_HANDLER)}


def test_a_bare_handler_import_is_the_ingestors_only_inside_its_folder(tmp_path):
    # (its Lambda runs with the folder on the path: a sibling module's ``import handler`` or ``from . import handler``
    # loads the ingestor's handler; anywhere else a bare ``handler`` is another Lambda's)
    folder = tmp_path / 'plugins' / 'web_reviews' / 'ingestor'
    folder.mkdir(parents=True)
    source = ("def bare():\n    import handler\n    return handler\n"
              "def bare_from():\n    from handler import lambda_handler\n    return lambda_handler\n"
              "def relative():\n    from . import handler\n    return handler\n")
    (folder / 'sibling.py').write_text(source, encoding='utf-8')
    elsewhere = tmp_path / 'lambda' / 'jobs'
    elsewhere.mkdir(parents=True)
    (elsewhere / 'other.py').write_text(source, encoding='utf-8')
    assert {(owner, use) for _m, owner, use in _uses(folder / 'sibling.py', tmp_path)} == {
        ('bare', INGESTOR_HANDLER), ('bare_from', INGESTOR_HANDLER), ('relative', INGESTOR_HANDLER)}
    assert _uses(elsewhere / 'other.py', tmp_path) == set()

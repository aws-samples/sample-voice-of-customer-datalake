"""``scripts/workspaces/migration_families.py`` held to the code's real writers (3h-M1b): every partition-key form the
Lambda code writes, as a literal (a dict's ``'pk'``, or a constant named ``*_PK``, ``*_PARTITION``, ``*PK_PREFIX``,
``*_LOOKUP_PREFIX``: a routing row's), is
placed in a family, or named here with why it is not: an index's partition value (never a table's key), an attribute
name, a workspace's own form, or a form the design does not place yet (the CHANGELOG's "Found": it refuses as
unplaced). A new writer's form fails here until the migration places it or names it.
"""
from __future__ import annotations

import ast
import sys
from collections.abc import Iterator
from functools import cache

import pytest

from shared.test.repo_paths import load_module_from_path, repo_root

_FAMILIES = repo_root() / 'scripts' / 'workspaces' / 'migration_families.py'
_LAMBDA = repo_root() / 'lambda'

#: An index's partition value, never a table's partition key (its writer puts it in ``gsi1pk``).
INDEX_ONLY = frozenset({'AGENTS', 'WORKFLOWS', 'RUNS_ACTIVE', 'ASKS', 'BOARDS', 'FRS', 'TYPE#PROJECT',
                        # (8.00.00, cdk-01) the deployment's counters on gsi2-by-workspace-counter (shared/metric_keys.py
                        # DEPLOYMENT_COUNTERS_PARTITION): a counter row's ``ws_counter`` value, its row keyed METRIC#
                        'COUNTERS'})
#: Constants that name a key attribute, not a key.
ATTRIBUTE_NAMES = frozenset({'gsi4pk', 'gsi5pk', 'source', 'work_partition',
                             # (8.00.00, W7b) a brief citation index row's naming of its brief row's partition,
                             # and (item 6) a conversation's or memory's index row's of its artifact's
                             'brief_pk', 'artifact_pk',
                             # (8.00.00, R3) the review-date index's partition attribute (shared/feedback_partitions.py)
                             'gsi6pk'})
#: The part after ``WS#{ws}#`` of a workspace's own partition, a constant its builder joins to the workspace: no
#: deployment row has it (8.00.00: a workspace's paste parse jobs, shared/manual_import_jobs.py, the deployment's being
#: ``MANUAL_IMPORT#{job}``; a workspace's tokens of the day, the product-document extractor's stdlib mirror of
#: shared/ws_repo.py ``token_day_pk``).
WORKSPACE_PARTS = frozenset({'MANUAL_IMPORT', 'TOKENS'})
#: Forms the design does not place yet, each refusing as unplaced, with the table its writer uses.
#: (8.00.00 placed the morning brief's rows: migration_briefs.py; stream A4 the setup guide's,
#: ``SETTINGS#engineering_setup``, the last.)
KNOWN_UNPLACED: dict[str, str] = {}
#: A placeholder's stand-in, so an f-string's form can be classified (a deployment's literal ``default`` included).
_STAND_IN = 'default'


@pytest.fixture(scope='module')
def families():
    loaded = 'migration_families' in sys.modules
    module = load_module_from_path('migration_families', _FAMILIES)
    yield module
    if not loaded:
        sys.modules.pop('migration_families', None)


def _head(node: ast.AST) -> str | None:
    """A literal key's text, an f-string's up to its first placeholder followed by a stand-in; None for anything
    built otherwise."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr) and node.values:
        first = node.values[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            return first.value + _STAND_IN
    return None


def _writes(tree: ast.AST) -> Iterator[str]:
    for node in ast.walk(tree):
        target = value = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target, value = node.target.id, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target, value = node.targets[0].id, node.value
        if (target and target.endswith(('_PK', '_PARTITION', 'PK_PREFIX', '_LOOKUP_PREFIX')) and value is not None
                and (text := _head(value)) is not None):
            yield text
        if isinstance(node, ast.Dict):
            for key, item in zip(node.keys, node.values, strict=True):
                if isinstance(key, ast.Constant) and key.value == 'pk' and (text := _head(item)) is not None:
                    yield text


@cache
def written() -> dict[str, frozenset[str]]:
    """Each literal partition-key form the production Lambda code writes, with the files that write it."""
    found: dict[str, set[str]] = {}
    for path in sorted(_LAMBDA.rglob('*.py')):
        parts = path.relative_to(_LAMBDA).parts
        if 'test' in parts or 'tests' in parts or 'layers' in parts or path.name.startswith('test_'):
            continue
        for text in _writes(ast.parse(path.read_text('utf-8'))):
            found.setdefault(text, set()).add(str(path.relative_to(repo_root())))
    return {text: frozenset(paths) for text, paths in found.items()}


def _placed_somewhere(families, pk: str) -> bool:
    """A family's form claims ``pk`` in some table (as its partition key: any sort key, or a form's own sort key when
    it names one; the partitions placed only that way are pinned below)."""
    return any(form.matches(pk, form.sk or '') for form in families.FORMS if form.kind != families.UNPLACED)


def test_the_partitions_placed_only_at_a_named_sort_key_are_pinned(families):
    """The sweep sees partition texts only, so a partition whose every form names its sort key passes it whatever sort
    key the code writes: each is named here, reviewed (M1's ``classify`` still refuses its other sort keys)."""
    placed = [form for form in families.FORMS if form.kind != families.UNPLACED]
    only_at_a_sort_key = {form.key for form in placed if form.sk is not None
                          and not any(other.sk is None and other.matches(form.key) for other in placed)}
    # `MIGRATION#freeze`: its one row, `freeze` (shared/migration_freeze.py); (stream A4) `SETTINGS#engineering_setup`:
    # the guide's `config` and its history's `LOG#…` (shared/agents_engineering_setup_routes.py, engineering_settings_rows.py)
    assert only_at_a_sort_key == {'MIGRATION#freeze', 'SETTINGS#engineering_setup'}


def test_every_form_the_code_writes_is_placed_or_named(families):
    named = INDEX_ONLY | ATTRIBUTE_NAMES | WORKSPACE_PARTS | set(KNOWN_UNPLACED)
    unaccounted = {text: sorted(paths) for text, paths in written().items()
                   if text not in named and not text.startswith('WS#') and text != _STAND_IN
                   and not any(text.startswith(prefix) for prefix in KNOWN_UNPLACED if prefix.endswith('#'))
                   and not _placed_somewhere(families, text)}
    assert unaccounted == {}, (
        'Partition-key forms the code writes that no family places: give each a form in migration_families.py '
        '(and its row in docs/multi-workspace.md), or name it here with why.')


def test_the_sweep_finds_the_writers_it_is_meant_to():
    """The sweep reads both shapes: a dict's 'pk' and a key constant (else it would pass by finding nothing)."""
    found = written()
    assert 'lambda/shared/memory_store.py' in found.get('MEMIMPORT', frozenset())  # a constant, IMPORT_PK
    # a dict's f-string pk (feedback_keys.py's SOURCE# moved to shared/feedback_partitions.py in 8.00.00)
    assert any('participants_asks.py' in path for path in found[f'TOKEN#{_STAND_IN}'])
    assert 'lambda/shared/ws_repo.py' in found.get('VOTE#', frozenset())  # a routing row's constant, VOTE_LOOKUP_PREFIX
    assert len(found) > 100


@pytest.mark.parametrize('pk', ['111122223333#x', '1PROJECT#x', 'A@B.C#x', 'A.B#x', 'NAME@EXAMPLE.COM'])
def test_a_head_that_could_be_an_id_or_an_address_is_never_shown(families, pk):
    """Only a capitals name is a form's name: a digit first (an account, an id) or an address's characters are not."""
    assert families.shown_form(pk) == families.HIDDEN_FORM


_WS = 'ws_01HZY5W2X3C4V5B6N7M8K9J0H1'


@pytest.mark.parametrize(('pk', 'workspaces'), [
    (f'WS#{_WS}', True), (f'WS#{_WS}#SETTINGS#brand', True),
    (f'WS#{_WS}X', False),  # not a workspace id: a longer token
    (f'WS#{_WS}_x', False),
    (f'WS#{_WS}x#SETTINGS', False),
    (f'AUDIT#WS#{_WS}', False),  # a deployment row naming a workspace inside its key
    (f'X#WS#{_WS}#Y', False)])
def test_a_row_is_a_workspaces_only_when_its_key_starts_with_a_whole_workspace_id(families, pk, workspaces):
    assert (families.classify('voc-aggregates', pk) is None) is workspaces


@pytest.mark.parametrize(('form', 'table'), sorted(KNOWN_UNPLACED.items()))
def test_each_form_the_design_does_not_place_yet_refuses_as_unplaced(families, form, table):
    pk = form + 'x' if form.endswith('#') else form
    assert families.classify(table, pk, 'META').kind == families.UNPLACED


@pytest.mark.parametrize('value', sorted(INDEX_ONLY))
def test_an_index_only_value_is_not_a_form(families, value):
    """Each is an index's partition value: no form claims it in a table (a Scan of the table never meets it)."""
    assert not any(form.key == value for form in families.FORMS)


def test_each_named_writer_exists_in_the_code():
    """Nothing named here is stale: every index value, attribute name and unplaced form the sweep allows is one the
    code still writes (an unplaced one found by the sweep, or by its writer's own words)."""
    found = written()
    for value in INDEX_ONLY | ATTRIBUTE_NAMES:
        assert value in found, value
    sources = ''.join(path.read_text('utf-8') for path in (_LAMBDA / 'shared').glob('*.py'))
    for form in KNOWN_UNPLACED:
        assert form in found or f"'{form}" in sources or f'``{form}' in sources, form

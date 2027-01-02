"""Every settings row of the deployment, with its scope: per workspace or for the whole deployment
(docs/multi-workspace.md, "Per-workspace configuration", whose table says why each kind has its scope; decisions 6,
7, 10 and 13).

Today every settings row has one deployment-wide key, ``SETTINGS#<kind>`` (in voc-aggregates, and Radar's in
voc-radar), or ``SETTINGS`` in voc-participants. Phase 3 moves each kind of ``WORKSPACE_KINDS`` under its workspace,
``WS#{ws}#SETTINGS#<kind>``; a kind of ``DEPLOYMENT_KINDS`` keeps its key. Which map a kind is in is its scope, and
each names, per kind, every production file that spells the deployment-wide key today: a Python string constant that
starts the key (docstrings and prose that only mention it do not count), a quoted string in the TypeScript or in a
JavaScript Lambda that starts with it (comments do not count). The maps must match the code exactly, and the docs table must match the maps. So:

* a new settings row fails here until it is given a kind and a scope (any ``SETTINGS#…`` spelling that is not exactly
  one known kind, a capital, a digit, a hyphen, a sub-key or a wildcard included, is a kind of its own);
* a new place that spells a workspace kind's deployment-wide key fails (the key must come from the module that owns
  the kind, which phase 3 moves);
* when phase 3 moves a kind, the files it moved stop spelling the old key and their entries must go: the list of
  files still to move only shrinks;
* a key built from a bare prefix (``'SETTINGS#' + kind``, ``f'SETTINGS#{kind}'``) fails: every kind is spelled whole.

A key inside a workspace (``WS#{ws}#SETTINGS#<kind>``, built by the module that owns the kind) is out of this map: it
is what phase 3 moves a kind to, and the cross-workspace suite (lambda/api/test/test_cross_workspace_routes.py) is its
guard.
"""
from __future__ import annotations

import ast
import os
import re
from collections.abc import Iterator
from functools import cache
from pathlib import Path

import pytest

from shared.test.test_dunder_all_exports import ROOT, is_production, production_files

#: One worker runs this module's tests, so its scans share one parse or scan of each file (shared/test/source_trees.py).
pytestmark = pytest.mark.xdist_group(__name__)

DOCS = ROOT.parent / 'docs' / 'multi-workspace.md'
#: The one module that builds the keys inside a workspace, `WS#{ws}#SETTINGS#{kind}`, from a kind it is given (so its
#: `f'SETTINGS#{kind}'` is not a deployment-wide key): out of this map by design (the module docstring).
WORKSPACE_KEY_BUILDER = 'lambda/shared/workspace_settings.py'
#: The migration's registry of every deployment-scope key form (3h-M1b): it names each kind's deployment-wide key to
#: sort a row the dry run reads into its family, and never reads or writes a key, so it is out of this map by design;
#: test_migrate_default_script.py holds it to these maps (every kind has its form there or is named unplaced).
MIGRATION_FORMS = 'scripts/workspaces/migration_families.py'
#: The data catalogue of the configuration rows (8.00.00, G140): it names every kind's deployment-wide key to describe
#: the partition (its ``PARTITIONS`` and ``ELSEWHERE``) and never reads or writes a key, so it is out of this map by
#: design; shared/test/test_data_catalogue_rows.py holds it to the code that writes the rows, and
#: test_the_catalogue_describes_every_kind below to these maps.
CATALOGUE = 'lambda/shared/catalogue_settings.py'
TYPESCRIPT_TREES = ('lib', 'lambda/stream/src', 'bin')
#: A settings key as a whole string: ``SETTINGS`` (the participants' partition) or ``SETTINGS#<anything>``.
_PYTHON_KEY = re.compile(r'SETTINGS(?:#(.*))?', re.DOTALL)
_TS_KEY = re.compile(r"""['"`]SETTINGS(?:#([^'"`$]*))?['"`]""")
#: A TypeScript string (kept) or comment (dropped), in one pass, so ``'prototypes/*'`` or ``'a //b'`` inside a string
#: starts no comment.
_TS_STRING_OR_COMMENT = re.compile(
    r"""('(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`)|/\*.*?\*/|//[^\n]*""", re.DOTALL)
_KIND = re.compile(r'[a-z_]+')
#: The voc-participants table's settings partition: its pk is ``SETTINGS``, the kind is the sort key.
PARTICIPANTS = 'participants'


#: Moved under ``WS#{ws}#`` in phase 3 (decision 6: everything per workspace).
WORKSPACE_KINDS: dict[str, frozenset[str]] = {
    # Moved under its workspace; the deployment's row (a request with no workspace, the engagement API) is spelled
    # once, in engagement_config.py. (8.00.00, the PR #606 review's cdk-03) Also the invitation email's trigger, a
    # self-contained Lambda that cannot import shared/ (lambda/auth/user_messages.py: the deployment's row and a
    # workspace's own), and the CDK that grants its GetItem on those keys alone (lib/stacks/core-auth-messages.ts).
    'brand': frozenset({'lambda/shared/engagement_config.py', 'lambda/auth/user_messages.py',
                        'lib/stacks/core-auth-messages.ts'}),
    # (memory_store.py's own spelling left in company context per workspace, part 2a: its objective alignment takes
    # the key from company_context.py.)
    'company_context': frozenset({'lambda/shared/company_context.py'}),
    # (and, like the brand, the invitation email's self-contained trigger and its CDK grant: the PR #606 review)
    'design_system': frozenset({'lambda/shared/company_context.py', 'lib/stacks/design-capture.ts',
                                'lambda/auth/user_messages.py', 'lib/stacks/core-auth-messages.ts'}),
    'categories': frozenset({'lambda/shared/categories_key.py', 'lambda/shared/category_gate.py'}),
    'dimensions': frozenset({'lambda/shared/dimension_config.py'}),
    # Since 7.122.00 also the deployment's first-deploy seed of its default PII policy (an inline custom resource that
    # cannot import shared/, and the CDK that grants its PutItem on that key alone): the deployment's row only.
    # Since 3h-S12a also a born deployment's seed of the platform's empty retention row, which reads this row to
    # refuse when a profile holds a window (inline, so it cannot import shared/; and the CDK that grants its
    # GetItem on that key alone): the deployment's row only.
    'sources': frozenset({'lambda/shared/source_profiles.py', 'lambda/custom_resources/source_policy_default.py',
                          'lib/stacks/source-policy-default-seed.ts',
                          'lambda/custom_resources/retention_defaults_born.py',
                          'lib/stacks/retention-defaults-seed.ts'}),
    # Moved under its workspace (shared/workspace_settings.py); the settings API keeps the deployment's row for a
    # request that names no workspace (shared/request_workspace.py: the deployment as before), until every
    # deployment runs inside one.
    'resolved_problems': frozenset({'lambda/api/settings_handler.py'}),
    # In-app micro-feedback's form and actions (7.66.00): a workspace's own from the start, the deployment's row for a
    # request that names no workspace.
    'app_feedback': frozenset({'lambda/shared/app_feedback.py'}),
    # The leadership view's time-saved baselines (7.70.00): a workspace's own from the start, the deployment's row for
    # a request that names no workspace.
    'adoption': frozenset({'lambda/shared/adoption.py'}),
    'email_intake': frozenset({'lambda/shared/email_intake_settings.py'}),
    'fallback_owner': frozenset({'lambda/agents/nodes/select_or_create_project.py', 'lambda/shared/user_flags.py'}),
    # Its rows' keys, the deployment's and a workspace's, are built in one place (shared/radar_keys.py).
    'radar': frozenset({'lambda/shared/radar_keys.py', 'lib/utils/cache-version-grants.ts'}),
    # The workspace's pick; the default pinned at deploy (model_pin.py, `model_default` below) and the allowlist stay
    # deployment-wide.
    'model': frozenset({'lambda/product_doc_extractor/handler.py',
                        'lambda/shared/model_config.py', 'lambda/stream/src/bedrock/model-override.ts',
                        'lib/stacks/design-capture.ts'}),
    # The board pool's PreSignUp role reads only the settings partitions, the deployment's and a workspace's
    # (core-board-auth.ts BOARD_TRIGGER_SETTINGS_KEYS, 7.513.00): an IAM pattern, which no Python module can give it.
    # (8.00.00) a workspace export's field table for that partition (jobs/workspace_export/participants.py, its rows
    # read through participants_settings.py ``settings_partition``); (8.00.00, G83) voc-retention's removal of an erased
    # address from a scope's board sign-up row (retention-participants.ts PARTICIPANT_SIGNUP_PARTITIONS): the same IAM
    # pattern of the two settings partitions.
    PARTICIPANTS: frozenset({'lambda/shared/participants_settings.py', 'lib/stacks/core-board-auth.ts',
                             'lambda/jobs/workspace_export/participants.py', 'lib/stacks/retention-participants.ts'}),
    # The engineering agents' hard cap (voc-agents; voc-autonomous, merged in 7.35.00), per workspace since 3g3-c (c1,
    # behind the projects seam: shared/engineering_settings_rows.py); the roles' models in its partition follow in c6,
    # and the runtime reads the deployment's until the runs move (c4).
    'engineering': frozenset({'lambda/engineering/settings.py', 'lambda/shared/engineering_settings_rows.py',
                              'lib/stacks/engineering-runtime-grants.ts'}),
    # The engineering setup guide's progress (7.50.00, voc-agents), per workspace since 3g3-c (c1).
    # (8.00.00, stream R3D) and voc-retention's grant on the deployment's partition (lib/utils/migration-default.ts,
    # an IAM pattern, which no Python module can give it), beside the hard cap's, which the Deny's constant names.
    'engineering_setup': frozenset({'lambda/shared/agents_engineering_setup_routes.py',
                                    'lambda/shared/engineering_settings_rows.py', 'lib/utils/migration-default.ts'}),
}

#: Kept deployment-wide.
DEPLOYMENT_KINDS: dict[str, frozenset[str]] = {
    'appearance': frozenset({'lambda/shared/appearance.py'}),
    # The default pinned at deploy, below every pick (decision 6: the picks per workspace, the default and the
    # allowlist the deployment's): split from `model` so the picks can move.
    'model_default': frozenset({'lambda/custom_resources/model_pin.py', 'lambda/product_doc_extractor/handler.py',
                                'lambda/shared/model_config.py', 'lambda/stream/src/bedrock/model-override.ts',
                                'lib/utils/model-allowlist.ts'}),
    'model_quotas': frozenset({'lambda/shared/model_quota_store.py'}),
    'image_model_quota': frozenset({'lambda/shared/image_model_quota.py'}),
    # Which models the deployment's account can call (7.618.00): its agreements and quotas, every workspace's; the
    # streaming assistant reads the same row (model-pick.ts), and an engineering run's start its one grant on it.
    # (8.00.00, S5a) and the one-writer rows' IAM guard, whose row it is (lib/utils/one-writer-rows.ts).
    'model_check': frozenset({'lambda/shared/model_pick.py', 'lambda/stream/src/bedrock/model-pick.ts',
                              'lib/stacks/engineering-start.ts', 'lib/utils/model-allowlist.ts',
                              'lib/utils/one-writer-rows.ts'}),
    'alerts': frozenset({'lambda/shared/ops_alerts.py'}),
}

SETTINGS_KINDS: dict[str, frozenset[str]] = {**WORKSPACE_KINDS, **DEPLOYMENT_KINDS}


def _kind_of(rest: str | None) -> str:
    """The kind a key's text after ``SETTINGS#`` names: itself when it is a plain kind, ``''`` when empty (a bare
    prefix), else the text itself (``ai-model``, ``brand#v2``, ``%s``…), which no map names, so the test fails."""
    if rest is None:
        return PARTICIPANTS
    return rest if rest == '' or _KIND.fullmatch(rest) else f'?{rest}'


def python_keys(source: str) -> Iterator[str]:
    """The kind of every string constant of ``source`` that starts a settings key: a whole constant (its kind), or
    an f-string that starts with ``SETTINGS`` (``''``: built from a prefix). A part of an f-string after its first,
    like ``#SETTINGS#`` in ``f'WS#{ws}#SETTINGS#{k}'``, starts nothing."""
    tree = ast.parse(source)
    skipped: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            skipped |= {id(part) for part in node.values}
            first = node.values[0] if node.values else None
            if isinstance(first, ast.Constant) and isinstance(first.value, str) and first.value.startswith('SETTINGS'):
                yield ''
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skipped \
                and (found := _PYTHON_KEY.fullmatch(node.value)):
            yield _kind_of(found.group(1))


def typescript_keys(source: str) -> Iterator[str]:
    """The kind of every quoted string of ``source`` that is or starts a settings key (``''`` for a bare prefix,
    quoted or in a template). Comments do not count."""
    source = _TS_STRING_OR_COMMENT.sub(lambda found: found.group(1) or '', source)
    for found in _TS_KEY.finditer(source):
        yield _kind_of(found.group(1))
    for _ in re.finditer(r'''`SETTINGS(?:#[^'"`$]*)?\$\{''', source):
        yield ''


#: Directories with no production TypeScript or JavaScript (dependencies, vendored layers, tests).
_NOT_SCRIPT_SOURCE = frozenset({'node_modules', 'layers', 'test', 'tests'})


def _script_files() -> Iterator[Path]:
    """The production TypeScript of the CDK app and the stream Lambda, and the JavaScript Lambdas (a custom resource
    is one), never descending into dependencies."""
    trees = [(tree, ('.ts',)) for tree in TYPESCRIPT_TREES] + [('lambda', ('.js', '.mjs'))]
    for tree, suffixes in trees:
        for current, subdirs, names in os.walk(ROOT / tree):
            subdirs[:] = [d for d in subdirs if d not in _NOT_SCRIPT_SOURCE]
            for name in names:
                # a spec, or a spec's fixture module (`*-fixtures.ts`, test support as knip.jsonc names it)
                if name.endswith(suffixes) and not re.search(r'(\.test|-fixtures)\.[cm]?[jt]s$', name):
                    yield Path(current, name)


@cache
def spelled() -> dict[str, frozenset[str]]:
    """kind -> the production files that spell its key."""
    scripts = [path for path in (ROOT / 'scripts').rglob('*.py') if is_production(path.relative_to(ROOT))]
    sources = [(path, python_keys) for path in [*production_files(), *scripts]
               if str(path.relative_to(ROOT)) not in {WORKSPACE_KEY_BUILDER, MIGRATION_FORMS, CATALOGUE}]
    sources += [(path, typescript_keys) for path in _script_files()]
    files: dict[str, set[str]] = {}
    for path, keys in sources:
        for kind in keys(path.read_text(encoding='utf-8')):
            files.setdefault(kind, set()).add(str(path.relative_to(ROOT)))
    return {kind: frozenset(names) for kind, names in files.items()}


def test_every_settings_key_in_the_code_has_a_kind_and_a_scope():
    unknown = {kind: sorted(files) for kind, files in spelled().items() if kind not in SETTINGS_KINDS}
    assert unknown == {}, (
        'Settings keys with no kind: give each one an entry in WORKSPACE_KINDS or DEPLOYMENT_KINDS and a row in '
        "docs/multi-workspace.md \"Per-workspace configuration\". ('' is a key built from a bare prefix: spell the "
        "kind whole; '?…' is a key that is not one plain kind.)")


@pytest.mark.parametrize('kind', sorted(SETTINGS_KINDS))
def test_each_kind_names_exactly_the_files_that_spell_its_key(kind):
    assert spelled().get(kind, frozenset()) == SETTINGS_KINDS[kind], (
        f'{kind}: a new file spelling the key must take it from the module that owns the kind; a file that stopped '
        '(the kind moved under its workspace) leaves the list')


def test_the_catalogue_describes_every_kind():
    """The catalogue left out of the map above describes exactly the kinds it holds, each by its whole key."""
    from shared import catalogue_settings

    described = {*catalogue_settings.PARTITIONS, *catalogue_settings.ELSEWHERE}
    assert len(described) == len(catalogue_settings.PARTITIONS) + len(catalogue_settings.ELSEWHERE)
    kinds = {_kind_of(found.group(1)) if (found := _PYTHON_KEY.fullmatch(key)) else f'?{key}' for key in described}
    assert kinds == set(SETTINGS_KINDS)


def test_no_kind_has_two_scopes():
    assert set(WORKSPACE_KINDS) & set(DEPLOYMENT_KINDS) == set()


def test_the_scopes_follow_the_decisions():
    """Decision 7 (one logo and colour scheme), decision 13 (Radar per workspace), decision 6 (the model picker per
    workspace; brand, categories, dimensions and sources per workspace)."""
    assert 'appearance' in DEPLOYMENT_KINDS
    assert {'radar', 'model', 'brand', 'categories', 'dimensions', 'sources'} <= set(WORKSPACE_KINDS)


def docs_scopes(text: str) -> dict[str, str]:
    """kind -> scope, read from the docs table that follows "Every settings row and its scope"."""
    table = text.split('Every settings row and its scope', 1)[1].split('\n\n', 2)[1]
    scopes: dict[str, str] = {}
    for row in table.splitlines()[2:]:
        cells = [cell.strip() for cell in row.strip('|').split('|')]
        for kind in re.findall(r'`([a-z_]+)`', cells[0]):
            assert kind not in scopes, f'{kind}: two rows in the docs table'
            scopes[kind] = cells[1].split(',')[0]
    return scopes


def test_the_docs_table_matches_the_maps():
    expected = {**dict.fromkeys(WORKSPACE_KINDS, 'workspace'), **dict.fromkeys(DEPLOYMENT_KINDS, 'deployment')}
    assert docs_scopes(DOCS.read_text(encoding='utf-8')) == expected


@pytest.mark.parametrize(('source', 'kinds'), [
    ("KEY = {'pk': 'SETTINGS#brand', 'sk': 'config'}\n", ['brand']),
    ("KEY = {'pk': 'SETTINGS', 'sk': 'engagement'}\n", [PARTICIPANTS]),
    ("PK = 'SETTINGS#' + kind\n", ['']),
    ("PK = f'SETTINGS#{kind}'\n", ['']),
    ("PK = 'SETTINGS#%s' % kind\n", ['?%s']),
    ("PK = 'SETTINGS#{}'.format(kind)\n", ['?{}']),
    ("PK = 'SETTINGS#ai-model'\n", ['?ai-model']),
    ("PK = 'SETTINGS#Brand'\n", ['?Brand']),
    ("PK = 'SETTINGS#brand#v2'\n", ['?brand#v2']),
    ("PK = 'SETTINGS#model2'\n", ['?model2']),
    ("PK = f'WS#{ws}#SETTINGS#{kind}'\n", []),
    ('"""Stored at SETTINGS#brand."""\n', []),
    ("log('no categories (SETTINGS#categories)')\n", []),
    ("def f():\n    '''Reads SETTINGS#radar.'''\n    return 'SETTINGS#radar'\n", ['radar']),
], ids=['a-key', 'the-participants-partition', 'a-prefix', 'an-f-string-prefix', 'percent-format', 'str-format',
        'a-hyphen', 'a-capital', 'a-sub-key', 'a-digit', 'inside-a-workspace', 'a-docstring', 'prose',
        'a-function-docstring'])
def test_the_python_reader_sees_keys_and_only_keys(source, kinds):
    assert list(python_keys(source)) == kinds


@pytest.mark.parametrize(('source', 'kinds'), [
    ("const PK = 'SETTINGS#model';\n", ['model']),
    ('conditions: { leadingKeys: ["SETTINGS#radar"] }\n', ['radar']),
    ('conditions: { leadingKeys: ["SETTINGS#radar*"] }\n', ['?radar*']),
    ("const pk = 'SETTINGS#' + kind;\n", ['']),
    ('const pk = `SETTINGS#${kind}`;\n', ['']),
    ("const pk = 'SETTINGS#ai-model';\n", ['?ai-model']),
    ("const pk = 'SETTINGS';\n", [PARTICIPANTS]),
    ('// the SETTINGS#model row\n', []),
    ("/** `voc-radar`: `SETTINGS#radar / version`. */\nconst url = 'https://example.com'; // 'SETTINGS#x'\n", []),
    ("grant(role, 'prototypes/*');\nconst pk = 'SETTINGS#brand';\n/** doc */\n", ['brand']),
    ("const u = 'a //b'; const pk = 'SETTINGS#brand';\n", ['brand']),
    ("const g = '/*'; const pk = 'SETTINGS#brand'; const h = '*/';\n", ['brand']),
    ('const pk = `SETTINGS#brand_${x}`;\n', ['']),
    ('const pk = `SETTINGS${sep}brand`;\n', ['']),
], ids=['single-quoted', 'double-quoted', 'a-wildcard', 'a-prefix', 'a-template', 'a-hyphen', 'bare', 'a-comment',
        'a-doc-comment-and-a-trailing-comment', 'a-glob-in-a-string', 'a-double-slash-in-a-string',
        'comment-markers-in-strings', 'a-template-with-a-sub-key', 'a-template-separator'])
def test_the_typescript_reader_sees_keys_and_only_keys(source, kinds):
    assert list(typescript_keys(source)) == kinds


def test_a_kind_listed_twice_in_the_docs_table_is_caught():
    row = '| `appearance` | deployment |'
    text = DOCS.read_text(encoding='utf-8').replace(row, f'| `appearance` | workspace | twice |\n{row}')
    with pytest.raises(AssertionError, match='appearance: two rows'):
        docs_scopes(text)

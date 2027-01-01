"""The partition families the projects API (and its assist twin, the same role) writes in voc-projects and voc-jobs,
held to its IAM grant (8.00.00, G148; lib/stacks/api-projects-tables.ts).

The role's writes on those two tables are pinned by ``dynamodb:LeadingKeys`` to ``PROJECTS_API_*_FAMILIES``: the
deployment's families, and the same families inside one workspace id (``WS#{one id}#…``). This module audits them:

* one walk of the projects API's code (every module under ``lambda/api/`` and ``lambda/shared/`` that
  ``projects_handler`` imports, directly or not) finds each partition it builds, by its literal head: the value of a
  dict's ``'pk'`` (a literal, an f-string's literal start, or a module constant, followed through ``from … import``),
  the part ``shared/scoped_keys.py scoped_pk`` is given, and the first part of a workspace scope's ``.key(…)`` (the
  last two build the workspace's form too);
* every head found is classified: ``PROJECTS`` / ``JOBS`` (a family on voc-projects / voc-jobs, with the grant
  pattern it needs and whether it is built in a workspace) or ``ELSEWHERE`` (another table's, an index's, or a
  partition this role never writes). A new head fails until it is classified, and an entry no code builds any more
  fails too;
* each family the code writes on voc-projects / voc-jobs must be in the grant's lists, in each scope it is built in,
  and each pattern of the lists must be one of those families: so a write the grant does not name fails here, before
  it would fail with AccessDenied in production, and a grant the code no longer needs is removed;
* the real key builders, called in both scopes, give partition keys the grant's patterns match.
"""
from __future__ import annotations

import ast
import fnmatch
import re
from functools import cache
from pathlib import Path
from typing import Final, NamedTuple

import pytest

from shared import delete_audit, library_keys, product_proposals, project_keys, voice_sessions
from shared.review_share_audience import share_key
from shared.ws_repo import PROJECT_CLAIM_PREFIX, WorkspaceScope

ROOT: Final = Path(__file__).resolve().parents[3]
LAMBDA: Final = ROOT / 'lambda'
GRANT: Final = ROOT / 'lib/stacks/api-projects-tables.ts'
#: The grant's lists (lib/stacks/api-projects-tables.ts).
GRANT_LISTS: Final = ('PROJECTS_API_PROJECT_FAMILIES', 'PROJECTS_API_WORKSPACE_PROJECT_FAMILIES',
                      'PROJECTS_API_JOB_FAMILIES', 'PROJECTS_API_WORKSPACE_JOB_FAMILIES')
#: One workspace id, as lib/stacks/core-buckets.ts WORKSPACE_ID_PATTERN spells it (``ws_`` and 26 ``?``).
ONE_WORKSPACE: Final = 'ws_' + '?' * 26
WS: Final = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
#: A partition's literal head: upper-case words, later ``#``-parts of any case.
HEAD: Final = re.compile(r'^[A-Z][A-Z0-9_]*(?:#[A-Za-z0-9_-]+)*#?$')


class Family(NamedTuple):
    """A family the projects API writes: the grant's pattern for it, and whether it is built in a workspace too."""

    pattern: str
    in_workspace: bool


#: voc-projects: a project's partition (its META, personas, documents, research, prototypes, product sources and
#: proposals, voice pointers, comment series; the company persona library), its document versions, a series' comment
#: threads, a review link's reviewer rate rows, a review link (and a workspace link's routing row), the link and project
#: registries, the deployment's commented series registry, a workspace project's id claim, a voice session, the
#: Documents Library and its passages, and the delete records and product accepts' audit rows.
PROJECTS: Final = {
    'PROJECT#': Family('PROJECT#*', True),
    'DOCUMENT_VERSIONS#PROJECT#': Family('DOCUMENT_VERSIONS#PROJECT#*', True),
    'DCOMMENTS#': Family('DCOMMENTS#*', True),
    'DCRATE#': Family('DCRATE#*', True),
    'DOCSHARE#': Family('DOCSHARE#*', True),
    'DOCSHARE_IDS': Family('DOCSHARE_IDS', True),
    'PROJECT_IDS': Family('PROJECT_IDS', True),
    'COMMENT_SERIES_IDS': Family('COMMENT_SERIES_IDS', False),
    'PROJECT_ID#': Family('PROJECT_ID#*', False),
    'VOICE#': Family('VOICE#*', False),
    'LIBRARY': Family('LIBRARY', True),
    'LIBRARY_CHUNKS#': Family('LIBRARY_CHUNKS#*', True),
    'AUDIT#delete': Family('AUDIT#delete', False),
    'AUDIT#product_context': Family('AUDIT#product_context', True),
}
#: voc-jobs: a project's job rows (shared/jobs.py, shared/assist_jobs.py ``start``, a project delete's sweep).
JOBS: Final = {'PROJECT#': Family('PROJECT#*', True)}

_AGGREGATES: Final = 'voc-aggregates (its own grants: api-projects-lambda.ts, api-projects-tables.ts)'
_OTHER_API: Final = 'built by a module the projects API imports, written by another role'
#: Every other head the walk finds: the table it is a partition of, or why the role needs no write grant for it.
ELSEWHERE: Final = {
    'AUDIT': 'voc-agents / voc-engineering audit partitions (8.00.00, streams A3/A4: an agent\'s pause history, the '
             'engineering settings\' history) whose keys shared/ws_repo.py builds; never a voc-projects partition',
    'TYPE#PROJECT': 'voc-projects gsi1-by-type: an index partition, written with the META that names it',
    'STATUS#': 'voc-jobs gsi1-by-status: an index partition, written with the job row that names it',
    'ASSIST#': 'voc-jobs: another API\'s owned assists (assist_jobs.start_owned); the projects API starts every '
               'assist in a project\'s partition',
    **dict.fromkeys(('PRIORITIZATION', 'PRIORITIZATION_BALLOTS', 'VOTING_SESSION', 'VOTING_SESSION_ROW', 'VOTE#', 'FEEDBACK_FORM', 'FEEDBACK_FORM_TEST', 'PINS#', 'PRODUCTURL#PROJECT#', 'PRODUCTX#PROJECT#', 'PRODUCTX#USER#', 'VOICEDAY#', 'VOICERATE#', 'VOICEUSE#DEPLOYMENT#', 'VOICEUSE#LIVE', 'USERFLAGS#', 'CATEGORY_ACCESS', 'METRIC', 'METRIC#meta', 'COUNTERS', 'JOB', 'DELETE', 'SOURCE_RUN', 'SCRAPER_RUN', 'PLUGIN_CONFIG', 'SCHEDULED_RUN', 'TOKENS', 'USERCTX_SUBS', 'EMAIL_INBOX#', 'PLATFORM#retention', 'AUDIT#tombstone#', 'SETTINGS#alerts', 'SETTINGS#brand', 'SETTINGS#categories', 'SETTINGS#company_context', 'SETTINGS#design_system', 'SETTINGS#dimensions', 'SETTINGS#fallback_owner', 'SETTINGS#model', 'SETTINGS#model_check', 'SETTINGS#model_default', 'SETTINGS#sources'), _AGGREGATES),
    **dict.fromkeys(('SOURCE', 'DATE', 'CATEGORY', 'URGENCY', 'FEEDBACK', 'CHANNEL', 'RDATE'), f'voc-feedback: {_OTHER_API}'),
    **dict.fromkeys(('MEM', 'MEM#company', 'MEM#user#', 'MEMCURSOR', 'MEMEVT', 'MEMEVT#', 'MEMIMPORT', 'MEMSTATUS', 'MEMSTATUS#'), f'voc-memory: {_OTHER_API}'),
    # (8.00.00, cdk-08 #2) PLAN: ws_repo.plan_pk, a workspace's assistant plan (shared/plans_store.py).
    **dict.fromkeys(('AGENT', 'AGENT_REGISTRY', 'AGENTS_ON', 'PLAN', 'RUN', 'WORKFLOW'), f'voc-agents: {_OTHER_API}'),
    **dict.fromkeys(('BOARD#', 'BOARDS', 'BOARDS#SEEDED', 'FR#', 'FRS', 'RATE#'), "voc-feature-requests: the engagement API's"),
    **dict.fromkeys(('PARTICIPANTS', 'SETTINGS'), "voc-participants (the project links' deletes: api-projects-participant-links.ts)"),
    **dict.fromkeys(('RADARSCAN', 'RADARSCAN#', 'RADAR_OWNED'), "voc-radar: the Radar API's"),
    'CONVERSANTS': f'voc-conversations: {_OTHER_API}',
    # (8.00.00, cdk-08 #3) ws_repo.radar_brand_guard_pk: the Radar API writes the guard, never this role
    'RADAR_BRAND_GUARD': f'voc-aggregates (the Radar brand guard, shared/radar_brand_guard.py): {_OTHER_API}',
    # (8.00.00, G77) shared/prototype_pins.py list_pin_form: put by the feedback forms API before a form's first pin
    'PIN_FORM_IDS': f'voc-aggregates (the pin form registry): {_OTHER_API}',
    **dict.fromkeys(('WS#', 'USER#', 'SLUG#', 'SLUG#default', 'WORKSPACES', 'FORM#', 'MIGRATION#freeze', 'MIGRATION#mark'), 'voc-workspaces (the workspace-resolution and pin-form lookup policies)'),
}


# ── The walk ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _module_path(name: str) -> Path | None:
    """A module's file, as the API bundle resolves it (``lambda/`` and ``lambda/api/`` on its path)."""
    for base in (LAMBDA, LAMBDA / 'api'):
        path = base.joinpath(*name.split('.'))
        if path.with_suffix('.py').is_file():
            return path.with_suffix('.py')
        if (path / '__init__.py').is_file():
            return path / '__init__.py'
    return None


@cache
def _trees() -> dict[Path, ast.Module]:
    """Every module ``projects_handler`` imports, directly or not, under ``lambda/api/`` or ``lambda/shared/``."""
    seen: dict[Path, ast.Module] = {}
    todo = ['projects_handler']
    while todo:
        path = _module_path(todo.pop())
        if path is None or path in seen:
            continue
        seen[path] = tree = ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                todo += [node.module, *(f'{node.module}.{alias.name}' for alias in node.names)]
            elif isinstance(node, ast.Import):
                todo += [alias.name for alias in node.names]
    return {path: tree for path, tree in seen.items() if path.relative_to(LAMBDA).parts[0] in ('api', 'shared')}


def _named(target: ast.expr, name: str) -> bool:
    return isinstance(target, ast.Name) and target.id == name


class _Unresolved(str):
    """An imported name whose module is not walked: a head the walk cannot read, reported as such."""


class _Walk:
    """The heads the walked code builds, each with whether it is built through a workspace scope."""

    def __init__(self) -> None:
        self.trees = _trees()
        self.found: dict[str, set[bool]] = {}
        for path, tree in self.trees.items():
            for node in ast.walk(tree):
                self._node(path, node)

    def _constant(self, path: Path, name: str, depth: int) -> str | None:
        """The string a module-level ``name`` of ``path`` holds, following ``from x import name``; None for a local."""
        for node in self.trees[path].body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and _named(node.targets[0], name):
                return self._value(path, node.value, depth + 1)
            if isinstance(node, ast.AnnAssign) and _named(node.target, name):
                return self._value(path, node.value, depth + 1)
            if isinstance(node, ast.ImportFrom) and node.module:
                for alias in node.names:
                    if (alias.asname or alias.name) == name:
                        source = _module_path(node.module)
                        if source not in self.trees:
                            return _Unresolved(f'{node.module}.{alias.name}')
                        return self._constant(source, alias.name, depth + 1)
        return None

    def _value(self, path: Path, node: ast.AST | None, depth: int = 0) -> str | None:
        """A string expression's literal value or start (an f-string up to its first part the walk cannot read)."""
        if depth > 8 or node is None:
            return None
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name):
            return self._constant(path, node.id, depth)
        if isinstance(node, ast.JoinedStr):
            text = ''
            for part in node.values:
                if isinstance(part, ast.Constant) and isinstance(part.value, str):
                    text += part.value
                    continue
                inner = None
                if isinstance(part, ast.FormattedValue) and isinstance(part.value, ast.Name):
                    inner = self._value(path, part.value, depth + 1)
                if inner is None or isinstance(inner, _Unresolved):
                    return text + '{'
                text += inner
            return text
        return None

    def _add(self, value: str | None, *, scoped: bool) -> None:
        if value is None:
            return
        if isinstance(value, _Unresolved):
            self.found.setdefault(f'?{value}', set()).add(scoped)
            return
        head = value.split('{')[0]
        if head and HEAD.match(head):
            self.found.setdefault(head, set()).add(scoped)

    def _node(self, path: Path, node: ast.AST) -> None:
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=True):
                if isinstance(key, ast.Constant) and key.value == 'pk':
                    self._add(self._value(path, value), scoped=False)
        elif isinstance(node, ast.Call) and node.args:
            called = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')
            if called == 'scoped_pk' and len(node.args) >= 2:
                self._add(self._value(path, node.args[1]), scoped=True)
            elif (called == 'key' and isinstance(node.func, ast.Attribute)
                  and getattr(node.func.value, 'id', getattr(node.func.value, 'attr', '')) in ('scope', 'workspace')):
                self._add(self._value(path, node.args[0]), scoped=True)


@cache
def _walk() -> _Walk:
    return _Walk()


@cache
def _grant() -> dict[str, tuple[str, ...]]:
    """The grant's four lists, out of lib/stacks/api-projects-tables.ts (``export const NAME = [...] as const``)."""
    source = GRANT.read_text(encoding='utf-8')
    lists: dict[str, tuple[str, ...]] = {}
    for name in GRANT_LISTS:
        found = re.search(rf'^export const {name} = \[(.*?)\] as const;', source, re.MULTILINE | re.DOTALL)
        assert found is not None, f'{name} is no longer a literal list in {GRANT.name}'
        lists[name] = tuple(re.findall(r"'([^']+)'", found.group(1)))
    return lists


def _partitions(deployment: str, workspace: str) -> list[str]:
    """The ``dynamodb:LeadingKeys`` one table's writes are pinned to, as api-projects-tables.ts builds them."""
    grant = _grant()
    return [*grant[deployment], *(f'WS#{ONE_WORKSPACE}#{family}' for family in grant[workspace])]


def _allowed(partition: str, patterns: list[str]) -> bool:
    """IAM's ``StringLike`` (``*`` any run of characters, ``#`` included; ``?`` one)."""
    return any(fnmatch.fnmatchcase(partition, pattern) for pattern in patterns)


# ── The audit ─────────────────────────────────────────────────────────────────────────────────────────────────────


def test_the_walk_reads_the_projects_api_and_its_key_builders():
    names = {path.name for path in _trees()}
    assert {'projects_handler.py', 'projects.py', 'project_keys.py', 'library_keys.py', 'voice_sessions.py',
            'delete_audit.py', 'product_proposals.py'} <= names


def test_every_head_the_code_builds_is_classified_and_every_entry_is_built():
    classified = set(PROJECTS) | set(JOBS) | set(ELSEWHERE)
    found = set(_walk().found)
    assert not (found - classified), f'built and not classified (a family the grant may lack): {found - classified}'
    assert not (classified - found), f'classified partitions no code builds any more: {classified - found}'


def test_no_head_is_left_unreadable():
    assert [head for head in _walk().found if head.startswith('?')] == []


@pytest.mark.parametrize(('families', 'deployment', 'workspace'), [
    (PROJECTS, 'PROJECTS_API_PROJECT_FAMILIES', 'PROJECTS_API_WORKSPACE_PROJECT_FAMILIES'),
    (JOBS, 'PROJECTS_API_JOB_FAMILIES', 'PROJECTS_API_WORKSPACE_JOB_FAMILIES'),
])
def test_the_grant_names_exactly_the_families_the_code_writes(families, deployment, workspace):
    grant = _grant()
    assert sorted(grant[deployment]) == sorted(family.pattern for family in families.values())
    assert sorted(grant[workspace]) == sorted(family.pattern for family in families.values() if family.in_workspace)


@pytest.mark.parametrize('families', [PROJECTS, JOBS])
def test_each_family_is_built_in_the_scopes_it_is_granted_in(families):
    # A family built through a workspace scope (scoped_pk, scope.key) has its workspace's form granted; one only ever
    # built from a literal has the deployment's alone (a claim, a voice session, a delete record).
    found = _walk().found
    assert {head: family.in_workspace for head, family in families.items()} == {
        head: True in found.get(head, set()) for head in families}


def test_every_workspace_pattern_names_one_workspace_id():
    for pattern in [*_partitions('PROJECTS_API_PROJECT_FAMILIES', 'PROJECTS_API_WORKSPACE_PROJECT_FAMILIES'),
                    *_partitions('PROJECTS_API_JOB_FAMILIES', 'PROJECTS_API_WORKSPACE_JOB_FAMILIES')]:
        assert not pattern.startswith('WS#*'), pattern
        assert not pattern.startswith('WS#') or pattern.startswith(f'WS#{ONE_WORKSPACE}#'), pattern


def _projects_partition_keys() -> list[str]:
    """What the real builders give, in both scopes, for the families on voc-projects."""
    return [
        project_keys.project_pk('prj1', workspace=None), project_keys.project_pk('prj1', workspace=WS),
        project_keys.project_pk('company_personas', workspace=WS),
        project_keys.version_partition_key('prj1', workspace=None),
        project_keys.version_partition_key('prj1', workspace=WS),
        project_keys.comments_pk('prj1', 'ser1', workspace=None),
        project_keys.comments_pk('prj1', 'ser1', workspace=WS),
        project_keys.reviewer_rate_pk('shr1', 'abc', workspace=None),
        project_keys.reviewer_rate_pk('shr1', 'abc', workspace=WS),
        project_keys.review_link_key('shr1', workspace=None)['pk'],
        project_keys.review_link_key('shr1', workspace=WS)['pk'],
        share_key('shr_' + '0' * 32)['pk'],
        project_keys.DEPLOYMENT_LINK_REGISTRY_PK, project_keys.review_link_registry_pk(workspace=WS),
        project_keys.DEPLOYMENT_PROJECT_REGISTRY_PK, project_keys.project_registry_pk(workspace=WS),
        project_keys.DEPLOYMENT_SERIES_REGISTRY_PK,
        f'{PROJECT_CLAIM_PREFIX}prj1',
        voice_sessions.session_key('vs1')['pk'],
        library_keys.library_pk(workspace=None), library_keys.library_pk(workspace=WS),
        library_keys.chunks_pk('lib1', workspace=None), library_keys.chunks_pk('lib1', workspace=WS),
        delete_audit.AUDIT_PK,
        product_proposals.audit_pk(workspace=None), product_proposals.audit_pk(workspace=WS),
    ]


def test_the_real_builders_give_keys_the_grant_allows():
    projects = _partitions('PROJECTS_API_PROJECT_FAMILIES', 'PROJECTS_API_WORKSPACE_PROJECT_FAMILIES')
    assert [key for key in _projects_partition_keys() if not _allowed(key, projects)] == []
    jobs = _partitions('PROJECTS_API_JOB_FAMILIES', 'PROJECTS_API_WORKSPACE_JOB_FAMILIES')
    job_keys = (project_keys.project_pk('prj1', workspace=None), project_keys.project_pk('prj1', workspace=WS))
    assert [key for key in job_keys if not _allowed(key, jobs)] == []


def test_the_grant_reaches_no_other_role_s_rows():
    # What the projects API must not write: a global MCP token, the review registries' backfill marker's own partition
    # aside (DOCSHARE_IDS: IAM pins no sort key), another API's owned assist, another workspace's project.
    projects = _partitions('PROJECTS_API_PROJECT_FAMILIES', 'PROJECTS_API_WORKSPACE_PROJECT_FAMILIES')
    jobs = _partitions('PROJECTS_API_JOB_FAMILIES', 'PROJECTS_API_WORKSPACE_JOB_FAMILIES')
    assert not _allowed('MCPGTOKEN', projects)
    assert not _allowed('AUDIT#tombstone#feedback', projects)
    assert not _allowed('ASSIST#user-sub', jobs)
    assert not _allowed('MCPOAUTH#relay', jobs)
    assert not _allowed('WS#default#PROJECT#prj1', projects)

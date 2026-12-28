"""The write contract (TENETS.md D4, D6; 8.00.00, G139): every REST write of the projects, documents, settings, boards
and forms APIs records who or what made it and with which version (shared/write_audit.py), and nothing lets a new
write path skip it.

The test reads the handlers with ``ast``, as test_route_admin_gates.py does, and holds them to three tables:

* ``AUDITED``: the handlers whose every accepted write gets a write audit row. Each must install
  ``write_audit.middleware`` with ``app.use`` (module-level, so a route added later is covered with no edit of its
  own); every mutating route of the handler and of the routers it includes must map to a deployment table by the
  middleware's ``tables``; each of its ``reads`` must be a POST route it serves; and each route argument must be an id
  (``ID_ARGS``, written) or a capability (shared/write_audit.py ``CAPABILITY_ARGS``, never written).
* ``READ_ONLY``: handlers with no mutating route (checked).
* ``OWN_RECORD``: every other handler, with the record its writes keep today (outside G136's scope).

A new handler in none of them fails, and so does a table entry naming a handler that no longer exists.
"""
from __future__ import annotations

import ast
import re
from functools import cache
from pathlib import Path

import pytest

from shared import write_audit

API_DIR = Path(__file__).resolve().parent.parent
SHARED_DIR = API_DIR.parent / 'shared'
MUTATING = frozenset({'post', 'put', 'patch', 'delete'})

AUDITED = frozenset({'projects_handler', 'settings_handler', 'engagement_handler', 'feedback_form_handler'})
READ_ONLY = frozenset({'metrics_handler'})
OWN_RECORD: dict[str, str] = {
    'agents_handler': 'agents and workflows stamped created_by / updated_by, workflow revisions kept, runs journaled; '
                      "the engineering agents' curation writes (memory, skills, knowledge, caps, Learn: 8.00.00) "
                      "each recorded in the scope's engineering audit (shared/engineering_audit.py); a connection's "
                      'own benchmark cases kept as create-only versions, each naming who, when and why (8.00.00, '
                      'G251: engineering/benchmark/connection_cases.py); an automation on a flow that reviews a pull '
                      'request refused before any write (8.00.00)',
    'ballots_handler': 'a room vote on a prioritization row: its session row, anonymous ballots by design; since '
                       "8.00.00 a vote's open and close each a write audit row, the actor's kind alone "
                       '(shared/write_audit.py record_scoped_write)',
    'chat_handler': "a person's own conversations, in their own partition; a delete recorded in AUDIT#delete",
    'data_explorer_handler': 'a feedback edit stamps updated_by and keeps the item as it was under silver/; raw '
                             'objects are write-once with connector metadata',
    'feedback_edit_handler': 'a category or dimensions edit stamps updated_by and keeps the item under silver/',
    'integrations_handler': 'plugin config lists stamped updated_by / updated_at, each replaced list a history row '
                            '(IAM-guarded: lib/utils/history-row-guard.ts)',
    'logs_handler': "the alarms' and recipients' changes are CloudWatch and SNS calls (CloudTrail); a cleared trail is "
                    'recorded in AUDIT#delete',
    'manual_import_handler': 'the import history (IMPORT_RUN rows: who, when, counts) and write-once raw copies',
    'mcp_global_handler': "no write of its own: each tool calls a domain API as the minter, which records its own; "
                          'each call is in the token audit',
    'mcp_tokens_handler': 'a mint and a revoke are recorded in the token audit',
    'memory_handler': 'every memory change is an audit event (MEMEVT#, no content)',
    'radar_handler': "the brand list stamped updated_by; a workspace's search key change audited in AUDIT#WS#",
    's3_import_handler': "staged files are write-once uploads; a reprocess's run row names its run",
    'scrapers_handler': 'scraper and connector lists stamped updated_by / updated_at, each replaced list a history '
                        'row (IAM-guarded)',
    'users_handler': 'platform-admin grants in AUDIT#platform-admins, membership removals in AUDIT#WS#; the Cognito '
                     "user pool's own changes in CloudTrail",
    'workspaces_handler': 'every member, plugin, export, rename and delete change audited first in AUDIT#WS#',
}
#: The route arguments of the audited handlers that are ids (written to a row's target, by name).
ID_ARGS = frozenset({
    'ask_id', 'board_ref', 'comment_id', 'doc_id', 'document_id', 'draft_id', 'form_id', 'item_id', 'job_id',
    'list_id', 'member_sub', 'person_id', 'persona_id', 'pin_id', 'project_id', 'proposal_id', 'ref_id',
    'request_id', 'row_id', 'session_id', 'support_id', 'version_id',
})
_ARG = re.compile(r'<(\w+)>')


def _handlers() -> list[str]:
    return sorted(path.stem for path in API_DIR.glob('*_handler.py'))


@cache
def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding='utf-8'))


def _routers(tree: ast.Module) -> list[Path]:
    """The ``shared/`` routers a handler includes (``app.include_router(<module>.app)``)."""
    routers = []
    for call in ast.walk(tree):
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                and call.func.attr == 'include_router' and call.args):
            continue
        router = call.args[0]
        if isinstance(router, ast.Attribute) and isinstance(router.value, ast.Name):
            routers.append(SHARED_DIR / f'{router.value.id}.py')
    return routers


def _routes(tree: ast.Module) -> list[str]:
    """``"METHOD /path"`` of every ``@app.<post|put|patch|delete>(...)`` route; a path that is not a literal fails."""
    keys = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        for decorator in node.decorator_list:
            if not (isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)
                    and isinstance(decorator.func.value, ast.Name) and decorator.func.value.id == 'app'):
                continue
            method = decorator.func.attr
            if method not in MUTATING:
                continue
            path = decorator.args[0] if decorator.args else None
            not_literal = f'{node.name}: a route path that is not a literal cannot be checked'
            assert isinstance(path, ast.Constant), not_literal
            assert isinstance(path.value, str), not_literal
            keys.append(f'{method.upper()} {path.value}')
    return keys


def _handler_routes(name: str) -> list[str]:
    tree = _tree(API_DIR / f'{name}.py')
    return [*_routes(tree), *(key for router in _routers(tree) for key in _routes(_tree(router)))]


def _module_value(tree: ast.Module, name: str) -> ast.expr | None:
    """The value a module-level ``name = ...`` assigns."""
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in stmt.targets):
            return stmt.value
    return None


def _installed(tree: ast.Module) -> set[str]:
    """The names a module-level ``app.use(middlewares=[...])`` installs."""
    names: set[str] = set()
    for stmt in tree.body:
        call = stmt.value if isinstance(stmt, ast.Expr) else None
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == 'use':
            for keyword in call.keywords:
                if keyword.arg == 'middlewares' and isinstance(keyword.value, ast.List | ast.Tuple):
                    names |= {element.id for element in keyword.value.elts if isinstance(element, ast.Name)}
    return names


def _audit_call_in(tree: ast.Module, name: str) -> ast.Call:
    """``tree``'s ``write_audit.middleware(...)`` call, which a module-level ``app.use`` installs."""
    for installed in _installed(tree):
        value = _module_value(tree, installed)
        if (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and value.func.attr == 'middleware'
                and isinstance(value.func.value, ast.Name) and value.func.value.id == 'write_audit'):
            return value
    pytest.fail(f'{name} installs no write_audit.middleware with a module-level app.use')


def _audit_call(name: str) -> ast.Call:
    return _audit_call_in(_tree(API_DIR / f'{name}.py'), name)


def _keyword(call: ast.Call, name: str) -> ast.expr | None:
    return next((keyword.value for keyword in call.keywords if keyword.arg == name), None)


def _tables(name: str) -> dict[str, str]:
    value = _keyword(_audit_call(name), 'tables')
    assert isinstance(value, ast.Dict), f'{name}: tables must be a literal'
    return ast.literal_eval(value)


def _reads(name: str) -> set[str]:
    """The handler's read POSTs: a literal ``frozenset({...})``, inline or as a module-level name."""
    value = _keyword(_audit_call(name), 'reads')
    if isinstance(value, ast.Name):
        value = _module_value(_tree(API_DIR / f'{name}.py'), value.id)
    if value is None:
        return set()
    assert isinstance(value, ast.Call), f'{name}: reads must be a literal frozenset'
    assert value.args, f'{name}: reads must be a literal frozenset'
    return set(ast.literal_eval(value.args[0]))


def test_every_handler_is_classified_once_and_every_entry_exists():
    classified = [*AUDITED, *READ_ONLY, *OWN_RECORD]
    assert sorted(classified) == sorted(set(classified)), 'a handler is in two tables'
    assert sorted(set(_handlers()) - set(classified)) == [], (
        'a new API handler: install shared/write_audit.py middleware, or list it in READ_ONLY / OWN_RECORD')
    assert sorted(set(classified) - set(_handlers())) == []


@pytest.mark.parametrize('name', sorted(READ_ONLY))
def test_a_read_only_handler_has_no_mutating_route(name):
    assert _handler_routes(name) == []


@pytest.mark.parametrize('name', sorted(AUDITED))
def test_an_audited_handler_installs_the_write_audit(name):
    assert _audit_call(name) is not None


@pytest.mark.parametrize('name', sorted(AUDITED))
def test_every_write_of_an_audited_handler_has_its_deployment_table(name):
    tables = _tables(name)
    routes = _handler_routes(name)
    assert routes, f'{name}: no mutating route found'
    unmapped = []
    for route in routes:
        try:
            write_audit._table_env(tables, route.split(' ', 1)[1])
        except LookupError:
            unmapped.append(route)
    assert unmapped == []


@pytest.mark.parametrize('name', sorted(AUDITED))
def test_each_read_post_is_a_post_the_handler_serves(name):
    reads = _reads(name)
    assert all(read.startswith('POST ') for read in reads)
    assert sorted(reads - set(_handler_routes(name))) == []


@pytest.mark.parametrize('name', sorted(AUDITED))
def test_every_route_argument_is_an_id_or_a_capability(name):
    arguments = {argument for route in _handler_routes(name) for argument in _ARG.findall(route)}
    assert sorted(arguments - ID_ARGS - write_audit.CAPABILITY_ARGS) == [], (
        'a new route argument: an id goes in ID_ARGS (it is written), a capability in CAPABILITY_ARGS (never)')


def test_the_review_link_id_is_a_capability_and_never_an_id():
    assert 'share_id' in write_audit.CAPABILITY_ARGS
    assert not ID_ARGS & write_audit.CAPABILITY_ARGS


def test_every_row_names_its_actor_and_version():
    """D2/D4: whatever the scope, a row carries the actor and the release that made the write."""
    for scope in ('deployment', 'unattributed', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'):
        row = write_audit.write_row(operation='PUT /projects/<project_id>', target={'project_id': 'p1'},
                                    actor={'sub': 'u-1', 'kind': 'user', 'email': 'a@example.com'}, status=200,
                                    scope=scope, at='2026-12-27T10:00:00+00:00', version='8.0.0')
        assert row['actor'] == {'sub': 'u-1', 'kind': 'user'}
        assert row['version'] == '8.0.0'
        assert row['pk'] == ('AUDIT#write#2026-12-27' if scope != 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
                             else 'AUDIT#WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')


#: Every job worker (``jobs/<name>/handler.py``, ``research/*_handler.py``) and what names its writes. An audited
#: route's 202 row names the job it started (``target.job_id``: shared/write_audit.py), so the job's rows trace back to
#: the route's actor and release; so do the assist twins, which run the same handler's code on an assist event before
#: its resolver (shared/assist_jobs.py). A new worker fails until it is named here.
STARTED_BY_AN_AUDITED_ROUTE = 'started by an audited route, whose write row names its job_id'
WORKERS: dict[str, str] = {
    'jobs/adoption_rollup': 'counters only (Gold, rebuildable)',
    'jobs/aggregates_check': 'the nightly check writes its result row and AggregatesMismatch, never a counter; its '
                             f'rebuild (rebuild.py) is {STARTED_BY_AN_AUDITED_ROUTE} (POST /settings/aggregates/rebuild)',
    'jobs/category_reprocess': 'each in-place change stamps updated_by and keeps the item under silver/',
    'jobs/cost_rollup': 'counters only (Gold, rebuildable)',
    'jobs/document_generator': f'{STARTED_BY_AN_AUDITED_ROUTE}; a built version names requested_by and created_by',
    'jobs/document_merger': STARTED_BY_AN_AUDITED_ROUTE,
    'jobs/persona_generator': f'{STARTED_BY_AN_AUDITED_ROUTE}; a replaced persona is recorded in AUDIT#delete',
    'jobs/persona_importer': STARTED_BY_AN_AUDITED_ROUTE,
    'jobs/projects_ttl_audit': "it writes only the AUDIT#delete record of each row DynamoDB's TTL removed (G123)",
    'jobs/radar_scan': "other brands' reviews, kept apart, each with its write-once raw copy",
    'jobs/retention': 'a tombstone per deleted item and an AUDIT#retention row per run',
    'jobs/trial_expiry': "each pause audited in the workspace's AUDIT#WS#",
    'jobs/workspace_delete': 'a tombstone per deleted item and AUDIT#workspace-deletes rows',
    'jobs/workspace_export': "its job row and the workspace's AUDIT#WS# rows",
    'research/research_step_handler': STARTED_BY_AN_AUDITED_ROUTE,
}


def _workers() -> list[str]:
    lambda_dir = API_DIR.parent
    jobs = [f'jobs/{path.parent.name}' for path in lambda_dir.glob('jobs/*/handler.py')]
    research = [f'research/{path.stem}' for path in lambda_dir.glob('research/*_handler.py')]
    return sorted([*jobs, *research])


def test_every_job_worker_is_named_with_what_records_its_writes():
    assert _workers(), 'no job worker found: has the layout moved?'
    assert sorted(set(_workers()) - set(WORKERS)) == [], (
        'a new job worker: name what records its writes in WORKERS (a started job is named by its route\'s row)')
    assert sorted(set(WORKERS) - set(_workers())) == []
    assert all(reason.strip() for reason in WORKERS.values())


def test_removing_the_middleware_is_detected():
    source = (API_DIR / 'settings_handler.py').read_text(encoding='utf-8')
    stripped = source.replace('app.use(middlewares=[audit_writes])', '')
    assert stripped != source
    assert _audit_call_in(ast.parse(source), 'settings_handler') is not None
    with pytest.raises(pytest.fail.Exception):
        _audit_call_in(ast.parse(stripped), 'settings_handler')

"""``scripts/workspaces/migration_routes.py``, M3-4's route ``tokens`` (docs/multi-workspace.md, "The cut-over mark",
step 5: "each token and grant its ``workspace``"), against moto DynamoDB.

The deployment's API tokens and MCP grants are one row each in voc-projects (``MCPGTOKEN`` / ``TOKEN#{id}``,
shared/mcp_global_tokens.py), kept in place by M2. After the mark each one minted in the deployment (no ``workspace``)
gets default's id, so it acts in default (``token_scope``); one minted in another workspace, or one holding a value
that names none, is left as it is. The ``CREATOR#`` pointer rows beside them hold no workspace. Every row that now
serves default is recorded with its keyed digest in default's control partition, for the hold's rollback and the
cleanup. The module is loaded by path."""
from __future__ import annotations

from typing import Any

import pytest

from shared.test.migrate_scripts import loaded_script, rows_by_key
from shared.test.repo_paths import repo_root

ROUTES = repo_root() / 'scripts' / 'workspaces' / 'migration_routes.py'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
KEY = b'k' * 32
PROJECTS = 'voc-projects'
TOKEN, GRANT, ELSEWHERE, BLANK, ROUTED, NULLED = 'mt_a1', 'mt_g2', 'mt_o3', 'mt_b4', 'mt_r5', 'mt_n6'
ROWS = [
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{TOKEN}', 'secret_hash': 'h1', 'created_by': 'sub-ada', 'scope': 'read',
     'last_used_at': '2026-12-01T09:00:00+00:00', 'rate_count': 3},
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{GRANT}', 'secret_hash': 'h2', 'created_by': 'sub-ada', 'kind': 'grant'},
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{ELSEWHERE}', 'secret_hash': 'h3', 'workspace': OTHER_WS},
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{BLANK}', 'secret_hash': 'h4', 'workspace': ' '},
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{ROUTED}', 'secret_hash': 'h5', 'workspace': WS},
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{NULLED}', 'secret_hash': 'h6', 'workspace': None},  # read as the deployment's
    {'pk': 'MCPGTOKEN', 'sk': f'CREATOR#sub-ada#{TOKEN}'},
    {'pk': 'PROJECT#p1', 'sk': 'META', 'name': 'not a token'},
]


@pytest.fixture(scope='module')
def routes():
    yield from loaded_script('migration_routes', ROUTES, ('migration_routes', 'migration_copy'))


@pytest.fixture
def tables():
    from moto import mock_aws

    from shared.test.moto_tables import create_pk_sk_table

    with mock_aws():
        projects, workspaces = create_pk_sk_table(PROJECTS), create_pk_sk_table('voc-workspaces')
        for row in ROWS:
            projects.put_item(Item=dict(row))
        yield projects, workspaces


@pytest.fixture
def store(routes, tables):
    return _store(routes, tables)


def _store(routes, tables, page_rows: int = 100):
    import boto3

    projects, workspaces = tables
    return routes.dynamodb_store(boto3.resource('dynamodb', region_name='us-east-1'),
                                 {PROJECTS: projects.name}, workspaces.name, page_rows=page_rows)


def _records(workspaces) -> dict[str, dict[str, Any]]:
    return {sk: row for (pk, sk), row in rows_by_key(workspaces).items() if pk == f'WS#{WS}'}


def test_a_dry_run_counts_what_it_would_route_and_writes_nothing(routes, tables, store):
    projects, workspaces = tables
    before = rows_by_key(projects)
    report = routes.route_tokens(store, WS, KEY, apply=False)
    assert (report['status'], report['outcome']) == ('ready', 'would_route'), report
    assert (report['read'], report['routed'], report['already'], report['elsewhere']) == (6, 3, 1, 2)
    assert rows_by_key(projects) == before
    assert rows_by_key(workspaces) == {}


def test_each_deployment_token_and_grant_gets_defaults_id_and_acts_there(routes, tables, store):
    from shared.mcp_global_tokens import token_scope

    projects, _workspaces = tables
    report = routes.route_tokens(store, WS, KEY, apply=True)
    assert (report['status'], report['outcome'], report['routed'], report['already']) == ('ready', 'routed', 3, 1)
    rows = rows_by_key(projects)
    for token in (TOKEN, GRANT, ROUTED, NULLED):
        scope = token_scope(rows['MCPGTOKEN', f'TOKEN#{token}'])
        assert scope is not None
        assert scope.ws == WS
    assert rows['MCPGTOKEN', f'TOKEN#{TOKEN}']['secret_hash'] == 'h1'  # nothing else of the row changes


def test_a_token_of_another_workspace_or_naming_none_is_left_as_it_is(routes, tables, store):
    projects, _workspaces = tables
    routes.route_tokens(store, WS, KEY, apply=True)
    rows = rows_by_key(projects)
    assert rows['MCPGTOKEN', f'TOKEN#{ELSEWHERE}']['workspace'] == OTHER_WS
    assert rows['MCPGTOKEN', f'TOKEN#{BLANK}']['workspace'] == ' '  # still fails closed, never default's
    assert rows['MCPGTOKEN', f'CREATOR#sub-ada#{TOKEN}'] == {'pk': 'MCPGTOKEN', 'sk': f'CREATOR#sub-ada#{TOKEN}'}
    assert 'workspace' not in rows['PROJECT#p1', 'META']


def test_a_rerun_routes_nothing_twice(routes, store):
    routes.route_tokens(store, WS, KEY, apply=True)
    again = routes.route_tokens(store, WS, KEY, apply=True)
    assert (again['routed'], again['already'], again['elsewhere']) == (0, 4, 2)


def test_every_row_that_serves_default_is_recorded_by_its_routing_fields_digest(routes, tables, store):
    """The hold's rollback and the cleanup compare the rows that serve default against this record (the design's
    step 5): one record per page in ``WS#{d}``, each digest the migration key's HMAC of the row's routing fields
    (``TOKEN_ROUTING_FIELDS``), and a closing record naming the pages, done."""
    projects, workspaces = tables
    routes.route_tokens(store, WS, KEY, apply=True)
    records = _records(workspaces)
    assert set(records) == {'MIGRATION#serving#tokens#000000', 'MIGRATION#serving#tokens#end'}
    assert (records['MIGRATION#serving#tokens#end']['done'], int(records['MIGRATION#serving#tokens#end']['pages'])) \
        == (True, 1)
    record = records['MIGRATION#serving#tokens#000000']
    serving = [row for (pk, sk), row in sorted(rows_by_key(projects).items())
               if sk.startswith('TOKEN#') and row.get('workspace') == WS]
    assert (record['route'], int(record['count'])) == ('tokens', 4)
    assert routes.unpacked_digests(record) == sorted(routes.serving_digest(KEY, row) for row in serving)


def test_a_token_used_during_the_hold_still_matches_its_record(routes, tables, store):
    """Reads go on during the hold and every MCP request writes its token's ``last_used_at`` and rate counters
    (mcp_global_handler.py ``_admit``): the digest reads the routing fields only, so a used token still matches."""
    projects, workspaces = tables
    routes.route_tokens(store, WS, KEY, apply=True)
    projects.update_item(Key={'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{TOKEN}'},
                         UpdateExpression='SET last_used_at = :at, rate_count = :n, rate_window = :w',
                         ExpressionAttributeValues={':at': '2026-12-08T01:00:00+00:00', ':n': 9, ':w': 'w2'})
    used = rows_by_key(projects)['MCPGTOKEN', f'TOKEN#{TOKEN}']
    record = _records(workspaces)['MIGRATION#serving#tokens#000000']
    assert routes.serving_digest(KEY, used) in routes.unpacked_digests(record)
    assert routes.serving_digest(KEY, {**used, 'scope': 'write'}) not in routes.unpacked_digests(record)


def test_the_route_never_reads_a_tokens_secret(routes, store):
    """Its reads project the routing fields: the secret's hash and the use counters never leave the table."""
    rows, _cursor = store.query_page(PROJECTS, 'MCPGTOKEN', 'TOKEN#', routes.TOKEN_ROUTING_FIELDS, None)
    assert rows
    assert all(set(row) <= set(routes.TOKEN_ROUTING_FIELDS) for row in rows)


def test_pages_are_routed_and_recorded_each_and_closed_by_their_count(routes, tables):
    """Two rows a page: three pages, each recorded, the closing record naming three; their digests are every serving
    row's once."""
    projects, workspaces = tables
    report = routes.route_tokens(_store(routes, tables, page_rows=2), WS, KEY, apply=True)
    assert (report['status'], report['routed'], report['already']) == ('ready', 3, 1), report
    records = _records(workspaces)
    pages = sorted(sk for sk in records if not sk.endswith('#end'))
    assert pages == [f'MIGRATION#serving#tokens#{page:06d}' for page in range(3)]
    assert int(records['MIGRATION#serving#tokens#end']['pages']) == 3
    recorded = sorted(digest for sk in pages for digest in routes.unpacked_digests(records[sk]))
    serving = [row for (_pk, sk), row in rows_by_key(projects).items()
               if sk.startswith('TOKEN#') and row.get('workspace') == WS]
    assert recorded == sorted(routes.serving_digest(KEY, row) for row in serving)


def test_more_pages_than_the_cap_stop_the_route_its_record_not_closed(routes, tables):
    _projects, workspaces = tables
    report = routes.route_tokens(_store(routes, tables, page_rows=2), WS, KEY, apply=True, max_pages=2)
    assert (report['status'], report['reason']) == ('stopped', 'page_cap_reached'), report
    assert _records(workspaces)['MIGRATION#serving#tokens#end']['done'] is False


def test_a_lost_lock_stops_the_route_before_any_write(routes, tables, store):
    projects, workspaces = tables
    before = rows_by_key(projects)

    def lost() -> None:
        raise routes.RouteStopped('lock_lost')

    report = routes.route_tokens(store, WS, KEY, apply=True, guard=lost)
    assert (report['status'], report['reason']) == ('stopped', 'lock_lost'), report
    assert rows_by_key(projects) == before
    assert rows_by_key(workspaces) == {}


def test_a_token_routed_elsewhere_between_the_read_and_the_write_is_never_overwritten(routes, tables, store):
    """The write is conditional on the row still naming no workspace: one that gained another's id meanwhile keeps
    it, and the route stops by name rather than count it as default's; what the page routed before it is recorded,
    the closing record not done."""
    from dataclasses import replace

    projects, workspaces = tables
    real = store.set_if_absent

    def racing(table: str, key: dict[str, str], attribute: str, value: str) -> bool:
        if key['sk'] == f'TOKEN#{GRANT}':
            projects.update_item(Key=key, UpdateExpression='SET #w = :w', ExpressionAttributeNames={'#w': 'workspace'},
                                 ExpressionAttributeValues={':w': OTHER_WS})
        return real(table, key, attribute, value)

    report = routes.route_tokens(replace(store, set_if_absent=racing), WS, KEY, apply=True)
    assert (report['status'], report['reason']) == ('stopped', 'token_changed'), report
    assert rows_by_key(projects)['MCPGTOKEN', f'TOKEN#{GRANT}']['workspace'] == OTHER_WS
    records = _records(workspaces)
    first = rows_by_key(projects)['MCPGTOKEN', f'TOKEN#{TOKEN}']
    assert routes.unpacked_digests(records['MIGRATION#serving#tokens#000000']) == [routes.serving_digest(KEY, first)]
    assert records['MIGRATION#serving#tokens#end']['done'] is False

"""``scripts/workspaces/migrate_copy.py feature-boards``: M2's copy of the deployment's feedback boards into default
(B5; docs/multi-workspace.md, the row families' "Feedback boards"), against moto (DynamoDB and KMS).

The family ``feedback_boards`` in voc-feature-requests (shared/feature_boards_store.py,
shared/feature_requests_store.py): each board (``BOARD#{id}`` / ``META``, listed in gsi1 ``BOARDS``), its slug's guard
(``SLUG#{slug}`` / ``BOARD``), the seed marker (``BOARDS#SEEDED`` / ``META``) and each request's partition (``FR#{id}``:
its ``META``, listed in gsi1 ``FRS``, its +1s and its kept enrichments). Each moves to ``WS#{d}#…`` with every attribute
as it is, ``gsi1pk`` under default's prefix; the ``anyone`` boards' rate counters (``RATE#…``) are a TTL family of their
own, never copied. After the copy default's boards' sign-up row (voc-participants ``WS#{d}#SETTINGS`` /
``board_audience``) is rebuilt from the copies of the deployment's listed boards, each read by key. The script is
loaded by path."""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Any, cast

import pytest

from shared.test.migrate_scripts import (
    copied,
    copy_deployment,
    defaults_rows_to_m1,
    migrate_copy_script,
    one_row_a_page,
    rows_by_key,
    run_copy_step,
)

HOLDER = 'migration-m2-boards1'
STEP = 'feature-boards'
TABLE = 'voc-feature-requests'
PARTICIPANTS = 'voc-participants'
AT = '2026-11-02T09:00:00+00:00'
SALES, BETA, CLOSED, OPEN = 'brd_sales', 'brd_0a1b2c3d', 'brd_5e6f7a8b', 'brd_9c8d7e6f'
REQUEST, EARLY = 'fr_00112233445566aa', 'fr_77889900aabbccdd'
ENRICHED = 'ENRICH#2026-11-03T09:00:00+00:00#0123456789abcdef'


def _board(board_id: str, slug: str, name: str, audience: dict[str, Any], *, archived: bool = False) -> dict[str, Any]:
    """A board's ``META`` as shared/feature_boards_store.py ``_new_board`` writes it in the deployment."""
    return {'pk': f'BOARD#{board_id}', 'sk': 'META', 'board_id': board_id, 'slug': slug, 'name': name,
            'description': '', 'template': 'beta', 'fields': [], 'statuses': [], 'audience': audience,
            'archived': archived, 'paused': False, 'request_count': 1, 'created_at': AT, 'created_by': 'sub-admin',
            'updated_at': AT, 'gsi1pk': 'BOARDS', 'gsi1sk': name.lower()}


def _guard(slug: str, board_id: str) -> dict[str, Any]:
    return {'pk': f'SLUG#{slug}', 'sk': 'BOARD', 'board_id': board_id}


def _request(request_id: str, **more: Any) -> dict[str, Any]:
    return {'pk': f'FR#{request_id}', 'sk': 'META', 'request_id': request_id, 'title': 'Export to CSV',
            'description': '', 'status': 'new', 'fields': {}, 'reporter_email': 'pat@example.net',
            'reporter_name': 'Pat', 'created_at': AT, 'updated_at': AT, 'totals': {'supporters': 2}, 'version': 1,
            'gsi1pk': 'FRS', 'gsi1sk': f'{AT}#{request_id}', **more}


def _support(support_id: str, email: str) -> dict[str, Any]:
    return {'pk': f'FR#{REQUEST}', 'sk': f'SUP#{support_id}', 'support_id': support_id, 'request_id': REQUEST,
            'email': email, 'name': 'A supporter', 'is_reporter': email == 'pat@example.net', 'created_at': AT,
            'updated_at': AT}


COMPANY = {'mode': 'company', 'domains': [], 'emails': []}
LISTED = {'mode': 'list', 'domains': ['example.org'], 'emails': ['pat@example.net']}
ANYONE = {'mode': 'anyone', 'domains': ['closed.example'], 'emails': []}
ROWS = [
    _board(SALES, 'sales-feature-requests', 'Sales feature requests', COMPANY),
    _guard('sales-feature-requests', SALES),
    _board(BETA, 'beta-feedback', 'Beta feedback', LISTED),
    _guard('beta-feedback', BETA),
    _board(CLOSED, 'closed-board', 'Closed board', ANYONE, archived=True),  # archived: in no sign-up row
    _guard('closed-board', CLOSED),
    {'pk': 'BOARDS#SEEDED', 'sk': 'META'},
    _request(REQUEST, board_id=BETA, fields={'contact_email': 'lee@example.com'}),
    _support('sup_aa11', 'pat@example.net'),
    _support('sup_bb22', 'sam@example.org'),
    {'pk': f'FR#{REQUEST}', 'sk': ENRICHED, 'enrichment': {'summary': 'an export'}},
    _request(EARLY),  # filed before boards: no board_id, so the seeded board's
]
#: An ``anyone`` board's rate counter (shared/feature_boards_limits.py ``rate_key``): short-lived, never copied.
RATE = {'pk': f'RATE#{BETA}#{"ab" * 32}#2026-12-01', 'sk': 'COUNT', 'count': 2, 'ttl': 1767225600}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _boards_deployment(script, rows, *, extra: tuple[str, ...] = ()):
    """``copy_deployment`` with voc-feature-requests holding ``rows``, made again with its listing index (gsi1, as
    core-stack.ts makes it: the stores' and the sweeps' listings read it), an empty voc-participants, and each of
    ``extra`` empty (the other tables a step walks)."""
    import boto3

    from shared.indexes import FEATURE_REQUESTS_LISTING_INDEX
    from shared.test.moto_tables import create_table_with_gsi1

    deployments = copy_deployment(script, (), tables={TABLE: [], PARTICIPANTS: [], **{name: [] for name in extra}})
    dep = next(deployments)
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    dynamodb.Table(TABLE).delete()
    dep.boards = create_table_with_gsi1(dynamodb, TABLE, FEATURE_REQUESTS_LISTING_INDEX)
    dep.participants = dep.tables[PARTICIPANTS]
    for row in rows:
        dep.boards.put_item(Item=dict(row))
    yield dep
    next(deployments, None)


@pytest.fixture
def deployment(script):
    yield from _boards_deployment(script, [*ROWS, RATE])


#: Every copy table delta-gone walks but voc-aggregates (copy_deployment's own) and the optional engineering tables
#: (test_migrate_copy_delta_gone.py's), so the step can run over a boards deployment.
GONE_TABLES = ('voc-feedback', 'voc-memory', 'voc-conversations', 'voc-watermarks', 'voc-projects', 'voc-agents',
               'voc-radar')


@pytest.fixture
def every_table(script):
    """``deployment``'s rows with every other table delta-gone walks there too (a fixture, so moto is left whatever a
    test's assertions do)."""
    yield from _boards_deployment(script, ROWS, extra=GONE_TABLES)


@pytest.fixture
def two_boards(script):
    """An ``anyone`` board and a ``list`` board, each with its slug guard, and nothing else."""
    yield from _boards_deployment(script, [_board(OPEN, 'open-board', 'Open board', ANYONE), _guard('open-board', OPEN),
                                           _board(BETA, 'beta-feedback', 'Beta feedback', LISTED),
                                           _guard('beta-feedback', BETA)])


# jscpd:ignore-start — each step's test opens with these two (test_migrate_copy_board.py's): the step run, its copies.
def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, STEP, store, HOLDER, apply=apply)


def _copies(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return {key: row for key, row in rows_by_key(dep.boards).items() if key[0].startswith(f'WS#{dep.ws}#')}
# jscpd:ignore-end of the two helpers


def _audience_row(dep) -> dict[str, Any] | None:
    return dep.participants.get_item(Key={'pk': f'WS#{dep.ws}#SETTINGS', 'sk': 'board_audience'}).get('Item')


def _scope(dep):
    from shared.ws_repo import WorkspaceScope

    return WorkspaceScope(dep.ws)


# ── The copy ─────────────────────────────────────────────────────────────────

def test_a_dry_run_counts_the_family_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.boards), rows_by_key(deployment.participants)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report.get('outcome'), report.get('families')) == (
        'ready', 'would_copy', {'feedback_boards': len(ROWS)}), report
    assert (rows_by_key(deployment.boards), rows_by_key(deployment.participants)) == before


def test_every_row_moves_under_defaults_prefix_with_every_attribute_as_it_is(script, deployment):
    copied(_run(script, deployment.store))
    copies = _copies(deployment)
    assert set(copies) == {(f'WS#{deployment.ws}#{row["pk"]}', row['sk']) for row in ROWS}
    for row in ROWS:
        copy = copies[f'WS#{deployment.ws}#{row["pk"]}', row['sk']]
        kept = {name: value for name, value in copy.items()
                if name not in ('pk', 'gsi1pk', 'migrated_from', 'migrated_at')}
        assert kept == {name: value for name, value in row.items() if name not in ('pk', 'gsi1pk')}
        assert copy['migrated_from'] == {'pk': row['pk'], 'sk': row['sk']}
    # the sources stay where they are, the rate counter too
    assert all((row['pk'], row['sk']) in rows_by_key(deployment.boards) for row in [*ROWS, RATE])


def test_the_listing_index_is_placed_under_defaults_prefix(script, deployment):
    copied(_run(script, deployment.store))
    copies = _copies(deployment)
    board = copies[f'WS#{deployment.ws}#BOARD#{BETA}', 'META']
    request = copies[f'WS#{deployment.ws}#FR#{REQUEST}', 'META']
    assert (board['gsi1pk'], board['gsi1sk']) == (f'WS#{deployment.ws}#BOARDS', 'beta feedback')
    assert (request['gsi1pk'], request['gsi1sk']) == (f'WS#{deployment.ws}#FRS', f'{AT}#{REQUEST}')
    unlisted = [row for row in copies.values() if row['sk'] != 'META' or 'SEEDED' in row['pk']]
    assert unlisted
    assert not any('gsi1pk' in row or 'gsi1sk' in row for row in unlisted)


def test_the_copies_are_what_defaults_own_stores_read(script, deployment):
    """Default's readers find every copy with ``workspace=WorkspaceScope(d)``: its boards (archived too) by the
    listing, a board by its slug through its guard, the seed marker (so default's first read seeds nothing), each
    request by its id and on its board's listing (the one filed before boards on the seeded board's), and its +1s."""
    from shared.feature_boards_store import find_board, get_board, list_boards, seed_if_empty, was_seeded
    from shared.feature_requests_store import get_request, list_requests, requests_of_board, supports_of

    copied(_run(script, deployment.store))
    scope, table = _scope(deployment), deployment.boards
    assert {board['board_id'] for board in list_boards(table, workspace=scope)} == {SALES, BETA, CLOSED}
    assert (find_board(table, 'beta-feedback', workspace=scope) or {}).get('name') == 'Beta feedback'
    assert (get_board(table, CLOSED, workspace=scope) or {}).get('archived') is True
    assert was_seeded(table, workspace=scope)
    assert len(seed_if_empty(table, deployment.participants, lambda: 0, workspace=scope)) == 3
    assert (get_request(table, REQUEST, workspace=scope) or {}).get('fields') == {'contact_email': 'lee@example.com'}
    assert {row['request_id'] for row in list_requests(table, workspace=scope)} == {REQUEST, EARLY}
    assert [row['request_id'] for row in requests_of_board(table, BETA, workspace=scope)] == [REQUEST]
    assert [row['request_id'] for row in requests_of_board(table, SALES, workspace=scope)] == [EARLY]
    assert [row['support_id'] for row in supports_of(table, REQUEST, workspace=scope)] == ['sup_aa11', 'sup_bb22']
    enrichment = table.get_item(Key={'pk': f'WS#{deployment.ws}#FR#{REQUEST}', 'sk': ENRICHED})['Item']
    assert enrichment['enrichment'] == {'summary': 'an export'}
    # the deployment's own reads are as they were
    assert {board['board_id'] for board in list_boards(table)} == {SALES, BETA, CLOSED}


def test_the_rate_counters_are_never_copied_and_m1_places_them_ttl(script, deployment):
    report = copied(_run(script, deployment.store))
    assert report['families']['feedback_boards']['read'] == len(ROWS)
    assert not any('RATE#' in pk for pk, _sk in _copies(deployment))
    form = script.m1.families.classify(TABLE, RATE['pk'], RATE['sk'])
    assert (form.family, form.kind) == ('feedback_board_rates', 'ttl')


def test_a_rerun_writes_nothing_twice(script, deployment):
    first = _run(script, deployment.store)
    row = _audience_row(deployment)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': f'MIGRATION#{TABLE}#{STEP}'})
    again = _run(script, deployment.store)
    families = again['families']['feedback_boards']
    assert (families['copied'], families['already']) == (0, len(ROWS))
    assert (first['board_audience'], again['board_audience']) == ('rebuilt', 'unchanged')
    assert _audience_row(deployment) == row  # not even its updated_at


def test_the_copies_are_defaults_rows_to_m1(script, deployment):
    _run(script, deployment.store)
    assert defaults_rows_to_m1(script, TABLE, _copies(deployment))


# ── What reaches default's copy ──────────────────────────────────────────────

def test_defaults_hard_delete_sweeps_every_copy(script, deployment):
    """jobs/workspace_delete/sweeps.py ``feedback_boards`` (``_board_partitions``) reads default's two listings: every
    copied partition is one it deletes (each board and its guard, the marker, each request's partition whole)."""
    import boto3

    from jobs.workspace_delete.sweeps import PARTITION_FAMILIES
    from shared.ingest_tables import ingest_table

    _run(script, deployment.store)
    scope = _scope(deployment)
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    context = cast(Any, SimpleNamespace(scope=scope, feature_requests=ingest_table(scope, dynamodb, TABLE)))
    swept = set(PARTITION_FAMILIES['feedback_boards'](context))
    assert {pk for pk, _sk in _copies(deployment)} <= swept


def test_the_erasure_by_email_finds_the_copies_through_defaults_listing(script, deployment):
    """jobs/retention/boards.py ``workspace_page`` walks default's ``WS#{d}#FRS`` and each listed request's partition:
    the copied request and +1 naming an address are found there, no extra listing row needed."""
    from jobs.retention.boards import workspace_page

    _run(script, deployment.store)
    page = workspace_page(deployment.boards, _scope(deployment), 'pat@example.net', None)
    assert {(row['pk'], row['sk']) for row in page['Items']} == {
        (f'WS#{deployment.ws}#FR#{REQUEST}', 'META'), (f'WS#{deployment.ws}#FR#{REQUEST}', 'SUP#sup_aa11'),
        (f'WS#{deployment.ws}#FR#{EARLY}', 'META')}
    contact = workspace_page(deployment.boards, _scope(deployment), 'lee@example.com', None)
    assert [row['sk'] for row in contact['Items']] == ['META']


# ── Refused before any write ─────────────────────────────────────────────────

@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': f'BOARD#{BETA}', 'sk': 'OTHER'}, 'unknown_board_row'),
    ({**_board('brd_nothex!', 'odd', 'Odd', COMPANY)}, 'unknown_board_row'),  # not a board id
    ({**_board('brd_11111111', 'Not A Slug', 'Odd', COMPANY)}, 'unknown_board_row'),
    ({'pk': 'SLUG#beta-feedback', 'sk': 'META', 'board_id': BETA}, 'unknown_board_row'),
    ({'pk': 'SLUG#Not A Slug', 'sk': 'BOARD', 'board_id': BETA}, 'unknown_board_row'),
    ({'pk': 'SLUG#some-slug', 'sk': 'BOARD', 'board_id': 'no-board'}, 'unknown_board_row'),
    ({'pk': 'BOARDS#SEEDED', 'sk': 'OTHER'}, 'unknown_board_row'),
    ({'pk': f'FR#{REQUEST}', 'sk': 'VOTE#1'}, 'unknown_board_row'),
    ({'pk': 'FR#', 'sk': 'META', 'request_id': ''}, 'unknown_board_row'),
    ({'pk': 'FR#fr_1#2', 'sk': 'META', 'request_id': 'fr_1#2'}, 'unknown_board_row'),
    ({'pk': f'FR#{REQUEST}', 'sk': 'SUP#'}, 'unknown_board_row'),
    ({**_board('brd_22222222', 'two', 'Two', COMPANY), 'gsi2pk': 'X'}, 'index_not_placed'),
    ({**_support('sup_cc33', 'kim@example.org'), 'gsi1pk': 'FRS', 'gsi1sk': 'x'}, 'index_not_placed'),
    ({**_guard('guarded', BETA), 'gsi1sk': 'x'}, 'index_not_placed'),
    ({'pk': 'BOARDS#SEEDED', 'sk': 'META', 'gsi1pk': 'BOARDS'}, 'index_not_placed'),
    ({**_board('brd_33333333', 'three', 'Three', COMPANY), 'gsi1pk': 'FRS'}, 'not_its_listing'),
    ({k: v for k, v in _board('brd_44444444', 'four', 'Four', COMPANY).items() if k != 'gsi1sk'}, 'not_its_listing'),
    ({**_request('fr_aaaaaaaaaaaaaaaa'), 'gsi1pk': 'BOARDS'}, 'not_its_listing'),
    ({k: v for k, v in _request('fr_bbbbbbbbbbbbbbbb').items() if k != 'gsi1pk'}, 'not_its_listing'),
    ({**_board('brd_55555555', 'five', 'Five', COMPANY), 'board_id': BETA}, 'board_row_id_mismatch'),
    ({k: v for k, v in _request('fr_cccccccccccccccc').items() if k != 'request_id'}, 'board_row_id_mismatch'),
    ({**_support('sup_dd44', 'kim@example.org'), 'request_id': EARLY}, 'board_row_id_mismatch'),
    # a request's rows without its META: no listing names the partition, so default's delete would never find it
    ({**_support('sup_ee55', 'kim@example.org'), 'pk': 'FR#fr_dddddddddddddddd', 'request_id': 'fr_dddddddddddddddd'},
     'orphan_request_rows'),
    ({'pk': 'FR#fr_eeeeeeeeeeeeeeee', 'sk': ENRICHED, 'enrichment': {}}, 'orphan_request_rows'),
    # a slug guard no board names: default's delete finds a guard only by its board's slug
    (_guard('gone-board', 'brd_66666666'), 'orphan_slug_guard'),
    (_guard('old-slug', BETA), 'orphan_slug_guard'),
], ids=lambda value: value if isinstance(value, str) else None)
@pytest.mark.parametrize('apply', [True, False])
def test_a_row_the_stores_never_write_refuses_the_step_before_any_write(script, deployment, row, reason, apply):
    deployment.boards.put_item(Item=row)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason,
                                                                              'feedback_boards'), report
    assert _copies(deployment) == {}
    assert _audience_row(deployment) is None


# ── Default's board audience, rebuilt from its own boards ───────────────────

def _admits(dep, email: str) -> bool:
    from shared.participants_settings import audience_from_item, board_audience_admits

    return board_audience_admits(audience_from_item(_audience_row(dep)), {'company_domains': ['example.com']}, email)


def test_defaults_board_audience_is_rebuilt_from_its_copied_boards(script, deployment):
    """The union over default's non-archived boards (shared/feature_boards_audience.py ``derived_row``), written as
    default's own row: the company board admits the company's domains, the ``list`` board its domain and address; the
    archived ``anyone`` board is left out, so anyone else is refused."""
    report = copied(_run(script, deployment.store))
    assert report['board_audience'] == 'rebuilt'
    row = _audience_row(deployment) or {}
    assert {name: row.get(name) for name in ('company', 'anyone', 'domains', 'emails')} == {
        'company': True, 'anyone': False, 'domains': ['example.org'], 'emails': ['pat@example.net']}
    assert [_admits(deployment, email) for email in ('kim@example.com', 'sam@example.org', 'pat@example.net',
                                                     'someone@closed.example', 'someone@elsewhere.test')] == [
        True, True, True, False, False]
    # the deployment's own row is not written
    assert deployment.participants.get_item(Key={'pk': 'SETTINGS', 'sk': 'board_audience'}).get('Item') is None


def test_an_anyone_board_of_default_admits_any_address(script):
    for dep in _boards_deployment(script, [_board(OPEN, 'open-board', 'Open board', ANYONE),
                                           _guard('open-board', OPEN)]):
        copied(_run(script, dep.store))
        assert (_audience_row(dep) or {}).get('anyone') is True
        assert _admits(dep, 'someone@elsewhere.test')


def test_a_deployment_with_no_boards_writes_no_audience_row_and_says_so(script):
    """Never seeded: no board to copy, so no row is written (a workspace with no row admits no one, as one with no
    board would); default's first read of its boards seeds them, as any new workspace's does."""
    for dep in _boards_deployment(script, [RATE]):
        report = copied(_run(script, dep.store))
        assert (report['board_audience'], report['families']['feedback_boards']['read']) == ('no_boards', 0)
        assert rows_by_key(dep.participants) == {}


def _lock_taken_after(store, takes: int):
    """``store`` whose migration lock another holder takes after its first ``takes`` takes (the walk's pages)."""
    from shared.migration_lock import MigrationLockHeld

    taken: list[str] = []

    def take(holder: str) -> None:
        taken.append(holder)
        if len(taken) > takes:
            raise MigrationLockHeld
        store.take_lock(holder)

    return replace(store, take_lock=take)


def test_the_rebuild_stopped_by_the_lock_keeps_the_copies_and_a_rerun_writes_the_row(script, deployment):
    """The lock taken by another holder between the walk (one page) and the rebuild: refused ``migration_lock``, no
    ``board_audience``, every copy kept. A rerun on the kept checkpoint (its walk done) rebuilds the row."""
    stopped = _run(script, _lock_taken_after(deployment.store, 1))
    assert (stopped['status'], stopped.get('reason'), 'board_audience' in stopped) == (
        'refused', 'migration_lock', False), stopped
    assert len(_copies(deployment)) == len(ROWS)
    assert _audience_row(deployment) is None
    again = copied(_run(script, deployment.store))
    assert (again['board_audience'], again['families']['feedback_boards']['copied']) == ('rebuilt', len(ROWS))
    assert (_audience_row(deployment) or {}).get('domains') == ['example.org']


def test_the_rebuild_waits_for_the_walks_end(script, deployment):
    """A walk cut by ``--max-pages`` (one row a page, one page a run) reports ``more_pages`` and writes no row; the run
    that ends the walk writes it."""
    paged = replace(deployment.store, scan_page=one_row_a_page(deployment.store.scan_page))
    first = run_copy_step(script, STEP, paged, HOLDER, max_pages=1)
    assert (first['status'], first.get('outcome'), 'board_audience' in first) == ('ready', 'more_pages', False)
    assert _audience_row(deployment) is None
    last = copied(run_copy_step(script, STEP, paged, HOLDER, max_pages=100))
    assert last['board_audience'] == 'rebuilt'
    assert (_audience_row(deployment) or {}).get('company') is True


@pytest.mark.parametrize('narrowed', [{'audience': LISTED}, {'archived': True}], ids=['to-a-list', 'archived'])
def test_a_board_narrowed_since_its_copy_gives_the_narrower_row_in_m3s_delta(script, narrowed):
    """M3's delta puts the changed board's copy again (``replace_copy``) and the rebuild reads that copy by key, never
    an older version from default's listing index: an ``anyone`` board narrowed (or archived) since the copy no longer
    admits any address."""
    for dep in _boards_deployment(script, [_board(OPEN, 'open-board', 'Open board', ANYONE),
                                           _guard('open-board', OPEN)]):
        copied(_run(script, dep.store))
        assert _admits(dep, 'someone@elsewhere.test')
        dep.boards.update_item(Key={'pk': f'BOARD#{OPEN}', 'sk': 'META'},
                               UpdateExpression='SET ' + ', '.join(f'#{name} = :{name}' for name in narrowed),
                               ExpressionAttributeNames={f'#{name}': name for name in narrowed},
                               ExpressionAttributeValues={f':{name}': value for name, value in narrowed.items()})
        delta = copied(_run(script, replace(dep.store, delta='freeze-1')))
        assert (delta['families']['feedback_boards']['recopied'], delta['board_audience']) == (1, 'rebuilt')
        assert (_audience_row(dep) or {}).get('anyone') is False
        assert not _admits(dep, 'someone@elsewhere.test')


def test_a_listed_board_with_no_copy_yet_is_left_out_and_named(script, deployment):
    """A board the deployment lists whose copy default does not hold yet (made after the walk, here between a stopped
    rebuild and its rerun, whose walk is done and never walks again): left out of the row, which is still written from
    the others (it can only narrow who may sign up), and named in the report (``boards_without_copy``); never a
    refusal, which no rerun could clear. M3's delta copies it and rebuilds the row with it."""
    _run(script, _lock_taken_after(deployment.store, 1))
    deployment.boards.put_item(Item=_board(OPEN, 'open-board', 'Open board', ANYONE))
    report = copied(_run(script, deployment.store))
    assert (report['board_audience'], report['boards_without_copy']) == ('rebuilt', [OPEN]), report
    row = _audience_row(deployment) or {}
    assert {name: row.get(name) for name in ('company', 'anyone', 'domains', 'emails')} == {
        'company': True, 'anyone': False, 'domains': ['example.org'], 'emails': ['pat@example.net']}
    assert not _admits(deployment, 'someone@elsewhere.test')  # the open board's audience is not in the row
    assert _run_records(deployment)[-1].get('boards_without_copy') == [OPEN]  # the run record says it too
    delta = copied(_run(script, replace(deployment.store, delta='freeze-1')))
    assert (delta['board_audience'], delta['boards_without_copy']) == ('rebuilt', [])
    assert _admits(deployment, 'someone@elsewhere.test')


def _run_records(dep) -> list[dict[str, Any]]:
    """The deployment's records of the step's applied runs (voc-aggregates ``MIGRATION#runs``), oldest first."""
    from boto3.dynamodb.conditions import Key

    rows = dep.aggregates.query(KeyConditionExpression=Key('pk').eq('MIGRATION#runs'))['Items']
    return [row for row in rows if row.get('step') == STEP]


def test_with_no_listed_board_copied_the_row_is_empty_and_names_them_all(script, two_boards):
    """Every listed board without a copy in default (here its copy gone between a stopped rebuild and its rerun): the
    row is still written, empty (no company, no anyone, no domain, no address: it admits no one), never wider, and
    every board is named in ``boards_without_copy``, in the report and the run record."""
    dep = two_boards
    _run(script, _lock_taken_after(dep.store, 1))
    for board_id in (OPEN, BETA):
        dep.boards.delete_item(Key={'pk': f'WS#{dep.ws}#BOARD#{board_id}', 'sk': 'META'})
    report = copied(_run(script, dep.store))
    assert (report['board_audience'], sorted(report['boards_without_copy'])) == ('rebuilt', sorted([OPEN, BETA]))
    row = _audience_row(dep) or {}
    assert {name: row.get(name) for name in ('company', 'anyone', 'domains', 'emails')} == {
        'company': False, 'anyone': False, 'domains': [], 'emails': []}
    assert not any(_admits(dep, email) for email in ('someone@elsewhere.test', 'pat@example.net',
                                                      'kim@example.org', 'kim@example.com'))
    assert sorted(_run_records(dep)[-1].get('boards_without_copy') or []) == sorted([OPEN, BETA])


def test_a_walk_that_copied_every_listed_board_names_none_left_out(script, deployment):
    report = copied(_run(script, deployment.store))
    assert (report['board_audience'], report['boards_without_copy']) == ('rebuilt', [])


#: More boards than one audience row may hold together: 21 ``list`` boards of 50 domains each, 1050 domains (the
#: union's bound is 1000, shared/feature_boards_audience.py ``MAX_UNION_DOMAINS``).
TOO_MANY = [_board(f'brd_{index:08x}', f'wide-{index}', f'Wide {index}',
                   {'mode': 'list', 'domains': [f'd{index}x{entry}.example' for entry in range(50)], 'emails': []})
            for index in range(21)]


@pytest.mark.parametrize('apply', [True, False])
def test_an_audience_past_its_bounds_refuses_in_the_dry_run_and_in_apply(script, apply):
    """The dry run refuses what ``--apply`` would (after its walk, over the deployment's boards read by key), writing
    nothing; ``--apply`` refuses after its walk, its copies kept and no row written."""
    for dep in _boards_deployment(script, TOO_MANY):
        report = _run(script, dep.store, apply=apply)
        assert (report['status'], report.get('reason'), report.get('family')) == (
            'refused', 'board_audience_unbuilt', 'feedback_boards'), report
        assert len(_copies(dep)) == (len(TOO_MANY) if apply else 0)
        assert rows_by_key(dep.participants) == {}


@pytest.mark.parametrize(('row', 'named'), [
    ({**_support('sup_ee55', 'kim@example.org'), 'pk': 'FR#fr_dddddddddddddddd', 'request_id': 'fr_dddddddddddddddd'},
     {'pk': 'FR#fr_dddddddddddddddd', 'sk': 'SUP#sup_ee55'}),
    (_guard('gone-board', 'brd_66666666'), {'pk': 'SLUG#gone-board', 'sk': 'BOARD'}),
], ids=['orphan-request-rows', 'orphan-slug-guard'])
@pytest.mark.parametrize('apply', [True, False])
def test_an_orphan_refusal_names_the_row_to_remove(script, deployment, row, named, apply):
    deployment.boards.put_item(Item=row)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('row')) == ('refused', named), report


def test_the_dry_run_writes_no_audience_row(script, deployment):
    report = _run(script, deployment.store, apply=False)
    assert 'board_audience' not in report
    assert _audience_row(deployment) is None


# ── A +1 erased between M2 and M3: one key in both places ───────────────────

JOB, OTHER_JOB, LATE_JOB, RESTART_JOB = 'er_0123456789ab', 'er_ba9876543210', 'er_00aa11bb22cc', 'er_0000ffff0000'
SAM, PAT, KIM = 'sam@example.org', 'pat@example.net', 'kim@example.org'
#: Each +1's id before the erasure (the fixture's: sam's, pat's, and kim's given after M2).
SAM_OLD, PAT_OLD, KIM_OLD = 'sup_bb22', 'sup_aa11', 'sup_cc33'
#: Each job's own secret, as its first claim sets it on its job row (jobs/retention/runs.py ``claim_erasure_job``).
SECRETS = {JOB: '11' * 32, OTHER_JOB: '22' * 32, LATE_JOB: '33' * 32, RESTART_JOB: '44' * 32}


def _key(job: str, old_id: str, request_id: str = REQUEST) -> str:
    """The id an erasure job re-keys a +1 of the request to, in every place (shared/feature_requests_store.py
    ``erased_support_id``: ``sup_`` + the first 16 hex of HMAC-SHA256 under the job's secret over the request's id,
    a unit separator and the +1's old id)."""
    import hashlib
    import hmac

    key = bytes.fromhex(SECRETS[job])
    return 'sup_' + hmac.new(key, f'{request_id}\x1f{old_id}'.encode(), hashlib.sha256).hexdigest()[:16]


def _erase(dep, email: str, job: str, *, where: str = '') -> None:
    """The erasure by email's boards phase (jobs/retention/boards.py ``BoardEraser``) of the job ``job``, over every
    +1 of ``email`` in every place, the deployment's and default's (one run walks both), or only one (``where``:
    ``deployment``, ``default``: a job that stopped partway), each re-keyed in its own place and recounted there."""
    from jobs.retention.boards import STORE_BOARDS, BoardEraser

    run = {'mode': 'erase', 'run_id': 'run0000000001', 'job_id': job, 'field': 'email', 'erased_sources': [],
           'rekey_key': SECRETS[job]}
    eraser = BoardEraser(run, {STORE_BOARDS: dep.boards, 'aggregates': dep.aggregates}, None, '', email)
    in_default = f'WS#{dep.ws}#'
    for row in [row for row in rows_by_key(dep.boards).values()
                if str(row['sk']).startswith('SUP#') and row.get('email') == email
                and (not where or (where == 'default') == str(row['pk']).startswith(in_default))]:
        eraser.erase(row)


def _delta(script, dep, *, apply: bool = True) -> dict[str, Any]:
    return _run(script, replace(dep.store, delta='freeze-1'), apply=apply)


def _default_supports(dep) -> list[dict[str, Any]]:
    from shared.feature_requests_store import supports_of

    return supports_of(dep.boards, REQUEST, workspace=_scope(dep))


def _default_totals(dep) -> dict[str, Any]:
    return dep.boards.get_item(Key={'pk': f'WS#{dep.ws}#FR#{REQUEST}', 'sk': 'META'})['Item']['totals']


def _recounted_in_default(dep) -> dict[str, Any]:
    """Default's request's totals as its store's next recount makes them from the +1s default holds."""
    from shared.feature_requests_store import recompute_totals

    recompute_totals(dep.boards, REQUEST, 'beta', workspace=_scope(dep))
    return _default_totals(dep)


def _erased(supports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in supports if row.get('deidentified_at') and not row.get('email')]


def test_a_support_erased_between_m2_and_m3_counts_once_in_default(script, deployment):
    """M2 copies sam's +1; one erasure job then re-keys the deployment's +1 and default's copy to ONE key (the job's
    and the request's, ``erased_support_id``), default's keeping its copy markers with ``migrated_from.sk`` the new
    key. M3's delta finds the deployment's re-keyed +1 at that key, the migration's own copy (the engine's ``_ours``),
    and puts it again over it (``recopied``), never as a new row: default keeps exactly one +1 for sam, and its
    totals stay what they were before the delta."""
    copied(_run(script, deployment.store))
    _erase(deployment, SAM, JOB)
    before = _default_totals(deployment)
    [rekeyed] = _erased(_default_supports(deployment))
    assert rekeyed['support_id'] == _key(JOB, SAM_OLD)

    delta = _delta(script, deployment)
    assert (delta['status'], delta.get('outcome'), delta.get('reason')) == ('ready', 'copied', None), delta
    counts = delta['families']['feedback_boards']
    assert (counts['copied'], counts['recopied'] >= 1) == (0, True), counts

    supports = _default_supports(deployment)
    assert [row['support_id'] for row in _erased(supports)] == [_key(JOB, SAM_OLD)]
    assert [row['email'] for row in supports if row.get('email')] == [PAT]
    assert len(supports) == 2
    assert _default_totals(deployment) == before
    assert _recounted_in_default(deployment) == before
    assert int(before['supporters']) == 2


def test_defaults_rekeyed_copy_names_the_new_key_and_never_the_old_id(script, deployment):
    """D5, kept: no attribute of default's re-keyed +1 names the old, email-derived id; its ``migrated_from`` is the
    deployment's new key and its ``migrated_at`` the copy's (the feature-requests table has no stream, so nothing
    reads it there); the deployment's own re-keyed +1 has no copy marker."""
    import json

    copied(_run(script, deployment.store))
    copy_at = _copies(deployment)[f'WS#{deployment.ws}#FR#{REQUEST}', f'SUP#{SAM_OLD}']['migrated_at']
    _erase(deployment, SAM, JOB)
    rows = rows_by_key(deployment.boards)
    in_default = rows[f'WS#{deployment.ws}#FR#{REQUEST}', f'SUP#{_key(JOB, SAM_OLD)}']
    assert in_default['migrated_from'] == {'pk': f'FR#{REQUEST}', 'sk': f'SUP#{_key(JOB, SAM_OLD)}'}
    assert in_default['migrated_at'] == copy_at
    assert SAM_OLD not in json.dumps(in_default, default=str)
    assert SAM not in json.dumps(in_default, default=str)
    in_the_deployment = rows[f'FR#{REQUEST}', f'SUP#{_key(JOB, SAM_OLD)}']
    assert ('migrated_from' in in_the_deployment, 'migrated_at' in in_the_deployment) == (False, False)


def test_m2_rerun_after_the_erasure_meets_its_own_copy_at_the_shared_key(script, deployment):
    """M2 walked again after the erasure (its checkpoint gone): the deployment's re-keyed +1 meets default's at the
    same key, the migration's own copy (``changed``, left for M3's delta), nothing written for it."""
    copied(_run(script, deployment.store))
    _erase(deployment, SAM, JOB)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': f'MIGRATION#{TABLE}#{STEP}'})
    key = (f'WS#{deployment.ws}#FR#{REQUEST}', f'SUP#{_key(JOB, SAM_OLD)}')
    held = rows_by_key(deployment.boards)[key]
    again = _run(script, deployment.store)
    assert (again['status'], again.get('outcome'), again.get('reason')) == ('ready', 'copied', None), again
    counts = again['families']['feedback_boards']
    assert (counts['copied'], counts['changed'] >= 1) == (0, True), counts
    assert rows_by_key(deployment.boards)[key] == held  # left as it is, for M3's delta
    assert [row['support_id'] for row in _erased(_default_supports(deployment))] == [_key(JOB, SAM_OLD)]


def test_two_jobs_erasing_two_supporters_of_one_request_each_keep_their_own_key(script, deployment):
    copied(_run(script, deployment.store))
    _erase(deployment, SAM, JOB)
    _erase(deployment, PAT, OTHER_JOB)
    before = _default_totals(deployment)
    delta = _delta(script, deployment)
    assert (delta['status'], delta.get('outcome'), delta.get('reason')) == ('ready', 'copied', None), delta
    assert delta['families']['feedback_boards']['copied'] == 0
    supports = _default_supports(deployment)
    assert sorted(str(row['support_id']) for row in _erased(supports)) == sorted([_key(JOB, SAM_OLD), _key(OTHER_JOB, PAT_OLD)])
    assert len(supports) == 2
    assert _recounted_in_default(deployment) == before


def test_a_support_given_after_m2_and_erased_is_copied_under_its_new_key(script, deployment):
    """kim's +1 is given after M2 (default holds no copy of it), then erased by its own job: only the deployment's is
    re-keyed, and the delta copies it as any new row, beside sam's re-keyed one."""
    copied(_run(script, deployment.store))
    _erase(deployment, SAM, JOB)
    deployment.boards.put_item(Item=_support('sup_cc33', KIM))
    _erase(deployment, KIM, LATE_JOB)
    delta = _delta(script, deployment)
    assert (delta['status'], delta.get('outcome'), delta.get('reason')) == ('ready', 'copied', None), delta
    assert delta['families']['feedback_boards']['copied'] == 1
    erased = {str(row['support_id']): row for row in _erased(_default_supports(deployment))}
    assert sorted(erased) == sorted([_key(JOB, SAM_OLD), _key(LATE_JOB, KIM_OLD)])
    assert erased[_key(LATE_JOB, KIM_OLD)]['migrated_from'] == {'pk': f'FR#{REQUEST}', 'sk': f'SUP#{_key(LATE_JOB, KIM_OLD)}'}


def _delta_gone(script, dep) -> dict[str, Any]:
    """M3's ``delta-gone`` step in the delta pass, its walk capped (``max_pages``: a fixed bound, whatever it finds)."""
    from shared.test.migrate_scripts import READY_DRY_RUN

    return script.STEP_RUNS['delta-gone'](replace(dep.store, delta='freeze-1'), lambda: READY_DRY_RUN, apply=True,
                                          holder=HOLDER, now=script.m1.utc_now, max_pages=50)


def test_with_the_shared_key_delta_gone_finds_every_copy_and_nothing_gone(script, every_table):
    """The shared key keeps default's re-keyed +1 a copy (its ``migrated_from`` the deployment's new key, which the
    deployment holds), so delta-gone reads it and finds nothing gone: M3 goes on."""
    dep = every_table
    copied(_run(script, dep.store))
    _erase(dep, SAM, JOB)
    delta = _delta(script, dep)
    assert (delta['status'], delta.get('outcome'), delta.get('reason')) == ('ready', 'copied', None), delta
    report = _delta_gone(script, dep)
    assert (report['status'], report.get('outcome')) == ('ready', 'checked'), report
    assert report['read'] == len([row for row in _copies(dep).values() if 'migrated_from' in row])
    [rekeyed] = _erased(_default_supports(dep))
    assert script.gone_family(TABLE, rekeyed) == 'feedback_boards'  # a copy, read like every other


def test_a_restarted_erasure_under_a_new_job_makes_m3_refuse_by_name(script, every_table):
    """Named, not fixed (until a stable erasure id: a planned follow-up): an erasure that failed partway after re-keying
    the deployment's +1 (job J1) and was started again (a new job, J2) re-keys default's copy to another key. The
    delta copies the deployment's +1 under J1's key, and delta-gone then finds default's J2 copy pointing at a source
    the deployment does not hold: M3 refuses ``delta_gone_unplaced`` by name, deleting nothing, so the two +1s it
    leaves in default never pass the cut-over unseen (the runbook's way out: docs/multi-workspace.md)."""
    dep = every_table
    copied(_run(script, dep.store))
    _erase(dep, SAM, JOB, where='deployment')
    _erase(dep, SAM, RESTART_JOB, where='default')
    delta = copied(_delta(script, dep))
    assert delta['families']['feedback_boards']['copied'] == 1  # the deployment's +1 under J1's key
    before = rows_by_key(dep.boards)
    report = _delta_gone(script, dep)
    assert (report['status'], report.get('reason'), report.get('gone')) == (
        'refused', 'delta_gone_unplaced', {'feedback_boards': 1}), report
    assert rows_by_key(dep.boards) == before  # nothing deleted
    assert sorted(row['support_id'] for row in _erased(_default_supports(dep))) == sorted(
        [_key(JOB, SAM_OLD), _key(RESTART_JOB, SAM_OLD)])


# ── M1's families ────────────────────────────────────────────────────────────

def test_the_boards_are_a_family_m1_moves_with_its_step(script):
    families = script.m1.families
    for pk, sk in ((f'BOARD#{BETA}', 'META'), ('SLUG#beta-feedback', 'BOARD'), ('BOARDS#SEEDED', 'META'),
                   (f'FR#{REQUEST}', 'META'), (f'FR#{REQUEST}', 'SUP#sup_aa11'), (f'FR#{REQUEST}', ENRICHED)):
        form = families.classify(TABLE, pk, sk)
        assert (form.family, form.kind, form.personal) == ('feedback_boards', 'moves', True)
    assert (TABLE, 'feedback_boards') in families.STEPPED
    assert script.COPY_STEPS[STEP] == (TABLE, ('feedback_boards',))
    assert not families.awaiting_step('feedback_boards', 'moves', [TABLE])


def test_m1_no_longer_refuses_a_deployment_holding_boards(script):
    rows = [script.m1.families.Row(TABLE, row['pk'], row['sk']) for row in [*ROWS, RATE]]
    counts = script.m1.families.count(rows)
    assert (counts['feedback_boards'].kind, counts['feedback_boards'].rows) == ('moves', len(ROWS))
    assert (counts['feedback_board_rates'].kind, counts['feedback_board_rates'].rows) == ('ttl', 1)
    assert all(check.passed for check in script.m1.family_checks(counts, '')), script.m1.family_checks(counts, '')

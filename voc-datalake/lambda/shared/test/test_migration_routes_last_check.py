"""``scripts/workspaces/migration_last_check_tokens.py``, step 7's last check of the MCP tokens and OAuth grants
(7.603.00, piece 5b; voc-lead's ruling 3 of 12-15 and its 13:27 answers), against moto DynamoDB: step 5's ``tokens``
route applied first (its serving record written), then the freeze's own changes, then the check.

A stamp-only change passes; a token's or a grant's revoke during the freeze is re-recorded, named and known to M4's
rollback; any other change stops by count and writes nothing; the check reads no platform-admin row. The module is
loaded by path."""
from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from types import ModuleType
from typing import Any

import pytest

from shared.mcp_oauth_grants import grant_id, grant_item
from shared.mcp_oauth_store import put_grant
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script, rows_by_key
from shared.test.repo_paths import repo_root
from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    AGGREGATES,
    FAMILY_TABLES,
    OTHER_WS,
    PROJECTS,
    routes_store,
    tables,
)
from shared.test.routes_fixtures import DEFAULT_WS as WS
from shared.test.routes_fixtures import MIGRATION_KEY as KEY

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_last_check_tokens.py'
_UNROUTE = repo_root() / 'scripts' / 'workspaces' / 'migration_unroute.py'

TOKEN, ELSEWHERE, REVOKED = 'mt_a1', 'mt_o3', 'mt_r4'
GRANT = grant_id('sub-ada', 'client-1')   # a grant's id: one person's, one client's, in every workspace
ROWS = [
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{TOKEN}', 'secret_hash': 'h1', 'created_by': 'sub-ada', 'scope': 'read',
     'kind': 'global', 'last_used_at': '2026-12-01T09:00:00+00:00', 'rate_count': 3},
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{GRANT}', 'created_by': 'sub-ada', 'kind': 'oauth_grant', 'scope': 'read',
     'client_id': 'client-1', 'origin_jtis': [], 'chain_open_until': '2026-12-01T09:10:00+00:00',
     'consent_challenge_sha256': 'c1'},
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{ELSEWHERE}', 'secret_hash': 'h3', 'workspace': OTHER_WS, 'scope': 'read'},
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{REVOKED}', 'secret_hash': 'h4', 'revoked_at': '2026-11-30T09:00:00+00:00'},
    {'pk': 'MCPGTOKEN', 'sk': f'CREATOR#sub-ada#{TOKEN}'},
]


@pytest.fixture(scope='module')
def check() -> Iterator[ModuleType]:
    yield from loaded_script('migration_last_check_tokens', _SCRIPT,
                             (*LOADED_BY_MIGRATE_COPY, 'migration_last_check_tokens', 'migration_verify',
                              'migration_routes', 'migration_people', 'migration_quiet'))


@pytest.fixture(scope='module')
def unroute(check: ModuleType) -> Iterator[ModuleType]:
    """M4's rollback (migration_unroute.py), over the check's own routes module."""
    for module in loaded_script('migration_unroute', _UNROUTE, ('migration_unroute',)):
        assert module.routes is check.routes   # one routes module: the rollback reads the check's own record
        yield module


@pytest.fixture
def world(check: ModuleType, tables: tuple[Any, Any]) -> dict[str, Any]:
    """The tables after step 5's ``tokens`` route, and the routes' store over them."""
    projects, workspaces = tables
    store = routes_store(check.routes, tables)
    routed = check.routes.route_tokens(store, WS, KEY, apply=True)
    assert routed['status'] == 'ready', routed
    return {'projects': projects, 'workspaces': workspaces, 'store': store, 'tables': tables}


def _set(world: dict[str, Any], token: str, **fields: Any) -> None:
    """A token row's fields set (or, given None, removed), as a request under the freeze writes them."""
    row = rows_by_key(world['projects'])['MCPGTOKEN', f'TOKEN#{token}']
    row.update(fields)
    world['projects'].put_item(Item={name: value for name, value in row.items() if value is not None})


def _checked(check: ModuleType, world: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    store = dataclasses.replace(world['store'], **overrides)
    return check.last_check_tokens(store, WS, KEY, lambda: True)


def test_the_stamps_are_one_closed_list_and_none_is_a_routing_field(check):
    stamps, routing = check.routes.TOKEN_STAMP_FIELDS, check.routes.TOKEN_ROUTING_FIELDS
    assert len(set(stamps)) == len(stamps) == 8
    assert not set(stamps) & set(routing)
    assert {'revoked_at', 'scope', 'client_id', 'workspace'} <= set(routing)


def test_every_write_a_tokens_use_or_revoke_makes_is_a_stamp_or_the_revoke(check):
    """The writes the code makes on a token or grant row (the MCP server's rate and engineering windows, the grant's
    chain record, the two revokes: the writers this test reads) set, add or remove only the closed stamp list and
    ``revoked_at``."""
    writers = ('lambda/api/mcp_global_handler.py', 'lambda/shared/mcp_oauth_store.py', 'lambda/api/mcp_tokens_handler.py')
    source = '\n'.join((repo_root() / path).read_text() for path in writers)
    expressions = re.findall(r"'((?:SET|REMOVE|ADD) [^']+)'", source)
    written = {name for expression in expressions
               for name in re.findall(r'(?:SET |REMOVE |ADD |, )(#?[a-z_0-9]+)', expression)}

    assert len(expressions) == 7
    assert written == {*check.routes.TOKEN_STAMP_FIELDS, 'revoked_at'}


@pytest.mark.parametrize('stamp', ['last_used_at', 'rate_count', 'rate_window', 'eng_count', 'eng_window',
                                   'origin_jtis', 'chain_open_until', 'consent_challenge_sha256'])
def test_a_stamp_only_change_passes_and_writes_nothing(check, world, stamp):
    before = rows_by_key(world['workspaces'])
    _set(world, TOKEN, **{stamp: 'changed under the freeze'})
    _set(world, GRANT, **{stamp: None})

    answer = _checked(check, world)

    assert answer == {'status': 'ready', 'summary': {'tokens_checked': 3}}
    assert rows_by_key(world['workspaces']) == before


@pytest.mark.parametrize(('token', 'family', 'revoke'), [
    (TOKEN, 'token', {'revoked_at': '2026-12-02T10:00:00+00:00'}),
    (GRANT, 'grant', {'revoked_at': '2026-12-02T10:00:00+00:00', 'origin_jtis': [], 'chain_open_until': None,
                      'consent_challenge_sha256': None})], ids=['token', 'grant'])
def test_a_revoke_during_the_freeze_is_re_recorded_named_and_known_to_the_rollback(check, unroute, world, token,
                                                                                    family, revoke):
    _set(world, token, **revoke)

    answer = _checked(check, world)

    assert answer == {'status': 'ready', 'summary': {'tokens_checked': 3},
                      'carried': [{'kind': 'revoke', 'family': family, 'token_id': token}]}
    rolled = _rolled_back(unroute, world, apply=False)   # the rollback judges it by step 5's digests, not the carry
    assert (rolled.get('status'), rolled.get('routes', {}).get('tokens')) == (
        'ready', {'read': 4, 'unrouted': 3, 'revoked_in_hold': 1, 'outcome': 'would_unroute'})
    again = _checked(check, world)
    assert again == {'status': 'ready', 'summary': {'tokens_checked': 3},
                     'carried': [{'kind': 'revoke', 'family': family, 'token_id': token, 'carried_earlier': True}]}


@pytest.mark.parametrize(('change', 'off'), [
    ('scope-widened', {'unrecorded': 1, 'gone': 1}),
    ('client-changed', {'unrecorded': 1, 'gone': 1}),
    ('new-grant', {'unrecorded': 1}),
    ('unrevoked', {'unrecorded': 1, 'gone': 1}),
    ('revoke-and-scope', {'unrecorded': 1, 'gone': 1}),
    ('revoke-stored-null', {'unrecorded': 1, 'gone': 1}),
    ('revoke-stored-empty', {'unrecorded': 1, 'gone': 1}),
    ('minted-unrouted', {'unrouted': 1}),
    ('row-gone', {'gone': 1}),
    ('consented-again-elsewhere', {'gone': 1})],
    ids=['scope-widened', 'client-changed', 'new-grant', 'unrevoked', 'revoke-and-scope', 'revoke-stored-null',
         'revoke-stored-empty', 'minted-unrouted', 'row-gone', 'consented-again-elsewhere'])
def test_any_other_change_stops_by_count_and_writes_nothing(check, world, change, off):
    revoked = {'revoked_at': '2026-12-02T10:00:00+00:00'}
    {'scope-widened': lambda: _set(world, TOKEN, scope='write'),
     'client-changed': lambda: _set(world, GRANT, client_id='client-2'),
     'new-grant': lambda: world['projects'].put_item(Item={
         'pk': 'MCPGTOKEN', 'sk': 'TOKEN#mg_new', 'kind': 'oauth_grant', 'workspace': WS, 'scope': 'write'}),
     'unrevoked': lambda: _set(world, REVOKED, revoked_at=None),
     'revoke-and-scope': lambda: _set(world, TOKEN, scope='write', **revoked),
     'revoke-stored-null': lambda: world['projects'].put_item(Item={
         **rows_by_key(world['projects'])['MCPGTOKEN', f'TOKEN#{TOKEN}'], 'revoked_at': None}),
     'revoke-stored-empty': lambda: _set(world, TOKEN, revoked_at=''),
     'minted-unrouted': lambda: world['projects'].put_item(Item={'pk': 'MCPGTOKEN', 'sk': 'TOKEN#mt_new'}),
     'row-gone': lambda: world['projects'].delete_item(Key={'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{TOKEN}'}),
     'consented-again-elsewhere': lambda: put_grant(world['projects'], grant_item(
         subject='sub-ada', username='ada', is_admin=False, client_id='client-1', client_kind='desktop',
         scope='read', project_id=None, code_challenge='c2', now=datetime(2026, 12, 2, 10, tzinfo=UTC),
         workspace=OTHER_WS)),
     }[change]()
    before = rows_by_key(world['workspaces'])

    answer = _checked(check, world)

    assert answer == {'status': 'refused', 'reason': 'last_check_tokens_differ'} | {
        'unrecorded': 0, 'unrouted': 0, 'gone': 0} | off
    assert rows_by_key(world['workspaces']) == before


def test_a_stop_is_judged_whole_before_any_revoke_is_carried(check, world):
    _set(world, GRANT, revoked_at='2026-12-02T10:00:00+00:00')
    _set(world, TOKEN, scope='write')
    before = rows_by_key(world['workspaces'])

    answer = _checked(check, world)

    assert (answer.get('reason'), answer.get('unrecorded')) == ('last_check_tokens_differ', 1)
    assert rows_by_key(world['workspaces']) == before


def test_another_workspaces_token_is_not_compared(check, world):
    _set(world, ELSEWHERE, scope='write', revoked_at='2026-12-02T10:00:00+00:00')
    assert _checked(check, world) == {'status': 'ready', 'summary': {'tokens_checked': 3}}


@pytest.mark.parametrize('closing', [None, {'done': False}], ids=['no-closing-record', 'not-done'])
def test_a_tokens_route_not_done_stops_by_name(check, world, closing):
    key = {'pk': f'WS#{WS}', 'sk': 'MIGRATION#serving#tokens#end'}
    if closing is None:
        world['workspaces'].delete_item(Key=key)
    else:
        world['workspaces'].put_item(Item={**key, 'route': 'tokens', 'pages': 1, **closing})

    assert _checked(check, world) == {'status': 'refused', 'reason': 'tokens_route_not_done'}


def test_the_check_reads_only_the_tokens_and_their_record_never_a_platform_admin_row(check, world):
    reads: list[tuple[str, str, str]] = []
    projected: set[tuple[str, ...]] = set()
    store = world['store']

    def query_page(table: str, pk: str, prefix: str, fields: tuple[str, ...], cursor: Any) -> Any:
        reads.append((table, pk, prefix))
        projected.add(fields)
        return store.query_page(table, pk, prefix, fields, cursor)

    def query_control(pk: str, prefix: str, fields: tuple[str, ...], cursor: Any) -> Any:
        reads.append(('control', pk, prefix))
        return store.query_control(pk, prefix, fields, cursor)

    def read_control(key: dict[str, str], fields: tuple[str, ...]) -> Any:
        reads.append(('control', key['pk'], key['sk']))
        return store.read_control(key, fields)

    def never(*_args: Any) -> Any:
        raise AssertionError('the check read a row outside the tokens and their record')

    answer = _checked(check, world, query_page=query_page, query_control=query_control, read_control=read_control,
                      read_row=never, read_full=never)

    assert answer['status'] == 'ready'
    assert set(reads) == {(PROJECTS, 'MCPGTOKEN', 'TOKEN#'), ('control', f'WS#{WS}', 'MIGRATION#serving#tokens#'),
                          ('control', f'WS#{WS}', 'MIGRATION#serving#tokens#end')}
    assert projected == {check.routes.TOKEN_ROUTING_FIELDS}   # only the routing fields: never a secret's hash
    assert 'secret_hash' not in check.routes.TOKEN_ROUTING_FIELDS


def test_a_lost_hold_stops_lock_lost_and_writes_nothing(check, world):
    _set(world, TOKEN, revoked_at='2026-12-02T10:00:00+00:00')
    before = rows_by_key(world['workspaces'])
    renewals = iter([True, True, True])   # the start, the record's one page, the tokens' one page

    answer = check.last_check_tokens(world['store'], WS, KEY, lambda: next(renewals, False))

    assert answer == {'status': 'refused', 'reason': 'lock_lost'}
    assert rows_by_key(world['workspaces']) == before


@pytest.mark.parametrize('broken', [{'was': None}, {'digests': b''}, {'digests': b'x' * 16}],
                         ids=['no-was', 'no-digest', 'short-digest'])
def test_a_malformed_carry_record_stops_by_name(check, world, broken):
    _set(world, TOKEN, revoked_at='2026-12-02T10:00:00+00:00')
    assert _checked(check, world)['status'] == 'ready'
    carries = [row for (_pk, sk), row in rows_by_key(world['workspaces']).items()
               if sk.startswith('MIGRATION#serving#tokens#revoked#')]
    assert len(carries) == 1
    world['workspaces'].put_item(Item={name: value for name, value in {**carries[0], **broken}.items()
                                       if value is not None})

    assert _checked(check, world) == {'status': 'refused', 'reason': 'carry_record_malformed'}


def test_a_carry_that_does_not_read_back_stops_by_name(check, world):
    _set(world, TOKEN, revoked_at='2026-12-02T10:00:00+00:00')

    answer = _checked(check, world, put_record=lambda _record: None)

    assert answer == {'status': 'refused', 'reason': 'last_check_carry_failed', 'route': 'tokens'}


def test_more_token_pages_than_the_cap_stop_by_name(check, world):
    store = routes_store(check.routes, world['tables'], page_rows=1)   # the record in 2 or 3 pages, the 4 tokens in 4 or 5

    answer = check.last_check_tokens(store, WS, KEY, lambda: True, max_pages=3)

    assert answer == {'status': 'refused', 'reason': 'page_cap_reached'}


def test_a_record_past_the_page_cap_stops_by_name_before_any_token_is_read(check, world):
    store = routes_store(check.routes, world['tables'], page_rows=1)   # the record's page and closing record: 2 pages
    read: list[str] = []

    def query_page(*args: Any) -> Any:
        read.append(args[1])
        return store.query_page(*args)

    answer = check.last_check_tokens(dataclasses.replace(store, query_page=query_page), WS, KEY, lambda: True,
                                     max_pages=1)

    assert (answer, read) == ({'status': 'refused', 'reason': 'page_cap_reached'}, [])


def _rolled_back(unroute: ModuleType, world: dict[str, Any], *, apply: bool) -> dict[str, Any]:
    """M4's undo (migration_unroute.py ``unroute``) over the moto tables: its check pass, then its writes."""
    import boto3

    store = unroute.dynamodb_store(boto3.resource('dynamodb', region_name='us-east-1'),
                                   {**FAMILY_TABLES, PROJECTS: world['projects'].name},
                                   world['workspaces'].name)
    return unroute.unroute(store, WS, KEY, apply=apply)


@pytest.mark.parametrize(('token', 'family'), [(TOKEN, 'token'), (GRANT, 'grant')], ids=['token', 'grant'])
def test_the_rollback_accepts_a_revoke_during_the_hold_the_last_check_never_carried(unroute, world, token, family):
    """A revoke before step 7 ran (no last check, no carry): M4's undo takes the row back, its revoke kept."""
    revoke = {'revoked_at': '2026-12-02T10:00:00+00:00', **({'chain_open_until': None} if family == 'grant' else {})}
    _set(world, token, **revoke)

    answer = _rolled_back(unroute, world, apply=True)

    assert (answer.get('status'), answer.get('routes', {}).get('tokens')) == (
        'ready', {'read': 4, 'unrouted': 3, 'revoked_in_hold': 1, 'outcome': 'unrouted'})
    row = rows_by_key(world['projects'])['MCPGTOKEN', f'TOKEN#{token}']
    assert ('workspace' in row, row.get('revoked_at')) == (False, '2026-12-02T10:00:00+00:00')


@pytest.mark.parametrize('change', [{'scope': 'write'}, {'scope': 'write', 'revoked_at': '2026-12-02T10:00:00+00:00'},
                                    {'client_id': 'client-2'}, {'revoked_at': None}, {'revoked_at': ''}],
                         ids=['scope-widened', 'revoke-and-scope', 'client', 'revoke-stored-null', 'revoke-empty'])
def test_the_rollback_still_refuses_any_other_change_of_a_serving_token_writing_nothing(unroute, world, change):
    world['projects'].put_item(Item={**rows_by_key(world['projects'])['MCPGTOKEN', f'TOKEN#{GRANT}'], **change})
    before = rows_by_key(world['projects'])

    answer = _rolled_back(unroute, world, apply=True)

    assert (answer.get('status'), answer.get('reason'), answer.get('stopped_at'), answer.get('checked')) == (
        'stopped', 'serving_row_not_recorded', 'tokens', True)
    assert rows_by_key(world['projects']) == before


def test_a_second_revokes_carry_failing_keeps_the_first_and_a_rerun_carries_it(check, world):
    """Two revokes: the second's carry does not read back, so the check stops; the first's record stands, and the
    rerun names it carried earlier and carries the second."""
    for token in (TOKEN, GRANT):
        _set(world, token, revoked_at='2026-12-02T10:00:00+00:00')
    puts: list[str] = []

    def second_lost(record: Any) -> None:
        puts.append(record['sk'])
        if len(puts) == 1:
            world['store'].put_record(record)

    stopped = _checked(check, world, put_record=second_lost)
    again = _checked(check, world)

    assert (stopped, len(puts)) == ({'status': 'refused', 'reason': 'last_check_carry_failed', 'route': 'tokens'}, 2)
    stood = TOKEN if puts[0].endswith(check._ref(KEY, {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{TOKEN}'})) else GRANT
    family = {TOKEN: 'token', GRANT: 'grant'}
    assert sorted(again.get('carried', []), key=lambda named: named['token_id']) == sorted(
        [{'kind': 'revoke', 'family': family[token], 'token_id': token, **({'carried_earlier': True}
                                                                          if token == stood else {})}
         for token in (TOKEN, GRANT)], key=lambda named: named['token_id'])


def test_a_carry_record_vouches_for_nothing_to_the_rollback(check, unroute, world):
    """A ``revoked#`` record naming a widened grant's digest: the rollback reads step 5's record only, so it refuses."""
    _set(world, GRANT, scope='write')
    widened = check.routes.serving_digest(KEY, rows_by_key(world['projects'])['MCPGTOKEN', f'TOKEN#{GRANT}'])
    world['workspaces'].put_item(Item={'pk': f'WS#{WS}', 'sk': 'MIGRATION#serving#tokens#revoked#forged',
                                       'route': 'tokens', 'digests': bytes.fromhex(widened), 'was': b'\x01' * 32})

    answer = _rolled_back(unroute, world, apply=True)

    assert (answer.get('status'), answer.get('reason'), answer.get('checked')) == (
        'stopped', 'serving_row_not_recorded', True)


def test_an_earlier_carry_whose_step_5_digest_is_not_pending_vouches_for_nothing(check, world):
    """A ``revoked#`` record whose replaced digest step 5 never recorded vouches for nothing: the revoke is judged
    again from step 5's own digest and carried anew, its record rewritten."""
    _set(world, TOKEN, revoked_at='2026-12-02T10:00:00+00:00')
    assert _checked(check, world)['status'] == 'ready'
    carry = [row for (_pk, sk), row in rows_by_key(world['workspaces']).items()
             if sk.startswith('MIGRATION#serving#tokens#revoked#')]
    assert len(carry) == 1
    world['workspaces'].put_item(Item={**carry[0], 'was': b'\x01' * 32})

    answer = _checked(check, world)

    assert answer == {'status': 'ready', 'summary': {'tokens_checked': 3},
                      'carried': [{'kind': 'revoke', 'family': 'token', 'token_id': TOKEN}]}
    rewritten = rows_by_key(world['workspaces'])[f'WS#{WS}', carry[0]['sk']]
    assert bytes(getattr(rewritten['was'], 'value', rewritten['was'])) != b'\x01' * 32

"""M3-5a, the open-writes steps (scripts/workspaces/migrate_open_writes.py): run under the
cut-over's hold once M3's mark names default and before the freeze row's lift, they open default to its people:

1. default's copied agents that were on at the source are turned back on (``migration_enabled``: ``enabled`` true; a
   ``migration_paused`` restored as the pause it was; both marks dropped; stamped), each only while its mark, an owner
   still one of default's members (7.525.00) and the kept pause read are there;
2. ``migration_pending`` comes off default's members' ``USER#{sub}`` / ``WS#{d}`` rows, so default lists for them;
3. default's data_version is bumped once;
4. last, the review links' saved deployment rows are deleted (``WS#{d}`` / ``MIGRATION#docshare#…``), so a stop before
   leaves M4's rollback the rows it needs.

A dry run counts what it would change and writes nothing; each step only changes what is still to change, so a rerun
changes nothing more; the run's guard (the hold's renewal) is called before each page, whose writes follow, and a stop
ends the run naming its step. Against moto."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from types import ModuleType
from typing import Any

import pytest

from shared.test.migrate_scripts import loaded_script, rows_by_key
from shared.test.repo_paths import repo_root

SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_open_writes.py'
DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
PAUSED = {'at': '2026-11-01T09:00:00+00:00', 'by': 'sub-ada'}
ON, PAUSED_ID, OFF, GONE, THEIRS = (f'ag_{n:012x}' for n in range(1, 6))
SAVED_LINK = (f'WS#{DEFAULT}', 'MIGRATION#docshare#sh_one')
#: The agents' owner's member row in default (7.525.00: the turn-on's transaction checks it stands).
ADA_MEMBER = {'pk': f'WS#{DEFAULT}', 'sk': 'MEMBER#sub-ada'}
TABLES = ('voc-workspaces', 'voc-agents', 'voc-aggregates')


def _agent(ws: str, agent: str, **fields: Any) -> dict[str, Any]:
    return {'pk': f'WS#{ws}#AGENT#{agent}', 'sk': 'META', 'agent_id': agent, 'name': agent, 'owner_sub': 'sub-ada',
            **fields}


def _listed(ws: str, sk: str, **fields: Any) -> dict[str, Any]:
    return {'pk': f'WS#{ws}#AGENT_REGISTRY', 'sk': sk, **fields}


AGENT_ROWS = [
    # Default's registry: four agents (one whose META is gone) and a workflow (it carries an id, never read).
    *(_listed(DEFAULT, f'AGENT#{agent}', agent_id=agent) for agent in (ON, PAUSED_ID, OFF, GONE)),
    _listed(DEFAULT, 'WORKFLOW#wf_one', workflow_id='wf_one', agent_id=ON),
    _agent(DEFAULT, ON, enabled=False, migration_enabled=True),
    _agent(DEFAULT, PAUSED_ID, enabled=False, migration_enabled=True, paused=False, migration_paused=PAUSED),
    _agent(DEFAULT, OFF, enabled=False),
    # Another workspace's agent with the mark (never default's to turn on).
    _listed(OTHER, f'AGENT#{THEIRS}', agent_id=THEIRS),
    _agent(OTHER, THEIRS, enabled=False, migration_enabled=True),
]
WORKSPACE_ROWS = [
    {'pk': SAVED_LINK[0], 'sk': SAVED_LINK[1], 'link': {'secret': 'x'}, 'saved_at': '2026-12-08'},
    {'pk': f'WS#{OTHER}', 'sk': 'MIGRATION#docshare#sh_two', 'link': {'secret': 'y'}, 'saved_at': '2026-12-08'},
    {'pk': f'WS#{DEFAULT}', 'sk': 'MEMBER#sub-ada', 'role': 'admin'},
    {'pk': f'WS#{DEFAULT}', 'sk': 'MEMBER#sub-ben', 'role': 'viewer'},
    {'pk': f'WS#{DEFAULT}', 'sk': 'MEMBER#sub-dee', 'role': 'viewer'},  # no USER# row: counted missing
    {'pk': 'USER#sub-ada', 'sk': f'WS#{DEFAULT}', 'role': 'admin', 'migration_pending': True},
    {'pk': 'USER#sub-ben', 'sk': f'WS#{DEFAULT}', 'role': 'viewer'},
    {'pk': 'USER#sub-cy', 'sk': f'WS#{OTHER}', 'role': 'viewer', 'migration_pending': True},
]


def _no_guard() -> None:
    return None


@pytest.fixture(scope='module')
def script() -> Iterator[ModuleType]:
    yield from loaded_script('migrate_open_writes', SCRIPT, (
        'migrate_open_writes', 'migration_routes', 'migration_copy', 'migration_people', 'migration_quiet',
        'migration_agents'))


def _store(script: ModuleType, page_rows: int = 100) -> Any:
    import boto3

    return script.dynamodb_store(boto3.resource('dynamodb', region_name='us-east-1'),
                                 {'voc-agents': 'voc-agents', 'voc-aggregates': 'voc-aggregates'}, 'voc-workspaces',
                                 page_rows=page_rows)


@pytest.fixture
def world(script: ModuleType) -> Iterator[dict[str, Any]]:
    """voc-workspaces, voc-agents and voc-aggregates in moto, seeded, and the script's store over them."""
    from moto import mock_aws

    from shared.test.moto_tables import create_pk_sk_table

    with mock_aws():
        tables = {name: create_pk_sk_table(name) for name in TABLES}
        for table, rows in (('voc-workspaces', WORKSPACE_ROWS), ('voc-agents', AGENT_ROWS)):
            for row in rows:
                tables[table].put_item(Item=dict(row))
        yield {'store': _store(script), **tables}


def _open(script: ModuleType, world: dict[str, Any], **options: Any) -> dict[str, Any]:
    options.setdefault('guard', _no_guard)
    return script.open_writes(options.pop('store', world['store']), DEFAULT, apply=options.pop('apply', True),
                              **options)


def _snapshot(world: dict[str, Any]) -> dict[str, Any]:
    return {name: rows_by_key(world[name]) for name in TABLES}


def _meta(world: dict[str, Any], ws: str, agent: str) -> dict[str, Any]:
    return world['voc-agents'].get_item(Key={'pk': f'WS#{ws}#AGENT#{agent}', 'sk': 'META'})['Item']


def _version(world: dict[str, Any]) -> int:
    row = world['voc-aggregates'].get_item(Key={'pk': f'WS#{DEFAULT}#METRIC#meta', 'sk': 'data_version'}).get('Item')
    return int(row['v']) if row else 0


def test_a_dry_run_says_what_it_would_change_and_writes_nothing(script, world):
    before = _snapshot(world)
    report = _open(script, world, apply=False)
    assert (report['status'], report['outcome']) == ('ready', 'would_open')
    assert (report['agents']['read'], report['agents_enabled'], report['agents']['paused_restored'],
            report['members']['cleared'], report['members']['missing'], report['links']['read'],
            report['data_version_bumped']) == (4, 2, 1, 1, 1, 1, False)
    assert _snapshot(world) == before


def test_it_opens_default_and_nothing_else(script, world):
    report = _open(script, world)
    assert (report['status'], report['outcome'], report['agents_enabled'], report['members']['cleared'],
            report['data_version_bumped']) == ('ready', 'opened', 2, 1, True)
    workspaces = rows_by_key(world['voc-workspaces'])
    on, paused = _meta(world, DEFAULT, ON), _meta(world, DEFAULT, PAUSED_ID)
    assert (on['enabled'], on['updated_by'], 'migration_enabled' in on) == (True, 'migration', False)
    assert (paused['enabled'], paused['paused'], paused['paused_at'], paused['paused_by']) == (
        True, True, PAUSED['at'], PAUSED['by'])
    assert not {'migration_enabled', 'migration_paused'} & set(paused)
    assert _meta(world, DEFAULT, OFF) == AGENT_ROWS[7]
    assert _meta(world, OTHER, THEIRS) == AGENT_ROWS[9]
    assert 'migration_pending' not in workspaces['USER#sub-ada', f'WS#{DEFAULT}']
    assert workspaces['USER#sub-cy', f'WS#{OTHER}']['migration_pending'] is True
    assert _version(world) == 1
    assert SAVED_LINK not in workspaces
    assert (f'WS#{OTHER}', 'MIGRATION#docshare#sh_two') in workspaces


def test_a_rerun_changes_nothing_more(script, world):
    _open(script, world)
    agents, workspaces = rows_by_key(world['voc-agents']), rows_by_key(world['voc-workspaces'])
    again = _open(script, world)
    assert (again['status'], again['links']['dropped'], again['agents_enabled'], again['members']['cleared']) == (
        'ready', 0, 0, 0)
    assert (rows_by_key(world['voc-agents']), rows_by_key(world['voc-workspaces'])) == (agents, workspaces)


@pytest.mark.parametrize(('stop_at_call', 'step'), [(1, 'turn-agents-on'), (2, 'clear-pending'), (3, 'bump-version')])
def test_a_stop_ends_the_run_in_its_step_and_keeps_the_saved_links(script, world, stop_at_call, step):
    """The hold lost at a later page: stopped, named, no later step run, the saved link rows still there for a
    rollback, and the version not moved."""
    calls: list[int] = []

    def guard() -> None:
        calls.append(1)
        if len(calls) == stop_at_call:
            raise script.routes.RouteStopped('lock_lost')

    report = _open(script, world, guard=guard)
    assert (report['status'], report['reason'], report['stopped_at']) == ('stopped', 'lock_lost', step)
    assert (SAVED_LINK in rows_by_key(world['voc-workspaces']), _version(world)) == (True, 0)


def test_every_page_is_guarded_before_it_is_read_and_its_writes_made_before_the_next(script, world):
    """One row a page: the guard is called once a page of each walk (the registry's 5 rows, the members' 3: moto ends
    a walk on its last full page; the bump's 1; the links' walk 2), each page's writes made before the next page's
    guard."""
    seen: list[bool] = []
    report = _open(script, world, store=_store(script, page_rows=1),
                   guard=lambda: seen.append(_meta(world, DEFAULT, ON)['enabled'] is True))
    assert (report['status'], report['agents_enabled'], report['members']['read']) == ('ready', 2, 3)
    assert len(seen) == 5 + 3 + 1 + 2
    assert seen[:2] == [False, True]  # the first agent's write made before the second page's guard


def test_the_page_cap_stops_a_walk(script, world):
    report = _open(script, world, store=_store(script, page_rows=1), max_pages=1)
    assert (report['status'], report['reason'], report['stopped_at']) == (
        'stopped', 'page_cap_reached', 'turn-agents-on')


def test_a_pause_whose_pauser_retention_took_off_is_restored_without_one(script, world):
    world['voc-agents'].put_item(Item=_agent(DEFAULT, PAUSED_ID, enabled=False, migration_enabled=True, paused=False,
                                             migration_paused={'at': PAUSED['at']}))
    _open(script, world)
    meta = _meta(world, DEFAULT, PAUSED_ID)
    assert (meta['enabled'], meta['paused'], meta['paused_at'], 'paused_by' in meta) == (True, True, PAUSED['at'], False)


def test_an_agent_an_erasure_turned_off_stays_off(script, world):
    """Its owner erased: no ``owner_sub``, the mark still there. Only an admin turns it on, becoming its owner."""
    row = _agent(DEFAULT, ON, enabled=False, migration_enabled=True)
    del row['owner_sub']
    world['voc-agents'].put_item(Item=row)
    report = _open(script, world)
    assert (report['agents']['no_owner'], _meta(world, DEFAULT, ON)['enabled']) == (1, False)


def test_a_kept_pause_that_is_not_a_mapping_leaves_the_agent_off(script, world):
    world['voc-agents'].put_item(Item=_agent(DEFAULT, PAUSED_ID, enabled=False, migration_enabled=True,
                                             migration_paused='paused'))
    report = _open(script, world)
    assert (report['agents']['malformed'], _meta(world, DEFAULT, PAUSED_ID)['enabled']) == (1, False)


def test_the_conditional_writes_refuse_a_row_changed_meanwhile(world):
    """The store's own conditions, against moto: an agent without the mark, with another kept pause, with a kept pause
    where none was read, or without an owner, and a member row without the mark, are each refused and left as they
    were."""
    store, agents = world['store'], world['voc-agents']
    assert store.turn_agent_on({'pk': f'WS#{DEFAULT}#AGENT#{OFF}', 'sk': 'META'}, None, ADA_MEMBER) is False
    paused_key = {'pk': f'WS#{DEFAULT}#AGENT#{PAUSED_ID}', 'sk': 'META'}
    assert store.turn_agent_on(paused_key, {'at': 'another time'}, ADA_MEMBER) is False
    assert store.turn_agent_on(paused_key, None, ADA_MEMBER) is False
    agents.put_item(Item={**_agent(DEFAULT, ON, enabled=False, migration_enabled=True), 'owner_sub': ''})
    assert store.turn_agent_on({'pk': f'WS#{DEFAULT}#AGENT#{ON}', 'sk': 'META'}, None, ADA_MEMBER) is False
    assert store.clear_pending({'pk': 'USER#sub-ben', 'sk': f'WS#{DEFAULT}'}) is False
    assert (_meta(world, DEFAULT, OFF), _meta(world, DEFAULT, PAUSED_ID)) == (AGENT_ROWS[7], AGENT_ROWS[6])


def test_an_agent_changed_meanwhile_is_counted_never_overwritten(script, world):
    report = _open(script, world, store=replace(world['store'], turn_agent_on=lambda _key, _paused, _member: False))
    assert (report['status'], report['agents_enabled'], report['agents']['changed']) == ('ready', 0, 2)
    assert _meta(world, DEFAULT, ON)['enabled'] is False


def test_an_agent_whose_owner_left_default_stays_off_counted(script, world):
    """7.504.00's carry: its owner is no longer one of default's members (no ``MEMBER#`` row), so it is never turned
    on, as 7.484.00's enable refuses an owner who left; counted and named."""
    world['voc-agents'].put_item(Item={**_agent(DEFAULT, ON, enabled=False, migration_enabled=True),
                                       'owner_sub': 'sub-gone'})
    report = _open(script, world)
    assert (report['agents']['owner_not_member'], report['agents_enabled']) == (1, 1)   # the paused one still on
    assert (_meta(world, DEFAULT, ON)['enabled'], _meta(world, DEFAULT, ON)['migration_enabled']) == (False, True)


def test_a_member_row_gone_between_the_read_and_the_write_refuses_the_turn_on(world):
    """The turn-on and the owner's member row are one transaction: a removal landing after the read refuses it."""
    world['voc-workspaces'].delete_item(Key=dict(ADA_MEMBER))
    key = {'pk': f'WS#{DEFAULT}#AGENT#{ON}', 'sk': 'META'}
    assert world['store'].turn_agent_on(key, None, ADA_MEMBER) is False
    assert _meta(world, DEFAULT, ON)['enabled'] is False


def test_a_member_row_holding_no_role_is_an_owner_who_left(script, world):
    """Round 1's nit 1: a member row is a member only with a role (shared/workspace.py ``ROLES``, as ``stored_role``)."""
    world['voc-workspaces'].put_item(Item=dict(ADA_MEMBER))   # its role gone
    report = _open(script, world)
    assert (report['agents']['owner_not_member'], report['agents_enabled']) == (2, 0)


def test_the_turn_on_is_bound_to_the_owner_it_read(world):
    """The transaction's agent row must still name the owner whose member row it checks."""
    key = {'pk': f'WS#{DEFAULT}#AGENT#{ON}', 'sk': 'META'}
    assert world['store'].turn_agent_on(key, None, {'pk': f'WS#{DEFAULT}', 'sk': 'MEMBER#sub-ben'}) is False
    assert _meta(world, DEFAULT, ON)['enabled'] is False


def test_a_failed_bump_stops_the_run_with_the_rest_done_and_a_rerun_finishes(script, world):
    report = _open(script, world, store=replace(world['store'], bump_version=lambda _ws: False))
    assert (report['status'], report['reason'], report['stopped_at'], report['agents_enabled']) == (
        'stopped', 'data_version_not_bumped', 'bump-version', 2)
    workspaces = rows_by_key(world['voc-workspaces'])
    assert 'migration_pending' not in workspaces['USER#sub-ada', f'WS#{DEFAULT}']
    assert (SAVED_LINK in workspaces, _version(world)) == (True, 0)
    agents = rows_by_key(world['voc-agents'])
    again = _open(script, world)
    assert (again['status'], again['agents_enabled'], _version(world)) == ('ready', 0, 1)
    assert SAVED_LINK not in rows_by_key(world['voc-workspaces'])
    assert rows_by_key(world['voc-agents']) == agents


def test_a_default_that_is_no_workspace_id_is_refused_before_anything(script, world):
    before = _snapshot(world)
    with pytest.raises(ValueError, match='workspace'):
        script.open_writes(world['store'], 'not-a-workspace', apply=True, guard=_no_guard)
    assert _snapshot(world) == before

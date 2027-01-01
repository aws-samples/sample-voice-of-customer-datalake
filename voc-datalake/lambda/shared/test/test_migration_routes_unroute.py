"""``scripts/workspaces/migration_unroute.py``: M4's undo of step 5's routes, the hold's way back (moto DynamoDB).

Each test routes a small deployment with the routes themselves (migration_routes.py, applied), so the records the
undo checks are the real ones, then undoes it: the deployment's tokens, voice sessions, form lookups and review
links read as before the routes; the deleted projects' marks and default's plugin rows are left. A row not in its
route's record, a route never recorded, a saved link gone, or default's copy of a link changed with no erasure's
record of it refuses by name, with nothing written; an erasure that de-identified default's copy keeps the erased
address out of the link written back. The modules are loaded by path."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime
from types import ModuleType
from typing import Any

import boto3
import pytest

from shared.digests import sha256_hex
from shared.review_share_audience import link_digest
from shared.test.migrate_scripts import loaded_script, rows_by_key
from shared.test.repo_paths import repo_root
from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    AGENTS,
    AGGREGATES,
    FAMILY_TABLES,
    OTHER_WS,
    PARTICIPANTS,
    PROJECTS,
    routes,
    routes_store,
    tables,
)
from shared.test.routes_fixtures import DEFAULT_WS as WS
from shared.test.routes_fixtures import MIGRATION_KEY as KEY

UNROUTE_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_unroute.py'
NOW = datetime(2026, 12, 10, 5, 0, tzinfo=UTC)
TOKEN, ELSEWHERE = 'mcpg_' + 'a' * 32, 'mcpg_' + 'b' * 32
FORM, PIN = 'ff_' + 'a' * 32, 'pf_' + 'd' * 16
SHARE = 'shr_' + 'a' * 32
#: Participant tokens' hashes: the deployment's (a response and an unsubscribe one), another workspace's own.
SENT, OPT_OUT, THEIRS = 'a' * 64, 'b' * 64, 'c' * 64
TTL = 1798761600


def _link(**extra: Any) -> dict[str, Any]:
    return {'pk': f'DOCSHARE#{SHARE}', 'sk': 'META', 'share_id': SHARE, 'project_id': 'p1', 'secret_hash': 'h-link',
            'audience': {'mode': 'list', 'emails': ['reviewer@example.com']}, 'created_by_name': 'Ada', 'ttl': TTL,
            **extra}


ROWS = [
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{TOKEN}', 'secret_hash': 'h1', 'created_by': 'sub-ada', 'scope': 'read'},
    {'pk': 'MCPGTOKEN', 'sk': f'TOKEN#{ELSEWHERE}', 'secret_hash': 'h2', 'workspace': OTHER_WS},
    {'pk': f'WS#{WS}#PROJECT_IDS', 'sk': 'p1'},
    {'pk': f'WS#{WS}#PROJECT#p1', 'sk': 'META', 'name': 'a project'},
    {'pk': f'WS#{WS}#PROJECT#p1', 'sk': 'VOICE#s1'},
    {'pk': 'VOICE#s1', 'sk': 'SESSION', 'session_id': 's1', 'project_id': 'p1', 'transcript': 'a talk'},
    {'pk': 'PROJECT#p1', 'sk': 'META', 'name': 'a project'},  # the deployment's, live: no deleted mark
    {'pk': f'WS#{WS}#DOCSHARE_IDS', 'sk': SHARE},
    _link(),
    {**_link(), 'pk': f'WS#{WS}#DOCSHARE#{SHARE}'},  # M2's copy in default
]
PARTICIPANT_ROWS = [
    {'pk': f'TOKEN#{SENT}', 'sk': 'RESPONSE', 'ask_id': 'ask1', 'person_id': 'per1', 'project_id': 'p1'},
    {'pk': f'TOKEN#{OPT_OUT}', 'sk': 'UNSUB', 'person_id': 'per1'},
    {'pk': f'TOKEN#{THEIRS}', 'sk': 'UNSUB', 'person_id': 'per2', 'workspace_id': OTHER_WS},
]
#: (8.00.00) The assistant's plans: the deployment's (its META and a step, which names no scope) and another
#: workspace's own.
AGENT_ROWS = [
    {'pk': 'PLAN#pl1', 'sk': 'META', 'approver_sub': 'sub-ada', 'status': 'completed',
     'created_at': '2026-12-01T09:00:00+00:00'},
    {'pk': 'PLAN#pl1', 'sk': 'STEP#s1', 'status': 'completed'},
    {'pk': 'PLAN#pl2', 'sk': 'META', 'approver_sub': 'sub-ed', 'status': 'completed', 'workspace_id': OTHER_WS},
]
AGGREGATE_ROWS = [
    {'pk': f'WS#{WS}#FEEDBACK_FORM', 'sk': f'FORM#{FORM}', 'name': 'Exit survey', 'enabled': True},
    {'pk': f'WS#{WS}#FEEDBACK_FORM', 'sk': f'FORM#{PIN}', 'name': 'A pin form', 'enabled': False},
]


@pytest.fixture(scope='module')
def unroute() -> Iterator[ModuleType]:
    yield from loaded_script('migration_unroute', UNROUTE_SCRIPT,
                             ('migration_unroute', 'migration_routes', 'migration_copy', 'migration_people',
                              'migration_quiet'))


@pytest.fixture
def world(tables: tuple[Any, Any], routes: ModuleType, unroute: ModuleType) -> dict[str, Any]:
    """The moto tables with the aggregates' rows put, the deployment as it was before any route, both stores."""
    projects, workspaces = tables
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    aggregates = resource.Table(AGGREGATES)
    for row in AGGREGATE_ROWS:
        aggregates.put_item(Item=dict(row))
    store = unroute.dynamodb_store(resource, {**FAMILY_TABLES, PROJECTS: projects.name}, workspaces.name)
    return {'projects': projects, 'workspaces': workspaces, 'aggregates': aggregates, 'store': store,
            'routes_store': routes_store(routes, tables), 'before': _deployment(projects, workspaces)}


def _deployment(projects: Any, workspaces: Any) -> dict[Any, Any]:
    """What the deployment serves from: voc-projects', voc-participants' and voc-agents' rows outside default's
    partitions, and the lookups."""
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    participants, agents = resource.Table(PARTICIPANTS), resource.Table(AGENTS)
    rows = {key: row for table in (projects, participants, agents) for key, row in rows_by_key(table).items()
            if not key[0].startswith(f'WS#{WS}#')}
    lookups = {key: row for key, row in rows_by_key(workspaces).items() if key[0].startswith('FORM#')}
    return {**rows, **lookups}


def _routed(routes: ModuleType, world: dict[str, Any]) -> None:
    """Step 5's six routes the undo reverses, applied (their records written)."""
    store = world['routes_store']
    for answer in (routes.route_tokens(store, WS, KEY, apply=True),
                   routes.route_participant_tokens(store, WS, KEY, apply=True),
                   routes.route_plans(store, WS, KEY, apply=True),
                   routes.route_voice_sessions(store, WS, KEY, apply=True),
                   routes.route_forms(store, WS, KEY, apply=True, now=lambda: NOW),
                   routes.route_review_links(store, WS, KEY, apply=True, now=lambda: NOW)):
        assert answer['status'] == 'ready', answer


def _undo(unroute: ModuleType, world: dict[str, Any], *, apply: bool = True) -> dict[str, Any]:
    return unroute.unroute(world['store'], WS, KEY, apply=apply, now=NOW.timestamp)  # before the links' ttl


def test_the_undo_puts_back_every_row_the_routes_changed(routes, unroute, world):
    _routed(routes, world)
    assert _deployment(world['projects'], world['workspaces']) != world['before']
    answer = _undo(unroute, world)
    assert (answer.get('status'), answer.get('outcome')) == ('ready', 'unrouted'), answer
    assert _deployment(world['projects'], world['workspaces']) == world['before']
    assert {route: counts.get('unrouted') for route, counts in (answer.get('routes') or {}).items()} == {
        'tokens': 1, 'participant-tokens': 2, 'plans': 1, 'voice-sessions': 1, 'forms': 1, 'review-links': 1}
    assert answer.get('left') == ['deleted-projects', 'plugins']


def test_a_dry_run_checks_every_route_and_writes_nothing(routes, unroute, world):
    _routed(routes, world)
    routed = rows_by_key(world['projects']), rows_by_key(world['workspaces'])
    answer = _undo(unroute, world, apply=False)
    assert (answer.get('status'), answer.get('outcome')) == ('ready', 'would_unroute'), answer
    assert (rows_by_key(world['projects']), rows_by_key(world['workspaces'])) == routed


def test_a_rerun_after_an_undo_finds_nothing_to_undo(routes, unroute, world):
    _routed(routes, world)
    _undo(unroute, world)
    again = _undo(unroute, world)
    assert again.get('status') == 'ready'
    assert {route: counts.get('unrouted') for route, counts in (again.get('routes') or {}).items()} == dict.fromkeys(
        ('tokens', 'participant-tokens', 'plans', 'voice-sessions', 'forms', 'review-links'), 0)
    assert _deployment(world['projects'], world['workspaces']) == world['before']


def test_a_row_its_route_never_recorded_refuses_before_any_write(routes, unroute, world):
    """The voice session names default but its digest is in no page of the route's record (the page gone, the
    closing record still done). The check pass refuses, so even the tokens, undone first in the writes, stay
    routed."""
    _routed(routes, world)
    world['workspaces'].delete_item(Key={'pk': f'WS#{WS}', 'sk': 'MIGRATION#serving#voice-sessions#000000'})
    routed = rows_by_key(world['projects']), rows_by_key(world['workspaces'])
    answer = _undo(unroute, world)
    assert (answer['status'], answer['reason'], answer['stopped_at'], answer['checked']) == (
        'stopped', 'serving_row_not_recorded', 'voice-sessions', True)
    assert (rows_by_key(world['projects']), rows_by_key(world['workspaces'])) == routed


def test_a_route_the_cut_over_stopped_inside_is_undone_as_far_as_it_went(routes, unroute, world):
    """A cut-over that stopped inside ``forms`` (its closing record not done) and before ``review-links`` (none):
    the forms' pages' records still name what it routed, and the review links were never routed."""
    store = world['routes_store']
    for answer in (routes.route_tokens(store, WS, KEY, apply=True),
                   routes.route_voice_sessions(store, WS, KEY, apply=True),
                   routes.route_forms(store, WS, KEY, apply=True, now=lambda: NOW)):
        assert answer['status'] == 'ready', answer
    world['workspaces'].update_item(Key={'pk': f'WS#{WS}', 'sk': 'MIGRATION#serving#forms#end'},
                                    UpdateExpression='SET done = :f', ExpressionAttributeValues={':f': False})
    answer = _undo(unroute, world)
    assert answer['status'] == 'ready', answer
    assert (answer['routes']['forms']['unrouted'], answer['routes']['review-links']['unrouted']) == (1, 0)
    assert _deployment(world['projects'], world['workspaces']) == world['before']


def _undone_without_the_saved_link(routes, unroute, world: dict[str, Any]) -> dict[str, Any]:
    """The routes applied, then the review link's saved row deleted, then the undo: its answer."""
    _routed(routes, world)
    world['workspaces'].delete_item(Key={'pk': f'WS#{WS}', 'sk': f'MIGRATION#docshare#{SHARE}'})
    return _undo(unroute, world)


def test_a_saved_link_gone_refuses_before_any_write(routes, unroute, world):
    answer = _undone_without_the_saved_link(routes, unroute, world)
    assert (answer['reason'], answer['stopped_at']) == ('saved_link_missing', 'review-links')
    token = rows_by_key(world['projects'])['MCPGTOKEN', f'TOKEN#{TOKEN}']
    assert token['workspace'] == WS   # the check pass refused: the token, first in the writes, still routed


def _erase_from_the_copy(world: dict[str, Any], *, recorded: str | None, share: str = SHARE) -> None:
    """An erasure by email that, through the hold, de-identified default's copy of the link (its address out of the
    audience, a list audience left with none revoked), and its record: ``'done'`` (the outcome beside the attempt),
    ``'attempt'`` (an erasure cut between its write and its outcome), or none. The record's link ref is the erasure's
    own (jobs/retention/project_people.py ``_link_step``: ``link_digest`` of the stored id)."""
    world['projects'].update_item(
        Key={'pk': f'WS#{WS}#DOCSHARE#{share}', 'sk': 'META'},
        UpdateExpression='SET audience = :a, revoked = :r, revoked_by = :b',
        ExpressionAttributeValues={':a': {'mode': 'list', 'emails': []}, ':r': True, ':b': 'an erasure'})
    record = f'{WS}#link#p1#{link_digest(share)}#er_0123456789ab'
    for suffix, action in (('', 'deidentifying'), ('#done', 'deidentified')):
        if recorded == 'done' or (recorded == 'attempt' and not suffix):
            world['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#workspace_projects', 'sk': record + suffix,
                                               'action': action})


def _undone_without_the_address(unroute: Any, world: Any, share: str) -> dict[str, Any]:
    """The undo kept the erased address out of the review link ``share``: its restored routing row."""
    answer = _undo(unroute, world)
    assert answer['status'] == 'ready', answer
    assert answer['routes']['review-links']['erased_kept_out'] == 1
    restored = rows_by_key(world['projects'])[f'DOCSHARE#{share}', 'META']
    assert 'reviewer@example.com' not in str(restored)
    return restored


@pytest.mark.parametrize('recorded', ['done', 'attempt'])
def test_an_address_erased_from_defaults_copy_is_never_written_back(routes, unroute, world, recorded):
    _routed(routes, world)
    _erase_from_the_copy(world, recorded=recorded)
    restored = _undone_without_the_address(unroute, world, SHARE)
    assert (restored['audience'], restored['revoked'], restored['secret_hash']) == (
        {'mode': 'list', 'emails': []}, True, 'h-link')
    assert 'workspace_id' not in restored   # the deployment's own row again, not a routing row


def test_an_address_erased_from_defaults_copy_of_a_hashed_link_is_never_written_back(routes, unroute, world):
    """8.00.00 review (workspace-11): a link made since 8.00.00 is stored by its hashed id (``shk_``), whose erasure
    record names it by the stored hash (``link_digest``), not a hash of it: the undo finds that record."""
    hashed = 'shk_' + 'c' * 64
    for row in ({'pk': f'WS#{WS}#DOCSHARE_IDS', 'sk': hashed}, _link(pk=f'DOCSHARE#{hashed}', share_id=hashed),
                _link(pk=f'WS#{WS}#DOCSHARE#{hashed}', share_id=hashed)):
        world['projects'].put_item(Item=row)
    _routed(routes, world)
    _erase_from_the_copy(world, recorded='done', share=hashed)
    restored = _undone_without_the_address(unroute, world, hashed)
    assert 'workspace_id' not in restored


def test_a_copy_changed_with_no_erasures_record_refuses_named(routes, unroute, world):
    _routed(routes, world)
    _erase_from_the_copy(world, recorded=None)
    answer = _undo(unroute, world)
    assert (answer['reason'], answer['stopped_at']) == ('link_copy_changed', 'review-links')
    assert rows_by_key(world['projects'])[f'DOCSHARE#{SHARE}', 'META']['workspace_id'] == WS


def test_an_erasure_meanwhile_refuses_the_put_back_and_writes_no_address(routes, unroute, world):
    """An erasure of default takes no migration lock: it de-identifies the copy after the undo read it equal to the
    saved row and before the link's write. The write's transaction checks the copy as read, so it refuses; the routing
    row stays, and the rerun takes the copy's new fields."""
    _routed(routes, world)
    store = world['store']

    def erased_meanwhile(back: Any) -> bool:
        _erase_from_the_copy(world, recorded='done')
        return store.put_back(back)

    answer = unroute.unroute(replace(store, put_back=erased_meanwhile), WS, KEY, apply=True, now=NOW.timestamp)
    assert (answer['reason'], answer['stopped_at']) == ('link_changed', 'review-links')
    assert rows_by_key(world['projects'])[f'DOCSHARE#{SHARE}', 'META']['workspace_id'] == WS   # never put back
    rerun = _undo(unroute, world)
    assert rerun['routes']['review-links']['erased_kept_out'] == 1
    assert 'reviewer@example.com' not in str(rows_by_key(world['projects'])[f'DOCSHARE#{SHARE}', 'META'])


def test_a_session_naming_another_project_than_its_pointer_refuses_named(routes, unroute, world):
    _routed(routes, world)
    world['projects'].update_item(Key={'pk': 'VOICE#s1', 'sk': 'SESSION'}, UpdateExpression='SET project_id = :p',
                                  ExpressionAttributeValues={':p': 'p9'})
    answer = _undo(unroute, world)
    assert (answer['reason'], answer['stopped_at']) == ('session_project_differs', 'voice-sessions')
    assert rows_by_key(world['projects'])['VOICE#s1', 'SESSION']['workspace_id'] == WS   # never written


def test_a_copy_gone_refuses_named(routes, unroute, world):
    _routed(routes, world)
    world['projects'].delete_item(Key={'pk': f'WS#{WS}#DOCSHARE#{SHARE}', 'sk': 'META'})
    assert (_undo(unroute, world)['reason'], _undo(unroute, world)['stopped_at']) == (
        'link_copy_missing', 'review-links')


def test_a_routing_row_past_its_ttl_whose_copy_the_ttl_swept_is_left_to_expire(routes, unroute, world):
    """voc-projects' TTL sweeps a routing row and default's copy on their own days: past the link's ttl, a copy
    gone is an expiry, counted ``expired``, nothing put back and the undo never stopped; before it, still refused."""
    _routed(routes, world)
    world['projects'].delete_item(Key={'pk': f'WS#{WS}#DOCSHARE#{SHARE}', 'sk': 'META'})
    before = unroute.unroute(world['store'], WS, KEY, apply=True, now=lambda: float(TTL - 1))
    assert (before['status'], before['reason']) == ('stopped', 'link_copy_missing'), before
    answer = unroute.unroute(world['store'], WS, KEY, apply=True, now=lambda: float(TTL))
    assert answer['status'] == 'ready', answer
    assert {name: answer['routes']['review-links'][name] for name in ('unrouted', 'expired')} == {
        'unrouted': 0, 'expired': 1}
    assert rows_by_key(world['projects'])[f'DOCSHARE#{SHARE}', 'META'].get('workspace_id') == WS  # left to expire


def test_an_erasure_record_of_another_link_does_not_count(routes, unroute, world):
    _routed(routes, world)
    _erase_from_the_copy(world, recorded=None)
    other = f"{WS}#link#p1#{sha256_hex('shr_' + 'b' * 32)[:24]}#er_0123456789ab#done"
    world['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#workspace_projects', 'sk': other})
    assert _undo(unroute, world).get('reason') == 'link_copy_changed'


def test_a_token_minted_in_another_workspace_is_never_touched(routes, unroute, world):
    _routed(routes, world)
    _undo(unroute, world)
    assert rows_by_key(world['projects'])['MCPGTOKEN', f'TOKEN#{ELSEWHERE}'].get('workspace') == OTHER_WS


def test_a_lost_hold_stops_the_undo_named(routes, unroute, world):
    _routed(routes, world)

    def lost() -> None:
        raise routes.RouteStopped('lock_lost')

    answer = unroute.unroute(world['store'], WS, KEY, apply=True, guard=lost, now=NOW.timestamp)
    assert (answer['status'], answer['reason'], answer['stopped_at']) == ('stopped', 'lock_lost', 'tokens')

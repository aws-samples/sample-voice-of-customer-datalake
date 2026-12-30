"""The participants routes' two-workspace cases (8.00.00): their world and one ``RouteCase`` per route, in the shapes
of cross_workspace_worlds.py ``WORLDS`` and ``CASES`` (the seam-off suite, test_cross_workspace_routes.py), which merge
them; test_cross_workspace_case_tables.py runs the suite's five checks over them meanwhile.

Each place (A, B, and the deployment under A's ids, as a request naming no workspace reads them) holds a person on a
list, a project the list is linked to, an ask still sending and a finished ask, each named with the place's mark.
"""
from __future__ import annotations

from collections.abc import Generator, Mapping
from contextlib import ExitStack, contextmanager
from typing import Any, Final
from unittest.mock import MagicMock, patch

import boto3
from cross_workspace_worlds import (
    _AS_BEFORE,
    A_MARK,
    B_MARK,
    UNKNOWN,
    WS_A,
    WS_B,
    RouteCase,
    World,
    _caller,
    _domain_resolution,
    _tables,
    resolution_stores,
)
from engagement_fixtures import accepted_erasure_start
from moto_helpers import pk_sk_table

#: Each place's ids (the deployment's rows under A's).
IDS: Final[dict[str, dict[str, str]]] = {
    side: {'list_id': f'lst_{tail}', 'person_id': f'per_{tail}', 'project_id': f'proj-{tail}',
           'open_ask': f'ask_{tail[:-1]}1', 'done_ask': f'ask_{tail[:-1]}2'}
    for side, tail in (('A', '00000000000000a0'), ('B', '00000000000000b0'), (UNKNOWN, '00000000000000f0'))}
_ADMIN_SUB: Final = 'sub-ada'


def _seed_place(participants: Any, projects: Any, scope: Any, ids: Mapping[str, str], mark: str) -> None:
    """One place's person on its list, the list linked to its project, and its two asks (one queued, one sent)."""
    from shared import participants_asks, participants_lists, participants_store
    from shared.participants_asks import ASK_SENT, create_ask, finish_ask
    from shared.participants_lists import add_member, create_list, link
    from shared.participants_store import create_person
    from shared.project_keys import project_pk

    projects.put_item(Item={'pk': project_pk(ids['project_id'], workspace=scope), 'sk': 'META',
                            'visibility': 'public', 'owner_sub': _ADMIN_SUB, 'name': f'{mark} launch'})
    with patch.object(participants_store, 'new_id', return_value=ids['person_id']):
        create_person(participants, email=f'{mark}@example.com', email_lc=f'{mark}@example.com',
                      fields={'name': f'{mark} panelist'}, origin='manual', created_by=_ADMIN_SUB, workspace=scope)
    with patch.object(participants_lists, 'new_id', return_value=ids['list_id']):
        create_list(participants, {'name': f'{mark} panel', 'kind': 'paid'}, _ADMIN_SUB, workspace=scope)
    add_member(participants, ids['list_id'], ids['person_id'], _ADMIN_SUB, workspace=scope)
    link(participants, ids['project_id'], 'LIST', ids['list_id'], _ADMIN_SUB, workspace=scope)
    fields = {'subject': f'{mark} survey', 'message': 'Tell us more.', 'link': {'kind': 'url',
                                                                                'url': 'https://example.com/s'}}
    for key in ('open_ask', 'done_ask'):
        with patch.object(participants_asks, 'new_id', return_value=ids[key]):
            create_ask(participants, fields, [ids['person_id']], _ADMIN_SUB, workspace=scope)
    finish_ask(participants, ids['done_ask'], ASK_SENT, workspace=scope)


def _seed() -> None:
    from shared.ws_repo import WorkspaceScope

    participants = pk_sk_table('participants', gsi1_index='gsi1')
    projects = pk_sk_table('projects')
    aggregates = pk_sk_table('aggregates')
    aggregates.put_item(Item={'pk': 'SETTINGS#brand', 'sk': 'config', 'brand_name': 'Before Workspaces'})
    for scope, ids, mark in ((None, IDS['A'], 'before workspaces'), (WorkspaceScope(WS_A), IDS['A'], A_MARK),
                             (WorkspaceScope(WS_B), IDS['B'], B_MARK)):
        _seed_place(participants, projects, scope, ids, mark.replace(' ', '-'))


_STORES = resolution_stores(_seed)


@contextmanager
def participants_world(lambda_context: Any) -> Generator[World]:
    """The engagement Lambda's participants routes over the two seeded workspaces and the deployment's rows; its
    resolver (shared/request_workspace.py) reads the seeded workspaces afresh, the send job's self-invoke a double."""
    import engagement_handler
    from shared import engagement_config

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _STORES)
        stack.enter_context(patch.dict('os.environ', {
            'PARTICIPANTS_TABLE': 'participants', 'FEATURE_REQUESTS_TABLE': 'requests', 'PROJECTS_TABLE': 'projects',
            'APP_USER_POOL_ID': 'us-east-1_AppPool1', 'BOARD_USER_POOL_ID': 'us-east-1_BoardPool1',
            'FRONTEND_URL': 'https://voc.example.com', 'EMAIL_FROM': 'noreply@voc.example.com',
            'ENGAGEMENT_FUNCTION': 'voc-engagement-api', 'RETENTION_FUNCTION': 'voc-retention',
            'SETTINGS_FUNCTION': 'voc-settings-api'}))
        projects, aggregates = _tables('projects', 'aggregates')
        engagement_config._table.cache_clear()
        stack.callback(engagement_config._table.cache_clear)
        stack.enter_context(patch('shared.engagement_config.get_dynamodb_resource',
                                  return_value=boto3.resource('dynamodb', region_name='us-east-1')))
        stack.enter_context(patch('shared.engagement_config.get_aggregates_table', return_value=aggregates))
        stack.enter_context(patch('shared.participants_ask_routes.get_aggregates_table', return_value=aggregates))
        # (8.00.00, G103; review cdk-02) a person's erasure starts the boards erasure of their address through the
        # settings API (its route's own suite: test_erasure_participant_origin.py): its answer a double.
        settings_call = accepted_erasure_start()
        stack.enter_context(patch('shared.participant_supports.call_domain', settings_call))
        stack.enter_context(patch('shared.engagement_identity.get_projects_table', return_value=projects))
        invoke = MagicMock(name='invoke')
        stack.enter_context(patch('shared.participants_send.invoke_lambda_async', invoke))
        # (the suite's events carry no API Gateway host: an ask's links are built from this base)
        stack.enter_context(patch('shared.participants_ask_routes._api_base',
                                  return_value='https://api.example.com/v1'))
        yield World(call=_caller(engagement_handler, lambda_context), doubles={'cognito': cognito, 'invoke': invoke,
                                                                   'settings_call': settings_call})


#: A delete's record (shared/delete_audit.py): the deployment's audit partition, its target naming the workspace.
_DELETE_AUDIT: Final = {('AUDIT#delete', ''): "the deletes' audit row: kept deployment-wide, its target names A"}
#: A person's erasure: its delete record and its tombstone (shared/participants_erasure.py), deployment-wide.
_ERASURE_AUDIT: Final = {**_DELETE_AUDIT, ('AUDIT#tombstone#participant', ''): "the erasure's tombstone, naming A"}
_ADMINS: Final = 'the deployment as before: its own rows, its administrators only (participants_access.py)'


def _ids(*names: str) -> dict[str, dict[str, str]]:
    return {side: {name: ids[name] for name in names} for side, ids in IDS.items()}


def _case(*names: str, admins: bool = True, **options: Any) -> RouteCase:
    """A route on the place's own ids, the deployment's administrators' without the header unless ``admins`` is
    False (a write any signed-in user makes there, as before)."""
    return RouteCase(ids=_ids(*names), without_a_workspace=_ADMINS if admins else _AS_BEFORE,
                     deployment_admins_without_a_workspace=admins, **options)


_ROUTES: Final = 'participants_routes.py'
_ASKS: Final = 'participants_ask_routes.py'
_NEW: Final = "the header is its only id: check 1 (each place's participants are its own)"

#: (file, "METHOD /path") -> its case: every participants route but the public unsubscribe (routed by its token).
PARTICIPANTS_CASES: Final[dict[tuple[str, str], RouteCase]] = {
    (_ROUTES, 'GET /participants/settings'): RouteCase(no_ids=_NEW, without_a_workspace=_AS_BEFORE),
    (_ROUTES, 'PUT /participants/settings'): RouteCase(
        no_ids=_NEW, body={'daily_send_cap': 25}, without_a_workspace=_ADMINS,
        deployment_admins_without_a_workspace=True),
    (_ROUTES, 'GET /participants/lists'): RouteCase(
        no_ids=_NEW, without_a_workspace=_ADMINS, deployment_admins_without_a_workspace=True),
    (_ROUTES, 'POST /participants/lists'): RouteCase(
        no_ids=_NEW, body={'name': 'Beta testers', 'kind': 'paid'},
        literals={'Beta testers': 'a name the admin typed', 'paid': 'a list kind of the app'}, ok_status=201,
        without_a_workspace=_AS_BEFORE),
    (_ROUTES, 'GET /participants/lists/<list_id>'): _case('list_id'),
    (_ROUTES, 'PUT /participants/lists/<list_id>'): _case(
        'list_id', admins=False, body={'name': 'Renamed'}, literals={'Renamed': 'a name the admin typed'}),
    (_ROUTES, 'DELETE /participants/lists/<list_id>'): _case('list_id', outside_a=_DELETE_AUDIT),
    (_ROUTES, 'POST /participants/lists/<list_id>/members'): _case(
        'list_id', admins=False, body={'people': [{'email': 'quinn@example.com'}]},
        literals={'quinn@example.com': 'an address the admin typed'}),
    (_ROUTES, 'DELETE /participants/lists/<list_id>/members/<person_id>'): _case(
        'list_id', 'person_id', outside_a=_DELETE_AUDIT),
    (_ROUTES, 'GET /participants/people'): RouteCase(
        no_ids=_NEW, without_a_workspace=_ADMINS, deployment_admins_without_a_workspace=True),
    (_ROUTES, 'POST /participants/people'): RouteCase(
        no_ids=_NEW, body={'email': 'quinn@example.com'},
        literals={'quinn@example.com': 'an address the admin typed'}, ok_status=201, without_a_workspace=_AS_BEFORE),
    (_ROUTES, 'GET /participants/people/<person_id>'): _case('person_id'),
    (_ROUTES, 'PUT /participants/people/<person_id>'): _case(
        'person_id', body={'name': 'Renamed'}, literals={'Renamed': 'a name the admin typed'}),
    (_ROUTES, 'DELETE /participants/people/<person_id>'): _case(
        'person_id', body={'legal_basis': 'Article 17 request'},
        literals={'Article 17 request': 'a legal basis the admin typed'}, outside_a=_ERASURE_AUDIT),
    (_ASKS, 'GET /participants/projects/<project_id>'): _case('project_id'),
    (_ASKS, 'POST /participants/projects/<project_id>'): _case(
        'project_id', 'list_id', admins=False, body={'list_ids': ['{list_id}']}),
    (_ASKS, 'DELETE /participants/projects/<project_id>/lists/<list_id>'): _case(
        'project_id', 'list_id', admins=False),
    (_ASKS, 'DELETE /participants/projects/<project_id>/people/<person_id>'): _case(
        'project_id', 'person_id', admins=False),
    (_ASKS, 'GET /participants/asks'): RouteCase(
        no_ids=_NEW, without_a_workspace=_ADMINS, deployment_admins_without_a_workspace=True),
    (_ASKS, 'POST /participants/asks'): _case(
        'person_id', ok_status=202, payload_names_a='invoke',
        body={'subject': 'Hi', 'message': 'Tell us.', 'link': {'kind': 'url', 'url': 'https://example.com/s'},
              'person_ids': ['{person_id}']},
        literals={'Hi': 'a subject the admin typed', 'Tell us.': 'a message the admin typed', 'url': 'a link kind',
                  'https://example.com/s': 'a link the admin typed'}),
    (_ASKS, 'GET /participants/asks/<ask_id>'): RouteCase(
        ids={side: {'ask_id': ids['done_ask']} for side, ids in IDS.items()}, without_a_workspace=_ADMINS,
        deployment_admins_without_a_workspace=True),
    (_ASKS, 'POST /participants/asks/<ask_id>/cancel'): RouteCase(
        ids={side: {'ask_id': ids['open_ask']} for side, ids in IDS.items()}, body={},
        without_a_workspace=_AS_BEFORE),
    (_ASKS, 'DELETE /participants/asks/<ask_id>'): RouteCase(
        ids={side: {'ask_id': ids['done_ask']} for side, ids in IDS.items()}, without_a_workspace=_AS_BEFORE,
        outside_a=_DELETE_AUDIT),
}

#: The world of each file (cross_workspace_worlds.py ``WORLDS``).
PARTICIPANTS_WORLDS: Final = {_ROUTES: participants_world, _ASKS: participants_world}

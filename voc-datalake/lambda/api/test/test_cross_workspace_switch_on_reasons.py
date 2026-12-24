"""The switch-on tables' routes that have no two-workspace case (cross_workspace_switch_on_tables.py), each checked with
the projects seam on (the owner's workspace-bounds proof, S3; the switched routes' cases:
test_cross_workspace_switch_on.py):

* ``NOT_YET_SWITCHED``: refused by name in a workspace, after resolving it. Naming B answers the one 404, byte for
  byte a made-up workspace's, and changes nothing; inside A the refusal is exactly its status and code
  ``not_per_workspace_yet`` (Promote's: 400 ``shared_in_every_workspace``), never an answer on the deployment's
  rows, and changes nothing.
* ``BY_DESIGN_SWITCHED`` (deployment-wide on purpose, or routed by a row) and ``NOT_BUILT`` (still the deployment's):
  a request of A's member naming B, and one inside A, answer nothing of B's (its word, its id, its fixed values) and
  change no row of B's.

Each route is sent with A's ids where its world holds them (A's vote, project, design reference, thread, form, and
review link) and a made-up id otherwise (``_PARAMS``), the body ``{}`` (a write's own validation may refuse it: the
check is what the answer holds and what changes, not that the route answers as its table says). The routes that must
reach A's rows for that to mean something are pinned to their answer (``_REACHES``): the public form's config and
page, and the reviewer routes, sent as a reviewer signed in through the board's pool (``_reviewer``) with a body that
passes, the reply on a thread that reviewer opened on A's link.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Generator
from contextlib import ExitStack, contextmanager
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from cross_workspace_switch_on_s3_worlds import (
    REFERENCE,
    VOTE,
    ballots_seam_world,
    engineering_seam_world,
    settings_seam_world,
)
from cross_workspace_switch_on_tables import BY_DESIGN_SWITCHED, NOT_BUILT, NOT_YET_SWITCHED
from cross_workspace_switch_on_worlds import BOARD_POOL, PLACES, projects_world
from cross_workspace_worlds import (
    A_MARK,
    ADA,
    ADA_MEMBER_ONLY,
    B_MARK,
    FORM_A,
    WS_A,
    WS_B,
    World,
    agents_world,
    engagement_world,
    feedback_forms_world,
    table_snapshot,
    users_world,
)
from moto_helpers import pk_sk_table, rest_event
from test_cross_workspace_routes import NOT_FOUND, WS_UNKNOWN, _holds_b

from shared.project_request_scope import NOT_PER_WORKSPACE_YET_CODE, SHARED_IN_EVERY_WORKSPACE_CODE

_CALLERS = pytest.mark.parametrize('caller', [ADA, ADA_MEMBER_ONLY], ids=['deployment-admin', 'member'])


@contextmanager
def _seam_on(factory: Callable[[Any], Any], lambda_context: Any) -> Generator[World]:
    """A world of the seam-off suite (cross_workspace_worlds.py) with the projects seam on."""
    from shared import project_request_scope

    with patch.object(project_request_scope, 'RESOLVE', True), factory(lambda_context) as world:
        yield world


def _on(factory: Callable[[Any], Any]) -> Callable[[Any], Any]:
    return lambda lambda_context: _seam_on(factory, lambda_context)


@contextmanager
def _settings_not_built(lambda_context: Any) -> Generator[World]:
    """The settings world, with what its not-built routes reach besides: the retention worker's name, the morning
    brief's queue (moto), the settings jobs' table, and the image model's quota and availability (read-only doubles:
    the deployment's account, no place's)."""
    with settings_seam_world(lambda_context) as world, ExitStack() as stack:
        import settings_handler
        from shared import image_model_quota, image_model_status

        queue = boto3.client('sqs', region_name='us-east-1').create_queue(QueueName='voc-briefing')['QueueUrl']
        pk_sk_table('jobs')
        stack.enter_context(patch.dict('os.environ', {'BRIEFING_QUEUE_URL': queue, 'JOBS_TABLE': 'jobs'}))
        stack.enter_context(patch.object(settings_handler, 'RETENTION_FUNCTION', 'voc-retention'))
        quotas = MagicMock(name='service-quotas')
        quotas.get_paginator.return_value.paginate.return_value = [{'Quotas': []}]
        stack.enter_context(patch.object(image_model_quota, '_quotas_client', lambda _region: quotas))
        bedrock = MagicMock(name='bedrock')
        bedrock.get_foundation_model_availability.return_value = {}
        stack.enter_context(patch.object(image_model_status, '_client', lambda _service, _region: bedrock))
        yield world


@contextmanager
def _participants(lambda_context: Any) -> Generator[World]:
    """The engagement world with the seam on, the projects table its project gate reads (A's project, its owner A's
    admin) and the aggregates table the brand is read from (shared/tables.py's cache the world's own)."""
    from cross_workspace_switch_on_worlds import _meta

    from shared import tables

    with _seam_on(engagement_world, lambda_context) as world, ExitStack() as stack:
        stack.enter_context(patch.object(tables, '_cache', {}))
        projects = pk_sk_table('projects')
        pk_sk_table('aggregates')
        stack.enter_context(patch.dict('os.environ', {'PROJECTS_TABLE': 'projects', 'AGGREGATES_TABLE': 'aggregates'}))
        projects.put_item(Item=_meta(PLACES['A'], PLACES['A'].project, 'alderbrook launch', {}))
        yield world


#: The world each reason table's routes run in, by (table, file): the switch-on worlds where one serves the file,
#: else the seam-off suite's with the seam on.
_WORLDS: dict[tuple[str, str], Callable[[Any], Any]] = {
    **{('NOT_YET_SWITCHED', file): engineering_seam_world for file, _ in NOT_YET_SWITCHED
       if file.startswith('agents_')},
    ('NOT_YET_SWITCHED', 'feature_requests_routes.py'): _on(engagement_world),
    ('BY_DESIGN_SWITCHED', 'ballots_handler.py'): ballots_seam_world,
    ('BY_DESIGN_SWITCHED', 'document_review_routes.py'): projects_world,
    ('BY_DESIGN_SWITCHED', 'feedback_form_handler.py'): _on(feedback_forms_world),
    ('BY_DESIGN_SWITCHED', 'users_handler.py'): _on(users_world),
    ('NOT_BUILT', 'agents_handler.py'): _on(agents_world),
    ('NOT_BUILT', 'participants_ask_routes.py'): _participants,
    ('NOT_BUILT', 'participants_routes.py'): _participants,
    ('NOT_BUILT', 'settings_handler.py'): _settings_not_built,
}
#: The id a reason route's path carries: A's where the route's world holds one, a made-up one of the right shape
#: otherwise (each named; a route of another param fails ``test_every_reason_route_has_a_world_and_its_ids``).
_PARAMS = {'session_id': VOTE['A'], 'project_id': PLACES['A'].project, 'ref_id': REFERENCE['A'],
           'share_id': 'shr_' + 'a1' * 16, 'comment_id': PLACES['A'].thread, 'form_id': FORM_A,
           'username': 'ada', 'plan_id': 'plan_a1', 'step_id': 'step_1', 'agent_id': 'agent_a1', 'app_id': '101',
           'ask_id': 'ask_a1', 'brief_id': 'brief_a1', 'card': 'bug_fixer', 'connection_id': 'conn_a1',
           'job_id': 'job_a1', 'kind': 'agent', 'level': 'run', 'list_id': 'list_a1', 'name': 'skill_a1',
           'package': 'core', 'person_id': 'person_a1', 'ref': 'main', 'request_id': 'req_a1', 'role': 'bug_fixer',
           'run_id': 'run_a1', 'subject': 'summary', 'template_id': 'tpl_a1', 'version': '1',
           'workflow_id': 'wf_a1'}
#: A not-yet-switched route's refusal inside A, by file (status, code), where it is not the 409
#: ``not_per_workspace_yet``: Promote, which writes the people every workspace shares.
_REFUSED = {'feature_requests_routes.py': (400, SHARED_IN_EVERY_WORKSPACE_CODE)}
_TABLES = {'NOT_YET_SWITCHED': NOT_YET_SWITCHED, 'BY_DESIGN_SWITCHED': BY_DESIGN_SWITCHED, 'NOT_BUILT': NOT_BUILT}


def _routes(table: str) -> list[tuple[str, str]]:
    return sorted(_TABLES[table])


def _a_share() -> str:
    """A's review link, minted by the projects world (cross_workspace_switch_on_worlds.py ``_seed_shares``): the one
    share routing row (``DOCSHARE#<id>``) stamped with A."""
    rows = [row for rows in table_snapshot().values() for row in rows if 'DOCSHARE#shr_' in row and WS_A in row]
    found = {match for row in rows for match in re.findall(r'DOCSHARE#(shr_[0-9a-f]{32})', row)}
    assert len(found) == 1, rows
    return found.pop()


def _path(route: str, params: dict[str, str]) -> str:
    return re.sub(r'<([a-z_]+)>', lambda found: params[found.group(1)], route.split(maxsplit=1)[1])


#: The one route whose answer is a page (HTML), not JSON: sent to its handler as the world would, read as text.
_PAGE = 'GET /feedback-forms/<form_id>/iframe'
_REPLY = 'POST /review/<share_id>/comments/<comment_id>/replies'
#: The reviewer routes' bodies (one that passes: the check is meant to reach A's link, not its validation).
_BODIES = {'POST /review/<share_id>/comments': {'text': 'A note'}, _REPLY: {'text': 'Thanks'}}
#: The answers that show a route reached A's rows (a refusal would pass the leak check without reading anything).
_REACHES = {'GET /feedback-forms/<form_id>/config': 200, _PAGE: 200, 'GET /review/<share_id>': 200,
            'POST /review/<share_id>/comments': 200, _REPLY: 200}


def _reviewer(caller: dict) -> dict:
    """``caller`` signed in through the board's pool (the reviewer routes' only sign-in), a verified email: A's link
    admits anyone signed in (its default audience)."""
    username = caller['cognito:username']
    return {**caller, 'iss': f'https://cognito-idp.us-east-1.amazonaws.com/{BOARD_POOL}',
            'email': f'{username}@example.com', 'email_verified': 'true', 'name': username}


def _reviewer_thread(world: World, caller: dict) -> str:
    """A thread ``caller`` opens on A's link as its reviewer (a reply is to one's own thread only)."""
    status, body = world.call('POST', f'/review/{_a_share()}/comments', ws=None, body={'text': 'First'},
                              caller=_reviewer(caller))
    assert status == 200, body
    return body['thread']['comment_id']


def _send(world: World, route: str, *, ws: str | None, caller: dict, context: Any = None,
          thread: str | None = None) -> tuple[int, Any]:
    method = route.split(maxsplit=1)[0]
    params = {**_PARAMS, 'share_id': _a_share()} if '<share_id>' in route else _PARAMS
    if thread is not None:
        params = {**params, 'comment_id': thread}
    if route == _PAGE:
        import feedback_form_handler

        event = rest_event(method, _path(route, params), claims=caller)
        if ws is not None:
            event['headers']['X-Workspace-Id'] = ws
        response = feedback_form_handler.lambda_handler(event, context)
        return response['statusCode'], response['body']
    if route.split(maxsplit=1)[1].startswith('/review/'):
        caller = _reviewer(caller)
    body = _BODIES.get(route, {}) if method in ('POST', 'PUT') else None
    return world.call(method, _path(route, params), ws=ws, body=body, caller=caller)


def _rows_of_b() -> dict[str, list[str]]:
    """Every row and object of B's (its id or its word in it): what a request of A's member must leave as it was."""
    return {name: [row for row in rows if WS_B in row or B_MARK in row.casefold()]
            for name, rows in table_snapshot().items()}


def test_every_reason_route_has_a_world_and_its_ids():
    for table in _TABLES:
        assert sorted({file for file, _ in _TABLES[table]} - {file for t, file in _WORLDS if t == table}) == [], table
    params = {param for table in _TABLES.values() for _, route in table for param in re.findall(r'<([a-z_]+)>', route)}
    assert sorted(params - set(_PARAMS)) == []


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _routes('NOT_YET_SWITCHED'))
def test_with_the_seam_on_a_route_not_yet_switched_resolves_before_it_refuses(file, route, caller, lambda_context):
    """Naming B: the one 404, as for a made-up workspace, nothing changed. Inside A: the route's refusal, with its
    code, nothing changed (a route that refused without resolving would answer B's header with it too)."""
    with _WORLDS[('NOT_YET_SWITCHED', file)](lambda_context) as world:
        before = table_snapshot()
        refusals = [_send(world, route, ws=ws, caller=caller) for ws in (WS_B, WS_UNKNOWN)]
        assert refusals == [(404, {'success': False, 'error': NOT_FOUND})] * 2, f'{route}: {refusals}'
        status, body = _send(world, route, ws=WS_A, caller=caller)
        assert table_snapshot() == before, f'{route} changed a row'
    assert (status, body.get('code')) == _REFUSED.get(file, (409, NOT_PER_WORKSPACE_YET_CODE)), (
        f'{route} inside A: {status} {body}')
    assert not _holds_b(body, world.b_values), body


@_CALLERS
@pytest.mark.parametrize(('table', 'file', 'route'),
                         [('BY_DESIGN_SWITCHED', *key) for key in _routes('BY_DESIGN_SWITCHED')]
                         + [('NOT_BUILT', *key) for key in _routes('NOT_BUILT')])
def test_with_the_seam_on_a_deployment_route_answers_nothing_of_b(table, file, route, caller, lambda_context):
    """A's member naming B, then inside A: every answer is under 500, no answer holds B's word, id or fixed values,
    and no row of B's changed; a route pinned in ``_REACHES`` answers its status (it reached A's rows), each time."""
    with _WORLDS[(table, file)](lambda_context) as world:
        thread = _reviewer_thread(world, caller) if route == _REPLY else None
        before = _rows_of_b()
        for ws in (WS_B, WS_A):
            status, body = _send(world, route, ws=ws, caller=caller, context=lambda_context, thread=thread)
            assert status < 500, f'{route} with {ws}: {status} {body}'
            assert status == _REACHES.get(route, status), f'{route} with {ws} did not reach A: {status} {body}'
            if route == 'GET /review/<share_id>':
                assert f'{A_MARK} launch' in json.dumps(body), f"{route} answered none of A's document: {body}"
            assert not _holds_b(body, world.b_values), f'{route} with {ws} answered B data: {json.dumps(body)[:400]}'
        assert _rows_of_b() == before, f"{route} changed a row of B's"

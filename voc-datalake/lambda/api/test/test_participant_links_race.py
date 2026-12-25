"""A link put while the project's delete runs is taken back by its own route (7.558.00, TENETS.md D5).

``POST /participants/projects/{id}`` and a feature request's promote check the project at their gate, then upsert
people before they link, which can take seconds. A delete whose fence lands in between reads the project's links
after its fence and may miss these. So each route reads the project again after its puts
(shared/participants_lists.py ``link_while_project_stands``, shared/engagement_identity.py ``project_stands``) and,
when the delete has begun, takes them back and answers the project's 404. Here the fence lands inside the route's
first link put, against the real routes and the real read of the project's ``META``.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from engagement_fixtures import ADMIN, BOARD, PUBLIC_PROJECT, call, engagement_world, ok

from shared import participants_lists
from shared.participants_lists import project_links
from shared.participants_settings import SETTINGS_KEY
from shared.project_writes import PROJECT_DELETION_ATTRIBUTE

PROJECT_NOT_FOUND = 404


@pytest.fixture
def world() -> Iterator[Any]:
    with engagement_world() as found:
        found.participants.put_item(Item={**SETTINGS_KEY, 'company_domains': ['acme.example']})
        yield found


def _fence_on_first_link(world: Any) -> Any:
    """``_put_link`` as it is, but each put also fences the project's delete (its deletion mark on ``META``; the first
    one starts it, the rest repeat it), as a delete starting after the route's gate does."""
    real = participants_lists._put_link

    def put_link(table: Any, project_id: str, *args: Any, **kwargs: Any) -> bool:
        world.projects.update_item(Key={'pk': f'PROJECT#{project_id}', 'sk': 'META'},
                                   UpdateExpression='SET #d = :d', ExpressionAttributeNames={'#d': PROJECT_DELETION_ATTRIBUTE},
                                   ExpressionAttributeValues={':d': '2026-12-10T23:00:00+00:00'})
        return real(table, project_id, *args, **kwargs)

    return patch.object(participants_lists, '_put_link', side_effect=put_link)


def test_a_link_route_racing_the_delete_answers_404_and_leaves_no_link(world, lambda_context):
    list_id = ok(lambda_context, 'POST', '/participants/lists', 201, body={'name': 'Panel', 'kind': 'paid'})['list']
    body = {'list_ids': [list_id['list_id']], 'people': [{'email': 'b@example.com'}]}

    with _fence_on_first_link(world):
        status, _answer = call(lambda_context, 'POST', f'/participants/projects/{PUBLIC_PROJECT}', claims=ADMIN, body=body)

    assert status == PROJECT_NOT_FOUND
    assert project_links(world.participants, PUBLIC_PROJECT, workspace=None) == ([], [])
    listed = world.participants.get_item(Key={'pk': f"LIST#{list_id['list_id']}", 'sk': 'META'})['Item']
    assert PUBLIC_PROJECT not in set(listed.get('project_ids') or ())
    people = [row for row in world.participants.scan(ConsistentRead=True)['Items']
              if str(row['pk']).startswith('PERSON#') and row['sk'] == 'META']
    assert people
    assert all(PUBLIC_PROJECT not in set(row.get('project_ids') or ()) for row in people)


def test_a_link_route_with_no_delete_links_as_before(world, lambda_context):
    list_id = ok(lambda_context, 'POST', '/participants/lists', 201, body={'name': 'Panel', 'kind': 'paid'})['list']

    ok(lambda_context, 'POST', f'/participants/projects/{PUBLIC_PROJECT}', body={'list_ids': [list_id['list_id']]})

    assert project_links(world.participants, PUBLIC_PROJECT, workspace=None) == ([list_id['list_id']], [])


def test_a_promote_racing_the_delete_answers_404_and_leaves_no_link(world, lambda_context):
    request_id = ok(lambda_context, 'POST', '/feature-requests', 201, claims=BOARD, body={
        'title': 'SSO with SAML', 'description': 'Needed for the enterprise tier', 'customer': 'Acme',
        'deal': 'Acme renewal', 'impact': 'at_risk', 'amount_usd': 120_000, 'name': 'Sam Seller',
        'contact_email': 'cio@acme.example'})['request']['request_id']

    with _fence_on_first_link(world):
        status, _answer = call(lambda_context, 'POST', f'/feature-requests/{request_id}/promote',
                               body={'project_id': PUBLIC_PROJECT})

    assert status == PROJECT_NOT_FOUND
    assert project_links(world.participants, PUBLIC_PROJECT, workspace=None) == ([], [])
    lists = [row for row in world.participants.scan(ConsistentRead=True)['Items']
             if str(row['pk']).startswith('LIST#') and row['sk'] == 'META']
    # The requesters' list stays (its members are people, as after any promote), linked to no project.
    assert lists
    assert all(PUBLIC_PROJECT not in set(row.get('project_ids') or ()) for row in lists)


def test_a_link_whose_list_update_fails_after_its_put_is_taken_back(world, lambda_context):
    # The put lands, then the list's project_ids update raises: the route fails, and the link it created is gone
    # (link_while_project_stands' take-back knows a put only once it returns; the update is part of that put).
    list_id = ok(lambda_context, 'POST', '/participants/lists', 201, body={'name': 'Panel', 'kind': 'paid'})['list']

    with patch.object(participants_lists, '_track', side_effect=RuntimeError('the update failed')), \
            pytest.raises(RuntimeError, match='the update failed'):
        participants_lists.link_while_project_stands(world.participants, PUBLIC_PROJECT, [('list', list_id['list_id'])],
                                           'admin@acme.example', stands=lambda: True, workspace=None)

    assert project_links(world.participants, PUBLIC_PROJECT, workspace=None) == ([], [])


def test_a_link_route_whose_project_is_fenced_before_its_intake_answers_404_and_creates_no_person(world, lambda_context):
    """The route reads the project again before its intake (option (A) of 2026-12-11): a delete whose fence lands after
    the gate but before the intake is answered 404 with no person created. The window left is the intake's own
    seconds, which the take-back after the puts covers for the links (the people then kept, as after any promote)."""
    from shared import participants_ask_routes

    real = participants_ask_routes.own_lists

    def own_lists(*args: Any, **kwargs: Any) -> Any:
        world.projects.update_item(Key={'pk': f'PROJECT#{PUBLIC_PROJECT}', 'sk': 'META'}, UpdateExpression='SET #d = :d',
                                   ExpressionAttributeNames={'#d': PROJECT_DELETION_ATTRIBUTE},
                                   ExpressionAttributeValues={':d': '2026-12-11T13:00:00+00:00'})
        return real(*args, **kwargs)

    with patch.object(participants_ask_routes, 'own_lists', side_effect=own_lists):
        status, _answer = call(lambda_context, 'POST', f'/participants/projects/{PUBLIC_PROJECT}', claims=ADMIN,
                               body={'people': [{'email': 'new@example.com'}]})

    assert status == PROJECT_NOT_FOUND
    people = [row for row in world.participants.scan(ConsistentRead=True)['Items']
              if str(row['pk']).startswith('PERSON#') and row['sk'] == 'META']
    assert people == []
    assert project_links(world.participants, PUBLIC_PROJECT, workspace=None) == ([], [])

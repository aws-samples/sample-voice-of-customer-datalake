"""M3's freeze on the feedback forms (M3-2, 7.551.00; docs/multi-workspace.md, "The public intake during the freeze").

A public submission or beacon to a deployment form (no lookup row) answers the retryable 503 ``deployment_moving``
with ``Retry-After`` and writes and queues nothing; a workspace's form (its lookup row) goes on, whatever header is
sent; the config read goes on. A signed-in write naming no workspace is refused by the resolver's middleware, one in
a workspace goes on. Built on test_feedback_form_workspace.py's world.
"""
from __future__ import annotations

import json
from typing import Any

import pytest
import test_feedback_form_workspace as forms
from moto_helpers import rest_event
from test_feedback_form_workspace import EDITOR, FORM_A, LEGACY, WS_A, WS_B

import feedback_form_handler as h
from shared.test import freeze_fixtures
from shared.test.freeze_fixtures import MOVING

world = forms.world
_no_profiles = forms._no_profiles
freeze = freeze_fixtures.freeze
frozen = freeze_fixtures.frozen

OPENED = {'event': {'kind': 'opened', 'session': 'sess-0001'}}


def _raw(lambda_context: Any, method: str, path: str, *, form_id: str, body: Any, ws: str | None = None) -> dict:
    event = rest_event(method, path, claims={}, body=body, path_params={'form_id': form_id})
    if ws is not None:
        event['headers']['X-Workspace-Id'] = ws
    return h.lambda_handler(event, lambda_context)


def _everything(world: dict) -> list[list[dict]]:
    return [sorted(world[name].scan()['Items'], key=lambda row: (row['pk'], row['sk']))
            for name in ('aggregates', 'feedback', 'workspaces')]


@pytest.mark.usefixtures('frozen')
@pytest.mark.parametrize(('suffix', 'body'), [('submit', {'text': 'Checkout is slow'}), ('events', OPENED)])
@pytest.mark.parametrize('ws', [None, WS_A], ids=['no-header', 'a-header'])
def test_under_the_freeze_a_deployment_forms_public_write_is_refused_and_writes_nothing(world, lambda_context, suffix,
                                                                                         body, ws):
    before = _everything(world)
    response = _raw(lambda_context, 'POST', f'/feedback-forms/{LEGACY}/{suffix}', form_id=LEGACY, body=body, ws=ws)
    assert (response['statusCode'], json.loads(response['body'])) == (503, MOVING)
    assert response['multiValueHeaders']['Retry-After'] == ['60']
    assert _everything(world) == before
    world['sqs'].send_message.assert_not_called()


@pytest.mark.parametrize('mark', [None, WS_B], ids=['no-mark', 'another-marked'])
def test_under_the_freeze_a_workspaces_form_takes_its_submission(world, lambda_context, freeze, mark):
    """Unless the cut-over's mark names its workspace (below): no mark yet, or another workspace's."""
    freeze(True, mark=mark)
    status, answer = forms._call(lambda_context, 'POST', f'/feedback-forms/{FORM_A}/submit', ws=WS_B,
                                 body={'text': 'Checkout is slow'}, form_id=FORM_A)
    assert status == 200, answer
    assert forms._queued(world)['workspace_id'] == WS_A


@pytest.mark.usefixtures('frozen')
def test_under_the_freeze_a_workspaces_forms_beacon_is_counted(world, lambda_context):
    before = _everything(world)
    response = _raw(lambda_context, 'POST', f'/feedback-forms/{FORM_A}/events', form_id=FORM_A, body=OPENED)
    assert response['statusCode'] == 200, response['body']
    written = [row for row in _everything(world)[0] if row not in before[0]]
    assert written, 'the beacon wrote no count'
    assert all(row['pk'].startswith(f'WS#{WS_A}#') for row in written)


@pytest.mark.usefixtures('world', 'frozen')
def test_under_the_freeze_the_config_read_goes_on(lambda_context):
    assert forms._call(lambda_context, 'GET', f'/feedback-forms/{LEGACY}/config', form_id=LEGACY)[0] == 200


@pytest.mark.usefixtures('world', 'frozen')
def test_under_the_freeze_a_signed_in_write_naming_no_workspace_is_refused_and_one_in_a_workspace_goes_on(
        lambda_context):
    assert forms._call(lambda_context, 'POST', '/feedback-forms', claims=EDITOR, body={'name': 'N'}) == (503, MOVING)
    status, answer = forms._call(lambda_context, 'POST', '/feedback-forms', claims=EDITOR, ws=WS_A, body={'name': 'N'})
    assert status == 200, answer


@pytest.mark.parametrize(('suffix', 'body'), [('submit', {'text': 'Checkout is slow'}), ('events', OPENED)])
def test_under_the_mark_a_form_routed_to_the_marked_workspace_is_refused_and_writes_nothing(world, lambda_context,
                                                                                           freeze, suffix, body):
    """The cut-over's mark names the form's workspace (docs/multi-workspace.md, "The cut-over mark", step 4): its
    public write answers the 503, whatever header is sent, and nothing is written or queued."""
    freeze(True, mark=WS_A)
    before = _everything(world)
    response = _raw(lambda_context, 'POST', f'/feedback-forms/{FORM_A}/{suffix}', form_id=FORM_A, body=body, ws=WS_B)
    assert (response['statusCode'], json.loads(response['body'])) == (503, MOVING)
    assert _everything(world) == before
    world['sqs'].send_message.assert_not_called()


@pytest.mark.usefixtures('world')
def test_without_the_freeze_a_deployment_form_takes_its_submission(frozen, lambda_context):
    frozen(False)
    status, answer = forms._call(lambda_context, 'POST', f'/feedback-forms/{LEGACY}/submit',
                                 body={'text': 'Checkout is slow'}, form_id=LEGACY)
    assert status == 200, answer

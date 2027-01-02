"""Feedback forms in a paused trial workspace (7.71.00; shared/trial_state.py, docs/multi-workspace.md "Trial
workspaces"): no form is put live there (a create or a save with ``enabled: true`` is a 409 ``trial_paused``) until a
platform admin extends or converts the trial; every other save works, and another workspace is not affected."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from test_feedback_form_workspace import (
    EDITOR,
    FORM_A,
    FORM_B,
    MEMBER_B,
    WS_A,
    WS_B,
    _call,
    _form,
    _present,
    _stored,
    wired_forms,
)

from shared.test.source_profile_fixtures import no_source_profiles

_no_profiles = pytest.fixture(autouse=True)(no_source_profiles)

PAUSED_TRIAL = {'rev': 2, 'days': 30, 'expires_at': '2026-11-01T09:00:00+00:00', 'paused_at': '2026-11-01T09:00:05+00:00',
                'paused': {'plugins': [], 'forms': [FORM_A]}}


@pytest.fixture
def world() -> Iterator[dict[str, Any]]:
    with wired_forms() as wired:
        aggregates, workspaces = wired['aggregates'], wired['workspaces']
        workspaces.put_item(Item={'pk': f'WS#{WS_A}', 'sk': 'META', 'status': 'active', 'name': 'Trial', 'slug': 'trial',
                                  'trial': PAUSED_TRIAL})
        workspaces.put_item(Item={'pk': f'WS#{WS_B}', 'sk': 'META', 'status': 'active', 'name': 'B', 'slug': 'b'})
        workspaces.put_item(Item={'pk': f'WS#{WS_A}', 'sk': f"MEMBER#{EDITOR['sub']}", 'role': 'editor'})
        workspaces.put_item(Item={'pk': f'WS#{WS_B}', 'sk': f"MEMBER#{MEMBER_B['sub']}", 'role': 'admin'})
        for ws, form_id in ((WS_A, FORM_A), (WS_B, FORM_B)):
            aggregates.put_item(Item={**_form(f'WS#{ws}#FEEDBACK_FORM', form_id, 'Workshop'), 'enabled': False})
            workspaces.put_item(Item={'pk': f'FORM#{form_id}', 'sk': 'META', 'workspace_id': ws, 'created_at': 'x'})
        yield wired


def test_a_form_is_not_put_live_in_a_paused_trial(world, lambda_context):
    status, body = _call(lambda_context, 'PUT', f'/feedback-forms/{FORM_A}', claims=EDITOR, ws=WS_A,
                         body={'enabled': True}, form_id=FORM_A)
    assert (status, body['code']) == (409, 'trial_paused')
    assert _present(_stored(world, f'WS#{WS_A}#FEEDBACK_FORM', FORM_A))['enabled'] is False
    status, body = _call(lambda_context, 'POST', '/feedback-forms', claims=EDITOR, ws=WS_A,
                         body={'name': 'New', 'enabled': True})
    assert (status, body['code']) == (409, 'trial_paused')


def test_every_other_save_still_works_there(world, lambda_context):
    status, _ = _call(lambda_context, 'PUT', f'/feedback-forms/{FORM_A}', claims=EDITOR, ws=WS_A,
                      body={'name': 'Renamed while paused'}, form_id=FORM_A)
    assert status == 200
    assert _present(_stored(world, f'WS#{WS_A}#FEEDBACK_FORM', FORM_A))['name'] == 'Renamed while paused'
    status, _ = _call(lambda_context, 'POST', '/feedback-forms', claims=EDITOR, ws=WS_A, body={'name': 'Draft'})
    assert status == 200


def test_another_workspace_is_not_affected(world, lambda_context):
    status, _ = _call(lambda_context, 'PUT', f'/feedback-forms/{FORM_B}', claims=MEMBER_B, ws=WS_B,
                      body={'enabled': True}, form_id=FORM_B)
    assert status == 200
    assert _present(_stored(world, f'WS#{WS_B}#FEEDBACK_FORM', FORM_B))['enabled'] is True


def test_a_form_put_live_in_a_workspace_answers_its_row_read_strongly_consistent(world, lambda_context):
    """8.00.00 review (engagement-forms-01): the answer was an eventually consistent read after the transaction, so
    the builder could get the old write_count back and its own next save failed 409 "changed by someone else"."""
    table = world['aggregates']
    reads: list[dict[str, Any]] = []
    real = table.get_item

    def recorded(**kwargs: Any) -> Any:
        reads.append(kwargs)
        return real(**kwargs)

    with patch.object(table, 'get_item', side_effect=recorded):
        status, body = _call(lambda_context, 'PUT', f'/feedback-forms/{FORM_B}', claims=MEMBER_B, ws=WS_B,
                             body={'enabled': True}, form_id=FORM_B)
    assert status == 200, body
    form_reads = [read for read in reads if read['Key'] == {'pk': f'WS#{WS_B}#FEEDBACK_FORM', 'sk': f'FORM#{FORM_B}'}]
    assert form_reads[-1].get('ConsistentRead') is True


def test_a_pause_that_commits_between_the_saves_reads_and_its_write_still_wins(world, lambda_context, monkeypatch):
    """Review round 1 (S5): the refusal is a condition of the save's own write, never a read before it."""
    import feedback_form_handler as h

    planned = h._plan_update

    def paused_meanwhile(*args, **kwargs):
        plan = planned(*args, **kwargs)
        world['workspaces'].update_item(Key={'pk': f'WS#{WS_B}', 'sk': 'META'}, UpdateExpression='SET #trial = :t',
                                        ExpressionAttributeNames={'#trial': 'trial'},
                                        ExpressionAttributeValues={':t': PAUSED_TRIAL})
        return plan

    monkeypatch.setattr(h, '_plan_update', paused_meanwhile)
    status, body = _call(lambda_context, 'PUT', f'/feedback-forms/{FORM_B}', claims=MEMBER_B, ws=WS_B,
                         body={'enabled': True}, form_id=FORM_B)
    assert (status, body['code']) == (409, 'trial_paused')
    assert _present(_stored(world, f'WS#{WS_B}#FEEDBACK_FORM', FORM_B))['enabled'] is False

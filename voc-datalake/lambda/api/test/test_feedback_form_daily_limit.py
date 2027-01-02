"""A form's daily response cap, raised by an admin (8.00.00, G25's follow-up; lambda/shared/form_submission_cap.py,
``POST /feedback-forms/{id}/daily-limit``; docs/feedback-forms.md "Each form's own daily cap"), against moto.

- every form starts at the default, 10,000 a day, which its signed-in read shows (never the public config);
- an admin (the deployment's outside a workspace, the workspace's inside one, acting as themselves) raises it up to
  100,000, or puts it back to the default with null; who and when are stored on the form, its save count unchanged;
- a creator who is not an admin, an editor, a viewer and a delegated caller are refused; out-of-range values are 400;
- the submit counts against the form's own limit: a raised form takes more than 10,000 responses a day.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from test_feedback_form_v2 import V2_FORM, _call, _create, _submit
from test_feedback_form_v2 import world as v2_world
from workspace_fixtures import ADMIN, EDITOR, USER, VIEWER, WS, WS_ADMIN

from shared import form_submission_cap as cap
from shared.project_access import ACTING_SUBJECT_CLAIM
from shared.test.source_profile_fixtures import no_source_profiles

_no_profiles = pytest.fixture(autouse=True)(no_source_profiles)
world = v2_world

#: An MCP credential acting for the deployment's admin: never an admin acting as themselves.
FOR_ADMIN = {'sub': 'mcp:tok_admin', 'cognito:groups': 'admins', ACTING_SUBJECT_CLAIM: ADMIN['sub']}
DEFAULT_VIEW = {'limit': 10_000, 'default': 10_000, 'highest': 100_000, 'raised': False}
ANSWER = {'answers': {'q_reason': {'code': 'slow'}}}


def _set(lambda_context: Any, form_id: str, limit: Any, **kwargs: Any) -> tuple[int, Any]:
    return _call(lambda_context, 'POST', f'/feedback-forms/{form_id}/daily-limit', body={'daily_limit': limit},
                 **kwargs)


def _stored(world: dict, form_id: str, partition: str = 'FEEDBACK_FORM') -> dict:
    return world['aggregates'].get_item(Key={'pk': partition, 'sk': f'FORM#{form_id}'})['Item']


def _todays_count(world: dict, form_id: str, count: int) -> None:
    """Today's count of ``form_id``'s responses set to ``count`` (the submit's own row)."""
    world['aggregates'].put_item(Item={**cap.submission_count_key(form_id, datetime.now(UTC)), 'count': count})


@pytest.mark.usefixtures('world')
class TestOutsideAWorkspace:
    def test_a_new_form_shows_the_default_and_the_public_config_never_does(self, lambda_context):
        form = _create(lambda_context)
        assert form['daily_limit'] == DEFAULT_VIEW
        status, config = _call(lambda_context, 'GET', f"/feedback-forms/{form['form_id']}/config", claims={})
        assert status == 200
        assert 'daily_limit' not in str(config)
        assert 'daily_response_limit' not in str(config)

    def test_an_admin_raises_it_and_the_form_keeps_who_and_when_its_save_count_unchanged(self, world, lambda_context):
        form = _create(lambda_context)
        status, answer = _set(lambda_context, form['form_id'], 25_000)
        assert status == 200, answer
        view = answer['daily_limit']
        assert ({k: view[k] for k in DEFAULT_VIEW}, view['set_by']) == \
            ({**DEFAULT_VIEW, 'limit': 25_000, 'raised': True}, ADMIN['sub'])
        stored = _stored(world, form['form_id'])
        assert (stored[cap.LIMIT_ATTRIBUTE], stored[cap.SET_BY_ATTRIBUTE], stored[cap.SET_AT_ATTRIBUTE]) == \
            (25_000, ADMIN['sub'], view['set_at'])
        assert stored['write_count'] == form['write_count']
        read = _call(lambda_context, 'GET', f"/feedback-forms/{form['form_id']}")[1]['form']
        assert read['daily_limit'] == view

    def test_null_puts_it_back_to_the_default_and_removes_the_stored_limit(self, world, lambda_context):
        form_id = _create(lambda_context)['form_id']
        assert _set(lambda_context, form_id, 50_000)[0] == 200
        status, answer = _set(lambda_context, form_id, None)
        assert (status, answer['daily_limit']) == (200, DEFAULT_VIEW)
        assert not {cap.LIMIT_ATTRIBUTE, cap.SET_BY_ATTRIBUTE, cap.SET_AT_ATTRIBUTE} & set(_stored(world, form_id))

    @pytest.mark.parametrize('limit', [9_999, 100_001, 0, -1, '20000', True, 20_000.5, [20_000]])
    def test_a_value_out_of_range_or_not_a_whole_number_is_a_400_naming_the_range(self, world, lambda_context, limit):
        form_id = _create(lambda_context)['form_id']
        status, answer = _set(lambda_context, form_id, limit)
        assert (status, answer['code']) == (400, cap.LIMIT_OUT_OF_RANGE)
        assert '10000 to 100000' in answer['error']
        assert cap.LIMIT_ATTRIBUTE not in _stored(world, form_id)

    def test_a_body_without_the_limit_is_a_400(self, lambda_context):
        form_id = _create(lambda_context)['form_id']
        status, answer = _call(lambda_context, 'POST', f'/feedback-forms/{form_id}/daily-limit', body={})
        assert (status, answer['code']) == (400, cap.LIMIT_OUT_OF_RANGE)

    def test_its_creator_who_is_no_admin_and_a_delegated_admin_are_refused(self, world, lambda_context):
        form_id = _create(lambda_context, claims=USER)['form_id']
        assert _set(lambda_context, form_id, 20_000, claims=USER)[0] == 403
        assert _set(lambda_context, form_id, 20_000, claims=FOR_ADMIN)[0] == 403
        assert cap.LIMIT_ATTRIBUTE not in _stored(world, form_id)

    def test_an_unknown_form_is_a_404_and_an_imported_one_a_409(self, lambda_context):
        assert _set(lambda_context, 'nope0000', 20_000)[0] == 404
        imported = {**V2_FORM, 'enabled': False,
                    'imported': {'from': 'Survey tool', 'at': '2026-11-21T09:00:00Z', 'filename': 'export.csv'}}
        form_id = _create(lambda_context, imported)['form_id']
        status, answer = _set(lambda_context, form_id, 20_000)
        assert (status, answer['code']) == (409, 'imported_form')


@pytest.mark.usefixtures('world')
class TestTheSubmitCountsAgainstTheFormsOwnLimit:
    def test_a_raised_form_takes_more_than_the_default_and_stops_at_its_own(self, world, lambda_context):
        form_id = _create(lambda_context)['form_id']
        assert _set(lambda_context, form_id, 10_001)[0] == 200
        _todays_count(world, form_id, 10_000)
        assert _submit(lambda_context, form_id, ANSWER)[0] == 200
        status, answer = _submit(lambda_context, form_id, ANSWER)
        assert (status, answer['error']) == (429, cap.FORM_DAILY_LIMIT_MESSAGE)

    def test_a_form_on_the_default_stops_at_ten_thousand(self, world, lambda_context):
        form_id = _create(lambda_context)['form_id']
        _todays_count(world, form_id, 10_000)
        assert _submit(lambda_context, form_id, ANSWER)[0] == 429


@pytest.mark.usefixtures('world')
class TestInAWorkspace:
    def test_its_admin_raises_its_forms_limit_in_its_own_partition(self, world, lambda_context):
        form_id = _create(lambda_context, claims=EDITOR, ws=WS)['form_id']
        status, answer = _set(lambda_context, form_id, 30_000, claims=WS_ADMIN, ws=WS)
        assert status == 200, answer
        assert (answer['daily_limit']['limit'], answer['daily_limit']['set_by']) == (30_000, WS_ADMIN['sub'])
        assert _stored(world, form_id, f'WS#{WS}#FEEDBACK_FORM')[cap.LIMIT_ATTRIBUTE] == 30_000

    @pytest.mark.parametrize('who', [EDITOR, VIEWER])
    def test_its_editors_and_viewers_are_refused(self, world, lambda_context, who):
        form_id = _create(lambda_context, claims=EDITOR, ws=WS)['form_id']
        assert _set(lambda_context, form_id, 30_000, claims=who, ws=WS)[0] == 403
        assert cap.LIMIT_ATTRIBUTE not in _stored(world, form_id, f'WS#{WS}#FEEDBACK_FORM')

    def test_the_deployments_admins_group_grants_nothing_there(self, world, lambda_context):
        """The deployment's admin is no member of ``WS``: the one 404 of the workspace resolution."""
        form_id = _create(lambda_context, claims=EDITOR, ws=WS)['form_id']
        assert _set(lambda_context, form_id, 30_000, claims=ADMIN, ws=WS)[0] == 404
        assert cap.LIMIT_ATTRIBUTE not in _stored(world, form_id, f'WS#{WS}#FEEDBACK_FORM')

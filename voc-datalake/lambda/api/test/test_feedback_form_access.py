"""Who may do what to a feedback form (8.00.00, W7e; TENETS.md tenets 3 and 6), route by route and role by role,
against moto (lambda/api/feedback_form_handler.py ``_may_edit_form``, ``_admin_or_creator``; docs/feedback-forms.md
"Who may do what"):

- outside a workspace any signed-in user creates a form (and is its creator) and reads every form, its results and
  responses within their access; only the deployment's admins (acting as themselves) or the form's creator change or
  delete it (a plan step the creator approved may change it, never delete it);
- inside a workspace any member reads; its editors and admins create and change; a delete (and a delete of the test
  responses alone) is its admins' or the form's creator's; the deployment's ``admins`` group grants nothing there;
- the owner's guard: a reader who may not change the form reads its responses' contact details withheld where the
  ``feedback_form`` source's PII policy does not allow personal data (a test response's text and hidden values
  through the policy's pattern pass); its editors, admins and creator read them as stored.

The four public routes are unchanged (test_feedback_form_public_hardening.py and the v2 suite).
"""
from __future__ import annotations

import json
from typing import Any

import pytest
from test_feedback_form_v2 import OTHER, V2_FORM, _call, _create, _item, _submit
from test_feedback_form_v2 import world as v2_world
from workspace_fixtures import ADMIN, EDITOR, USER, VIEWER, WS, WS_ADMIN

from shared.form_contact_policy import WITHHELD
from shared.project_access import ACTING_SUBJECT_CLAIM
from shared.test.source_profile_fixtures import no_source_profiles, seeded_source_profiles

_no_profiles = pytest.fixture(autouse=True)(no_source_profiles)
world = v2_world

#: Another editor of ``WS``, who did not create its form.
EDITOR_2 = {'sub': 'sub-e2', 'cognito:groups': 'users', 'cognito:username': 'e2'}
#: An MCP credential, and a plan step, acting for ``USER`` (delegated: never an admin, never the creator's own sub).
FOR_USER = {'sub': 'mcp:tok_user', 'cognito:groups': '', ACTING_SUBJECT_CLAIM: USER['sub']}
#: Every signed-in read of one form (the list aside), as ``(path tail, query)``.
READS = (('', None), ('/stats', None), ('/submissions', None), ('/results', None), ('/report', None),
         ('/responses', None), ('/responses', {'format': 'csv'}))
CONTACT = {'email': 'ana@example.com', 'name': 'Ana Example'}
#: The address the test response's open text and hidden value hold.
TEST_ADDRESS = 'bo@example.com'
FORM_REFUSED = 'form_admin_or_creator'


def _outcome(status: int, answer: Any) -> int | tuple[int, str | None]:
    """A route's status, and for a 403 also its refusal's code (None for the workspace write check's, which has none)."""
    if status != 403:
        return status
    return 403, answer.get('code') if isinstance(answer, dict) else None


#: A form's own refusal: not an admin nor its creator.
REFUSED = (403, FORM_REFUSED)
#: The workspace write check's refusal: a viewer writes nothing.
VIEWER_REFUSED = (403, None)


@pytest.fixture
def users_form(lambda_context) -> str:
    """A deployment form ``USER`` created (its ``created_by``), in the ``world`` every class here uses."""
    return _create(lambda_context, claims=USER)['form_id']


@pytest.fixture
def ws_form(world, lambda_context) -> str:
    """A form of ``WS`` its editor ``EDITOR`` created, and a second editor who did not."""
    world['workspaces'].put_item(Item={'pk': f'WS#{WS}', 'sk': f"MEMBER#{EDITOR_2['sub']}", 'role': 'editor'})
    return _create(lambda_context, claims=EDITOR, ws=WS)['form_id']


# ── Outside a workspace ─────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.usefixtures('world')
class TestOutsideAWorkspace:
    def test_any_signed_in_user_creates_a_form_and_is_its_creator(self, world, lambda_context):
        form = _create(lambda_context, claims=OTHER)
        assert (form['can_edit'], form['can_delete']) == (True, True)
        stored = world['aggregates'].get_item(Key={'pk': 'FEEDBACK_FORM', 'sk': f"FORM#{form['form_id']}"})['Item']
        assert stored['created_by'] == OTHER['sub']

    @pytest.mark.parametrize(('tail', 'query'), READS)
    def test_any_signed_in_user_reads_every_form(self, users_form, lambda_context, tail, query):
        status, answer = _call(lambda_context, 'GET', f'/feedback-forms/{users_form}{tail}', claims=OTHER,
                               query=query, raw=True)
        assert status == 200, answer

    def test_the_list_and_compare_are_every_users_too(self, users_form, lambda_context):
        listed = _call(lambda_context, 'GET', '/feedback-forms', claims=OTHER)[1]['forms']
        mine = next(form for form in listed if form['form_id'] == users_form)
        compared = _call(lambda_context, 'GET', f'/feedback-forms/{users_form}/compare', claims=OTHER,
                         query={'with': users_form})[0]
        assert ((mine['can_edit'], mine['can_delete'], mine['can_delete_test_responses']), compared) == \
            ((False, False, False), 200)

    @pytest.mark.parametrize(('who', 'expected'), [(OTHER, REFUSED), (USER, 200), (ADMIN, 200), (FOR_USER, 200)])
    def test_only_an_admin_or_the_creator_changes_a_form(self, users_form, lambda_context, who, expected):
        """A plan step or credential acting for the creator changes it as they could; anyone else is refused."""
        assert _outcome(*_call(lambda_context, 'PUT', f'/feedback-forms/{users_form}', claims=who,
                               body={'name': 'Renamed'})) == expected

    @pytest.mark.parametrize(('who', 'expected'), [(OTHER, REFUSED), (FOR_USER, REFUSED), (USER, 200), (ADMIN, 200)])
    def test_only_an_admin_or_the_creator_acting_as_themselves_deletes_a_form(self, world, users_form,
                                                                              lambda_context, who, expected):
        outcome = _outcome(*_call(lambda_context, 'DELETE', f'/feedback-forms/{users_form}', claims=who))
        kept = 'Item' in world['aggregates'].get_item(Key={'pk': 'FEEDBACK_FORM', 'sk': f'FORM#{users_form}'})
        assert (outcome, kept) == (expected, expected != 200)

    @pytest.mark.parametrize(('who', 'expected'), [(OTHER, 403), (USER, 200), (ADMIN, 200)])
    def test_only_an_admin_or_the_creator_deletes_its_test_responses(self, users_form, lambda_context, who,
                                                                     expected):
        assert _call(lambda_context, 'DELETE', f'/feedback-forms/{users_form}/responses', claims=who,
                     query={'test': 'true'})[0] == expected

    @pytest.mark.parametrize(('who', 'expected'), [(OTHER, 403), (USER, 403), (ADMIN, 200)])
    def test_the_test_link_stays_an_admins(self, users_form, lambda_context, who, expected):
        assert _call(lambda_context, 'POST', f'/feedback-forms/{users_form}/test-link', claims=who,
                     body={})[0] == expected

    def test_a_form_with_no_creator_is_its_admins_alone(self, lambda_context):
        """The seeded version 1 form predates ``created_by``: no user is its creator."""
        assert [_call(lambda_context, 'PUT', '/feedback-forms/deadbeef', claims=who, body={'name': 'N'})[0]
                for who in (OTHER, USER, ADMIN)] == [403, 403, 200]

    def test_an_unknown_forms_delete_is_the_404_for_anyone(self, lambda_context):
        # G14 (8.00.00): the answer a workspace's form id gets deployment-wide, so neither tells the two apart.
        for who in (OTHER, ADMIN):
            assert _call(lambda_context, 'DELETE', '/feedback-forms/ffffffff', claims=who) == (
                404, {'success': False, 'error': 'Form not found'})


# ── Inside a workspace ──────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.usefixtures('world')
class TestInsideAWorkspace:
    @pytest.mark.parametrize(('tail', 'query'), READS)
    @pytest.mark.parametrize('who', [VIEWER, EDITOR_2, WS_ADMIN])
    def test_every_member_reads(self, ws_form, lambda_context, who, tail, query):
        status, answer = _call(lambda_context, 'GET', f'/feedback-forms/{ws_form}{tail}', claims=who, ws=WS,
                               query=query, raw=True)
        assert status == 200, answer

    @pytest.mark.parametrize(('who', 'expected'), [(VIEWER, 403), (EDITOR_2, 200), (WS_ADMIN, 200)])
    def test_its_editors_and_admins_create_and_change(self, ws_form, lambda_context, who, expected):
        created = _call(lambda_context, 'POST', '/feedback-forms', claims=who, ws=WS, body=V2_FORM)[0]
        changed = _call(lambda_context, 'PUT', f'/feedback-forms/{ws_form}', claims=who, ws=WS,
                        body={'name': 'Renamed'})[0]
        assert (created, changed) == (expected, expected)

    @pytest.mark.parametrize(('who', 'expected'), [(VIEWER, VIEWER_REFUSED), (EDITOR_2, REFUSED), (EDITOR, 200),
                                                   (WS_ADMIN, 200)])
    def test_a_delete_is_its_admins_or_the_creators(self, ws_form, lambda_context, who, expected):
        assert _outcome(*_call(lambda_context, 'DELETE', f'/feedback-forms/{ws_form}', claims=who, ws=WS)) == expected

    @pytest.mark.parametrize(('who', 'expected'), [(VIEWER, 403), (EDITOR_2, 403), (EDITOR, 200), (WS_ADMIN, 200)])
    def test_its_test_responses_delete_is_its_admins_or_the_creators(self, ws_form, lambda_context, who, expected):
        assert _call(lambda_context, 'DELETE', f'/feedback-forms/{ws_form}/responses', claims=who, ws=WS,
                     query={'test': 'true'})[0] == expected

    def test_each_member_is_told_what_they_may_do(self, ws_form, lambda_context):
        def permissions(who: dict) -> tuple[bool, bool]:
            form = _call(lambda_context, 'GET', f'/feedback-forms/{ws_form}', claims=who, ws=WS)[1]['form']
            return form['can_edit'], form['can_delete']

        assert [permissions(who) for who in (VIEWER, EDITOR_2, EDITOR, WS_ADMIN)] == [
            (False, False), (True, False), (True, True), (True, True)]


# ── The owner's guard: contact details through the source's PII policy ─────────────────────────────────────────

def _seed_contacts(world: dict, lambda_context: Any, form_id: str, ws: str | None, admin: dict) -> None:
    """One real response with a contact answer, and one test response (through the test link) with a contact
    answer, an address in its open text and in a hidden value."""
    item = _item(form_id, 'f-contact', '2026-11-02T10:00:00',
                 {'q_reason': {'code': 'slow'}, 'q_contact': dict(CONTACT)}, ['q_reason', 'q_rate', 'q_contact'])
    world['feedback'].put_item(Item={**item, 'pk': f'WS#{ws}#SOURCE#Acme'} if ws else item)
    token = _call(lambda_context, 'POST', f'/feedback-forms/{form_id}/test-link', claims=admin, ws=ws,
                  body={})[1]['test']['token']
    answers = {'q_reason': {'code': 'missing'}, 'q_which': f'write to {TEST_ADDRESS}', 'q_contact': dict(CONTACT)}
    status, answer = _submit(lambda_context, form_id, {'answers': answers, 'hidden': {'screen': TEST_ADDRESS},
                                                       'test': token})
    assert status == 200, answer


def _names_an_address(text: str) -> bool:
    """Whether ``text`` names the domain of either address ``_seed_contacts`` stored (the contact answer's or the
    test response's): the address whole or any part of it after its ``@``. A text check, not a URL's host."""
    return any(address.partition('@')[2] in text for address in (CONTACT['email'], TEST_ADDRESS))


def _contacts(lambda_context: Any, form_id: str, who: dict, ws: str | None = None) -> list[Any]:
    """Each response's contact answer, then the test response's open text and hidden value, as ``who`` reads them."""
    answer = _call(lambda_context, 'GET', f'/feedback-forms/{form_id}/responses', claims=who, ws=ws,
                   query={'include_test': 'true'})[1]
    rows = sorted(answer['responses'], key=lambda row: row['is_test'])
    test = rows[-1]
    return [row['answers'].get('q_contact') for row in rows] + [test['answers'].get('q_which'),
                                                                 test['hidden'].get('screen')]


STORED = [CONTACT, CONTACT, f'write to {TEST_ADDRESS}', TEST_ADDRESS]
HIDDEN = [dict.fromkeys(CONTACT, WITHHELD), dict.fromkeys(CONTACT, WITHHELD), 'write to [EMAIL]', '[EMAIL]']
REDACT = [{'id': 'feedback_form', 'label': 'Feedback forms', 'pii': 'redact'}]
ALLOW = [{'id': 'feedback_form', 'label': 'Feedback forms', 'pii': 'allow'}]


@pytest.mark.usefixtures('world')
class TestContactDetailsFollowTheSourcesPolicy:
    def test_a_deployment_reader_reads_them_withheld_where_the_profile_redacts(self, world, users_form,
                                                                              lambda_context):
        _seed_contacts(world, lambda_context, users_form, None, ADMIN)
        with seeded_source_profiles(REDACT):
            readers = [_contacts(lambda_context, users_form, who) for who in (OTHER, USER, ADMIN)]
        assert readers == [HIDDEN, STORED, STORED]

    def test_where_the_profile_allows_personal_data_every_reader_reads_them(self, world, users_form, lambda_context):
        _seed_contacts(world, lambda_context, users_form, None, ADMIN)
        with seeded_source_profiles(ALLOW):
            assert _contacts(lambda_context, users_form, OTHER) == STORED

    def test_a_workspaces_viewer_reads_them_withheld_by_its_default(self, world, ws_form, lambda_context):
        """A workspace with no profile of its own redacts personal data (shared/source_profiles.py)."""
        _seed_contacts(world, lambda_context, ws_form, WS, WS_ADMIN)
        assert [_contacts(lambda_context, ws_form, who, WS) for who in (VIEWER, EDITOR_2, WS_ADMIN)] == [
            HIDDEN, STORED, STORED]

    def test_a_workspaces_allow_profile_shows_its_viewers_too(self, world, ws_form, lambda_context):
        _seed_contacts(world, lambda_context, ws_form, WS, WS_ADMIN)
        with seeded_source_profiles(workspaces={WS: ALLOW}):
            assert _contacts(lambda_context, ws_form, VIEWER, WS) == STORED

    def test_the_csv_and_the_results_withhold_them_too(self, world, users_form, lambda_context):
        _seed_contacts(world, lambda_context, users_form, None, ADMIN)
        with seeded_source_profiles(REDACT):
            status, raw = _call(lambda_context, 'GET', f'/feedback-forms/{users_form}/responses', claims=OTHER,
                                query={'include_test': 'true', 'format': 'csv'}, raw=True)
            results = _call(lambda_context, 'GET', f'/feedback-forms/{users_form}/results', claims=OTHER,
                            query={'include_test': 'true'})[1]
        latest = next(q for q in results['questions'] if q['id'] == 'q_which')['latest']
        assert (status, _names_an_address(raw['body']), [entry['value'] for entry in latest]) == (
            200, False, ['write to [EMAIL]'])

    def test_a_workspaces_viewer_reads_the_report_and_compare_withheld_too(self, world, ws_form, lambda_context):
        """The report's themes quote a test response's open text: a viewer's through the pattern pass, an editor's
        as stored; the comparison names no address to either."""
        _seed_contacts(world, lambda_context, ws_form, WS, WS_ADMIN)

        def shows_address(who: dict, tail: str, query: dict) -> bool:
            status, answer = _call(lambda_context, 'GET', f'/feedback-forms/{ws_form}{tail}', claims=who, ws=WS,
                                   query={'include_test': 'true', **query})
            assert status == 200, answer
            return _names_an_address(json.dumps(answer))

        assert [shows_address(who, tail, query) for who in (VIEWER, EDITOR_2)
                for tail, query in (('/report', {}), ('/compare', {'with': ws_form}))] == [False, False, True, False]


# ── A workspace's viewer reads within the workspace's own category and source access ───────────────────────────

def _seen_by(lambda_context: Any, form_id: str, who: dict) -> tuple[int, int, int]:
    """What ``who`` sees of the ``WS`` form, test responses included: results' real and test counts, and the
    responses' total."""
    query = {'include_test': 'true'}
    results = _call(lambda_context, 'GET', f'/feedback-forms/{form_id}/results', claims=who, ws=WS, query=query)[1]
    page = _call(lambda_context, 'GET', f'/feedback-forms/{form_id}/responses', claims=who, ws=WS, query=query)[1]
    return results['responses'] - results['test_responses'], results['test_responses'], page['total']


def _grant(world: dict, pk: str, who: dict, **access: Any) -> None:
    world['aggregates'].put_item(Item={'pk': pk, 'sk': f"USER#{who['sub']}", **access})


@pytest.mark.usefixtures('world')
class TestAWorkspaceViewerReadsWithinItsAccess:
    """The owner's guard, its first half: a viewer's results and responses pass the same category and source filters
    as the workspace's feedback reads (shared/category_gate.py ``scope_for_event``), from the workspace's own
    ``WS#{ws}#CATEGORY_ACCESS`` row and source profiles, never the deployment's."""

    def test_the_workspaces_own_category_row_limits_its_viewer(self, world, ws_form, lambda_context):
        _seed_contacts(world, lambda_context, ws_form, WS, WS_ADMIN)
        assert _seen_by(lambda_context, ws_form, VIEWER) == (1, 1, 2)
        _grant(world, f'WS#{WS}#CATEGORY_ACCESS', VIEWER, categories=['billing'])
        assert _seen_by(lambda_context, ws_form, VIEWER) == (0, 0, 0)

    def test_the_deployments_category_row_limits_nothing_inside_the_workspace(self, world, ws_form, lambda_context):
        _seed_contacts(world, lambda_context, ws_form, WS, WS_ADMIN)
        _grant(world, 'CATEGORY_ACCESS', VIEWER, categories=['billing'], sources=[])
        assert _seen_by(lambda_context, ws_form, VIEWER) == (1, 1, 2)

    def test_the_workspaces_restricted_source_hides_its_responses_from_its_viewer(self, world, ws_form,
                                                                                lambda_context):
        """The workspace's own source profiles (its ``SETTINGS#sources`` row) mark the form source restricted."""
        _seed_contacts(world, lambda_context, ws_form, WS, WS_ADMIN)
        world['aggregates'].put_item(Item={'pk': f'WS#{WS}#SETTINGS#sources', 'sk': 'config',
                                           'sources': [{'id': 'feedback_form', 'restricted': True}]})
        assert (_seen_by(lambda_context, ws_form, VIEWER), _seen_by(lambda_context, ws_form, WS_ADMIN)) == (
            (0, 0, 0), (1, 1, 2))

"""The default PII policy of a scope's sources without a profile on GET and PUT /settings/sources (7.117.00;
docs/source-policies.md, "Sources without a profile").

The deployment's row is ``SETTINGS#sources`` / ``config``, a workspace's ``WS#{ws}#SETTINGS#sources`` (through the
workspace layer, in the cross-workspace suite's settings world). GET answers its editors ``{sources, default_pii,
default_pii_saved}`` (``default_pii`` is what a source without a profile gets now; ``default_pii_saved`` false while it
is the scope's legacy default), everyone else the public view as before. PUT takes ``default_pii`` optionally (one of
the three, 400 otherwise); absent, the stored value is carried exactly. The row is written conditional on the stored
default as read (409 on a concurrent change), and a change writes, in the same transaction, one audit row in
``AUDIT#source_default`` (a workspace's ``WS#{ws}#AUDIT#source_default``): ids and policies only, never an email.
"""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from cross_workspace_worlds import ADA, WORLDS, WS_A, WS_B
from handler_events_fixtures import call_route
from moto import mock_aws

import settings_handler
from settings_handler import lambda_handler
from shared import config_write_guard
from shared.test.moto_tables import create_aggregates_table_with_metric_index

TABLE = 'test-aggregates-source-default'
#: The version GET answers for a row no save wrote (no ``updated_at``): none, or a seed.
NO_ROW_ETAG = config_write_guard.etag({'updated_at': None})
USER_CLAIMS = {'sub': 'user-1', 'cognito:username': 'casey', 'cognito:groups': 'users'}
ADMIN_CLAIMS = {'sub': 'sub-admin', 'cognito:username': 'ana', 'email': 'ana@example.com', 'cognito:groups': 'admins'}
ROW_KEY = {'pk': 'SETTINGS#sources', 'sk': 'config'}
AUDIT_PK = 'AUDIT#source_default'
TICKETS = {'id': 'tickets', 'label': 'Tickets', 'pii': 'allow', 'retention_days': None,
           'retention_legal_basis': None, 'restricted': False, 'dimension_defaults': {}, 'tags': []}
#: What the GET answers for it: since 7.133.00 a profile's window is the platform's, and the GET answers none.
TICKETS_SHOWN = {k: v for k, v in TICKETS.items() if k not in ('retention_days', 'retention_legal_basis')}


@pytest.fixture
def table():
    with mock_aws():
        moto_table = create_aggregates_table_with_metric_index(TABLE)
        with patch.object(settings_handler, 'aggregates_table', moto_table):
            yield moto_table


@pytest.fixture
def route(api_gateway_event, lambda_context):
    """``route(method, path, body=None, claims=ADMIN_CLAIMS)`` -> ``(status, decoded body)``."""
    def call(method: str, path: str, *, claims: dict | None = None, body: dict | None = None) -> tuple[int, Any]:
        response, decoded = call_route(lambda_handler, api_gateway_event, lambda_context, method=method, path=path,
                                       body=body, claims=claims or ADMIN_CLAIMS)
        return response['statusCode'], decoded
    return call


def _stored(table: Any, **fields: Any) -> None:
    table.put_item(Item={**ROW_KEY, 'sources': [TICKETS], **fields})


@contextmanager
def _another_save_after_the_read(table: Any, row: dict[str, Any]) -> Generator[None]:
    """While the block runs, another admin's save of the profiles row (``row``) lands right after the settings API
    reads it: the read-to-write window a save's condition must hold."""
    real = settings_handler.get_config_item

    def read_then_concurrent_save(*args: Any, **kwargs: Any) -> dict:
        item = real(*args, **kwargs)
        if args[1] == 'sources':
            table.put_item(Item={**ROW_KEY, **row})
        return item

    with patch.object(settings_handler, 'get_config_item', side_effect=read_then_concurrent_save):
        yield


def _row(table: Any) -> dict:
    return table.get_item(Key=ROW_KEY, ConsistentRead=True).get('Item') or {}


def _audit(table: Any, pk: str = AUDIT_PK) -> list[dict]:
    return table.query(KeyConditionExpression=Key('pk').eq(pk), ConsistentRead=True)['Items']


@pytest.mark.usefixtures('table')
class TestGet:
    def test_a_deployment_that_never_saved_one_answers_allow_not_saved(self, route):
        assert route('GET', '/settings/sources') == (200, {'sources': [], 'default_pii': 'allow',
                                                           'default_pii_saved': False, 'feedback_form_pii': 'allow',
                                                           'etag': NO_ROW_ETAG})

    @pytest.mark.parametrize('stored', ['allow', 'redact', 'summary_only'])
    def test_a_saved_default_is_answered_as_saved(self, route, table, stored):
        _stored(table, default_pii=stored)
        assert route('GET', '/settings/sources') == (200, {'sources': [TICKETS_SHOWN], 'default_pii': stored,
                                                           'default_pii_saved': True, 'feedback_form_pii': stored,
                                                           'etag': NO_ROW_ETAG})

    def test_everyone_else_gets_the_public_view_and_the_forms_policy(self, route, table):
        """The form builder's notice is for everyone who builds a form, not only the scope's editors: the forms
        source's effective policy (not a secret: what a respondent's contact answers become) is in every answer."""
        _stored(table, default_pii='redact')
        assert route('GET', '/settings/sources', claims=USER_CLAIMS) == (
            200, {'sources': [{'id': 'tickets', 'label': 'Tickets', 'restricted': False}],
                  'feedback_form_pii': 'redact'})

    def test_the_forms_own_profile_is_its_policy(self, route, table):
        table.put_item(Item={**ROW_KEY, 'default_pii': 'redact',
                             'sources': [TICKETS, {**TICKETS, 'id': 'feedback_form', 'label': 'Forms', 'pii': 'allow'}]})
        status, body = route('GET', '/settings/sources', claims=USER_CLAIMS)
        assert (status, body['feedback_form_pii']) == (200, 'allow')


class TestPut:
    def test_without_default_pii_an_absent_default_stays_absent_and_no_audit_row(self, route, table):
        _stored(table)
        status, body = route('PUT', '/settings/sources', body={'sources': [TICKETS]})
        assert (status, body['default_pii'], body['default_pii_saved']) == (200, 'allow', False)
        assert 'default_pii' not in _row(table)
        assert _audit(table) == []

    def test_without_default_pii_a_stored_default_is_carried_exactly(self, route, table):
        _stored(table, default_pii='summary_only')
        status, body = route('PUT', '/settings/sources', body={'sources': []})
        assert (status, body) == (200, {'success': True, 'sources': [], 'default_pii': 'summary_only',
                                        'default_pii_saved': True, 'feedback_form_pii': 'summary_only',
                                        'etag': config_write_guard.etag({'updated_at': _row(table)['updated_at']})})
        assert _row(table)['default_pii'] == 'summary_only'
        assert _audit(table) == []

    def test_the_answer_names_the_forms_policy_as_saved(self, route, table):
        """The page caches the PUT's answer for the form builder too: it must carry the forms' policy as saved."""
        _stored(table)
        forms = {**TICKETS, 'id': 'feedback_form', 'label': 'Forms', 'pii': 'summary_only'}
        _, body = route('PUT', '/settings/sources', body={'sources': [TICKETS], 'default_pii': 'redact'})
        assert body['feedback_form_pii'] == 'redact'
        _, body = route('PUT', '/settings/sources', body={'sources': [TICKETS, forms]})
        assert body['feedback_form_pii'] == 'summary_only'

    def test_the_same_default_sent_again_writes_no_audit_row(self, route, table):
        _stored(table, default_pii='redact')
        status, _ = route('PUT', '/settings/sources', body={'sources': [TICKETS], 'default_pii': 'redact'})
        assert (status, _row(table)['default_pii'], _audit(table)) == (200, 'redact', [])

    def test_a_change_is_saved_with_one_audit_row(self, route, table):
        _stored(table)
        status, body = route('PUT', '/settings/sources', body={'sources': [TICKETS], 'default_pii': 'redact'})
        assert (status, body['default_pii'], body['default_pii_saved']) == (200, 'redact', True)
        row = _row(table)
        assert (row['default_pii'], row['sources']) == ('redact', [TICKETS])
        [audit] = _audit(table)
        assert {key: audit[key] for key in ('kind', 'from', 'to', 'by')} == {
            'kind': 'source_default_pii', 'from': None, 'to': 'redact',
            'by': {'sub': 'sub-admin', 'kind': 'admin'}}
        assert audit['at'] == audit['effective_from']
        assert audit['sk'].startswith(audit['at'])
        assert 'workspace' not in audit
        assert 'ana@example.com' not in repr(audit)

    def test_each_change_is_its_own_audit_row(self, route, table):
        _stored(table, default_pii='redact')
        for policy in ('allow', 'summary_only', 'summary_only'):
            assert route('PUT', '/settings/sources', body={'sources': [], 'default_pii': policy})[0] == 200
        rows = sorted(_audit(table), key=lambda row: row['sk'])
        assert [(row['from'], row['to']) for row in rows] == [('redact', 'allow'), ('allow', 'summary_only')]

    @pytest.mark.parametrize('value', ['Allow', 'keep', '', 3, None, True, ['redact']])
    def test_a_bad_value_is_a_400_that_writes_nothing(self, route, table, value):
        _stored(table, default_pii='redact')
        status, body = route('PUT', '/settings/sources', body={'sources': [], 'default_pii': value})
        assert status == 400
        assert 'default_pii' in body['error']
        assert (_row(table)['sources'], _row(table)['default_pii'], _audit(table)) == ([TICKETS], 'redact', [])

    @pytest.mark.parametrize('sent', [None, 'summary_only'])
    def test_a_concurrent_change_of_the_default_is_a_409_never_overwritten(self, route, table, sent):
        """Another admin saves ``allow`` between this save's read and its write: unchanged (put) or changed
        (transaction), the write's condition fails, and nothing of this save is written."""
        _stored(table, default_pii='redact')
        body: dict[str, Any] = {'sources': [TICKETS]} if sent is None else {'sources': [TICKETS], 'default_pii': sent}
        with _another_save_after_the_read(table, {'sources': [], 'default_pii': 'allow', 'updated_by': 'other'}):
            status, answer = route('PUT', '/settings/sources', body=body)
        assert status == 409, answer
        assert (_row(table)['default_pii'], _row(table)['updated_by'], _audit(table)) == ('allow', 'other', [])

    def test_a_concurrent_save_that_kept_the_default_says_the_profiles_changed(self, route, table):
        # review 8.00.00 settings-models-01: every 409 said the default PII policy changed, also when only another
        # admin's profile list did.
        _stored(table, default_pii='redact')
        with _another_save_after_the_read(table, {'sources': [], 'default_pii': 'redact', 'updated_at': 'later'}):
            status, answer = route('PUT', '/settings/sources', body={'sources': [TICKETS]})
        assert (status, answer['error']) == (409, settings_handler._SOURCES_CHANGED)

    def test_a_concurrent_change_of_the_default_says_so(self, route, table):
        _stored(table, default_pii='redact')
        with _another_save_after_the_read(table, {'sources': [], 'default_pii': 'allow', 'updated_at': 'later'}):
            status, answer = route('PUT', '/settings/sources', body={'sources': [TICKETS]})
        assert (status, answer['error']) == (409, settings_handler._DEFAULT_CHANGED)

    @pytest.mark.parametrize('read', ['allow', None])
    def test_a_page_that_read_another_default_gets_a_409_and_changes_nothing(self, route, table, read):
        """A stale page: it read ``read`` (None: none saved), another admin has saved ``redact`` since, and this page
        sends its own choice: refused, never written over the newer default, nothing audited."""
        _stored(table, default_pii='redact', updated_by='other')
        status, answer = route('PUT', '/settings/sources',
                               body={'sources': [], 'default_pii': 'summary_only', 'default_pii_read': read})
        assert status == 409, answer
        assert (_row(table)['default_pii'], _row(table)['sources'], _row(table)['updated_by'], _audit(table)) == (
            'redact', [TICKETS], 'other', [])

    @pytest.mark.parametrize(('stored', 'read'), [({}, None), ({'default_pii': 'allow'}, 'allow')])
    def test_a_page_that_read_the_stored_default_changes_it(self, route, table, stored, read):
        _stored(table, **stored)
        status, body = route('PUT', '/settings/sources',
                             body={'sources': [TICKETS], 'default_pii': 'redact', 'default_pii_read': read})
        assert (status, body['default_pii']) == (200, 'redact')
        [audit] = _audit(table)
        assert (audit['from'], audit['to']) == (read, 'redact')

    @pytest.mark.parametrize('value', ['keep', '', 3, True, ['allow']])
    def test_a_bad_read_default_is_a_400_that_writes_nothing(self, route, table, value):
        _stored(table, default_pii='redact')
        status, body = route('PUT', '/settings/sources',
                             body={'sources': [], 'default_pii': 'allow', 'default_pii_read': value})
        assert status == 400
        assert 'default_pii_read' in body['error']
        assert (_row(table)['sources'], _row(table)['default_pii'], _audit(table)) == ([TICKETS], 'redact', [])

    def test_a_change_records_who_set_the_default_on_the_row(self, route, table):
        _stored(table)
        assert route('PUT', '/settings/sources', body={'sources': [], 'default_pii': 'redact'})[0] == 200
        [audit] = _audit(table)
        assert _row(table)['default_pii_set'] == {'by': {'sub': 'sub-admin', 'kind': 'admin'}, 'at': audit['at']}

    @pytest.mark.parametrize('sent', [{}, {'default_pii': 'redact'}])
    def test_a_save_that_keeps_the_default_keeps_its_provenance(self, route, table, sent):
        """A new deployment's seeded default stays the deployment's own after an admin's profile edit (no audit row
        then: the row still says who set the default, when, and under which release)."""
        seeded = {'by': {'kind': 'deployment'}, 'at': '2026-11-28T09:00:00+00:00', 'release': '7.117.0'}
        _stored(table, default_pii='redact', default_pii_set=seeded)
        assert route('PUT', '/settings/sources', body={'sources': [TICKETS], **sent})[0] == 200
        assert (_row(table)['default_pii_set'], _audit(table)) == (seeded, [])

    def test_a_non_admin_cannot_change_it(self, route, table):
        _stored(table)
        status, _ = route('PUT', '/settings/sources', body={'sources': [], 'default_pii': 'allow'}, claims=USER_CLAIMS)
        assert (status, 'default_pii' in _row(table), _audit(table)) == (403, False, [])


@pytest.mark.usefixtures('table')
class TestNewProfiles:
    def test_a_new_profile_without_pii_starts_at_redact_while_no_default_is_saved(self, route):
        status, body = route('PUT', '/settings/sources', body={'sources': [{'id': 'new_csv'}]})
        assert (status, body['sources'][0]['pii']) == (200, 'redact')

    def test_a_new_profile_without_pii_starts_at_the_saved_default(self, route, table):
        _stored(table, default_pii='allow')
        _, body = route('PUT', '/settings/sources', body={'sources': [{'id': 'tickets'}, {'id': 'new_csv'}]})
        assert [(p['id'], p['pii']) for p in body['sources']] == [('tickets', 'allow'), ('new_csv', 'allow')]

    def test_a_stored_profile_sent_without_pii_keeps_its_policy(self, route, table):
        table.put_item(Item={**ROW_KEY, 'sources': [{**TICKETS, 'pii': 'summary_only'}]})
        _, body = route('PUT', '/settings/sources', body={'sources': [{'id': 'tickets'}, {'id': 'new_csv'}]})
        assert [(p['id'], p['pii']) for p in body['sources']] == [('tickets', 'summary_only'), ('new_csv', 'redact')]

    def test_a_new_profile_sent_with_a_new_default_starts_at_that_default(self, route):
        _, body = route('PUT', '/settings/sources', body={'sources': [{'id': 'new_csv'}], 'default_pii': 'summary_only'})
        assert body['sources'][0]['pii'] == 'summary_only'


@pytest.mark.usefixtures('table')
class TestACorruptStoredDefault:
    def test_get_is_an_error_for_its_editors_never_none_saved(self, route, table):
        _stored(table, default_pii='keep')
        status, body = route('GET', '/settings/sources')
        assert status == 500
        assert 'sources' not in body

    def test_get_still_answers_members_the_profiles(self, route, table):
        _stored(table, default_pii='keep')
        assert route('GET', '/settings/sources', claims=USER_CLAIMS) == (
            200, {'sources': [{'id': 'tickets', 'label': 'Tickets', 'restricted': False}]})

    def test_a_save_without_one_keeps_it_so_ingestion_stays_closed(self, route, table):
        """Kept on the row, and never answered as "none saved" (nor a forms policy nobody can read)."""
        _stored(table, default_pii='keep')
        status, body = route('PUT', '/settings/sources', body={'sources': []})
        assert status == 200
        assert body == {'success': True, 'sources': [],
                        'etag': config_write_guard.etag({'updated_at': _row(table)['updated_at']})}
        assert (_row(table)['default_pii'], _audit(table)) == ('keep', [])

    def test_a_save_with_one_repairs_it_audited(self, route, table):
        _stored(table, default_pii='keep')
        assert route('PUT', '/settings/sources', body={'sources': [], 'default_pii': 'redact'})[0] == 200
        [audit] = _audit(table)
        assert (_row(table)['default_pii'], audit['from'], audit['to']) == ('redact', 'keep', 'redact')


# ── A workspace's default, in the cross-workspace suite's settings world ─────────────────────────────────────────

#: A's viewer: a member, not an editor of the settings.
VIC = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': 'users'}


@pytest.fixture
def world(lambda_context):
    with WORLDS['settings_handler.py'](lambda_context) as built:
        yield built


@pytest.fixture
def aggregates(request) -> Any:
    """The settings world's voc-aggregates table (moto's: it exists while the world is open)."""
    request.getfixturevalue('world')
    return boto3.resource('dynamodb', region_name='us-east-1').Table('aggregates')


def _ws_row(aggregates: Any, ws: str | None) -> dict:
    pk = 'SETTINGS#sources' if ws is None else f'WS#{ws}#SETTINGS#sources'
    return aggregates.get_item(Key={'pk': pk, 'sk': 'config'}, ConsistentRead=True).get('Item') or {}


class TestAWorkspace:
    def test_its_admin_reads_redact_not_saved(self, world):
        status, body = world.call('GET', '/settings/sources', ws=WS_A, caller=ADA)
        assert (status, body['default_pii'], body['default_pii_saved']) == (200, 'redact', False)

    def test_a_member_gets_the_public_view_and_the_workspaces_forms_policy(self, world):
        status, body = world.call('GET', '/settings/sources', ws=WS_A, caller=VIC)
        assert status == 200
        # A workspace's forms redact while it has saved no default and no forms profile.
        assert (set(body), body['feedback_form_pii']) == ({'sources', 'feedback_form_pii'}, 'redact')
        assert all(set(profile) == {'id', 'label', 'restricted'} for profile in body['sources'])

    def test_its_admin_saves_one_in_its_own_row_audited_in_its_own_partition(self, world, aggregates):
        deployment_before, b_before = _ws_row(aggregates, None), _ws_row(aggregates, WS_B)
        status, body = world.call('PUT', '/settings/sources', ws=WS_A, caller=ADA,
                                  body={'sources': [{'id': 'webscraper', 'pii': 'redact'}], 'default_pii': 'allow'})
        assert (status, body['default_pii'], body['default_pii_saved']) == (200, 'allow', True), body
        assert _ws_row(aggregates, WS_A)['default_pii'] == 'allow'
        assert (_ws_row(aggregates, None), _ws_row(aggregates, WS_B)) == (deployment_before, b_before)
        [audit] = _audit(aggregates, f'WS#{WS_A}#AUDIT#source_default')
        assert (audit['from'], audit['to'], audit['workspace'], audit['by']) == (
            None, 'allow', WS_A, {'sub': 'sub-ada', 'kind': 'admin'})
        assert _audit(aggregates) == []
        assert _audit(aggregates, f'WS#{WS_B}#AUDIT#source_default') == []
        status, body = world.call('GET', '/settings/sources', ws=WS_A, caller=ADA)
        assert (status, body['default_pii'], body['default_pii_saved']) == (200, 'allow', True)

    def test_a_save_without_one_keeps_it_absent_and_writes_no_audit_row(self, world, aggregates):
        status, _ = world.call('PUT', '/settings/sources', ws=WS_A, caller=ADA,
                               body={'sources': [{'id': 'webscraper', 'pii': 'redact'}]})
        assert (status, 'default_pii' in _ws_row(aggregates, WS_A)) == (200, False)
        assert _audit(aggregates, f'WS#{WS_A}#AUDIT#source_default') == []

    def test_a_new_profile_without_pii_starts_at_redact_in_a_workspace(self, world):
        status, body = world.call('PUT', '/settings/sources', ws=WS_A, caller=ADA, body={'sources': [{'id': 'forum'}]})
        assert (status, body['sources'][0]['pii']) == (200, 'redact')

    def test_a_member_of_another_workspace_changes_nothing(self, world, aggregates):
        status, _ = world.call('PUT', '/settings/sources', ws=WS_A, caller={
            'sub': 'sub-bramblewood-bea', 'cognito:username': 'bramblewood-bea', 'cognito:groups': 'users'},
            body={'sources': [], 'default_pii': 'allow'})
        assert (status, 'default_pii' in _ws_row(aggregates, WS_A)) == (404, False)
        assert _audit(aggregates, f'WS#{WS_A}#AUDIT#source_default') == []


@pytest.mark.usefixtures('table')
class TestTheListIsNeverReplacedOverAnotherSave:
    """8.00.00 (G157): the profiles list is replaced whole, so before it the last of two saves won, dropping the
    other's profiles without a word."""

    def test_a_page_sends_back_the_version_it_read_and_saves_twice_on_the_answers(self, route, table):
        _stored(table)
        _, read = route('GET', '/settings/sources')
        status, saved = route('PUT', '/settings/sources', body={'sources': [TICKETS], 'base_etag': read['etag']})
        assert status == 200, saved
        assert saved['etag'] != read['etag']
        _, again = route('GET', '/settings/sources')
        assert again['etag'] == saved['etag']   # (what a save answers, a read of its row answers)
        status, _ = route('PUT', '/settings/sources', body={'sources': [], 'base_etag': saved['etag']})
        assert (status, _row(table)['sources']) == (200, [])

    def test_a_page_that_read_before_another_save_gets_a_409_and_changes_nothing(self, route, table):
        _stored(table)
        _, read = route('GET', '/settings/sources')
        assert route('PUT', '/settings/sources', body={'sources': [TICKETS]})[0] == 200   # (another admin's save)
        kept = _row(table)
        status, answer = route('PUT', '/settings/sources', body={'sources': [], 'base_etag': read['etag']})
        assert (status, answer['error']) == (409, settings_handler._SOURCES_CHANGED)
        assert _row(table) == kept

    @pytest.mark.parametrize('base', [3, 'x' * 65, ['e']])
    def test_a_bad_base_etag_is_a_400_that_writes_nothing(self, route, table, base):
        _stored(table)
        status, answer = route('PUT', '/settings/sources', body={'sources': [], 'base_etag': base})
        assert (status, 'base_etag' in answer['error'], _row(table)['sources']) == (400, True, [TICKETS])

    def test_a_save_landing_between_this_ones_read_and_write_is_a_409_never_overwritten(self, route, table):
        """Without base_etag (a script's call) the write's own condition holds the read-to-write window: another save
        of the profiles (the default untouched) lands meanwhile, and this one is refused."""
        _stored(table, updated_at='2026-12-01T00:00:00+00:00')
        with _another_save_after_the_read(table, {'sources': [], 'updated_at': '2026-12-01T00:00:01+00:00',
                                                  'updated_by': 'other'}):
            status, answer = route('PUT', '/settings/sources', body={'sources': [TICKETS]})
        assert status == 409, answer
        assert (_row(table)['sources'], _row(table)['updated_by']) == ([], 'other')

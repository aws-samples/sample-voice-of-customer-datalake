"""POST and GET /settings/erasure for default's own whole-source erasure (7.475.00). Inside the migration's own default (``X-Workspace-Id``, its slug ``default``, and M2's create-default run
record naming it: a context resolves only for an ``active`` workspace) its admins start an erasure of one of its own sources (its profiles and its counted sources); the job row
is default's own (``WS#{d}#JOB#erasure``, naming default) under default's one-live-erasure lock, never the
deployment's source lock, and the worker's event names default. Any other workspace names its own sources only
(7.615.00: never default's); an unknown source, a missing confirmation and an editor are refused as on the
deployment's path, and a workspace that took the ``default`` slug before 7.110.00 (no create-default record) gets the
400."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import ExitStack
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import BotoCoreError, ClientError
from handler_events_fixtures import call_route
from moto import mock_aws
from moto_helpers import pk_sk_table

import settings_handler
from settings_handler import lambda_handler
from shared import erasure_scope
from shared.test.moto_tables import create_aggregates_table_with_metric_index
from shared.workspace_request import RequestWorkspace

DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
ACME = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
BASIS = 'GDPR art. 17 request #123'
SOURCE = 'web_trustpilot_example_air'
ADMIN = {'sub': 'sub-ad', 'cognito:groups': 'users', 'cognito:username': 'ad'}  # default's and acme's admin
EDITOR = {'sub': 'sub-ed', 'cognito:groups': 'users', 'cognito:username': 'ed'}  # default's editor


def _whole_source(value: str = SOURCE, **extra: Any) -> dict[str, Any]:
    return {'field': 'source', 'value': value, 'confirm': value, 'legal_basis': BASIS, **extra}


def _migrations_default(aggregates: Any) -> None:
    """M2's create-default run record naming DEFAULT (scripts/workspaces/migrate_copy.py ``record_run``)."""
    aggregates.put_item(Item={'pk': 'MIGRATION#runs', 'sk': '2026-12-01T00:00:00+00:00#m2-holder',
                              'step': 'create-default', 'status': 'ready', 'outcome': 'created', 'workspace_id': DEFAULT})


@pytest.fixture
def world() -> Iterator[tuple[Any, MagicMock, Any]]:
    """Default (slug ``default``) and acme, both active; default counts SOURCE, the deployment counts ``tickets``."""
    with mock_aws():
        aggregates = create_aggregates_table_with_metric_index('test-aggregates-default-source-erasure')
        workspaces = pk_sk_table('workspaces')
        for ws, slug in ((DEFAULT, 'default'), (ACME, 'acme')):
            workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'status': 'active', 'name': slug, 'slug': slug})
            workspaces.put_item(Item={'pk': f'WS#{ws}', 'sk': 'MEMBER#sub-ad', 'role': 'admin'})
        workspaces.put_item(Item={'pk': f'WS#{DEFAULT}', 'sk': 'MEMBER#sub-ed', 'role': 'editor'})
        for pk, kind in ((f'WS#{DEFAULT}#METRIC#daily_source#{SOURCE}', f'WS#{DEFAULT}#source'),
                         ('METRIC#daily_source#tickets', 'source')):
            aggregates.put_item(Item={'pk': pk, 'sk': '2026-12-01', 'metric_type': kind, 'count': 3})
        # Default's own source profile (the deployment's another), listed with its counted source.
        aggregates.put_item(Item={'pk': f'WS#{DEFAULT}#SETTINGS#sources', 'sk': 'config',
                                  'sources': [{'id': 'web_returns_portal', 'label': 'Returns portal'}]})
        aggregates.put_item(Item={'pk': 'SETTINGS#sources', 'sk': 'config',
                                  'sources': [{'id': 'deployment_only', 'label': 'Deployment only'}]})
        _migrations_default(aggregates)
        invoke = MagicMock()
        patched = {
            'aggregates_table': aggregates, 'RETENTION_FUNCTION': 'voc-retention', 'invoke_lambda_async': invoke,
            # The erasure routes' own resolver (never elevates); only its table is the test's.
            'get_workspaces_table': lambda: workspaces,
            '_erasure_workspace': RequestWorkspace(confirm_platform_admin=erasure_scope.no_platform_admin_entry,
                                                   table=lambda: workspaces),
        }
        with ExitStack() as stack:
            for name, value in patched.items():
                stack.enter_context(patch.object(settings_handler, name, value))
            yield aggregates, invoke, workspaces


@pytest.fixture
def route(api_gateway_event, lambda_context):
    """``route(method, claims=ADMIN, ws=DEFAULT, body=None)`` -> ``(status, answer)``, in ``ws`` (None: none)."""
    def call(method: str, *, claims: dict = ADMIN, ws: str | None = DEFAULT, body: dict | None = None):
        response, answer = call_route(lambda_handler, api_gateway_event, lambda_context, path='/settings/erasure',
                                      method=method, claims=claims, body=body,
                                      headers={} if ws is None else {'X-Workspace-Id': ws})
        return response['statusCode'], answer
    return call


def test_defaults_admin_starts_an_erasure_of_one_of_its_own_sources(world, route):
    aggregates, invoke, _workspaces = world
    status, body = route('POST', body=_whole_source())
    assert status == 202, body
    job_id = body['job']['job_id']
    row = aggregates.get_item(Key={'pk': f'WS#{DEFAULT}#JOB#erasure', 'sk': job_id})['Item']
    assert (row['field'], row['source'], row['workspace_id']) == ('source', SOURCE, DEFAULT)
    # Default's one-live-erasure lock, never the deployment's source lock.
    assert aggregates.get_item(Key={'pk': f'WS#{DEFAULT}#JOB#erasure', 'sk': 'LOCK'}).get('Item') is not None
    assert aggregates.get_item(Key={'pk': 'JOB#erasure', 'sk': f'SRCLOCK#{SOURCE}'}).get('Item') is None
    event = invoke.call_args.args[1]
    assert (event['workspace_id'], event['value'], event['mode']) == (DEFAULT, SOURCE, 'erase')


@pytest.mark.usefixtures('world')
def test_default_lists_its_own_sources_only(route):
    """Its counted source and its own profile; another workspace lists none."""
    status, body = route('GET')
    assert (status, body['sources']) == (200, sorted([SOURCE, 'web_returns_portal']))
    assert route('GET', ws=ACME)[1]['sources'] == []


def test_every_workspace_lists_its_own_person_sources_never_anothers(world, route):
    """7.613.00: a person's erasure by source id names one of the scope's own sources, its profiles and its counted
    ones (``person_sources``), in every workspace; since 7.615.00 so does a whole source's (``sources``), each
    workspace its own. Acme reads its own partition only: never default's source, its profile, or the deployment's."""
    aggregates, _invoke, _workspaces = world
    aggregates.put_item(Item={'pk': f'WS#{ACME}#METRIC#daily_source#web_acme_reviews', 'sk': '2026-12-01',
                              'metric_type': f'WS#{ACME}#source', 'count': 2})
    _status, acme = route('GET', ws=ACME)
    _status, default = route('GET')
    assert (acme['sources'], acme.get('person_sources')) == (['web_acme_reviews'], ['web_acme_reviews'])
    assert default.get('person_sources') == default['sources'] == sorted([SOURCE, 'web_returns_portal'])


_DENIED = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'quotes a key'}}, 'Query')


def _listed_or_raised(route: Any, **options: Any) -> tuple[int, Any]:
    """The erasures' listing (``GET``), or, when the route raises on a store read (the 500 the review found), a 500
    naming the error, judged by the caller's comparison."""
    try:
        return route('GET', **options)
    except (ClientError, BotoCoreError) as raised:
        return 500, {'raised': type(raised).__name__}


@pytest.mark.parametrize(('broken', 'listed', 'logged'), [
    # The counted sources' index Query fails: the workspace's profiles are still listed for a person's erasure, its
    # whole sources unread (7.615.00), each read logged.
    ('known_sources', ['web_acme_profiled'], 2),
    # Its profiles row cannot be read: nothing is listed, the one read logged.
    ('load_source_profiles', [], 1),
], ids=['counted-read-fails', 'profiles-read-fails'])
def test_a_failed_sources_read_lists_less_and_the_route_still_answers_its_jobs(world, route, broken, listed, logged):
    """7.613.00's review: `person_sources` is read in every workspace now, so a failed store read must not turn the
    route into a 500 and hide the workspace's jobs (waiting and failed ones included); it is logged by its type."""
    aggregates, _invoke, _workspaces = world
    aggregates.put_item(Item={'pk': f'WS#{ACME}#SETTINGS#sources', 'sk': 'config',
                              'sources': [{'id': 'web_acme_profiled', 'label': 'Acme profiled'}]})
    with patch.object(settings_handler, broken, side_effect=_DENIED), \
            patch.object(settings_handler.logger, 'warning') as warning:
        status, answer = _listed_or_raised(route, ws=ACME)
    assert (status, answer.get('jobs'), answer.get('person_sources'), answer.get('sources')) == (200, [], listed, None)
    assert [call.kwargs.get('extra') for call in warning.call_args_list] == [{'error_type': 'ClientError'}] * logged


@pytest.mark.usefixtures('world')
def test_defaults_whole_sources_unread_answer_null_never_a_shortened_list(route):
    """7.613.00's review: a failed counted read in default (a throttle) answers `sources: null`, so the whole-source
    panel says the sources could not be read, never "no sources"; its jobs and `person_sources` (its profile) answer."""
    with patch.object(settings_handler, 'known_sources', side_effect=_DENIED), \
            patch.object(settings_handler.logger, 'warning') as warning:
        status, answer = _listed_or_raised(route)
    assert (status, answer.get('jobs'), answer.get('person_sources'), answer.get('sources')) == (
        200, [], ['web_returns_portal'], None)
    assert [call.kwargs.get('extra') for call in warning.call_args_list] == [{'error_type': 'ClientError'}] * 2


@pytest.mark.usefixtures('world')
def test_the_list_reads_the_scopes_profiles_once_for_both_lists(route):
    """7.613.00's review: default's `sources` and `person_sources` come from one read of its profiles."""
    with patch.object(settings_handler, 'load_source_profiles', wraps=settings_handler.load_source_profiles) as read:
        _status, answer = route('GET')
    assert (read.call_count, answer['sources'], answer['person_sources']) == (
        1, sorted([SOURCE, 'web_returns_portal']), sorted([SOURCE, 'web_returns_portal']))


def test_another_workspace_never_clears_defaults_source(world, route):
    """7.615.00: acme clears its own sources only; default's (acme counts none of it) is not acme's to name."""
    status, body = route('POST', ws=ACME, body=_whole_source())
    assert (status, body['error']) == (400, 'Unknown source')
    world[1].assert_not_called()


@pytest.mark.parametrize('body', [_whole_source('tickets'), {**_whole_source(), 'confirm': 'nope'}])
def test_a_source_default_does_not_hold_or_an_unconfirmed_one_is_refused(world, route, body):
    """``tickets`` is the deployment's, never default's to erase."""
    status, _answer = route('POST', body=body)
    assert status == 400
    world[1].assert_not_called()


def test_a_workspace_that_took_the_default_slug_is_refused(world, route):
    """Made before 7.110.00, it holds the slug but no create-default record: the 400, nothing read or started."""
    aggregates, invoke, _workspaces = world
    aggregates.delete_item(Key={'pk': 'MIGRATION#runs', 'sk': '2026-12-01T00:00:00+00:00#m2-holder'})
    status, body = route('POST', body=_whole_source())
    assert (status, body['error']) == (400, erasure_scope.WHOLE_SOURCE_NOT_IN_WORKSPACES)
    invoke.assert_not_called()


def test_another_workspace_m2_named_is_still_not_default(world, route):
    """The create-default record naming acme, slug ``acme``: acme is not default by it at the route (its slug
    decides), so it lists and names its own source only, never default's (7.615.00); the worker refuses the job, named,
    with nothing deleted (jobs/retention/test/test_default_whole_source_erasure.py, the M2-named mismatch)."""
    aggregates, invoke, _workspaces = world
    aggregates.put_item(Item={'pk': 'MIGRATION#runs', 'sk': '2026-12-02T00:00:00+00:00#m2-holder',
                              'step': 'create-default', 'status': 'ready', 'outcome': 'created', 'workspace_id': ACME})
    aggregates.put_item(Item={'pk': f'WS#{ACME}#METRIC#daily_source#web_acme_reviews', 'sk': '2026-12-01',
                              'metric_type': f'WS#{ACME}#source', 'count': 2})
    assert route('GET', ws=ACME)[1]['sources'] == ['web_acme_reviews']
    status, body = route('POST', ws=ACME, body=_whole_source())
    assert (status, body['error']) == (400, 'Unknown source')
    status, body = route('POST', ws=ACME, body=_whole_source('web_acme_reviews'))
    assert (status, body['job']['workspace_id']) == (202, ACME)
    invoke.assert_called_once()


def test_the_cut_over_is_left_to_the_worker(world, route):
    """M3's freeze row stands: the route reads no migration row and starts the job; the worker fails it, named,
    before anything is read (jobs/retention/test/test_default_whole_source_erasure.py, inside the cut-over)."""
    _aggregates, invoke, workspaces = world
    workspaces.put_item(Item={'pk': 'MIGRATION#freeze', 'sk': 'freeze'})
    status, body = route('POST', body=_whole_source())
    assert status == 202, body
    invoke.assert_called_once()


@pytest.mark.usefixtures('world')
def test_an_editor_of_default_cannot_start_one(route):
    status, _answer = route('POST', claims=EDITOR, body=_whole_source())
    assert status == 403

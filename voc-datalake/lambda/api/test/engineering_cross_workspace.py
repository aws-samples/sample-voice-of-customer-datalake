"""The engineering agents' routes' two-workspace cases with the projects seam on (8.00.00, W4: every workspace has its
own engineering agents): their world and one ``RouteCase`` per route, in the shapes of
test_cross_workspace_switch_on.py ``SWITCHED_CASES`` and ``SWITCHED_WORLDS``; test_engineering_cross_workspace.py runs
the suite's five checks over them (naming B answers the one 404 and changes nothing, B's ids inside A are refused
exactly as unknown ones, a request naming no workspace keeps the deployment's scope, inside A it works and holds
nothing of B's, B's ids work inside B).

Each place (A, B and the deployment's own scope, ``default``) holds its engineering rows, each id its own and every
text naming its word (cross_workspace_switch_on_worlds.py ``PLACES``), seeded inside its scope
(shared/engineering_scope.py ``use_scope``), so every key is the place's: ``WS#<ws>#…``, ``CONNECTIONS#<ws>``,
``ws/<ws>/…``.
"""
from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import ExitStack, contextmanager
from typing import Any, Final
from unittest.mock import MagicMock, patch

import boto3
from cross_workspace_switch_on_s3_worlds import _places, _world
from cross_workspace_switch_on_worlds import PLACES, Place
from cross_workspace_worlds import UNKNOWN, RouteCase, World, _caller, agents_tables
from moto_helpers import pk_sk_table

from shared.test.moto_tables import create_pk_sk_table

ENGINEERING_TABLE: Final = 'voc-engineering'
ENGINEERING_BUCKET: Final = 'voc-eng-workspace'
#: The connections' credential path (``/voc/engineering/<connection id>``: it names no workspace, below).
PARAMETER_PREFIX: Final = '/voc/engineering/'
_SEEDED: Final = ('A', 'B', 'deployment')
_CASE_SIDES: Final = ('A', 'B', UNKNOWN)
Getter = Callable[[Place], Any]


# ── the places' ids ──

def connection(place: Place) -> str:
    """The place's GitHub App connection (attested), named by its word."""
    return f'conn-{place.word}'


def repository(place: Place) -> str:
    return f'example-org/{place.word}-service'


# ── the world ──

@contextmanager
def _in(place: Place) -> Generator[None]:
    """Inside the place's engineering scope: a workspace's own, the deployment's ``default`` for the deployment."""
    from shared.engineering_scope import scope_of, use_scope

    with use_scope(scope_of(place.ws)):
        yield


def _actor(place: Place) -> Any:
    from engineering.connectors.connections import Actor

    return Actor(subject=place.owner, name=f'{place.word} admin')


def _seed_connection(store: Any, place: Place) -> None:
    """The place's connection through its GitHub App, attested for its repository."""
    from engineering.connectors.attestations import POINTS
    from engineering.connectors.connections import parse_attestation, parse_request
    from engineering.connectors.test.app_keys import APP_ID, INSTALLATION_ID, pem

    body = {'host': 'github', 'repository': repository(place), 'default_branch': 'main',
            'credential': {'app_id': APP_ID, 'installation_id': str(INSTALLATION_ID), 'private_key': pem()}}
    store.save(connection(place), parse_request(body), _actor(place))
    store.attest(connection(place), parse_attestation({'points': list(POINTS), 'repository': repository(place),
                                                       'version': 1}), _actor(place))


def _seed(place: Place, connections: Any) -> None:
    """Every engineering row of the place, in its scope."""
    _seed_connection(connections, place)


def _connection_store(agents: Any, key: str) -> Any:
    from engineering.connectors.connections import ConnectionStore

    return ConnectionStore(agents, lambda: boto3.client('ssm', region_name='us-east-1'), PARAMETER_PREFIX, key,
                           lambda _connection: [])


#: The function that configures the GitHub Issues source (voc-engineering-issues-config), as the agents API names it.
ISSUES_CONFIG_FUNCTION: Final = 'voc-engineering-issues-config'


def _issues_source(stack: ExitStack, agents_handler: Any) -> MagicMock:
    """The GitHub Issues settings function, a double answering the source it configures: the deployment's (the shared
    API-credentials secret, engineering/connectors/issues_config.py), reading the deployment's repository. Its call
    is ``issues(function, request)``, so check 4 reads the request as the call's payload."""
    from shared.engineering_agents import ISSUES_CONFIG_FUNCTION_ENV

    deployment = repository(PLACES['deployment'])
    status = {'repos': [deployment], 'repos_managed': [deployment], 'github_app_id': '', 'sign_in': 'token',
              'token_set': True, 'schedule_enabled': True}
    issues = MagicMock(name='issues', side_effect=lambda _function, _request: dict(status))
    stack.enter_context(patch.dict('os.environ', {ISSUES_CONFIG_FUNCTION_ENV: ISSUES_CONFIG_FUNCTION}))
    stack.enter_context(patch.object(agents_handler, '_invoke_issues_config',
                                     lambda request: issues(ISSUES_CONFIG_FUNCTION, request)))
    return issues


@contextmanager
def engineering_world(lambda_context: Any) -> Generator[World]:
    """The agents API's engineering routes over the places, the engineering agents and the projects seam on; the
    engineering start function and the engineering bus are doubles."""
    import agents_handler
    from shared import agents_store

    with ExitStack() as stack:
        _workspaces, cognito = _places(stack)
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        agents = pk_sk_table('agents', gsi1_index=agents_store.AGENTS_INDEX)
        create_pk_sk_table(ENGINEERING_TABLE, resource)
        boto3.client('s3', region_name='us-east-1').create_bucket(Bucket=ENGINEERING_BUCKET)
        key = boto3.client('kms', region_name='us-east-1').create_key()['KeyMetadata']['Arn']
        aggregates = pk_sk_table('aggregates')
        agents_tables(stack, agents_handler, aggregates, {
            agents_store.AGENTS_TABLE_ENV: 'agents', 'ENGINEERING_AGENTS': 'on', 'ENGINEERING_TABLE': ENGINEERING_TABLE,
            'ENGINEERING_WORKSPACE_BUCKET': ENGINEERING_BUCKET, 'ENGINEERING_BUS_NAME': 'voc-engineering',
            'ENGINEERING_START_FUNCTION': 'voc-engineering-start', 'ENGINEERING_PARAMETER_PREFIX': PARAMETER_PREFIX,
            'ENGINEERING_PARAMETER_KEY': key})
        agents_handler._ssm_client.cache_clear()
        stack.callback(agents_handler._ssm_client.cache_clear)
        stack.enter_context(patch.object(agents_handler, 'get_dynamodb_resource', return_value=resource))
        start, bus = MagicMock(name='start'), MagicMock(name='bus')
        for target, value in (('shared.aws.get_lambda_client', start), ('shared.aws.get_eventbridge_client', bus)):
            stack.enter_context(patch(target, return_value=value))
        issues = _issues_source(stack, agents_handler)
        store = _connection_store(agents, key)
        for side in _SEEDED:
            with _in(PLACES[side]):
                _seed(PLACES[side], store)
        yield _world(_caller(agents_handler, lambda_context),
                     {'cognito': cognito, 'start': start, 'bus': bus, 'issues': issues})


# ── the cases ──

#: Why a request naming no workspace keeps the deployment's rows: the middleware leaves the deployment's own scope
#: (shared/engineering_workspace.py), and the routes are the deployment's ``admins`` group's there.
_AS_THE_DEPLOYMENT: Final = ("the deployment's own engineering scope (default), its admins group's, as a request "
                             'naming no workspace keeps it (shared/engineering_workspace.py)')


def _case(ids: dict[str, Getter] | None = None, **fields: Any) -> RouteCase:
    """An engineering route's case: each id read from each place (and from the deployment, which check 3 sends
    without the header and check 2 inside A), and without the header the deployment's own scope, its admins'."""
    sides = {side: {name: get(PLACES[side]) for name, get in ids.items()} for side in _CASE_SIDES} if ids else {}
    deployment = {name: get(PLACES['deployment']) for name, get in ids.items()} if ids else None
    return RouteCase(ids=sides, deployment_ids=deployment, without_a_workspace=_AS_THE_DEPLOYMENT,
                     deployment_admins_without_a_workspace=True, **fields)


_HANDLER: Final = 'agents_handler.py'
_CONNECTION: Final[dict[str, Getter]] = {'connection_id': connection}
_REPOSITORY: Final[dict[str, Getter]] = {**_CONNECTION, 'repository': repository}
#: The GitHub Issues follow (engineering/connectors/issues_sync.py) asks voc-engineering-issues-config, which reads and
#: writes the DEPLOYMENT's source (the shared API-credentials secret), with no workspace in its request: inside A it
#: answers the deployment's repositories, and a follow or unfollow changes the deployment's source, never A's own
#: (``/voc/ws/{A}/credentials/github_issues``, ``WS#{A}#PLUGIN_CONFIG``).
_ISSUES_LEAK: Final = ("the GitHub Issues follow asks voc-engineering-issues-config about the deployment's source (its "
                       "shared secret) with no workspace: inside A it answers the deployment's repositories and a "
                       "follow or unfollow changes the deployment's source, never A's")
#: The routes whose check 4 (inside A) shows a leak across workspaces, reported and open: test_engineering_cross_
#: workspace.py runs that check as a strict expected failure, so it fails the day the leak is fixed (drop the entry).
KNOWN_LEAKS: Final[dict[tuple[str, str], str]] = {
    ('agents_handler.py', 'DELETE /agents/engineering/connections/<connection_id>'): (
        "a connection's credential parameter is named by its id alone (engineering/connectors/connections.py "
        '``_parameter``: ``{prefix}<connection id>``, no workspace), so A removing its connection deletes a parameter '
        'that names no workspace, and two workspaces connecting the same id share (and overwrite) one credential'),
    ('agents_handler.py', 'GET /agents/engineering/issues-source'): _ISSUES_LEAK,
    ('agents_handler.py', 'PUT /agents/engineering/connections/<connection_id>/issues'): _ISSUES_LEAK,
}

def _points() -> tuple[str, ...]:
    from engineering.connectors.attestations import POINTS

    return tuple(POINTS)


_POINTS: Final = _points()

#: (file, "METHOD /path") -> its case.
ENGINEERING_CASES: Final[dict[tuple[str, str], RouteCase]] = {
    (_HANDLER, 'GET /agents/engineering/connections'): _case(no_ids="the header's workspace's connections"),
    (_HANDLER, 'PUT /agents/engineering/connections/<connection_id>'): _case(
        _REPOSITORY, body={'host': 'github', 'repository': '{repository}', 'default_branch': 'release'},
        literals={'github': 'a host', 'release': 'the default branch the admin typed'}, refused_status=400),
    (_HANDLER, 'DELETE /agents/engineering/connections/<connection_id>'): _case(_CONNECTION),
    (_HANDLER, 'GET /agents/engineering/issues-source'): _case(no_ids="the header's workspace's connections"),
    (_HANDLER, 'PUT /agents/engineering/connections/<connection_id>/issues'): _case(
        _CONNECTION, body={'read': False}, payload_names_a='issues'),
    (_HANDLER, 'POST /agents/engineering/connections/<connection_id>/ci-attestation'): _case(
        _REPOSITORY, body={'points': list(_POINTS), 'repository': '{repository}', 'version': 2},
        literals={**dict.fromkeys(_POINTS, "a point of the CI setup guide"),
                  '2': "the connection's version once attested (every place's)"}),
    (_HANDLER, 'DELETE /agents/engineering/connections/<connection_id>/ci-attestation'): _case(_CONNECTION),
}

#: The world of each file.
ENGINEERING_WORLDS: Final[dict[str, Callable[[Any], Any]]] = {_HANDLER: engineering_world}

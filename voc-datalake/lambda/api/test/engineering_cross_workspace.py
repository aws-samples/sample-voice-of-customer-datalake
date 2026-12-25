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

import io
import json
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


#: Each place's run (a ULID's shape holds no word: each its own fixed value), and its agent.
_RUN_TAIL: Final = {'A': 'A1', 'B': 'B2', 'deployment': 'D3', UNKNOWN: 'E4'}
AGENT: Final = 'fixer-3'


def run(place: Place) -> str:
    return f'01JDA7K3M9Q2R5T8V0W4X6Y1{_RUN_TAIL[place.side]}'


def agent(_place: Place) -> str:
    """The run's fixer (every run's agents are named alike: the run's id tells them apart)."""
    return AGENT


_ENDED_TAIL: Final = {'A': 'A5', 'B': 'B6', 'deployment': 'D7', UNKNOWN: 'E8'}


def ended_run(place: Place) -> str:
    """The place's run that a person stopped."""
    return f'01JDA0B1C2D3E4F5G6H7J8K9{_ENDED_TAIL[place.side]}'


def patch_key(place: Place) -> str:
    """The fixer's submitted patch, under the run's own prefix (it names its run: each place its own)."""
    from engineering.runtime.checkpoints import artifact_prefix

    with _in(place):
        return f'{artifact_prefix(run(place), AGENT, COMMIT, 1, "patches")}task-fix-1a2b3c4d.diff'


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


def _seed_run(place: Place) -> None:
    """The place's active run on its connection, with its fixer's session, transcript and submitted patch, and its
    report; and its ended run (a restart's and a reactions read's)."""
    from engineering.runtime.runs import RunCaps, RunStore
    from engineering.runtime.sessions import AgentSession, SessionStore

    table = boto3.resource('dynamodb', region_name='us-east-1').Table(ENGINEERING_TABLE)
    runs = RunStore(table)
    for run_id in (run(place), ended_run(place)):
        runs.start(run_id, caps=RunCaps(max_tasks=10), now=_STARTED, goal=f'Fix the {place.word} paging bug',
                   repo=repository(place), connection=connection(place), commit=COMMIT, language='python',
                   actor=place.owner, default_branch='main')
    SessionStore(table, runs).create(AgentSession(
        run_id=run(place), agent_id=AGENT, role='fixer', task_id='task-fix', language='python', egress=('pypi.org',),
        connection=connection(place), commit=COMMIT, paths=('',), harness=('python3', '-m', 'harness'),
        vm_id=f'vm-{place.word}', endpoint=f'https://{place.word}.example.org', started_at=_STARTED,
        status='working', task_attempt=1, microvm_seconds=60, tokens={}, inspect={'step': 'board'}),
        labels={'model': 'model-medium', 'skill_version': ''})
    runs.end(ended_run(place), 'stopped', now=_STARTED + 600, actor=place.owner)
    _seed_run_objects(place)


def _seed_run_objects(place: Place) -> None:
    """The fixer's transcript (its brief and one tool call) and its submitted patch, and the run's goal report, in
    the place's own prefix of the engineering bucket."""
    from engineering.reports.store import ReportStore
    from engineering.runtime.checkpoints import artifact_prefix
    from engineering.runtime.harness.transcript import Transcript
    from engineering.workspace.store import WorkspaceStore

    s3 = boto3.client('s3', region_name='us-east-1')
    store = _Objects(s3)
    transcript = Transcript(store, artifact_prefix(run(place), AGENT, COMMIT, 1, 'transcripts'),
                            clock=lambda: float(_STARTED))
    transcript.record('session', run=run(place), agent=AGENT, role='fixer', task='task-fix', attempt=1, commit=COMMIT,
                      model='model-medium', adapter='converse', skill='', continuation=False, tools=['read_file'])
    transcript.record('message', role='user', content=[{'text': f'Fix the {place.word} paging bug.'}])
    transcript.record('tool_call', tool='read_file', input={'path': f'src/{place.word}.py'})
    transcript.record('tool_result', tool='read_file', text=f'def {place.word}(): ...', error=False, ms=4)
    transcript.flush()
    store.put(patch_key(place), _patch(place).encode())
    ReportStore(boto3.client('dynamodb', region_name='us-east-1'), ENGINEERING_TABLE,
                WorkspaceStore(s3, ENGINEERING_BUCKET)).publish(
        _scope_id(place), run(place), 'goal', REPORT_SUBJECT,
        document=lambda _version: ({'title': f'The {place.word} report'}, f'# The {place.word} report'))


class _Objects:
    """The engineering bucket as the harness writes it: each object once."""

    def __init__(self, s3: Any) -> None:
        self.s3 = s3

    def put(self, key: str, body: bytes) -> None:
        self.s3.put_object(Bucket=ENGINEERING_BUCKET, Key=key, Body=body, IfNoneMatch='*')


def _patch(place: Place) -> str:
    return (f'diff --git a/src/{place.word}.py b/src/{place.word}.py\nindex 1111111..2222222 100644\n'
            f'--- a/src/{place.word}.py\n+++ b/src/{place.word}.py\n@@ -1 +1 @@\n-old {place.word}\n+new {place.word}\n')


def _scope_id(place: Place) -> str:
    from shared.engineering_scope import ENGINEERING_SCOPE

    return place.ws or ENGINEERING_SCOPE


#: The commit every place's runs are on (a fixed object id, the same everywhere: the run's id tells them apart).
COMMIT: Final = 'c' * 40
#: The subject of every place's goal report.
REPORT_SUBJECT: Final = 'paging'


#: When every place's run started (2026-12-12 09:00 UTC).
_STARTED: Final = 1797066000


def _seed(place: Place, connections: Any) -> None:
    """Every engineering row of the place, in its scope."""
    _seed_connection(connections, place)
    _seed_run(place)


def _connection_store(agents: Any, key: str) -> Any:
    from engineering.connectors.connections import ConnectionStore

    return ConnectionStore(agents, lambda: boto3.client('ssm', region_name='us-east-1'), PARAMETER_PREFIX, key,
                           lambda _connection: [])


#: The function that configures the GitHub Issues source (voc-engineering-issues-config), as the agents API names it.
ISSUES_CONFIG_FUNCTION: Final = 'voc-engineering-issues-config'


#: The child run a restart starts (a ULID of its own, the same in every place: the request mints it).
CHILD_RUN: Final = '01JDAC0000000000000000RSTR'


def _engineering_function(**request: Any) -> dict[str, Any]:
    """voc-engineering-start's and the board function's answers to a direct invoke, by the request's ``action`` (the
    start's) or ``person`` (the board's): each as the function answers once it has acted."""
    payload = json.loads(request['Payload'])
    person = payload.get('person')
    if isinstance(person, dict):
        answer: dict[str, Any] = {'status': 'ok', 'answer': {'go': {'by': person.get('subject'),
                                                                   'at': '2026-12-12T09:30:00Z', 'created': True}}}
    else:
        answer = _START_ANSWERS[str(payload.get('action'))](payload)
    return {'StatusCode': 200, 'Payload': io.BytesIO(json.dumps(answer).encode())}


_START_ANSWERS: Final[dict[str, Callable[[dict[str, Any]], dict[str, Any]]]] = {
    'signal_run': lambda payload: {'run_id': payload['run_id'], 'signal': payload['signal'], 'status': 'sent',
                                   'agent_id': payload.get('agent_id'), 'at': '2026-12-12T09:30:00Z'},
    'stop_run': lambda payload: {'run_id': payload['run_id'], 'status': 'stopping'},
    'restart_run': lambda payload: {'run_id': payload['child_run_id'], 'status': 'active'},
    'ask_reactions': lambda _payload: {'status': 'asked'},
}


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
            'ENGINEERING_PARAMETER_KEY': key, 'ENGINEERING_BOARD_FUNCTION': 'voc-engineering-board'})
        agents_handler._ssm_client.cache_clear()
        stack.callback(agents_handler._ssm_client.cache_clear)
        stack.enter_context(patch.object(agents_handler, 'get_dynamodb_resource', return_value=resource))
        start = MagicMock(name='start')
        start.invoke.side_effect = _engineering_function
        bus = MagicMock(name='bus')
        bus.put_events.return_value = {'FailedEntryCount': 0, 'Entries': [{'EventId': 'event-1'}]}
        for target, value in (('shared.aws.get_lambda_client', start), ('shared.aws.get_eventbridge_client', bus),
                              ('agents_handler._start_client', start),
                              ('shared.agents_engineering_run_routes._start_client', start)):
            stack.enter_context(patch(target, return_value=value))
        stack.enter_context(patch('shared.engineering_agent_runs.new_run_id', return_value=CHILD_RUN))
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

# The runs: the place's active run, its fixer and the fixer's objects, its report, and its ended run.
_RUNS_FILE: Final = 'agents_engineering_run_routes.py'
_RUN: Final[dict[str, Getter]] = {'run_id': run}
_ENDED: Final[dict[str, Getter]] = {'run_id': ended_run}
_AGENT: Final[dict[str, Getter]] = {**_RUN, 'agent_id': agent}
#: The thread's first item (the session's start: the same offset in every place's transcript).
_ITEM: Final[dict[str, Getter]] = {**_AGENT, 'ref': lambda _place: '1.1.0'}
_FILE: Final[dict[str, Getter]] = {**_AGENT, 'patch_key': patch_key, 'patch_path': lambda place: f'src/{place.word}.py'}
_REPORT: Final[dict[str, Getter]] = {**_RUN, 'subject': lambda _place: REPORT_SUBJECT}
_RUN_PATH: Final = '/agents/engineering/<run_id>'
_AGENT_PATH: Final = f'{_RUN_PATH}/agents/<agent_id>'
_RUN_CASES: Final[dict[tuple[str, str], RouteCase]] = {
    (_HANDLER, f'GET {_RUN_PATH}'): _case(_RUN),
    (_HANDLER, f'GET {_RUN_PATH}/board'): _case(_RUN),
    (_HANDLER, f'GET {_RUN_PATH}/conversation'): _case(_RUN),
    (_HANDLER, f'GET {_RUN_PATH}/reports'): _case(_RUN),
    (_HANDLER, f'GET {_RUN_PATH}/reports/<level>/<subject>'): _case(
        _REPORT, shared={'level': 'goal'}, literals={'goal': 'a report level of the app'}),
    (_HANDLER, f'POST {_RUN_PATH}/signals'): _case(_RUN, body={'signal': 'pause'}, literals={'pause': 'a signal'}),
    (_HANDLER, f'POST {_RUN_PATH}/stop'): _case(_RUN, body={}),
    (_HANDLER, f'POST {_RUN_PATH}/messages'): _case(
        _RUN, body={'to': 'conductor', 'text': 'Hello'},
        literals={'conductor': 'whom a message is to', 'Hello': 'what the admin typed'}),
    (_HANDLER, f'POST {_RUN_PATH}/go'): _case(_RUN, body={}),
    (_HANDLER, f'POST {_RUN_PATH}/reactions'): _case(_ENDED, body={}, ok_status=202),
    (_RUNS_FILE, 'GET /agents/engineering/runs'): _case(
        no_ids="the header's workspace's runs this month", query={'month': '2026-12'},
        literals={'2026-12': 'the month the runs started in'}),
    (_RUNS_FILE, f'GET {_AGENT_PATH}/thread'): _case(_AGENT),
    (_RUNS_FILE, f'GET {_AGENT_PATH}/thread/<ref>'): _case(_ITEM),
    (_RUNS_FILE, f'GET {_AGENT_PATH}/changes'): _case(_AGENT),
    (_RUNS_FILE, f'GET {_AGENT_PATH}/changes/file'): _case(
        _FILE, query={'key': '{patch_key}', 'path': '{patch_path}'}),
    (_RUNS_FILE, f'GET {_AGENT_PATH}/files'): _case(_AGENT),
    (_RUNS_FILE, f'GET {_AGENT_PATH}/gate'): _case(_AGENT),
    (_RUNS_FILE, f'GET {_AGENT_PATH}/memory'): _case(_AGENT),
    (_RUNS_FILE, f'GET {_RUN_PATH}/assertions'): _case(_RUN),
    (_RUNS_FILE, f'GET {_RUN_PATH}/retrospective'): _case(_RUN),
    (_RUNS_FILE, f'POST {_RUN_PATH}/steer'): _case(
        _AGENT, body={'text': 'Leave the docs.', 'about': '{agent_id}'}, ok_status=202,
        literals={'Leave the docs.': 'what the admin typed'}),
    (_RUNS_FILE, f'POST {_RUN_PATH}/restart'): _case(
        _ENDED, body={'mode': 'resume', 'base': 'same', 'confirm': True}, ok_status=202,
        literals={'resume': 'a restart mode', 'same': 'a restart base'}),
}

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
    **_RUN_CASES,
}

#: The world of each file (every engineering router runs under the agents API).
ENGINEERING_WORLDS: Final[dict[str, Callable[[Any], Any]]] = dict.fromkeys(
    {file for file, _route in ENGINEERING_CASES}, engineering_world)

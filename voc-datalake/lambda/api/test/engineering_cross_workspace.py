"""The engineering agents' routes' two-workspace cases with the projects seam on (8.00.00, W4: every workspace has its
own engineering agents): their world and one ``RouteCase`` per route, in the shapes of
test_cross_workspace_switch_on.py ``SWITCHED_CASES`` and ``SWITCHED_WORLDS``; test_cross_workspace_case_tables.py runs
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
from engineering_bench_cases import bench_cases, seed_bench_case
from engineering_case_support import HANDLER, Getter
from engineering_case_support import actor_of as _actor
from engineering_case_support import case as _case
from engineering_case_support import inside as _in
from engineering_case_support import scope_id as _scope_id
from engineering_curation_cases import CURATION_START_ANSWERS, curation_cases, curation_fixed_ids, seed_curation
from engineering_github_cases import GITHUB_CASES
from engineering_github_world import GITHUB_ENV, fixed_github_ids, github_world, invoking
from moto_helpers import pk_sk_table

from shared.engineering_settings_rows import setting_partition
from shared.test.moto_s3 import WriteOnceObjects
from shared.test.moto_tables import create_pk_sk_table

ENGINEERING_TABLE: Final = 'voc-engineering'
ENGINEERING_BUCKET: Final = 'voc-eng-workspace'
#: The connections' credential path (``/voc/engineering/<connection id>`` for the deployment's own scope; a workspace's
#: under ``ws/<ws>/``: shared/engineering_parameters.py).
PARAMETER_PREFIX: Final = '/voc/engineering/'
_SEEDED: Final = ('A', 'B', 'deployment')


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
_HEX: Final = {'A': 'aaaa0001', 'B': 'bbbb0002', 'deployment': 'dddd0003', UNKNOWN: 'eeee0004'}


def ended_run(place: Place) -> str:
    """The place's run that a person stopped."""
    return f'01JDA0B1C2D3E4F5G6H7J8K9{_ENDED_TAIL[place.side]}'


def flow(place: Place) -> str:
    """The place's engineering flow in its library (``wf_`` and 12 hex: a shape that holds no word)."""
    return f'wf_0000{_HEX[place.side]}'


def run_request(place: Place) -> str:
    """The place's waiting run request (a ULID's shape)."""
    return f'01JDB0C1D2E3F4G5H6J7K8M9{_RUN_TAIL[place.side]}'


def automation(place: Place) -> str:
    """The place's Bug fixer, an enabled engineering automation on its connection (``ag_`` and 12 hex: no word)."""
    return f'ag_0000{_HEX[place.side]}'


def automation_flow(place: Place) -> str:
    """The place's Bug fixer's flow (the bundle's, with its monthly budget), in its library."""
    return f'wf_1111{_HEX[place.side]}'


def fixed_ids(place: Place) -> frozenset[str]:
    """The place's ids of a fixed shape, which no mark is written into: its runs, its flow, its run request, its
    automation and its GitHub numbers."""
    return frozenset({run(place), ended_run(place), flow(place), run_request(place), automation(place),
                      automation_flow(place), *fixed_github_ids(place), *curation_fixed_ids(place)})


def patch_key(place: Place) -> str:
    """The fixer's submitted patch, under the run's own prefix (it names its run: each place its own)."""
    from engineering.runtime.checkpoints import artifact_prefix

    with _in(place):
        return f'{artifact_prefix(run(place), AGENT, COMMIT, 1, "patches")}task-fix-1a2b3c4d.diff'


# ── the world ──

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
    _seed_scorecard(place)
    _seed_run_objects(place)


def _seed_scorecard(place: Place) -> None:
    """The ended run's score of the shipped Fixer skill, on the place's connection (its retrospective's row)."""
    from engineering.learning.retrospective import RunRecord, ScoreLine
    from engineering.learning.scorecard import ScorecardStore
    from engineering.runtime.harness.skills import SKILLS, skill_label

    record = RunRecord(ws=_scope_id(place), run_id=ended_run(place), connection=connection(place), status='stopped',
                       started_at='2026-12-12T09:00:00Z', ended_at='2026-12-12T09:10:00Z', tasks=(), history={},
                       agents=())
    ScorecardStore(boto3.client('dynamodb', region_name='us-east-1'), ENGINEERING_TABLE).write(
        record, ScoreLine(role=ROLE, version=skill_label(ROLE, SKILLS[ROLE].version), tasks_done=1, attempts=1))


def _seed_run_objects(place: Place) -> None:
    """The fixer's transcript (its brief and one tool call) and its submitted patch, and the run's goal report, in
    the place's own prefix of the engineering bucket."""
    from engineering.reports.store import ReportStore
    from engineering.runtime.checkpoints import artifact_prefix
    from engineering.runtime.harness.transcript import Transcript
    from engineering.workspace.store import WorkspaceStore

    s3 = boto3.client('s3', region_name='us-east-1')
    store = WriteOnceObjects(s3, ENGINEERING_BUCKET)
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


def _patch(place: Place) -> str:
    return (f'diff --git a/src/{place.word}.py b/src/{place.word}.py\nindex 1111111..2222222 100644\n'
            f'--- a/src/{place.word}.py\n+++ b/src/{place.word}.py\n@@ -1 +1 @@\n-old {place.word}\n+new {place.word}\n')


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
    _seed_skills(place)
    seed_bench_case(place, connection(place), ENGINEERING_TABLE)   # (8.00.00, G251: engineering_bench_cases.py)
    _seed_learn(place)
    _seed_knowledge(place)
    _seed_flow(place)
    _seed_automation(place)
    _seed_run_request(place)
    seed_curation(place, connection)


def _seed_flow(place: Place) -> None:
    """The place's engineering flow (the run workspace world's fix flow, named for the place), at revision 1."""
    from datetime import UTC, datetime

    from engineering.test.run_workspace_world import flow_definition
    from shared import agents_store
    from shared.engineering_runs_scope import engineering_runs_workspace

    definition = {**flow_definition(), 'name': f'Fix the {place.word} bugs'}
    with patch.object(agents_store, 'new_workflow_id', return_value=flow(place)):
        agents_store.create_workflow(agents_store.require_agents_table(), definition, created_by=place.owner,
                                     username=f'{place.word} admin', now=datetime(2026, 12, 12, 9, tzinfo=UTC),
                                     workspace=engineering_runs_workspace())


def _seed_automation(place: Place) -> None:
    """The place's Bug fixer (the bundle's automation, Run now only), set up on its connection with the bundle's flow
    and enabled, in its own library of agents."""
    from datetime import UTC, datetime

    from shared import agent_seed, agents_store
    from shared.engineering_runs_scope import engineering_runs_workspace

    table, at, workspace = agents_store.require_agents_table(), datetime(2026, 12, 12, 9, tzinfo=UTC), engineering_runs_workspace()
    with patch.object(agents_store, 'new_workflow_id', return_value=automation_flow(place)):
        agents_store.create_workflow(table, agent_seed.seeded_flow('bug-fixer'), created_by=place.owner,
                                     username=f'{place.word} admin', now=at, workspace=workspace)
    body = {**agent_seed.automation('bug-fixer')['body'], 'name': f'{place.word} bug fixer', 'enabled': True,
            'triggers': [], 'workflow_id': automation_flow(place)}
    body['engineering'] = {**body['engineering'], 'connection': connection(place), 'language': 'python'}
    with patch.object(agents_store, 'new_agent_id', return_value=automation(place)):
        agents_store.create_agent(table, agents_store.normalize_agent(body, []), created_by=place.owner, now=at,
                                  workspace=workspace)


#: The issue the place's waiting run request names (a request over MCP asks for another: the same is asked once).
REQUESTED_ISSUE: Final = 3


def _seed_run_request(place: Place) -> None:
    """The place's run request waiting for an administrator (a local assistant's Run now over MCP) of its Bug fixer."""
    from datetime import UTC, datetime

    from engineering.run_requests import NewRequest, RunRequests

    # (now: a request waits a day at most before it expires)
    RunRequests(boto3.client('dynamodb', region_name='us-east-1'), ENGINEERING_TABLE,
                lambda: datetime.now(UTC)).create(NewRequest(
        request_id=run_request(place), agent_id=automation(place), agent_name=f'{place.word} bug fixer',
        via='mcp:tok_1', requested_for=place.owner, issue=REQUESTED_ISSUE, note=f'Fix the {place.word} paging bug.'))


def _seed_knowledge(place: Place) -> None:
    """The place's knowledge pack of its repository's root (v1 approved, its docs rendered; v2 a draft) and its
    tenets (v1 accepted, v2 drafted), each naming its word."""
    from engineering.knowledge.docs import KnowledgeDocs
    from engineering.knowledge.notes import Note
    from engineering.knowledge.reduce import reduce_package
    from engineering.knowledge.store import Actor, PackStore
    from engineering.knowledge.tenets import TenetsStore
    from engineering.workspace.store import WorkspaceStore

    client = boto3.client('dynamodb', region_name='us-east-1')
    packs = PackStore(client, ENGINEERING_TABLE,
                      WorkspaceStore(boto3.client('s3', region_name='us-east-1'), ENGINEERING_BUCKET))
    understander, person = Actor('understander-0', 'agent'), Actor(place.owner, 'person', admin=True)
    for n in (1, 2):
        pack = reduce_package('.', [Note('convention', '.', f'The {place.word} code indents by {n + 1}.', (COMMIT,),
                                         'indent')])
        packs.publish(_scope_id(place), connection(place), pack, author=understander, reason='refresh',
                      built_from=COMMIT, base_version=n - 1)
        if n == 1:
            KnowledgeDocs(packs).approve(_scope_id(place), connection(place), '.', 1, person)
    tenets = TenetsStore(client, ENGINEERING_TABLE)
    for n, run_id in ((1, run(place)), (2, ended_run(place))):
        tenets.draft(_scope_id(place), connection(place), {'tenets': [
            {'id': 'T1', 'title': f'{place.word.title()} fails closed', 'statement': f'Rule {n}: refuse the unknown.'}]},
            author=understander, run_id=run_id)
    tenets.accept(_scope_id(place), connection(place), 1, person)


#: The flow of the place's weekly Learn record, and its week.
LEARN_WEEK: Final = '2026-W50'


def learn_flow(place: Place) -> str:
    return f'flow-{place.word}'


def _seed_learn(place: Place) -> None:
    """The place's cross-run Learn record of its flow's week (``ws/<scope>/learn/<flow>/<week>/v1.json``)."""
    record = {'flow': learn_flow(place), 'week': LEARN_WEEK, 'analysis': f'The {place.word} runs stalled on paging.',
              'proposals': [], 'model_text': ['analysis']}
    WriteOnceObjects(boto3.client('s3', region_name='us-east-1'), ENGINEERING_BUCKET).put(
        f'ws/{_scope_id(place)}/learn/{learn_flow(place)}/{LEARN_WEEK}/v1.json', json.dumps(record).encode())


def _seed_deployment_settings(agents: Any) -> None:
    """The deployment's scope-free engineering settings (``SETTINGS#engineering``): its Kiro key's state, its Fable
    switch and its roles' model choices, each last set by the deployment's admin (naming its word)."""
    from engineering import judgement_fable
    from engineering.settings import ROLE_MODELS_KEY
    from shared import engineering_kiro_key as kiro_key

    by, at = f'{DEPLOYMENT.word} admin', DEPLOYMENT.time
    agents.put_item(Item={'pk': setting_partition('engineering', None), 'sk': kiro_key.KEY_SK, 'set': True, 'last4': 'dw42',
                          'stored_at': at, 'stored_by': by})
    agents.put_item(Item={'pk': setting_partition('engineering', None), 'sk': judgement_fable.SETTING_SK, 'on': True, 'by': by,
                          'at': at})
    agents.put_item(Item={**ROLE_MODELS_KEY, f'model:{ROLE}': 'sonnet', f'at:{ROLE}': at, f'by:{ROLE}': by})
    for side in ('A', 'B'):
        _seed_workspace_settings(agents, PLACES[side])


def _seed_workspace_settings(agents: Any, place: Place) -> None:
    """A workspace's own Fable switch and roles' model choices (8.00.00: ``WS#{ws}#SETTINGS#engineering``, its
    registry row beside them), each last set by its admin (naming its word)."""
    from engineering import judgement_fable
    from engineering.settings import ROLE_MODELS_KEY
    from shared.engineering_settings_rows import registry_entry, setting_key
    from shared.ws_repo import WorkspaceScope

    scope, by, at = WorkspaceScope(str(place.ws)), f'{place.word} admin', place.time
    agents.put_item(Item={**setting_key('engineering', judgement_fable.SETTING_SK, scope), 'on': True, 'by': by,
                          'at': at})
    agents.put_item(Item={**setting_key('engineering', ROLE_MODELS_KEY['sk'], scope), f'model:{ROLE}': 'haiku',
                          f'at:{ROLE}': at, f'by:{ROLE}': by})
    agents.put_item(Item={**registry_entry('engineering', scope, at)['Update']['Key'], 'created_at': at})


DEPLOYMENT: Final = PLACES['deployment']


def _seed_kiro_key(agents: Any, place: Place) -> None:
    """A workspace's own Kiro key's state (8.00.00, W5b: in its own ``WS#{ws}#SETTINGS#engineering``, through the
    key's own view, shared/engineering_settings_view.py), stored by its admin (naming its word)."""
    from shared import engineering_kiro_key as kiro_key
    from shared.engineering_settings_view import settings_view

    with _in(place):
        view = settings_view(agents)
        view.put_item(Item={'pk': view.partition, 'sk': kiro_key.KEY_SK, 'set': True, 'last4': 'ws42',
                            'stored_at': place.time, 'stored_by': f'{place.word} admin'})


def _seed_ways_of_working(aggregates: Any) -> None:
    """Each place's admin works AI-driven (a person's own row, the same in every place: a docs publish pushes only
    for them)."""
    from shared.ai_mode import ai_mode_key

    for side in _SEEDED:
        aggregates.put_item(Item={**ai_mode_key(PLACES[side].owner), 'mode': 'ai_driven'})


#: The role whose skill every place keeps, on its own connection.
ROLE: Final = 'fixer'


def _seed_skills(place: Place) -> None:
    """The place's Fixer skill on its connection: v1 and v2 accepted (v2 current), v3 proposed, each naming its word."""
    from engineering.knowledge.store import Actor
    from engineering.skills.model import Reason
    from engineering.skills.store import SkillRef
    from engineering.skills.test.fixtures import content

    store = _skills()
    person = Actor(place.owner, 'person', admin=True)
    base = None
    for n in (1, 2, 3):
        proposed = store.propose_version(
            _scope_id(place), connection(place), ROLE,
            content(instructions=f'Fix the {place.word} bug the task names, version {n}.'), proposer=person,
            base=base, reason=Reason(comment=f'The {place.word} Fixer, version {n}.'))
        if n < 3:
            store.accept_version(_scope_id(place), connection(place), ROLE, proposed.version.version, person)
            base = SkillRef(connection(place), proposed.version.version)


def _skills() -> Any:
    from engineering.skills.store import SkillStore

    return SkillStore(boto3.client('dynamodb', region_name='us-east-1'), ENGINEERING_TABLE)


def _connection_store(agents: Any, key: str) -> Any:
    from engineering.connectors.connections import ConnectionStore

    return ConnectionStore(agents, lambda: boto3.client('ssm', region_name='us-east-1'), PARAMETER_PREFIX, key,
                           lambda _connection: [])


#: The function that configures the GitHub Issues source (voc-engineering-issues-config), as the agents API names it.
ISSUES_CONFIG_FUNCTION: Final = 'voc-engineering-issues-config'
#: The Kiro API key's one parameter (the deployment's: its name holds no workspace).
KIRO_KEY_PARAMETER: Final = '/voc/engineering-kiro/key'


def _readiness_clients(stack: ExitStack, agents_handler: Any) -> None:
    """The readiness checks' control-plane clients moto does not serve: Bedrock's (every model available) and
    Service Quotas' (no quota listed)."""
    bedrock = MagicMock(name='bedrock-control')
    bedrock.get_foundation_model_availability.return_value = {
        'agreementAvailability': {'status': 'AVAILABLE'}, 'authorizationStatus': 'AUTHORIZED',
        'entitlementAvailability': 'AVAILABLE', 'regionAvailability': 'AVAILABLE'}
    quotas = MagicMock(name='service-quotas')
    quotas.list_service_quotas.return_value = {'Quotas': []}
    stack.enter_context(patch.object(agents_handler, '_bedrock_control_client', return_value=bedrock))
    stack.enter_context(patch.object(agents_handler, '_service_quotas_client', return_value=quotas))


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
    'start_run': lambda payload: {'run_id': payload['run_id'], 'status': 'active'},
    'ask_reactions': lambda _payload: {'status': 'asked'},
    'list_kiro_models': lambda _payload: {'status': 'started'},
    'publish_docs': lambda payload: {'status': 'opened', 'kind': payload['kind'], 'version': 1, 'draft': False,
                                     'pr': {'url': 'https://github.com/example-org/pull/7', 'number': 7,
                                            'branch': f"voc-agent/docs-{payload['kind']}-v1"}},
    **CURATION_START_ANSWERS,
}


def _issues_source(stack: ExitStack, agents_handler: Any) -> MagicMock:
    """The GitHub Issues settings function, a double answering the source of the place a request names (8.00.00,
    engineering/connectors/issues_config.py): a workspace's own (``workspace_id``, its credentials parameter), the
    deployment's (the shared API-credentials secret) when it names none, each reading its place's repository. Its call
    is ``issues(function, request)``, so check 4 reads the request as the call's payload."""
    from shared.engineering_agents import ISSUES_CONFIG_FUNCTION_ENV

    by_ws = {place.ws: repository(place) for place in (PLACES[side] for side in _SEEDED)}

    def answer(_function: str, request: dict[str, Any]) -> dict[str, Any]:
        named = by_ws[request.get('workspace_id')]
        return {'repos': [named], 'repos_managed': [named], 'github_app_id': '', 'sign_in': 'token',
                'token_set': True, 'schedule_enabled': True}

    issues = MagicMock(name='issues', side_effect=answer)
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
            'ENGINEERING_PARAMETER_KEY': key, 'ENGINEERING_BOARD_FUNCTION': 'voc-engineering-board',
            'ENGINEERING_KIRO_KEY_PARAMETER': KIRO_KEY_PARAMETER, **GITHUB_ENV})
        agents_handler._ssm_client.cache_clear()
        stack.callback(agents_handler._ssm_client.cache_clear)
        stack.enter_context(patch.object(agents_handler, 'get_dynamodb_resource', return_value=resource))
        github = github_world(stack, agents, key)
        start = MagicMock(name='start')
        start.invoke.side_effect = invoking(github, _engineering_function)
        bus = MagicMock(name='bus')
        bus.put_events.return_value = {'FailedEntryCount': 0, 'Entries': [{'EventId': 'event-1'}]}
        for target, value in (('shared.aws.get_lambda_client', start), ('shared.aws.get_eventbridge_client', bus),
                              ('agents_handler._start_client', start),
                              ('shared.agents_engineering_kiro_routes._start_client', start),
                              ('shared.agents_engineering_knowledge_routes._start_client', start),
                              ('shared.agents_engineering_run_routes._start_client', start),
                              ('shared.agents_engineering_caps_routes._start_client', start),
                              ('shared.agents_engineering_learn_routes._start_client', start)):
            stack.enter_context(patch(target, return_value=value))
        stack.enter_context(patch('shared.engineering_agent_runs.new_run_id', return_value=CHILD_RUN))
        issues = _issues_source(stack, agents_handler)
        _readiness_clients(stack, agents_handler)
        store = _connection_store(agents, key)
        for side in _SEEDED:
            with _in(PLACES[side]):
                _seed(PLACES[side], store)
        for side in ('A', 'B'):
            _seed_kiro_key(agents, PLACES[side])
        _seed_deployment_settings(agents)
        _seed_ways_of_working(aggregates)
        yield _engineering_world_of(_caller(agents_handler, lambda_context),
                                    {'cognito': cognito, 'start': start, 'bus': bus, 'issues': issues,
                                     'github': github})


def _engineering_world_of(call: Callable[..., tuple[int, Any]], doubles: dict[str, MagicMock]) -> World:
    """The world, B's and the deployment's fixed-shape engineering ids among their values (``fixed_ids``)."""
    world = _world(call, doubles)
    world.b_values |= fixed_ids(PLACES['B'])
    world.deployment_values |= fixed_ids(PLACES['deployment'])
    return world


# ── the cases ──

_HANDLER: Final = HANDLER
_CONNECTION: Final[dict[str, Getter]] = {'connection_id': connection}
_REPOSITORY: Final[dict[str, Getter]] = {**_CONNECTION, 'repository': repository}


def _points() -> tuple[str, ...]:
    from engineering.connectors.attestations import POINTS

    return tuple(POINTS)


def _template_version() -> int:
    """The Fixer's bundled template's version (the bundle's, the same in every place)."""
    from engineering.skills.templates import bundled

    template = bundled().skill(ROLE)
    if template is None:
        raise LookupError(f'the bundle holds no {ROLE} template')
    return template.version


_POINTS: Final = _points()

# The skills: the place's Fixer on its own connection (v1, v2 current, v3 proposed), read and changed through the
# connection's scope (``?connection=``); the role and the version numbers are every place's alike.
_SKILLS: Final = '/agents/engineering/skills/<role>'
_IN_SCOPE: Final = {'connection': '{connection_id}'}
_SKILL_ROLE: Final = {'role': ROLE}
_ROLE_LITERALS: Final = {ROLE: 'a role of the bundle'}
#: The skills' answers name the scope they were asked about, the connection id the request sent.
_NAMES_ITS_SCOPE: Final = "a skills answer names the scope it read, the connection id it was asked about (a view)"


def _skill(version: int | None = None, *, echoes: bool = False, **fields: Any) -> RouteCase:
    """A skills route's case on the place's connection; ``version``: the version path parameter, a number every place
    has alike (the connection tells the scopes apart); ``echoes``: a read that answers an unknown scope's (empty)
    skills, naming the connection it was asked about, so B's connection is answered inside A as an unknown one is."""
    shared: dict[str, str] = dict(_SKILL_ROLE)
    literals = {**_ROLE_LITERALS, **fields.pop('literals', {})}
    if version is not None:
        shared['version'] = str(version)
        literals.setdefault(str(version), 'a version number, every scope numbers its own alike')
    if echoes:
        fields.update(echoes_its_ids=_NAMES_ITS_SCOPE, refused_status=200)
    return _case(dict(_CONNECTION), shared=shared, query=_IN_SCOPE, literals=literals, **fields)


_GAINED: Final = {'before': 0.5, 'after': 1.0, 'cases': ['slug-cut-bug'], 'passed': True,
                  'reasons': ['slug-cut-bug gained'], 'failure_case': 'slug-cut-bug'}
_GAINED_LITERALS: Final = {'0.5': 'the rate before', '1.0': 'the rate after', 'slug-cut-bug': 'a benchmark case',
                           'slug-cut-bug gained': "the benchmark's reason"}
_SKILL_CASES: Final[dict[tuple[str, str], RouteCase]] = {
    (_HANDLER, 'GET /agents/engineering/skills'): _case(
        no_ids="the header's workspace's skills", query={'connection': ''},
        literals={'': 'the shared scope (no connection)'}),
    (_HANDLER, f'GET {_SKILLS}/versions'): _skill(echoes=True),
    (_HANDLER, f'GET {_SKILLS}/versions/<version>'): _skill(2),
    (_HANDLER, f'POST {_SKILLS}/versions'): _skill(
        body={'base_version': 2, 'instructions': 'Fix it with a test.', 'summary': 'Ask for a test',
              'examples': [{'situation': 'A flaky test', 'action': 'Run it again'}]}, ok_status=201, refused_status=409,
        literals={'2': 'the version the scope runs', 'Fix it with a test.': 'what the admin typed',
                  'Ask for a test': 'its summary', 'A flaky test': 'an example', 'Run it again': 'its action'}),
    (_HANDLER, f'POST {_SKILLS}/versions/<version>/accept'): _skill(
        3, body={'expected_status': 'proposed', 'expected_current': 2},
        literals={'proposed': 'a status', '2': 'the version the scope runs'}),
    (_HANDLER, f'POST {_SKILLS}/versions/<version>/reject'): _skill(
        3, body={'expected_status': 'proposed'}, literals={'proposed': 'a status'}),
    (_HANDLER, f'POST {_SKILLS}/versions/<version>/rollback'): _skill(
        1, body={'expected_current': 2}, literals={'2': 'the version the scope runs'}),
    (_HANDLER, f'POST {_SKILLS}/versions/<version>/benchmark'): _skill(
        3, body={'expected_status': 'proposed', **_GAINED},
        literals={'proposed': 'a status', **_GAINED_LITERALS}),
    (_HANDLER, f'GET {_SKILLS}/template'): _skill(echoes=True),
    (_HANDLER, f'POST {_SKILLS}/template/adopt'): _skill(
        body={'expected_current': 2, 'template_version': _template_version()}, refused_status=409,
        literals={'2': 'the version the scope runs', str(_template_version()): "the bundle's template version"}),
    (_HANDLER, 'GET /agents/engineering/scorecards/<role>'): _skill(echoes=True),
}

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

_KIRO: Final = 'agents_engineering_kiro_routes.py'
_FABLE: Final = 'agents_engineering_judgement_routes.py'
_REGISTRY: Final = 'agents_engineering_registry_routes.py'
_LEARN: Final = 'agents_engineering_learn_routes.py'
_CATALOGUE: Final = "the bundle's catalogue, the same in every place (each answer is the bundle's text)"


def _settings_cases() -> dict[tuple[str, str], RouteCase]:
    """The Kiro key, the Fable switch, the Registry, the catalogue reads, Learn, readiness, the run requests' reads,
    the spend and the flow templates."""
    kiro_key = 'ksk_' + 'a' * 40
    return {
        (_KIRO, 'GET /agents/engineering/kiro'): _case(no_ids="the header's workspace's Kiro key"),
        (_KIRO, 'PUT /agents/engineering/kiro-key'): _case(
            no_ids="the header's workspace's Kiro key", body={'key': kiro_key},
            literals={kiro_key: 'the key the admin typed'}),
        (_KIRO, 'DELETE /agents/engineering/kiro-key'): _case(no_ids="the header's workspace's Kiro key"),
        (_KIRO, 'POST /agents/engineering/kiro/refresh'): _case(
            no_ids="the header's workspace's Kiro key", body={}, ok_status=202),
        (_FABLE, 'GET /agents/engineering/judgement-fable'): _case(no_ids="the header's workspace's Fable switch"),
        (_FABLE, 'PUT /agents/engineering/judgement-fable'): _case(
            no_ids="the header's workspace's Fable switch", body={'on': False}),
        (_REGISTRY, 'GET /agents/engineering/registry'): _case(no_ids="the header's workspace's Registry"),
        (_REGISTRY, 'GET /agents/engineering/registry/<card>'): _case(
            no_ids="the role's card in the header's workspace", shared={'card': ROLE}, literals=_ROLE_LITERALS),
        (_REGISTRY, 'PUT /agents/engineering/registry/<role>/model'): _case(
            no_ids="the role's model in the header's workspace", shared=_SKILL_ROLE, body={'model': 'haiku'},
            literals={**_ROLE_LITERALS, 'haiku': 'a model choice'}),
        (_REGISTRY, 'GET /agents/engineering/gates'): _case(no_ids=_CATALOGUE),
        (_REGISTRY, 'GET /agents/engineering/gates/briefs/<brief_id>'): _case(
            no_ids=_CATALOGUE, shared={'brief_id': 'python-ts'}, literals={'python-ts': 'a gate brief of the bundle'}),
        (_REGISTRY, 'GET /agents/engineering/templates/<kind>/<template_id>/source'): _case(
            no_ids=_CATALOGUE, shared={'kind': 'flow', 'template_id': 'understand-repository'},
            literals={'flow': 'a template kind', 'understand-repository': 'a flow template of the bundle'}),
        (_REGISTRY, 'GET /agents/engineering/skill-library'): _case(no_ids=_CATALOGUE),
        (_REGISTRY, 'GET /agents/engineering/skill-library/<name>'): _case(
            no_ids=_CATALOGUE, shared={'name': 'anti-slop'}, literals={'anti-slop': 'a skill of the library'}),
        (_REGISTRY, 'GET /agents/engineering/assertions'): _case(no_ids=_CATALOGUE),
        (_LEARN, 'GET /agents/engineering/learn'): _case(
            {'flow': learn_flow}, query={'flow': '{flow}', 'week': LEARN_WEEK},
            literals={LEARN_WEEK: 'the ISO week asked about'}),
        (_HANDLER, 'GET /agents/engineering/readiness'): _case(
            no_ids="the header's workspace's readiness for a flow template of the bundle",
            query={'flow': 'understand-repository'},
            literals={'understand-repository': 'a flow template of the bundle'}),
        (_HANDLER, 'GET /agents/engineering/requests'): _case(no_ids="the header's workspace's run requests"),
        (_HANDLER, 'POST /agents/engineering/requests/<request_id>/decline'): _case(
            {'request_id': run_request}, body={}),
        (_HANDLER, 'POST /agents/engineering/requests/<request_id>/confirm'): _case(
            {'request_id': run_request}, body={}, ok_status=202),
        # (the MCP tool engineering_run_request's alone: sent as the global MCP server sends it, whose call carries no
        # group, so without a workspace the minter's admin check is that server's, api/mcp_global_handler.py
        # _minter_still_admin, and the route admits the call for its one operation)
        (_HANDLER, 'POST /agents/engineering/requests'): _case(
            {'agent_id': automation}, body={'agent_id': '{agent_id}', 'issue': 7, 'note': 'The paging one.'},
            ok_status=202, delegated_op='run_request', deployment_admins_without_a_workspace=False,
            literals={'7': 'an issue number of the repository (not the waiting request\'s)',
                      'The paging one.': 'what the local assistant wrote'}),
        (_REGISTRY, 'POST /agents/engineering/registry/cards'): _case(
            {'connection_id': connection},
            body={'from_skill': {'role': ROLE, 'connection': '{connection_id}', 'version': 2}, 'slug': 'careful',
                  'purpose': 'A careful fixer.'}, ok_status=201,
            literals={**_ROLE_LITERALS, '2': "an accepted version of the connection's skill", 'careful': "the card's slug",
                      'A careful fixer.': 'what the admin typed'}),
        (_REGISTRY, 'GET /workflows/<workflow_id>/expanded'): _case({'workflow_id': flow}),
        (_HANDLER, 'GET /agents/engineering/requests/automations'): _case(
            no_ids="the header's workspace's engineering automations"),
        (_HANDLER, 'GET /agents/engineering/spend'): _case(
            no_ids="the header's workspace's spend this month", query={'month': '2026-12'},
            literals={'2026-12': 'the month asked about'}),
        (_HANDLER, 'GET /workflows/templates'): _case(no_ids="the bundle's flow templates, in the header's workspace"),
    }


_SETTINGS_CASES: Final = _settings_cases()

# The knowledge flows: each place's root package pack (v1 approved, v2 a draft) and tenets (v1 accepted, v2
# drafted) on its connection; the package (the root, ``=2E``) and the version numbers are every place's alike.
_KNOWLEDGE_FILE: Final = 'agents_engineering_knowledge_routes.py'
_PACK: Final = '/agents/engineering/knowledge/<connection_id>/<package>/versions/<version>'
_TENETS: Final = '/agents/engineering/tenets/<connection_id>'
_ROOT: Final = {'package': '=2E'}
_NUMBERS: Final = {'1': 'a version number, every connection numbers its own alike', '2': 'the same'}


def _knowledge(version: int | None = None, *, root: bool = False, echoes: bool = False, **fields: Any) -> RouteCase:
    """A knowledge route's case on the place's connection; ``echoes``: a read that answers an unknown connection's
    (empty) pack or tenets, naming the connection it was asked about."""
    shared = {**(_ROOT if root else {}), **({'version': str(version)} if version is not None else {})}
    literals = {**_NUMBERS, '=2E': "the repository's root package", **fields.pop('literals', {})}
    if echoes:
        fields.update(echoes_its_ids=_NAMES_ITS_CONNECTION, refused_status=200)
    return _case(dict(_CONNECTION), shared=shared, literals=literals, **fields)


_NAMES_ITS_CONNECTION: Final = 'a knowledge answer names the connection it read, the id it was asked about (a view)'
_KNOWLEDGE_CASES: Final[dict[tuple[str, str], RouteCase]] = {
    (_KNOWLEDGE_FILE, 'GET /agents/engineering/knowledge/<connection_id>'): _knowledge(echoes=True),
    (_KNOWLEDGE_FILE, f'GET {_PACK}'): _knowledge(1, root=True),
    (_KNOWLEDGE_FILE, f'POST {_PACK}/approve'): _knowledge(2, root=True, body={}),
    (_KNOWLEDGE_FILE, f'POST {_PACK}/reject'): _knowledge(
        2, root=True, body={'reason': 'Too vague.'}, literals={'Too vague.': 'what the admin typed'}),
    (_KNOWLEDGE_FILE, f'GET {_TENETS}'): _knowledge(echoes=True),
    (_KNOWLEDGE_FILE, f'GET {_TENETS}/versions/<version>'): _knowledge(1),
    (_KNOWLEDGE_FILE, f'POST {_TENETS}/versions/<version>/accept'): _knowledge(2, body={'expected_accepted': 1}),
    (_KNOWLEDGE_FILE, f'POST {_TENETS}/versions/<version>/reject'): _knowledge(2, body={'expected_accepted': 1}),
    (_KNOWLEDGE_FILE, 'GET /agents/engineering/docs/<connection_id>/preview'): _knowledge(
        query={'kind': 'knowledge'}, literals={'knowledge': 'a kind of docs'}),
    (_KNOWLEDGE_FILE, 'POST /agents/engineering/docs/<connection_id>/publish'): _knowledge(
        body={'kind': 'knowledge', 'digest': 'a' * 64}, ok_status=202,
        literals={'knowledge': 'a kind of docs', 'a' * 64: "the preview's digest (the broker holds it to the "
                                                         "approval's: its double opens the pull request)"}),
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
    (_HANDLER, 'GET /agents/engineering/github-apps'): _case(no_ids="the header's workspace's GitHub Apps"),
    (_HANDLER, 'POST /agents/engineering/runs'): _case(
        {'workflow_id': flow, 'connection_id': connection},
        body={'workflow_id': '{workflow_id}', 'connection': '{connection_id}', 'commit': COMMIT,
              'language': 'python', 'goal': 'Fix the paging bug'}, ok_status=202, refused_status=400,
        literals={COMMIT: 'a commit of the repository (an object id, the same in every place)',
                  'python': "the repository's language", 'Fix the paging bug': 'what the admin typed'}),
    **_RUN_CASES,
    **_SKILL_CASES,
    **bench_cases(connection),
    **_SETTINGS_CASES,
    **_KNOWLEDGE_CASES,
    **GITHUB_CASES,
    **curation_cases(connection, run, learn_flow),
}

#: The world of each file (every engineering router runs under the agents API).
ENGINEERING_WORLDS: Final[dict[str, Callable[[Any], Any]]] = dict.fromkeys(
    {file for file, _route in ENGINEERING_CASES}, engineering_world)

#: The routes whose check 4 (inside A) shows a leak across workspaces, reported and open: test_cross_workspace_
#: case_tables.py runs that check as a strict expected failure, so it fails the day the leak is fixed (drop the entry).
KNOWN_LEAKS: Final[dict[tuple[str, str], str]] = {
}

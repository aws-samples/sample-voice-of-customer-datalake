"""The voice sessions in a workspace, behind the seam (docs/multi-workspace.md, "3h, the switch"; 3h-S3c, the voice).

The persona's four voice-session routes, the product interview's four and the month's usage take the request's scope
(api/projects_handler.py ``VOICE_ROUTES``): the persona, the project's name, the evidence pack (read with the caller's
category scope in the workspace), the product interview's form values and its room among the sources, the listing
pointer (``WS#{ws}#PROJECT#{id}`` / ``VOICE#{session}``), the left-sessions sweep and the transcript's assist job (its
row and its event) are the workspace's, and the job saves the transcript there (a ``persona_interview`` document, or a
product source under ``ws/{ws}/``). The session row stays in its own partition (``VOICE#{session}``, where the relay's
IAM holds it), now naming its ``workspace_id``, which a read checks against the scope. The month's budget, the live
set and a person's day and minute counters stay the deployment's: one runtime, one bill. The scratch files (the
evidence and the transcript parts) are the workspace's, under ``ws/{ws}/scratch/voice/<session>/``, which the row
names (``evidence_prefix``), so the workspace's delete reaches them (the owner's "Fix it first", 12-13). Ending
another person's session takes the workspace's admin role in a workspace, never the deployment's ``admins``. Until
the flip (3h-S12) ``RESOLVE`` is off, so every session is the deployment's, exactly as before (pinned below).

The cases build on test_product_routes_workspace.py's world (A, B and the deployment, each with a project, a ready
source and a product context naming its scope), and add a persona in each project, voc-feedback, voc-jobs and the
assist worker's recorded invokes.
"""
from __future__ import annotations

import itertools
import json
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, Final, NamedTuple
from unittest.mock import MagicMock, patch

import pytest
from botocore.credentials import Credentials
from moto_helpers import pk_sk_table
from test_jobs_workspace import NO_WORKSPACE, OUTSIDERS, WS_NONE, JobWorld
from test_product_routes_workspace import BEA, BUCKET, ED, P_A, P_B, P_DEP, VI, WS_A, WS_B, World, _pk
from test_product_routes_workspace import DEPLOYMENT_ADMIN as DAN
from test_product_routes_workspace import world as product_world
from workspace_route_cases import (
    Answer,
    assert_an_outsider_gets_no_workspace,
    assert_another_workspaces_member_gets_a_missing_projects_404,
    call,
    the_one_invoke,
)

import projects_handler
from shared import (
    assist_jobs,
    category_gate,
    persona_grounding,
    product_sources,
    project_request_scope,
    request_workspace,
    voice_session_routes,
    voice_sessions,
    voice_subjects,
    voice_transcripts,
)
from shared.test.moto_tables import create_feedback_table_by_date_and_id
from shared.voice_sessions import Stores
from shared.ws_repo import WorkspaceScope

#: test_product_routes_workspace.py's world (the seam on), under the name this file's own ``world`` builds on.
products = product_world

VOICE_ENV: Final = json.dumps({
    'runtime_arn': 'arn:aws:bedrock-agentcore:us-west-2:111111111111:runtime/voc_persona_voice-X',
    'model_id': 'amazon.nova-2-5-sonic', 'monthly_minutes': 300, 'session_minutes': 15, 'max_concurrent': 8})
PERSONA: Final = 'persona_1'
#: Each scope: its workspace id (None the deployment's), the word its rows hold, its project.
SCOPES: Final[dict[str, tuple[str | None, str, str]]] = {
    'A': (WS_A, 'alderbrook', P_A), 'B': (WS_B, 'bramblewood', P_B), 'deployment': (None, 'deployment', P_DEP)}
#: A's admin, added to A's members by this world (the product world's A has an editor and a viewer only).
ADA: Final = {'sub': 'sub-ada', 'cognito:username': 'ada', 'cognito:groups': 'users'}
NO_SESSION: Final = (404, {'success': False, 'error': 'Voice session not found'})
_PERSONA_PATH: Final = f'/personas/{PERSONA}/voice-sessions'
_PRODUCT_PATH: Final = '/product-interview/voice-sessions'
#: The session id a session route's path names unless a case gives one (a session that exists nowhere).
NO_SID: Final = 'sess-none'


class Route(NamedTuple):
    """A threaded voice route: its method, template, path after the project (``NO_SID`` for a session) and body."""

    method: str
    template: str
    rest: str
    body: dict | None


_PT = '/projects/<project_id>/personas/<persona_id>/voice-sessions'
_IT = '/projects/<project_id>/product-interview/voice-sessions'
#: Each threaded project voice route (projects_handler.VOICE_ROUTES but the month's usage) by a short id.
ROUTES: Final[dict[str, Route]] = {
    'persona-offer': Route('GET', _PT, _PERSONA_PATH, None),
    'persona-start': Route('POST', _PT, _PERSONA_PATH, {'consent': True}),
    'persona-status': Route('GET', f'{_PT}/<session_id>', f'{_PERSONA_PATH}/{NO_SID}', None),
    'persona-end': Route('POST', f'{_PT}/<session_id>/end', f'{_PERSONA_PATH}/{NO_SID}/end', None),
    'product-offer': Route('GET', _IT, _PRODUCT_PATH, None),
    'product-start': Route('POST', _IT, _PRODUCT_PATH, {'consent': True}),
    'product-status': Route('GET', f'{_IT}/<session_id>', f'{_PRODUCT_PATH}/{NO_SID}', None),
    'product-end': Route('POST', f'{_IT}/<session_id>/end', f'{_PRODUCT_PATH}/{NO_SID}/end', None),
}
#: What an outsider's call never reaches: the project gate's read and the voice stores.
NEVER_READ: Final = ((projects_handler.project_gate, 'read_gate_meta'), (voice_session_routes, '_stores'))
USAGE: Final = ('GET', '/projects/voice/usage')
#: The GETs that write (an offer saves the caller's left sessions, a state read ends a URL never used and saves an
#: ended one): from the table, never the warm cache.
GETS_THAT_WRITE: Final = frozenset({(ROUTES[name].method, ROUTES[name].template) for name in (
    'persona-offer', 'persona-status', 'product-offer', 'product-status')})


class VoiceWorld(JobWorld):
    """test_jobs_workspace.py's world (the product world, voc-jobs, the recorded invokes; here the assist worker's)
    with a persona per project, voc-feedback and the relay's stop."""

    def __init__(self, world: World, jobs: Any, invoke: MagicMock, stop: MagicMock) -> None:
        super().__init__(world, jobs, invoke)
        self.stop = stop

    def session(self, sid: str) -> dict | None:
        return self.world.projects.get_item(Key=voice_sessions.session_key(sid), ConsistentRead=True).get('Item')

    def state(self) -> tuple[Any, ...]:
        return (*self.world.state(), self.job_rows())


@pytest.fixture
def world(products: World, monkeypatch: pytest.MonkeyPatch) -> VoiceWorld:
    monkeypatch.setenv('VOICE_PERSONAS', VOICE_ENV)
    monkeypatch.setenv('AWS_REGION', 'us-west-2')
    for ws, word, project_id in SCOPES.values():
        products.projects.put_item(Item={
            'pk': _pk(ws, project_id), 'sk': f'PERSONA#{PERSONA}', 'persona_id': PERSONA, 'name': f'{word} persona',
            'tagline': f'{word} tagline', 'created_at': '2026-11-28T09:00:00+00:00'})
    feedback = create_feedback_table_by_date_and_id('feedback')
    jobs = pk_sk_table('jobs')
    ids = itertools.count(1)
    credentials = Credentials('AKIDEXAMPLE', 'secret', 'token').get_frozen_credentials()
    stores = Stores(projects=products.projects, aggregates=products.aggregates, feedback=feedback, s3=products.s3,
                    bucket=BUCKET, credentials=lambda: credentials, new_id=lambda: f'sess-{next(ids):04d}')
    invoke = MagicMock(name='invoke_lambda_async')
    monkeypatch.setattr(voice_session_routes, '_stores', lambda: stores)
    monkeypatch.setattr(voice_session_routes, 'get_aggregates_table', lambda: products.aggregates)
    monkeypatch.setattr(assist_jobs, 'invoke_lambda_async', invoke)
    monkeypatch.setattr(assist_jobs, 'get_jobs_table', lambda: jobs)
    monkeypatch.setattr(projects_handler, 'get_jobs_table', lambda: jobs)
    stop = MagicMock(name='get_agentcore_client')
    monkeypatch.setattr(voice_sessions, 'get_agentcore_client', stop)
    return VoiceWorld(products, jobs, invoke, stop)


def _call(world: VoiceWorld, name: str, claims: dict = ED, *, project_id: str = P_A, ws: str | None = WS_A,
          sid: str = NO_SID) -> Answer:
    """``name`` on ``project_id`` as ``claims`` in ``ws`` (A's editor on A's project by default), naming ``sid``."""
    route = ROUTES[name]
    return call(world, route._replace(rest=route.rest.replace(NO_SID, sid)), claims, project_id, ws)


def _usage(world: VoiceWorld, claims: dict, ws: str | None) -> tuple[int, Any]:
    return world(USAGE[0], USAGE[1], claims, ws=ws)


def _start(world: VoiceWorld, kind: str = 'persona', claims: dict = ED, *, project_id: str = P_A,
           ws: str | None = WS_A) -> str:
    """A session started by ``claims`` on ``project_id`` in ``ws``: its id."""
    status, answer = _call(world, f'{kind}-start', claims, project_id=project_id, ws=ws)
    assert status == 201, answer
    return str(answer['session_id'])


def _ended(world: VoiceWorld, sid: str) -> None:
    """The relay's end of a session (``live -> ended``), as it writes it: its last usage record first (8.00.00,
    ``usage_final``, which the transcript job waits for)."""
    world.world.projects.update_item(Key=voice_sessions.session_key(sid), UpdateExpression='SET #s = :e, #f = :f',
                                     ExpressionAttributeNames={'#s': 'status', '#f': voice_transcripts.USAGE_FINAL_FIELD},
                                     ExpressionAttributeValues={':e': voice_sessions.STATUS_ENDED,
                                                                ':f': '2026-11-21T11:00:00+00:00'})


def _member(ws: str, sub: str, role: str) -> None:
    """``sub`` a ``role`` member of ``ws``."""
    request_workspace.cached_table().put_item(Item={'pk': f'WS#{ws}', 'sk': f'MEMBER#{sub}', 'role': role})


def _project_member(world: VoiceWorld, ws: str, project_id: str, sub: str, role: str) -> None:
    world.world.projects.update_item(
        Key={'pk': _pk(ws, project_id), 'sk': 'META'}, UpdateExpression='SET members.#sub = :member',
        ExpressionAttributeNames={'#sub': sub},
        ExpressionAttributeValues={':member': {'role': role, 'username': sub.removeprefix('sub-')}})


@contextmanager
def _nothing_changes(world: VoiceWorld) -> Generator[None, None, None]:
    """No row, counter, object or job anywhere changes and no worker is invoked."""
    before = world.state()
    yield
    assert world.state() == before
    world.invoke.assert_not_called()


def _rows_outside(world: VoiceWorld, ws: str) -> list[dict]:
    """The project rows of every scope but ``ws``'s (the session rows' own partitions aside)."""
    return [row for row in world.world.rows()
            if not row['pk'].startswith((f'WS#{ws}#', voice_sessions.SESSION_PREFIX))]


def _evidence(world: VoiceWorld, sid: str) -> dict:
    row = world.session(sid)
    assert row is not None
    body = world.world.s3.get_object(Bucket=BUCKET, Key=voice_sessions.evidence_key(voice_sessions.prefix_of(row)))['Body'].read()
    return json.loads(body)


def _the_one_job(world: VoiceWorld) -> tuple[dict, dict]:
    """The one assist job started: its row and its worker's event."""
    [row] = world.job_rows()
    return row, the_one_invoke(world)[1]


def _transcript(world: VoiceWorld, sid: str, persona_says: str) -> None:
    """The relay's one transcript part for ``sid`` and its count on the session row."""
    part = {'session_id': sid, 'turns': [{'role': 'user', 'text': 'What slows you down?'},
                                         {'role': 'assistant', 'text': persona_says}]}
    row = world.session(sid)
    assert row is not None
    world.world.s3.put_object(Bucket=BUCKET, Key=voice_sessions.transcript_key(voice_sessions.prefix_of(row), 1),
                              Body=json.dumps(part).encode())
    world.world.projects.update_item(Key=voice_sessions.session_key(sid), UpdateExpression='SET transcript_parts = :one',
                                     ExpressionAttributeValues={':one': 1})


# ── Which routes move ─────────────────────────────────────────────────────────────────────────────────────────────

def test_every_threaded_voice_route_has_its_isolation_case():
    family = {(route.method, route.template) for route in ROUTES.values()} | {USAGE}
    assert family == projects_handler.VOICE_ROUTES
    assert projects_handler.VOICE_ROUTES <= projects_handler.THREADED_ROUTES
    assert projects_handler.VOICE_ROUTES.isdisjoint(projects_handler.NOT_YET)
    assert projects_handler.THREADED_FAMILIES['test_voice_routes_workspace.py'] == projects_handler.VOICE_ROUTES


def test_the_voice_gets_that_write_resolve_from_the_table():
    assert GETS_THAT_WRITE <= projects_handler._FRESH_READS
    assert USAGE not in projects_handler._FRESH_READS


def test_the_transcript_job_runs_in_its_jobs_workspace():
    work = projects_handler.ASSIST_WORK[voice_session_routes.ASSIST_VOICE_FINALIZE]
    assert (work.in_scope, work.per_workspace) == (True, True)


# ── Isolation: the one 404, before any read ──────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
@pytest.mark.parametrize('name', sorted(ROUTES))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_and_nothing_is_touched(world, name, outsider):
    assert_an_outsider_gets_no_workspace(NEVER_READ, world, ROUTES[name], outsider)


@pytest.mark.parametrize('outsider', sorted(OUTSIDERS))
def test_a_caller_outside_the_workspace_gets_the_404_of_no_workspace_for_the_month(world, outsider):
    claims, ws = OUTSIDERS[outsider]
    with _nothing_changes(world), patch.object(voice_session_routes, '_stores', side_effect=AssertionError('stores')):
        assert [_usage(world, claims, each) for each in (ws, WS_NONE)] == [NO_WORKSPACE, NO_WORKSPACE]


@pytest.mark.parametrize('name', sorted(ROUTES))
def test_another_workspaces_member_gets_a_missing_projects_404(world, name):
    """B's admin, in B, addressing A's project: what a project id that exists nowhere gets, nothing changed."""
    assert_another_workspaces_member_gets_a_missing_projects_404(world, ROUTES[name])


@pytest.mark.parametrize('kind', ['persona', 'product'])
@pytest.mark.parametrize('action', ['status', 'end'])
def test_another_workspaces_session_named_in_a_is_answered_as_one_that_exists_nowhere(world, kind, action):
    """B's session (started by B's admin in B), named under A's project by A's editor: the 404 of an unknown session
    id, byte for byte, and B's session is untouched."""
    sid_b = _start(world, kind, BEA, project_id=P_B, ws=WS_B)
    with _nothing_changes(world):
        refused, nowhere = (_call(world, f'{kind}-{action}', sid=sid) for sid in (sid_b, 'sess-nowhere'))
    assert (refused, nowhere) == (NO_SESSION, NO_SESSION)
    world.stop.assert_not_called()


@pytest.mark.parametrize('kind', ['persona', 'product'])
def test_the_deployments_session_named_in_a_is_answered_as_one_that_exists_nowhere(world, kind, monkeypatch):
    with monkeypatch.context() as seam:
        seam.setattr(project_request_scope, 'RESOLVE', False)
        sid_dep = _start(world, kind, DAN, project_id=P_DEP, ws=None)
    with _nothing_changes(world):
        assert _call(world, f'{kind}-status', sid=sid_dep) == NO_SESSION


def test_a_session_row_naming_another_workspace_is_answered_as_one_that_exists_nowhere(world):
    """A's pointer names the session, but its row says B (the relay's partition is one for every scope): refused as
    an unknown id, so a row is answered only in the workspace it names."""
    sid = _start(world)
    world.world.projects.update_item(Key=voice_sessions.session_key(sid), UpdateExpression='SET workspace_id = :b',
                                     ExpressionAttributeValues={':b': WS_B})
    with _nothing_changes(world):
        assert _call(world, 'persona-status', sid=sid) == NO_SESSION


def test_a_pointer_the_migration_copied_into_a_answers_its_session_whose_row_names_no_workspace(world, monkeypatch):
    """The migration into the default workspace copies the project partitions, the pointers among them, but not a
    session's own row, which names no workspace: the copied pointer decides it, so the session is answered in A as it
    was in the deployment (no row needs rewriting)."""
    with monkeypatch.context() as seam:
        seam.setattr(project_request_scope, 'RESOLVE', False)
        sid = _start(world, 'persona', DAN, project_id=P_DEP, ws=None)
    pointer = world.world.row(None, P_DEP, f'{voice_sessions.SESSION_PREFIX}{sid}')
    assert pointer is not None
    world.world.projects.put_item(Item={**pointer, 'pk': _pk(WS_A, P_A)})
    world.world.projects.update_item(Key=voice_sessions.session_key(sid), UpdateExpression='SET project_id = :a',
                                     ExpressionAttributeValues={':a': P_A})
    session = world.session(sid)
    assert session is not None
    assert 'workspace_id' not in session
    status, answer = _call(world, 'persona-status', sid=sid)
    assert (status, answer['session_id']) == (200, sid)


# ── In the workspace ─────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('kind', ['persona', 'product'])
def test_a_members_start_lists_the_session_in_their_workspaces_project(world, kind):
    """The pointer is in A's project partition, the session row names A and A's project; no project row of B or the
    deployment changes."""
    others = _rows_outside(world, WS_A)
    sid = _start(world, kind)
    pointer = world.world.row(WS_A, P_A, f'{voice_sessions.SESSION_PREFIX}{sid}')
    assert pointer is not None
    kinds = {'persona': voice_subjects.PERSONA_INTERVIEW, 'product': voice_subjects.PRODUCT_INTERVIEW}
    assert (pointer['starter_sub'], pointer['kind']) == ('sub-ed', kinds[kind])
    row = world.session(sid)
    assert row is not None
    assert (row['workspace_id'], row['project_id'], row['status']) == (WS_A, P_A, voice_sessions.STATUS_MINTED)
    assert _rows_outside(world, WS_A) == others


def test_a_persona_session_talks_as_the_workspaces_persona_with_its_evidence(world):
    """The evidence file holds A's project and A's persona, read with A's category scope; the pack is A's."""
    with patch.object(persona_grounding, 'evidence_pack', wraps=persona_grounding.evidence_pack) as pack, \
            patch.object(category_gate, 'scope_for_event', wraps=category_gate.scope_for_event) as scope:
        sid = _start(world)
    evidence = _evidence(world, sid)
    assert (evidence['project_id'], evidence['project_name'], evidence['persona']['name']) == (
        P_A, 'alderbrook', 'alderbrook persona')
    assert [entry.kwargs['workspace'] for entry in pack.call_args_list] == [WorkspaceScope(WS_A)]
    assert [entry.kwargs['context'].ws for entry in scope.call_args_list] == [WS_A]


@pytest.mark.parametrize('kind', ['persona', 'product'])
def test_a_workspaces_session_keeps_its_scratch_under_its_workspaces_prefix(world, kind):
    """The owner's "Fix it first" (12-13, voc-mp-h's S2 finding): A's session writes its evidence under
    ``ws/{A}/scratch/voice/<session>/``, tagged for the voice scratch's expiry, and the row names that prefix, so A's
    delete reaches it; nothing of it is under the deployment's ``scratch/voice/``."""
    sid = _start(world, kind)
    prefix = f'ws/{WS_A}/scratch/voice/{sid}/'
    row = world.session(sid)
    assert row is not None
    assert (row['evidence_prefix'], row['evidence_key']) == (prefix, f'{prefix}evidence.json')
    tags = world.world.s3.get_object_tagging(Bucket=BUCKET, Key=f'{prefix}evidence.json')['TagSet']
    assert tags == [{'Key': voice_sessions.SCRATCH_TAG_KEY, 'Value': voice_sessions.SCRATCH_TAG_VALUE}]
    left = world.world.s3.list_objects_v2(Bucket=BUCKET, Prefix=f'{voice_sessions.SCRATCH_PREFIX}{sid}/')
    assert left.get('KeyCount', 0) == 0


def test_a_product_interview_asks_about_the_workspaces_product(world):
    evidence = _evidence(world, _start(world, 'product'))
    assert (evidence['project_name'], evidence['known'].get('product_name')) == ('alderbrook', 'alderbrook')


def test_a_product_interview_is_refused_when_the_workspaces_project_holds_its_sources(world):
    """A holds its 20 sources (the deployment's project and B's hold one each): 400 ``too_many_sources``, before any
    counter, row or object; the offer says so."""
    for index in range(2, product_sources.MAX_DOCS_PER_PROJECT + 1):
        world.world.projects.put_item(Item={'pk': _pk(WS_A, P_A), 'sk': f'PRODUCT_DOC#d{index}', 'doc_id': f'd{index}',
                                            'status': 'ready', 'created_at': '2026-11-28T09:00:00+00:00'})
    with _nothing_changes(world):
        status, answer = _call(world, 'product-start')
    assert (status, answer.get('code')) == (400, product_sources.TOO_MANY_SOURCES_CODE)
    assert _call(world, 'product-offer')[1]['sources_full'] is True
    assert _call(world, 'product-offer', BEA, project_id=P_B, ws=WS_B)[1]['sources_full'] is False


def test_the_month_live_set_and_a_persons_counters_stay_the_deployments(world):
    """One runtime, one bill: a session in A counts in the deployment's month and its live set, and the person's day
    counter is theirs across every scope; no ``WS#`` counter is written."""
    sid = _start(world)
    row = world.session(sid)
    assert row is not None
    month = datetime.now(UTC).strftime('%Y-%m')
    assert row['usage_key'] == f'VOICEUSE#DEPLOYMENT#{month}'
    counters = {item['pk'] for item in world.world.counters()}
    assert {f'VOICEUSE#DEPLOYMENT#{month}', 'VOICEUSE#LIVE'} <= counters
    assert [pk for pk in counters if pk.startswith('WS#')] == []
    assert any(pk.startswith('VOICEDAY#sub-ed#') for pk in counters)


@pytest.mark.parametrize('kind', ['persona', 'product'])
def test_the_starters_read_of_an_ended_session_starts_its_transcript_job_in_the_workspace(world, kind):
    sid = _start(world, kind)
    _ended(world, sid)
    status, answer = _call(world, f'{kind}-status', sid=sid)
    assert (status, answer['status']) == (200, voice_sessions.STATUS_FINALIZING)
    row, event = _the_one_job(world)
    assert (row['pk'], row['job_type'], row['initiated_by']) == (
        _pk(WS_A, P_A), voice_session_routes.ASSIST_VOICE_FINALIZE, 'sub-ed')
    assert (event.get('workspace_id'), answer['job_id']) == (WS_A, row['job_id'])


def test_an_offer_saves_the_callers_left_session_of_the_workspaces_project(world):
    sid = _start(world)
    _ended(world, sid)
    assert _call(world, 'persona-offer')[0] == 200
    row, event = _the_one_job(world)
    assert (row['pk'], row['config']['session_id'], event.get('workspace_id')) == (_pk(WS_A, P_A), sid, WS_A)


def test_the_transcript_job_saves_the_persona_interview_in_the_workspace(world):
    """The worker runs the job's event: A's persona_interview document, counted in A's project; the deployment's and
    B's projects gain none; the session row says finalized with the document."""
    sid = _start(world)
    _transcript(world, sid, 'alderbrook persona answer')
    _ended(world, sid)
    _call(world, 'persona-status', sid=sid)
    others = _rows_outside(world, WS_A)
    _row, event = _the_one_job(world)
    with patch.object(voice_transcripts, 'converse', return_value='{"summary": "s", "key_quotes": []}'):
        assert assist_jobs.run(event, projects_handler.ASSIST_WORK) == {'status': assist_jobs.COMPLETED}
    session = world.session(sid)
    assert session is not None
    assert session['status'] == voice_sessions.STATUS_FINALIZED
    document = world.world.row(WS_A, P_A, f'DOC#{session["transcript_document_id"]}')
    assert document is not None
    assert (document['document_type'], 'alderbrook persona answer' in document['content']) == (
        voice_transcripts.PERSONA_INTERVIEW_TYPE, True)
    assert _rows_outside(world, WS_A) == others


def test_the_transcript_job_saves_the_product_interview_as_the_workspaces_source(world):
    sid = _start(world, 'product')
    _transcript(world, sid, 'Tell me more.')
    _ended(world, sid)
    _call(world, 'product-status', sid=sid)
    others = _rows_outside(world, WS_A)
    _row, event = _the_one_job(world)
    assert assist_jobs.run(event, projects_handler.ASSIST_WORK) == {'status': assist_jobs.COMPLETED}
    session = world.session(sid)
    assert session is not None
    source = world.world.row(WS_A, P_A, f'PRODUCT_DOC#{session["source_doc_id"]}')
    assert source is not None
    assert (source['source_kind'], source['s3_extracted_key'].startswith(f'ws/{WS_A}/')) == ('interview', True)
    assert _rows_outside(world, WS_A) == others


def test_the_workspaces_admin_ends_another_members_session(world):
    _member(WS_A, 'sub-ada', 'admin')
    sid = _start(world)
    status, answer = _call(world, 'persona-end', ADA, sid=sid)
    assert (status, answer['status']) == (202, voice_sessions.STATUS_FINALIZING)


def test_the_starters_own_end_in_a_workspace_never_asks_the_admin_bypass(world):
    """For a platform admin below admin the bypass records the elevation it uses: the starter's own End must not ask
    for it (no elevation recorded for an End that needed none, and none refused on it)."""
    sid = _start(world)
    with patch.object(voice_session_routes, 'admin_bypass', side_effect=AssertionError('the bypass was asked')):
        status, answer = _call(world, 'persona-end', sid=sid)
    assert (status, answer['status']) == (202, voice_sessions.STATUS_FINALIZING)


def test_the_deployments_admins_group_ends_no_one_elses_session_in_a_workspace(world):
    """A deployment admin who is only A's editor (and an editor of A's project) is not A's admin: refused, the session
    still minted, the relay not stopped."""
    _member(WS_A, 'sub-dan', 'editor')
    _project_member(world, WS_A, P_A, 'sub-dan', 'editor')
    sid = _start(world)
    status, _answer = _call(world, 'persona-end', DAN, sid=sid)
    assert status == 403
    session = world.session(sid)
    assert session is not None
    assert session['status'] == voice_sessions.STATUS_MINTED
    world.stop.assert_not_called()


@pytest.mark.parametrize('kind', ['persona', 'product'])
def test_a_workspace_viewer_reads_the_offer_and_starts_none(world, kind):
    with _nothing_changes(world):
        assert _call(world, f'{kind}-offer', VI)[0] == 200
        assert _call(world, f'{kind}-start', VI)[0] == 403


def test_the_month_in_a_workspace_is_the_deployments_for_the_deployments_admins_only(world):
    """A's editor gets 403; a deployment admin who is A's member reads the deployment's month, in which A's session
    is counted."""
    _member(WS_A, 'sub-dan', 'editor')
    _start(world)
    assert _usage(world, ED, WS_A)[0] == 403
    status, month = _usage(world, DAN, WS_A)
    assert (status, month['sessions']) == (200, 1)
    # (the deployment's request, with the switch off: with it on a request naming no workspace is refused, 7.308.00)
    with patch.object(project_request_scope, 'RESOLVE', False):
        assert _usage(world, DAN, None) == (status, month)


# ── The seam off: production, unchanged ──────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('kind', ['persona', 'product'])
def test_with_the_seam_off_a_session_is_the_deployments_whatever_the_header(world, monkeypatch, kind):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    sid = _start(world, kind, DAN, project_id=P_DEP, ws=WS_A)
    assert world.world.row(None, P_DEP, f'{voice_sessions.SESSION_PREFIX}{sid}') is not None
    row = world.session(sid)
    assert row is not None
    assert ('workspace_id' in row, row['project_id']) == (False, P_DEP)
    _ended(world, sid)
    _call(world, f'{kind}-status', DAN, project_id=P_DEP, ws=WS_A, sid=sid)
    job, event = _the_one_job(world)
    assert (job['pk'], 'workspace_id' in event) == (_pk(None, P_DEP), False)
    # The deployment's session keeps today's scratch place, tagged for the same expiry.
    prefix = f'{voice_sessions.SCRATCH_PREFIX}{sid}/'
    assert row['evidence_prefix'] == prefix
    tags = world.world.s3.get_object_tagging(Bucket=BUCKET, Key=f'{prefix}evidence.json')['TagSet']
    assert tags == [{'Key': voice_sessions.SCRATCH_TAG_KEY, 'Value': voice_sessions.SCRATCH_TAG_VALUE}]

"""The switch-on suite's worlds for S3 (test_cross_workspace_switch_on.py): the settings routes on the projects seam
(company and personal context, the design system, the email inbox), the room votes' facilitator routes and the
engineering agents' settings and setup, each over the switch-on places (cross_workspace_switch_on_worlds.py
``PLACES``: A, B, the deployment and UNKNOWN's ids, every caller the suite sends a member where it is one).

Every row and object a place holds names its word; the ids of a fixed shape (a design reference's, a logo's, a vote's)
are each place's own and among its fixed values (``World.b_values``, ``World.deployment_values``), so an answer, a
changed row or a double's call inside A holding one of B's or the deployment's shows.
"""
from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import ExitStack, contextmanager
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
from cross_workspace_switch_on_worlds import (
    _PLACE_NUMBER,
    DEPLOYMENT_MARK,
    PLACES,
    RAW_BUCKET,
    Place,
    _meta,
    _seed_board,
)
from cross_workspace_worlds import A_MARK, B_MARK, UNKNOWN, WS_A, WS_B, World, _caller, _config_rows, _seed_workspace
from moto import mock_aws
from moto_helpers import pk_sk_table

from shared.test.cognito_doubles import live_cognito
from shared.ws_repo import WorkspaceScope

_SIDES = ('A', 'B', 'deployment', UNKNOWN)
_NUMBER = {'A': 'a1', 'B': 'b2', 'deployment': 'd3', UNKNOWN: 'e4'}
#: Each place's design reference (``ref_`` + 12 hex), its archived one, its stored logo, and its open room vote
#: (``vs_`` + 32 hex): shapes that hold no word, each place's own.
REFERENCE = {side: f'ref_0000000000{n}' for side, n in _NUMBER.items()}
ARCHIVED = {side: f'ref_00000000ee{n}' for side, n in _NUMBER.items()}
LOGO = {side: f'logo_0000000000{n}.png' for side, n in _NUMBER.items()}
VOTE = {side: f'vs_{n * 16}' for side, n in _NUMBER.items()}
#: The board row each place's open vote is on (``row_<word>1``, cross_workspace_switch_on_worlds.py ``_seed_board``),
#: and a row of its own with no vote, for a new one.
VOTED_ROW, FREE_ROW = 1, 3
PARAMETER_PREFIX = '/voc/ws'
INBOUND_DOMAIN = 'inbox.example.com'
#: A PNG's magic bytes and a little body: what the logo checks read as an image.
PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 64
#: The deployment's design-tool tokens' secret (moto).
DESIGN_TOKENS_NAME = 'voc-design-integrations'
#: Every guide revision seeded (the guide's PUT is made from it).
SETUP_REVISION = 2


def _scope(place: Place) -> WorkspaceScope | None:
    return None if place.ws is None else WorkspaceScope(place.ws)


def s3_values(side: str) -> frozenset[str]:
    """The place's fixed ids S3's worlds add to its fixed values."""
    return frozenset({REFERENCE[side], ARCHIVED[side], LOGO[side], VOTE[side]})


def _world(call: Callable[..., tuple[int, Any]], doubles: dict[str, MagicMock]) -> World:
    from cross_workspace_switch_on_worlds import fixed_values

    return World(call=call, doubles=doubles, deployment_mark=DEPLOYMENT_MARK,
                 b_values=fixed_values(PLACES['B']) | s3_values('B'),
                 deployment_values=fixed_values(PLACES['deployment']) | s3_values('deployment'))


def _places(stack: ExitStack) -> tuple[Any, MagicMock]:
    """Moto, the projects seam on, and the places' workspaces with every member (the domain APIs' resolution reads
    them); the Cognito double of the live check (nobody is elevated)."""
    from shared import platform_admin_gate, project_request_scope, request_workspace, tables
    from shared.workspace import MembershipCache

    cognito = live_cognito(groups=('users',), sub='sub-ada')
    stack.enter_context(mock_aws())
    stack.enter_context(patch.dict('os.environ', {'WORKSPACES_TABLE': 'workspaces', 'USER_POOL_ID': 'us-east-1_pool',
                                                  'AGGREGATES_TABLE': 'aggregates', 'PROJECTS_TABLE': 'projects',
                                                  'RAW_DATA_BUCKET': RAW_BUCKET}))
    stack.enter_context(patch.object(project_request_scope, 'RESOLVE', True))
    stack.enter_context(patch.object(request_workspace, '_MEMBERSHIPS', MembershipCache()))
    stack.enter_context(patch.object(platform_admin_gate, 'get_cognito_idp_client', return_value=cognito))
    # (shared/tables.py's process cache: a table opened here is bound to this moto, so the cache is the world's own)
    stack.enter_context(patch.object(tables, '_cache', {}))
    workspaces = pk_sk_table('workspaces')
    stack.enter_context(patch.object(request_workspace, 'cached_table', lambda *_: workspaces))
    _seed_workspace(workspaces, WS_A, f'{A_MARK.title()} Outfitters', A_MARK, PLACES['A'].members)
    _seed_workspace(workspaces, WS_B, f'{B_MARK.title()} Bikes', B_MARK, PLACES['B'].members)
    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=RAW_BUCKET)
    return workspaces, cognito


# ── settings_handler.py: the context, design system and inbox routes on the seam ──

#: Every caller whose own context row each place holds.
_CONTEXT_SUBS = ('sub-ada', 'sub-edi', 'sub-cy', f'sub-{B_MARK}-bea', f'sub-{DEPLOYMENT_MARK}-dan')


def _design_prefix(place: Place) -> str:
    return f'ws/{place.ws}/company-context/design/' if place.ws else 'company-context/design/'


def _seed_settings(aggregates: Any, s3: Any, ssm: Any, place: Place) -> None:
    """The place's company context and each caller's own, its design system with a ready and an archived reference
    (the ready one's extracted design with a rendered logo, its preview stored), a stored logo, its design tools'
    tokens, its inbox's caps and today's count, and its categories, dimensions and source profiles."""
    import settings_handler
    from shared import company_context as cc
    from shared import email_intake_settings as inbox
    from shared.workspace_settings import settings_key

    word, scope = place.word, _scope(place)
    aggregates.put_item(Item={**cc.company_context_key(workspace=scope), 'vision': f'{word} vision',
                              'objectives': [{'id': f'obj_00000000{_NUMBER[place.side]}01', 'title': f'{word} goal'}],
                              'updated_at': place.time, 'updated_by_username': f'{word} admin'})
    for sub in _CONTEXT_SUBS:
        aggregates.put_item(Item={**cc.my_context_key(sub, workspace=scope), 'updated_at': place.time,
                                  'objectives': [{'id': f'obj_00000000{_NUMBER[place.side]}02',
                                                  'title': f'{word} own goal'}]})
    prefix = _design_prefix(place)
    aggregates.put_item(Item={**cc.design_system_key(workspace=scope), 'guidelines': f'{word} guidelines',
                              'tokens': {'colors': [{'name': 'primary', 'value': '#123456'}], 'typography': []},
                              'updated_at': place.time})
    preview = f'{prefix}logo_preview_{REFERENCE[place.side]}.png'
    s3.put_object(Bucket=RAW_BUCKET, Key=preview, Body=PNG, ContentType='image/png')
    s3.put_object(Bucket=RAW_BUCKET, Key=f'{prefix}{LOGO[place.side]}', Body=PNG, ContentType='image/png')
    for ref_id, status in ((REFERENCE[place.side], 'ready'), (ARCHIVED[place.side], 'archived')):
        aggregates.put_item(Item={
            **cc.reference_key(ref_id, workspace=scope), 'id': ref_id, 'kind': 'figma',
            'title': f'{word} {status} reference', 'url': f'https://www.figma.com/file/{word}/{status}',
            'status': status, 'created_at': place.time,
            'extracted_design': {'colors': [], 'typography': [], 'spacing': [], 'radius': [],
                                 'guidelines_md': f'{word} extracted', 'components': [],
                                 'logo': {'source_url': f'https://{word}.example/logo.svg', 'content_type': 'image/png',
                                          'rendered': True, 'preview_key': preview}}})
    tokens = f'{{"figma_token": "figd_{word}", "github_token": ""}}'
    if place.ws:
        ssm.put_parameter(Name=f'{PARAMETER_PREFIX}/{place.ws}/credentials/_design_tools', Value=tokens,
                          Type='SecureString')
        number = _PLACE_NUMBER[place.side]  # each place its own numbers (a number shows no word)
        aggregates.put_item(Item={**inbox.workspace_config_key(place.ws), 'daily_cap': 50 + number,
                                  'sender_daily_cap': 5 + number, 'daily_model_calls': 100 + number,
                                  'updated_at': place.time})
        aggregates.put_item(Item={**inbox.workspace_stats_key(place.ws, inbox.today()), 'received': 2 + number})
    else:
        aggregates.put_item(Item={**inbox.CONFIG_KEY, 'daily_cap': 300, 'sender_daily_cap': 30,
                                  'daily_model_calls': 500, 'updated_at': place.time})
        aggregates.put_item(Item={**inbox.stats_key(inbox.today()), 'received': 9})
    for kind, deployment_key, row in _config_rows(settings_handler, word):
        aggregates.put_item(Item={**(deployment_key if place.ws is None else settings_key(place.ws, kind)), **row})


@contextmanager
def settings_seam_world(lambda_context: Any) -> Generator[World]:
    """settings_handler.py's routes on the projects seam over the places (S3)."""
    import settings_handler
    from shared import design_references

    with ExitStack() as stack:
        workspaces, cognito = _places(stack)
        aggregates = pk_sk_table('aggregates')
        s3 = boto3.client('s3', region_name='us-east-1')
        ssm = boto3.client('ssm', region_name='us-east-1')
        secrets = boto3.client('secretsmanager', region_name='us-east-1')
        secret = secrets.create_secret(Name=DESIGN_TOKENS_NAME,
                                       SecretString=f'{{"figma_token": "figd_{DEPLOYMENT_MARK}"}}')['ARN']
        stack.enter_context(patch.dict('os.environ', {
            'WORKSPACE_PARAMETER_PREFIX': PARAMETER_PREFIX,
            'WORKSPACE_PARAMETER_KEY_ARN': 'arn:aws:kms:us-east-1:111111111111:key/k',
            'ASSIST_WORKER_FUNCTION': 'voc-settings-assist'}))
        invoke = MagicMock(name='invoke_lambda_async')
        for name, value in (('aggregates_table', aggregates), ('RAW_DATA_BUCKET', RAW_BUCKET),
                            ('DESIGN_INTEGRATIONS_SECRET_ARN', secret), ('INBOUND_EMAIL_DOMAIN', INBOUND_DOMAIN),
                            ('DESIGN_CAPTURE_FUNCTION', 'voc-design-capture'), ('invoke_lambda_async', invoke)):
            stack.enter_context(patch.object(settings_handler, name, value))
        stack.enter_context(patch.object(settings_handler, 'get_s3_client', lambda: s3))
        stack.enter_context(patch.object(settings_handler, 'get_ssm_client', lambda: ssm))
        stack.enter_context(patch.object(settings_handler, 'get_workspaces_table', lambda: workspaces))
        stack.enter_context(patch.object(design_references, '_STATUS', []))
        for side in ('A', 'B', 'deployment'):
            _seed_settings(aggregates, s3, ssm, PLACES[side])
        yield _world(_caller(settings_handler, lambda_context), {'cognito': cognito, 'invoke': invoke})


# ── ballots_handler.py: the room votes' facilitator routes ──

def _seed_votes(projects: Any, aggregates: Any, place: Place) -> None:
    """The place's project, its board rows and an open vote on the first row (the session, its row's pointer and, in
    a workspace, its VOTE# routing row). The project's owner is the place's, its member an editor; the deployment's
    also lists A's admin, A's editor and the member of both as editors, so a request without the header reaches it
    as a deployment member's."""
    from shared import voting_session_close as votes
    from shared.workspace_routing import vote_route_key

    members = {place.member: 'editor',
               **(dict.fromkeys(('sub-ada', 'sub-edi', 'sub-cy'), 'editor') if place.ws is None else {})}
    projects.put_item(Item=_meta(place, place.project, f'{place.word} launch', members))
    _seed_board(aggregates, place)
    scope, board = _scope(place), f'WS#{place.ws}#PRIORITIZATION' if place.ws else 'PRIORITIZATION'
    free = place.child('row', FREE_ROW)
    aggregates.put_item(Item={'pk': board, 'sk': f'ROW#{free}', 'row_id': free, 'project_id': place.project,
                              'title': f'{place.word} free row', 'created_at': place.time, 'updated_at': place.time})
    voted, session = place.child('row', VOTED_ROW), VOTE[place.side]
    aggregates.put_item(Item={**votes.session_key(session, workspace=scope), 'session_id': session, 'row_id': voted,
                              'row_title': f'{place.word} vote', 'status': votes.STATUS_OPEN, 'ballot_cap': 40,
                              'ballot_count': 0, 'created_by': place.owner, 'created_at': place.time,
                              'updated_at': place.time, 'expires_at': '2099-01-01T00:00:00+00:00',
                              'project_id': place.project, 'ttl': 4102444800})
    aggregates.put_item(Item={**votes.open_row_session_key(voted, workspace=scope), 'session_id': session,
                              'updated_at': place.time, 'ttl': 4102444800})
    if place.ws:
        aggregates.put_item(Item={**vote_route_key(session), 'workspace_id': place.ws, 'created_at': place.time,
                                  'ttl': 4102444800})


@contextmanager
def ballots_seam_world(lambda_context: Any) -> Generator[World]:
    """ballots_handler.py's facilitator routes on the projects seam over the places (S3)."""
    import ballots_handler
    from shared.indexes import PROJECTS_BY_TYPE_INDEX

    with ExitStack() as stack:
        workspaces, cognito = _places(stack)
        projects = pk_sk_table('projects', gsi1_index=PROJECTS_BY_TYPE_INDEX)
        aggregates = pk_sk_table('aggregates')
        for side in ('A', 'B', 'deployment'):
            _seed_votes(projects, aggregates, PLACES[side])
        yield _world(_caller(ballots_handler, lambda_context, aggregates=aggregates, projects=projects,
                             workspaces=workspaces), {'cognito': cognito})


# ── agents_handler.py: the engineering agents' settings and setup ──

def _seed_engineering(agents: Any, place: Place) -> None:
    """The place's hard cap and guide, each last saved by the place's admin (naming its word)."""
    from engineering.settings import SETTINGS_KEY
    from shared.agents_engineering_setup_routes import SETUP_KEY
    from shared.engineering_settings_rows import setting_key

    scope = _scope(place)
    agents.put_item(Item={**setting_key('engineering', SETTINGS_KEY['sk'], scope), 'hard_cap': place.side == 'B',
                          'updated_at': place.time, 'updated_by': f'{place.word} admin'})
    agents.put_item(Item={**setting_key('engineering_setup', SETUP_KEY['sk'], scope),
                          'steps': {'prerequisites': 'done'}, 'intro': 'started', 'revision': SETUP_REVISION,
                          'updated_at': place.time, 'updated_by': f'{place.word} admin'})


@contextmanager
def engineering_seam_world(lambda_context: Any) -> Generator[World]:
    """The engineering agents' settings and setup routes (agents_handler.py and its setup router) on the projects
    seam over the places, the engineering agents on (S3)."""
    import agents_handler
    from shared import agent_seed, agents_store

    with ExitStack() as stack:
        _workspaces, cognito = _places(stack)
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        agents = pk_sk_table('agents', gsi1_index=agents_store.AGENTS_INDEX)
        for side in ('A', 'B', 'deployment'):
            _seed_engineering(agents, PLACES[side])
        aggregates = pk_sk_table('aggregates')
        stack.enter_context(patch.dict('os.environ', {agents_store.AGENTS_TABLE_ENV: 'agents',
                                                      'ENGINEERING_AGENTS': 'on',
                                                      'ENGINEERING_TABLE': 'engineering'}))
        stack.enter_context(patch.object(agents_store, 'get_dynamodb_resource', return_value=resource))
        stack.enter_context(patch.object(agents_handler, 'get_aggregates_table', return_value=aggregates))
        agents_store._table_cache.clear()
        agent_seed._settled.clear()
        stack.callback(agents_store._table_cache.clear)
        yield _world(_caller(agents_handler, lambda_context), {'cognito': cognito})


#: The world of each S3 file (the engineering setup router runs under the agents API).
S3_WORLDS: dict[str, Callable[[Any], Any]] = {
    'settings_handler.py': settings_seam_world,
    'ballots_handler.py': ballots_seam_world,
    'agents_handler.py': engineering_seam_world,
    'agents_engineering_setup_routes.py': engineering_seam_world,
}

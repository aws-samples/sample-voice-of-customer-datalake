"""Two-workspace worlds for the cross-workspace suite (test_cross_workspace_routes.py).

Each world seeds TWO workspaces in moto: ``A`` (the caller's) and ``B`` (another team's), with the same kinds of
rows in each, and calls one handler as a member of A. A route case (``RouteCase``) names every id the request
carries, in its path, body or query, in A, in B and in neither (``ids['A']``, ``ids['B']``, ``ids[UNKNOWN]``), the
valid request, and the status it answers inside A: the suite proves that the request A's member makes with B's
header answers the one 404, and with B's ids under A's header the case's ``refused_status``, each exactly the
answer for a workspace or ids that exist nowhere, changing nothing; that the same request inside A works, so the
refusal comes from the isolation, not from a broken request; and that B's ids work inside B for B's admin, so they
name real rows.

Every value seeded in B carries ``B_MARK`` (``bramblewood``), so the suite can also check that no answer to A's
member ever holds B's data. Fictional names only (public-sample rules).

A new workspace-scoped route adds its case to ``CASES`` (and, for a new handler, its world to ``WORLDS``), in the
change that moves it out of cross_workspace_pending.py.

Each world's tables and buckets are seeded once per test process and restored, a copy, for every later build
(seed_once.py ``SeededStores``, one per world, through ``_domain_resolution``): a world's seed function only writes
to moto (no request through a handler, no module cache filled), and the world makes its doubles, patches, queues
and table handles (``_tables``) afresh at each build. The integrations and scrapers worlds also seed Secrets
Manager and SSM, which are not kept: only their two workspaces are restored, the rest is seeded at each build.
test_seed_once.py checks that every other world restored reads row for row as its first build.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Generator, Mapping
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from functools import cache, partial
from typing import Any
from unittest.mock import MagicMock, patch
from urllib.parse import urlencode

import boto3
from moto import mock_aws
from moto.core.models import DEFAULT_ACCOUNT_ID
from moto.dynamodb.models import dynamodb_backends
from moto_helpers import invoke, pk_sk_table, workspace_event
from seed_once import SeededStores

#: Imported with the module, before conftest.py's autouse fixture replaces it for each test (``manual_import_world``).
from shared.feature_requests_store import support_id_for as _support_id_for
from shared.import_runs import _put_rows as _write_run_rows
from shared.model_config import surface_default as _surface_default
from shared.test.cognito_doubles import live_cognito
from shared.test.mcp_oauth_fixtures import CLIENTS, WEB_CALLBACK, oauth_env
from shared.test.moto_tables import create_aggregates_table_with_metric_index
from shared.test.silver_fixtures import ensure_raw_bucket
from shared.test.system_logs_fake import PATTERN as SYSTEM_LOG_PATTERN
from shared.test.system_logs_fake import FakeLogs
from shared.test.system_logs_fake import group as system_log_group
from shared.test.system_logs_fake import row as system_log_row

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
#: Well formed, in no table: the answer for it is the one 404 every refusal shares.
WS_UNKNOWN = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
#: In every value seeded in workspace B (names, emails, subs), never in A's.
B_MARK = 'bramblewood'
#: In a value seeded in A that a request naming no workspace must not answer (check 3, ``without_a_workspace``).
A_MARK = 'alderbrook'
#: The key of a case's ids (path, body or query) that exist in no workspace.
UNKNOWN = 'unknown'

#: A's admin, also in the deployment's ``admins`` group: the strongest caller short of a platform admin (``admins``
#: may create accounts when adding a member, and grants nothing inside a workspace). Not in ``platform-admins``.
ADA = {'sub': 'sub-ada', 'cognito:username': 'ada', 'cognito:groups': '[admins, users]'}
#: The same admin of A without the deployment group.
ADA_MEMBER_ONLY = {**ADA, 'cognito:groups': 'users'}
#: B's admin: the caller of the check that B's ids name B's real rows (they work inside B).
BEA = {'sub': f'sub-{B_MARK}-bea', 'cognito:username': f'{B_MARK}-bea', 'cognito:groups': 'users'}


@dataclass
class World:
    """One handler over two seeded workspaces. ``call(method, path, *, ws, body, query, caller)`` runs one request.

    A refused request must change nothing: the suite sees moto's DynamoDB tables, S3 objects, SSM parameters and
    secrets (``table_snapshot``) and the ``doubles``; a world whose handler writes anywhere else (SQS, a model) makes
    that a double."""

    call: Callable[..., tuple[int, Any]]
    #: The handler's doubles (Cognito here): any call that is not a read, on a refused request, fails the suite; any
    #: call inside A that names B fails check 4.
    doubles: dict[str, MagicMock] = field(default_factory=dict)
    #: A word every deployment row of the world holds (its names, its texts), and no workspace's: check 4 expects an
    #: answer inside A to hold none of it ('' in a world whose deployment rows are not all marked yet).
    deployment_mark: str = ''
    #: B's values that no mark can be written into (ids of a fixed shape: a project id, a pin's, a thread's): an
    #: answer, a changed row or a double's call inside A that holds one holds something of B's, as one holding
    #: ``B_MARK`` does.
    b_values: frozenset[str] = frozenset()
    #: The deployment's, likewise: read beside ``deployment_mark`` wherever it is.
    deployment_values: frozenset[str] = frozenset()


@dataclass(frozen=True)
class RouteCase:
    """How to call one workspace-scoped route.

    ``ids`` names every id the request carries, in ``A``, in ``B`` and in neither (``UNKNOWN``): the route's path
    parameters, and every id its body or query string carries, written in ``body`` and ``query`` as a whole value
    ``'{name}'`` (filled in per workspace); every other value of the body or query is in ``literals``, with why it
    is not an id. A route whose request carries no id but the header says why in ``no_ids``. A path parameter that
    names something of the deployment, the same in every workspace (a plugin of the catalogue), is in ``shared``
    with its value, and that value in ``literals`` with why it is not a workspace's id.

    Check 2 sends B's ids under A's header and expects ``refused_status`` with exactly the answer for the unknown
    ids, so a refusal must not repeat the ids it was sent. ``ok_status`` is the answer inside A (check 4) and, with
    B's ids, inside B as B's admin (check 5: B's ids name real rows). ``without_a_workspace`` says why the route
    keeps the deployment's row for a request that names no workspace (check 3 then expects ``ok_status`` and no row
    of A or B touched, instead of the 400)."""

    ids: dict[str, dict[str, str]] = field(default_factory=dict)
    no_ids: str = ''
    body: dict | None = None
    query: dict[str, str] | None = None
    literals: dict[str, str] = field(default_factory=dict)
    shared: dict[str, str] = field(default_factory=dict)
    ok_status: int = 200
    refused_status: int = 404
    without_a_workspace: str = ''
    #: Without a workspace the route is the deployment's ``admins`` group's (as before): check 3 expects 403 for a
    #: caller outside it.
    deployment_admins_without_a_workspace: bool = False
    #: Without a workspace the route answers this instead of ``ok_status`` (one that refuses inside a workspace what
    #: it does for the deployment, and says so): check 3 expects it.
    status_without_a_workspace: int | None = None
    #: Set only on a route that refuses a workspace's ids deployment-wide (it answers a workspace's id the unknown
    #: id's 404 there: feedback_form_handler.py ``_refuse_a_workspaces_id``, manual_import_handler.py
    #: ``_require_job``): the ids check 3 sends without the header, the deployment's own row's, named like ``ids``;
    #: check 3 then also proves A's ids are refused there exactly as unknown ones. Without the refusal A's ids must
    #: reach a row there (a deployment copy, or A's own row under a key shared by every place), or that proof is
    #: vacuous (test_cross_workspace_routes.py ``test_a_deployment_request_that_takes_a_workspaces_id_is_caught``).
    #: None: check 3 sends A's ids.
    deployment_ids: dict[str, str] | None = None
    #: A known gap, reported and open (with ``deployment_ids``): check 3 expects exactly these answers.
    known_gap: KnownGap | None = None
    #: The rows outside A a request inside A may add or change (check 4: every other row it touches names A), by the
    #: start of their ``pk`` and of their ``sk`` (so a row beside them that must name A still does: a plan's ``META``
    #: beside its ``STEP#`` rows), each with why it is no workspace's: a caller's own per-person row, a deployment
    #: counter.
    outside_a: dict[tuple[str, str], str] = field(default_factory=dict)
    #: An answer to another place's or an unknown id that repeats the id it was sent: why (a refusal that should not
    #: is reported and open; a view that names the id asked about, by design). Checks 2 and 3 then compare the
    #: answers with each sent id's value read as its ``{name}`` (only the caller's own input; anything else in the
    #: answer still counts), and expect the raw answer to still hold an id it was sent, so the case fails, asking for
    #: this to go, the day it stops.
    echoes_its_ids: str = ''
    #: A route that acts on any id inside the header's place and checks none (why): check 2 then sends B's ids and
    #: unknown ones inside A and expects each to work as in A, change only A's rows and answer nothing of B's.
    accepts_any_id: str = ''
    #: The double (by its ``World.doubles`` name) whose call carries the request's place on to another process (an
    #: invoke payload): check 4 expects its last call to name A as ``workspace_id``.
    payload_names_a: str = ''
    #: A route whose answer holds no text a mark could show in (counts, a summary): check 4 also asks the deployment
    #: the same, without the header, and expects A's answer to differ (its world gives each place different counts).
    differs_from_the_deployment: bool = False
    #: For a route that refuses inside a workspace what it does for the deployment (``ok_status`` 400 or more): the
    #: refusal's own message, as ``module.NAME`` of its constant; check 4 expects exactly it, so no other 4xx of the
    #: same code (a validation, a missing schedule) passes for the refusal.
    refusal: str = ''
    #: The refusal's machine-readable ``code`` beside its message, for one that answers with one; check 4 then
    #: expects exactly both. Only with ``refusal``.
    refusal_code: str = ''
    #: For a route refused without a workspace (``status_without_a_workspace``): that refusal's message, as
    #: ``module.NAME``, and its ``code``; check 3 then expects exactly them, and no row of any place (the deployment's
    #: too) changed and nothing of the deployment's answered, so no other answer of that status passes for it.
    refusal_without_a_workspace: str = ''
    refusal_code_without_a_workspace: str = ''
    #: The rows every place writes into by design, each by its whole key (``pk`` and ``sk``), with why:
    #: a set the whole deployment shares (the voice runtime's live streams, one cap for every place), which holds
    #: every place's ids. A request inside A (checks 2, 4 and the one-id check) may change them, by entries that hold
    #: nothing of another place's alone (``_shared_delta``); the case names each, with its sort key, so no other row
    #: is excused. (Stricter than the product: the voice start drops every place's expired live entries, which this
    #: reads as another place's change; the world's sessions are live for the whole run.)
    shared_rows: dict[tuple[str, str], str] = field(default_factory=dict)
    #: The ids a route hands on without reading them (to a worker, or into a stored reference), each with why that is
    #: no one's data: the one-id check then expects it to answer as for an unknown id without asking that A's own id
    #: answer otherwise (for every other id it does, so a swap that changes nothing proves nothing).
    forwarded_unchecked: dict[str, str] = field(default_factory=dict)
    #: A route only the global MCP server calls (an MCP tool's, project_access.py ``MCP_DELEGATED_OPS``): every check
    #: sends its request as that server sends it for a token the caller minted (``mcp_claims``: the token's delegated
    #: claims, cleared for this one operation), in the place the check names.
    delegated_op: str = ''


#: The token every case's MCP call is made with (the caller's own: its minter).
MCP_MINTED = 'tok_casew7c1'


def mcp_claims(caller: dict, op: str) -> dict[str, str]:
    """The claims the global MCP server sends for a token ``caller`` minted, cleared for operation ``op`` alone
    (shared/mcp_delegate.py ``synthetic_claims``, then api/mcp_global_handler.py ``_claims_for``): no group, the
    minter as the acting subject."""
    from shared.mcp_delegate import synthetic_claims
    from shared.project_access import MCP_OP_CLAIM

    return {**synthetic_claims({'token_id': MCP_MINTED, 'created_by': caller['sub']}), MCP_OP_CLAIM: op}


@dataclass(frozen=True)
class KnownGap:
    """A route that, without the header, still answers a workspace's ids otherwise than unknown ones: why, and the
    two answers exactly (both still change nothing and answer nothing of A's or B's). Any other pair fails check 3: a
    worse answer, and the day the route answers both alike, when this is to go."""

    reason: str
    a_answer: tuple[int, Any]
    unknown_answer: tuple[int, Any]


def table_snapshot() -> dict[str, list[str]]:
    """Every item of every moto table, sorted: equal before and after a request that changed nothing."""
    # Read from moto's own store, not through Scan: the same items, without serialising every row through the API
    # twice per case (7.613.00: about 45% of a grid case's time). A binary attribute (a memory's embedding) reads as
    # moto's base64 text, or, nested in a map or list, as its bytes' repr (``default=repr``): the same every time.
    tables = dynamodb_backends[DEFAULT_ACCOUNT_ID]['us-east-1'].tables
    # The store read is the one the API lists (no rows serialised): a store read in the wrong place would compare
    # nothing and pass every no-change check.
    listed = _snapshot_clients().dynamodb.list_tables()['TableNames']
    if sorted(tables) != sorted(listed):
        raise AssertionError(f'moto store {sorted(tables)} is not the tables listed, {listed}')
    snapshot = {name: sorted(json.dumps(item.to_json()['Attributes'], sort_keys=True, default=repr)
                             for item in table.all_items()) for name, table in tables.items()}
    # And every object of every moto bucket (its key, ETag and time written: the same bytes written again count): a
    # refused request writes no raw copy either.
    s3 = _snapshot_clients().s3
    for bucket in s3.list_buckets().get('Buckets', []):
        name = bucket.get('Name', '')
        pages = s3.get_paginator('list_objects_v2').paginate(Bucket=name)
        snapshot[f's3://{name}'] = sorted(f"{obj.get('Key')} {obj.get('ETag')} {obj.get('LastModified')}"
                                          for page in pages for obj in page.get('Contents', []))
    # And every moto SSM parameter (a workspace's credentials and settings: ``/voc/ws/{ws}/…``) and secret (the
    # deployment's shared credentials), by name, version and time written (one deleted and made again counts): a
    # refused request saves no setting either.
    ssm = _snapshot_clients().ssm
    parameters = [p for page in ssm.get_paginator('describe_parameters').paginate() for p in page.get('Parameters', [])]
    snapshot['ssm'] = sorted(f"{p.get('Name')} {p.get('Version')} {p.get('LastModifiedDate')}" for p in parameters)
    secrets = _snapshot_clients().secrets
    listed = [s for page in secrets.get_paginator('list_secrets').paginate() for s in page.get('SecretList', [])]
    snapshot['secretsmanager'] = sorted(f"{s.get('Name')} {_secret_version(secrets, s.get('ARN', ''))}" for s in listed)
    return snapshot


@dataclass(frozen=True)
class _SnapshotClients:
    """``table_snapshot``'s clients (``_snapshot_clients``)."""

    dynamodb: Any
    s3: Any
    ssm: Any
    secrets: Any


@cache
def _snapshot_clients() -> _SnapshotClients:
    """``table_snapshot``'s clients, made once per process (about 4 ms each, four a snapshot, several snapshots a
    case): moto serves the mock active at each call, whichever mock a client was made in."""
    return _SnapshotClients(dynamodb=boto3.client('dynamodb', region_name='us-east-1'),
                            s3=boto3.client('s3', region_name='us-east-1'),
                            ssm=boto3.client('ssm', region_name='us-east-1'),
                            secrets=boto3.client('secretsmanager', region_name='us-east-1'))


def _secret_version(secrets: Any, arn: str) -> str:
    """The current version of a moto secret ('' for one made with no value yet)."""
    try:
        return str(secrets.get_secret_value(SecretId=arn).get('VersionId', ''))
    except secrets.exceptions.ResourceNotFoundException:
        return ''


def _caller(handler: Any, lambda_context: Any, **tables: Any) -> Callable[..., tuple[int, Any]]:
    """A world's ``call``: one request to ``handler`` (its ``get_<name>_table`` patched with ``tables``)."""

    def call(method: str, path: str, *, ws: str | None, body: dict | None = None,
             query: dict[str, str] | None = None, caller: dict = ADA) -> tuple[int, Any]:
        """``method path?query`` as ``caller`` with ``X-Workspace-Id: ws`` (none when ``ws`` is None)."""
        event = workspace_event(method, path, claims=caller, ws=ws, body=body, query=query)
        return invoke(handler, event, lambda_context, **tables)

    return call


# ── voc-workspaces-api (lambda/api/workspaces_handler.py) ────────────────────

def _seed_workspace(table: Any, ws: str, name: str, slug: str, members: dict[str, str]) -> None:
    table.put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'name': name, 'slug': slug, 'status': 'active'})
    # The platform console's listing row a creation writes (shared/platform_workspaces.py): a hard delete moves it.
    table.put_item(Item={'pk': 'WORKSPACES', 'sk': f'{name.lower()}#{ws}', 'workspace_id': ws, 'name': name,
                         'slug': slug, 'status': 'active'})
    for sub, role in members.items():
        table.put_item(Item={'pk': f'WS#{ws}', 'sk': f'MEMBER#{sub}', 'role': role,
                             'email': f'{sub.removeprefix("sub-")}@example.com', 'name': sub})
        table.put_item(Item={'pk': f'USER#{sub}', 'sk': f'WS#{ws}', 'name': name, 'slug': slug, 'role': role})


_NO_ACCOUNT = 'nia@example.com'
#: A plugin the deployment offers.
PLUGIN = 'webscraper'


def _list_users(**params: Any) -> dict:
    """Cognito ListUsers for the two filters the members code sends (an email, a sub): one account per seeded sub,
    none for ``nia@example.com`` (so adding her creates one, the path that writes to Cognito)."""
    field_name, _, value = params['Filter'].partition(' = ')
    value = value.strip('"')
    if value == _NO_ACCOUNT:
        return {'Users': []}
    sub = value if field_name == 'sub' else f'sub-{value.removesuffix("@example.com")}'
    email = f'{sub.removeprefix("sub-")}@example.com'
    return {'Users': [{'Username': f'u-{sub}', 'Attributes': [
        {'Name': 'sub', 'Value': sub}, {'Name': 'email', 'Value': email}, {'Name': 'name', 'Value': sub}]}]}


@contextmanager
def workspaces_world(lambda_context: Any) -> Generator[World]:
    import workspaces_handler
    from shared import platform_admin_gate
    from shared.workspace import MembershipCache

    # The live groups say `users` only, and the token carries no `platform-admins`: nobody is elevated here.
    cognito = live_cognito(groups=('users',), sub='sub-ada')
    cognito.list_users.side_effect = _list_users
    cognito.admin_create_user.return_value = {'User': {'Username': 'u-sub-nia', 'Attributes': [
        {'Name': 'sub', 'Value': 'sub-nia'}, {'Name': 'email', 'Value': _NO_ACCOUNT}]}}
    with ExitStack() as stack:
        stack.enter_context(mock_aws())
        _WORKSPACES_STORES()
        (table,) = _tables('workspaces')
        stack.enter_context(patch.object(workspaces_handler, 'memberships', MembershipCache()))
        stack.enter_context(patch.object(workspaces_handler, 'USER_POOL_ID', 'us-east-1_pool'))
        stack.enter_context(patch.object(workspaces_handler, 'get_cognito_idp_client', return_value=cognito))
        stack.enter_context(patch.object(platform_admin_gate, 'get_cognito_idp_client', return_value=cognito))
        # The deployment's plugins (cdk.context.json): the ceiling a workspace picks from.
        # Outbound email on (`-c emailFrom`): an add of an existing account notifies it (shared/member_notice.py), so
        # the SES double is one more write a refused request must not make.
        stack.enter_context(patch.dict('os.environ', {'ENABLED_SOURCES': f'["{PLUGIN}"]',
                                                      'USER_POOL_ID': 'us-east-1_pool',
                                                      'EMAIL_FROM': 'noreply@voc.example.com',
                                                      'FRONTEND_URL': 'https://voc.example.com'}))
        ses = MagicMock()
        ses.send_email.return_value = {'MessageId': 'm-1'}
        stack.enter_context(patch('shared.outbound_mail.get_sesv2_client', return_value=ses))
        # The export routes (shared/export_jobs.py): each workspace's completed export in voc-aggregates, so a link
        # signed in A could only name A's; B's id carries B's mark.
        export_invoke = _export_world(stack, workspaces_handler)

        yield World(call=_caller(workspaces_handler, lambda_context, workspaces=table),
                    doubles={'cognito': cognito, 'export_invoke': export_invoke, 'ses': ses})


def _seed_workspaces_world() -> None:
    """The workspaces API's two workspaces, B's enabled plugin and each workspace's completed export, done today
    (``workspaces_world``; its 7 days hold for any seeded world, which seed_once.py keeps to its day)."""
    table = pk_sk_table('workspaces')
    _seed_workspace(table, WS_A, 'Acme Outfitters', 'acme',
                    {'sub-ada': 'admin', 'sub-edi': 'editor', 'sub-vic': 'viewer'})
    _seed_workspace(table, WS_B, f'{B_MARK.title()} Bikes', B_MARK,
                    {f'sub-{B_MARK}-bea': 'admin', f'sub-{B_MARK}-bo': 'viewer'})
    # B enabled the plugin (shared/workspace_plugin_settings.py): A's member must not see or change it.
    table.put_item(Item={'pk': f'PLUGIN#{PLUGIN}', 'sk': f'WS#{WS_B}', 'enabled_by': f'sub-{B_MARK}-bea',
                         'enabled_at': '2026-11-12T00:00:00Z'})
    aggregates = pk_sk_table('aggregates')
    completed = datetime.now(UTC)
    for ws, export_id in ((WS_A, 'ex_01JCACME0000000000000000A1'), (WS_B, f'ex_{B_MARK}')):
        aggregates.put_item(Item={'pk': f'WS#{ws}#JOB#export', 'sk': export_id, 'export_id': export_id,
                                  'status': 'completed', 'created_at': completed.isoformat(),
                                  'completed_at': completed.isoformat(),
                                  'expires_at': (completed + timedelta(days=7)).isoformat(), 'size_bytes': 10})


_WORKSPACES_STORES = SeededStores(_seed_workspaces_world)


def _export_world(stack: ExitStack, workspaces_handler: Any) -> MagicMock:
    """voc-aggregates (its completed exports seeded with the world), the raw bucket's double and the job's invoke."""
    from shared.test.export_s3_double import ExportS3

    export_invoke = MagicMock()
    stack.enter_context(patch.object(workspaces_handler, 'get_dynamodb_resource',
                                     return_value=boto3.resource('dynamodb', region_name='us-east-1')))
    stack.enter_context(patch.object(workspaces_handler, 'get_s3_client', return_value=ExportS3('raw-bucket')))
    stack.enter_context(patch.object(workspaces_handler, 'AGGREGATES_TABLE', 'aggregates'))
    stack.enter_context(patch.object(workspaces_handler, 'RAW_DATA_BUCKET', 'raw-bucket'))
    stack.enter_context(patch.object(workspaces_handler, 'EXPORT_FUNCTION', 'voc-workspace-export'))
    stack.enter_context(patch.object(workspaces_handler, 'invoke_lambda_async', export_invoke))
    # The hard delete (4d-2, shared/workspace_deletes.py) on, with its job's invoke (the same double).
    stack.enter_context(patch.dict('os.environ', {'WORKSPACE_HARD_DELETE': 'true'}))
    stack.enter_context(patch.object(workspaces_handler, 'DELETE_FUNCTION', 'voc-workspace-delete'))
    return export_invoke


# ── voc-settings-api (lambda/api/settings_handler.py): the routes that act in a workspace ──

#: Why the resolved-problems routes answer without a workspace: the web app with no workspace and a deployment from
#: before workspaces send no header (6.12.00 on the multi-workspace branch; decision 12), and get the deployment's row, as before.
_AS_BEFORE = 'the deployment as before: its own row, no workspace\'s (shared/request_workspace.py)'
#: The AI surface the AI model cases pick for, and its own default (always in its allowlist), picked and tested.
_PICKED_SURFACE = 'chat'
_PICKED_MODEL = _surface_default(_PICKED_SURFACE)
#: A resolved problem's key: a category, subcategory and problem text the user wrote, not a row of a workspace.
PROBLEM_KEY = 'technical_support:response_time:slow replies'


def resolution_base(stack: ExitStack, environ: dict[str, str] | None = None) -> MagicMock:
    """Moto, the domain APIs' resolution's environment (and ``environ``), a fresh membership cache and the Cognito
    double of the live check (nobody is elevated), for a world entered in ``stack``: the seam-off suite's and the
    switch-on suite's (cross_workspace_switch_on_s3_worlds.py) worlds alike."""
    from shared import platform_admin_gate, request_workspace
    from shared.workspace import MembershipCache

    cognito = live_cognito(groups=('users',), sub='sub-ada')
    stack.enter_context(mock_aws())
    stack.enter_context(patch.dict('os.environ', {'WORKSPACES_TABLE': 'workspaces', 'USER_POOL_ID': 'us-east-1_pool',
                                                  **(environ or {})}))
    stack.enter_context(patch.object(request_workspace, '_MEMBERSHIPS', MembershipCache()))
    stack.enter_context(patch.object(platform_admin_gate, 'get_cognito_idp_client', return_value=cognito))
    return cognito


def agents_tables(stack: ExitStack, agents_handler: Any, aggregates: Any, environ: dict[str, str]) -> None:
    """The agents API's tables for a world entered in ``stack``: voc-agents through the store's own resource (named by
    ``environ`` with the rest of the world's environment), the aggregates through the handler's getter, and the
    store's caches emptied before and after."""
    from shared import agent_seed, agents_store

    stack.enter_context(patch.dict('os.environ', environ))
    stack.enter_context(patch.object(agents_store, 'get_dynamodb_resource',
                                     return_value=boto3.resource('dynamodb', region_name='us-east-1')))
    stack.enter_context(patch.object(agents_handler, 'get_aggregates_table', return_value=aggregates))
    agents_store._table_cache.clear()
    agent_seed._settled.clear()
    stack.callback(agents_store._table_cache.clear)


def _seed_resolution() -> None:
    """The domain APIs' voc-workspaces: A (Ada its admin, Vic its viewer) and B (Bea its admin)."""
    workspaces = pk_sk_table('workspaces')
    _seed_workspace(workspaces, WS_A, 'Acme Outfitters', 'acme', {'sub-ada': 'admin', 'sub-vic': 'viewer'})
    _seed_workspace(workspaces, WS_B, f'{B_MARK.title()} Bikes', B_MARK, {f'sub-{B_MARK}-bea': 'admin'})


def resolution_stores(seed: Callable[[], object] | None = None) -> SeededStores:
    """A world's stores over the domain resolution's two workspaces: ``_seed_resolution``, then ``seed`` (straight
    writes only), seeded once per process and restored after (seed_once.py). ``seed`` makes every table and bucket
    the world seeds; the world opens them by name (``_tables``) after ``_domain_resolution``."""
    def everything() -> None:
        _seed_resolution()
        if seed is not None:
            seed()

    return SeededStores(everything)


#: The two workspaces alone, for a world that seeds the rest itself (or nothing).
_RESOLUTION_ONLY = resolution_stores()


def _tables(*names: str) -> tuple[Any, ...]:
    """The current mock's tables ``names``, opened through one resource."""
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    return tuple(dynamodb.Table(name) for name in names)


def _domain_resolution(stack: ExitStack, stores: SeededStores = _RESOLUTION_ONLY) -> MagicMock:
    """Moto and the domain APIs' shared resolution (shared/request_workspace.py) over the two seeded workspaces, for a
    world entered in ``stack``, with the rest of ``stores`` (``resolution_stores``); the Cognito double of the live
    check (nobody is elevated)."""
    from shared import request_workspace

    cognito = resolution_base(stack)
    stores()
    (workspaces,) = _tables('workspaces')
    stack.enter_context(patch.object(request_workspace, 'cached_table', return_value=workspaces))
    return cognito


def _seed_settings() -> None:
    """The settings world's voc-aggregates and voc-jobs rows (``settings_world``)."""
    import settings_handler
    from shared.workspace_settings import settings_key

    # As in core-stack.ts, with its metric-type index: GET /settings/erasure lists each scope's counted sources
    # (7.613.00 `person_sources`). A and B count one each, B's named with its mark: A's answer never holds it.
    aggregates = create_aggregates_table_with_metric_index('aggregates')
    for ws, mark in ((WS_A, A_MARK), (WS_B, B_MARK)):
        aggregates.put_item(Item={'pk': f'WS#{ws}#METRIC#daily_source#web_{mark}_reviews', 'sk': '2026-12-01',
                                  'metric_type': f'WS#{ws}#source', 'count': 1})
    # Each workspace's brand, and the deployment's (for a request that names no workspace).
    aggregates.put_item(Item={**settings_handler.BRAND_KEY, 'brand_name': 'Before Workspaces'})
    aggregates.put_item(Item={**settings_key(WS_A, settings_handler.BRAND_KIND), 'brand_name': f'{A_MARK} Outfitters'})
    aggregates.put_item(Item={**settings_key(WS_B, settings_handler.BRAND_KIND), 'brand_name': f'{B_MARK} Bikes'})
    # The deployment (before workspaces) and each workspace marked one of its problems resolved (moto cannot
    # evaluate the resolve write's size() condition on a missing map, which DynamoDB answers as a failed
    # condition): A's member must not see B's, nor change B's row.
    aggregates.put_item(Item={**settings_handler.DEPLOYMENT_RESOLVED_PROBLEMS_KEY, 'resolved': {
        'technical_support:response_time:before workspaces': {'resolved_at': '2099-01-01T00:00:00+00:00'}}})
    aggregates.put_item(Item={**settings_key(WS_A, settings_handler.RESOLVED_PROBLEMS_KIND), 'resolved': {
        f'technical_support:response_time:{A_MARK} parcels late': {'resolved_at': '2099-01-01T00:00:00+00:00'}}})
    aggregates.put_item(Item={**settings_key(WS_B, settings_handler.RESOLVED_PROBLEMS_KIND), 'resolved': {
        f'technical_support:response_time:{B_MARK} chain slips': {'resolved_at': '2099-01-01T00:00:00+00:00'}}})
    # The categories, dimensions and source profiles of the deployment and of each workspace (7.08.00).
    for key, mark in ((None, 'before_workspaces'), (WS_A, A_MARK), (WS_B, B_MARK)):
        for kind, deployment_key, row in _config_rows(settings_handler, mark):
            aggregates.put_item(Item={**(deployment_key if key is None else settings_key(key, kind)), **row})
    # A finished category reprocess of the deployment and of each workspace (7.13.00), each in its own job
    # partition; the deployment's has A's id, so a request without the header naming it reaches the deployment's.
    # A form of the deployment (A's id) and of each workspace, for a report's AI summary (7.63.00). In-app
    # micro-feedback (7.66.00): a form fit to receive it and the settings naming it, of the deployment (A's id) and
    # of each workspace. The leadership view's baselines (7.70.00), of the deployment and of each workspace, each
    # note its scope's. Each scope's finished erasure (8.00.00: the erasure routes' cases).
    for row in (*_reprocess_jobs(), *_report_forms(), *_app_feedback_rows(), *_adoption_rows(), *_brief_rows(),
                *_erasure_jobs()):
        aggregates.put_item(Item=row)
    # A feedback form's AI draft (shared/forms_v2_draft_routes.py, on this Lambda since 7.55.00's AI review): an
    # assist job of the deployment and of each workspace, each in its starter's own partition of voc-jobs.
    jobs = pk_sk_table('jobs')
    for row in _draft_jobs():
        jobs.put_item(Item=row)
    # (8.00.00) The engineering agents' memory refuses the erased person in the deployment and in each workspace (one
    # tombstone each, shared/agent_memory_lifts.py), so each scope's admins lift their own refusal.
    engineering = pk_sk_table('engineering')
    for row in _agent_memory_tombstones():
        engineering.put_item(Item=row)


#: The day of the seeded morning briefs (8.00.00, 3h-S10) and a card id on them: a date and an id the brief writer
#: makes the same way in every workspace, never a workspace's row id.
BRIEF_DAY = '2026-12-01'
BRIEF_CARD = 'whats_new_0123456789abcdef'


def _brief_rows() -> list[dict[str, Any]]:
    """A morning brief of the deployment's (ADA's), of A's (ADA's) and of B's (BEA's), each its scope's own row
    (shared/briefing_store.py ``brief_key``), headed with its scope's mark."""
    from shared.briefing_store import brief_key
    from shared.ws_repo import WorkspaceScope

    return [{**brief_key(sub, BRIEF_DAY, workspace=None if ws is None else WorkspaceScope(ws)), 'day': BRIEF_DAY,
             'status': 'ready', 'headline': f'{mark} brief', 'cards': [], 'card_state': {},
             'generated_at': '2026-12-01T08:00:00+00:00'}
            for ws, sub, mark in ((None, ADA['sub'], 'before_workspaces'), (WS_A, ADA['sub'], A_MARK),
                                  (WS_B, BEA['sub'], B_MARK))]


_SETTINGS_STORES = resolution_stores(_seed_settings)


@contextmanager
def settings_world(lambda_context: Any) -> Generator[World]:
    import settings_handler
    from shared.erasure_scope import no_platform_admin_entry
    from shared.workspace_request import RequestWorkspace

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _SETTINGS_STORES)
        aggregates, jobs = _tables('aggregates', 'jobs')
        stack.enter_context(patch.object(settings_handler, 'aggregates_table', aggregates))
        invoke = MagicMock(name='invoke_lambda_async')
        stack.enter_context(patch.object(settings_handler, 'CATEGORY_REPROCESS_FUNCTION', 'voc-category-reprocess'))
        # The erasure's worker (its async invoke is the ``lambda`` double, like the reprocess's) and the erasure routes'
        # own resolver over the world's voc-workspaces, members only as in the module (shared/erasure_scope.py).
        stack.enter_context(patch.object(settings_handler, 'RETENTION_FUNCTION', 'voc-retention'))
        (workspaces,) = _tables('workspaces')
        stack.enter_context(patch.object(settings_handler, '_erasure_workspace', RequestWorkspace(
            table=lambda: workspaces, confirm_platform_admin=no_platform_admin_entry)))
        stack.enter_context(patch.object(settings_handler, 'invoke_lambda_async', invoke))
        # (8.00.00) The agents' memory lift (shared/erasure_lift.py): the engineering agents on (voc-engineering, the
        # seeded tombstones), the user pool's one erased account, and the world's voc-workspaces for a workspace's
        # audit row.
        from shared import erasure_lift
        stack.enter_context(patch.dict('os.environ', {'ENGINEERING_TABLE': 'engineering',
                                                      'USER_POOL_ID': 'us-east-1_pool'}))
        stack.enter_context(patch.object(erasure_lift, 'get_dynamodb_client',
                                         return_value=boto3.client('dynamodb', region_name='us-east-1')))
        stack.enter_context(patch.object(erasure_lift, 'get_cognito_idp_client',
                                         return_value=_ErasedPersonDirectory()))
        stack.enter_context(patch.object(erasure_lift, 'get_workspaces_table', return_value=workspaces))
        # (8.00.00, G135) the counters' rebuild (shared/aggregates_rebuild_routes.py): its worker, by name.
        stack.enter_context(patch('shared.aggregates_rebuild_routes.invoke_lambda_async', invoke))
        stack.enter_context(patch.dict('os.environ', {'AGGREGATES_REBUILD_FUNCTION': 'voc-aggregates-rebuild'}))
        stack.enter_context(patch('shared.assist_jobs.get_jobs_table', return_value=jobs))
        assist = stack.enter_context(patch('shared.assist_jobs.invoke_lambda_async'))
        stack.enter_context(patch.dict('os.environ', {'ASSIST_WORKER_FUNCTION': 'voc-settings-assist'}))
        # The morning brief's Refresh queues its build (moto's SQS, 8.00.00).
        queue = boto3.client('sqs', region_name='us-east-1').create_queue(QueueName='voc-briefing')['QueueUrl']
        stack.enter_context(patch.dict('os.environ', {'BRIEFING_QUEUE_URL': queue}))
        # The agent decision email (8.00.00, G258) is on, as with -c emailFrom, so its PUT saves inside A.
        stack.enter_context(patch.dict('os.environ', {'AGENT_DECISION_MAIL': 'on'}))
        # The AI model routes' calls to Bedrock and Service Quotas (8.00.00): one answer each, no AWS call.
        stack.enter_context(patch.object(settings_handler.model_capacity, 'probe_model',
                                         return_value={'model_id': _PICKED_MODEL, 'status': 'available', 'ok': True}))
        stack.enter_context(patch.object(settings_handler.model_capacity, 'capacity_overview', return_value=[]))
        stack.enter_context(patch.object(settings_handler.image_model_status, 'image_capacity', return_value=None))
        yield World(call=_caller(settings_handler, lambda_context),
                    doubles={'cognito': cognito, 'lambda': invoke, 'assist': assist})


#: A member of each workspace whose category access its admins set, and a user who exists nowhere (7.456.00).
_ACCESS_USER_IDS = {'A': {'username': 'vic'}, 'B': {'username': f'{B_MARK}-bea'}, UNKNOWN: {'username': 'nobody'}}


def _users_cognito() -> MagicMock:
    """The users API's own Cognito double: each seeded member's username to its sub; anyone else is not found."""
    known = {'ada': 'sub-ada', 'vic': 'sub-vic', f'{B_MARK}-bea': BEA['sub']}
    cognito = MagicMock()
    cognito.exceptions.UserNotFoundException = type('UserNotFoundException', (Exception,), {})

    def user_of(Username: str = '', **_pool: str) -> dict[str, Any]:
        if Username not in known:
            raise cognito.exceptions.UserNotFoundException
        return {'Username': Username, 'Enabled': True, 'UserAttributes': [{'Name': 'sub', 'Value': known[Username]}]}

    cognito.admin_get_user.side_effect = user_of
    return cognito


def _seed_users() -> None:
    """Each place's categories and its member's access row, each holding its own words (``users_world``)."""
    from shared.category_access import access_key
    from shared.ws_repo import WorkspaceScope

    aggregates = pk_sk_table('aggregates')
    for pk, mark in (('SETTINGS#categories', 'before_workspaces'), (f'WS#{WS_A}#SETTINGS#categories', A_MARK),
                     (f'WS#{WS_B}#SETTINGS#categories', B_MARK)):
        aggregates.put_item(Item={'pk': pk, 'sk': 'config', 'categories': [{'name': f'{mark}_gear'}]})
    for key, mark in ((access_key('sub-vic', workspace=None), 'before_workspaces'),
                      (access_key('sub-vic', workspace=WorkspaceScope(WS_A)), A_MARK),
                      (access_key(BEA['sub'], workspace=WorkspaceScope(WS_B)), B_MARK)):
        aggregates.put_item(Item={**key, 'categories': [f'{mark}_gear']})


_USERS_STORES = resolution_stores(_seed_users)


@contextmanager
def users_world(lambda_context: Any) -> Generator[World]:
    """The users API's category access (7.456.00): each place's categories and its members' access rows (the
    deployment's, A's and B's, each holding its own words)."""
    import users_handler

    with ExitStack() as stack:
        resolution = _domain_resolution(stack, _USERS_STORES)
        (aggregates,) = _tables('aggregates')
        stack.enter_context(patch.object(users_handler, 'aggregates_table', aggregates))
        cognito = _users_cognito()
        stack.enter_context(patch.object(users_handler, 'cognito', cognito))
        yield World(call=_caller(users_handler, lambda_context), doubles={'cognito': resolution, 'users': cognito},
                    deployment_mark='before_workspaces')


#: A form draft's job id of each workspace, and one in none (shared/assist_jobs.py ``job_`` + 16 hex).
DRAFT_JOB_A = 'job_00000000000000a1'
DRAFT_JOB_B = 'job_00000000000000b1'
_DRAFT_JOB_IDS = {'A': {'job_id': DRAFT_JOB_A}, 'B': {'job_id': DRAFT_JOB_B},
                  UNKNOWN: {'job_id': 'job_00000000000000ff'}}


def _draft_jobs() -> list[dict[str, Any]]:
    """A finished form draft of the deployment (``ASSIST#sub-ada``, A's id) and of each workspace
    (``WS#{ws}#ASSIST#{its admin's sub}``), each result carrying its own scope's words."""
    def row(pk: str, job_id: str, mark: str) -> dict[str, Any]:
        return {'pk': pk, 'sk': f'JOB#{job_id}', 'job_id': job_id, 'job_type': 'assist_form_draft', 'status': 'completed',
                'created_at': '2026-11-18T00:00:00+00:00', 'updated_at': '2026-11-18T00:01:00+00:00',
                'result': {'success': True, 'form': {'name': f'{mark} survey'}}}

    return [row('ASSIST#sub-ada', DRAFT_JOB_A, 'before_workspaces'),
            row(f'WS#{WS_A}#ASSIST#sub-ada', DRAFT_JOB_A, A_MARK),
            row(f'WS#{WS_B}#ASSIST#{BEA["sub"]}', DRAFT_JOB_B, B_MARK)]


#: A form of each workspace, and one in none, that an AI summary may be asked for (7.63.00).
REPORT_FORM_A = 'ff_000000000000000000000000000000a1'
REPORT_FORM_B = 'ff_000000000000000000000000000000b1'
_REPORT_FORM_IDS = {'A': {'form_id': REPORT_FORM_A}, 'B': {'form_id': REPORT_FORM_B},
                    UNKNOWN: {'form_id': 'ff_000000000000000000000000000000ff'}}


def _report_forms() -> list[dict[str, Any]]:
    """A form of the deployment (``FEEDBACK_FORM``, A's id) and of each workspace (``WS#{ws}#FEEDBACK_FORM``)."""
    def row(pk: str, form_id: str, mark: str) -> dict[str, Any]:
        return {'pk': pk, 'sk': f'FORM#{form_id}', 'form_id': form_id, 'name': f'{mark} workshop', 'schema_version': 2}

    return [row('FEEDBACK_FORM', REPORT_FORM_A, 'before_workspaces'),
            row(f'WS#{WS_A}#FEEDBACK_FORM', REPORT_FORM_A, A_MARK),
            row(f'WS#{WS_B}#FEEDBACK_FORM', REPORT_FORM_B, B_MARK)]


#: A micro-feedback form of each workspace, and one in none (7.66.00).
APP_FORM_A = 'ff_000000000000000000000000000000a2'
APP_FORM_B = 'ff_000000000000000000000000000000b2'
_APP_FORM_IDS = {'A': {'form_id': APP_FORM_A}, 'B': {'form_id': APP_FORM_B},
                 UNKNOWN: {'form_id': 'ff_000000000000000000000000000000fe'}}


def _app_feedback_rows() -> list[dict[str, Any]]:
    """A form made from the In-app micro-feedback template and the settings choosing it, of the deployment (A's id)
    and of each workspace, its name carrying the scope's mark."""
    from row_builders import app_feedback_form

    def form(pk: str, form_id: str, mark: str) -> dict[str, Any]:
        return app_feedback_form(pk, form_id, f'{mark} app feedback')

    def settings(pk: str, form_id: str) -> dict[str, Any]:
        return {'pk': pk, 'sk': 'config', 'form_id': form_id, 'enabled': True, 'actions': ['personas']}

    return [form('FEEDBACK_FORM', APP_FORM_A, 'before_workspaces'), settings('SETTINGS#app_feedback', APP_FORM_A),
            form(f'WS#{WS_A}#FEEDBACK_FORM', APP_FORM_A, A_MARK), settings(f'WS#{WS_A}#SETTINGS#app_feedback', APP_FORM_A),
            form(f'WS#{WS_B}#FEEDBACK_FORM', APP_FORM_B, B_MARK), settings(f'WS#{WS_B}#SETTINGS#app_feedback', APP_FORM_B)]


def _adoption_rows() -> list[dict[str, Any]]:
    """The leadership view's rollup item and baselines (7.70.00) of the deployment and of each workspace: counts, and
    a note carrying its scope's mark."""
    def rows(prefix: str, mark: str, started: int) -> list[dict[str, Any]]:
        return [{'pk': f'{prefix}ADOPTION#ROLLUP', 'sk': '2026-11-20', 'rolled_up_at': '2026-11-20T03:05:00+00:00',
                 'months': {'2026-11': {'projects_started': started}}},
                {'pk': f'{prefix}SETTINGS#adoption', 'sk': 'config', 'note': f'{mark} survey',
                 'baselines': {'prd': started}}]

    return [*rows('', 'before_workspaces', 1), *rows(f'WS#{WS_A}#', A_MARK, 2), *rows(f'WS#{WS_B}#', B_MARK, 3)]


def _seed_adoption() -> None:
    """The leadership view's baselines of each place in voc-aggregates (``metrics_world``)."""
    aggregates = pk_sk_table('aggregates')
    for row in _adoption_rows():
        aggregates.put_item(Item=row)


_ADOPTION_STORES = resolution_stores(_seed_adoption)


@contextmanager
def metrics_world(lambda_context: Any) -> Generator[World]:
    """The metrics Lambda (lambda/api/metrics_handler.py) for the leadership view it includes (7.70.00): its own
    workspace resolution (shared/workspace_request.py) and the domain APIs' (shared/request_workspace.py) over the two
    seeded workspaces."""
    import metrics_handler
    from shared.workspace_request import RequestWorkspace

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _ADOPTION_STORES)
        workspaces, aggregates = _tables('workspaces', 'aggregates')
        stack.enter_context(patch.object(metrics_handler, '_workspace', RequestWorkspace(table=lambda: workspaces)))
        stack.enter_context(patch.object(metrics_handler, 'aggregates_table', aggregates))
        yield World(call=_caller(metrics_handler, lambda_context), doubles={'cognito': cognito})


#: A category reprocess job id of each workspace, and one in none (shared/reprocess_jobs.py ``rp_`` + 12 hex).
REPROCESS_JOB_A = 'rp_0000000000a1'
REPROCESS_JOB_B = 'rp_0000000000b1'
_REPROCESS_JOB_IDS = {'A': {'job_id': REPROCESS_JOB_A}, 'B': {'job_id': REPROCESS_JOB_B},
                      UNKNOWN: {'job_id': 'rp_0000000000ff'}}


def _reprocess_jobs() -> list[dict[str, Any]]:
    """A completed job of the deployment (``JOB#category_reprocess``, A's id) and of each workspace
    (``WS#{ws}#JOB#category_reprocess``, naming it), each started by someone of its own scope."""
    def row(pk: str, job_id: str, started_by: str, ws: str | None) -> dict[str, Any]:
        stored = {'pk': pk, 'sk': job_id, 'status': 'completed', 'mode': 'processed', 'days': 0,
                  'include_manual': False, 'scanned': 3, 'updated': 2, 'unchanged': 1, 'skipped_manual': 0,
                  'failed': 0, 'started_by': started_by, 'created_at': '2026-11-12T00:00:00+00:00',
                  'updated_at': '2026-11-12T00:05:00+00:00', 'date_basis': 'processed'}
        return stored if ws is None else {**stored, 'workspace_id': ws}

    return [row('JOB#category_reprocess', REPROCESS_JOB_A, 'before-workspaces-admin', None),
            row(f'WS#{WS_A}#JOB#category_reprocess', REPROCESS_JOB_A, 'ada', WS_A),
            row(f'WS#{WS_B}#JOB#category_reprocess', REPROCESS_JOB_B, f'{B_MARK}-bea', WS_B)]


#: The erasure cases' request (8.00.00): an address no seeded row holds, and a basis without personal data.
ERASED_EMAIL = 'pat@example.com'
ERASURE_BASIS = 'GDPR art. 17 request #123'


def _erasure_jobs() -> list[dict[str, Any]]:
    """A finished erasure of the deployment (``JOB#erasure``) and of each workspace (its own partition, naming it:
    shared/erasure_jobs.py ``job_key``), each started by someone of its own scope, so a list shows its own only."""
    from shared.erasure_jobs import job_key
    from shared.ws_repo import WorkspaceScope

    def row(ws: str | None, job_id: str, started_by: str) -> dict[str, Any]:
        stored = {**job_key(job_id, None if ws is None else WorkspaceScope(ws)), 'job_id': job_id,
                  'status': 'completed', 'field': 'email', 'value_hash': '0' * 64, 'legal_basis': ERASURE_BASIS,
                  'deleted_items': 1, 'deleted_objects': 1, 'started_by': started_by, 'erasure_id': job_id,
                  'created_at': '2026-11-12T00:00:00+00:00', 'finished_at': '2026-11-12T00:05:00+00:00'}
        return stored if ws is None else {**stored, 'workspace_id': ws}

    #: (8.00.00) And each scope's finished erasure whose participants part did not finish, for its resolution
    #: (shared/erasure_resolution.py); the deployment's has A's id, so a request without the header naming it reaches
    #: the deployment's, as the reprocess jobs do.
    unfinished = {'participants_complete': False, 'participants_not_erased': 1}
    return [row(None, 'er_0000000000d1', 'before-workspaces-admin'),
            row(WS_A, 'er_0000000000a1', f'{A_MARK}-ada'),
            row(WS_B, 'er_0000000000b1', f'{B_MARK}-bea'),
            {**row(None, RESOLVABLE_ERASURE_A, 'before-workspaces-admin'), **unfinished},
            {**row(WS_A, RESOLVABLE_ERASURE_A, f'{A_MARK}-ada'), **unfinished},
            {**row(WS_B, RESOLVABLE_ERASURE_B, f'{B_MARK}-bea'), **unfinished}]


#: Each scope's erasure whose participants part an admin resolves (8.00.00), and one in none.
RESOLVABLE_ERASURE_A = 'er_0000000000a2'
RESOLVABLE_ERASURE_B = 'er_0000000000b2'
_RESOLVABLE_ERASURE_IDS = {'A': {'job_id': RESOLVABLE_ERASURE_A}, 'B': {'job_id': RESOLVABLE_ERASURE_B},
                           UNKNOWN: {'job_id': 'er_0000000000ff'}}
#: The erased person's account (8.00.00, the agents' memory lift): a Cognito ``sub``, the key of their tombstones.
ERASED_PERSON = '0b7c6f2e-1a2b-4c3d-8e9f-0123456789ab'


def _agent_memory_tombstones() -> list[dict[str, Any]]:
    """The erased person's refusal to the engineering agents' memory: the deployment's and each workspace's own
    (``AUDIT#tombstone#agent_memory_person`` in voc-engineering, shared/agent_memory_lifts.py ``tombstone_sk``)."""
    from shared.agent_memory_lifts import TOMBSTONE_PK, tombstone_sk

    return [{'pk': TOMBSTONE_PK, 'sk': tombstone_sk(ERASED_PERSON, ws), 'legal_basis': ERASURE_BASIS,
             'deleted_at': '2026-12-01T10:00:00+00:00'} for ws in (None, WS_A, WS_B)]


class _ErasedPersonDirectory:
    """``cognito-idp`` as the agents' memory lift reads it (shared/erasure_lift.py ``_verified_sub``): the erased
    person's one account, by their verified address; anyone else is not found."""

    def admin_get_user(self, *, Username: str, **_pool: Any) -> dict[str, Any]:
        from botocore.exceptions import ClientError

        if Username != ERASED_EMAIL:
            raise ClientError({'Error': {'Code': 'UserNotFoundException', 'Message': 'none'}}, 'AdminGetUser')
        return {'Username': 'pat', 'UserAttributes': [
            {'Name': 'sub', 'Value': ERASED_PERSON}, {'Name': 'email', 'Value': ERASED_EMAIL},
            {'Name': 'email_verified', 'Value': 'true'}]}


def _config_rows(settings_handler: Any, mark: str) -> list[tuple[str, dict[str, str], dict[str, Any]]]:
    """``(kind, the deployment's key, the row's fields)`` of the categories, dimensions and source profiles, each
    value carrying ``mark`` (the scope's own words, so an answer that holds another scope's shows it)."""
    return [
        (settings_handler.CATEGORIES_KIND, settings_handler.CATEGORIES_SETTINGS_KEY,
         {'categories': [{'id': f'cat_{mark}', 'name': f'{mark}_parcels', 'subcategories': []}]}),
        (settings_handler.DIMENSIONS_KIND, settings_handler.DIMENSIONS_SETTINGS_KEY,
         {'dimensions': [{'key': 'region', 'label': 'Region', 'infer': True, 'values': [{'name': f'{mark}_north'}]}]}),
        (settings_handler.SOURCES_KIND, settings_handler.SOURCES_SETTINGS_KEY,
         {'sources': [{'id': 'webscraper', 'label': f'{mark} reviews', 'pii': 'allow', 'restricted': False}]}),
    ]


# ── voc-mcp-tokens-api (lambda/api/mcp_tokens_handler.py): a token minted inside a workspace ──

def _seed_tokens() -> None:
    """The tokens API's empty voc-projects (with its type index) and voc-jobs (``tokens_world``)."""
    from shared.indexes import PROJECTS_BY_TYPE_INDEX

    pk_sk_table('projects', gsi1_index=PROJECTS_BY_TYPE_INDEX)
    pk_sk_table('jobs')


_TOKENS_STORES = resolution_stores(_seed_tokens)


@contextmanager
def tokens_world(lambda_context: Any) -> Generator[World]:
    import mcp_tokens_handler
    from shared import mcp_oauth_consent_routes, mcp_oauth_routes

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _TOKENS_STORES)
        projects, jobs = _tables('projects', 'jobs')
        stack.enter_context(patch.object(mcp_tokens_handler, 'get_projects_table', return_value=projects))
        stack.enter_context(patch.object(mcp_tokens_handler, 'get_jobs_table', return_value=jobs))
        stack.enter_context(patch.dict(mcp_tokens_handler._index_state, {'complete': False}))
        # (8.00.00, G113) A deployment whose creator index is complete: the list's own pass (shared/mcp_creator_index.py,
        # test_mcp_tokens_creator_index.py) never runs here, so no route case meets its deployment-wide mark.
        projects.put_item(Item={'pk': 'MCPGTOKEN', 'sk': 'MIGRATION#creator-index'})
        # The OAuth consent routes (the same Lambda): the deployment's OAuth configuration and the same tables.
        stack.enter_context(oauth_env())
        for module in (mcp_oauth_consent_routes, mcp_oauth_routes):
            stack.enter_context(patch.object(module, 'get_projects_table', return_value=projects))
            stack.enter_context(patch.object(module, 'get_jobs_table', return_value=jobs))
        yield World(call=_caller(mcp_tokens_handler, lambda_context), doubles={'cognito': cognito})


#: A sign-in request of the deployment's web client (shared/test/mcp_oauth_fixtures.py): the same in every workspace.
_AUTHORIZE_QUERY = urlencode({'response_type': 'code', 'client_id': CLIENTS['web'], 'redirect_uri': WEB_CALLBACK,
                              'state': 'client-state', 'code_challenge': 'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM',
                              'code_challenge_method': 'S256'})


_MEMBER_IDS = {'A': {'sub': 'sub-vic'}, 'B': {'sub': f'sub-{B_MARK}-bo'}, UNKNOWN: {'sub': 'sub-nobody'}}


def _members_cursor(ws: str, sub: str) -> str:
    """The members list's next-page cursor after ``sub`` (shared/workspace_members.py ``list_members``)."""
    from shared.feedback_cursor import encode_key_cursor

    return encode_key_cursor({'pk': f'WS#{ws}', 'sk': f'MEMBER#{sub}'})


#: A page cursor is an id of the workspace it came from: B's under A's header is refused like one from nowhere.
_CURSOR_IDS = {'A': {'cursor': _members_cursor(WS_A, 'sub-ada')},
               'B': {'cursor': _members_cursor(WS_B, f'sub-{B_MARK}-bea')},
               UNKNOWN: {'cursor': _members_cursor(WS_UNKNOWN, 'sub-nobody')}}

_A_ROLE = 'a workspace role (admin, editor or viewer), the same words in every workspace'
#: A hard delete's stated basis (shared/workspace_deletes.py: no personal data).
_DELETE_BASIS = 'Customer contract ended (ticket 4512)'

#: handler file -> the world its routes run in.
# ── voc-chat-api (lambda/api/chat_handler.py): the caller's conversations inside a workspace ──

#: Each caller's conversation in each partition: the deployment's (no workspace), A's and B's. A conversation id is
#: the caller's own name for it, so the deployment's partition holds one under A's id too (check 3 reads it).
_CONVERSATION_IDS = {'A': {'conversation_id': 'conv_a'}, 'B': {'conversation_id': 'conv_b'},
                     UNKNOWN: {'conversation_id': 'conv_unknown'}}


def _conversation(pk: str, conversation_id: str, title: str) -> dict:
    return {'pk': pk, 'sk': f'CONV#{conversation_id}', 'conversation_id': conversation_id, 'kind': 'assistant',
            'title': title, 'messages_json': '[]', 'page_json': '{}', 'pending_json': '[]', 'message_count': 0,
            'created_at': '2026-11-01T00:00:00+00:00', 'updated_at': '2026-11-01T00:00:00+00:00', 'revision': 1}


def _seed_chat() -> None:
    """Ada's conversation in the deployment's partition and in A's, and Bea's in B's (``chat_world``)."""
    conversations = pk_sk_table('conversations')
    conversations.put_item(Item=_conversation('USER#sub-ada', 'conv_a', 'Before workspaces'))
    conversations.put_item(Item=_conversation(f'WS#{WS_A}#USER#sub-ada', 'conv_a', f'{A_MARK} returns'))
    conversations.put_item(Item=_conversation(f'WS#{WS_B}#USER#sub-{B_MARK}-bea', 'conv_b', f'{B_MARK} chains'))


_CHAT_STORES = resolution_stores(_seed_chat)


@contextmanager
def chat_world(lambda_context: Any) -> Generator[World]:
    import chat_handler

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _CHAT_STORES)
        (conversations,) = _tables('conversations')
        stack.enter_context(patch.object(chat_handler, 'conversations_table', conversations))
        yield World(call=_caller(chat_handler, lambda_context), doubles={'cognito': cognito})


# ── voc-memory-api (lambda/api/memory_handler.py): a workspace's memories ──

#: The memories each route acts on, in A, in B and in neither, by the state the route needs; the deployment's
#: partitions hold the same ids (check 3 reads them there), with nothing of A's in them.
_MEMORY_STATES = {'memory_id': 'active', 'other_id': 'active', 'archived_id': 'archived', 'review_id': 'proposed'}
_MEMORY_IDS = {
    'A': {name: f'mem_a{n}' for n, name in enumerate(_MEMORY_STATES)},
    'B': {name: f'mem_b{n}' for n, name in enumerate(_MEMORY_STATES)},
    UNKNOWN: {name: f'mem_u{n}' for n, name in enumerate(_MEMORY_STATES)},
}
_IMPORT_IDS = {'A': {'import_id': 'imp_a'}, 'B': {'import_id': 'imp_b'}, UNKNOWN: {'import_id': 'imp_unknown'}}


# ── voc-radar-api (lambda/api/radar_handler.py, lambda/shared/radar_exa_routes.py) ──

#: A brand's id is its label's slug, so the deployment's brand has A's label and id (as the memory world's rows have
#: A's ids): what tells them apart is their reviews' and releases' words (``A_MARK``, ``B_MARK``, none).
_RADAR_LABELS = {'A': 'Ridgeway Gear', 'B': 'Northfork Bikes'}
_RADAR_IDS = {
    'A': {'brand_key': 'ridgeway-gear', 'feedback_id': 'fb_a'},
    'B': {'brand_key': 'northfork-bikes', 'feedback_id': 'fb_b'},
    UNKNOWN: {'brand_key': 'no-such-brand', 'feedback_id': 'fb_unknown'},
}
_RADAR_BRANDS = {'brands': [{'label': 'Trailhead Supply', 'domains': ['trailhead.example']}]}
_RADAR_SETTINGS = {'cadence': 'weekly', 'max_brands': 5, 'query_cap': 20}
_EXA_KEY = 'example-exa-key-0123'


def _seed_radar_review(radar: Any, radar_store: Any, brand: str, review: dict, workspace: Any) -> None:
    """A review stored in ``workspace``'s Radar (the deployment's without one) by the processor's own writer: the
    review, its marker, its daily counters and, in a workspace, its owner-list rows."""
    radar_store.store_item(radar, brand, radar_store.radar_item(review, brand, workspace=workspace),
                           workspace=workspace)


def _seed_radar() -> None:
    """The deployment's Radar and each workspace's: a brand list, a review and a release each, dated today (the
    default ``epoch`` of seed_once.py keeps a seeded world to its day) (``radar_world``)."""
    from shared import radar_releases, radar_store
    from shared.radar_keys import radar_settings_key
    from shared.ws_repo import WorkspaceScope

    radar = pk_sk_table('radar')
    pk_sk_table('aggregates')
    today = datetime.now(UTC).date().isoformat()
    for side, workspace, mark in (('A', None, 'before workspaces'), ('A', WorkspaceScope(WS_A), A_MARK),
                                  ('B', WorkspaceScope(WS_B), B_MARK)):
        ids, label = _RADAR_IDS[side], _RADAR_LABELS[side]
        brand = ids['brand_key']
        radar.put_item(Item={**radar_settings_key('brands', workspace=workspace), 'brands': [
            {'label': label, 'domains': [f'{brand}.example']}]})
        review = {'feedback_id': ids['feedback_id'], 'date': today, 'source_created_at': today,
                  'category': 'delivery', 'sentiment_label': 'negative', 'original_text': f'{mark} parcel late'}
        _seed_radar_review(radar, radar_store, brand, review, workspace)
        radar.put_item(Item={'pk': radar_releases.release_pk(brand, workspace=workspace), 'sk': f'{today}#r1',
                             'release_id': 'r1', 'brand': brand, 'brand_label': label,
                             'feature': f'{mark} dark mode', 'summary': mark, 'release_date': today,
                             'urls': [f'https://{brand}.example/news'], 'source_kind': 'official'})


_RADAR_STORES = resolution_stores(_seed_radar)


@contextmanager
def radar_world(lambda_context: Any) -> Generator[World]:
    """The deployment's Radar and each workspace's: a brand list, a review and a release each, marked with the
    workspace's word (the deployment's carries none of A's or B's)."""
    import radar_handler
    from shared import aws as shared_aws
    from shared import radar_exa_key, radar_exa_routes

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _RADAR_STORES)
        # A workspace Exa key change's audit row goes to this world's voc-workspaces (shared/tables.py caches a
        # resource per process: left to it, the world's table would stay cached for every later test).
        radar, aggregates, workspaces = _tables('radar', 'aggregates', 'workspaces')
        stack.enter_context(patch.object(radar_handler, 'get_radar_table', return_value=radar))
        stack.enter_context(patch.object(radar_handler, 'get_aggregates_table', return_value=aggregates))
        stack.enter_context(patch.object(radar_handler, 'RADAR_SCAN_FUNCTION', 'voc-radar-scan'))
        stack.enter_context(patch.object(radar_exa_routes, 'get_workspaces_table', return_value=workspaces))
        scans = MagicMock(return_value={})
        stack.enter_context(patch.object(radar_handler, 'invoke_lambda_async', scans))
        # The deployment's key, and each workspace's own beside its credentials (shared/radar_exa_routes.py).
        stack.enter_context(patch.dict('os.environ', {'RADAR_EXA_PARAMETER': '/voc/radar/exa-api-key',
                                                      'WORKSPACE_PARAMETER_PREFIX': _PARAMETER_PREFIX,
                                                      'WORKSPACE_PARAMETER_KEY_ARN': 'arn:aws:kms:us-east-1:1:key/k'}))
        radar_exa_key._ssm.cache_clear()
        stack.callback(radar_exa_key._ssm.cache_clear)
        stack.enter_context(patch.object(shared_aws, '_ssm_client', None))  # a client of this moto session
        yield World(call=_caller(radar_handler, lambda_context), doubles={'cognito': cognito, 'scans': scans})


# ── voc-logs-api (lambda/api/logs_handler.py): the logs routes (its alerts and system routes are the deployment's) ──

#: The one source the logs world enables (``ENABLED_SOURCES``): a plugin of the deployment, the same in every workspace.
LOG_SOURCE = 'webscraper'
#: A scraper's id is its workspace's own; the deployment's runs sit under A's id (the words tell them apart).
_LOG_SCRAPERS = {'A': {'scraper_id': 'scr_a1'}, 'B': {'scraper_id': 'scr_b1'}, UNKNOWN: {'scraper_id': 'scr_ff'}}


def _seed_logs() -> None:
    """Each place's validation and processing rows of ``LOG_SOURCE`` and a scraper's run, written now (``logs_world``;
    the default ``epoch`` keeps a seeded world to its day, well inside any window a logs read takes)."""
    from shared.processing_logs import log_partition
    from shared.ws_repo import WorkspaceScope, scraper_run_pk

    aggregates = pk_sk_table('aggregates')
    recent = datetime.now(UTC).isoformat()
    for side, workspace, mark in (('A', None, 'before workspaces'), ('A', WorkspaceScope(WS_A), A_MARK),
                                  ('B', WorkspaceScope(WS_B), B_MARK)):
        for kind in ('validation', 'processing'):
            aggregates.put_item(Item={'pk': log_partition(kind, LOG_SOURCE, workspace), 'sk': recent,
                                      'message_id': f'msg-{mark}', 'timestamp': recent, 'log_type': kind,
                                      'errors': ['text: too_short']})
        scraper = _LOG_SCRAPERS[side]['scraper_id']
        run_pk = f'SCRAPER_RUN#{scraper}' if workspace is None else scraper_run_pk(workspace, scraper)
        aggregates.put_item(Item={'pk': run_pk, 'sk': f'run-{mark}', 'status': 'completed', 'started_at': recent})


_LOGS_STORES = resolution_stores(_seed_logs)


def system_logs_fake(rows: list[list[dict[str, str]]]) -> FakeLogs:
    """The CloudWatch Logs fake of ``GET /logs/system`` (shared/test/system_logs_fake.py): one Lambda log group of
    this deployment answering ``rows``."""
    return FakeLogs([system_log_group('projects-api')], rows=rows)


def system_logs_search(client: Any, request: Any, *, budget: float) -> dict[str, Any]:
    """shared/system_logs.py ``search`` with ``budget`` (imported here, after the world's environment is set)."""
    from shared.system_logs import search

    return search(client, request, budget=budget)


@contextmanager
def logs_world(lambda_context: Any) -> Generator[World]:
    """The deployment's trail and each workspace's: a validation and a processing row of ``LOG_SOURCE`` and a
    scraper's run, each marked with its scope's word (the deployment's carries none of A's or B's)."""
    import logs_handler

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _LOGS_STORES)
        # A clear's audit row goes to this world's voc-workspaces (shared/tables.py caches a resource per process,
        # which another test's moto session may have made).
        aggregates, workspaces = _tables('aggregates', 'workspaces')
        stack.enter_context(patch.object(logs_handler, 'aggregates_table', aggregates))
        stack.enter_context(patch.object(logs_handler, 'get_workspaces_table', return_value=workspaces))
        stack.enter_context(patch.dict('os.environ', {'ENABLED_SOURCES': f'["{LOG_SOURCE}"]',
                                                      'SYSTEM_LOG_GROUP_PATTERN': SYSTEM_LOG_PATTERN}))
        # GET /logs/system (8.00.00): each place's error line, tagged as the shared logger tags it (moto runs no
        # Logs Insights query); a zero poll budget answers the fake's completed query at once.
        fake_logs = system_logs_fake([
            system_log_row('projects-api', '2026-11-13 09:00:00.000', level='ERROR', message='trail failed',
                           workspace_id='DEPLOYMENT'),
            system_log_row('projects-api', '2026-11-13 09:01:00.000', level='ERROR',
                           message=f'{A_MARK} avatar failed', workspace_id=WS_A),
            system_log_row('projects-api', '2026-11-13 09:02:00.000', level='ERROR',
                           message=f'{B_MARK} avatar failed', workspace_id=WS_B),
        ])
        stack.enter_context(patch.object(logs_handler, '_logs_client', lambda: fake_logs))
        stack.enter_context(patch.object(logs_handler, 'search_system_logs', partial(system_logs_search, budget=0.0)))
        yield World(call=_caller(logs_handler, lambda_context), doubles={'cognito': cognito})


def _seed_memory() -> None:
    """Each place's memories (by the state each route needs) and an import of each, and the empty aggregates and raw
    bucket (``memory_world``)."""
    from shared import memory_store as store
    from shared.indexes import MEMORY_BY_STATUS_INDEX
    from shared.test.memory_fixtures import fake_vector
    from shared.ws_repo import WorkspaceScope

    memory = pk_sk_table('memory', gsi1_index=MEMORY_BY_STATUS_INDEX)
    pk_sk_table('aggregates')
    boto3.client('s3', region_name='us-east-1').create_bucket(Bucket='raw')
    now = datetime(2026, 11, 13, tzinfo=UTC)
    for workspace, ids, mark in ((None, _MEMORY_IDS['A'], 'before workspaces'),
                                 (WorkspaceScope(WS_A), _MEMORY_IDS['A'], A_MARK),
                                 (WorkspaceScope(WS_B), _MEMORY_IDS['B'], B_MARK)):
        for name, memory_id in ids.items():
            statement = f'{mark} buyers ask about {name.replace("_", " ")} refunds'
            found = store.Candidate(statement=statement, kind='product', scope='company', confidence=1.0,
                                    source_kind='user_explicit', source={'type': 'session', 'ref': 'manual'},
                                    supporter='h-seed', workspace=workspace)
            memory.put_item(Item=store.build_item(found, memory_id=memory_id, status=_MEMORY_STATES[name],
                                                  vector=fake_vector(statement), aligned_ids=[], now=now))
    for workspace, import_id, mark in ((None, 'imp_a', 'before workspaces'), (WorkspaceScope(WS_A), 'imp_a', A_MARK),
                                       (WorkspaceScope(WS_B), 'imp_b', B_MARK)):
        memory.put_item(Item={**store.import_key(import_id, workspace=workspace), 'import_id': import_id, 'title': mark,
                              'status': 'done'})


_MEMORY_STORES = resolution_stores(_seed_memory)


@contextmanager
def memory_world(lambda_context: Any) -> Generator[World]:
    import memory_handler
    from shared import memory_categories
    from shared import memory_store as store
    from shared.test.memory_fixtures import _as_detailed, fake_vector, relations_reply

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _MEMORY_STORES)
        stack.enter_context(patch.dict('os.environ', {store.MEMORY_TABLE_ENV: 'memory'}))
        stack.enter_context(patch.object(memory_handler, 'AGGREGATES_TABLE', 'aggregates'))
        # (moto's SQS is not kept with the stores: each world makes its own empty queue)
        queue = boto3.client('sqs', region_name='us-east-1').create_queue(QueueName='memory-extract')['QueueUrl']
        stack.enter_context(patch.object(memory_handler, 'RAW_DATA_BUCKET', 'raw'))
        stack.enter_context(patch.object(memory_handler, 'MEMORY_QUEUE_URL', queue))
        stack.enter_context(patch.object(store, 'embed_text', side_effect=fake_vector))
        stack.enter_context(patch.object(store, 'converse_detailed',
                                         side_effect=_as_detailed(MagicMock(return_value=relations_reply([])))))
        stack.enter_context(patch.object(memory_categories, 'converse_detailed', side_effect=_as_detailed(
            MagicMock(return_value=json.dumps({'categories': []})))))
        store._table_cache.clear()
        store.clear_pool_cache()
        stack.callback(store._table_cache.clear)
        stack.callback(store.clear_pool_cache)
        yield World(call=_caller(memory_handler, lambda_context), doubles={'cognito': cognito})


# ── voc-agents-api (lambda/api/agents_handler.py): a plan approved inside a workspace (7.29.00) ──

#: The smallest plan the approval takes: one write step, no id of any workspace.
_PLAN = {'schema': 'voc-plan/1', 'goal': 'Create a checkout project',
         'steps': [{'id': 's1', 'pack': 'core', 'kind': 'write', 'title': 'Create the project',
                    'write': {'tool': 'create_project', 'args': {'name': 'Checkout'}}, 'produces': ['project_id']}]}
_PLAN_LITERALS = {
    'voc-plan/1': 'the plan schema, the same everywhere',
    'Create a checkout project': "the plan's goal, the approver's words",
    's1': "a step id, the plan's own name for its step",
    'core': 'a tool pack, the same in every workspace',
    'write': 'a step kind',
    'Create the project': "a step's title",
    'create_project': 'a tool name, the same in every workspace',
    'Checkout': "the new project's name, the approver's words",
    'project_id': "the name of an output the step records, not a value",
}


#: The agents and workflows each route acts on (7.80.00, 3g3-a), in A, in B and in neither: an agent and the workflow
#: it runs, a spare workflow no agent runs (an archive needs one), a run waiting for a human (its journal holds one
#: event) and a queued one (a cancel needs one). The deployment holds A's ids too (check 3 reads them there).
_AGENT_IDS = {
    side: {'agent_id': f'ag_{digit * 12}', 'workflow_id': f'wf_{digit * 12}', 'spare_id': f'wf_{digit * 11}1',
           'run_id': f'ar_{digit * 12}', 'queued_id': f'ar_{digit * 11}1'}
    for side, digit in (('A', 'a'), ('B', 'b'), (UNKNOWN, 'f'))
}
#: Without the header the agents are the deployment's, as before (shared/request_workspace.py).
_DEPLOYMENT_AGENTS = "the deployment as before: its own agents and workflows, no workspace's (shared/request_workspace.py)"


def _agent_case(names: tuple[str, ...], **kwargs: Any) -> RouteCase:
    """A case whose path or body names ``names`` of ``_AGENT_IDS`` (a route's own names: ``workflow_id`` for the
    spare workflow on the archive)."""
    rename = kwargs.pop('rename', {})
    return RouteCase(ids={side: {name: ids[rename.get(name, name)] for name in names}
                          for side, ids in _AGENT_IDS.items()},
                     without_a_workspace=_DEPLOYMENT_AGENTS, **kwargs)


#: Without the header a plan is the deployment's, as before: one approved in a workspace is no plan there.
_DEPLOYMENT_PLANS = "the deployment as before: the caller's plans approved outside any workspace, no workspace's"
#: What a plan action may touch beside its META (which names A): its own step and journal rows, under its id.
_PLAN_ROWS_OUTSIDE_A = {('PLAN#', 'STEP#'): "the plan's step rows, under its own id (its META names A)",
                        ('PLAN#', 'EVT#'): "the plan's event rows, under its own id (its META names A)"}


def _plan_case(route: str, name: str, *, body: dict | None) -> RouteCase:
    """A plan route's case: ``plan_id`` in its path is ``name`` of ``_PLAN_IDS`` (``done_id`` for a hide); a step
    route's ``step_id`` is the plan's own step name, the same in every place."""
    step = '<step_id>' in route
    literals = {'s1': "a step id, the plan's own name for its step"} if step else {}
    if body is not None:
        literals[_PLAN_SEEN] = 'the fingerprint of the write the card showed, a hash, the same in every place'
    return RouteCase(ids={side: {'plan_id': ids[name]} for side, ids in _PLAN_IDS.items() if side != 'deployment'},
                     shared={'step_id': 's1'} if step else {}, body=body, literals=literals,
                     without_a_workspace=_DEPLOYMENT_PLANS, deployment_ids={'plan_id': _PLAN_IDS['deployment'][name]},
                     outside_a=_PLAN_ROWS_OUTSIDE_A)


def _trail_definition() -> dict[str, Any]:
    """The built-in template, named: the definition a save or a create sends."""
    from shared import workflow_schema

    return {**workflow_schema.default_template(), 'name': 'Trail flow'}


def _definition_literals(value: Any) -> dict[str, str]:
    """Every leaf of the definition (strings, numbers as text), each a part of the built-in template."""
    if isinstance(value, dict):
        return {leaf: why for item in value.values() for leaf, why in _definition_literals(item).items()}
    if isinstance(value, list):
        return {leaf: why for item in value for leaf, why in _definition_literals(item).items()}
    if isinstance(value, int | float) and not isinstance(value, bool):
        return {str(value): 'a part of the built-in template the admin saved, the same in every workspace'}
    return {value: 'a part of the built-in template the admin saved, the same in every workspace'} \
        if isinstance(value, str) else {}


def _seed_agents(table: Any, scope: Any, ids: dict[str, str], mark: str, owner: str) -> None:
    """One agent of ``scope`` (None: the deployment's) running its workflow, a spare workflow, a run waiting for a
    human with one journal event and a queued run, as shared/agents_store.py writes them (keys from the store)."""
    from shared import agents_store as store
    from shared import workflow_schema
    from shared.ws_repo import agent_registry_pk, agents_index_pk

    stamp = '2026-11-20T09:00:00+00:00'

    def listing(name: str) -> str:
        return name if scope is None else agents_index_pk(scope, name)

    for workflow_id in (ids['workflow_id'], ids['spare_id']):
        definition = {**workflow_schema.default_template(), 'name': f'{mark} flow'}
        revision = {'revision': 1, 'definition': workflow_schema.encode_definition(definition), 'name': definition['name'],
                    'saved_at': stamp, 'saved_by': owner, 'saved_by_username': owner}
        table.put_item(Item={**store.workflow_current_key(workflow_id, workspace=scope), 'gsi1pk': listing('WORKFLOWS'),
                             'gsi1sk': f'{mark} flow#{workflow_id}', 'workflow_id': workflow_id, 'slug': 'flow',
                             'description': '', 'derived_from': None, 'created_at': stamp, 'created_by': owner,
                             'updated_at': stamp, 'updated_by_username': owner, **revision})
        table.put_item(Item={**store.workflow_revision_key(workflow_id, 1, workspace=scope), 'workflow_id': workflow_id,
                             **revision})
    fields = store.normalize_agent({'name': f'{mark} scout', 'workflow_id': ids['workflow_id']}, [])
    table.put_item(Item={**store.agent_key(ids['agent_id'], workspace=scope), 'gsi1pk': listing('AGENTS'),
                         'gsi1sk': fields['name'], 'agent_id': ids['agent_id'], **fields, 'owner_sub': owner,
                         'status': 'active', 'created_by': owner, 'created_at': stamp, 'updated_by': owner,
                         'updated_at': stamp, 'last_run_cursor': stamp, 'runs_total': 2})
    for run_id, status in ((ids['run_id'], 'needs_human'), (ids['queued_id'], 'queued')):
        table.put_item(Item={**store.run_key(ids['agent_id'], run_id, workspace=scope), 'run_id': run_id,
                             'agent_id': ids['agent_id'], 'status': status, 'trigger': 'manual', 'started_at': stamp,
                             'workflow_id': ids['workflow_id'], 'workflow_revision': 1, 'model_calls': 0,
                             'event_seq': 1, 'requested_by': owner})
    events_pk = f'RUN#{ids["run_id"]}' if scope is None else f'{scope.prefix}RUN#{ids["run_id"]}'
    table.put_item(Item={'pk': events_pk, 'sk': 'EVT#00000001', 'run_id': ids['run_id'], 'seq': 1, 'at': stamp,
                         'kind': 'message', 'summary': f'{mark} read the reviews'})
    if scope is not None:
        for sort_key in (f'AGENT#{ids["agent_id"]}', f'WORKFLOW#{ids["workflow_id"]}', f'WORKFLOW#{ids["spare_id"]}'):
            table.put_item(Item={'pk': agent_registry_pk(scope), 'sk': sort_key, 'created_at': stamp})


#: The assistant's plans each plan route acts on (8.00.00), in A, in B, in neither and the deployment's own (plan ids
#: are no workspace's keys, ``PLAN#{id}``, so the deployment holds its own ids: ``deployment_ids``): a running plan
#: whose step ``s1`` waits for its approver, and a finished one (a hide needs one).
_PLAN_IDS = {side: {'plan_id': f'pl_{digit * 12}', 'done_id': f'pl_{digit * 11}1'}
             for side, digit in (('A', 'a'), ('B', 'b'), (UNKNOWN, 'f'), ('deployment', 'd'))}
#: The fingerprint the paused step's card showed (a hash of the write, the same in every place).
_PLAN_SEEN = 'c' * 64


def _seed_plans(table: Any) -> None:
    """Each place's plans as shared/plans_store.py writes them (META, steps), A's and B's naming their workspace, at
    ``PLAN#{id}``: as approved there before 8.00.00, the one location where the route's scope check (``in_scope``),
    not the key, keeps A's plan from another scope (test_a_deployment_request_that_takes_a_workspaces_id_is_caught).
    A plan keyed in its workspace's layer is out of every other scope's reach by its key: api/test/
    test_agents_plans_workspace.py."""
    import json

    from shared import plans_store as ps
    from shared.plan_canonical import canonical_json

    stamp = '2026-11-20T09:00:00+00:00'
    for side, ws, mark, approver in (('A', WS_A, A_MARK, ADA), ('B', WS_B, B_MARK, BEA),
                                     ('deployment', None, 'before workspaces', ADA)):
        plan = {**_PLAN, 'goal': f'{mark} checkout'}
        for plan_id, status in ((_PLAN_IDS[side]['plan_id'], ps.PLAN_RUNNING),
                                (_PLAN_IDS[side]['done_id'], ps.PLAN_COMPLETED)):
            meta = {**ps.plan_key(plan_id), 'plan_id': plan_id, 'status': status, 'goal': plan['goal'],
                    'plan_json': canonical_json(plan), 'fingerprint': ps.plan_fingerprint(plan),
                    'approver_sub': approver['sub'], 'approver_username': approver['cognito:username'],
                    'created_at': stamp, 'updated_at': stamp, 'started_at': stamp, 'model_calls': 0, 'event_seq': 0,
                    'step_count': 1, 'holds_slot': False, 'gsi1pk': f'{ps.CALLER_INDEX_PREFIX}{approver["sub"]}',
                    'gsi1sk': f'{stamp}#{plan_id}', **({'workspace_id': ws} if ws else {})}
            pending = {'tool': 'create_project', 'args': {'name': mark}, 'fingerprint': _PLAN_SEEN, 'reason': 'x'}
            step = {**ps.step_key(plan_id, 's1'), 'plan_id': plan_id, 'step_id': 's1', 'index': 0, 'kind': 'write',
                    'pack': 'core', 'title': f'{mark} project', 'after': [], 'outputs': {}, 'status': (
                        ps.STEP_NEEDS_APPROVAL if status == ps.PLAN_RUNNING else ps.STEP_DONE)}
            if status == ps.PLAN_RUNNING:
                step.update({'pending_json': json.dumps(pending), 'pending_fingerprint': _PLAN_SEEN})
            table.put_item(Item=meta)
            table.put_item(Item=step)


def _seed_agents_world() -> None:
    """Each place's agent, workflows and runs in voc-agents, and the categories in voc-aggregates (``agents_world``)."""
    from shared import agents_store
    from shared.test.agents_fixtures import CATEGORIES
    from shared.ws_repo import WorkspaceScope

    agents = pk_sk_table('agents', gsi1_index=agents_store.AGENTS_INDEX)
    for scope, ids, mark, owner in ((None, _AGENT_IDS['A'], 'before workspaces', 'sub-ada'),
                                    (WorkspaceScope(WS_A), _AGENT_IDS['A'], A_MARK, 'sub-ada'),
                                    (WorkspaceScope(WS_B), _AGENT_IDS['B'], B_MARK, f'sub-{B_MARK}-bea')):
        _seed_agents(agents, scope, ids, mark, owner)
    _seed_plans(agents)
    pk_sk_table('aggregates').put_item(Item={'pk': 'SETTINGS#categories', 'sk': 'config', 'categories': CATEGORIES})


_AGENTS_STORES = resolution_stores(_seed_agents_world)


@contextmanager
def agents_world(lambda_context: Any) -> Generator[World]:
    """The agents Lambda over two seeded workspaces (since 7.80.00 each with its own agent, workflows and runs, and
    the deployment's copies under A's ids), and a plan's approval (7.29.00)."""
    import agents_handler
    from shared import agents_store
    from shared.test.agents_fixtures import STATE_MACHINE_ARN

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _AGENTS_STORES)
        (aggregates,) = _tables('aggregates')
        sfn = MagicMock(name='stepfunctions')
        sfn.start_execution.side_effect = lambda **kw: {'executionArn': f"{STATE_MACHINE_ARN}:{kw['name']}"}
        agents_tables(stack, agents_handler, aggregates, {agents_store.AGENTS_TABLE_ENV: 'agents',
                                                         agents_store.STATE_MACHINE_ENV: STATE_MACHINE_ARN})
        stack.enter_context(patch.object(agents_store, 'stepfunctions_client', return_value=sfn))
        yield World(call=_caller(agents_handler, lambda_context), doubles={'cognito': cognito, 'stepfunctions': sfn})


_A_STATEMENT = 'Buyers want clearer refund timelines'


# ── voc-projects-api's Documents Library (shared/library_routes.py, 7.62.00): a workspace's own library ──

#: The items each route acts on, in A, in B and in neither, by the state it needs (``lib_`` + a 14-digit stamp + 8
#: hex: shared/library_keys.py); the deployment's library holds A's ids too (check 3 reads them there).
_LIBRARY_STATES = {'item_id': 'ready', 'pending_id': 'pending', 'failed_id': 'failed'}
_LIBRARY_IDS = {
    side: {name: f'lib_2026111{n}000000_{digit * 8}' for n, name in enumerate(_LIBRARY_STATES)}
    for side, digit in (('A', 'a'), ('B', 'b'), (UNKNOWN, 'f'))
}
_LIBRARY_TEXT = b'Buyers ask about refunds and delivery times.'


def _seed_library(table: Any, s3: Any, scope: Any, ids: dict[str, str], mark: str, owner: str) -> None:
    from boto3.dynamodb.types import Binary

    from shared.library_keys import chunks_pk, extracted_key, item_key, original_key, slug_key
    from shared.memory_store import encode_embedding
    from shared.test.memory_fixtures import fake_vector

    for name, item_id in ids.items():
        slug = f'{mark.replace(" ", "-")}-{name.replace("_", "-")}'
        table.put_item(Item={**item_key(item_id, workspace=scope), 'item_id': item_id, 'title': f'{mark} report',
                             'slug': slug, 'tags': [], 'filename': 'report.txt', 'content_type': 'text/plain',
                             'format': 'txt', 'bytes': len(_LIBRARY_TEXT), 'status': _LIBRARY_STATES[name],
                             'native': False, 'chunks': 1, 'extracted_chars': len(_LIBRARY_TEXT), 'version': 1,
                             'created_by': {'sub': owner, 'name': owner}, 'created_at': '2026-11-01T00:00:00+00:00'})
        table.put_item(Item={**slug_key(slug, workspace=scope), 'item_id': item_id})
        s3.put_object(Bucket='raw', Key=original_key(item_id, workspace=scope), Body=_LIBRARY_TEXT,
                      ContentType='text/plain')
        if _LIBRARY_STATES[name] == 'ready':
            s3.put_object(Bucket='raw', Key=extracted_key(item_id, workspace=scope), Body=f'{mark} refunds'.encode())
            table.put_item(Item={'pk': chunks_pk(item_id, workspace=scope), 'sk': 'C#00001', 'text': f'{mark} refunds',
                                 'chars': 20, 'embedding': Binary(encode_embedding(fake_vector('refunds')))})


def _seed_library_world() -> None:
    """Each place's library items in voc-projects and their objects in the raw bucket (``library_world``)."""
    from shared.ws_repo import WorkspaceScope

    projects = pk_sk_table('projects')
    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket='raw')
    for scope, ids, mark, owner in ((None, _LIBRARY_IDS['A'], 'before workspaces', 'sub-ada'),
                                    (WorkspaceScope(WS_A), _LIBRARY_IDS['A'], A_MARK, 'sub-ada'),
                                    (WorkspaceScope(WS_B), _LIBRARY_IDS['B'], B_MARK, f'sub-{B_MARK}-bea')):
        _seed_library(projects, s3, scope, ids, mark, owner)


_LIBRARY_STORES = resolution_stores(_seed_library_world)


@contextmanager
def library_world(lambda_context: Any) -> Generator[World]:
    import projects_handler
    from shared import library_index, library_objects, library_routes
    from shared.test.memory_fixtures import fake_vector

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _LIBRARY_STORES)
        projects, workspaces = _tables('projects', 'workspaces')
        library_objects._client.clear()
        stack.callback(library_objects._client.clear)
        invoke_async = MagicMock(name='invoke_lambda_async')
        stack.enter_context(patch.dict('os.environ', {'RAW_DATA_BUCKET': 'raw', 'AWS_REGION': 'us-east-1',
                                                      'ASSIST_WORKER_FUNCTION': 'voc-projects-assist'}))
        stack.enter_context(patch.object(library_routes, 'get_projects_table', return_value=projects))
        stack.enter_context(patch.object(library_routes, 'get_workspaces_table', return_value=workspaces))
        stack.enter_context(patch.object(library_routes, 'invoke_lambda_async', invoke_async))
        stack.enter_context(patch.object(library_index, 'embed_text', side_effect=fake_vector))
        yield World(call=_caller(projects_handler, lambda_context, projects=projects),
                    doubles={'cognito': cognito, 'extraction': invoke_async})


# ── voc-feedback-edit-api (lambda/api/feedback_edit_handler.py): a review's category and dimensions ──

#: A review of each workspace, and the deployment's copy under A's id (a request that names no workspace edits it).
FEEDBACK_A = 'fa1'
FEEDBACK_B = f'{B_MARK}-fb1'
_FEEDBACK_IDS = {'A': {'feedback_id': FEEDBACK_A}, 'B': {'feedback_id': FEEDBACK_B},
                 UNKNOWN: {'feedback_id': 'f-nowhere'}}
#: The deployment edits as before without the header: its own review under A's id, no workspace's.
_DEPLOYMENT_REVIEW = "the deployment as before: its own review under that id, no workspace's (shared/workspace_request.py)"


def _review(prefix: str, feedback_id: str, text: str) -> dict[str, Any]:
    return {'pk': f'{prefix}SOURCE#web', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
            'gsi4pk': f'{prefix}FEEDBACK#{feedback_id}', 'gsi2pk': f'{prefix}CATEGORY#delivery',
            'gsi2sk': '-0.5#2026-01-01T00:00:00Z', 'category': 'delivery', 'subcategory': 'late', 'text': text}


def _seed_feedback_edit() -> None:
    """The categories, a review of each workspace and the deployment's under A's id (``feedback_edit_world``)."""
    from category_access_fixtures import CATEGORIES_CONFIG
    from moto_helpers import feedback_by_id_table

    feedback, aggregates = feedback_by_id_table(), pk_sk_table('aggregates')
    aggregates.put_item(Item=CATEGORIES_CONFIG)
    feedback.put_item(Item=_review('', FEEDBACK_A, 'the deployment review'))
    feedback.put_item(Item=_review(f'WS#{WS_A}#', FEEDBACK_A, f'{A_MARK} parcel came late'))
    feedback.put_item(Item=_review(f'WS#{WS_B}#', FEEDBACK_B, f'{B_MARK} chain slipped'))
    ensure_raw_bucket()  # (8.00.00: an edit is made only once the review's version is kept there)


_FEEDBACK_EDIT_STORES = resolution_stores(_seed_feedback_edit)


@contextmanager
def feedback_edit_world(lambda_context: Any) -> Generator[World]:
    """The feedback edit Lambda over two seeded workspaces, each with one review, and the deployment's review under
    A's id; its resolver (shared/workspace_request.py ``RequestWorkspace``) reads the seeded workspaces afresh."""
    import feedback_edit_handler
    from shared.workspace_request import RequestWorkspace

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _FEEDBACK_EDIT_STORES)
        workspaces, feedback, aggregates = _tables('workspaces', 'feedback', 'aggregates')
        stack.enter_context(patch.object(feedback_edit_handler, '_workspace', RequestWorkspace(table=lambda: workspaces)))
        yield World(call=_caller(feedback_edit_handler, lambda_context, feedback=feedback, aggregates=aggregates),
                    doubles={'cognito': cognito})


# ── voc-feedback-forms-api (lambda/api/feedback_form_handler.py): the signed-in routes of a workspace's forms ──

#: Two forms of each workspace (the second for a comparison), one in none; the deployment's copies of A's two ids (a
#: read without the header reads them; a write there refuses them, ``_refuse_a_workspaces_id``, and only a copy
#: makes that refusal observable) and two forms of the deployment only (a write without the header names them).
#: Every id here has the workspace shape (``_ROUTABLE_FORM_ID``), so the deployment's are looked up and missed; a
#: deployment form of the older shape skips the lookup (test_feedback_form_workspace.py covers that path).
FORM_A, FORM_A2 = 'ff_' + 'a1' * 16, 'ff_' + 'a2' * 16
FORM_B, FORM_B2 = 'ff_' + 'b1' * 16, 'ff_' + 'b2' * 16
FORM_DEPLOYMENT, FORM_DEPLOYMENT2 = 'ff_' + 'd1' * 16, 'ff_' + 'd2' * 16
_DEPLOYMENT_COPIES = (FORM_A, FORM_A2)
_FORM_IDS = {'A': {'form_id': FORM_A}, 'B': {'form_id': FORM_B}, UNKNOWN: {'form_id': 'ff_' + 'f' * 32}}
#: The second forms (and the deployment's second) were made by the import wizard: the import takes their rows.
_IMPORTED_FORMS = frozenset({FORM_A2, FORM_B2, FORM_DEPLOYMENT2})
_IMPORTED_IDS = {'A': {'form_id': FORM_A2}, 'B': {'form_id': FORM_B2}, UNKNOWN: {'form_id': 'ff_' + 'e' * 32}}
_COMPARED_IDS = {'A': {'form_id': FORM_A, 'other': FORM_A2}, 'B': {'form_id': FORM_B, 'other': FORM_B2},
                 UNKNOWN: {'form_id': 'ff_' + 'f' * 32, 'other': 'ff_' + 'e' * 32}}
_DEPLOYMENT_FORM = {'form_id': FORM_DEPLOYMENT}
#: Without the header the forms are the deployment's, as before (shared/workspace_request.py).
_DEPLOYMENT_FORMS = "the deployment as before: its own forms, no workspace's (shared/workspace_request.py)"


#: An import's dry run (it checks the rows and writes nothing): one row of the form's rating question.
_IMPORT_BODY = {'rows': [{'Rating': '4'}], 'mapping': {'Rating': 'q_rating'}, 'dry_run': True,
                'file': {'name': 'export.csv', 'format': 'csv', 'content': 'Rating\n4\n'}}
_IMPORT_LITERALS = {'Rating': 'a column of the uploaded file', '4': 'an answer in the file',
                    'q_rating': "the form's own question id, the same in every form made from the default",
                    'export.csv': 'the file name the admin chose', 'csv': 'the file format',
                    'Rating\n4\n': "the file's text"}


def _seeded_form(pk: str, form_id: str, name: str) -> dict[str, Any]:
    form = {'pk': pk, 'sk': f'FORM#{form_id}', 'form_id': form_id, 'name': name, 'title': name, 'enabled': True,
            'brand_name': 'Acme', 'created_at': '2026-11-01T00:00:00+00:00', 'updated_at': '2026-11-01T00:00:00+00:00'}
    if form_id in _IMPORTED_FORMS:
        # Made by the import wizard (``imported``): the import route takes its rows (and it has no test link).
        form['imported'] = {'from': 'csv', 'at': '2026-11-01T00:00:00+00:00', 'filename': 'export.csv'}
    return form


def _seed_forms() -> None:
    """Each workspace's two forms and their lookup rows, and the deployment's forms (``feedback_forms_world``)."""
    (workspaces,) = _tables('workspaces')
    aggregates = pk_sk_table('aggregates')
    pk_sk_table('feedback')
    for ws, mark, forms in ((WS_A, A_MARK, (FORM_A, FORM_A2)), (WS_B, B_MARK, (FORM_B, FORM_B2))):
        for form_id in forms:
            aggregates.put_item(Item=_seeded_form(f'WS#{ws}#FEEDBACK_FORM', form_id, f'{mark} survey'))
            workspaces.put_item(Item={'pk': f'FORM#{form_id}', 'sk': 'META', 'workspace_id': ws,
                                      'created_at': '2026-11-01T00:00:00+00:00'})
    for form_id in (*_DEPLOYMENT_COPIES, FORM_DEPLOYMENT, FORM_DEPLOYMENT2):
        aggregates.put_item(Item=_seeded_form('FEEDBACK_FORM', form_id, 'the deployment survey'))


_FORMS_STORES = resolution_stores(_seed_forms)


@contextmanager
def feedback_forms_world(lambda_context: Any) -> Generator[World]:
    """The forms Lambda over two seeded workspaces, each with two forms and their lookup rows (``FORM#{id}``), and the
    deployment's forms (copies under A's two ids, and two of its own); its resolver reads the seeded workspaces."""
    from test_feedback_form_workspace import wire_form_handler

    import feedback_form_handler
    from shared.test.source_profile_fixtures import seeded_source_profiles

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _FORMS_STORES)
        # No source profiles configured (the import reads them for its redaction policy).
        stack.enter_context(seeded_source_profiles())
        workspaces, aggregates, feedback = _tables('workspaces', 'aggregates', 'feedback')
        wired = wire_form_handler(stack, {'aggregates': aggregates, 'feedback': feedback, 'workspaces': workspaces})
        yield World(call=_caller(feedback_form_handler, lambda_context),
                    doubles={'cognito': cognito, 'sqs': wired['sqs']})


# ── voc-manual-import-api (lambda/api/manual_import_handler.py): the import wizard and its history ──

#: A parse job and an import run of each workspace and of the deployment. A workspace's job is in its own partition
#: (``WS#{ws}#MANUAL_IMPORT`` / ``JOB#{id}``, shared/manual_import_jobs.py, 8.00.00), the deployment's at
#: ``MANUAL_IMPORT#{id}``, and each names where it started (``_require_job``): without the header A's job is refused
#: as an unknown one, and the deployment's own is read. A run lives in its place's
#: partitions (shared/import_runs.py), so the deployment has its own run under A's run id, which a request without
#: the header reads. Run ids are UUIDs (``get_import_run`` reads no other).
JOB_A, JOB_B, JOB_DEPLOYMENT = 'job-a1', f'job-{B_MARK}1', 'job-d1'
RUN_A = '00000000-0000-4000-8000-0000000000a1'
RUN_B = '00000000-0000-4000-8000-0000000000b1'
_JOB_IDS = {'A': {'job_id': JOB_A}, 'B': {'job_id': JOB_B}, UNKNOWN: {'job_id': 'job-nowhere'}}
_RUN_IDS = {'A': {'run_id': RUN_A}, 'B': {'run_id': RUN_B},
            UNKNOWN: {'run_id': '00000000-0000-4000-8000-0000000000ff'}}
#: Without the header the imports are the deployment's, as before, and its ``admins``' (shared/workspace_request.py
#: ``ResolvedRoutes.require_request_admin``).
_DEPLOYMENT_IMPORTS = "the deployment as before: its own jobs, runs and queue, no workspace's (ResolvedRoutes)"
_IMPORT_CSV = 'id,text,rating\n1,Login fails on iOS,2\n'
_REVIEWED = {'text': 'Nice', 'date': '2026-03-01'}
_REVIEW_LITERALS = {'Nice': 'a review the admin confirmed', '2026-03-01': 'its date'}


def _import_profile(_table: object, source_id: object = None, scope: Any = None) -> dict:
    """Every place keeps the whole file (allow), so each import writes its raw copy where it is made."""
    from shared import source_profiles
    return source_profiles.profile_for([{'id': 'manual_import', 'label': 'Manual', 'pii': 'allow'}],
                                       str(source_id or 'manual_import'), default_pii=None,
                                       workspace=scope is not None)


def _seed_imports(aggregates: Any) -> None:
    """The three places' parse jobs (completed) and import runs (summary and detail rows)."""
    from shared.import_runs import ImportCounts, ImportRun, _rows
    from shared.manual_import_jobs import job_key
    from shared.ws_repo import WorkspaceScope

    for ws, job, run, mark in ((WS_A, JOB_A, RUN_A, A_MARK), (WS_B, JOB_B, RUN_B, B_MARK),
                               (None, JOB_DEPLOYMENT, RUN_A, 'before_workspaces')):
        scope = WorkspaceScope(ws) if ws is not None else None
        job_row = {**job_key(job, scope), 'status': 'completed', 'source_origin': 'example',
                   'source_url': f'https://reviews.example.com/{mark}', 'raw_text': f'{mark} reviews', 'reviews': []}
        aggregates.put_item(Item=job_row if ws is None else {**job_row, 'workspace_id': ws})
        for row in _rows(ImportRun(method='csv', source=f'{mark} file', actor='sub-ada', started_at='2026-11-01T00:00:00+00:00',
                                   counts=ImportCounts(received=1, imported=1), run_id=run),
                         datetime(2026, 11, 1, tzinfo=UTC), scope):
            aggregates.put_item(Item=row)


def _seed_manual_import() -> None:
    """The three places' parse jobs and import runs, an empty voc-feedback and raw bucket (``manual_import_world``)."""
    _seed_imports(pk_sk_table('aggregates'))
    pk_sk_table('feedback')
    boto3.client('s3', region_name='us-east-1').create_bucket(Bucket='raw')


_MANUAL_IMPORT_STORES = resolution_stores(_seed_manual_import)


@contextmanager
def manual_import_world(lambda_context: Any) -> Generator[World]:
    """The manual-import Lambda over two seeded workspaces (their admins only, ``require_request_admin``), each with a
    parse job and an import run, and the deployment's own; raw copies to a moto bucket (in ``table_snapshot``), its
    queue and the parse worker's start as doubles."""
    import manual_import_handler as h
    from shared.workspace_request import RequestWorkspace

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _MANUAL_IMPORT_STORES)
        workspaces, aggregates, feedback = _tables('workspaces', 'aggregates', 'feedback')
        s3 = boto3.client('s3', region_name='us-east-1')
        sqs = MagicMock(name='sqs')
        sqs.send_message_batch.side_effect = lambda Entries, **_k: {'Successful': [{'Id': e['Id']} for e in Entries]}
        parse_worker = MagicMock(name='invoke_lambda_async')
        resolver = RequestWorkspace(table=lambda: workspaces, confirm_platform_admin=lambda _event: False)
        for target, value in (('aggregates_table', aggregates), ('feedback_table', feedback), ('s3', s3),
                              ('sqs', sqs), ('RAW_DATA_BUCKET', 'raw'), ('PROCESSING_QUEUE_URL', 'q'),
                              ('MANUAL_IMPORT_PROCESSOR_FUNCTION', 'parser'), ('invoke_lambda_async', parse_worker)):
            stack.enter_context(patch.object(h, target, value))
        stack.enter_context(patch.object(h._request, 'workspace', resolver))
        stack.enter_context(patch.object(h, 'upload_profile', side_effect=_import_profile))
        # The real writer (conftest.py's autouse ``import_run_rows`` captures the rows): a run a refused request
        # recorded would then be in ``table_snapshot``.
        stack.enter_context(patch('shared.import_runs._put_rows', side_effect=_write_run_rows))
        yield World(call=_caller(h, lambda_context), doubles={'cognito': cognito, 'sqs': sqs, 'parse': parse_worker},
                    deployment_mark='before_workspaces')


# ── voc-s3-import-api (lambda/api/s3_import_handler.py): the import bucket's files and their reprocess runs ──

#: A staged file of each place, named on the wire as ``<source>/<file>`` (the bucket's ``ws/{ws}/<source>/<file>`` in
#: a workspace): A's and the deployment's under the same name (a request without the header names the deployment's
#: own), B's carrying ``B_MARK``. Keys travel %-encoded in the delete's path, as the web app sends them.
_STAGED_A, _STAGED_B, _STAGED_UNKNOWN = 'reviews/june.csv', f'reviews/{B_MARK}.csv', 'reviews/nowhere.csv'
_STAGED_IDS = {'A': {'key': _STAGED_A}, 'B': {'key': _STAGED_B}, UNKNOWN: {'key': _STAGED_UNKNOWN}}
_ENCODED_IDS = {side: {'key': ids['key'].replace('/', '%2F')} for side, ids in _STAGED_IDS.items()}
#: A reprocess run of each place (``WS#{ws}#SOURCE_RUN#s3_import``), and the deployment's own under A's run id.
S3_RUN_A = 'run_s3_import_20261101000000_000000a1'
S3_RUN_B = 'run_s3_import_20261101000000_000000b1'
_S3_RUN_IDS = {'A': {'run_id': S3_RUN_A}, 'B': {'run_id': S3_RUN_B},
               UNKNOWN: {'run_id': 'run_s3_import_20261101000000_000000ff'}}
#: Without the header the bucket's root folders are the deployment's, and its ``admins``', as before.
_DEPLOYMENT_FILES = "the deployment as before: the bucket's own folders and run rows, no workspace's (ResolvedRoutes)"
_S3_IMPORT_BUCKET = 'imports'


def _seed_s3_import(s3: Any, aggregates: Any) -> None:
    """Every place's folders, staged and archived files, and a finished reprocess run."""
    body = b'text,rating\nGreat trail shoes,5\n'
    places = ((f'ws/{WS_A}/', _STAGED_A, A_MARK, f'WS#{WS_A}#SOURCE_RUN#s3_import', S3_RUN_A),
              (f'ws/{WS_B}/', _STAGED_B, B_MARK, f'WS#{WS_B}#SOURCE_RUN#s3_import', S3_RUN_B),
              ('', _STAGED_A, 'before_workspaces', 'SOURCE_RUN#s3_import', S3_RUN_A))
    for prefix, staged, mark, run_pk, run_id in places:
        for key in (staged, f'{mark}/{mark}-notes.json', f'processed/reviews/{mark}.csv'):
            s3.put_object(Bucket=_S3_IMPORT_BUCKET, Key=f'{prefix}{key}', Body=body)
        s3.put_object(Bucket=_S3_IMPORT_BUCKET, Key=f'{prefix}{mark}-inbox/', Body=b'')
        # (the deployment's run names its own file: a read of it inside A would show its mark)
        aggregates.put_item(Item={'pk': run_pk, 'sk': run_id, 'status': 'completed', 'items_found': 3,
                                  'started_at': '2026-11-01T00:00:00+00:00', 'errors': [],
                                  'completed_at': '2026-11-01T00:01:00+00:00',
                                  'file_key': staged if prefix else f'reviews/{mark}.csv'})


def _seed_s3_import_world() -> None:
    """The import bucket with every place's files, and each place's reprocess run (``s3_import_world``)."""
    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=_S3_IMPORT_BUCKET)
    _seed_s3_import(s3, pk_sk_table('aggregates'))


_S3_IMPORT_STORES = resolution_stores(_seed_s3_import_world)


@contextmanager
def s3_import_world(lambda_context: Any) -> Generator[World]:
    """The S3-import Lambda over two seeded workspaces (their admins only, ``require_request_admin``): a moto import
    bucket holding A's, B's and the deployment's folders and files (in ``table_snapshot``), each place's reprocess
    run, and the ingestor's invoke as a double."""
    import s3_import_handler as h
    from shared import s3_import_runs
    from shared.workspace_request import RequestWorkspace

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _S3_IMPORT_STORES)
        workspaces, aggregates = _tables('workspaces', 'aggregates')
        s3 = boto3.client('s3', region_name='us-east-1')
        ingestor = MagicMock(name='invoke_lambda_async')
        resolver = RequestWorkspace(table=lambda: workspaces, confirm_platform_admin=lambda _event: False)
        for target, value in (('s3_client', s3), ('S3_IMPORT_BUCKET', _S3_IMPORT_BUCKET),
                              ('S3_IMPORT_INGESTOR_FUNCTION', 'ingestor')):
            stack.enter_context(patch.object(h, target, value))
        stack.enter_context(patch.object(s3_import_runs, 'invoke_lambda_async', ingestor))
        stack.enter_context(patch.object(h._request, 'workspace', resolver))
        # The deployment enables the s3_import plugin, so both (active) workspaces have it on: deployment-only, no
        # PLUGIN# row (an import there needs it, s3_import_handler.py; shared/workspace_plugin_settings.py).
        stack.enter_context(patch.dict('os.environ', {'ENABLED_SOURCES': '["s3_import"]'}))
        yield World(call=_caller(h, lambda_context, aggregates=aggregates),
                    doubles={'cognito': cognito, 'ingestor': ingestor}, deployment_mark='before_workspaces')


# ── voc-data-explorer-api (lambda/api/data_explorer_handler.py): the raw bucket's objects and feedback edits ──

#: The raw bucket's name as the handler's catalogue holds it (``AVAILABLE_BUCKETS``, from the test environment).
_EXPLORER_BUCKET = 'test-raw-data-bucket'
#: A raw object of each place, named on the wire relative to the place's root (``ws/{ws}/`` in a workspace): A's and
#: the deployment's under the same name (a request without the header names the deployment's own), B's carrying
#: ``B_MARK``.
_RAW_A, _RAW_B, _RAW_UNKNOWN = 'raw/app/2026/june.json', f'raw/app/2026/{B_MARK}.json', 'raw/app/2026/nowhere.json'
_RAW_IDS = {'A': {'key': _RAW_A}, 'B': {'key': _RAW_B}, UNKNOWN: {'key': _RAW_UNKNOWN}}
#: Without the header the deployment's raw bucket and feedback, its ``admins``', never a workspace's (ResolvedRoutes).
_DEPLOYMENT_EXPLORER = ("the deployment as before: the bucket's own objects (never ws/) and its feedback, no "
                        "workspace's (ResolvedRoutes)")
#: Each place keeps a raw copy of the ``app`` source (allow), so a raw object may be created in each.
_EXPLORER_PROFILES = [{'id': 'app', 'pii': 'allow'}]


def _seed_explorer(s3: Any, feedback: Any) -> None:
    """Every place's raw object and export, and its review (the deployment's under A's id)."""
    for root, key, mark in ((f'ws/{WS_A}/', _RAW_A, A_MARK), (f'ws/{WS_B}/', _RAW_B, B_MARK),
                            ('', _RAW_A, 'before_workspaces')):
        s3.put_object(Bucket=_EXPLORER_BUCKET, Key=f'{root}{key}',
                      Body=json.dumps({'title': f'{mark} trail shoes', 'text': f'{mark} review'}).encode())
        s3.put_object(Bucket=_EXPLORER_BUCKET, Key=f'{root}exports/{mark}.csv', Body=f'{mark} export'.encode())
    feedback.put_item(Item=_review('', FEEDBACK_A, 'before_workspaces review'))
    feedback.put_item(Item=_review(f'WS#{WS_A}#', FEEDBACK_A, f'{A_MARK} parcel came late'))
    feedback.put_item(Item=_review(f'WS#{WS_B}#', FEEDBACK_B, f'{B_MARK} chain slipped'))


def _seed_explorer_world() -> None:
    """The raw bucket with every place's object and export, and each place's review (``data_explorer_world``)."""
    from moto_helpers import feedback_by_id_table

    feedback = feedback_by_id_table()
    pk_sk_table('aggregates')
    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=_EXPLORER_BUCKET)
    _seed_explorer(s3, feedback)


_EXPLORER_STORES = resolution_stores(_seed_explorer_world)


@contextmanager
def data_explorer_world(lambda_context: Any) -> Generator[World]:
    """The Data Explorer Lambda over two seeded workspaces (their admins only, ``require_request_admin``): a moto raw
    bucket holding A's, B's and the deployment's objects and exports (in ``table_snapshot``; a feedback edit's kept
    version lands there too), each place's review, the processing queue as a double (``queue``: each message's
    body, decoded, as its second argument)."""
    import data_explorer_handler as h
    from shared.test.source_profile_fixtures import seeded_source_profiles
    from shared.workspace_request import RequestWorkspace

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _EXPLORER_STORES)
        workspaces, aggregates = _tables('workspaces', 'aggregates')
        s3 = boto3.client('s3', region_name='us-east-1')
        queue = MagicMock(name='queue')
        sqs = MagicMock(name='sqs')
        sqs.send_message.side_effect = lambda QueueUrl, MessageBody: queue(QueueUrl, json.loads(MessageBody))
        resolver = RequestWorkspace(table=lambda: workspaces, confirm_platform_admin=lambda _event: False)
        for target, value in (('s3_client', s3), ('sqs_client', sqs), ('PROCESSING_QUEUE_URL', 'q'),
                              ('dynamodb', boto3.resource('dynamodb', region_name='us-east-1')),
                              ('FEEDBACK_TABLE', 'feedback')):
            stack.enter_context(patch.object(h, target, value))
        stack.enter_context(patch.object(h._request, 'workspace', resolver))
        stack.enter_context(patch.dict('os.environ', {'RAW_DATA_BUCKET': _EXPLORER_BUCKET}))
        stack.enter_context(seeded_source_profiles(_EXPLORER_PROFILES, {WS_A: _EXPLORER_PROFILES,
                                                                        WS_B: _EXPLORER_PROFILES}))
        yield World(call=_caller(h, lambda_context, aggregates=aggregates),
                    doubles={'cognito': cognito, 'queue': queue}, deployment_mark='before_workspaces')


# ── voc-scrapers-api (lambda/api/scrapers_handler.py): a workspace's scrapers, their runs, the URL assist ──

#: A scraper of each workspace (its config row ``WS#{ws}#PLUGIN_CONFIG`` / ``webscraper``) and the deployment's copy of
#: A's id in the shared secret (a request without the header names it); a run row of each under its id, an app
#: connector and a learned review-site method of each place. The parameters' prefix and key are CDK's.
SCRAPER_A, SCRAPER_B = 'acme-reviews', f'{B_MARK}-reviews'
_SCRAPER_IDS = {'A': {'scraper_id': SCRAPER_A}, 'B': {'scraper_id': SCRAPER_B}, UNKNOWN: {'scraper_id': 'nowhere'}}
#: An assist (the URL analysis) of A's admin and of B's, each in its workspace's ``WS#{ws}#ASSIST#{sub}``; the
#: deployment's under A's id, its starter's ``ASSIST#{sub}``.
ASSIST_A, ASSIST_B = 'job_00000000000000c1', 'job_00000000000000c2'
_ASSIST_IDS = {'A': {'job_id': ASSIST_A}, 'B': {'job_id': ASSIST_B}, UNKNOWN: {'job_id': 'job_00000000000000cf'}}
#: The deployment's shared credentials store (a Secrets Manager name, made up; it holds no credential here).
_DEPLOYMENT_STORE = 'shared-api-credentials'
_PARAMETER_PREFIX = '/voc/ws'
#: Without the header the scrapers are the deployment's, in its shared secret, as before (ResolvedRoutes).
_DEPLOYMENT_SCRAPERS = "the deployment as before: its shared secret's scrapers and its run rows (ResolvedRoutes)"
#: Without the header an assist is its starter's own outside any workspace (``ASSIST#{sub}``), as before; inside one
#: it is that workspace's (scrapers_handler.py ``analyze_url``, 8.00.00).
_OWN_ASSIST = "the deployment as before: the caller's own assist outside any workspace (ASSIST#{sub})"
#: What every deployment row of the scrapers world holds (``World.deployment_mark``).
_DEPLOYMENT_MARK = 'deploymentonly'


def _scraper(scraper_id: str, mark: str) -> dict[str, Any]:
    return {'id': scraper_id, 'name': f'{mark} reviews', 'base_url': f'https://reviews.example.com/{scraper_id}',
            'extraction_method': 'jsonld', 'enabled': True}


def _seed_scrapers(aggregates: Any, workspaces: Any, jobs: Any) -> dict[str, str]:
    """Every place's scrapers, app connectors, learned methods and run rows; the webscraper enabled in A and B; the
    two admins' assists. Returns the deployment's shared secret (``<plugin>_configs``)."""
    for ws, scraper_id, mark in ((WS_A, SCRAPER_A, A_MARK), (WS_B, SCRAPER_B, B_MARK)):
        aggregates.put_item(Item={'pk': f'WS#{ws}#PLUGIN_CONFIG', 'sk': 'webscraper',
                                  'configs': json.dumps([_scraper(scraper_id, mark)])})
        aggregates.put_item(Item={'pk': f'WS#{ws}#PLUGIN_CONFIG', 'sk': 'app_reviews_ios',
                                  'configs': json.dumps([{'id': f'{mark}-app', 'app_name': f'{mark} app'}])})
        aggregates.put_item(Item={'pk': f'WS#{ws}#WEB_REVIEWS#METHODS', 'sk': f'{mark}.example.com',
                                  'best_method': 'browser', 'learned_at': '2026-11-15T10:00:00+00:00', 'methods': {}})
        aggregates.put_item(Item={'pk': f'WS#{ws}#SCRAPER_RUN#{scraper_id}', 'sk': 'run_1', 'status': 'completed',
                                  'pages_scraped': 3, 'errors': []})
        workspaces.put_item(Item={'pk': 'PLUGIN#webscraper', 'sk': f'WS#{ws}', 'enabled_by': 'sub-ada',
                                  'enabled_at': '2026-11-13T00:00:00+00:00'})
    aggregates.put_item(Item={'pk': 'WEB_REVIEWS#METHODS', 'sk': f'{_DEPLOYMENT_MARK}.example.com',
                              'best_method': 'browser', 'learned_at': '2026-11-15T10:00:00+00:00', 'methods': {}})
    # (its sk is what the status answers as execution_id: the mark shows there)
    aggregates.put_item(Item={'pk': f'SCRAPER_RUN#{SCRAPER_A}', 'sk': f'run_{_DEPLOYMENT_MARK}', 'status': 'completed',
                              'pages_scraped': 1, 'errors': []})
    # The URL analysis's assist of the deployment's (A's id, no mark of A's) and of each workspace (each the admin's own
    # in its workspace's partition, holding its mark), so a request without the header reaches the deployment's.
    for pk, job_id, mark in (('ASSIST#sub-ada', ASSIST_A, _DEPLOYMENT_MARK),
                             (f'WS#{WS_A}#ASSIST#sub-ada', ASSIST_A, A_MARK),
                             (f'WS#{WS_B}#ASSIST#{BEA["sub"]}', ASSIST_B, B_MARK)):
        jobs.put_item(Item={'pk': pk, 'sk': f'JOB#{job_id}', 'job_id': job_id,
                            'job_type': 'assist_analyze_url', 'status': 'completed',
                            'created_at': '2026-11-18T00:00:00+00:00', 'updated_at': '2026-11-18T00:01:00+00:00',
                            'result': {'success': True, 'container_selector': f'.{mark}-review'}})
    return {'webscraper_configs': json.dumps([_scraper(SCRAPER_A, _DEPLOYMENT_MARK)]),
            'app_reviews_ios_configs': json.dumps([{'id': f'{_DEPLOYMENT_MARK}-app',
                                                     'app_name': f'{_DEPLOYMENT_MARK} app'}])}


def _wire_operator_tables(stack: ExitStack, aggregates: Any, workspaces: Any) -> None:
    """The tables the two operator APIs' shared modules open (the run and circuit rows, the audit, the settings
    store), for the life of ``stack``."""
    for target in ('shared.tables.get_aggregates_table', 'shared.plugin_circuit.get_aggregates_table'):
        stack.enter_context(patch(target, return_value=aggregates))
    stack.enter_context(patch('shared.tables.get_workspaces_table', return_value=workspaces))
    stack.enter_context(patch('shared.workspace_plugin_store.get_dynamodb_resource',
                              return_value=boto3.resource('dynamodb', region_name='us-east-1')))


@contextmanager
def scrapers_world(lambda_context: Any) -> Generator[World]:
    """The scrapers Lambda over two seeded workspaces (their admins write, any member reads): their scraper configs
    and connectors in their own rows, the deployment's in the shared secret (moto's, in ``table_snapshot``); the
    webscraper, the assist worker and the URL check as doubles."""
    import scrapers_handler as h
    from shared.workspace_request import RequestWorkspace

    with ExitStack() as stack:
        cognito = _domain_resolution(stack)
        workspaces = boto3.resource('dynamodb', region_name='us-east-1').Table('workspaces')
        aggregates, jobs = pk_sk_table('aggregates'), pk_sk_table('jobs')
        secrets = boto3.client('secretsmanager', region_name='us-east-1')
        secrets.create_secret(Name=_DEPLOYMENT_STORE, SecretString=json.dumps(_seed_scrapers(aggregates, workspaces, jobs)))
        ssm = boto3.client('ssm', region_name='us-east-1')
        webscraper, assist = MagicMock(name='webscraper'), MagicMock(name='assist_worker')
        resolver = RequestWorkspace(table=lambda: workspaces, confirm_platform_admin=lambda _event: False)
        stack.enter_context(patch.dict('os.environ', {'WORKSPACE_PARAMETER_PREFIX': _PARAMETER_PREFIX,
                                                      'WORKSPACE_PARAMETER_KEY_ARN': 'arn:aws:kms:us-east-1:1:key/k',
                                                      'ASSIST_WORKER_FUNCTION': 'voc-scrapers-assist',
                                                      # (the workspace store opens voc-aggregates by its name)
                                                      'AGGREGATES_TABLE': 'aggregates'}))
        for target, value in (('secretsmanager', secrets), ('ssm', ssm), ('SECRETS_ARN', _DEPLOYMENT_STORE),
                              ('lambda_client', webscraper), ('WEBSCRAPER_FUNCTION_NAME', 'voc-ingestor-webscraper')):
            stack.enter_context(patch.object(h, target, value))
        stack.enter_context(patch.object(h._request, 'workspace', resolver))
        stack.enter_context(patch.object(h, 'validate_url', return_value=(True, '')))
        stack.enter_context(patch.object(h, 'get_aggregates_table', return_value=aggregates))
        _wire_operator_tables(stack, aggregates, workspaces)
        stack.enter_context(patch('shared.assist_jobs.get_jobs_table', return_value=jobs))
        stack.enter_context(patch('shared.assist_jobs.invoke_lambda_async', assist))
        yield World(call=_caller(h, lambda_context),
                    doubles={'cognito': cognito, 'webscraper': webscraper, 'assist': assist},
                    deployment_mark=_DEPLOYMENT_MARK)


# ── voc-integrations-api (lambda/api/integrations_handler.py): a workspace's plugin credentials, app connectors,
#    runs, breakers and learned methods ──

#: The plugins the cases name (``<source>``: the deployment's catalogue, the same id in every place).
_CREDENTIALS_PLUGIN, _RUN_PLUGIN, _METHODS_PLUGIN = 'app_reviews_ios', 'webscraper', 'web_reviews'
#: An app connector of each workspace (its config row of ``app_reviews_ios``) and the deployment's under A's id.
APP_A, APP_B = 'acme-app', f'{B_MARK}-app'
_APP_IDS = {'A': {'app_id': APP_A}, 'B': {'app_id': APP_B}, UNKNOWN: {'app_id': 'nowhere-app'}}
#: A review site each workspace's runs learned how to read (``WS#{ws}#WEB_REVIEWS#METHODS``); the deployment learned
#: A's site too (a clear without A's scope would reach that copy), so A's site names no mark of A's.
SITE_A, SITE_B = 'acme.example.com', f'{B_MARK}.example.com'
_SITE_IDS = {'A': {'domain': SITE_A}, 'B': {'domain': SITE_B}, UNKNOWN: {'domain': 'nowhere.example.com'}}
_PLUGIN_OF_THE_CATALOGUE = 'a plugin of the deployment, the same source id in every place'
_DEPLOYMENT_INTEGRATIONS = ("the deployment as before: its shared secret's credentials and connectors, its own runs, "
                            'breakers and learned methods (ResolvedRoutes)')


def _seed_integrations(aggregates: Any, workspaces: Any, ssm: Any) -> dict[str, str]:
    """Every place's credentials of ``app_reviews_ios`` (a workspace's in its own parameter; each place also holds a
    key named after its mark, which is what the status route answers: key names, no values), app connectors, tripped
    breaker of the webscraper and learned review site; the webscraper enabled in A and B. Returns the deployment's
    shared secret."""
    for ws, app_id, site, mark in ((WS_A, APP_A, SITE_A, A_MARK), (WS_B, APP_B, SITE_B, B_MARK)):
        ssm.put_parameter(Name=f'{_PARAMETER_PREFIX}/{ws}/credentials/{_CREDENTIALS_PLUGIN}',
                          Value=json.dumps({'app_name': f'{mark} App', f'{mark}_note': 'kept'}),
                          Type='SecureString', KeyId='k')
        aggregates.put_item(Item={'pk': f'WS#{ws}#PLUGIN_CONFIG', 'sk': _CREDENTIALS_PLUGIN, 'configs': json.dumps(
            [{'id': app_id, 'app_name': f'{mark} app', 'app_id': '123456789'}])})
        aggregates.put_item(Item={'pk': f'WS#{ws}#CIRCUIT#{_RUN_PLUGIN}', 'sk': 'TRIPPED', 'failure_count': 5,
                                  'tripped_at': '2026-11-01T00:00:00+00:00', 'last_error': f'{mark} error'})
        aggregates.put_item(Item={'pk': f'WS#{ws}#WEB_REVIEWS#METHODS', 'sk': site,
                                  'best_method': 'browser', 'learned_at': '2026-11-15T10:00:00+00:00', 'methods': {}})
        workspaces.put_item(Item={'pk': f'PLUGIN#{_RUN_PLUGIN}', 'sk': f'WS#{ws}', 'enabled_by': 'sub-ada',
                                  'enabled_at': '2026-11-13T00:00:00+00:00'})
    aggregates.put_item(Item={'pk': f'CIRCUIT#{_RUN_PLUGIN}', 'sk': 'TRIPPED', 'failure_count': 5,
                              'tripped_at': '2026-11-01T00:00:00+00:00', 'last_error': f'{_DEPLOYMENT_MARK} error'})
    for site in (f'{_DEPLOYMENT_MARK}.example.com', SITE_A):
        aggregates.put_item(Item={'pk': 'WEB_REVIEWS#METHODS', 'sk': site, 'best_method': 'browser',
                                  'learned_at': '2026-11-15T10:00:00+00:00', 'methods': {}})
    return {f'{_CREDENTIALS_PLUGIN}_app_name': f'{_DEPLOYMENT_MARK} App',
            f'{_CREDENTIALS_PLUGIN}_{_DEPLOYMENT_MARK}_note': 'kept',
            f'{_CREDENTIALS_PLUGIN}_configs': json.dumps(
                [{'id': APP_A, 'app_name': f'{_DEPLOYMENT_MARK} app', 'app_id': '123456789'}])}


@contextmanager
def integrations_world(lambda_context: Any) -> Generator[World]:
    """The integrations Lambda over two seeded workspaces (their admins manage, any member reads the connectors, runs
    and methods): their credentials in their own parameters (moto's SSM, in ``table_snapshot``), their connectors,
    breakers and methods in their own rows, the deployment's in the shared secret and its own rows (all marked);
    the ingestor and EventBridge as doubles; the plugin lists CDK sets."""
    from integrations_fixtures import stub_rule_lookup
    from plugin_manifests import PLUGIN_SECRET_DEFAULTS, PLUGIN_SECRET_KEYS

    import integrations_handler as h
    from shared.workspace_request import RequestWorkspace

    with ExitStack() as stack:
        cognito = _domain_resolution(stack)
        workspaces = boto3.resource('dynamodb', region_name='us-east-1').Table('workspaces')
        aggregates = pk_sk_table('aggregates')
        ssm = boto3.client('ssm', region_name='us-east-1')
        secrets = boto3.client('secretsmanager', region_name='us-east-1')
        secrets.create_secret(Name=_DEPLOYMENT_STORE, SecretString=json.dumps(
            _seed_integrations(aggregates, workspaces, ssm)))
        ingestor, events = MagicMock(name='ingestor'), MagicMock(name='events')
        ingestor.exceptions.ResourceNotFoundException = type('ResourceNotFoundException', (Exception,), {})
        ingestor.invoke.return_value = {'StatusCode': 202}
        stub_rule_lookup(events)
        real_client = boto3.client
        stack.enter_context(patch.dict('os.environ', {
            'WORKSPACE_PARAMETER_PREFIX': _PARAMETER_PREFIX, 'WORKSPACE_PARAMETER_KEY_ARN': 'k',
            'AGGREGATES_TABLE': 'aggregates', h.PLUGIN_DEFAULTS_ENV_VAR: json.dumps(PLUGIN_SECRET_DEFAULTS),
            'PLUGIN_SECRET_KEYS': json.dumps(PLUGIN_SECRET_KEYS)}))
        h._plugin_secret_defaults.cache_clear()
        stack.callback(h._plugin_secret_defaults.cache_clear)
        resolver = RequestWorkspace(table=lambda: workspaces, confirm_platform_admin=lambda _event: False)
        stack.enter_context(patch.object(h._request, 'workspace', resolver))
        for target, value in (('secretsmanager', secrets), ('ssm', ssm), ('SECRETS_ARN', _DEPLOYMENT_STORE),
                              ('events_client', events)):
            stack.enter_context(patch.object(h, target, value))
        stack.enter_context(patch.object(h.boto3, 'client', side_effect=lambda name, *a, **k: (
            ingestor if name == 'lambda' else real_client(name, *a, **k))))
        _wire_operator_tables(stack, aggregates, workspaces)
        yield World(call=_caller(h, lambda_context),
                    doubles={'cognito': cognito, 'ingestor': ingestor, 'events': events},
                    deployment_mark=_DEPLOYMENT_MARK)


# ── voc-metrics-api (lambda/api/metrics_handler.py): the feedback reads and the dashboards' metrics ──

#: One review id in all three places (each its own partitions and text), one more of A's and one only B holds; the
#: counters written by the real aggregator in each place (test_metrics_workspace_reads.py's world, marked).
_FEEDBACK_ITEM_IDS = {'A': {'feedback_id': 'f1'}, 'B': {'feedback_id': 'only-b'}, UNKNOWN: {'feedback_id': 'nowhere'}}
_DEPLOYMENT_METRICS = "the deployment as before: its own reviews and counters, no workspace's (metrics_handler.py)"
#: The metrics routes whose answer is the same in every place of this world, so check 4 cannot tell a
#: deployment-wide answer from A's: the catalogue (static by design: what each stored field means, the same for
#: everyone) and the caller's category scope (no per-place access rule seeded yet: follow-up; pinned meanwhile by
#: test_metrics_workspace_reads.py).
_METRICS_ALIKE_EVERYWHERE = frozenset({'/feedback/access', '/feedback/catalogue'})
_DAYS = {'days': '7'}
#: The release-watch case's launch day: three days before today, so the world's reviews (dated today) are in the
#: 14-day window after it on any day (a fixed day aged out of it: 2026-11-20 went red on 2026-12-04).
_LAUNCH_DAY = (datetime.now(UTC).date() - timedelta(days=3)).isoformat()
_DAYS_LITERAL = {'7': 'a window in days, the same everywhere'}


def _metrics_review(ws: str | None, fid: str, text: str, *, urgency: str = 'low', category: str = 'delivery',
                    minute: int = 0, source: str = 'web') -> dict[str, Any]:
    """A review as the processor stores it, deployment-wide (``ws`` None) or in a workspace (every partition)."""
    from row_builders import metrics_review_row

    from shared.test.clock import today_utc

    return metrics_review_row(f'WS#{ws}#' if ws else '', fid, day=today_utc(), minute=minute, text=text,
                              category=category, urgency=urgency, source=source)


def _metrics_reviews() -> list[dict[str, Any]]:
    return [_metrics_review(None, 'f1', f'{_DEPLOYMENT_MARK} one', urgency='high'),
            _metrics_review(WS_A, 'f1', f'{A_MARK} one', urgency='high'),
            _metrics_review(WS_B, 'f1', f'{B_MARK} one', urgency='high'),
            # (in a category of its own: the counters' answers name their categories, so the mark shows there too)
            _metrics_review(None, 'f2', f'{_DEPLOYMENT_MARK} two', urgency='high', category=_DEPLOYMENT_MARK, minute=1),
            # (three of the deployment's to A's two: its counters differ from A's)
            _metrics_review(None, 'f3', f'{_DEPLOYMENT_MARK} three', category='billing', minute=2),
            _metrics_review(WS_A, 'f4', f'{A_MARK} four', category='billing', minute=3),
            # (B's in a category of its own too: B's counts leaking into an answer show as its mark)
            _metrics_review(WS_B, 'only-b', f'{B_MARK} only one', category=B_MARK, minute=4),
            # A second delivery review of A's and of the deployment's, so each place's similar list is its own.
            _metrics_review(WS_A, 'f5', f'{A_MARK} five', minute=5),
            _metrics_review(None, 'f6', f'{_DEPLOYMENT_MARK} six', minute=6),
            # GitHub issues: two of the deployment's (one in its own category), one of A's, one of B's.
            *(_metrics_review(ws, fid, text, category=category, minute=minute, source='github_issues')
              for ws, fid, text, category, minute in (
                  (None, 'g1', f'{_DEPLOYMENT_MARK} issue', _DEPLOYMENT_MARK, 7),
                  (None, 'g2', f'{_DEPLOYMENT_MARK} issue two', 'billing', 8),
                  (WS_A, 'g3', f'{A_MARK} issue', 'billing', 9), (WS_B, 'g4', f'{B_MARK} issue', B_MARK, 10)))]


def _seed_metrics_reads() -> None:
    """Each place's reviews in voc-feedback and their counters in voc-aggregates, written by the real aggregator
    (``metrics_reads_world``; dated today: the default ``epoch`` keeps a seeded world to its day)."""
    from moto_helpers import indexed_table
    from row_builders import AGGREGATES_INDEXES, FEEDBACK_INDEXES

    from aggregator import handler as aggregator
    from aggregator.test.aggregator_fixtures import stream_record
    from shared.data_version import BatchBump

    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    feedback = indexed_table(dynamodb, 'feedback', FEEDBACK_INDEXES)
    aggregates = indexed_table(dynamodb, 'aggregates', AGGREGATES_INDEXES)
    with ExitStack() as counting:
        for target, value in (('aggregates_table', aggregates), ('IDEMPOTENCY_TABLE', ''),
                              ('_known_earliest_date', None), ('_known_workspace_earliest', {}),
                              ('workspace_active', lambda _scope: True),
                              ('data_changed', BatchBump(aggregator.bump_data_version))):
            counting.enter_context(patch.object(aggregator, target, value))
        for item in _metrics_reviews():
            feedback.put_item(Item=item)
            aggregator.record_handler(stream_record('INSERT', new=item))


#: About 0.3 s of the aggregator's writes a build, the costliest seeding of the suite.
_METRICS_READS_STORES = resolution_stores(_seed_metrics_reads)


@contextmanager
def metrics_reads_world(lambda_context: Any) -> Generator[World]:
    """The metrics Lambda over two seeded workspaces (any member reads): each place's reviews and their counters,
    the deployment's marked; its response cache and categories cache cleared around the world (after the seeding
    or the restore alike, so a restored world reads as a freshly seeded one)."""
    import metrics_handler as h
    from shared.api import clear_categories_cache
    from shared.response_cache import DEFAULT_CACHE
    from shared.workspace_request import RequestWorkspace

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _METRICS_READS_STORES)
        clear_categories_cache()
        DEFAULT_CACHE.clear()
        stack.callback(DEFAULT_CACHE.clear)
        stack.callback(clear_categories_cache)
        workspaces, feedback, aggregates = _tables('workspaces', 'feedback', 'aggregates')
        resolver = RequestWorkspace(table=lambda: workspaces, confirm_platform_admin=lambda _event: False)
        for target, value in (('feedback_table', feedback), ('aggregates_table', aggregates), ('_workspace', resolver)):
            stack.enter_context(patch.object(h, target, value))
        yield World(call=_caller(h, lambda_context), doubles={'cognito': cognito}, deployment_mark=_DEPLOYMENT_MARK)


# ── voc-engagement-api (lambda/api/engagement_handler.py): the feedback boards and their requests (B2a) ──

#: Each place's boards and requests (shared/feature_boards_store.py, feature_requests_store.py): a board with one
#: request by Rhea and her +1, and an empty board (the delete's); the deployment's rows under A's ids (a request
#: that names no workspace reads them, as before).
_REPORTER = 'rhea@example.com'
#: A delete's record (shared/delete_audit.py ``record_before_delete``): the deployment's audit partition, kept, its
#: target naming the workspace (``delete_target``).
_DELETE_AUDIT = {('AUDIT#delete', ''): "the deletes' audit row: kept deployment-wide, its target names A"}
_BOARD_IDS = {
    side: {'board_ref': board, 'empty_board': empty, 'request_id': request,
           # Rhea's own +1 (shared/feature_requests_store.py ``support_id_for``: one key per person and request)
           'support_id': _support_id_for(request, _REPORTER)}
    for side, board, empty, request in (('A', 'brd_0000000a', 'brd_000000ea', 'fr_00000000000000a1'),
                                        ('B', 'brd_0000000b', 'brd_000000eb', 'fr_00000000000000b1'),
                                        (UNKNOWN, 'brd_0000000f', 'brd_000000ef', 'fr_00000000000000f1'))}
#: Each place's project a request is promoted into (8.00.00): A's and B's in their workspace, the deployment's under
#: A's id (``_seed_engagement``).
_PROMOTE_PROJECTS = {'A': 'proj-promote-a', 'B': 'proj-promote-b', UNKNOWN: 'proj-promote-f'}
#: Every board's sign-in pools (engagement_identity.py): the app pool's issuer.
_APP_POOL = 'us-east-1_AppPool1'
_ISSUER = f'https://cognito-idp.us-east-1.amazonaws.com/{_APP_POOL}'


def _seed_boards(requests: Any, scope: Any, ids: Mapping[str, str], mark: str) -> None:
    """One place's board (its name and request carry ``mark``), its empty board, its request by Rhea and her +1."""
    from shared import feature_boards_store as boards
    from shared import feature_requests_store as store
    from shared.feature_board_fields import template_fields, template_statuses

    for board_id, name in ((ids['board_ref'], f'{mark} roadmap'), (ids['empty_board'], f'{mark} archive')):
        requests.put_item(Item={**boards.board_key(board_id, workspace=scope), 'board_id': board_id,
                                'slug': board_id.replace('_', '-'), 'name': name, 'description': '',
                                'template': 'blank', 'fields': template_fields('blank'),
                                'statuses': template_statuses('blank'), 'audience': {'mode': 'company'},
                                'archived': False, 'paused': False,
                                'request_count': 1 if board_id == ids['board_ref'] else 0,
                                'created_at': '2026-11-01T00:00:00Z', 'created_by': 'sub-ada',
                                'updated_at': '2026-11-01T00:00:00Z',
                                'gsi1pk': boards.boards_partition(workspace=scope), 'gsi1sk': name.lower()})
        requests.put_item(Item={**boards.slug_key(board_id.replace('_', '-'), workspace=scope), 'board_id': board_id})
    requests.put_item(Item=boards.seeded_marker_key(workspace=scope))
    request_id = ids['request_id']
    support = store.new_support(request_id, {'name': 'Rhea'}, _REPORTER, is_reporter=True, workspace=scope)
    requests.put_item(Item={**store.request_key(request_id, workspace=scope), 'request_id': request_id,
                            'board_id': ids['board_ref'], 'title': f'{mark} offline mode', 'description': '',
                            'status': template_statuses('blank')[0]['key'], 'fields': {},
                            'reporter_email': _REPORTER, 'reporter_name': 'Rhea',
                            'totals': store.compute_totals([support], 'blank'), 'version': 0,
                            'created_at': '2026-11-01T00:00:00Z', 'updated_at': '2026-11-01T00:00:00Z',
                            'gsi1pk': store.requests_partition(workspace=scope),
                            'gsi1sk': f'2026-11-01T00:00:00Z#{request_id}'})
    requests.put_item(Item=support)


def _board_caller(handler: Any, lambda_context: Any) -> Callable[..., tuple[int, Any]]:
    """``_caller``, each caller signed in through the app pool with a verified address (the boards' identity,
    engagement_identity.py ``board_viewer``)."""
    base = _caller(handler, lambda_context)

    def call(method: str, path: str, *, ws: str | None, body: dict | None = None,
             query: dict[str, str] | None = None, caller: dict = ADA) -> tuple[int, Any]:
        signed_in = {**caller, 'iss': _ISSUER, 'email_verified': 'true',
                     'email': f"{str(caller['sub']).removeprefix('sub-')}@example.com"}
        return base(method, path, ws=ws, body=body, query=query, caller=signed_in)

    return call


def _seed_engagement() -> None:
    """Each place's boards and request (the deployment's under A's ids) and an empty voc-participants
    (``engagement_world``)."""
    from shared.project_writes import project_meta_key
    from shared.ws_repo import WorkspaceScope

    requests = pk_sk_table('requests', gsi1_index='gsi1')
    pk_sk_table('participants', gsi1_index='gsi1')
    # Promote's projects (8.00.00) and the brand its participants' settings read (none: the fallback).
    projects = pk_sk_table('projects')
    pk_sk_table('engagement-aggregates')
    for scope, ids, mark, project_id in (
            (None, _BOARD_IDS['A'], 'before workspaces', _PROMOTE_PROJECTS['A']),
            (WorkspaceScope(WS_A), _BOARD_IDS['A'], A_MARK, _PROMOTE_PROJECTS['A']),
            (WorkspaceScope(WS_B), _BOARD_IDS['B'], B_MARK, _PROMOTE_PROJECTS['B'])):
        _seed_boards(requests, scope, ids, mark)
        projects.put_item(Item={**project_meta_key(project_id, workspace=scope), 'visibility': 'public',
                                'owner_sub': 'sub-owner', 'name': f'{mark} project'})


_ENGAGEMENT_STORES = resolution_stores(_seed_engagement)


@contextmanager
def engagement_world(lambda_context: Any) -> Generator[World]:
    """The engagement Lambda's board routes over two seeded workspaces, each with its boards and a request, and the
    deployment's under A's ids; its resolver (shared/request_workspace.py) reads the seeded workspaces afresh."""
    import engagement_handler
    from shared import engagement_config

    with ExitStack() as stack:
        cognito = _domain_resolution(stack, _ENGAGEMENT_STORES)
        stack.enter_context(patch.dict('os.environ', {
            'FEATURE_REQUESTS_TABLE': 'requests', 'PARTICIPANTS_TABLE': 'participants', 'APP_USER_POOL_ID': _APP_POOL,
            'BOARD_USER_POOL_ID': 'us-east-1_BoardPool1', 'FRONTEND_URL': 'https://voc.example.com',
            'EMAIL_FROM': 'noreply@voc.example.com', 'ENGAGEMENT_FUNCTION': 'voc-engagement-api'}))
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        engagement_config._table.cache_clear()
        stack.callback(engagement_config._table.cache_clear)
        stack.enter_context(patch('shared.engagement_config.get_dynamodb_resource', return_value=resource))
        enrich = MagicMock(name='enrich_invoke')
        stack.enter_context(patch('shared.feature_requests_enrich.invoke_lambda_async', enrich))
        projects, aggregates = _tables('projects', 'engagement-aggregates')
        stack.enter_context(patch('shared.engagement_identity.get_projects_table', return_value=projects))
        stack.enter_context(patch('shared.engagement_config.get_aggregates_table', return_value=aggregates))
        # (8.00.00, G82) a deleted board row's raw sweep: its row in the scope's erasure job partition (voc-aggregates
        # through shared/engagement_config.py, patched above), its invoke
        stack.enter_context(patch('shared.feature_requests_raw_gone.invoke_lambda_async', MagicMock(name='sweep')))
        yield World(call=_board_caller(engagement_handler, lambda_context),
                    doubles={'cognito': cognito, 'enrich': enrich})


WORLDS: dict[str, Callable[[Any], Any]] = {
    'feedback_edit_handler.py': feedback_edit_world,
    'feedback_form_handler.py': feedback_forms_world,
    'manual_import_handler.py': manual_import_world,
    's3_import_handler.py': s3_import_world,
    'data_explorer_handler.py': data_explorer_world,
    'scrapers_handler.py': scrapers_world,
    'integrations_handler.py': integrations_world,
    'metrics_handler.py': metrics_reads_world,
    'workspaces_handler.py': workspaces_world,
    'settings_handler.py': settings_world,
    'users_handler.py': users_world,
    'mcp_tokens_handler.py': tokens_world,
    'chat_handler.py': chat_world,
    'memory_handler.py': memory_world,
    'radar_handler.py': radar_world,
    # Included by the Radar handler: the Exa key routes, refused inside a workspace.
    'radar_exa_routes.py': radar_world,
    'logs_handler.py': logs_world,
    'mcp_oauth_consent_routes.py': tokens_world,
    'agents_handler.py': agents_world,
    # Included by the agents handler (an automation's pause and resume, 7.80.00).
    'agents_engineering_registry_routes.py': agents_world,
    # Included by the settings handler (a feedback form's AI draft, 7.55.00; a form report's AI summary, 7.63.00).
    'forms_v2_draft_routes.py': settings_world,
    'forms_report_routes.py': settings_world,
    # Included by the settings handler (in-app micro-feedback's settings, 7.66.00).
    'app_feedback_routes.py': settings_world,
    # Included by the settings handler (the leadership view's baselines, 7.70.00) and by the metrics handler (its read).
    'adoption_routes.py': settings_world,
    'adoption_metrics_routes.py': metrics_world,
    # Included by the settings handler (8.00.00: a person's agent decision email, G258; the aggregates check and its
    # rebuild, with a reprocess job's changes, S4d).
    'agent_decision_mail_routes.py': settings_world,
    'aggregates_rebuild_routes.py': settings_world,
    # Included by the projects handler (the Documents Library, 7.62.00).
    'library_routes.py': library_world,
    # Included by the engagement handler (the feedback boards and their requests, B2a).
    'feature_boards_routes.py': engagement_world,
    'feature_requests_routes.py': engagement_world,
    # Included by the engagement handler (B2b-1): a board's insights and the search, over the same world.
    'feature_requests_insights_routes.py': engagement_world,
    'feature_requests_search_routes.py': engagement_world,
}

#: (handler file, "METHOD /path") -> how to call it: exactly the workspace-scoped routes.
def _radar_brand_case(**options: Any) -> RouteCase:
    return RouteCase(ids={side: {'brand_key': ids['brand_key']} for side, ids in _RADAR_IDS.items()},
                     without_a_workspace=_AS_BEFORE, **options)


CASES: dict[tuple[str, str], RouteCase] = {
    ('radar_handler.py', 'GET /radar'): RouteCase(
        no_ids="the header is its only id: check 1 (each workspace has its own brands, last scan and settings)",
        without_a_workspace=_AS_BEFORE),
    ('radar_handler.py', 'GET /radar/all'): RouteCase(
        no_ids='the header is its only id: check 1', without_a_workspace=_AS_BEFORE),
    ('radar_handler.py', 'GET /radar/brands'): RouteCase(
        no_ids='the header is its only id: check 1', without_a_workspace=_AS_BEFORE),
    ('radar_handler.py', 'PUT /radar/brands'): RouteCase(
        no_ids='the brands are names and domains the admin typed, the workspace is the header: check 1',
        body=_RADAR_BRANDS, literals={'Trailhead Supply': 'a brand name the admin typed',
                                      'trailhead.example': "a brand's domain the admin typed"},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('radar_handler.py', 'GET /radar/brands/<brand_key>'): _radar_brand_case(),
    ('radar_handler.py', 'GET /radar/brands/<brand_key>/releases'): _radar_brand_case(),
    ('radar_handler.py', 'GET /radar/brands/<brand_key>/compare'): _radar_brand_case(),
    ('radar_handler.py', 'GET /radar/brands/<brand_key>/page'): _radar_brand_case(),
    ('radar_handler.py', 'GET /radar/brands/<brand_key>/reviews'): _radar_brand_case(),
    ('radar_handler.py', 'GET /radar/brands/<brand_key>/reviews/<feedback_id>'): RouteCase(
        ids=_RADAR_IDS, without_a_workspace=_AS_BEFORE),
    ('radar_handler.py', 'GET /radar/settings'): RouteCase(
        no_ids='the header is its only id: check 1', without_a_workspace=_AS_BEFORE),
    ('radar_handler.py', 'PUT /radar/settings'): RouteCase(
        no_ids='the settings are values the admin chose, the workspace is the header: check 1',
        body=_RADAR_SETTINGS, literals={'weekly': 'a cadence the admin chose', '5': 'a brand count the admin chose',
                                        '20': 'a query cap the admin chose'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('radar_handler.py', 'POST /radar/scan'): RouteCase(
        no_ids='the header is its only id: check 1 (the scan event names the workspace)', ok_status=202,
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('radar_exa_routes.py', 'PUT /radar/settings/exa-key'): RouteCase(
        no_ids="the key is text the admin pasted, the workspace is the header: check 1 (the workspace's own key)",
        body={'api_key': _EXA_KEY}, literals={_EXA_KEY: 'an API key the admin pasted, not a row of a workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('radar_exa_routes.py', 'DELETE /radar/settings/exa-key'): RouteCase(
        no_ids="the header is its only id: check 1 (the workspace's own key)", without_a_workspace=_AS_BEFORE,
        deployment_admins_without_a_workspace=True),
    **dict.fromkeys(
        [('logs_handler.py', route) for route in ('GET /logs/validation', 'GET /logs/processing', 'GET /logs/summary')],
        RouteCase(no_ids="the header is its only id: check 1 (each workspace has its own trail)",
                  without_a_workspace=_AS_BEFORE)),
    ('logs_handler.py', 'GET /logs/system'): RouteCase(
        no_ids="the header is its only id: check 1 (a workspace's admins read the lines tagged with their workspace)",
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('logs_handler.py', 'GET /logs/scraper/<scraper_id>'): RouteCase(
        # A's member naming B's scraper reads A's runs of that id: none, exactly as for an unknown one.
        ids=_LOG_SCRAPERS, refused_status=200, without_a_workspace=_AS_BEFORE),
    ('logs_handler.py', 'DELETE /logs/validation/<source>'): RouteCase(
        no_ids="the source is the deployment's, the workspace is the header: check 1 (A's admin clears A's trail)",
        shared={'source': LOG_SOURCE}, literals={LOG_SOURCE: 'a source of the deployment, the same in every workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('workspaces_handler.py', 'GET /me/workspaces/current'): RouteCase(
        no_ids='the header is its only id: check 1'),
    # The rename (7.40.00, shared/workspace_rename.py): A's META, A's listing row and A's members' rows only.
    ('workspaces_handler.py', 'PUT /me/workspaces/current'): RouteCase(
        no_ids='the workspace is the header: check 1 (the new name is text the admin typed)',
        body={'name': 'Acme Renamed'}, literals={'Acme Renamed': 'the new name the admin typed, not an id'}),
    ('workspaces_handler.py', 'GET /me/workspaces/current/members'): RouteCase(
        ids=_CURSOR_IDS, query={'cursor': '{cursor}'}, refused_status=400),
    # A new email from a deployment admin: the path that creates a Cognito account.
    ('workspaces_handler.py', 'POST /me/workspaces/current/members'): RouteCase(
        no_ids='the email names an account of the deployment, not a row of B: adding an account that is also in B '
               'is the design (decision 4, an invitee may already have an account)',
        body={'email': _NO_ACCOUNT, 'role': 'viewer'}, ok_status=201,
        literals={_NO_ACCOUNT: 'an email, not a row of a workspace (no_ids)', 'viewer': _A_ROLE}),
    ('workspaces_handler.py', 'PUT /me/workspaces/current/members/<sub>'): RouteCase(
        ids=_MEMBER_IDS, body={'role': 'editor'}, literals={'editor': _A_ROLE}),
    ('workspaces_handler.py', 'DELETE /me/workspaces/current/members/<sub>'): RouteCase(ids=_MEMBER_IDS),
    ('workspaces_handler.py', 'GET /me/workspaces/current/plugins'): RouteCase(
        no_ids='the header is its only id: check 1 (B enabled the plugin; A lists it as not enabled)'),
    ('workspaces_handler.py', 'PUT /me/workspaces/current/plugins/<plugin_id>'): RouteCase(
        no_ids='the plugin is the deployment\'s, the workspace is the header: check 1',
        shared={'plugin_id': PLUGIN}, literals={PLUGIN: 'a plugin of the deployment, the same in every workspace'},
        # Enabling (since 7.14.00, shared/workspace_plugin_settings.py): A's enable writes A's row only; B's enabled
        # row must stay B's.
        body={'enabled': True}),
    # The export (shared/export_jobs.py): A and B each hold a completed export; A's routes reach A's job rows only.
    ('workspaces_handler.py', 'POST /me/workspaces/current/export'): RouteCase(
        no_ids='the export is new, the workspace is the header: check 1', ok_status=202),
    ('workspaces_handler.py', 'GET /me/workspaces/current/export'): RouteCase(
        no_ids="the header is its only id: check 1 (B's completed export; A reads only its own)"),
    ('workspaces_handler.py', 'POST /me/workspaces/current/export/link'): RouteCase(
        no_ids="the header is its only id: check 1 (a link signed in A names A's export, never B's)"),
    # The hard delete (4d-2, shared/workspace_deletes.py): A's request moves A's META and listing row only.
    ('workspaces_handler.py', 'POST /me/workspaces/current/delete'): RouteCase(
        no_ids="the workspace is the header: check 1 (the slug typed is compared with the header's workspace's)",
        body={'confirm_slug': 'acme', 'legal_basis': _DELETE_BASIS}, ok_status=202,
        literals={'acme': "A's own slug typed as the approval, compared with the header's workspace, never looked up",
                  _DELETE_BASIS: 'the basis the admin typed, kept in the audit rows'}),
    ('settings_handler.py', 'GET /settings/resolved-problems'): RouteCase(
        no_ids='the header is its only id: check 1 (B resolved a problem; A lists only its own)',
        without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'PUT /settings/resolved-problems'): RouteCase(
        no_ids='the problem key is text the user wrote, the workspace is the header: check 1',
        body={'key': PROBLEM_KEY, 'resolved': True},
        literals={PROBLEM_KEY: 'a problem key (category:subcategory:problem text), not a row of a workspace'},
        without_a_workspace=_AS_BEFORE),
    ('mcp_tokens_handler.py', 'POST /connect/tokens'): RouteCase(
        no_ids='the token is new, the workspace is the header: check 1 (minted inside it, the token acts there)',
        body={'name': 'laptop', 'scope': 'read'}, ok_status=200,
        literals={'laptop': 'a name the person typed for their token', 'read': 'a token scope, the same everywhere'},
        without_a_workspace=_AS_BEFORE,
        outside_a={('MCPGTOKEN', 'CREATOR#'): "the person's own index of the tokens they made (CREATOR#{sub}#TOKEN#{id}), per "
                                'person; the token itself names A'}),
    ('mcp_oauth_consent_routes.py', 'POST /connect/oauth/consent'): RouteCase(
        no_ids='the sign-in request is a client of the deployment, the workspace is the header: check 1 (approved '
               'inside it, the sign-in acts there)',
        body={'authorize_query': _AUTHORIZE_QUERY, 'scope': 'read'},
        literals={_AUTHORIZE_QUERY: "a sign-in request of the deployment's web client, the same in every workspace",
                  'read': 'a token scope, the same everywhere'},
        without_a_workspace=_AS_BEFORE),
    ('chat_handler.py', 'GET /chat/conversations/<conversation_id>'): RouteCase(
        ids=_CONVERSATION_IDS, without_a_workspace=_AS_BEFORE),
    ('chat_handler.py', 'DELETE /chat/conversations/<conversation_id>'): RouteCase(
        # A delete of a conversation the caller has none of deletes nothing and answers success, as before.
        ids=_CONVERSATION_IDS, refused_status=200, without_a_workspace=_AS_BEFORE,
        # Reported to voc-lead 2026-11-26 (~/reports/mut-voc-mp2.md): a forms delete is audited in AUDIT#WS#{ws}.
        outside_a={('AUDIT#delete', ''): "the deletes' audit partition, one for every place (shared/delete_audit.py): "
                                         'its row names A only in its target (target.workspace)'}),
    ('chat_handler.py', 'PUT /chat/conversations/<conversation_id>/title'): RouteCase(
        ids=_CONVERSATION_IDS, body={'title': 'Renamed'},
        literals={'Renamed': 'a title the person typed, not a row of a workspace'}, without_a_workspace=_AS_BEFORE),
    ('chat_handler.py', 'POST /chat/conversations/<conversation_id>'): RouteCase(
        no_ids="a conversation id is the caller's own name for it in their own partition (the save creates it), "
               'the workspace is the header: check 1',
        shared={'conversation_id': 'conv_new'}, body={'title': 'Trip notes', 'messages': []},
        literals={'conv_new': "the caller's own name for a new conversation, in their own partition",
                  'Trip notes': 'a title the person typed, not a row of a workspace'},
        without_a_workspace=_AS_BEFORE),
    ('chat_handler.py', 'POST /chat/conversations/<conversation_id>/cancel'): RouteCase(
        no_ids="the Stop marker lands in the caller's own partition under the id they name, the workspace is the "
               'header: check 1',
        shared={'conversation_id': 'conv_a'}, body={'runId': 'run_1'},
        literals={'conv_a': "the caller's own conversation, in their own partition",
                  'run_1': 'the id of a run the stream Lambda started for the caller'},
        without_a_workspace=_AS_BEFORE),
    **{('memory_handler.py', route): RouteCase(
        no_ids="the header is its only id: check 1 (each workspace's memories are its own)",
        query=query, literals=literals, without_a_workspace=_AS_BEFORE)
       for route, query, literals in (
           ('GET /memory', None, {}),
           ('GET /memory/review', None, {}),
           ('GET /memory/conflict-check', {'statement': _A_STATEMENT},
            {_A_STATEMENT: 'a statement the person typed, not a row of a workspace'}))},
    ('memory_handler.py', 'POST /memory/retrieve'): RouteCase(
        no_ids="the query is text, the header is its only id: check 1 (each workspace's memories are its own)",
        body={'query': 'refunds'}, literals={'refunds': 'a question the person asked'},
        without_a_workspace=_AS_BEFORE),
    ('memory_handler.py', 'POST /memory'): RouteCase(
        no_ids='the memory is new, the workspace is the header: check 1',
        body={'scope': 'company', 'statement': _A_STATEMENT},
        literals={'company': 'a memory scope, the same everywhere',
                  _A_STATEMENT: 'a statement the person typed, not a row of a workspace'},
        without_a_workspace=_AS_BEFORE),
    ('memory_handler.py', 'POST /memory/<memory_id>/confirm'): RouteCase(
        ids={side: {'memory_id': ids['memory_id']} for side, ids in _MEMORY_IDS.items()},
        without_a_workspace=_AS_BEFORE),
    **{('memory_handler.py', route): RouteCase(
        ids={side: {'memory_id': ids[name]} for side, ids in _MEMORY_IDS.items()}, body=body, literals=literals,
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True)
       for route, name, body, literals in (
           ('PUT /memory/<memory_id>', 'memory_id', {'kind': 'product'}, {'product': 'a memory kind, the same everywhere'}),
           ('POST /memory/<memory_id>/forget', 'memory_id', None, {}),
           ('POST /memory/<memory_id>/restore', 'archived_id', None, {}),
           ('POST /memory/review/<memory_id>/resolve', 'review_id', {'action': 'keep_both'},
            {'keep_both': 'a review action, the same everywhere'}))},
    ('memory_handler.py', 'POST /memory/merge'): RouteCase(
        ids={side: {'memory_id': ids['memory_id'], 'other_id': ids['other_id']} for side, ids in _MEMORY_IDS.items()},
        body={'ids': ['{memory_id}', '{other_id}'], 'statement': _A_STATEMENT},
        literals={_A_STATEMENT: 'a statement the person typed, not a row of a workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('memory_handler.py', 'POST /memory/imports'): RouteCase(
        no_ids='the page is new, the workspace is the header: check 1 (its record, page and queue message are the '
               "workspace's)",
        body={'title': 'Returns policy', 'content': 'Buyers may return within thirty days.'},
        literals={'Returns policy': 'a page title the curator typed',
                  'Buyers may return within thirty days.': 'a page the curator pasted'},
        ok_status=202, without_a_workspace=_AS_BEFORE,
        deployment_admins_without_a_workspace=True),
    ('memory_handler.py', 'GET /memory/imports/<import_id>'): RouteCase(
        ids=_IMPORT_IDS, without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # A member's category access (7.456.00): each workspace's own rows, set by its admins for its members only; the
    # deployment's without the header, for its admins as before.
    ('users_handler.py', 'GET /users/<username>/category-access'): RouteCase(
        ids=_ACCESS_USER_IDS, without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('users_handler.py', 'PUT /users/<username>/category-access'): RouteCase(
        ids=_ACCESS_USER_IDS, body={'categories': ['other']},
        literals={'other': ('the fallback category every place may grant (shared/category_access.py '
                            'FALLBACK_CATEGORY), not a row of a workspace')},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('settings_handler.py', 'GET /settings/brand'): RouteCase(
        no_ids='the header is its only id: check 1 (each workspace has its own brand)',
        without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'PUT /settings/brand'): RouteCase(
        no_ids='the brand is text the admin wrote, the workspace is the header: check 1',
        body={'brand_name': 'Trailhead'}, literals={'Trailhead': 'a brand name the admin typed, not a row of a workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # The categories, dimensions and source profiles (7.08.00): each workspace's own rows, the deployment's without
    # the header; any member reads, the workspace's admins write.
    ('settings_handler.py', 'GET /settings/categories'): RouteCase(
        no_ids='the header is its only id: check 1 (each workspace has its own categories)',
        without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'PUT /settings/categories'): RouteCase(
        no_ids='the categories are names the admin typed, the workspace is the header: check 1',
        body={'categories': [{'name': 'trail_gear'}]},
        literals={'trail_gear': 'a category name the admin typed, not a row of a workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('settings_handler.py', 'GET /settings/dimensions'): RouteCase(
        no_ids='the header is its only id: check 1 (each workspace has its own dimensions)',
        without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'PUT /settings/dimensions'): RouteCase(
        no_ids='the dimensions are keys and values the admin typed, the workspace is the header: check 1',
        body={'dimensions': [{'key': 'terrain', 'values': [{'name': 'gravel'}]}]},
        literals={'terrain': 'a dimension key the admin typed, not a row of a workspace',
                  'gravel': 'a dimension value the admin typed, not a row of a workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # The AI model picks (8.00.00, shared/model_picks.py): each workspace's own row, over the deployment's default;
    # any member reads, its admins pick, test and read the quotas; without the header the deployment's, as before.
    ('settings_handler.py', 'GET /settings/model'): RouteCase(
        no_ids='the header is its only id: check 1 (each workspace has its own picks)',
        outside_a={('SETTINGS#model_check', 'current'): "the model check's claim (shared/model_check.py): which models "
                   "the AWS account can call, the deployment's, started by any picker's read"},
        without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'PUT /settings/model'): RouteCase(
        no_ids='the model is one of the allowlist, the workspace is the header: check 1',
        body={'surface': _PICKED_SURFACE, 'model_id': _PICKED_MODEL},
        literals={_PICKED_SURFACE: 'an AI surface, the same in every workspace',
                  _PICKED_MODEL: "a model of the deployment's allowlist, the same in every workspace"},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('settings_handler.py', 'POST /settings/model/test'): RouteCase(
        no_ids="the model is one of the allowlist, the workspace is the header: check 1 (one call, no row)",
        body={'model_id': _PICKED_MODEL},
        literals={_PICKED_MODEL: "a model of the deployment's allowlist, the same in every workspace"},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('settings_handler.py', 'GET /settings/model/capacity'): RouteCase(
        no_ids="the header is its only id: check 1 (the AWS account's quotas, the same in every workspace)",
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # The categories' AI suggestions (8.00.00): the workspace's own assist job, started by its admins and polled by
    # its starter inside it (any assist of theirs there: the drafts' rows serve); without the header the deployment's.
    ('settings_handler.py', 'POST /settings/categories/generate'): RouteCase(
        no_ids='the job is new, the workspace is the header: check 1 (B finished a job; A starts its own)',
        body={'company_description': 'Trail bikes and repairs'}, ok_status=202,
        literals={'Trail bikes and repairs': 'a description the admin typed, not a row of a workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('settings_handler.py', 'GET /settings/jobs/<job_id>'): RouteCase(
        ids=_DRAFT_JOB_IDS, without_a_workspace=_AS_BEFORE),
    # The category reprocess (7.13.00): each workspace's own job, its admins start, read and cancel it; without the
    # header the deployment's job, for the deployment's admins, as before.
    ('settings_handler.py', 'POST /settings/categories/reprocess'): RouteCase(
        no_ids='the job is new and replays the workspace the header names: check 1 (B finished a job; A starts its own)',
        body={'mode': 'processed', 'days': 0}, ok_status=202,
        literals={'processed': 'a reprocess mode, the same words in every workspace',
                  '0': 'a window in days (0 = all time), not a row of a workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('settings_handler.py', 'GET /settings/categories/reprocess'): RouteCase(
        no_ids="the header is its only id: check 1 (each workspace sees its own latest job, never B's)",
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('settings_handler.py', 'POST /settings/categories/reprocess/<job_id>/cancel'): RouteCase(
        ids=_REPROCESS_JOB_IDS, without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # The erasure (7.09.00, shared/erasure_scope.py): inside a workspace its member admins start one of its own (its
    # job partition and one-live-erasure lock, the worker's event naming it) and see its own jobs and sources; without
    # the header the deployment's admins and the deployment's jobs, as before.
    ('settings_handler.py', 'POST /settings/erasure'): RouteCase(
        no_ids="the job is new and erases in the header's workspace only: check 1 (B finished one; A starts its own)",
        body={'field': 'email', 'value': ERASED_EMAIL, 'legal_basis': ERASURE_BASIS}, ok_status=202,
        literals={'email': 'a field an erasure matches on, the same in every workspace',
                  ERASED_EMAIL: "the person's address to erase, hashed on the job row, never a row's id",
                  ERASURE_BASIS: 'the legal basis the admin typed, not a row of a workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True, payload_names_a='lambda'),
    ('settings_handler.py', 'GET /settings/erasure'): RouteCase(
        no_ids="the header is its only id: check 1 (each workspace sees its own jobs and sources, never B's)",
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # (8.00.00) An admin's resolution of a finished erasure's unfinished participants part: the job is read in the
    # header's workspace only (its own job partition), recorded in its own AUDIT#WS#; without the header the
    # deployment's job and AUDIT#erasure_resolutions (shared/erasure_resolution.py).
    ('settings_handler.py', 'POST /settings/erasure/<job_id>/resolve-participants'): RouteCase(
        ids=_RESOLVABLE_ERASURE_IDS, body={'reason': ERASURE_BASIS},
        literals={ERASURE_BASIS: 'the reason the admin typed (the legal basis rules), not a row of a workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # (8.00.00) The lift of a person's refusal to the engineering agents' memory: the header's workspace's own
    # tombstone, recorded in its own AUDIT#WS#; without the header the deployment's tombstone and the
    # deployment's erasure resolutions row, as shared/erasure_lift.py writes them.
    ('settings_handler.py', 'POST /settings/erasure/agent-memory-lift'): RouteCase(
        no_ids="the person is the account the address names in the one user pool; the refusal lifted is the header's "
               "workspace's own tombstone: check 1 (A lifts its own, never B's or the deployment's)",
        body={'email': ERASED_EMAIL, 'reason': ERASURE_BASIS},
        literals={ERASED_EMAIL: "the erased person's address, resolved to their account, never a row's id",
                  ERASURE_BASIS: 'the reason the admin typed (the legal basis rules), not a row of a workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # Replay limits (8.00.00, G135): what a workspace's own reprocess job changed, and its own rebuild of its counters
    # (one at a time with its reprocess); without the header the deployment's, for the deployment's admins.
    ('aggregates_rebuild_routes.py', 'GET /settings/categories/reprocess/<job_id>/changes'): RouteCase(
        ids=_REPROCESS_JOB_IDS, without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('aggregates_rebuild_routes.py', 'POST /settings/aggregates/rebuild'): RouteCase(
        no_ids='the job is new and rebuilds the workspace the header names: check 1 (A starts its own)',
        body={'date_from': '2026-11-01', 'date_to': '2026-11-02'}, ok_status=202,
        literals={'2026-11-01': 'a day of the calendar, the same in every workspace',
                  '2026-11-02': 'a day of the calendar, the same in every workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('aggregates_rebuild_routes.py', 'GET /settings/aggregates/rebuild'): RouteCase(
        no_ids="the header is its only id: check 1 (each workspace sees its own rebuild and check, never B's)",
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # A feedback form's AI draft (7.55.00's AI review, round 1: served by the settings API): the workspace's own job,
    # started and polled by its editors and admins; without the header the deployment's, for any signed-in user.
    ('forms_v2_draft_routes.py', 'POST /settings/form-drafts'): RouteCase(
        no_ids='the job is new, the workspace is the header: check 1 (B finished a draft; A starts its own)',
        body={'description': 'Ask riders why they return', 'language': 'en', 'channel': 'link'}, ok_status=202,
        literals={'Ask riders why they return': 'a description the person typed, not a row of a workspace',
                  'en': 'a form language, the same in every workspace',
                  'link': 'a channel, the same words in every workspace'},
        without_a_workspace=_AS_BEFORE),
    ('forms_v2_draft_routes.py', 'GET /settings/form-drafts/<job_id>'): RouteCase(
        ids=_DRAFT_JOB_IDS, without_a_workspace=_AS_BEFORE),
    # A form report's AI summary (7.63.00): only a form of the request's own scope, by its editors and admins; the
    # job and its hourly counter are that scope's; without the header the deployment's form, for any signed-in user.
    ('forms_report_routes.py', 'POST /settings/form-reports'): RouteCase(
        ids=_REPORT_FORM_IDS, ok_status=202, without_a_workspace=_AS_BEFORE,
        # (8.00.00: the form and the view only; the worker reads the stored answers as the starter)
        body={'form_id': '{form_id}', 'filters': {}}),
    # (its poll answers the caller's own assist job of the request's scope, as the drafts' poll does)
    ('forms_report_routes.py', 'GET /settings/form-reports/<job_id>'): RouteCase(
        ids=_DRAFT_JOB_IDS, without_a_workspace=_AS_BEFORE),
    # In-app micro-feedback's settings (7.66.00): each workspace's own row and one of its own forms; any member reads,
    # its admins choose; without the header the deployment's, for the deployment's admins.
    ('app_feedback_routes.py', 'GET /settings/app-feedback'): RouteCase(
        no_ids="the header is its only id: check 1 (B chose its own form; A reads only its own)",
        without_a_workspace=_AS_BEFORE),
    ('app_feedback_routes.py', 'PUT /settings/app-feedback'): RouteCase(
        ids=_APP_FORM_IDS, body={'form_id': '{form_id}', 'enabled': True}, without_a_workspace=_AS_BEFORE,
        deployment_admins_without_a_workspace=True),
    # The leadership view (7.70.00): each workspace's own rollup and baselines, for its admins only; without the header
    # the deployment's, for the deployment's admins.
    ('adoption_metrics_routes.py', 'GET /metrics/adoption'): RouteCase(
        no_ids="the header is its only id: check 1 (B's rollup and note; A reads only its own)",
        query={'from': '2026-11', 'to': '2026-11'},
        literals={'2026-11': 'a month of the calendar, the same in every workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('adoption_routes.py', 'GET /settings/adoption'): RouteCase(
        no_ids="the header is its only id: check 1 (B's own baselines and note)",
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    ('adoption_routes.py', 'PUT /settings/adoption'): RouteCase(
        no_ids='the baselines are numbers and words of the admin, the workspace is the header: check 1',
        body={'note': 'From our own survey'}, literals={'From our own survey': 'a note the admin typed'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # The onboarding buddy and its role playbook (7.66.00): the caller's own row, every workspace; the signals are the
    # request's workspace's (the deployment's without the header).
    ('settings_handler.py', 'GET /settings/my-onboarding'): RouteCase(
        no_ids="the header is its only id: check 1 (the caller's own row; the signals are A's)",
        without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'PUT /settings/my-onboarding'): RouteCase(
        no_ids="the choice is a word of the app, the row the caller's own, the workspace is the header: check 1",
        body={'playbook': 'qa'}, literals={'qa': 'a playbook role, the same in every workspace'},
        without_a_workspace=_AS_BEFORE,
        outside_a={('USERCTX#', 'onboarding'): "the caller's own onboarding row (USERCTX#{sub}), the same in every workspace"}),
    # The morning brief (8.00.00, 3h-S10): the caller's own preferences, brief and card states in the header's
    # workspace (WS#{ws}#BRIEF); without the header the deployment's rows, as before.
    ('settings_handler.py', 'GET /settings/my-briefing'): RouteCase(
        no_ids="the header is its only id: check 1 (the caller's own preferences in A)", without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'PUT /settings/my-briefing'): RouteCase(
        no_ids="the hour is a number of the clock, the row the caller's own, the workspace is the header: check 1",
        body={'hour': 7}, literals={'7': 'an hour of the day, the same in every workspace'},
        without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'GET /settings/my-briefing/brief'): RouteCase(
        no_ids="the header is its only id: check 1 (the caller's own brief in A)", without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'POST /settings/my-briefing/refresh'): RouteCase(
        no_ids="the header is its only id: check 1 (the caller's own brief in A is rebuilt)",
        without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'PUT /settings/my-briefing/cards'): RouteCase(
        no_ids="the day and the card id are the brief's own words, the brief the caller's, the workspace is the "
               'header: check 1',
        body={'day': BRIEF_DAY, 'states': {BRIEF_CARD: 'seen'}},
        literals={BRIEF_DAY: 'a day of the calendar, the same in every workspace',
                  BRIEF_CARD: "a card id the brief writer makes from its kind and day, the same in every workspace",
                  'seen': 'a card state, the same word in every workspace'},
        without_a_workspace=_AS_BEFORE),
    # A person's agent decision email (8.00.00, G258): the caller's own opt-in in the header's workspace
    # (WS#{ws}#AGENTMAIL); without the header the deployment's, as before.
    ('agent_decision_mail_routes.py', 'GET /settings/my-decision-email'): RouteCase(
        no_ids="the header is its only id: check 1 (the caller's own opt-in in A)", without_a_workspace=_AS_BEFORE),
    ('agent_decision_mail_routes.py', 'PUT /settings/my-decision-email'): RouteCase(
        no_ids="the choice is the caller's own, the workspace is the header: check 1",
        body={'enabled': True, 'language': 'fr'}, literals={'fr': 'a UI language, the same in every workspace'},
        without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'GET /settings/sources'): RouteCase(
        no_ids='the header is its only id: check 1 (each workspace has its own source profiles)',
        without_a_workspace=_AS_BEFORE),
    ('settings_handler.py', 'PUT /settings/sources'): RouteCase(
        no_ids="the profile names a source of the deployment's catalogue, the workspace is the header: check 1",
        body={'sources': [{'id': PLUGIN, 'pii': 'redact'}]},
        literals={PLUGIN: 'a plugin of the deployment, the same source id in every workspace',
                  'redact': 'a PII policy, the same words in every workspace'},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    # 7.29.00: the approval resolves the workspace the plan will run in; a member approves there, nobody else.
    **{('library_routes.py', route): RouteCase(
        no_ids="the header is its only id: check 1 (each workspace's library is its own)", query=query,
        literals=literals, without_a_workspace=_AS_BEFORE)
       for route, query, literals in (
           ('GET /projects/library', None, {}),
           ('GET /projects/library/suggest', {'q': 'report'}, {'report': 'what the person typed after #'}))},
    ('library_routes.py', 'POST /projects/library'): RouteCase(
        no_ids='the item is new, the workspace is the header: check 1',
        body={'filename': 'notes.txt', 'content_type': 'text/plain', 'bytes': 12},
        literals={'notes.txt': 'a file name the person chose', 'text/plain': 'a content type',
                  '12': "the file's size in bytes"},
        ok_status=201, without_a_workspace=_AS_BEFORE),
    **{('library_routes.py', route): RouteCase(
        ids={side: {'item_id': ids[name]} for side, ids in _LIBRARY_IDS.items()}, body=body, literals=literals,
        ok_status=ok, without_a_workspace=_AS_BEFORE)
       for route, name, body, literals, ok in (
           ('GET /projects/library/<item_id>', 'item_id', None, {}, 200),
           ('GET /projects/library/<item_id>/text', 'item_id', None, {}, 200),
           ('PUT /projects/library/<item_id>', 'item_id', {'expected_version': 1, 'title': 'Renamed'},
            {'Renamed': 'a title the person typed', '1': 'the version the person read'}, 200),
           ('DELETE /projects/library/<item_id>', 'item_id', None, {}, 200),
           ('POST /projects/library/<item_id>/uploaded', 'pending_id', None, {}, 202),
           ('POST /projects/library/<item_id>/retry', 'failed_id', None, {}, 202))},
    ('library_routes.py', 'POST /projects/library/context'): RouteCase(
        ids={side: {'item_id': ids['item_id']} for side, ids in _LIBRARY_IDS.items()},
        body={'item_ids': ['{item_id}'], 'query': 'refunds'}, literals={'refunds': 'a question the person asked'},
        # An id the workspace does not hold is counted in `missing`, never echoed: B's and an unknown one alike.
        refused_status=200, without_a_workspace=_AS_BEFORE),
    ('agents_handler.py', 'POST /agents/plans'): RouteCase(
        no_ids='the header is its only id: check 1 (the plan is kept with the workspace its approver is a member of)',
        body={'plan': _PLAN}, literals=_PLAN_LITERALS, ok_status=202,
        without_a_workspace='a plan approved without a workspace is the deployment\'s, as before',
        outside_a={('PLANCAP#', 'META'): "the approver's own count of live plans (PLANCAP#{sub}), per person",
                   ('PLAN#', 'STEP#'): "the new plan's step rows, under its own new id (its own row names A)",
                   ('PLAN#', 'EVT#'): "the new plan's event rows, under its own new id (its own row names A)"}),
    # 8.00.00: a plan is listed, read and acted on only in the scope it was approved in (shared/plans_store.py
    # ``in_scope``); its ids are no workspace's keys, so the deployment's plans have their own (``deployment_ids``).
    ('agents_handler.py', 'GET /agents/plans'): RouteCase(
        no_ids="the header is its only id: check 1 (the caller's plans approved in that workspace)",
        without_a_workspace=_DEPLOYMENT_PLANS),
    **{('agents_handler.py', route): _plan_case(route, name, body=body)
       for route, name, body in (('GET /agents/plans/<plan_id>', 'plan_id', None),
                                 ('POST /agents/plans/<plan_id>/cancel', 'plan_id', None),
                                 ('DELETE /agents/plans/<plan_id>', 'done_id', None),
                                 ('POST /agents/plans/<plan_id>/steps/<step_id>/approve', 'plan_id',
                                  {'fingerprint': _PLAN_SEEN}),
                                 ('POST /agents/plans/<plan_id>/steps/<step_id>/decline', 'plan_id', None))},
    # The agents and workflows (7.80.00, 3g3-a): each workspace's own agents, history, workflows and runs; any member
    # reads, its admins write; without the header the deployment's, for the deployment's admins (the writes).
    ('agents_handler.py', 'GET /agents'): RouteCase(
        no_ids="the header is its only id: check 1 (B's agent; A lists its own, none seeded there)",
        without_a_workspace=_DEPLOYMENT_AGENTS),
    ('agents_handler.py', 'POST /agents'): RouteCase(
        no_ids='the agent is new (with its own copy of the template), the workspace is the header: check 1',
        body={'name': 'Trail scout'}, literals={'Trail scout': 'the name the admin typed'}, ok_status=201,
        without_a_workspace=_DEPLOYMENT_AGENTS, deployment_admins_without_a_workspace=True),
    **{('agents_handler.py', route): _agent_case(names)
       for route, names in (('GET /agents/<agent_id>', ('agent_id',)),
                            ('GET /agents/<agent_id>/runs', ('agent_id',)),
                            ('GET /agents/<agent_id>/runs/<run_id>', ('agent_id', 'run_id')),
                            ('GET /agents/<agent_id>/runs/<run_id>/events', ('agent_id', 'run_id')))},
    ('agents_handler.py', 'PUT /agents/<agent_id>'): _agent_case(
        ('agent_id',), body={'name': 'Renamed scout'}, literals={'Renamed scout': 'the name the admin typed'},
        deployment_admins_without_a_workspace=True),
    **{('agents_handler.py', route): _agent_case(('agent_id',), deployment_admins_without_a_workspace=True)
       for route in ('DELETE /agents/<agent_id>', 'POST /agents/<agent_id>/disable')},
    # W1 (7.617.00): turned on, run, cancelled and decided inside A, in A's keys (the heartbeat's registry row of A,
    # shared/agents_on.py, names A in its sort key); a run's start names A to its state machine. Without the header the
    # deployment's agent, as before.
    ('agents_handler.py', 'POST /agents/<agent_id>/enable'): _agent_case(
        ('agent_id',), deployment_admins_without_a_workspace=True),
    ('agents_handler.py', 'POST /agents/<agent_id>/run'): _agent_case(
        ('agent_id',), ok_status=202, payload_names_a='stepfunctions', deployment_admins_without_a_workspace=True),
    ('agents_handler.py', 'POST /agents/<agent_id>/runs/<run_id>/cancel'): _agent_case(
        ('agent_id', 'run_id'), rename={'run_id': 'queued_id'}, deployment_admins_without_a_workspace=True),
    ('agents_handler.py', 'POST /agents/<agent_id>/runs/<run_id>/decision'): _agent_case(
        ('agent_id', 'run_id'), body={'decision': 'stop'}, literals={'stop': 'a decision, the same everywhere'},
        deployment_admins_without_a_workspace=True),
    # An automation's pause needs one that is on: none is in a workspace, nor the deployment's copy (409 both ways).
    ('agents_engineering_registry_routes.py', 'POST /agents/<agent_id>/pause'): _agent_case(
        ('agent_id',), ok_status=409, refusal='shared.agents_store.NOT_ON', deployment_admins_without_a_workspace=True),
    ('agents_engineering_registry_routes.py', 'POST /agents/<agent_id>/resume'): _agent_case(
        ('agent_id',), deployment_admins_without_a_workspace=True),
    ('agents_handler.py', 'GET /workflows'): RouteCase(
        no_ids="the header is its only id: check 1 (B's flows; A lists the built-in and its own)",
        without_a_workspace=_DEPLOYMENT_AGENTS),
    ('agents_handler.py', 'POST /workflows'): RouteCase(
        no_ids='the workflow is new, the workspace is the header: check 1',
        body={'definition': _trail_definition()}, literals=_definition_literals(_trail_definition()), ok_status=201,
        without_a_workspace=_DEPLOYMENT_AGENTS, deployment_admins_without_a_workspace=True),
    # (an empty definition: not valid, and its diff against the workflow the body names, read in the scope)
    ('agents_handler.py', 'POST /workflows/validate'): _agent_case(
        ('workflow_id',), body={'definition': {}, 'workflow_id': '{workflow_id}'}),
    **{('agents_handler.py', route): _agent_case(('workflow_id',))
       for route in ('GET /workflows/<workflow_id>', 'GET /workflows/<workflow_id>/export')},
    ('agents_handler.py', 'GET /workflows/<workflow_id>/revisions/<revision>'): _agent_case(
        ('workflow_id',), shared={'revision': '1'}, literals={'1': "a revision number, every workflow's first"}),
    ('agents_handler.py', 'PUT /workflows/<workflow_id>'): _agent_case(
        ('workflow_id',), body={'definition': _trail_definition(), 'expected_revision': 1, 'confirm_shared': True},
        literals={**_definition_literals(_trail_definition()), '1': 'the revision the admin edited'},
        deployment_admins_without_a_workspace=True),
    ('agents_handler.py', 'POST /workflows/<workflow_id>/duplicate'): _agent_case(
        ('workflow_id',), body={}, ok_status=201, deployment_admins_without_a_workspace=True),
    ('agents_handler.py', 'POST /workflows/<workflow_id>/rename'): _agent_case(
        ('workflow_id',), body={'name': 'Renamed flow'}, literals={'Renamed flow': 'the name the admin typed'},
        deployment_admins_without_a_workspace=True),
    ('agents_handler.py', 'DELETE /workflows/<workflow_id>'): _agent_case(
        ('workflow_id',), rename={'workflow_id': 'spare_id'}, deployment_admins_without_a_workspace=True),
    # A review's category and dimensions (shared/workspace_request.py RequestWorkspace, read afresh: an edit is a
    # write): A's member edits A's review only; B's review id is not found in A, as an id of no review.
    ('feedback_edit_handler.py', 'PUT /feedback/<feedback_id>/category'): RouteCase(
        ids=_FEEDBACK_IDS, body={'category': 'billing'},
        literals={'billing': 'a category of the configuration, the same name in every workspace'},
        without_a_workspace=_DEPLOYMENT_REVIEW),
    ('feedback_edit_handler.py', 'PUT /feedback/<feedback_id>/dimensions'): RouteCase(
        ids=_FEEDBACK_IDS, body={'tags': ['checked']},
        literals={'checked': 'a tag the editor typed, not a row of a workspace'},
        without_a_workspace=_DEPLOYMENT_REVIEW),
    # A workspace's forms (``_request_scope``, shared/workspace_request.py RequestWorkspace; a write reads the role
    # afresh): A's member reads and changes A's forms only; B's form id is not found in A, as an id of no form.
    ('feedback_form_handler.py', 'GET /feedback-forms'): RouteCase(
        no_ids="the header is its only id: check 1 (B's forms; A lists its own)",
        without_a_workspace=_DEPLOYMENT_FORMS),
    ('feedback_form_handler.py', 'POST /feedback-forms'): RouteCase(
        no_ids='the form is new, the workspace is the header: check 1', body={'name': 'Spring survey'},
        literals={'Spring survey': 'the name the editor typed'}, without_a_workspace=_DEPLOYMENT_FORMS),
    **{('feedback_form_handler.py', f'GET /feedback-forms/<form_id>{tail}'): RouteCase(
        ids=_FORM_IDS, without_a_workspace=_DEPLOYMENT_FORMS)
       for tail in ('', '/stats', '/submissions', '/results', '/report', '/responses')},
    # Without the header the comparison reads the deployment's copies of A's two ids, and nothing of A's.
    ('feedback_form_handler.py', 'GET /feedback-forms/<form_id>/compare'): RouteCase(
        ids=_COMPARED_IDS, query={'with': '{other}'}, without_a_workspace=_DEPLOYMENT_FORMS),
    # A form's change and delete (8.00.00, W7e): without the header the deployment's admins or the form's creator
    # (the deployment's fixture form has none, so a deployment admin only).
    ('feedback_form_handler.py', 'PUT /feedback-forms/<form_id>'): RouteCase(
        ids=_FORM_IDS, body={'title': 'Spring survey'}, literals={'Spring survey': 'the title the editor typed'},
        without_a_workspace=_DEPLOYMENT_FORMS, deployment_ids=_DEPLOYMENT_FORM,
        deployment_admins_without_a_workspace=True),
    ('feedback_form_handler.py', 'DELETE /feedback-forms/<form_id>'): RouteCase(
        ids=_FORM_IDS, without_a_workspace=_DEPLOYMENT_FORMS, deployment_ids=_DEPLOYMENT_FORM,
        deployment_admins_without_a_workspace=True),
    # The admin-only writes (``_require_test_link_admin``, ``_require_import_admin``; deleting test responses, an admin
    # or the form's creator): without the header only a deployment admin may make them.
    ('feedback_form_handler.py', 'POST /feedback-forms/<form_id>/test-link'): RouteCase(
        ids=_FORM_IDS, body={}, without_a_workspace=_DEPLOYMENT_FORMS, deployment_ids=_DEPLOYMENT_FORM,
        deployment_admins_without_a_workspace=True),
    # The form's daily response cap (8.00.00): an admin of the place acting as themselves, on that place's form only.
    ('feedback_form_handler.py', 'POST /feedback-forms/<form_id>/daily-limit'): RouteCase(
        ids=_FORM_IDS, body={'daily_limit': 20000}, literals={'20000': 'a daily response cap, the same everywhere'},
        without_a_workspace=_DEPLOYMENT_FORMS, deployment_ids=_DEPLOYMENT_FORM,
        deployment_admins_without_a_workspace=True),
    ('feedback_form_handler.py', 'DELETE /feedback-forms/<form_id>/responses'): RouteCase(
        ids=_FORM_IDS, query={'test': 'true'}, literals={'true': 'the test-responses switch, the same everywhere'},
        without_a_workspace=_DEPLOYMENT_FORMS, deployment_ids=_DEPLOYMENT_FORM,
        deployment_admins_without_a_workspace=True),
    # A dry run only (it checks the rows and writes nothing): the refusals and reads are proven here, the import's
    # writes in one workspace (its ``ws/{ws}/raw/`` archive, its queue messages) by test_feedback_form_import.py.
    ('feedback_form_handler.py', 'POST /feedback-forms/<form_id>/import'): RouteCase(
        ids=_IMPORTED_IDS, body=_IMPORT_BODY, literals=_IMPORT_LITERALS, without_a_workspace=_DEPLOYMENT_FORMS,
        deployment_ids={'form_id': FORM_DEPLOYMENT2}, deployment_admins_without_a_workspace=True),
    # The manual import (``ResolvedRoutes.middleware`` before every route; its admins only, the deployment's
    # ``admins`` without the header): A's admin imports into A and reads A's jobs and runs only.
    ('manual_import_handler.py', 'POST /scrapers/manual/parse'): RouteCase(
        no_ids='the job is new, the workspace is the header: check 1',
        body={'source_url': 'https://reviews.example.com/acme', 'raw_text': 'Great product'},
        literals={'https://reviews.example.com/acme': 'the page the admin pasted from', 'Great product': 'its text'},
        without_a_workspace=_DEPLOYMENT_IMPORTS, deployment_admins_without_a_workspace=True),
    ('manual_import_handler.py', 'GET /scrapers/manual/parse/<job_id>'): RouteCase(
        ids=_JOB_IDS, without_a_workspace=_DEPLOYMENT_IMPORTS, deployment_ids={'job_id': JOB_DEPLOYMENT},
        deployment_admins_without_a_workspace=True,
        echoes_its_ids="reported to voc-lead 2026-11-26 (~/reports/mut-voc-mp2.md, item 6): the 404 is "
                       "f'Job {job_id} not found' (get_parse_status), the confirm's the fixed 'Job not found'"),
    ('manual_import_handler.py', 'POST /scrapers/manual/confirm'): RouteCase(
        ids=_JOB_IDS, body={'job_id': '{job_id}', 'reviews': [_REVIEWED]}, literals=_REVIEW_LITERALS,
        without_a_workspace=_DEPLOYMENT_IMPORTS, deployment_ids={'job_id': JOB_DEPLOYMENT},
        deployment_admins_without_a_workspace=True),
    ('manual_import_handler.py', 'POST /scrapers/manual/csv-upload'): RouteCase(
        no_ids='the rows are new, the workspace is the header: check 1', body={'csv_text': _IMPORT_CSV},
        literals={_IMPORT_CSV: 'the file the admin chose'}, without_a_workspace=_DEPLOYMENT_IMPORTS,
        deployment_admins_without_a_workspace=True),
    ('manual_import_handler.py', 'POST /scrapers/manual/json-upload'): RouteCase(
        no_ids='the items are new, the workspace is the header: check 1',
        body={'items': [{'id': 'r1', 'text': 'Nice', 'source': 'example', 'timestamp': '2026-03-01T00:00:00Z'}]},
        literals={'r1': "the review's own id in the file", 'Nice': 'its text', 'example': 'its source',
                  '2026-03-01T00:00:00Z': 'its time'},
        without_a_workspace=_DEPLOYMENT_IMPORTS, deployment_admins_without_a_workspace=True),
    ('manual_import_handler.py', 'GET /scrapers/manual/history'): RouteCase(
        no_ids="the header is its only id: check 1 (B's runs; A lists its own)",
        without_a_workspace=_DEPLOYMENT_IMPORTS, deployment_admins_without_a_workspace=True),
    ('manual_import_handler.py', 'GET /scrapers/manual/history/<run_id>'): RouteCase(
        ids=_RUN_IDS, without_a_workspace=_DEPLOYMENT_IMPORTS, deployment_admins_without_a_workspace=True),
    ('manual_import_handler.py', 'POST /scrapers/manual/detect'): RouteCase(
        no_ids='the sample is new and nothing is stored: check 1', body={'format': 'csv', 'sample': _IMPORT_CSV},
        literals={'csv': 'the file format', _IMPORT_CSV: 'the file the admin chose'},
        without_a_workspace=_DEPLOYMENT_IMPORTS, deployment_admins_without_a_workspace=True),
    # The S3 import (``ResolvedRoutes.middleware`` before every route, ``require_request_admin`` first in each): A's
    # admins list, stage, delete and reprocess A's files only (the bucket's ``ws/{A}/…``, named ``<source>/<file>``);
    # without the header the deployment's, its ``admins``', as before.
    ('s3_import_handler.py', 'GET /s3-import/sources'): RouteCase(
        no_ids="the header is its only id: check 1 (B's folders; A lists its own)",
        without_a_workspace=_DEPLOYMENT_FILES, deployment_admins_without_a_workspace=True),
    ('s3_import_handler.py', 'POST /s3-import/sources'): RouteCase(
        no_ids="the folder is new in A's own part of the bucket, the workspace is the header: check 1",
        body={'name': 'web forms'}, literals={'web forms': 'the folder name the admin typed'},
        without_a_workspace=_DEPLOYMENT_FILES, deployment_admins_without_a_workspace=True),
    ('s3_import_handler.py', 'GET /s3-import/files'): RouteCase(
        no_ids="the header is its only id: check 1 (B's files; A lists its own)",
        query={'source': 'reviews', 'include_processed': 'true'},
        literals={'reviews': 'a folder name, the same words in every place', 'true': 'a view option'},
        without_a_workspace=_DEPLOYMENT_FILES, deployment_admins_without_a_workspace=True),
    ('s3_import_handler.py', 'POST /s3-import/upload-url'): RouteCase(
        no_ids="the file is new in A's own part of the bucket, the workspace is the header: check 1",
        body={'filename': 'july.csv', 'source': 'reviews', 'content_type': 'text/csv'},
        literals={'july.csv': 'the name of the file the admin chose', 'reviews': 'a folder name, the same in every place',
                  'text/csv': 'its type'},
        without_a_workspace=_DEPLOYMENT_FILES, deployment_admins_without_a_workspace=True),
    ('s3_import_handler.py', 'DELETE /s3-import/file/<key>'): RouteCase(
        ids=_ENCODED_IDS, without_a_workspace=_DEPLOYMENT_FILES, deployment_admins_without_a_workspace=True),
    ('s3_import_handler.py', 'POST /s3-import/reprocess'): RouteCase(
        ids=_STAGED_IDS, body={'key': '{key}'}, ok_status=202, payload_names_a='ingestor',
        without_a_workspace=_DEPLOYMENT_FILES, deployment_admins_without_a_workspace=True),
    ('s3_import_handler.py', 'GET /s3-import/reprocess/<run_id>'): RouteCase(
        ids=_S3_RUN_IDS, without_a_workspace=_DEPLOYMENT_FILES, deployment_admins_without_a_workspace=True),
    # The Data Explorer (``ResolvedRoutes.middleware`` before every route, ``require_request_admin`` first in each):
    # A's admins browse, preview and create A's objects only (the bucket's ``ws/{A}/…``, named relative to it) and
    # edit A's reviews only; without the header the deployment's, its ``admins``', as before, never ``ws/``.
    ('data_explorer_handler.py', 'GET /data-explorer/buckets'): RouteCase(
        no_ids='the bucket catalogue is the same in every place: check 1',
        without_a_workspace=_DEPLOYMENT_EXPLORER, deployment_admins_without_a_workspace=True),
    ('data_explorer_handler.py', 'GET /data-explorer/s3'): RouteCase(
        no_ids="the header is its only id: check 1 (B's objects; A lists its own)", query={'prefix': 'raw/app/2026'},
        literals={'raw/app/2026': 'a folder path relative to the place, the same words in every place'},
        without_a_workspace=_DEPLOYMENT_EXPLORER, deployment_admins_without_a_workspace=True),
    ('data_explorer_handler.py', 'GET /data-explorer/s3/preview'): RouteCase(
        ids=_RAW_IDS, query={'key': '{key}'}, without_a_workspace=_DEPLOYMENT_EXPLORER,
        deployment_admins_without_a_workspace=True),
    ('data_explorer_handler.py', 'PUT /data-explorer/s3'): RouteCase(
        no_ids="the object is new in A's own raw tier, the workspace is the header: check 1",
        body={'key': 'raw/app/2026/july.json', 'content': {'text': 'Great trail shoes'}, 'sync_to_dynamo': True},
        literals={'raw/app/2026/july.json': 'the name of the file the admin creates, relative to the place',
                  'Great trail shoes': 'its text'},
        payload_names_a='queue', without_a_workspace=_DEPLOYMENT_EXPLORER, deployment_admins_without_a_workspace=True),
    ('data_explorer_handler.py', 'PUT /data-explorer/feedback'): RouteCase(
        ids=_FEEDBACK_IDS, body={'feedback_id': '{feedback_id}', 'data': {'urgency': 'high'}},
        literals={'high': 'an urgency value, the same in every place'},
        without_a_workspace=_DEPLOYMENT_EXPLORER, deployment_admins_without_a_workspace=True),
    # The scrapers (``ResolvedRoutes.middleware`` before every route): any member reads A's scrapers, connectors,
    # learned methods and runs; A's admins save, delete and run A's scrapers; without the header the deployment's.
    **{('scrapers_handler.py', f'GET /scrapers{tail}'): RouteCase(
        no_ids=f"the header is its only id: check 1 ({what})", without_a_workspace=_DEPLOYMENT_SCRAPERS)
       for tail, what in (('', "B's scrapers; A lists its own"), ('/connectors', "B's app connectors"),
                          ('/review-methods', "the review sites B's runs learned"),
                          ('/templates', 'the same templates in every place'))},
    ('scrapers_handler.py', 'POST /scrapers'): RouteCase(
        no_ids="the scraper is new in A's own list, the workspace is the header: check 1",
        body={'scraper': {'id': 'trail-reviews', 'name': 'Trail reviews', 'base_url': 'https://reviews.example.com/t',
                          'extraction_method': 'jsonld'}, 'mode': 'create'},
        literals={'trail-reviews': "an id the admin chose, unique only within A's own list",
                  'create': 'the write rule, a new record (required since 8.00.00), the same in every place',
                  'Trail reviews': 'the name the admin typed', 'https://reviews.example.com/t': 'the page to read',
                  'jsonld': 'an extraction method, the same in every place'},
        without_a_workspace=_DEPLOYMENT_SCRAPERS, deployment_admins_without_a_workspace=True),
    # An id A's list does not hold deletes nothing and answers success, B's as an unknown one.
    ('scrapers_handler.py', 'DELETE /scrapers/<scraper_id>'): RouteCase(
        ids=_SCRAPER_IDS, refused_status=200, without_a_workspace=_DEPLOYMENT_SCRAPERS,
        deployment_admins_without_a_workspace=True),
    # The run checks no id: the webscraper looks it up in the run's own place's list (A's), so an id A does not hold is
    # a run in A that finds nothing; the header is what keeps it in A (its run row, its payload).
    ('scrapers_handler.py', 'POST /scrapers/<scraper_id>/run'): RouteCase(
        ids=_SCRAPER_IDS, without_a_workspace=_DEPLOYMENT_SCRAPERS, deployment_admins_without_a_workspace=True,
        accepts_any_id="the run starts in the header's place with any id (scrapers_handler.py run_scraper: the "
                       "webscraper finds the id in that place's own list, or nothing)",
        payload_names_a='webscraper'),
    # A's run rows only: B's id in A has none there, as an unknown one (``never_run``, naming the id asked about).
    ('scrapers_handler.py', 'GET /scrapers/<scraper_id>/status'): RouteCase(
        ids=_SCRAPER_IDS, refused_status=200, without_a_workspace=_DEPLOYMENT_SCRAPERS,
        echoes_its_ids="the status view names the scraper id asked about ({'scraper_id': …, 'status': 'never_run'}): "
                       'a view of the id, no refusal; nothing of B'),
    ('scrapers_handler.py', 'POST /scrapers/analyze-url'): RouteCase(
        no_ids="the URL is new, the assist the header's workspace's: check 1",
        body={'url': 'https://reviews.example.com/t'},
        literals={'https://reviews.example.com/t': 'the page the admin wants read'}, ok_status=202,
        without_a_workspace=_OWN_ASSIST, deployment_admins_without_a_workspace=True, payload_names_a='assist'),
    # The caller's own assist in the header's workspace: B's admin's is not A's admin's to read, in A as nowhere (the
    # unknown job's 404).
    ('scrapers_handler.py', 'GET /scrapers/jobs/<job_id>'): RouteCase(
        ids=_ASSIST_IDS, without_a_workspace=_OWN_ASSIST),
    # The integrations (``ResolvedRoutes.middleware`` before every route): A's admins manage A's credentials,
    # connectors, runs and breakers; any member reads A's connectors, runs and methods; without the header the
    # deployment's, its admins'. ``<source>`` names a plugin of the deployment's catalogue, the same in every place.
    ('integrations_handler.py', 'GET /integrations/status'): RouteCase(
        no_ids="the header is its only id: check 1 (which of B's plugins hold credentials)",
        without_a_workspace=_DEPLOYMENT_INTEGRATIONS, deployment_admins_without_a_workspace=True),
    ('integrations_handler.py', 'GET /integrations/<source>/credentials'): RouteCase(
        no_ids="the plugin is the catalogue's, the header the only id: check 1 (B's saved values)",
        shared={'source': _CREDENTIALS_PLUGIN}, query={'keys': 'app_name'},
        literals={_CREDENTIALS_PLUGIN: _PLUGIN_OF_THE_CATALOGUE, 'app_name': 'a field of that plugin, the same everywhere'},
        without_a_workspace=_DEPLOYMENT_INTEGRATIONS, deployment_admins_without_a_workspace=True),
    ('integrations_handler.py', 'PUT /integrations/<source>/credentials'): RouteCase(
        no_ids="the plugin is the catalogue's, the header the only id: check 1 (A's own parameter)",
        shared={'source': _CREDENTIALS_PLUGIN}, body={'app_name': 'Trail App'},
        literals={_CREDENTIALS_PLUGIN: _PLUGIN_OF_THE_CATALOGUE, 'Trail App': 'the value the admin typed'},
        without_a_workspace=_DEPLOYMENT_INTEGRATIONS, deployment_admins_without_a_workspace=True),
    ('integrations_handler.py', 'GET /integrations/<source>/apps'): RouteCase(
        no_ids="the plugin is the catalogue's, the header the only id: check 1 (B's app connectors)",
        shared={'source': _CREDENTIALS_PLUGIN}, literals={_CREDENTIALS_PLUGIN: _PLUGIN_OF_THE_CATALOGUE},
        without_a_workspace=_DEPLOYMENT_INTEGRATIONS),
    ('integrations_handler.py', 'POST /integrations/<source>/apps'): RouteCase(
        no_ids="the connector is new in A's own list, the header the only id: check 1",
        shared={'source': _CREDENTIALS_PLUGIN},
        body={'app': {'id': 'trail-app', 'app_name': 'Trail app', 'app_id': '987654321'}, 'mode': 'create'},
        literals={_CREDENTIALS_PLUGIN: _PLUGIN_OF_THE_CATALOGUE,
                  'create': 'the write rule, a new record (required since 8.00.00), the same in every place',
                  'trail-app': "an id the admin chose, unique only within A's own list",
                  'Trail app': 'the name the admin typed', '987654321': "the app store's own id of the app"},
        without_a_workspace=_DEPLOYMENT_INTEGRATIONS, deployment_admins_without_a_workspace=True),
    # An id A's list does not hold deletes nothing and answers success, B's as an unknown one (the list's text is
    # unchanged, so nothing is written; a place with no list at all gets an empty one: reported, see CHANGELOG).
    ('integrations_handler.py', 'DELETE /integrations/<source>/apps/<app_id>'): RouteCase(
        ids=_APP_IDS, shared={'source': _CREDENTIALS_PLUGIN}, literals={_CREDENTIALS_PLUGIN: _PLUGIN_OF_THE_CATALOGUE},
        refused_status=200, without_a_workspace=_DEPLOYMENT_INTEGRATIONS, deployment_admins_without_a_workspace=True),
    ('integrations_handler.py', 'POST /sources/<source>/run'): RouteCase(
        no_ids="the plugin is the catalogue's, the header the only id: check 1 (the run is A's)",
        shared={'source': _RUN_PLUGIN}, literals={_RUN_PLUGIN: _PLUGIN_OF_THE_CATALOGUE},
        without_a_workspace=_DEPLOYMENT_INTEGRATIONS, deployment_admins_without_a_workspace=True,
        payload_names_a='ingestor'),
    ('integrations_handler.py', 'GET /sources/status'): RouteCase(
        no_ids="the header is its only id: check 1 (B's breakers; the schedule is the deployment's one rule)",
        query={'sources': _RUN_PLUGIN}, literals={_RUN_PLUGIN: _PLUGIN_OF_THE_CATALOGUE},
        without_a_workspace=_DEPLOYMENT_INTEGRATIONS),
    ('integrations_handler.py', 'GET /integrations/<source>/methods'): RouteCase(
        no_ids="the plugin is the catalogue's, the header the only id: check 1 (the sites B's runs learned)",
        shared={'source': _METHODS_PLUGIN}, literals={_METHODS_PLUGIN: _PLUGIN_OF_THE_CATALOGUE},
        without_a_workspace=_DEPLOYMENT_INTEGRATIONS),
    # In A the clear is audited first (AUDIT#WS#{A}), whether or not A learned that site: an id A does not hold is a
    # clear in A of nothing, never B's record.
    ('integrations_handler.py', 'DELETE /integrations/<source>/methods/<domain>'): RouteCase(
        ids=_SITE_IDS, shared={'source': _METHODS_PLUGIN}, literals={_METHODS_PLUGIN: _PLUGIN_OF_THE_CATALOGUE},
        without_a_workspace=_DEPLOYMENT_INTEGRATIONS, deployment_admins_without_a_workspace=True,
        accepts_any_id="the clear of any site acts in A only: A's audit row first, then A's record if there is one"),
    # The breaker of the run plugin: A's admins clear A's TRIPPED row only.
    ('integrations_handler.py', 'POST /sources/<source>/reset'): RouteCase(
        no_ids="the plugin is the catalogue's, the header the only id: check 1 (A's own breaker)",
        shared={'source': _RUN_PLUGIN}, literals={_RUN_PLUGIN: _PLUGIN_OF_THE_CATALOGUE},
        without_a_workspace=_DEPLOYMENT_INTEGRATIONS, deployment_admins_without_a_workspace=True),
    # The schedule is the plugin's one rule for every place: refused in any workspace (400), the deployment's to turn
    # on or off without the header, as before.
    **{('integrations_handler.py', f'PUT /sources/<source>/{verb}'): RouteCase(
        no_ids="the plugin is the catalogue's, the header the only id: check 1 (refused in every workspace)",
        shared={'source': _RUN_PLUGIN}, literals={_RUN_PLUGIN: _PLUGIN_OF_THE_CATALOGUE}, ok_status=400,
        status_without_a_workspace=200, without_a_workspace=_DEPLOYMENT_INTEGRATIONS,
        deployment_admins_without_a_workspace=True, refusal='integrations_handler.SCHEDULE_IS_THE_DEPLOYMENTS')
       for verb in ('enable', 'disable')},
    # The metrics and feedback reads (``_workspace_first`` before every route, pinned: test_cross_workspace_routes.py
    # PINNED_MIDDLEWARES): any member reads A's reviews and counters only; without the header the deployment's.
    **{('metrics_handler.py', f'GET {path}'): RouteCase(
        no_ids=f"the header is its only id: check 1 ({what})", query={**_DAYS, **query},
        literals={**_DAYS_LITERAL, **literals}, without_a_workspace=_DEPLOYMENT_METRICS,
        differs_from_the_deployment=path not in _METRICS_ALIKE_EVERYWHERE)
       for path, query, literals, what in (
           ('/feedback', {}, {}, "B's reviews"), ('/feedback/urgent', {}, {}, "B's urgent reviews"),
           ('/feedback/entities', {}, {}, "B's entities"),
           ('/feedback/search', {'q': 'one'}, {'one': 'a word the person searched for'}, "B's matches"),
           ('/feedback/problems', {}, {}, "B's problems"), ('/feedback/access', {}, {}, "B's categories"),
           ('/feedback/catalogue', {}, {}, "B's catalogue"), ('/metrics/summary', {}, {}, "B's counters"),
           ('/metrics/sentiment', {}, {}, "B's sentiment"), ('/metrics/categories', {}, {}, "B's categories"),
           ('/metrics/sources', {}, {}, "B's sources"), ('/metrics/personas', {}, {}, "B's personas"),
           ('/metrics/dimensions', {'key': 'feedback_type'}, {'feedback_type': 'a dimension of the app'},
            "B's dimension counts"),
           ('/metrics/data-quality', {}, {}, "B's data quality"), ('/metrics/github', {}, {}, "B's GitHub reviews"),
           ('/metrics/release-watch', {'launched_at': _LAUNCH_DAY}, {_LAUNCH_DAY: 'the launch day the person chose'},
            "B's reviews after a launch"))},
    # One review by its id: B's review is not found in A, as an unknown id; without the header the deployment's
    # review under A's id (the same source item in every place).
    **{('metrics_handler.py', f'GET /feedback/<feedback_id>{tail}'): RouteCase(
        ids=_FEEDBACK_ITEM_IDS, query=_DAYS, literals=_DAYS_LITERAL, without_a_workspace=_DEPLOYMENT_METRICS,
        echoes_its_ids="reported to voc-lead 2026-11-26 (~/reports/mut-voc-mp2.md): the 404 is "
                       "'Feedback <id> not found', the id it was sent")
       for tail in ('', '/similar')},
    # The feedback boards (B2a): each place's boards and requests are its own; without the header the deployment's
    # under A's ids, as before. A refused id (B's in A) is the unknown one's 404: 'Board not found', 'Feature request
    # not found', never the id it was sent.
    ('feature_boards_routes.py', 'GET /feature-requests/boards'): RouteCase(
        no_ids="the header is its only id: check 1 (each place's boards are its own)", without_a_workspace=_AS_BEFORE),
    ('feature_boards_routes.py', 'POST /feature-requests/boards'): RouteCase(
        no_ids='the board is new, the workspace is the header: check 1', body={'name': 'Roadmap', 'template': 'beta'},
        literals={'Roadmap': 'a name the admin typed', 'beta': 'a board template of the app'}, ok_status=201,
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True),
    **{('feature_boards_routes.py', route): RouteCase(
        ids={side: {'board_ref': ids[name]} for side, ids in _BOARD_IDS.items()}, body=body, literals=literals,
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=admins, outside_a=outside)
       for route, name, body, literals, admins, outside in (
           ('GET /feature-requests/boards/<board_ref>', 'board_ref', None, {}, False, {}),
           ('PUT /feature-requests/boards/<board_ref>', 'board_ref', {'description': 'Ideas'},
            {'Ideas': 'a description the admin typed'}, True, {}),
           ('DELETE /feature-requests/boards/<board_ref>', 'empty_board', None, {}, True, _DELETE_AUDIT))},
    ('feature_requests_routes.py', 'GET /feature-requests'): RouteCase(
        ids={side: {'board_ref': ids['board_ref']} for side, ids in _BOARD_IDS.items()}, query={'board': '{board_ref}'},
        without_a_workspace=_AS_BEFORE),
    # B2b-1 (7.492.00): a board's insights and the search read the place's own boards and requests.
    **{(module, route): RouteCase(
        ids={side: {'board_ref': ids['board_ref']} for side, ids in _BOARD_IDS.items()}, query={'board': '{board_ref}'},
        without_a_workspace=_AS_BEFORE)
       for module, route in (('feature_requests_insights_routes.py', 'GET /feature-requests/insights'),
                             ('feature_requests_search_routes.py', 'GET /feature-requests/search'))},
    # B2b-2 (7.493.00): the enrich queues the place's own requests, the job's message naming A (check 4).
    ('feature_requests_insights_routes.py', 'POST /feature-requests/insights/enrich'): RouteCase(
        no_ids="the header is its only id: check 1 (it queues the place's own requests)", body={},
        without_a_workspace=_AS_BEFORE, deployment_admins_without_a_workspace=True, payload_names_a='enrich'),
    ('feature_requests_routes.py', 'POST /feature-requests'): RouteCase(
        ids={side: {'board_ref': ids['board_ref']} for side, ids in _BOARD_IDS.items()},
        body={'board': '{board_ref}', 'title': 'Dark mode', 'description': 'Please'},
        literals={'Dark mode': 'a title the person typed', 'Please': 'a description the person typed'},
        ok_status=201, without_a_workspace=_AS_BEFORE),
    # 7.557.00 (the owner's F3 (a)): a member's new request and +1 are the workspace's own, as its other writes.
    ('feature_requests_routes.py', 'POST /feature-requests/<request_id>/supports'): RouteCase(
        ids={side: {'request_id': ids['request_id']} for side, ids in _BOARD_IDS.items()}, body={}, ok_status=201,
        without_a_workspace=_AS_BEFORE),
    # 8.00.00: Promote writes the request's list, people and project link in the board's workspace, linked to that
    # workspace's project (another workspace's project id reads as missing, the one 404).
    ('feature_requests_routes.py', 'POST /feature-requests/<request_id>/promote'): RouteCase(
        ids={side: {'request_id': ids['request_id'], 'project_id': _PROMOTE_PROJECTS[side]}
             for side, ids in _BOARD_IDS.items()},
        body={'project_id': '{project_id}'}, without_a_workspace=_AS_BEFORE,
        deployment_admins_without_a_workspace=True),
    # (admins: the deployment's admins without the header, as before: an admin's route, or another's entry.)
    **{('feature_requests_routes.py', route): RouteCase(
        ids={side: {name: ids[name] for name in names} for side, ids in _BOARD_IDS.items()}, body=body,
        literals=literals, ok_status=ok, without_a_workspace=_AS_BEFORE, outside_a=outside,
        deployment_admins_without_a_workspace=admins)
       for route, names, body, literals, ok, outside, admins in (
           ('GET /feature-requests/<request_id>', ('request_id',), None, {}, 200, {}, False),
           ('PUT /feature-requests/<request_id>', ('request_id',), {'title': 'Renamed'},
            {'Renamed': 'a title the person typed'}, 200, {}, True),
           ('PUT /feature-requests/<request_id>/status', ('request_id',), {'status': 'done'},
            {'done': "a status of the board's template"}, 200, {}, True),
           ('DELETE /feature-requests/<request_id>', ('request_id',), None, {}, 200, _DELETE_AUDIT, True),
           ('PUT /feature-requests/<request_id>/supports/<support_id>', ('request_id', 'support_id'), {}, {}, 200,
            {}, True),
           ('DELETE /feature-requests/<request_id>/supports/<support_id>', ('request_id', 'support_id'), None, {},
            200, _DELETE_AUDIT, True))},
}

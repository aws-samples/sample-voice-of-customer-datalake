"""Company context, a person's objectives and the design system in a workspace, behind the projects seam
(docs/company-context.md; docs/multi-workspace.md, "Per-workspace configuration" and "3h, the switch").

The routes of api/settings_handler.py ``CONTEXT_ROUTES`` take their scope from the projects seam
(shared/project_request_scope.py ``project_scope``, through ``_context_scope``), so they flip with projects. With the
seam on, a request naming a workspace reads and writes that workspace's rows only: ``WS#{ws}#SETTINGS#company_context``,
``WS#{ws}#USERCTX#{sub}`` and ``WS#{ws}#SETTINGS#design_system`` (``config`` and ``REF#{id}``); its members read, its
admins write, and a person's objectives are their own there. A workspace the caller may not enter (another team's, or
one that exists nowhere) is the one 404, before any read, changing nothing. The design system's routes that keep
objects in the raw bucket or use the deployment's design-tool tokens (``DESIGN_OBJECT_ROUTES``) are refused by name
in a workspace, after its resolution: another workspace's reference id answers exactly what an id that exists nowhere
does. A request that names no workspace keeps the deployment's rows, as before. Until the flip (3h-S12) ``RESOLVE`` is
off, so every route is the deployment's, exactly as before (pinned below).

The world is the cross-workspace suite's settings world (cross_workspace_worlds.py ``settings_world``: workspaces A
and B in moto, Ada A's admin and in the deployment's ``admins``, Vic A's viewer, Bea B's admin), with each scope's
company context, objectives and design system seeded, each value naming its scope.
"""
from __future__ import annotations

from collections.abc import Generator
from typing import Any, Final

import pytest
from boto3.dynamodb.conditions import Key
from cross_workspace_pending import PHASE_3
from cross_workspace_worlds import A_MARK, ADA, B_MARK, BEA, WS_A, WS_B, WS_UNKNOWN, World, settings_world

import settings_handler
from shared import category_access, company_context, project_request_scope
from shared.ws_repo import WorkspaceScope

VIC: Final = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': 'users'}
#: Vic, A's viewer, also in the deployment's ``admins`` group (which grants nothing inside a workspace).
VIC_IN_ADMINS: Final = {**VIC, 'cognito:groups': '[admins, users]'}
DEPLOYMENT_MARK: Final = 'before_workspaces'
#: One reference id per scope (``ref_`` + 12 hex, shared/company_context.py ``_ID_RE``), and one in none.
REF_DEP, REF_A, REF_B, REF_UNKNOWN = 'ref_0000000000d0', 'ref_0000000000a1', 'ref_0000000000b1', 'ref_0000000000ff'
SCOPES: Final = {None: (DEPLOYMENT_MARK, REF_DEP), WS_A: (A_MARK, REF_A), WS_B: (B_MARK, REF_B)}


def _table() -> Any:
    """The world's moto voc-aggregates (the settings world patches the handler's table)."""
    return settings_handler.aggregates_table


def _pk(ws: str | None, pk: str) -> str:
    return pk if ws is None else f'WS#{ws}#{pk}'


def _archived(ref_id: str) -> str:
    """The id of the scope's archived reference, beside its ready one."""
    return f'{ref_id[:-2]}ee'


def _seed(table: Any) -> None:
    for ws, (mark, ref_id) in SCOPES.items():
        table.put_item(Item={'pk': _pk(ws, 'SETTINGS#company_context'), 'sk': 'config',
                             'vision': f'{mark} vision', 'objectives': [{'id': 'obj_000000000001',
                                                                         'title': f'{mark} goal'}]})
        for sub in ('sub-ada', f'sub-{B_MARK}-bea'):
            table.put_item(Item={'pk': _pk(ws, f'USERCTX#{sub}'), 'sk': 'config',
                                 'objectives': [{'id': 'obj_000000000002', 'title': f'{mark} own goal'}]})
        table.put_item(Item={'pk': _pk(ws, 'SETTINGS#design_system'), 'sk': 'config',
                             'guidelines': f'{mark} guidelines',
                             'tokens': {'colors': [{'name': 'primary', 'value': '#123456'}], 'typography': []}})
        for row_id, status in ((ref_id, 'ready'), (_archived(ref_id), 'archived')):
            table.put_item(Item={'pk': _pk(ws, 'SETTINGS#design_system'), 'sk': f'REF#{row_id}',
                                 'id': row_id, 'kind': 'figma', 'title': f'{mark} {status} reference',
                                 'url': 'https://www.figma.com/file/abc/x', 'status': status,
                                 'created_at': '2026-12-01T00:00:00+00:00',
                                 'extracted_design': {'colors': [], 'typography': [], 'spacing': [], 'radius': [],
                                                      'guidelines_md': f'{mark} extracted', 'components': []}})


@pytest.fixture
def world(lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> Generator[World]:
    monkeypatch.setattr(project_request_scope, 'RESOLVE', True)
    with settings_world(lambda_context) as built:
        _seed(_table())
        yield built


def _rows() -> list[dict]:
    """Every row of the context and design partitions of every scope, for "changed nothing" checks."""
    table = _table()
    rows: list[dict] = []
    for ws in SCOPES:
        for pk in ('SETTINGS#company_context', 'SETTINGS#design_system', 'USERCTX#sub-ada', 'USERCTX#sub-vic',
                   f'USERCTX#sub-{B_MARK}-bea', 'USERCTX_SUBS'):
            rows += table.query(KeyConditionExpression=Key('pk').eq(_pk(ws, pk)), ConsistentRead=True)['Items']
    return sorted(rows, key=lambda row: (row['pk'], row['sk']))


# ── The routes' classification ────────────────────────────────────────────────────────────────────────────────────

_FAMILIES: Final = ('/settings/company-context', '/settings/my-context', '/settings/design-system')


def _pending(route: tuple[str, str]) -> str:
    return f'{route[0]} {route[1]}'


def test_every_company_context_and_design_route_is_classified_once():
    pending = {r for r in PHASE_3['settings_handler.py'] if r.split(' ', 1)[1].startswith(_FAMILIES)}
    assert {_pending(r) for r in settings_handler.CONTEXT_ROUTES} | \
        {_pending(r) for r in settings_handler.DESIGN_OBJECT_ROUTES} == pending
    assert settings_handler.CONTEXT_ROUTES.isdisjoint(settings_handler.DESIGN_OBJECT_ROUTES)


def test_a_route_not_listed_may_not_take_the_familys_scope(world: World, monkeypatch: pytest.MonkeyPatch):
    """A route that takes the family's scope must be one of its listed routes (``_require_listed``), so the suite
    above covers every one: unlisted, it fails closed before any read."""
    monkeypatch.setattr(settings_handler, 'CONTEXT_ROUTES', frozenset())
    status, body = world.call('GET', '/settings/company-context', ws=WS_A, caller=VIC)
    assert status == 500
    assert A_MARK not in str(body)


def test_the_seam_is_off_in_production():
    assert project_request_scope.RESOLVE is False


def test_the_flip_waits_for_the_design_objects():
    """The design objects' routes refused in a workspace would be refused for everyone once every request names one:
    the flip turns ``RESOLVE`` on only after part 2 has emptied ``DESIGN_OBJECT_ROUTES``."""
    assert not (project_request_scope.RESOLVE and settings_handler.DESIGN_OBJECT_ROUTES)


# ── Company context ───────────────────────────────────────────────────────────────────────────────────────────────

def test_a_member_reads_the_workspaces_own_company_context(world: World):
    status, body = world.call('GET', '/settings/company-context', ws=WS_A, caller=VIC)
    assert status == 200, body
    assert body['vision'] == f'{A_MARK} vision'
    assert [o['title'] for o in body['objectives']] == [f'{A_MARK} goal']


def test_a_restricted_members_hidden_categories_are_the_workspaces(world: World):
    """Vic may see none of A's categories: the vision paragraph naming A's own category is left out, judged against
    A's categories config (the deployment's names another category)."""
    table = _table()
    table.put_item(Item={**category_access.access_key('sub-vic'), 'categories': ['cat_nothing_here']})
    table.put_item(Item={'pk': f'WS#{WS_A}#SETTINGS#company_context', 'sk': 'config',
                         'vision': f'Open paragraph.\n\nThe {A_MARK}_parcels plan.', 'objectives': []})
    status, body = world.call('GET', '/settings/company-context', ws=WS_A, caller=VIC)
    assert status == 200
    assert 'Open paragraph.' in body['vision']
    assert f'{A_MARK}_parcels' not in body['vision']


def test_a_request_naming_no_workspace_reads_the_deployments_company_context(world: World):
    status, body = world.call('GET', '/settings/company-context', ws=None, caller=ADA)
    assert (status, body['vision']) == (200, f'{DEPLOYMENT_MARK} vision')


#: The design object writes with no id in the path (method, path, body).
_OBJECT_WRITES: Final = (
    pytest.param('POST', '/settings/design-system/logo', {'content_type': 'image/png', 'size_bytes': 10},
                 id='logo-upload'),
    pytest.param('POST', '/settings/design-system/references',
                 {'kind': 'figma', 'url': 'https://www.figma.com/file/zz/y'}, id='reference-create'),
    pytest.param('PUT', '/settings/design-system/integrations', {'figma_token': 'x'}, id='integrations'),
)


@pytest.mark.parametrize(('method', 'path', 'payload'), [
    pytest.param('GET', '/settings/company-context', None, id='company-context-read'),
    pytest.param('PUT', '/settings/company-context', {'vision': 'x', 'objectives': []}, id='company-context-write'),
    pytest.param('GET', '/settings/my-context', None, id='my-context-read'),
    pytest.param('PUT', '/settings/my-context', {'objectives': []}, id='my-context-write'),
    pytest.param('GET', '/settings/design-system', None, id='design-read'),
    pytest.param('PUT', '/settings/design-system', {'tokens': {}, 'guidelines': 'x'}, id='design-write'),
    *_OBJECT_WRITES,
])
def test_another_workspace_is_the_one_404_changing_nothing(world: World, method: str, path: str, payload: Any):
    before = _rows()
    refused = world.call(method, path, ws=WS_B, body=payload, caller=ADA)
    nowhere = world.call(method, path, ws=WS_UNKNOWN, body=payload, caller=ADA)
    assert refused[0] == 404
    assert refused == nowhere
    assert B_MARK not in str(refused[1])
    assert _rows() == before


def test_a_workspace_admin_saves_only_the_workspaces_company_context(world: World):
    status, body = world.call('PUT', '/settings/company-context', ws=WS_A, caller=ADA,
                              body={'vision': f'{A_MARK} new vision', 'objectives': []})
    assert (status, body['vision']) == (200, f'{A_MARK} new vision')
    rows = {row['pk']: row for row in _rows() if row['pk'].endswith('SETTINGS#company_context')}
    assert rows[f'WS#{WS_A}#SETTINGS#company_context']['vision'] == f'{A_MARK} new vision'
    assert rows[f'WS#{WS_B}#SETTINGS#company_context']['vision'] == f'{B_MARK} vision'
    assert rows['SETTINGS#company_context']['vision'] == f'{DEPLOYMENT_MARK} vision'


def test_a_workspace_viewer_may_not_change_its_company_context(world: World):
    before = _rows()
    status, _body = world.call('PUT', '/settings/company-context', ws=WS_A, caller=VIC,
                               body={'vision': 'x', 'objectives': []})
    assert status == 403
    assert _rows() == before


@pytest.mark.parametrize(('path', 'payload'), [
    pytest.param('/settings/company-context', {'vision': 'x', 'objectives': []}, id='company-context'),
    pytest.param('/settings/design-system', {'tokens': {}, 'guidelines': 'x'}, id='design-system'),
])
def test_the_deployments_admins_group_grants_nothing_inside_a_workspace(world: World, path: str, payload: Any):
    """Vic is A's viewer and in the deployment's ``admins``: inside A only A's role counts."""
    before = _rows()
    status, _body = world.call('PUT', path, ws=WS_A, caller=VIC_IN_ADMINS, body=payload)
    assert status == 403
    assert _rows() == before


def test_another_workspaces_admin_writes_only_their_own_row(world: World):
    status, _body = world.call('PUT', '/settings/company-context', ws=WS_B, caller=BEA,
                               body={'vision': f'{B_MARK} new', 'objectives': []})
    assert status == 200
    rows = {row['pk']: row for row in _rows() if row['pk'].endswith('SETTINGS#company_context')}
    assert rows[f'WS#{WS_B}#SETTINGS#company_context']['vision'] == f'{B_MARK} new'
    assert rows[f'WS#{WS_A}#SETTINGS#company_context']['vision'] == f'{A_MARK} vision'
    assert rows['SETTINGS#company_context']['vision'] == f'{DEPLOYMENT_MARK} vision'


# ── A person's own objectives ─────────────────────────────────────────────────────────────────────────────────────

def test_a_member_reads_their_own_objectives_in_the_workspace(world: World):
    status, body = world.call('GET', '/settings/my-context', ws=WS_A, caller=ADA)
    assert status == 200, body
    assert [o['title'] for o in body['objectives']] == [f'{A_MARK} own goal']


def test_a_member_saves_their_own_objectives_in_the_workspace_only(world: World):
    status, _body = world.call('PUT', '/settings/my-context', ws=WS_A, caller=VIC,
                               body={'objectives': [{'title': f'{A_MARK} vic goal'}]})
    assert status == 200
    table = _table()
    own = table.get_item(Key={'pk': f'WS#{WS_A}#USERCTX#sub-vic', 'sk': 'config'})['Item']
    assert [o['title'] for o in own['objectives']] == [f'{A_MARK} vic goal']
    assert table.get_item(Key={'pk': f'WS#{WS_A}#USERCTX_SUBS', 'sk': 'sub-vic'}).get('Item') is not None
    assert table.get_item(Key={'pk': 'USERCTX#sub-vic', 'sk': 'config'}).get('Item') is None


def test_without_a_workspace_a_persons_objectives_stay_the_deployments(world: World):
    status, body = world.call('GET', '/settings/my-context', ws=None, caller=ADA)
    assert status == 200
    assert [o['title'] for o in body['objectives']] == [f'{DEPLOYMENT_MARK} own goal']


# ── The design system ─────────────────────────────────────────────────────────────────────────────────────────────

def _deployment_objects_unread(monkeypatch: pytest.MonkeyPatch) -> None:
    """The deployment's design-tool secret and its uploaded logo are configured, and reading either fails the test."""
    def unread(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("a workspace read the deployment's design objects")

    monkeypatch.setattr(settings_handler, 'DESIGN_INTEGRATIONS_SECRET_ARN', 'arn:aws:secretsmanager:x:1:secret:d')
    monkeypatch.setattr(settings_handler, 'RAW_DATA_BUCKET', 'raw-bucket')
    monkeypatch.setattr(settings_handler, '_read_integration_secret', unread)
    monkeypatch.setattr(settings_handler, '_current_logo_key', unread)


def test_a_member_reads_the_workspaces_own_design_system(world: World, monkeypatch: pytest.MonkeyPatch):
    _deployment_objects_unread(monkeypatch)
    status, body = world.call('GET', '/settings/design-system', ws=WS_A, caller=VIC)
    assert status == 200, body
    assert body['guidelines'] == f'{A_MARK} guidelines'
    assert [r['id'] for r in body['references']] == [REF_A]
    assert body['integrations'] == {'figma': False, 'github': False}
    assert B_MARK not in str(body)
    assert DEPLOYMENT_MARK not in str(body)


def test_a_workspace_shows_only_the_logo_address_its_own_row_holds(world: World, monkeypatch: pytest.MonkeyPatch):
    _deployment_objects_unread(monkeypatch)
    _table().update_item(
        Key={'pk': f'WS#{WS_A}#SETTINGS#design_system', 'sk': 'config'},
        UpdateExpression='SET logo_url = :u, #k = :k', ExpressionAttributeNames={'#k': settings_handler.LOGO_KEY_ATTR},
        ExpressionAttributeValues={':u': f'https://{A_MARK}.example.com/logo.png',
                                   ':k': f'{settings_handler.LOGO_KEY_PREFIX}0000000000a1.png'})
    status, body = world.call('GET', '/settings/design-system', ws=WS_A, caller=VIC)
    assert (status, body['logo_url']) == (200, f'https://{A_MARK}.example.com/logo.png')


def test_a_workspace_admin_sees_its_archived_references(world: World):
    status, body = world.call('GET', '/settings/design-system', ws=WS_A, caller=ADA, query={'include_archived': 'true'})
    assert status == 200
    assert sorted(r['id'] for r in body['references']) == sorted([REF_A, _archived(REF_A)])


def test_a_workspace_viewer_asking_for_archived_references_gets_the_default_view(world: World):
    status, body = world.call('GET', '/settings/design-system', ws=WS_A, caller=VIC_IN_ADMINS,
                              query={'include_archived': 'true'})
    assert status == 200
    assert [r['id'] for r in body['references']] == [REF_A]


def test_a_workspace_admin_saves_only_the_workspaces_design_system(world: World):
    status, body = world.call('PUT', '/settings/design-system', ws=WS_A, caller=ADA,
                              body={'tokens': {'colors': [{'name': 'ink', 'value': '#000000'}]},
                                    'guidelines': f'{A_MARK} new guidelines'})
    assert status == 200, body
    assert body['guidelines'] == f'{A_MARK} new guidelines'
    rows = {row['pk']: row for row in _rows() if row['sk'] == 'config' and row['pk'].endswith('design_system')}
    assert rows[f'WS#{WS_A}#SETTINGS#design_system']['guidelines'] == f'{A_MARK} new guidelines'
    assert rows[f'WS#{WS_B}#SETTINGS#design_system']['guidelines'] == f'{B_MARK} guidelines'
    assert rows['SETTINGS#design_system']['guidelines'] == f'{DEPLOYMENT_MARK} guidelines'


def test_a_workspace_viewer_may_not_change_its_design_system(world: World):
    before = _rows()
    status, _body = world.call('PUT', '/settings/design-system', ws=WS_A, caller=VIC,
                               body={'tokens': {}, 'guidelines': 'x'})
    assert status == 403
    assert _rows() == before


def test_a_drafted_logo_is_refused_by_name_in_a_workspace(world: World):
    before = _rows()
    status, body = world.call('PUT', '/settings/design-system', ws=WS_A, caller=ADA,
                              body={'tokens': {}, 'guidelines': 'x', 'logo_id': 'logo_0000000000a1.png'})
    assert (status, body.get('code')) == (409, 'not_per_workspace_yet')
    assert 'not per workspace yet' in str(body)
    assert _rows() == before


#: The design system's object routes with a reference id in the path: method, path template.
_REFERENCE_ROUTES: Final = [
    ('POST', '/settings/design-system/references/{ref}/refresh'),
    ('DELETE', '/settings/design-system/references/{ref}'),
    ('POST', '/settings/design-system/references/{ref}/apply'),
    ('POST', '/settings/design-system/references/{ref}/logo'),
]


@pytest.mark.usefixtures('world')
@pytest.mark.parametrize('ref_id', [REF_B, REF_DEP], ids=['another-workspaces', 'the-deployments'])
def test_another_scopes_reference_reads_in_a_workspace_as_one_that_exists_nowhere(ref_id: str):
    """The store's read (shared/company_context.py ``get_reference``) in A: B's id and the deployment's are None,
    exactly as an id that exists nowhere, and A's own is A's row."""
    table = _table()
    a = WorkspaceScope(WS_A)
    assert company_context.get_reference(table, ref_id, workspace=a) == \
        company_context.get_reference(table, REF_UNKNOWN, workspace=a)


@pytest.mark.usefixtures('world')
def test_a_workspaces_own_reference_reads_in_it():
    stored = company_context.get_reference(_table(), REF_A, workspace=WorkspaceScope(WS_A))
    assert (stored or {}).get('title') == f'{A_MARK} ready reference'


def test_a_workspaces_reference_object_keys_are_dropped_never_signed(world: World, monkeypatch: pytest.MonkeyPatch):
    _deployment_objects_unread(monkeypatch)
    monkeypatch.setattr(settings_handler, '_signed_asset_url', lambda *_a: pytest.fail('signed a deployment object'))
    _table().update_item(
        Key={'pk': f'WS#{WS_A}#SETTINGS#design_system', 'sk': f'REF#{REF_A}'},
        UpdateExpression='SET extracted_design.logo = :l',
        ExpressionAttributeValues={':l': {'source_url': 'https://example.com/logo.png', 'content_type': 'image/png',
                                          'preview_key': f'company-context/design/logo_preview_{REF_A}.png'}})
    status, body = world.call('GET', '/settings/design-system', ws=WS_A, caller=VIC)
    assert status == 200
    assert 'company-context/design/' not in str(body)


@pytest.mark.usefixtures('world')
def test_a_workspaces_reference_list_is_its_own():
    listed = company_context.list_references(_table(), include_archived=True,
                                             workspace=WorkspaceScope(WS_A))
    assert sorted(r['id'] for r in listed) == sorted([REF_A, _archived(REF_A)])


@pytest.mark.parametrize(('method', 'template'), _REFERENCE_ROUTES, ids=[t for _m, t in _REFERENCE_ROUTES])
def test_a_design_object_route_is_refused_by_name_in_a_workspace(world: World, method: str, template: str):
    before = _rows()
    status, body = world.call(method, template.format(ref=REF_A), ws=WS_A, caller=ADA)
    assert (status, body.get('code')) == (409, 'not_per_workspace_yet')
    assert 'not per workspace yet' in str(body)
    assert _rows() == before


@pytest.mark.parametrize(('method', 'path', 'payload'), _OBJECT_WRITES)
def test_a_design_object_write_is_refused_by_name_in_a_workspace(world: World, monkeypatch: pytest.MonkeyPatch,
                                                                  method: str, path: str, payload: dict):
    _deployment_objects_unread(monkeypatch)
    before = _rows()
    status, body = world.call(method, path, ws=WS_A, caller=ADA, body=payload)
    assert (status, body.get('code')) == (409, 'not_per_workspace_yet')
    assert 'not per workspace yet' in str(body)
    assert _rows() == before


def test_without_a_workspace_a_reference_route_acts_on_the_deployments_reference(world: World):
    status, body = world.call('POST', f'/settings/design-system/references/{REF_DEP}/apply', ws=None, caller=ADA)
    assert status == 200, body
    assert f'{DEPLOYMENT_MARK} extracted' in str(body)


# ── Until the flip: the deployment's, exactly as before ───────────────────────────────────────────────────────────

@pytest.mark.parametrize(('path', 'expected'), [
    pytest.param('/settings/company-context', f'{DEPLOYMENT_MARK} vision', id='company-context'),
    pytest.param('/settings/my-context', f'{DEPLOYMENT_MARK} own goal', id='my-context'),
    pytest.param('/settings/design-system', f'{DEPLOYMENT_MARK} guidelines', id='design-system'),
])
def test_with_the_seam_off_a_workspace_header_changes_nothing(world: World, monkeypatch: pytest.MonkeyPatch,
                                                              path: str, expected: str):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, body = world.call('GET', path, ws=WS_B, caller=ADA)
    assert status == 200
    assert expected in str(body)
    assert B_MARK not in str(body)


@pytest.mark.parametrize(('path', 'payload', 'pk', 'field', 'value'), [
    pytest.param('/settings/company-context', {'vision': 'deployment new', 'objectives': []},
                 'SETTINGS#company_context', 'vision', 'deployment new', id='company-context'),
    pytest.param('/settings/my-context', {'objectives': [{'title': 'deployment new'}]},
                 'USERCTX#sub-ada', 'objectives', 'deployment new', id='my-context'),
    pytest.param('/settings/design-system', {'tokens': {}, 'guidelines': 'deployment new'},
                 'SETTINGS#design_system', 'guidelines', 'deployment new', id='design-system'),
])
def test_with_the_seam_off_a_save_naming_a_workspace_writes_the_deployments_row(
        world: World, monkeypatch: pytest.MonkeyPatch, path: str, payload: dict, pk: str, field: str, value: str):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    before = {row['pk']: row for row in _rows() if row['pk'].startswith('WS#') and row['sk'] == 'config'}
    status, _body = world.call('PUT', path, ws=WS_A, caller=ADA, body=payload)
    assert status == 200
    table = _table()
    assert value in str(table.get_item(Key={'pk': pk, 'sk': 'config'})['Item'][field])
    assert {row['pk']: row for row in _rows() if row['pk'].startswith('WS#') and row['sk'] == 'config'} == before


# ── The onboarding step "Set your objectives" reads the row the my-context route writes ─────────────────────────────

def _objectives_ticked(world: World) -> bool:
    status, _body = world.call('PUT', '/settings/my-onboarding', ws=WS_A, caller=VIC, body={'playbook': 'product'})
    assert status == 200
    status, body = world.call('GET', '/settings/my-onboarding', ws=WS_A, caller=VIC)
    assert status == 200
    return body['signals']['objectives_set']


def test_objectives_saved_in_a_workspace_tick_its_onboarding_step(world: World):
    world.call('PUT', '/settings/my-context', ws=WS_A, caller=VIC, body={'objectives': [{'title': f'{A_MARK} vic'}]})
    assert _objectives_ticked(world) is True


def test_deployment_objectives_do_not_tick_a_workspaces_onboarding_step(world: World):
    _table().put_item(Item={'pk': 'USERCTX#sub-vic', 'sk': 'config',
                                                     'objectives': [{'title': 'deployment vic'}]})
    assert _objectives_ticked(world) is False


def test_with_the_seam_off_the_onboarding_step_reads_the_deployments_objectives(world: World,
                                                                                monkeypatch: pytest.MonkeyPatch):
    _table().put_item(Item={'pk': 'USERCTX#sub-vic', 'sk': 'config',
                                                     'objectives': [{'title': 'deployment vic'}]})
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    assert _objectives_ticked(world) is True

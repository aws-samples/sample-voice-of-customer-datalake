"""`scripts/project-import.py --workspace`: a bundle's project imported into one workspace (docs/project-export.md).

The two moto deployments of test_project_bundle_scripts.py (its fixtures, reused), the target made a deployment on
workspaces by its deployed record (the SSM parameter lib/utils/workspaces-native.ts writes) and given a voc-workspaces
holding one workspace, created by the platform's own writer (shared/platform_workspaces.py ``create_workspace``).
"""
import dataclasses
import json
import sys
from typing import Any

import boto3
import pytest

from shared.platform_workspaces import create_workspace, new_workspace_id, parse_new_workspace
from shared.project_keys import document_listing, project_type_pk
from shared.project_tables import iter_project_rows, iter_registered_project_ids
from shared.prototype_pins import scoped_pin_form_id
from shared.test import test_project_bundle_scripts as base
from shared.test.moto_tables import create_pk_sk_table, item_at
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope, project_claim

# The fixtures of the deployment-scope tests, reused (a module attribute, not an import pytest would shadow).
scripts = base.scripts
world = base.world
PID, PROTO_ID, SERIES, PERSONAS = base.PID, base.PROTO_ID, base.SERIES, base.PERSONAS
SLUG = 'example-air'
NATIVE = '/tgt-voc/projects/workspaces-native'


def _workspace(table: Any, creator: str, slug: str = SLUG) -> str:
    return create_workspace(table, parse_new_workspace({'name': 'Example Air Ops', 'slug': slug}), creator)


@pytest.fixture
def native(world: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The target on workspaces, its voc-workspaces holding workspace ``example-air`` made by the target's owner."""
    boto3.client('ssm', region_name=base.REGION).put_parameter(Name=NATIVE, Value='true', Type='String')
    monkeypatch.delenv('PROJECTS_TABLE', raising=False)  # the suite's default names no table of these deployments
    workspaces = create_pk_sk_table('tgt-ws', boto3.resource('dynamodb', region_name=base.REGION))
    cli = sys.modules['project_bundle.cli']
    resolve = cli.resolve
    monkeypatch.setattr(cli, 'resolve', lambda session, prefix: dataclasses.replace(
        resolve(session, prefix), workspaces_table='tgt-ws'))
    return {**world, 'workspaces': workspaces, 'ws': _workspace(workspaces, 'sub-tgt-owner')}


def _member(native: dict[str, Any], sub: str, role: str) -> None:
    native['workspaces'].put_item(Item={'pk': f'WS#{native["ws"]}', 'sk': f'MEMBER#{sub}', 'role': role})


def _nothing_written(native: dict[str, Any]) -> bool:
    return (base._rows(native['tables']['tgt-p']), base._rows(native['tables']['tgt-a']),
            base._target_keys(native)) == ([], [], [])


class TestIntoAWorkspace:
    def test_every_key_and_object_is_the_workspaces_and_the_project_is_listed_there(self, native, capsys):
        _member(native, 'sub-tgt-editor', 'viewer')
        source, pk = native['tables']['src-p'], f'PROJECT#{PID}'
        for sk, index in (('META', 'TYPE#PROJECT'), (f'PRD#{base.PRD_ID}', f'{pk}#DOCUMENTS')):
            source.update_item(Key={'pk': pk, 'sk': sk}, UpdateExpression='SET gsi1pk = :p, gsi1sk = :s',
                               ExpressionAttributeValues={':p': index, ':s': '2026-01-01T00:00:00+00:00'})
        base._export(native, PID)
        assert base._import(native, '--workspace', native['ws']) == 0
        scope = WorkspaceScope(native['ws'])
        projects, aggregates = native['tables']['tgt-p'], native['tables']['tgt-a']
        # Only the workspace's keys, but the id's deployment-wide claim, which names the workspace.
        assert {row['pk'] for row in base._rows(projects) if not scope.owns(row['pk'])} == {f'PROJECT_ID#{PID}'}
        assert project_claim(projects, PID) == scope
        assert all(scope.owns(row['pk']) for row in base._rows(aggregates))
        assert all(key.startswith(f'ws/{scope.ws}/') for key in base._target_keys(native))
        # Listed as the workspace's stores read it: its registry, its project index, its partition.
        assert list(iter_registered_project_ids(projects, workspace=scope)) == [PID]
        rows = {row['sk']: row for row in iter_project_rows(projects, PID, workspace=scope)}
        assert rows['META']['gsi1pk'] == project_type_pk(workspace=scope)
        assert rows[f'PRD#{base.PRD_ID}']['gsi1pk'] == document_listing(PID, '', workspace=scope)['gsi1pk']
        assert (rows['META']['owner_sub'], set(rows['META']['members'])) == ('sub-tgt-owner', {'sub-tgt-editor'})
        assert f'COMMENT_SERIES#{SERIES}' in rows
        assert rows[f'PERSONA#{PERSONAS[0]}']['avatar_url'] == (
            f's3://tgt-bucket/ws/{scope.ws}/avatars/{PERSONAS[0]}/0123abcd.png')
        assert 'target: workspace' in capsys.readouterr().out

    def test_the_pin_form_is_the_workspaces_and_the_public_submit_finds_it(self, native):
        base._export(native, PID)
        assert base._import(native, '--workspace', native['ws']) == 0
        scope = WorkspaceScope(native['ws'])
        form = scoped_pin_form_id(PROTO_ID, workspace=scope)
        assert form != base.FORM_ID
        row = next(r for r in base._rows(native['tables']['tgt-p']) if r['sk'] == f'PROTOTYPE#{PROTO_ID}')
        assert row['pin_form_id'] == form
        assert {r['pk'] for r in base._rows(native['tables']['tgt-a'])} == {
            scope.key('FEEDBACK_FORM'), scope.key(f'PINS#{form}')}
        assert item_at(native['workspaces'], f'FORM#{form}', 'META')['workspace_id'] == scope.ws
        page = native['s3'].get_object(Bucket='tgt-bucket', Key=f'ws/{scope.ws}/prototypes/{PID}/{PROTO_ID}.html')
        assert page['Metadata']['pin-submit-url'] == f'{base.TGT_API}/feedback-forms/{form}/submit'
        assert base.FORM_ID not in page['Body'].read().decode()

    def test_a_slug_names_the_workspace(self, native):
        base._export(native, PID)
        assert base._import(native, '--workspace', SLUG) == 0
        assert list(iter_registered_project_ids(native['tables']['tgt-p'], workspace=WorkspaceScope(native['ws']))) == [
            PID]

    def test_new_ids_leave_no_source_id_and_stay_in_the_workspace(self, native):
        base._export(native, PID)
        assert base._import(native, '--workspace', native['ws'], '--new-ids') == 0
        scope = WorkspaceScope(native['ws'])
        dumped = json.dumps([base._rows(native['tables'][name]) for name in ('tgt-p', 'tgt-a')], default=str)
        for old in (PID, PROTO_ID, base.FORM_ID, SERIES):
            assert old not in dumped, old
        [new_pid] = iter_registered_project_ids(native['tables']['tgt-p'], workspace=scope)
        assert project_claim(native['tables']['tgt-p'], new_pid) == scope

    def test_a_member_who_is_not_one_of_the_workspace_is_dropped_and_reported(self, native, capsys):
        base._export(native, PID)
        assert base._import(native, '--workspace', native['ws']) == 0
        assert 'member editor@example.com is not a member of workspace' in capsys.readouterr().out
        meta = next(r for r in base._rows(native['tables']['tgt-p']) if r['sk'] == 'META')
        assert meta['members'] == {}


class TestRefused:
    @pytest.mark.parametrize('named', ['example-gone', 'ws_' + '0' * 26])
    def test_a_workspace_that_does_not_exist(self, native, capsys, named):
        base._export(native, PID)
        assert base._import(native, '--workspace', named) == 2
        assert f'workspace {named} does not exist on the target or is not active' in capsys.readouterr().err
        assert _nothing_written(native)

    def test_a_workspace_that_is_not_active(self, native, capsys):
        native['workspaces'].update_item(Key={'pk': f'WS#{native["ws"]}', 'sk': 'META'},
                                         UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                                         ExpressionAttributeValues={':s': 'deleting'})
        base._export(native, PID)
        assert base._import(native, '--workspace', SLUG) == 2
        assert 'is not active' in capsys.readouterr().err
        assert _nothing_written(native)

    def test_an_owner_who_is_not_a_member_is_named(self, native, capsys):
        native['ws'] = _workspace(native['workspaces'], 'sub-tgt-admin', slug='example-air-two')
        base._export(native, PID)
        assert base._import(native, '--workspace', native['ws']) == 2
        assert 'owner owner@example.com is not a member of workspace' in capsys.readouterr().out
        assert _nothing_written(native)

    def test_a_viewer_owns_nothing_and_owner_email_names_a_member_who_may(self, native, capsys):
        native['ws'] = _workspace(native['workspaces'], 'sub-tgt-admin', slug='example-air-two')
        _member(native, 'sub-tgt-owner', 'viewer')
        base._export(native, PID)
        assert base._import(native, '--workspace', native['ws']) == 2
        assert 'owner owner@example.com is a viewer of workspace' in capsys.readouterr().out
        assert base._import(native, '--workspace', native['ws'], '--owner-email', 'admin@example.com') == 0
        meta = next(r for r in base._rows(native['tables']['tgt-p']) if r['sk'] == 'META')
        assert meta['owner_sub'] == 'sub-tgt-admin'

    def test_without_workspace_on_a_deployment_on_workspaces(self, native, capsys):
        base._export(native, PID)
        assert base._import(native) == 2
        assert 'pass --workspace' in capsys.readouterr().err
        assert _nothing_written(native)

    def test_a_workspace_on_a_deployment_not_on_workspaces(self, native, capsys):
        boto3.client('ssm', region_name=base.REGION).delete_parameter(Name=NATIVE)
        base._export(native, PID)
        assert base._import(native, '--workspace', native['ws']) == 2
        assert 'import without --workspace' in capsys.readouterr().err
        assert _nothing_written(native)

    def test_a_deployed_record_of_another_value(self, native, capsys):
        boto3.client('ssm', region_name=base.REGION).put_parameter(Name=NATIVE, Value='yes', Overwrite=True,
                                                                     Type='String')
        base._export(native, PID)
        assert base._import(native, '--workspace', native['ws']) == 2
        assert "holds 'yes'" in capsys.readouterr().err

    def test_an_id_another_workspace_claimed(self, native, capsys):
        native['tables']['tgt-p'].put_item(Item={'pk': f'PROJECT_ID#{PID}', 'sk': 'CLAIM',
                                                 'workspace_id': new_workspace_id(), 'claimed_at': 'earlier'})
        base._export(native, PID)
        assert base._import(native, '--workspace', native['ws']) == 2
        assert 'claimed by another workspace' in capsys.readouterr().out
        assert len(base._rows(native['tables']['tgt-p'])) == 1

    def test_a_row_of_no_family_of_the_project_is_refused_before_any_write(self, native, capsys):
        base._export(native, PID)
        items = native['bundle'] / 'items.jsonl'
        stray = {'project_id': PID, 'table': 'projects', 'item': {'pk': f'RADAR#{PID}', 'sk': 'X'}}
        items.write_text(items.read_text() + json.dumps(stray) + '\n')
        assert base._import(native, '--workspace', native['ws']) == 2
        assert f'a row in partition RADAR#{PID} is not one of project' in capsys.readouterr().out
        assert _nothing_written(native)


@pytest.mark.usefixtures('scripts')
def test_the_deployed_record_is_the_one_the_cdk_app_writes():
    """LOCKSTEP: target.py reads the parameter lib/utils/workspaces-native.ts names and writes ``'true'`` to."""
    target = sys.modules['project_bundle.target']
    source = (repo_root() / 'lib' / 'utils' / 'workspaces-native.ts').read_text(encoding='utf-8')
    assert f"const PARAMETER_PATH = '{target.NATIVE_PARAMETER_PATH}';" in source
    assert f"export const DEPLOYED_ON = '{target.NATIVE_ON}';" in source
    assert (target.native_parameter_name(''), target.native_parameter_name('b')) == (
        '/voc/projects/workspaces-native', '/b-voc/projects/workspaces-native')

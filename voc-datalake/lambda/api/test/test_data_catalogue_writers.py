"""The projects API's REST writers store only what the projects and documents catalogues name (TENETS.md D7; G140;
shared/catalogue_projects.py, shared/catalogue_documents.py).

The writers are RUN, not read: in test_project_routes_workspace.py's world (two workspaces, the seam on), A's editor
creates a project, edits it and makes it public, creates a custom document and a hand-written PR/FAQ, and edits both
(a custom document's revision, the PR/FAQ's next version). Every project ``META`` row and every document row of a
project partition then holds only catalogued attributes, so adding a stored attribute without describing it fails
here. The seeded rows of the world are held to the same rule.
"""
from __future__ import annotations

import re
from typing import Any

from test_project_routes_workspace import ED, WS_A, World
from test_project_routes_workspace import world as core_world

from shared import data_catalogue

world = core_world
#: A project's own partition (the deployment's or one workspace's), never its version or registry partitions.
PROJECT_PARTITION = re.compile(r'(?:WS#[^#]+#)?PROJECT#[^#]+')


def _names(dataset: str) -> set[str]:
    return {entry['name'] for entry in data_catalogue.catalogue(dataset)['fields']}


def _ok(answer: tuple[int, Any]) -> Any:
    status, body = answer
    assert status in (200, 201), body
    return body


def _write_everything(world: World) -> None:
    project = _ok(world('POST', '/projects', ED, ws=WS_A, body={
        'name': 'Checkout', 'description': 'Why checkout stalls', 'purpose': 'Checkout issues',
        'filters': {'categories': ['delivery']}}))['project']
    path = f"/projects/{project['project_id']}"
    _ok(world('PUT', path, ED, ws=WS_A, body={'name': 'Checkout flow', 'description': 'Stalls', 'purpose': 'x'}))
    _ok(world('PUT', f'{path}/visibility', ED, ws=WS_A, body={'visibility': 'public'}))
    custom = _ok(world('POST', f'{path}/documents', ED, ws=WS_A, body={
        'document_type': 'custom', 'title': 'Notes', 'content': 'First notes'}))['document']
    prfaq = _ok(world('POST', f'{path}/documents', ED, ws=WS_A, body={
        'document_type': 'prfaq', 'title': 'Launch', 'content': '# Launch\n\nToday we launch.'}))['document']
    _ok(world('PUT', f"{path}/documents/{custom['document_id']}", ED, ws=WS_A, body={'content': 'Second notes'}))
    _ok(world('PUT', f"{path}/documents/{prfaq['document_id']}", ED, ws=WS_A,
              body={'content': '# Launch\n\nToday we launch it.'}))


def _rows(world: World) -> list[dict[str, Any]]:
    return world.table.scan()['Items']


def test_every_meta_row_holds_only_catalogued_attributes(world):
    _write_everything(world)
    metas = [row for row in _rows(world) if row.get('sk') == 'META' and PROJECT_PARTITION.fullmatch(str(row['pk']))]
    assert len(metas) >= 4
    assert set().union(*(set(row) for row in metas)) - _names('projects') == set()
    always = {entry['name'] for entry in data_catalogue.catalogue('projects')['fields'] if entry['always_present']}
    assert all(always <= set(row) for row in metas)


def test_every_document_row_holds_only_catalogued_attributes(world):
    _write_everything(world)
    documents = [row for row in _rows(world)
                 if 'document_id' in row and PROJECT_PARTITION.fullmatch(str(row['pk']))
                 and not str(row['sk']).startswith('PERSONA#')]
    # The seeded custom documents, the new one, the PR/FAQ's two versions.
    assert len(documents) >= 5
    assert {row['document_type'] for row in documents} >= {'custom', 'prfaq'}
    assert set().union(*(set(row) for row in documents)) - _names('documents') == set()
    stored = set().union(*(set(row) for row in documents))
    assert {'revision', 'edit_kind', 'version', 'base_title', 'origin', 'methodology', 'edited_from_id'} <= stored

"""The world of the platform's workspace delete route tests (8.00.00: the read, G110, and the cancel's replay, G107):
voc-workspaces and voc-aggregates in moto behind workspaces_handler.py, the workspace Acme Outfitters (``acme``) with
its listing row, its admin ADA and the platform admin PAT, the hard delete on and the delete job's invoke a mock."""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any
from unittest.mock import MagicMock, patch

from moto import mock_aws
from moto_helpers import invoke, rest_event
from test_workspaces_members_routes import ADA, PAT, WS
from workspaces_api_world import workspaces_api

import workspaces_handler

DELETE = '/me/workspaces/current/delete'
FUNCTION = 'voc-workspace-delete'
BODY = {'confirm_slug': 'acme', 'legal_basis': 'Customer contract ended (ticket 4512)'}


@dataclass
class DeleteWorld:
    workspaces: Any
    aggregates: Any
    invoke: MagicMock


@contextmanager
def delete_world(function: str = FUNCTION) -> Generator[DeleteWorld]:
    started = MagicMock()
    with mock_aws(), patch.dict('os.environ', {'WORKSPACE_HARD_DELETE': 'true'}), \
            workspaces_api({'DELETE_FUNCTION': function, 'invoke_lambda_async': started}) as (workspaces, aggregates):
        workspaces.put_item(Item={'pk': 'WORKSPACES', 'sk': f'acme outfitters#{WS}', 'workspace_id': WS,
                                  'name': 'Acme Outfitters', 'slug': 'acme', 'status': 'active'})
        yield DeleteWorld(workspaces, aggregates, started)


def call(world: DeleteWorld, lambda_context: Any, path: str, claims: dict = PAT, method: str = 'GET'):
    """The route at ``path``: the request (``DELETE``) in the workspace with its body, any other by a platform admin
    naming the workspace in its path."""
    event = rest_event(method, path, claims=claims, body=BODY if path == DELETE else None)
    if path == DELETE:
        event['headers']['X-Workspace-Id'] = WS
    return invoke(workspaces_handler, event, lambda_context, workspaces=world.workspaces)


def request_delete(world: DeleteWorld, lambda_context: Any) -> None:
    """The workspace's admin asks for the delete (202): its job row is ``waiting`` in the fence."""
    status = call(world, lambda_context, DELETE, claims=ADA, method='POST')[0]
    if status != 202:
        raise AssertionError(f'the delete request answered {status}, not 202')


def job_row(world: DeleteWorld) -> dict:
    return world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']

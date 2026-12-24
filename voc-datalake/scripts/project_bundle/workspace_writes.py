"""The writes of an import into a workspace (`--workspace`, docs/project-export.md), each through the workspace layer.

In the order a workspace's own create and its hard delete need (docs/multi-workspace.md, 3a and 3g):

1. ``register``: the project's id claimed deployment-wide (shared/ws_repo.py ``claim_project_id``,
   ``PROJECT_ID#{id}`` / ``CLAIM``) and listed in the workspace's registry (shared/project_keys.py
   ``project_registry_key``, with its ``created_at``), in ONE transaction (shared/project_writes.py
   ``transact_project_writes``), as shared/project_writes.py ``create_workspace_project`` writes them; then each
   copied comment series listed in the project's partition (``comment_series_item``), put if absent. The hard delete
   reaches a project's partitions only through its registry row, and a series' threads only through that list, so
   both go before anything they name. A claim this workspace already holds (an import stopped before its META) is
   kept: the registry row went in its transaction.
2. ``hold_pin_forms``: each pin form's lookup row ``FORM#{id}`` / ``META`` in voc-workspaces naming the workspace
   (shared/workspace_routing.py ``hold_lookup``), so the public submit finds a workspace's form.
3. The objects and rows, then META last, by the importer, through ``view`` (shared/ws_repo.py ``ws_table``: a key or
   index partition outside the workspace is refused before DynamoDB).
"""
from __future__ import annotations

import os
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

from botocore.exceptions import ClientError

from project_bundle.remap import lambda_on_path

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope, WorkspaceTable

NEW_ROW = 'attribute_not_exists(pk)'


class ClaimedElsewhereError(RuntimeError):
    """The project's id was claimed for another workspace between the plan and the write."""


def view(scope: WorkspaceScope, table: Any) -> WorkspaceTable:
    lambda_on_path()
    from shared.ws_repo import ws_table

    return ws_table(scope, table)


@contextmanager
def _as_projects_table(table: Any) -> Generator[None]:
    """The layer writes a claim only in the table ``PROJECTS_TABLE`` names (the Lambdas' setting): named so for the
    one transaction (this single-threaded script's environment), as it was after; another table already named
    refuses."""
    lambda_on_path()
    from shared.ws_repo import PROJECTS_TABLE_ENV

    before = os.environ.get(PROJECTS_TABLE_ENV)
    if before not in (None, table.name):
        raise SystemExit(f"{PROJECTS_TABLE_ENV} names another table than the target's voc-projects; unset it")
    os.environ[PROJECTS_TABLE_ENV] = table.name
    try:
        yield
    finally:
        if before is None:
            os.environ.pop(PROJECTS_TABLE_ENV, None)


def put_if_absent(scoped: WorkspaceTable, item: dict[str, Any]) -> None:
    """Put a row of the workspace only if its key is free (one already there is kept)."""
    lambda_on_path()
    from shared.aws import is_conditional_check_failure

    try:
        scoped.put_item(item, ConditionExpression=NEW_ROW)
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def register(table: Any, scope: WorkspaceScope, project_id: str, created_at: str,
             series: Iterable[str], listed_at: str) -> None:
    """Step 1 of the module docstring."""
    lambda_on_path()
    from shared.project_keys import comment_series_item, project_registry_key
    from shared.project_writes import transact_project_writes
    from shared.ws_repo import claim_project_id, project_claim

    claim = project_claim(table, project_id)
    if claim is None:
        registry_row = {**project_registry_key(project_id, workspace=scope), 'created_at': created_at}
        with _as_projects_table(table):
            transact_project_writes(table, [{'Put': {'TableName': table.name, 'Item': registry_row,
                                                     'ConditionExpression': NEW_ROW}}],
                                    workspace=scope,
                                    outside=claim_project_id(project_id, workspace=scope, claimed_at=created_at))
    elif claim != scope:  # claimed for another workspace since the plan read it: nothing of the project written
        raise ClaimedElsewhereError(f'project {project_id} was claimed for another workspace meanwhile')
    scoped = view(scope, table)
    for series_id in dict.fromkeys(series):
        put_if_absent(scoped, comment_series_item(project_id, series_id, listed_at, workspace=scope))


def hold_pin_forms(workspaces: Any, scope: WorkspaceScope, form_ids: Iterable[str], at: str) -> None:
    """Step 2 of the module docstring."""
    lambda_on_path()
    from shared.workspace_routing import hold_lookup

    for form_id in dict.fromkeys(form_ids):
        hold_lookup(workspaces, form_id, scope, at)


def claimed_elsewhere(table: Any, scope: WorkspaceScope, project_id: str) -> bool:
    """Whether ``project_id`` is claimed for another workspace than ``scope`` (shared/ws_repo.py ``project_claim``)."""
    lambda_on_path()
    from shared.ws_repo import project_claim

    claim = project_claim(table, project_id)
    return claim is not None and claim != scope

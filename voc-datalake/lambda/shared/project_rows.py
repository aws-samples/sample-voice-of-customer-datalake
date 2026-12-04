"""A project's one row by its sort key, read in a scope's project partition (``project_pk``): the one reader the
project routes share for a row they name by id (a prototype, a PRD)."""
from __future__ import annotations

from typing import Any

from shared.exceptions import NotFoundError
from shared.project_keys import project_pk
from shared.ws_repo import WorkspaceScope


def project_row(table: Any, project_id: str, sort_key: str, missing: str, *, workspace: WorkspaceScope | None
                ) -> dict[str, Any]:
    """The row ``sort_key`` names in ``workspace``'s project ``project_id`` (a consistent read), else
    ``NotFoundError(missing)``: another scope's row of the same ids is not found here."""
    item = table.get_item(Key={'pk': project_pk(project_id, workspace=workspace), 'sk': sort_key},
                          ConsistentRead=True).get('Item')
    if not item:
        raise NotFoundError(missing)
    return item

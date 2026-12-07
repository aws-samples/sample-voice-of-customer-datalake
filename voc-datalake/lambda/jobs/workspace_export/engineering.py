"""The engineering scope's rows and objects in its own workspace's export (docs/multi-workspace.md 3g3-c part 3).

The engineering agents keep data under one scope at a time: the engineering scope (shared/engineering_scope.py
``ENGINEERING_SCOPE``, default's workspace id once ``ENGINEERING_WORKSPACE`` names it; ``default`` before, which no
workspace id is). Only that workspace's export reads anything here; for any other, and without the engineering agents
or the setting (the job told no table and no bucket: lib/stacks/workspace-export-worker.ts), the entities hold nothing
and the manifest says why (``engineering.exported``). The table also holds the ``default`` originals M2 copies and
leaves until its cleanup: the Scan reaches them too, and only its prefix filter and the layer's row check keep the
export to the workspace's own rows.

* ``engineering``: voc-engineering's rows under ``WS#{ws}#`` (runs and their boards and conversations, the runs list
  and registry, knowledge packs and tenets, the agents' memory, cards, skills, spend and budgets, run requests, writes,
  sandboxes: about twenty key families, none listed in a registry an export could walk). A Scan of the table through
  the workspace's view (shared/ws_repo.py ``WorkspaceTable.scan``: filtered to ``begins_with(pk, 'WS#{ws}#')``, any
  other row refused), a page of at most ``PAGE_LIMIT`` evaluated rows at a time; it answers only the workspace's own
  rows by that filter and check (``default``'s originals are in the table too; other workspaces keep c1's 409). Each
  row whole, its index keys aside (``gsi*``): they are the
  workspace's own records, and voc-engineering keeps no credential (the connections' secrets are in SSM, which the
  export never reads).
* ``engineering_objects``: voc-eng-workspace under ``ws/{ws}/`` (shared/ws_repo.py ``WorkspaceObjects``: its current
  objects, in key order), each listed with its key (without ``ws/{ws}/``) and size. TODO(3g3-c part 4): copy their
  bytes into the zip as the raw bucket's objects are (objects.py, the handler's objects phase over a second bucket);
  until then they are listed, not included, and the manifest's note says so.

Each row comes with the cursor that resumes right after it: the Scan's position (``start``, a key of the table, often
another scope's: ``Limit`` applies before the filter) or the listing's last key (``after``, refused outside
``ws/{ws}/``: ``check_cursor``).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from jobs.workspace_export.pages import TABLE_KEY, Page, Row, items, key, last_key, start
from shared.engineering_scope import ENGINEERING_SCOPE
from shared.ws_repo import WorkspaceObjects, WorkspaceScope, WorkspaceTable, s3_prefix

__all__ = ['ENTITIES', 'NOTE', 'NOT_DEPLOYED', 'NOT_THE_SCOPE', 'EngineeringSource', 'check_cursor']

ENTITIES: Final = ('engineering', 'engineering_objects')
#: The rows one Scan page evaluates at most (before the filter).
PAGE_LIMIT: Final = 500
#: What a reader of the engineering entities should know, for each case.
NOTE: Final = (
    "The engineering agents' data of this workspace, the deployment's engineering scope: every row of voc-engineering "
    "under its partitions, whole but its index keys (engineering: runs, boards, conversations, knowledge packs, the "
    "agents' memory, cards, skills, spend, budgets, run requests, writes, sandboxes), and every current object of the "
    "engineering workspace bucket under its folder, listed by key and size (engineering_objects); the objects' bytes are "
    "not in this export yet, nor are the engineering agents' rows of this scope in voc-agents (its connections, "
    'issue claims and triage). Members are named by their ids, as the workspace\'s own collaboration data; no credential '
    'is kept there (the connections\' secrets are not exported).')
NOT_THE_SCOPE: Final = ("This workspace is not the deployment's engineering scope: the engineering agents keep no data "
                        'of it, so engineering and engineering_objects are empty.')
NOT_DEPLOYED: Final = ('This deployment runs no engineering agents: there is no engineering data to export, so '
                       'engineering and engineering_objects are empty.')
_INDEX_KEY_PREFIX: Final = 'gsi'


def check_cursor(entity: str, cursor: Mapping[str, Any], scope: WorkspaceScope) -> None:
    """A carried engineering cursor's own fields (handler.py ``RunState.from_event``): the listing's ``after`` none or
    a key under the workspace's folder; ValueError otherwise. A Scan's ``start`` is checked by the layer before the
    Scan is sent."""
    after = cursor.get('after')
    if entity == 'engineering_objects' and after is not None and not (
            isinstance(after, str) and after.startswith(s3_prefix(scope))):
        raise ValueError('an engineering objects cursor names a key outside the workspace')


def _shown(item: Mapping[str, Any]) -> dict[str, Any]:
    """A row as the export writes it: whole, but its index keys."""
    return {name: value for name, value in item.items() if not name.startswith(_INDEX_KEY_PREFIX)}


class EngineeringSource:
    """The engineering scope's own workspace's engineering rows and objects (the module docstring), through its views
    of voc-engineering and voc-eng-workspace (None without the engineering agents)."""

    def __init__(self, scope: WorkspaceScope, table: WorkspaceTable | None, objects: WorkspaceObjects | None) -> None:
        self.scope = scope
        self._table = table
        self._objects = objects

    def note(self) -> str:
        """The manifest's note: what the entities hold, or why they hold nothing."""
        if self.scope.ws != ENGINEERING_SCOPE:
            return NOT_THE_SCOPE
        return NOTE if self.exported() else NOT_DEPLOYED

    def exported(self) -> bool:
        """Whether this export reads the engineering data: the engineering scope's own workspace, with the agents."""
        return self.scope.ws == ENGINEERING_SCOPE and self._table is not None and self._objects is not None

    def page(self, entity: str, cursor: Mapping[str, Any]) -> Page:
        """One page of ``entity``; nothing, and no call sent, when this export does not read the engineering data."""
        table, objects = self._table, self._objects
        if self.scope.ws != ENGINEERING_SCOPE or table is None or objects is None:
            return Page([], None)
        if entity == 'engineering':
            return _rows_page(table, cursor)
        return _objects_page(self.scope, objects, cursor)


def _rows_page(table: WorkspaceTable, cursor: Mapping[str, Any]) -> Page:
    """One Scan page of the workspace's rows (the layer's filter and row check keep them its own)."""
    page = table.scan(Limit=PAGE_LIMIT, ConsistentRead=True, **start(cursor.get('start')))
    rows = [Row(_shown(item), {'start': key(item, TABLE_KEY)}) for item in items(page)]
    following = last_key(page)
    return Page(rows, {'start': following} if following else None)


def _objects_page(scope: WorkspaceScope, objects: WorkspaceObjects, cursor: Mapping[str, Any]) -> Page:
    """One listing page of the workspace's engineering objects, each by its key under its folder and its size."""
    after = cursor.get('after')
    page = objects.list_page(after if isinstance(after, str) else None)
    prefix = s3_prefix(scope)
    rows = [Row({'key': listed.key.removeprefix(prefix), 'size': listed.size}, {'after': listed.key})
            for listed in page.objects]
    return Page(rows, {'after': page.following} if page.following else None)

"""The engineering scope's rows and objects in its own workspace's export (docs/multi-workspace.md 3g3-c parts 3, 4).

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
* ``engineering_objects`` (3g3-c part 4): voc-eng-workspace under ``ws/{ws}/`` (shared/ws_repo.py ``WorkspaceObjects``:
  its current objects, in key order), each copied whole into the zip as
  ``engineering_objects/{its key without ws/{ws}/}``, exactly as the raw bucket's objects are (objects.py's rules and
  the handler's ``_write_objects``: the same names check, size cap, STORE or DEFLATE, measured rates and resumed
  streams), its checkpoint the last key handled (the run state's ``engineering_objects``, refused outside
  ``ws/{ws}/``: ``check_after``), so a hand-over between any two objects resumes right after it. The manifest's
  ``engineering.objects`` counts what went in and lists what did not, and why (``objects_section``).

The rows come with the cursor that resumes right after each: the Scan's position (``start``, a key of the table,
often another scope's: ``Limit`` applies before the filter).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from jobs.workspace_export.objects import ObjectsState
from jobs.workspace_export.pages import TABLE_KEY, Page, Row, items, key, last_key, start
from shared.engineering_scope import ENGINEERING_SCOPE
from shared.ws_repo import WorkspaceObjects, WorkspaceScope, WorkspaceTable, s3_prefix

__all__ = ['ENTITIES', 'NOT_DEPLOYED', 'OBJECTS_ENTITY', 'EngineeringSource', 'check_after', 'objects_section']

#: The engineering objects' entity: its phase, its count and its folder in the zip.
OBJECTS_ENTITY: Final = 'engineering_objects'
ENTITIES: Final = ('engineering', OBJECTS_ENTITY)
#: The rows one Scan page evaluates at most (before the filter).
PAGE_LIMIT: Final = 500
#: What a reader of the engineering entities should know, for each case.
NOTE: Final = (
    "The engineering agents' data of this workspace, the deployment's engineering scope: every row of voc-engineering "
    "under its partitions, whole but its index keys (engineering: runs, boards, conversations, knowledge packs, the "
    "agents' memory, cards, skills, spend, budgets, run requests, writes, sandboxes), and every current object of the "
    "engineering workspace bucket under its folder, whole, as engineering_objects/<its key without ws/<workspace id>/> "
    "(engineering_objects; engineering.objects lists any not included, and why). Not in it: the engineering agents' "
    "rows of this scope in voc-agents (its repository connections, issue claims and triage). Members are named by "
    "their ids, as the workspace's own collaboration data. The connections' secrets, kept in the parameter store, are "
    'not exported, but the exported rows and objects are not scanned for a secret one of them may hold.')
NOT_THE_SCOPE: Final = ("This workspace is not the deployment's engineering scope: the engineering agents keep no data "
                        'of it, so engineering and engineering_objects are empty.')
NOT_DEPLOYED: Final = ('This deployment runs no engineering agents: there is no engineering data to export, so '
                       'engineering and engineering_objects are empty.')
_INDEX_KEY_PREFIX: Final = 'gsi'


def check_after(after: object, scope: WorkspaceScope) -> None:
    """A carried listing key of the engineering objects: none, or a key under the workspace's folder; ValueError
    otherwise (handler.py ``RunState.from_event``: a malformed run state)."""
    if after is not None and not (isinstance(after, str) and after.startswith(s3_prefix(scope))):
        raise ValueError('an engineering objects cursor names a key outside the workspace')


def objects_section(count: int, state: ObjectsState) -> dict[str, Any]:
    """The manifest's ``engineering.objects``: how many objects went in and their bytes, the ones not included and why
    (objects.py's reasons), and where they are in the zip."""
    return {'count': count, 'bytes': state.copied_bytes, 'not_included': list(state.skipped),
            'not_included_count': state.skipped_count,
            'versions': ("Each object is its current version when the export's listing reached it; older versions "
                         'are not exported.'),
            'note': ("Every current object under the workspace's folder of the engineering workspace bucket, as "
                     'engineering_objects/<its key without ws/<workspace id>/>.')}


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

    def objects(self) -> WorkspaceObjects | None:
        """voc-eng-workspace's view of the workspace's folder, whose objects the handler copies into the zip
        (``engineering_objects``); None, and no call sent, when this export does not read the engineering data."""
        return self._objects if self.exported() else None

    def page(self, entity: str, cursor: Mapping[str, Any]) -> Page:
        """One page of the ``engineering`` rows; nothing, and no call sent, when this export does not read the
        engineering data. The objects are not rows: the handler copies them (``objects``)."""
        table = self._table
        if entity != 'engineering' or not self.exported() or table is None:
            return Page([], None)
        return _rows_page(table, cursor)


def _rows_page(table: WorkspaceTable, cursor: Mapping[str, Any]) -> Page:
    """One Scan page of the workspace's rows (the layer's filter and row check keep them its own)."""
    page = table.scan(Limit=PAGE_LIMIT, ConsistentRead=True, **start(cursor.get('start')))
    rows = [Row(_shown(item), {'start': key(item, TABLE_KEY)}) for item in items(page)]
    following = last_key(page)
    return Page(rows, {'start': following} if following else None)

"""A workspace's engineering rows and objects in its export (docs/multi-workspace.md 3g3-c parts 3, 4; 8.00.00).

Since 8.00.00 every workspace has its own engineering agents, keyed by its id (shared/engineering_scope.py
``scope_of``): every workspace's export reads its engineering data here. Without the engineering agents (the job told
no table and no bucket: lib/stacks/workspace-export-worker.ts) the entities hold nothing and the manifest says why
(``engineering.exported``). The table also holds the deployment's ``default`` scope and every other workspace's rows:
the Scan reaches their keys too, and its prefix filter and the layer's row check keep the export to the workspace's own
keys; since the 8.00.00 review (cdk-iam-07) the Scan is keys-only (``KEYS_ONLY``: the role's Scan requires it) and the
rows are read whole by BatchGetItem of those keys, which IAM holds to one workspace id's partitions (``WS#<one
id>#*``: never ``default``'s), as the hard delete's keys-only Scan. The runs' routing rows (``RUN_SCOPE#<run>``, ``RUN_SCOPES``, shared/engineering_run_scopes.py) name no
workspace's partition: routing only, never exported (entities.py ``NOT_EXPORTED`` ``engineering_routing``).

* ``engineering``: voc-engineering's rows under ``WS#{ws}#`` (runs and their boards and conversations, the runs list
  and registry, knowledge packs and tenets, the agents' memory, cards, skills, spend and budgets, run requests, writes,
  sandboxes: about twenty key families, none listed in a registry an export could walk). A keys-only Scan of the
  table through the workspace's view (shared/ws_repo.py ``WorkspaceTable.scan``: filtered to ``begins_with(pk,
  'WS#{ws}#')``, any other row refused), a page of at most ``PAGE_LIMIT`` evaluated rows at a time, then its keys read
  by the view's BatchGetItem (``batch_get_item``: every key checked in the scope, strongly consistent), the rows in
  the Scan's order (a row gone meanwhile left out); it answers only the workspace's own rows by that filter and check (``default``'s originals are in the table too; other workspaces keep c1's 409). Each
  row whole, its index keys aside (``gsi*``), every text in it scanned for a credential and redacted (8.00.00, W7d:
  secret_scan.py ``scanned_row``): they are the workspace's own records, and voc-engineering keeps no credential (the
  connections' secrets are in SSM, which the export never reads).
* ``engineering_agents`` (8.00.00, W7d): the engineering agents' own rows in voc-agents, keyed by the workspace's id
  outside ``WS#{ws}#`` (its connections, their audit and CI attestations, its GitHub Apps, issue claims and triage),
  engineering_agents.py.
* ``engineering_objects`` (3g3-c part 4): voc-eng-workspace under ``ws/{ws}/`` (shared/ws_repo.py ``WorkspaceObjects``:
  its current objects, in key order), each copied whole into the zip as
  ``engineering_objects/{its key without ws/{ws}/}``, exactly as the raw bucket's objects are (objects.py's rules and
  the handler's ``_write_objects``: the same names check, size cap, STORE or DEFLATE, measured rates and resumed
  streams), its checkpoint the last key handled (the run state's ``engineering_objects``, refused outside
  ``ws/{ws}/``: ``check_after``), so a hand-over between any two objects resumes right after it. The manifest's
  ``engineering.objects`` counts what went in and lists what did not, and why (``objects_section``). A session
  transcript among them is read whole and redacted before it is written (handler.py, secret_scan.py
  ``scanned_transcript``); one that cannot be scanned is listed ``not_scanned`` and left out.

The rows come with the cursor that resumes right after each: the Scan's position (``start``, a key of the table,
often another scope's: ``Limit`` applies before the filter).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from jobs.workspace_export.engineering_agents import ENTITY as AGENTS_ENTITY
from jobs.workspace_export.engineering_agents import agents_rows_page
from jobs.workspace_export.objects import ObjectsState
from jobs.workspace_export.pages import TABLE_KEY, Page, Row, items, key, last_key, start
from jobs.workspace_export.secret_scan import scanned_row
from shared.dynamo_paging import KEYS_ONLY
from shared.ws_repo import WorkspaceObjects, WorkspaceScope, WorkspaceTable, s3_prefix

__all__ = ['ENTITIES', 'NOT_DEPLOYED', 'OBJECTS_ENTITY', 'EngineeringSource', 'check_after', 'objects_section']

#: The engineering objects' entity: its phase, its count and its folder in the zip.
OBJECTS_ENTITY: Final = 'engineering_objects'
#: (W7d) the agents' own voc-agents rows after voc-engineering's: a run carried past ``engineering`` across the
#: release writes them; one past them finishes without them (entities.py ``ENTITIES``: phases are named).
ENTITIES: Final = ('engineering', AGENTS_ENTITY, OBJECTS_ENTITY)
#: The rows one Scan page evaluates at most (before the filter).
PAGE_LIMIT: Final = 500
#: What a reader of the engineering entities should know, for each case.
NOTE: Final = (
    "The engineering agents' data of this workspace: every row of voc-engineering "
    "under its partitions, whole but its index keys (engineering: runs, boards, conversations, knowledge packs, the "
    "agents' memory, cards, skills, spend, budgets, run requests, writes, sandboxes), the engineering agents' rows of "
    "this workspace in voc-agents (engineering_agents: its repository connections, their audit and CI attestations, "
    "its GitHub Apps, issue claims and triage), and every current object of the engineering workspace bucket under "
    "its folder, as engineering_objects/<its key without ws/<workspace id>/> (engineering.objects lists any not "
    "included, and why). Members are named by their ids, as the workspace's own collaboration data. The "
    "credentials, kept in the parameter store, are never exported, and every row and session transcript was scanned "
    "for one before it was written (engineering.secret_scan).")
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
    """The workspace's engineering rows and objects (the module docstring), through its views of voc-engineering and
    voc-eng-workspace (None without the engineering agents)."""

    def __init__(self, scope: WorkspaceScope, table: WorkspaceTable | None, objects: WorkspaceObjects | None,
                 agents: Any = None) -> None:
        self.scope = scope
        self._table = table
        self._objects = objects
        #: (W7d) voc-agents itself, for the engineering agents' rows outside the workspace's keys (engineering_agents.py
        #: checks each partition); None for an older caller, then they are not read.
        self._agents = agents

    def note(self) -> str:
        """The manifest's note: what the entities hold, or why they hold nothing."""
        return NOTE if self.exported() else NOT_DEPLOYED

    def exported(self) -> bool:
        """Whether this export reads the engineering data: with the agents (every workspace's, since 8.00.00)."""
        return self._table is not None and self._objects is not None

    def objects(self) -> WorkspaceObjects | None:
        """voc-eng-workspace's view of the workspace's folder, whose objects the handler copies into the zip
        (``engineering_objects``); None, and no call sent, when this export does not read the engineering data."""
        return self._objects if self.exported() else None

    def page(self, entity: str, cursor: Mapping[str, Any]) -> Page:
        """One page of the ``engineering`` rows or (W7d) the ``engineering_agents`` rows; nothing, and no call sent,
        when this export does not read the engineering data. The objects are not rows: the handler copies them
        (``objects``)."""
        table = self._table
        if not self.exported() or table is None:
            return Page([], None)
        if entity == AGENTS_ENTITY:
            return agents_rows_page(self._agents, self.scope, cursor) if self._agents is not None else Page([], None)
        return _rows_page(table, cursor) if entity == 'engineering' else Page([], None)


def _key_of(item: Mapping[str, Any]) -> tuple[str, ...]:
    """A row's table key, as a dict key."""
    return tuple(str(item[attribute]) for attribute in TABLE_KEY)


def _row(item: Mapping[str, Any]) -> Row:
    """A voc-engineering row as written (``_shown``, then every text redacted), resuming right after it."""
    shown, tally = scanned_row(_shown(item))
    return Row(shown, {'start': key(item, TABLE_KEY)}, tally)


def _rows_page(view: WorkspaceTable, cursor: Mapping[str, Any]) -> Page:
    """One keys-only Scan page of the workspace's keys (the layer's filter and row check keep them its own), its rows
    read whole by BatchGetItem and given in the Scan's order, so each row's cursor resumes right after it. ``view`` is
    named apart from the page's ``table`` so the raw-access guard sees the layer's own view (test_ws_raw_access.py)."""
    page = view.scan(Limit=PAGE_LIMIT, ConsistentRead=True, **KEYS_ONLY, **start(cursor.get('start')))
    keys = [key(item, TABLE_KEY) for item in items(page)]
    found = {_key_of(row): row for row in view.batch_get_item(keys)} if keys else {}
    rows = [_row(found[_key_of(wanted)]) for wanted in keys if _key_of(wanted) in found]
    following = last_key(page)
    return Page(rows, {'start': following} if following else None)

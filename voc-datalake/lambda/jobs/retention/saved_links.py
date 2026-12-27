"""voc-retention: an erasure by email reaches default's saved review link rows while M3's freeze stands (7.533.00's
Named, not fixed: "before M3's first real run"; TENETS.md D5; docs/multi-workspace.md "The cut-over mark", step 5).

M3's review-links route (scripts/workspaces/migration_routes.py ``route_review_links``) saves each deployment link it
routes to default whole, in default's control partition of voc-workspaces (``WS#{d}`` / ``MIGRATION#docshare#{id}``,
the link as it was under ``link``), so M4's rollback can write it back; step 7 (``drop_saved_links``) or the rollback
deletes them. Between the mark and then (a hold, a run that stopped) an erasure by email would pass them by, and a
rollback would write the erased address back. So the deployment's erasure by email walks them too, while the freeze
row stands and the mark names default (``applies`` and the first step's reads):

- each saved row's ``link`` is de-identified as the live review links are (project_people.py ``changes`` for a
  ``link``: the address out of ``audience.emails``, ``created_by_name`` and ``revoked_by`` that are the address become
  "Team member", a list audience left admitting nobody revoked by ``erasure``), the row kept;
- a contentless record of the attempt, then of the outcome, in voc-aggregates (``AUDIT#tombstone#migration_saved_links``
  / ``link#{digest of the id}#{job}`` and ``…#done``, as project_people.py records its rows), never the address;
- ONE UpdateItem sets the new ``link``, conditioned on the row's ``link`` as read; a row changed meanwhile is read
  again, at most ``MAX_TRIES`` times, then the job fails while it still names the address (``RowKeptChanging``: an
  admin reruns it, every step idempotent). A row gone meanwhile (step 7 or the rollback deleted it) is skipped.

A page of default's link registry a step (voc-projects ``WS#{d}#DOCSHARE_IDS``, the ids the route walked: one
strongly consistent Query, its sort keys only), each id's saved row read by its exact key (GetItem, its keys and
``link`` only: voc-workspaces is never queried beyond its listing); the cursor carried across hand-overs. No freeze
row, or no mark: nothing to walk (the rows exist only from the mark to step 7 or the rollback); a mark naming no
workspace id under the freeze stops the job (``MalformedMark``, 7.546.00: the strict reader).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import workspaces
from jobs.retention.copies import tombstone_record
from jobs.retention.deidentify import MAX_TRIES, RowKeptChanging
from jobs.retention.members import STORE_MEMBERS
from jobs.retention.project_people import ProjectPeopleEraser
from jobs.retention.runs import email_without_source
from shared.aws import is_conditional_check_failure
from shared.ingest_tables import table_view
from shared.migration_freeze import deployment_frozen
from shared.migration_mark import mark_names
from shared.project_keys import review_link_registry_pk
from shared.project_walk import ID_PAGE, checked_key, query_page
from shared.retention import PROJECT_COUNTER
from shared.review_share_audience import is_stored_share_id, link_digest
from shared.timestamps import now_iso
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, scope_from_message

#: The saved rows' sort keys (scripts/workspaces/migration_routes.py ``SAVED_LINK_SK_PREFIX``, LOCKSTEP) and the
#: attribute that holds the link (``SAVED_LINK_ATTRIBUTE``).
SAVED_LINK_SK_PREFIX: Final = 'MIGRATION#docshare#'
SAVED_LINK_ATTRIBUTE: Final = 'link'
#: What the walk reads of a saved row, and the attributes its write names (IAM's ``dynamodb:Attributes``, LOCKSTEP
#: with lib/stacks/retention-worker.ts).
SAVED_LINK_ATTRIBUTES: Final = ('pk', 'sk', SAVED_LINK_ATTRIBUTE)
#: The records' store and kind; the count on the job and audit rows is the projects' own (a saved row is a copy of
#: a deployment review link: ``project_rows_deidentified``).
STORE_SAVED_LINKS: Final = 'migration_saved_links'
KIND: Final = 'saved_link'
COUNTER: Final = PROJECT_COUNTER
PAGE_SIZE: Final = ID_PAGE


def applies(run: Mapping[str, Any], tables: Mapping[str, Any]) -> bool:
    """The deployment's erasure by email (no workspace named, no source), with voc-workspaces and voc-projects (the
    links' rule's) configured."""
    return (email_without_source(run) and not run.get('workspace_id') and STORE_MEMBERS in tables
            and 'projects' in tables)


class SavedLinkEraser:
    """One erasure's walk of default's saved link rows (the module docstring), one page a step."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any], value: str) -> None:
        # the link rule is the live links' own (project_people.py), on the same run and tables
        self._run, self._people, self._wanted = run, ProjectPeopleEraser(run, tables, value), value.strip()
        self._workspaces, self._projects, self._aggregates = (tables[STORE_MEMBERS], tables['projects'],
                                                              tables['aggregates'])

    def step(self, cursor: Mapping[str, Any] | None) -> dict[str, Any] | None:
        """One page from ``cursor`` (None: the start, which reads the freeze row and the mark), and the next cursor;
        None once done."""
        if not self._wanted:
            return None
        if not cursor:
            # the strict reader (7.546.00): a mark naming no workspace id stops the job (MalformedMark), never read
            # as no mark, whatever phase ran before this one
            default = mark_names(self._workspaces) if deployment_frozen(self._workspaces) else None
            if default is None:
                return None   # no freeze, or no mark: no saved row exists
            here: dict[str, Any] = {'ws': default}
        else:
            here = dict(cursor)
        default = str(here.get('ws') or '')
        if not is_workspace_id(default):
            raise ValueError("a saved links cursor that names no workspace")
        scope = scope_from_message({WORKSPACE_FIELD: default})   # the layer's own scope (shared/ws_repo.py)
        rows, after = query_page(table_view(scope, self._projects), review_link_registry_pk(workspace=scope),
                                 checked_key(here.get('after')), Limit=PAGE_SIZE, ConsistentRead=True,
                                 ProjectionExpression='sk')
        for share in (str(row.get('sk', '')) for row in rows):
            # the registry's own other rows (a backfill's marker) name no link; an id of either stored shape (G78)
            if is_stored_share_id(share):
                row = self._saved({'pk': f'WS#{default}', 'sk': f'{SAVED_LINK_SK_PREFIX}{share}'})
                if row is not None:
                    self._erase(row)
        return {'ws': default, 'after': after} if after else None

    def _saved(self, key: Mapping[str, str]) -> dict[str, Any] | None:
        """The saved row at ``key``, strongly consistent, its keys and ``link`` only; None when there is none (a link
        the route did not save: expired, or routed before)."""
        names = {f'#a{n}': name for n, name in enumerate(SAVED_LINK_ATTRIBUTES)}
        return self._workspaces.get_item(Key=dict(key), ConsistentRead=True, ProjectionExpression=', '.join(names),
                                         ExpressionAttributeNames=names).get('Item')

    def _erase(self, row: Mapping[str, Any]) -> None:
        """De-identify one saved row's link (the module docstring), recorded before and after."""
        key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
        if not key['sk'].startswith(SAVED_LINK_SK_PREFIX):
            raise ValueError('a row outside the saved links')
        job = self._run.get('job_id') or self._run['run_id']
        record = f"link#{link_digest(key['sk'][len(SAVED_LINK_SK_PREFIX):])}#{job}"
        current: Mapping[str, Any] | None = row
        for _try in range(MAX_TRIES):
            if not current:
                return   # deleted meanwhile (step 7, or the rollback)
            link = current.get(SAVED_LINK_ATTRIBUTE)
            if not isinstance(link, Mapping):
                return
            found = self._people.changes('link', link)
            if not found:
                return
            self._record(record, 'deidentifying')
            if self._write(key, link, {**link, **found}):
                self._record(f'{record}#done', 'deidentified')
                workspaces.count(self._run, COUNTER)
                return
            current = self._saved(key)
        link = (current or {}).get(SAVED_LINK_ATTRIBUTE)
        if isinstance(link, Mapping) and self._people.changes('link', link):
            raise RowKeptChanging('A saved review link kept changing while an address was being erased from it')

    def _record(self, sort_key: str, action: str) -> None:
        item = tombstone_record(self._run, STORE_SAVED_LINKS, sort_key, STORE_SAVED_LINKS, now_iso(), action=action)
        self._aggregates.put_item(Item={**item, 'kind': KIND})

    def _write(self, key: Mapping[str, str], old: Mapping[str, Any], new: Mapping[str, Any]) -> bool:
        """The new link, only while the row's link is as read; False when it changed meanwhile (or went)."""
        try:
            self._workspaces.update_item(
                Key=dict(key), UpdateExpression='SET #link = :new',
                ConditionExpression='attribute_exists(pk) AND #link = :old',
                ExpressionAttributeNames={'#link': SAVED_LINK_ATTRIBUTE},
                ExpressionAttributeValues={':new': dict(new), ':old': dict(old)})
        except ClientError as error:
            if is_conditional_check_failure(error):
                return False
            raise
        return True

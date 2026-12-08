"""voc-retention: an erasure by email takes the person's name off the rows that only record who did something
(VBF-2, TENETS.md D5; docs/multi-workspace.md "Erasure").

Some rows keep, beside what they hold, who saved or started them. Of those, Radar's (voc-radar, each scope's fixed
rows, shared/radar_keys.py):

- ``SETTINGS#radar`` / ``config`` and ``brands`` (a workspace's ``WS#{ws}#SETTINGS#radar``): ``updated_by``, the
  saver's username, or their ``sub`` when the request named no username (api/radar_handler.py ``_put_signed``);
- ``RADARSCAN`` / ``LAST`` (a workspace's ``WS#{ws}#RADARSCAN``): ``requested_by``, the ``sub`` of who asked for the
  latest scan ("Scan now"), empty for a scheduled one (jobs/radar_scan/handler.py). ``LOCK`` names nobody.

Nothing reads either field back (the Radar page shows neither, api/radar_handler.py ``_SCAN_TEXT_FIELDS``), so the
erasure REMOVEs it, the row's other fields untouched, its times too (the page shows the scan's). Each REMOVE is one
UpdateItem conditioned on the field still naming the person, so a row saved again since its read (by anyone) is left
as it is now, and a repeat after a hand-over changes nothing.

The person is the address's verified account as the prioritization ballots' walk resolves it (board_ballots.py, which
calls ``clear_scope`` once per scope it walks, when that scope's board is done: the deployment's, then every workspace
the platform lists, or a workspace's own job's one): its ``sub`` (saved before anything is erased) and its username
(carried in that walk's cursor only, never saved). Both are unique in the user pool, so a namesake is never taken for
the person; the directory ``name`` is never compared. A row whose ``updated_by`` is the username of an account deleted
before an erasure of this walk reached it is not reached, a rerun after the deletion included (no account, no
username; the saved ``sub`` still matches: TENETS.md D5's gap, as for the ballots' legacy labels). Nor is a "Scan
now" the person started that is still running when the walk passes its scope: the scan puts ``LAST`` whole when it
ends (jobs/radar_scan/handler.py ``_record``), ``requested_by`` included, so the erasure is rerun once it has ended.

The audit trail (TENETS.md D4) is the walk's own: before the first REMOVE of a job, ``started`` puts the job's record
(board_ballots.py ``_started``: one record pair per job, naming nothing but the job and its legal basis), so a job
whose only change is a Radar field is recorded as one that changed something. The row itself keeps no marker and its
``updated_at`` stays: the field is gone, not replaced (D5 over D4: a marker would say that someone was erased there).

The rows a scope has are read by their keys, strongly consistent: three GetItems per scope, never a Query or a Scan.
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import workspaces
from shared.aws import is_conditional_check_failure
from shared.ingest_tables import table_view
from shared.radar_keys import radar_settings_key, scan_key
from shared.retention import RADAR_PEOPLE_FIELDS_COUNTER, STORE_RADAR
from shared.ws_repo import WorkspaceScope

__all__ = ['clear_scope']

#: Each Radar row of a scope that records a person: (the row's key, its field). Every field is matched against the
#: person's subs and their own username alike: both are unique in the pool, so a match is always this person.
_RADAR_ROWS: Final = (
    (lambda scope: radar_settings_key('config', workspace=scope), 'updated_by'),
    (lambda scope: radar_settings_key('brands', workspace=scope), 'updated_by'),
    (lambda scope: scan_key('LAST', workspace=scope), 'requested_by'),
)


def clear_scope(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None,
                people: Collection[str], usernames: Collection[str], started: Callable[[], None]) -> None:
    """Take the person (``people``: their subs; ``usernames``: their account's) off each of ``scope``'s Radar rows
    that names them, ``started`` called before each change (the job's record, put once); a cleared field counted
    (``radar_people_fields_cleared``). Without voc-radar, nothing."""
    radar = tables.get(STORE_RADAR)
    if radar is None or not people:
        return
    view = table_view(scope, radar)
    for key_of, field in _RADAR_ROWS:
        key = key_of(scope)
        item = view.get_item(key, ConsistentRead=True).get('Item') or {}
        value = item.get(field)
        if not (isinstance(value, str) and value and (value in people or value in usernames)):
            continue
        started()
        if _removed(view, key, field, value):
            workspaces.count(run, RADAR_PEOPLE_FIELDS_COUNTER)


def _removed(view: Any, key: dict[str, str], field: str, value: str) -> bool:
    """``field`` REMOVEd from the row at ``key`` while it still holds ``value``; False when it no longer does (saved
    again meanwhile, or gone)."""
    try:
        view.update_item(key, UpdateExpression='REMOVE #field', ConditionExpression='#field = :value',
                         ExpressionAttributeNames={'#field': field}, ExpressionAttributeValues={':value': value})
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        return False
    return True

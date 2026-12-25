"""voc-retention: which ended engineering runs cite the erased person's reviews (7.589.00, the engineering bucket's
erasure, part B; the Mac's Q3 of 2026-12-13: an issue's text and its authors' logins are reached through an erased
review id; TENETS.md D5).

An engineering run's META keeps the review ids it worked from (``feedback.ids``, at most 50). A run that names none
of the person's subs still holds the person's words when it cites one of their reviews: its transcripts carry the
review's text. Such a run is reached as one that names them (engineering_actors.py, engineering_objects.py): its
objects go before the lineage pass, the job's last phase, removes the erased ids from its META.

The person's reviews are those an erasure of the same address deleted: a tombstone (copies.py ``tombstone_record``)
names the run that wrote it (``run_id``), so an id is the person's when its tombstone's run is this run or an earlier
erasure whose audit row (runs.py ``write_audit``) holds the same ``value_hash``. Those runs and the sources they
erased from are read once per job (``person_state``: the retention audit's one partition, as engineering_lineage.py's
``audited_sources`` reads it) and carried; each run's ids are then looked up by ``BatchGetItem`` of their tombstones
under those sources (the tombstones of the run's own scope, engineering_lineage.py ``tombstone_scopes``: in the
deployment's scopes the deployment's, ``{id}``, and, once the engineering scope is default's id, default's,
``{ws}#{id}``; in a workspace's own scope, 8.00.00 per workspace, that workspace's alone), their ``run_id`` only.

Why the actors walk hosts it, not the lineage pass (which also reads every run's ``feedback``): a reached run's objects
go before its ids are marked, and the walk already carries part A's paged deletion; for an address no account holds
the prioritization ballots' phase walks the engineering runs alone (board_ballots.py ``CITED_ONLY``). The audit
partition is then read twice a job, here and by the lineage pass (its own ``audited_sources``).

A run still under way that cites the person is left as it is, counted under way (the erasure not complete). Its
ids stay (engineering_lineage.py ``_unsettled``: no lineage pass takes an id while its erasure is not settled by a
job of the address that walks them, ``walks_engineering_runs``, completing them), so the address's next job finds it
by them once it
ends, whatever other jobs ran between; so does a run a failed job, or an erasure that walks none, never reached.

Not reached (named in D5): an earlier erasure of the address typed in another case (its ``value_hash`` differs).
"""
from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import Any, Final

from jobs.retention import engineering_lineage, workspaces
from jobs.retention.copies import tombstone_key
from jobs.retention.lineage import TombstonesUnreadable
from jobs.retention.runs import AUDIT_PK
from shared.batch_get import batch_get_all
from shared.dynamo_paging import query_all
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE

#: The most runs of the address a job carries (each one erasure's run: far fewer exist).
MAX_RUNS: Final = 1_000
_BAD: Final = 'a carried engineering citations state is not one'


def person_state(aggregates_table: Any, run: Mapping[str, Any]) -> dict[str, list[str]]:
    """The runs whose tombstones are the person's (this run and every audited run of the same ``value_hash``) and the
    sources they erased from (reviews only: a board request names no review a run cites)."""
    rows = query_all(aggregates_table, {
        'KeyConditionExpression': '#pk = :pk', 'ProjectionExpression': '#run, #hash, #sources', 'ConsistentRead': True,
        'ExpressionAttributeNames': {'#pk': 'pk', '#run': 'run_id', '#hash': 'value_hash', '#sources': 'erased_sources'},
        'ExpressionAttributeValues': {':pk': AUDIT_PK}}, max_items=engineering_lineage.MAX_AUDIT_ROWS + 1)
    if len(rows) > engineering_lineage.MAX_AUDIT_ROWS:
        raise RuntimeError('The retention audit holds more runs than an erasure reads the citations of')
    value_hash = run.get('value_hash')
    theirs = [row for row in rows if isinstance(value_hash, str) and value_hash and row.get('value_hash') == value_hash]
    runs = {str(run['run_id']), *(str(row['run_id']) for row in theirs if isinstance(row.get('run_id'), str))}
    sources = {*(str(source) for source in run.get('erased_sources') or []),
               *(str(source) for row in theirs if isinstance(row.get('erased_sources'), list)
                 for source in row['erased_sources'] if isinstance(source, str))}
    sources.discard(FEATURE_REQUESTS_SOURCE)
    if len(runs) > MAX_RUNS or len(sources) > engineering_lineage.MAX_CARRIED_SOURCES:
        raise RuntimeError('The address has more erasures or sources than one erasure carries')
    return {'runs': sorted(runs), 'sources': sorted(sources)}


def checked_state(carried: object) -> dict[str, list[str]]:
    """A carried ``person_state``, checked (ValueError otherwise: a malformed run state)."""
    if not isinstance(carried, Mapping) or frozenset(carried) != frozenset({'runs', 'sources'}):
        raise ValueError(_BAD)
    return {'runs': workspaces.checked_strings(carried['runs'], cap=MAX_RUNS, pattern=engineering_lineage.CARRIED_ITEM, error=_BAD),
            'sources': workspaces.checked_strings(carried['sources'], cap=engineering_lineage.MAX_CARRIED_SOURCES,
                                                  pattern=engineering_lineage.CARRIED_ITEM, error=_BAD)}


def cites(aggregates_table: Any, state: Mapping[str, Collection[str]], ids: Sequence[str], walked: str) -> bool:
    """Whether one of ``ids`` (the ``feedback.ids`` of a run of scope ``walked``) has a tombstone one of the person's
    runs wrote, under that scope's tombstones (engineering_lineage.py ``tombstone_scopes``: the deployment's in its
    scopes, a workspace's own in that workspace's, 8.00.00 per workspace)."""
    wanted = list(dict.fromkeys(ids))
    if not wanted or not state['sources']:
        return False
    scopes = engineering_lineage.tombstone_scopes(walked)
    keys = [tombstone_key(source, feedback_id, scope) for scope in scopes for source in state['sources']
            for feedback_id in wanted]
    rows = batch_get_all(aggregates_table, keys, failure=TombstonesUnreadable('Tombstones could not be read'),
                         read_options={'ProjectionExpression': '#sk, #run',
                                       'ExpressionAttributeNames': {'#sk': 'sk', '#run': 'run_id'}})
    runs = set(state['runs'])
    return any(row.get('run_id') in runs for row in rows)


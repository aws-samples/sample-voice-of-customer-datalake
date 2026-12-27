"""voc-retention: the review ids the engineering agents' runs keep lose an erased one (7.84.00, projects 3g3-b;
TENETS.md D5 and D8; docs/multi-workspace.md, the project plan's 3g3-b).

With the engineering agents (on by default; ``-c engineeringAgents=false`` leaves them out) an engineering agent's
run keeps the ids of the reviews it started from (never
their text), in two places, neither with a ``ttl``:

- its engineering run's ``META`` in voc-engineering, ``WS#<scope>#RUN#<run>`` / ``META``: ``feedback``, ``{ids (at
  most 50), count, category}`` (engineering/runtime/runs.py, written once by the run's start);
- the issue's run claim in voc-agents, ``ISSUE_RUN#<scope>`` / ``<owner/name>#<n>`` (and its triage stage's
  ``…#triage``): ``feedback_id``, the review the GitHub issue was ingested as (shared/agents_store.py
  ``issue_claim_item``, create-only).

(``<scope>`` below is an engineering scope: the deployment's own, ``ENGINEERING_SCOPE`` (``default``, or the default
workspace's id once ``ENGINEERING_WORKSPACE`` names it, shared/engineering_scope.py), or, since 8.00.00, any
workspace's id: every workspace has its own engineering agents, keyed by its id. Which scopes a job walks
(``fixed_scopes``, then engineering_scopes.py): the deployment's walk takes ``walked_scopes()`` (the deployment's own
scope and its copies, ``default`` until the migration's cut-over, docs/multi-workspace.md 3g3-c, Option A), then the
deployment's job every other workspace's (an erasure: every workspace the platform lists; a retention window: the
workspaces whose items it deleted); any other workspace's own job its own id only (D8). Which tombstones apply
(``tombstone_scopes``): in the deployment's scopes (3g3-c part 4, ``_erased``) the deployment's (``{feedback_id}``,
lineage.py ``erased_ids``: every erasure before the cut-over, when the runs read the deployment's own feedback, and the
deployment's own since), and, once the scope is default's workspace id (``scope_workspace``), default's too
(``{ws}#{feedback_id}``: its items erased after the cut-over), the two lookups' union; in a workspace's own scope that
workspace's alone (``{ws}#{feedback_id}``: its runs read its own feedback). Never another workspace's tombstone (D8).
The phase runs for every erasure and for a retention window that deleted an item a walked scope's runs may cite
(``has_work``).

Which tombstones a cited id is looked up under (``sources``):

- the deployment's erasure (any field, deleting anything or nothing): every source a run of voc-retention ever deleted
  from, read from the retention audit rows (``AUDIT#retention``, each finished or failed run's ``erased_sources``,
  one strongly consistent Query of their one partition, at most ``MAX_AUDIT_ROWS``, past it the job fails, named),
  with this run's own. So a rerun of an erasure made before 7.84.00, which deletes nothing more, still removes the ids
  it left. Not counted: a source only an invocation killed before it wrote its audit row deleted from;
- the daily retention window: only once it deleted a deployment item (or, 8.00.00 per workspace, a workspace's, in
  that workspace's runs), and only the sources it deleted from (its trigger: a window that deletes nothing reads
  nothing here).

Not yet (7.589.00, the engineering bucket's erasure, part B): an id whose tombstone an erasure by email wrote, while
that erasure is not settled (``_unsettled``): its run has no audit row yet and is not this one (under way, or an
invocation killed before it wrote one); or it did not complete the engineering runs itself and no job of its address
(the same ``value_hash``) that walks them completed them having started once it had ended (one that started before
may have walked before its deletes), a job that walked the tombstone's scope (8.00.00 per workspace, ``covers``: the
deployment's job every scope, a workspace's own its own). Only an erasure by email without a source that walks them
does (``walks_engineering_runs``, ``_walk_complete``: since 8.00.00 every workspace's own job walks its own); one
limited to a source, or (7.593.00) a workspace's job whose walk never ran (no ``engineering_runs_walked``), completes
nothing and holds its ids the same way; a deployment's row without ``engineering_runs_complete`` (before 7.526.00)
has no walk to wait for.
This run, not yet ended, is settled by its own walk alone. Such an id stays, so the address's next job that walks
them still finds the runs that cite it (engineering_actors.py: one still
under way, one a failed job never reached, one an erasure that walks none left), whatever other jobs' lineage passes
ran between. A retention window's tombstone, an erasure's by another field and one from before 7.84.00 (no
``run_id``) go as before. The cost, named: the person's ids stay on the runs already reached until then, and for
good after an invocation killed before its audit row (its retry another run), failing safe (a follow-up). Read for
it: each id's tombstones' ``mode`` and ``run_id`` (the lookup's own ``BatchGetItem``) and, once an invocation meets
an erasure's tombstone it cannot settle by itself, one Query of the audit partition (``run_id``, ``value_hash``,
``field``, ``source``, ``workspace_id``, ``as_deployment_of``, its times, ``engineering_runs_complete``,
``engineering_runs_walked``; at most ``MAX_AUDIT_ROWS``).

An erased id is REMOVED, as from a project's artifacts (lineage.py): a run's ``feedback.ids`` keeps the others (its
``count`` and ``category`` are the trigger's, not ids: kept), a claim loses its ``feedback_id`` (the claim itself stays:
it is what keeps one issue to one run, ever); each row gains ``erased_evidence`` ``{count, job_id, mode, at}``
(lineage.py ``erased_mark``, ``count`` adding up over runs). Each update is conditional on the value read; a row
changed meanwhile is read again and tried again, at most ``MAX_TRIES`` times, then the job fails
(``EngineeringRowKeptChanging``, naming the engineering run). Counted: ``engineering_rows_marked``.

How the rows are found, never by a Scan:

- the claims: their one partition, ``ISSUE_RUN#<scope>``, by Query pages (``PAGE_SIZE``), projected to the key,
  ``feedback_id``, the claim's engineering run and the mark. Bounded by the claims there are: one per issue and stage
  that ever started a run;
- the runs: the runs list's month partitions, ``WS#<scope>#RUNLIST#<yyyy-mm>`` (one row per run started that month,
  since 7.51.00), from ``FIRST_MONTH`` to the clock's month, by Query pages projected to the key; then each listed
  run's ``META`` by one Query of its partition (``sk`` = ``META``), projected to the key, ``feedback`` and the mark.
  Bounded by the months since ``FIRST_MONTH`` (one partition each) and the runs they list. A run started before the
  runs list (7.47.00 to 7.50.00, 2026-11-16 to 2026-11-17) has no list row: its ``META`` is not reached (a gap
  docs/multi-workspace.md names).

The grants (lib/stacks/retention-worker.ts): Query of ``ISSUE_RUN#<scope>`` and UpdateItem there of
``CLAIM_ATTRIBUTES`` only; Query of ``WS#<scope>#RUNLIST#*`` and ``WS#<scope>#RUN#*`` of ``RUN_ATTRIBUTES`` only and
UpdateItem of ``WS#<scope>#RUN#*`` of those only; every Query says ``SPECIFIC_ATTRIBUTES``, no update asks for
anything back. A run partition holds the run's board, conversation and records too: IAM cannot pin the sort key, so
the Query and the UpdateItem reach any row of a run's partition (for those attributes only); the code reads and
updates its ``META`` only (the key condition, the update's key).

Every scope (D5): once ``ENGINEERING_WORKSPACE`` names default's id, M2 has copied the engineering rows under the id
and left the originals under ``default`` until its cleanup, so the deployment's walk reads every scope of
``walked_scopes()`` (``default``, then the id; ``default`` alone without the setting), the claims and the runs of each
in turn. Before M3's step 7 (3g3-c slice 2b) M2 has copied them while the scope is still ``default``: -c
migrationDefault (``MIGRATION_DEFAULT_WORKSPACE``) names the id, and the walk takes it the same way. Then (8.00.00 per
workspace) the deployment's job walks every other workspace's scope the same way (engineering_scopes.py). The grants
hold ``default``'s partitions and any one workspace id's (lib/utils/migration-default.ts ``erasureScopesOf``).

Who started or acted on a run (its ``started_by``, its ``RUNLOG#`` and board actors) is not this phase's: an erasure
by email sets them to the erased marker on an ended run in board_ballots.py's walk, which holds the person's subs
(engineering_actors.py, 7.499.00), reading the runs by the same month lists (``runlist_partition``, ``run_partition``).

The cursor: ``{part: 'claims', start}`` then ``{part: 'runs', month, start}``, each with the ``sources`` once read
(at most ``MAX_CARRIED_SOURCES``), so the audit rows are read once per job, not once per invocation, and, past the
first scope, the scope's position (engineering_scopes.py: ``scope``, its index in ``fixed_scopes``, absent for the
first, so a walk of ``default`` alone carries the cursors of before; ``named`` or ``listed`` past them); one of the
wrong shape fails the job (ValueError).
"""
from __future__ import annotations

import os
import re
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import engineering_scopes, workspaces
from jobs.retention.copies import tombstone_key
from jobs.retention.lineage import MARK_FIELD, TombstonesUnreadable, erased_mark
from jobs.retention.members import STORE_MEMBERS
from jobs.retention.runs import (
    AS_DEPLOYMENT_OF,
    AUDIT_PK,
    EMAIL_FIELD,
    ENGINEERING_RUNS_COMPLETE,
    ENGINEERING_RUNS_WALKED,
    LINEAGE_ALL,
    LINEAGE_WORKSPACES,
    MODE_ERASE,
    board_ballots_fields,
    walk_scope,
)
from shared.aws import is_conditional_check_failure
from shared.batch_get import batch_get_all
from shared.dynamo_paging import query_all
from shared.engineering_scope import DEFAULT_ENGINEERING_SCOPE, ENGINEERING_SCOPE
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
from shared.logging import logger
from shared.project_walk import StuckQuery, checked_key
from shared.retention import ENGINEERING_MARK_COUNTER, WORKSPACE_ITEM_COUNTER
from shared.review_sentences import REVIEW_HASHES_FIELD
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

#: The walk's tables keys: voc-engineering, configured with the engineering agents (on by default, off with
#: -c engineeringAgents=false), and voc-agents, in every build since 7.451.00 (the people fields, person_fields.py);
#: this walk needs both (``applies``).
STORE_ENGINEERING: Final = 'engineering'
STORE_AGENTS: Final = 'agents'
def erasure_scopes(scope: str) -> tuple[str, ...]:
    """The scopes an erasure walks when the engineering scope is ``scope`` (D5, 3g3-c part 3): ``default`` alone
    while it is ``default``; with ``ENGINEERING_WORKSPACE`` set, ``default`` then the id, because M2 copies the
    engineering rows under the id and leaves the originals under ``default`` until its cleanup, and an erasure must
    reach every copy. In that order, each once."""
    return tuple(dict.fromkeys((DEFAULT_ENGINEERING_SCOPE, scope)))


#: The engineering scope's erasure scopes (``erasure_scopes`` of the one scope read at import): ``scope_workspace``'s
#: source. Read at each use, so a test sets both.
ERASURE_SCOPES: Final = erasure_scopes(ENGINEERING_SCOPE)
#: The migration's default before M3's step 7 (3g3-c Option A's rest, slice 2b; TENETS.md D5): with
#: -c migrationDefault=<id> (lib/utils/migration-default.ts ``MIGRATION_DEFAULT_ENV``, LOCKSTEP) voc-retention carries
#: default's id, and the erasure walks it too, since M2 copies the engineering rows under it while the scope is still
#: ``default``. Read once, at import, never raising there (3g3-c slice 2b's review): a value that is not a workspace id
#: (only a hand-edit: the synth refuses one, lib/utils/migration-default.ts) is logged and read as none, so while a
#: default migrates ``require_copies_reached`` fails each job about to reach the engineering data, named, its audit row
#: written, and with none migrating there are no copies to miss.
MIGRATION_DEFAULT_ENV: Final = 'MIGRATION_DEFAULT_WORKSPACE'


def migration_default(environ: Mapping[str, str] | None = None) -> str | None:
    """The id -c migrationDefault set on this function, or None (a value that is no workspace id logged, ignored)."""
    value = (os.environ if environ is None else environ).get(MIGRATION_DEFAULT_ENV, '')
    if not value:
        return None
    if not is_workspace_id(value):
        logger.warning(f'{MIGRATION_DEFAULT_ENV} names no workspace id: read as unset')
        return None
    return value


MIGRATION_DEFAULT: Final = migration_default()


def walked_scopes() -> tuple[str, ...]:
    """The deployment's engineering scopes, each once, in this order: ``ERASURE_SCOPES``, then the migration's default
    (``MIGRATION_DEFAULT``) when it is not one already: the deployment's walk's fixed scopes (``fixed_scopes``; the
    deployment's job then walks every other workspace's, engineering_scopes.py). Fixed for the process (both are read
    at import), so a cursor's index into it means the same scope at each hand-over; ``scope_workspace`` never reads it,
    so default's own jobs gain no engineering reach before the scope is default's id (``walks_engineering_runs``).
    lib/utils/migration-default.ts ``erasureScopesOf`` grants ``default``'s partitions and any one workspace id's.
    Read at each call, so a test sets the module's two."""
    extra = () if MIGRATION_DEFAULT is None else (MIGRATION_DEFAULT,)
    return tuple(dict.fromkeys((*ERASURE_SCOPES, *extra)))


def scope_workspace() -> WorkspaceScope | None:
    """The engineering scope's workspace (default's, 3g3-c part 4): the last of ``ERASURE_SCOPES`` (the engineering
    scope itself) when it is a workspace id; None while the scope is ``default``, which is no workspace's. The scope
    is read once, at import (``ENGINEERING_SCOPE``, from ``ENGINEERING_WORKSPACE``, into ``ERASURE_SCOPES``); only the
    module's ``ERASURE_SCOPES`` is looked up at each call, so a test patches that."""
    last = ERASURE_SCOPES[-1]
    return scope_from_message({WORKSPACE_FIELD: last}) if is_workspace_id(last) else None


def _walk_complete(row: Mapping[str, Any]) -> bool | None:
    """(7.589.00) Whether a job, as its audit row (or this run) says, completed the engineering runs' walk for the
    person; None for a job with no such walk, whose ids go as before 7.589.00 and which settles no other job's: one
    that is no erasure by email (a retention window, an erasure by another field), or a workspace's own erasure by
    email that walks no engineering run (``engineering_job`` false: the migrating default's before the cut-over; since
    8.00.00 every other workspace's own job walks its own runs, and is read as one that walks them). Only an erasure by
    email that walks them reads its flag:
    False for one that walked none (limited to a source, or, 7.593.00, a workspace's job without
    ``engineering_runs_walked``: its walk never ran) (its ids stay until a job of the address that walks them
    completes after it); else its ``engineering_runs_complete``. A deployment's row (a workspace's without the
    marker read False above) without that flag has no walk to wait for (None): one
    from before 7.526.00 (the actors walk, from 7.499.00, shared ``board_ballots_complete`` until then, and nothing
    before), or a job whose ballots phase did not run (no user pool: retention-worker.ts always sets it)."""
    if row.get('field') != EMAIL_FIELD or not engineering_job(row):
        return None
    if row.get('source') or (row.get(WORKSPACE_FIELD) and not row.get(AS_DEPLOYMENT_OF)
                             and row.get(ENGINEERING_RUNS_WALKED) is not True):
        return False   # (walked none: limited to a source, or a workspace job whose walk never ran, runs.py)
    value = row.get(ENGINEERING_RUNS_COMPLETE)
    return value if isinstance(value, bool) else None


def walks_engineering_runs(ws: object) -> bool:
    """(7.593.00; 8.00.00 per workspace) Whether a job of ``ws`` (None: the deployment's) walks the engineering runs'
    actors and objects (engineering_actors.py): the deployment's job, and every workspace's own job (since 8.00.00 each
    workspace has its own engineering agents), each in its own scopes (``fixed_scopes``); never a value that is no
    workspace id, nor (3g3-c slice 2b) the migrating default's own job before the scope is its id: its id is among the
    deployment's scopes (``walked_scopes``: M2's copies of the deployment's rows), which only the deployment's job
    walks until the cut-over makes them default's (``scope_workspace``)."""
    if ws is None:
        return True
    own = scope_workspace()
    return is_workspace_id(ws) and (ws not in walked_scopes() or (own is not None and ws == own.ws))


def engineering_job(run: Mapping[str, Any]) -> bool:
    """Whether the run's erasure may reach the engineering agents' data: one of the deployment's scope (it names no
    workspace, or it is a default's job run as the deployment's scope past the mark, 7.469.00: ``walk_scope`` None),
    or (8.00.00 per workspace) any workspace's own, in that workspace's engineering data only (``fixed_scopes``, D8)."""
    named = run.get(WORKSPACE_FIELD)
    if not named or run.get(AS_DEPLOYMENT_OF):
        return True   # (runs.py ``walk_scope`` None, read without building a scope: the deployment's scope)
    return walks_engineering_runs(named)


def deployment_walk(run: Mapping[str, Any]) -> bool:
    """Whether the run's engineering walk is the deployment's (``walked_scopes()``): the deployment's job (runs.py
    ``walk_scope`` None), and the engineering scope's own workspace's once the scope is its id (default's, after M3's
    step 7 deploy: those scopes are default's copies, and its job is then the deployment's erasure). Its agent memory
    erasure refuses the person everywhere (agent_memory.py); any other workspace's job in its own scope alone."""
    own, scope = walk_scope(run), scope_workspace()
    return own is None or (scope is not None and own.ws == scope.ws)


def fixed_scopes(run: Mapping[str, Any]) -> tuple[str, ...]:
    """(8.00.00 per workspace) The engineering scopes the job walks first, in this order (engineering_scopes.py): the
    deployment's walk ``walked_scopes()`` (``deployment_walk``), any other workspace's job its own id (none for one
    that walks no engineering run, ``walks_engineering_runs``). The deployment's job then walks every other workspace's
    (engineering_scopes.py ``beyond``)."""
    if deployment_walk(run):
        return walked_scopes()
    own = walk_scope(run)
    return (own.ws,) if own is not None and walks_engineering_runs(own.ws) else ()


def tombstone_scopes(walked: str) -> list[WorkspaceScope | None]:
    """The tombstones an engineering run of scope ``walked`` is looked up under: in the deployment's scopes
    (``walked_scopes()``) the deployment's (``{id}``) and, once the scope is default's id, default's (``{ws}#{id}``,
    3g3-c part 4); in any other workspace's scope that workspace's alone (its runs read its own feedback, D8)."""
    if walked in walked_scopes():
        own = scope_workspace()
        return [None, *([own] if own is not None else [])]
    return [scope_from_message({WORKSPACE_FIELD: walked})]


def covers(row: Mapping[str, Any], walked: str) -> bool:
    """(8.00.00 per workspace) Whether the job of an audit row (or this run) walked the engineering scope ``walked``,
    so its completeness may settle a tombstone looked up there (``_unsettled``): the deployment's job every scope (its
    own, then every workspace's), the engineering scope's own workspace's the deployment's scopes, any other
    workspace's its own id alone."""
    named = row.get(WORKSPACE_FIELD)
    if not named or row.get(AS_DEPLOYMENT_OF):
        return True
    own = scope_workspace()
    if own is not None and named == own.ws:
        return walked in walked_scopes()
    return walked == named


#: The keys under one engineering scope (each of ``walked_scopes()``): the retention bundle holds no engineering runtime
#: module, so the keys are built here and a test holds them to the runtime's (engineering/connectors/identity.py
#: ``WORKSPACE``, agents_store.py ``ISSUE_RUN_PK``, runtime/runs.py).
def _claims_partition(scope: str) -> str:
    return f'ISSUE_RUN#{scope}'


def _runlist_prefix(scope: str) -> str:
    return f'WS#{scope}#RUNLIST#'


def _run_prefix(scope: str) -> str:
    return f'WS#{scope}#RUN#'


def runlist_partition(scope: str, month: str) -> str:
    """One month's runs list under ``scope`` (``WS#<scope>#RUNLIST#<yyyy-mm>``), as this walk and the erasure's walk of
    the runs' actors (engineering_actors.py, 7.499.00) read it."""
    return f'{_runlist_prefix(scope)}{month}'


def run_partition(scope: str, run_id: str) -> str:
    """A run's own partition under ``scope`` (``WS#<scope>#RUN#<run>``: its META, history, board, conversation)."""
    return f'{_run_prefix(scope)}{run_id}'
#: The first month a runs list was written in (7.51.00).
FIRST_MONTH: Final = '2026-11'
#: What the reads project and the updates name, the key included (the IAM statements' ``dynamodb:Attributes``, held
#: equal by a test); a claim's ``engineering_run_id`` is read only, to name the run of a claim that kept changing.
CLAIM_ATTRIBUTES: Final = ('pk', 'sk', 'feedback_id', 'engineering_run_id', 'erased_evidence')
RUN_ATTRIBUTES: Final = ('pk', 'sk', 'feedback', 'erased_evidence')
PAGE_SIZE: Final = 100
#: How often a mark is tried when its row changed since it was read (as boards.py ``MAX_TRIES``).
MAX_TRIES: Final = 3
#: The most retention audit rows (one per run of voc-retention) the deployment's erasure reads the sources of.
MAX_AUDIT_ROWS: Final = 100_000
_META: Final = 'META'
_MONTH: Final = re.compile(r'\A(\d{4})-(0[1-9]|1[0-2])\Z')
#: A run id (a ULID, engineering/runtime/interface.py ``check_run_id``).
RUN_ID: Final = re.compile(r'\A[0-9A-HJKMNP-TV-Z]{26}\Z')
_BAD_CURSOR: Final = 'a carried engineering lineage cursor is not one'


class EngineeringCopiesUnreached(RuntimeError):
    """A default migrates and this function's erasure does not walk its id (``walked_scopes``: deployed without
    -c migrationDefault, or with another id), so the engineering rows M2 copies under it would be missed: the job fails
    before its engineering phases, never ending completed past the copies (TENETS.md D5). Deploy with the flag, then
    run it again."""

    #: The failed job's next step (the handler shows a class's fixed text, never its message).
    what_to_do: Final = ('the migration copied the engineering data into the default workspace, which this deployment '
                         "does not erase yet: an administrator deploys with -c migrationDefault naming the default "
                         "workspace's id, then runs the erasure again")


def require_copies_reached(default: str | None) -> None:
    """Raise ``EngineeringCopiesUnreached`` while ``default`` (the migrating default, shared/platform_workspaces.py
    ``migrating_default``: from create-default until writes open at M3's step 7) is not walked. The migrating default
    alone decides, not M2's run records: a record is written after its copies, and its write may fail (``run_recorded:
    false``), so from create-default on the copies may exist (deploy the flag right after it)."""
    if default is not None and default not in walked_scopes():
        raise EngineeringCopiesUnreached(
            f"M2 copied the engineering rows under {default}, which this function's erasure does not walk: deploy with "
            f'-c migrationDefault={default}, then run the erasure again')


class EngineeringRowKeptChanging(RuntimeError):
    """A run's ``META`` or a claim changed under every try of its mark (``MAX_TRIES``): the job fails, naming the
    engineering run, and a rerun of the erasure marks it."""


def applies(tables: Mapping[str, Any]) -> bool:
    """With the engineering tables configured (the engineering agents); without them there is nothing to mark."""
    return STORE_ENGINEERING in tables and STORE_AGENTS in tables


def has_work(run: Mapping[str, Any]) -> bool:
    """An erasure that may reach the engineering data (``engineering_job``: of the deployment's scope, 7.469.00's
    default's job run as it included, or, 8.00.00 per workspace, any workspace's own in its own scope); always: a rerun
    reaches what an earlier one left. Or a retention window that
    deleted an item of the deployment's own feedback, or, once the scope is default's id, one that deleted in default
    (named in its ``LINEAGE_WORKSPACES``) or in every workspace at once (``LINEAGE_ALL``, which then counts as reaching
    default too: the reviews an engineering run cites), or (8.00.00 per workspace) the deployment's window that deleted
    in any workspace (engineering_scopes.py ``beyond``: those workspaces' runs cite them)."""
    if not engineering_job(run):
        return False
    if run.get('mode') == MODE_ERASE:
        return True
    if int(run.get('deleted_items') or 0) - int(run.get(WORKSPACE_ITEM_COUNTER) or 0) > 0:
        return True
    own = scope_workspace()
    if own is not None and (run.get(LINEAGE_ALL) is True or own.ws in (run.get(LINEAGE_WORKSPACES) or [])):
        return True
    # (8.00.00 per workspace) The deployment's window that deleted a workspace's items: that workspace's runs cite them.
    return engineering_scopes.beyond(run, erasure=False) is not None


def audited_sources(aggregates_table: Any) -> list[str]:
    """Every source a run of voc-retention deleted from, as its audit rows record it (``erased_sources``)."""
    rows = query_all(aggregates_table, {
        'KeyConditionExpression': '#pk = :pk', 'ProjectionExpression': '#sources', 'ConsistentRead': True,
        'ExpressionAttributeNames': {'#pk': 'pk', '#sources': 'erased_sources'},
        'ExpressionAttributeValues': {':pk': AUDIT_PK}}, max_items=MAX_AUDIT_ROWS + 1)
    if len(rows) > MAX_AUDIT_ROWS:
        raise RuntimeError('The retention audit holds more runs than an erasure reads the sources of')
    listed = (source for row in rows if isinstance(row.get('erased_sources'), list) for source in row['erased_sources'])
    return sorted({source for source in listed if isinstance(source, str) and source})


#: The most sources a cursor carries (each a source id: far fewer exist).
MAX_CARRIED_SOURCES: Final = 1_000
#: A carried source id or run id (no control character, at most 200): this cursor's and engineering_citations.py's.
CARRIED_ITEM: Final = re.compile(r'\A[^\x00-\x1f]{1,200}\Z')


def _checked_sources(carried: object) -> list[str]:
    """A carried list of sources (ValueError when it is not one: a malformed run state)."""
    return workspaces.checked_strings(carried, cap=MAX_CARRIED_SOURCES, pattern=CARRIED_ITEM, error=_BAD_CURSOR)


def next_month(month: str) -> str:
    """The month after ``month`` (``yyyy-mm``)."""
    year, number = (int(part) for part in month.split('-'))
    return f'{year + number // 12:04d}-{number % 12 + 1:02d}'


def _position(here: dict[str, Any]) -> dict[str, Any]:
    """The scope position a cursor carries (engineering_scopes.py), taken out of ``here``: ``named`` or ``listed`` past
    the fixed scopes, else ``scope`` (absent: the first fixed scope, as before 8.00.00). More than one fails the job."""
    kinds = [kind for kind in (engineering_scopes.FIXED, engineering_scopes.NAMED, engineering_scopes.LISTED)
             if kind in here]
    if len(kinds) > 1:
        raise ValueError(_BAD_CURSOR)
    kind = kinds[0] if kinds else engineering_scopes.FIXED
    return {kind: here.pop(kind, 0)}


def _carried_position(position: Mapping[str, Any]) -> dict[str, Any]:
    """A position as a cursor carries it: the first fixed scope as nothing (the cursors of before), any other as it is."""
    return {} if dict(position) == {engineering_scopes.FIXED: 0} else dict(position)


def checked_month(value: object, error: str = _BAD_CURSOR) -> str:
    """A carried month (``yyyy-mm``, not before ``FIRST_MONTH``); ValueError(``error``) otherwise."""
    if not isinstance(value, str) or not _MONTH.fullmatch(value) or value < FIRST_MONTH:
        raise ValueError(error)
    return value


class EngineeringLineage:
    """One run's walk of the engineering rows (the module docstring), one step at a time; ``clock`` the wall clock
    its last month is read from."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any],
                 clock: Callable[[], datetime] = workspaces.utc_now) -> None:
        self._run = run
        self._engineering = tables[STORE_ENGINEERING]
        self._agents = tables[STORE_AGENTS]
        self._aggregates = tables['aggregates']
        # (8.00.00 per workspace) voc-workspaces, whose listing the deployment's job walks past its fixed scopes.
        self._workspaces = tables.get(STORE_MEMBERS)
        self._clock = clock
        self._sources: list[str] | None = None
        self._audited: dict[str, Mapping[str, Any]] | None = None

    def _lookup_sources(self) -> list[str]:
        """The sources a cited id's tombstone is looked up under (the module docstring), read once per job (then
        carried in the cursor); reviews only (a board request's tombstone names no review an engineering run cites)."""
        if self._sources is None:
            own = [str(source) for source in self._run.get('erased_sources') or []]
            audited = audited_sources(self._aggregates) if self._run.get('mode') == MODE_ERASE else []
            self._sources = sorted({*own, *audited} - {FEATURE_REQUESTS_SOURCE})
        return self._sources

    def step(self, cursor: Mapping[str, Any] | None) -> dict[str, Any] | None:
        """One page from ``cursor`` (None: the start), and the next cursor; None once every month is read. Once the
        sources are read they travel in the cursor (``sources``), so a hand-over never reads the audit rows again."""
        here = dict(cursor) if cursor else {'part': 'claims', 'start': None}
        if 'sources' in here:
            self._sources = _checked_sources(here.pop('sources'))
        following = self._step(here)
        if following is not None and self._sources is not None:
            following['sources'] = list(self._sources)
        return following

    def _step(self, here: dict[str, Any]) -> dict[str, Any] | None:
        """One step in the cursor's scope (its position, engineering_scopes.py: ``scope``, an index into the job's fixed
        scopes, absent for the first, so a walk of the one scope ``default`` carries the cursors of before; ``named`` or
        ``listed`` past them), then the next scope's claims."""
        here = dict(here)   # (the caller's cursor is left as it was)
        position = _position(here)
        fixed, erasure = fixed_scopes(self._run), self._run.get('mode') == MODE_ERASE
        walked = engineering_scopes.current(self._run, fixed, position, erasure=erasure)
        following = self._scope_step(walked, here)
        if following is None:
            moved = engineering_scopes.following(self._run, fixed, position, self._workspaces, self._clock,
                                                 erasure=erasure)
            return None if moved is None else {'part': 'claims', 'start': None, **_carried_position(moved)}
        return {**following, **_carried_position(position)}

    def _scope_step(self, scope: str, here: dict[str, Any]) -> dict[str, Any] | None:
        if here.get('part') == 'claims':
            following = self._claims_page(scope, checked_key(here.get('start')))
            return {'part': 'claims', 'start': following} if following else {
                'part': 'runs', 'month': FIRST_MONTH, 'start': None}
        if here.get('part') != 'runs':
            raise ValueError(_BAD_CURSOR)
        month, last = checked_month(here.get('month')), max(FIRST_MONTH, self._clock().strftime('%Y-%m'))
        if month > last:
            return None
        following = self._runs_page(scope, month, checked_key(here.get('start')))
        if following:
            return {**here, 'start': following}
        return None if month == last else {'part': 'runs', 'month': next_month(month), 'start': None}

    # ── Reads ─────────────────────────────────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _page(table: Any, partition: str, start: Mapping[str, Any] | None, projection: Sequence[str],
              sort_key: str | None = None) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
        """One Query page of ``partition`` (its ``sk`` = ``sort_key`` when given), the ``projection`` only, saying so
        (``SPECIFIC_ATTRIBUTES``: the IAM statements require it); ``StuckQuery`` when it answers with ``start``."""
        names = {f'#a{n}': name for n, name in enumerate(projection)}
        request: dict[str, Any] = {
            'KeyConditionExpression': '#a0 = :pk' + (' AND #a1 = :sk' if sort_key is not None else ''),
            'ProjectionExpression': ', '.join(names), 'Select': 'SPECIFIC_ATTRIBUTES',
            'ExpressionAttributeNames': names,
            'ExpressionAttributeValues': {':pk': partition, **({':sk': sort_key} if sort_key is not None else {})},
            'Limit': PAGE_SIZE}
        if start:
            request['ExclusiveStartKey'] = dict(start)
        page = table.query(**request)
        following = page.get('LastEvaluatedKey') or None
        if following is not None and start and dict(following) == dict(start):
            raise StuckQuery('an engineering Query answered with the key it started from')
        return list(page.get('Items') or []), following

    def _row(self, table: Any, row: Mapping[str, Any], projection: Sequence[str]) -> dict[str, Any] | None:
        """``row`` read again (its key), or None when it is gone."""
        found, _ = self._page(table, str(row['pk']), None, projection, sort_key=str(row['sk']))
        return found[0] if found else None

    def _claims_page(self, scope: str, start: Mapping[str, Any] | None) -> dict[str, Any] | None:
        """One page of the issues' run claims of ``scope`` and their marks; the next page's key."""
        rows, following = self._page(self._agents, _claims_partition(scope), start, CLAIM_ATTRIBUTES)
        cited = [row for row in rows if isinstance(row.get('feedback_id'), str) and row['feedback_id']]
        erased = self._erased([row['feedback_id'] for row in cited], scope)
        for row in cited:
            if row['feedback_id'] in erased:
                self._mark(self._agents, row, CLAIM_ATTRIBUTES, lambda now: _claim_update(now, erased, self._run),
                           str(row.get('engineering_run_id') or 'unnamed'))
        return following

    def _runs_page(self, scope: str, month: str, start: Mapping[str, Any] | None) -> dict[str, Any] | None:
        """One page of a month's runs list of ``scope``, each listed run's ``META`` read and marked; the next page's
        key."""
        listed, following = self._page(self._engineering, runlist_partition(scope, month), start, ('pk', 'sk'))
        metas = []
        for row in listed:
            run_id = str(row.get('sk', '')).rsplit('#', 1)[-1]
            if not RUN_ID.fullmatch(run_id):
                continue   # a list row that names no run (none is written so): nothing to read
            found, _ = self._page(self._engineering, run_partition(scope, run_id), None, RUN_ATTRIBUTES,
                                  sort_key=_META)
            metas.extend((run_id, meta) for meta in found if ids_of(meta) is not None)
        erased = self._erased([one for _run_id, meta in metas for one in ids_of(meta) or []], scope)
        for run_id, meta in metas:
            if erased.intersection(ids_of(meta) or []):
                self._mark(self._engineering, meta, RUN_ATTRIBUTES, lambda now: _run_update(now, erased, self._run),
                           run_id)
        return following

    def _erased(self, ids: Sequence[str], walked: str) -> set[str]:
        """The ``ids`` an erasure removed, of the runs of scope ``walked`` (``tombstone_scopes``): in the deployment's
        scopes (3g3-c part 4, both eras) the deployment's tombstones (``{id}``: every erasure before the cut-over, and
        the deployment's own after it), and, once the scope is default's workspace id, default's (``{ws}#{id}``: its
        items erased after the cut-over); in any other workspace's scope (8.00.00 per workspace) that workspace's
        (``{ws}#{id}``). Never another workspace's (D8)."""
        sources = self._lookup_sources() if ids else []
        if not sources:
            return set()
        found = [row for scope in tombstone_scopes(walked) for row in self._tombstones(sources, ids, scope)]
        writers = {str(row['run_id']) for _id, row in found
                   if row.get('mode') == MODE_ERASE and isinstance(row.get('run_id'), str)}
        unsettled = self._unsettled(writers, walked)
        left = {one for one, row in found if row.get('run_id') in unsettled}
        return {one for one, _row in found} - left

    def _tombstones(self, sources: Sequence[str], ids: Sequence[str],
                    scope: WorkspaceScope | None) -> list[tuple[str, Mapping[str, Any]]]:
        """Each of ``ids``' tombstones under ``sources`` (lineage.py ``erased_ids``' keys), with its ``mode`` and the
        ``run_id`` that wrote it."""
        wanted = list(dict.fromkeys(ids))
        keys = [tombstone_key(source, feedback_id, scope) for source in sources for feedback_id in wanted]
        rows = batch_get_all(self._aggregates, keys, failure=TombstonesUnreadable('Tombstones could not be read'),
                             read_options={'ProjectionExpression': '#sk, #mode, #run',
                                           'ExpressionAttributeNames': {'#sk': 'sk', '#mode': 'mode',
                                                                        '#run': 'run_id'}})
        prefix = '' if scope is None else f'{scope.ws}#'
        return [(str(row['sk']).removeprefix(prefix), row) for row in rows]

    def _unsettled(self, writers: set[str], walked: str) -> set[str]:
        """Of ``writers`` (runs that wrote an erasure's tombstone looked up in scope ``walked``), those whose ids stay
        (the module docstring): an erasure by email not complete itself, and no job of its address that walks them
        complete that started once it had ended (one that started before may have walked before the writer's
        deletes), a job that walked ``walked`` (8.00.00 per workspace, ``covers``: a workspace's own job settles that
        workspace's tombstones only). This run is read by its own walk (the phase is its last), and has not ended: only
        its own completeness settles it."""
        mine = str(self._run.get('run_id'))
        own = {'value_hash': self._run.get('value_hash'), WORKSPACE_FIELD: self._run.get(WORKSPACE_FIELD),
               AS_DEPLOYMENT_OF: self._run.get(AS_DEPLOYMENT_OF), 'field': self._run.get('field'),
               'source': self._run.get('source'), 'started_at': self._run.get('started_at'),
               ENGINEERING_RUNS_COMPLETE: board_ballots_fields(self._run).get(ENGINEERING_RUNS_COMPLETE),
               ENGINEERING_RUNS_WALKED: self._run.get(ENGINEERING_RUNS_WALKED)}
        if not writers or (writers == {mine} and _walk_complete(own) is not False):   # (complete, or no such walk)
            return set()
        if self._audited is None:
            rows = query_all(self._aggregates, {
                'KeyConditionExpression': '#pk = :pk',
                'ProjectionExpression': '#run, #hash, #complete, #walked, #ws, #as, #field, #source, #started, '
                                        '#finished',
                'ConsistentRead': True, 'ExpressionAttributeValues': {':pk': AUDIT_PK},
                'ExpressionAttributeNames': {'#pk': 'pk', '#run': 'run_id', '#hash': 'value_hash',
                                             '#complete': ENGINEERING_RUNS_COMPLETE, '#source': 'source',
                                             '#walked': ENGINEERING_RUNS_WALKED,
                                             '#ws': WORKSPACE_FIELD,
                                             '#as': AS_DEPLOYMENT_OF, '#field': 'field', '#started': 'started_at',
                                             '#finished': 'finished_at'}}, max_items=MAX_AUDIT_ROWS + 1)
            if len(rows) > MAX_AUDIT_ROWS:
                raise RuntimeError('The retention audit holds more runs than an erasure reads the walks of')
            self._audited = {str(row['run_id']): row for row in rows if isinstance(row.get('run_id'), str)}
        known = {**self._audited, mine: own}
        completers = [row for row in known.values()
                      if _walk_complete(row) is True and isinstance(row.get('value_hash'), str)
                      and covers(row, walked)]

        def settled(writer: Mapping[str, Any]) -> bool:
            ended = writer.get('finished_at')
            return _walk_complete(writer) is True or (isinstance(ended, str) and any(
                row.get('value_hash') == writer.get('value_hash') and str(row.get('started_at') or '') >= ended
                for row in completers))

        return {one for one in writers
                if one not in known or (_walk_complete(known[one]) is not None and not settled(known[one]))}

    # ── Marks ─────────────────────────────────────────────────────────────────────────────────────────────────────

    def _mark(self, table: Any, row: Mapping[str, Any], allowed: Sequence[str],
              plan: Callable[[Mapping[str, Any]], dict[str, Any] | None], run_id: str) -> None:
        """Mark ``row`` (``plan``: its conditional update as it reads now, None when it cites no erased id any more);
        a row changed meanwhile is read again and tried again, at most ``MAX_TRIES`` times, then the job fails
        naming the engineering run (``run_id``); a row gone meanwhile is left gone."""
        current: Mapping[str, Any] = row
        for _try in range(MAX_TRIES):
            update = plan(current)
            if update is None or self._update(table, current, update, allowed):
                return
            again = self._row(table, current, allowed)
            if again is None:
                return   # gone meanwhile: nothing left to mark
            current = again
        logger.error('An engineering row kept changing while its erased evidence was being marked',
                     extra={'engineering_run_id': run_id})
        raise EngineeringRowKeptChanging(f'the engineering run {run_id} kept changing')

    def _update(self, table: Any, row: Mapping[str, Any], update: dict[str, Any], allowed: Sequence[str]) -> bool:
        """One conditional mark (no returned values); False when the row changed since it was read."""
        if not {'pk', 'sk', *update['ExpressionAttributeNames'].values()} <= set(allowed):
            # IAM refuses any other (dynamodb:Attributes): fail here, saying so, rather than as AccessDenied.
            raise RuntimeError('An engineering mark names an attribute the worker may not update')
        try:
            table.update_item(Key={'pk': row['pk'], 'sk': row['sk']}, **update)
        except ClientError as e:
            if is_conditional_check_failure(e):
                return False
            raise
        workspaces.count(self._run, ENGINEERING_MARK_COUNTER)
        return True


def _claim_update(row: Mapping[str, Any], erased: set[str], run: Mapping[str, Any]) -> dict[str, Any] | None:
    """A claim's mark: its ``feedback_id`` REMOVEd, conditional on the id read; None when it cites no erased id."""
    cited = row.get('feedback_id')
    if not isinstance(cited, str) or cited not in erased:
        return None
    return {'UpdateExpression': 'REMOVE #id SET #mark = :mark', 'ConditionExpression': '#id = :old',
            'ExpressionAttributeNames': {'#id': 'feedback_id', '#mark': MARK_FIELD},
            'ExpressionAttributeValues': {':old': cited, ':mark': erased_mark(row, 1, run)}}


def _run_update(meta: Mapping[str, Any], erased: set[str], run: Mapping[str, Any]) -> dict[str, Any] | None:
    """A run META's mark: ``feedback.ids`` without the erased ones and (8.00.00) without their reviews' sentence
    hashes (``review_hashes``, shared/review_sentences.py: a copy derived from the review, keyed by its id),
    conditional on the whole ``feedback`` read; None when it cites no erased id."""
    ids = ids_of(meta)
    if not ids or not erased.intersection(ids):
        return None
    feedback = meta['feedback']
    kept = [one for one in feedback['ids'] if one not in erased]
    new = {**feedback, 'ids': kept}
    hashes = feedback.get(REVIEW_HASHES_FIELD)
    if isinstance(hashes, Mapping):
        new[REVIEW_HASHES_FIELD] = {review: found for review, found in hashes.items() if review not in erased}
    return {'UpdateExpression': 'SET #fb = :new, #mark = :mark', 'ConditionExpression': '#fb = :old',
            'ExpressionAttributeNames': {'#fb': 'feedback', '#mark': MARK_FIELD},
            'ExpressionAttributeValues': {':old': feedback, ':new': new,
                                          ':mark': erased_mark(meta, len(feedback['ids']) - len(kept), run)}}


def ids_of(meta: Mapping[str, Any]) -> list[str] | None:
    """A run META's ``feedback.ids`` (strings only), or None when it keeps none (a run started by a person)."""
    feedback = meta.get('feedback')
    ids = feedback.get('ids') if isinstance(feedback, Mapping) else None
    if not isinstance(ids, list):
        return None
    return [one for one in ids if isinstance(one, str)]

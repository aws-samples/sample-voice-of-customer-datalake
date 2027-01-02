"""voc-retention: an erasure by email de-identifies the engineering runs the person started or acted on (7.499.00,
TENETS.md D5; the owner's decision of 2026-12-08, option C).

With the engineering agents (on by default; ``-c engineeringAgents=false`` leaves them out) an engineering run keeps,
in voc-engineering, who started it and who acted on it,
as the caller's Cognito ``sub`` (engineering/runtime/runs.py ``_actor``) or, where the board writes a person,
``human:<sub>`` (engineering/board/model.py ``PERSON_PREFIX``). Part 3's reading of option C, the run's history:

- its ``META`` (``WS#<scope>#RUN#<run>``): ``started_by`` (the start's caller; the broker's dial reads it at every push,
  connectors/dial.py), ``stop_requested_by`` (who asked for a Stop) and, a child run, ``parent.by`` (who restarted it);
- a child run's runs list row (``WS#<scope>#RUNLIST#<yyyy-mm>`` / ``RUN#<at>#<run>``): the same ``parent.by``;
- in the run's partition, ``RUNLOG#…``: ``actor`` on every status change (its start, a decision point, a resume, its
  end) and on every signal a person sent (``kind`` ``signal``), for the rows written before 8.00.00; since then a run's
  ``RUNLOG#`` and ``TASKLOG#`` rows are audit rows in its audit partition (``WS#<scope>#AUDIT#engineering#run#<run>``,
  engineering/run_history.py, 8.00.00 stream A5), which name nobody (stream R3A): who made each change is its actor
  row in the run's partition, ``ACTOR#<the log row's sort key>`` / ``actor`` (a person's sub, the board's
  ``human:<sub>``, an agent's id or the supervisor's label), which this walk reads and rewrites as any other row of the
  run (``ACTOR_PREFIX``, a stage of its own); the audit rows are never read here (no role may change one, and nothing
  on them names a person);
- (stream A5, D1) what a person typed on the run's history: its ``NOTE#`` rows' ``note`` (the last stage) and, on a
  row of before 8.00.00, its inline ``note`` or ``reason`` (``ROW_TEXT``): the erased address becomes ``[removed]``
  (shared/erasure_redact.py, the free-text rule), the words around it kept, counted in ``free_text_redacted``; a run
  whose text holds the address is reached (or, under way, counted) as one naming the person is;
- the board: ``TASK#…`` ``posted_by``, ``updated_by`` and a person's held lease ``lease_agent``; ``TASKLOG#…`` (a task's
  history) ``actor``; ``GO#person`` ``by``; ``DIRECTION#v…`` ``by``; the flow's step records ``STEP#…`` ``by`` (a
  person's decision on a step); a parent run's ``CHILD#…`` ``by`` (who restarted it); and the reactions' hand trigger
  ``REACTIONS_ASK`` ``by`` (who asked for a read, learning/reactions.py ``claim_ask``).

The owner's decision: each of those values that is one of the person's subs becomes the erased marker, ``ERASED_ACTOR``
(``erased:person``; ``human:erased:person`` where the value was the board's ``human:<sub>``), and nothing else of the
row moves: the statuses, the times, the order (the sort keys) and every other actor stay, so the run's history still
says that a person did each thing and when, never who (D5's exception over D4's history for the person's id only, as
7.451.00 did for a run's ``decision.by_sub`` and 7.498.00 for a decision line's name). Why a marker and not a REMOVE:
every reader takes these as present strings (``_actor`` never writes one empty: ``unattributed`` is "nobody named"), so
a missing actor would read as nobody, not as a person. Why this marker: it is no person's subject (it holds ``:``, which
a Cognito ``sub`` never does), so the dial reads it as no person (Human-driven) without a read, nobody's own action is
ever matched to it (a board change by a person compares its ``human:<sub>``), and on the board it keeps
``PERSON_PREFIX``, so Learn's retrospective still reads a person's take or Stop as a person's
(learning/retrospective.py).

A run still under way (META's ``status`` not ``done``, ``failed`` or ``stopped``, or none) is left as it is, every row
of it, its list row too, and counted (``engineering_runs_under_way``) when it names the person: since 7.500.00 its META,
then its walked prefixes page by page, are read, never written, and the first path that names one of the person's
subs counts it and ends its walk (one that names them nowhere the walk reads is not counted, so another person's live
run no longer keeps the erasure incomplete; its cost, a run's prefix pages, as an ended run's). The runtime still reads
its ``started_by`` (the dial, at each push) and ``stop_requested_by`` (a Stop's end names its asker), and it goes on writing the person on rows
of its own (its end, a Stop's closing of its tasks), so a rewrite now would change how a live run pushes and leave the
person on its next rows all the same. How long that lasts has no bound of its own: a run waits at a person's decision
point (a budget, a failed checkout, a flow step) until someone decides, and 30 days after its start the supervisor
holds it at the ``thirty_days`` point, which only a Stop ends. While the counter is above 0 the erasure is not complete
for that person: the job's row says ``engineering_runs_complete: false`` (runs.py ``board_ballots_fields``: this walk
is part of that phase; its own flag since 7.526.00), which asks for the runs to end and a rerun, and the job's details
show the count; stop or finish those runs (the run
monitor's Stop), then run the erasure again. An ended run whose Stop is still closing its tasks as the walk passes
keeps the person on those few rows (a rerun reaches them). Two races were left (7.500.00): a run under way read
clean on which the person then acts on a prefix the walk has passed, before the job ends, and a run the person starts
after the walk has passed its month. Since 8.00.00 (G71) each scope's walk ends with a late pass that reads both
again, read-only, and counts each that names the person under way (engineering_late.py).
(8.00.00, G70) The run's reactions reads and its conversation are walked too, so a live run naming the person only
there is counted.

Each value is changed in its own UpdateItem, conditioned on it still holding the value read (person_fields.py
``cleared``, a nested path for ``parent.by``), so a row written again meanwhile is left as it is now and a repeat
changes nothing; counted in ``engineering_actors_cleared``. A child run's list row is updated before its META, under the
META's value as read (the start writes the same map to both; one that differs is left), so a job stopped between the
two leaves the META for a rerun to find. The audit trail is board_ballots.py's
(``started`` puts the job's record before the first change). Matched by the subs alone: the runtime records no
username.

Which jobs: the deployment's and (8.00.00 per workspace) every workspace's own (engineering_lineage.py
``engineering_job``), each where ``actor_scopes`` says. Which runs: in the job's own scope, its fixed scopes
(engineering_lineage.py ``fixed_scopes``: the deployment's ``walked_scopes()``, ``default`` then the default
workspace's id once ``ENGINEERING_WORKSPACE`` or, before M3's step 7, ``MIGRATION_DEFAULT_WORKSPACE`` names it; a
workspace's own job its own id), and, for the deployment's job, each listed workspace's id as board_ballots.py walks
that workspace (but one among the deployment's scopes, walked already), each month's runs list from ``FIRST_MONTH`` to the clock's month (engineering_lineage.py's walk: a run started before the
runs list, 7.47.00 to 7.50.00, is not reached), then each listed run: its ``META`` by one Query (``sk`` = ``META``),
then, an ended run, its rows by one Query page a step for each sort-key prefix of ``ROW_PREFIXES`` (never its
records or spend rows), every read strongly consistent and projected to its keys and those fields (META's ``status``
too). (8.00.00, G70) Its reactions reads (``REACTIONS#…``: a person's hand trigger's ``asked_by``, ``human:<sub>``,
becomes ``human:erased:person``) and, last, its conversation (``MSG#…``, projected to ``message``:
engineering_messages.py, a person's sender id the marker and the erased address in a summary ``[removed]``, counted in
``free_text_redacted``).

The grants (lib/stacks/retention-engineering-actors.ts, in ``RetentionEngineeringPolicy``): Query of the runs list and
run partitions of the keys, ``status``, ``META_PATHS``' and ``ROW_FIELDS``' attributes only, ``SPECIFIC_ATTRIBUTES``;
UpdateItem of those partitions of the same but ``status``, asking for nothing back. IAM cannot pin the sort key or the value: the
update may set those attributes on any row of a run's or a runs list's partition; the code sets only a value that was
the person's sub, to the marker.

The run's objects (7.582.00, the owner's "Build it first"; engineering_objects.py): an ended run is first read, never
written (``mode`` ``detect``: its META, then its prefixes page by page, as a run under way's), until one value names
the person or (7.589.00, part B) its META cites one of the person's erased reviews (``feedback.ids``,
engineering_citations.py: the person's runs and sources read once a job, carried in ``cites``); such a run is
**reached**, and before any of its values is cleared every version of its person-bearing
objects in voc-eng-workspace is deleted (``objects``: its own prefix but its manifest, its reports, its ended
children's seeds, the children read from its ``CHILD#`` rows a page at a time; counted in
``engineering_objects_erased``; the job's record put before the first delete), then its values are cleared as above
(``clear``, from its META again). A child still under way keeps its seeds (it reads them): its parent is then left as
it is, its values naming the person, and counted under way (``engineering_runs_under_way``), so the erasure is not
complete and a rerun once the child ends reaches the parent and the seeds (a child that names the person too is counted
on its own, so the count may be one more than the runs to stop). So a job that fails between leaves a run that still
names the person, and a rerun finds it and finishes; one reached by a citation alone keeps the ids that reach it until
a job of the address completes the runs (engineering_lineage.py ``_unsettled``), so a rerun finds it too. A run read
to its end naming nobody is left, read once. In a scope that is a workspace's id the walk first notes that workspace
for the exports phase (exports.py
``note_workspace``), which comes after this one: its exports may hold copies of those objects. Without the bucket
configured the first reached run fails the job, named (``EngineeringBucketUnset``), never ending past its objects.

The cursor (person_walks.py's ``engineering`` part): ``{scope, month, from, listed, runs, stage, at}``: the scope's index
in ``actor_scopes`` of the walk's scope, the month, its runs list's next page and whether it is listed, the listed runs still to walk by
their list rows' sort keys (a page at most), the first one's stage (0: its META; ``n``: the ``n``-th prefix) and where
that prefix's Query resumes, (7.500.00) ``live``: true while a run under way is read past its META (a part
carried from 7.499.00 has none), and (7.582.00) ``mode`` (``detect``, ``objects`` or ``clear``) with, in ``objects``,
(7.589.00) ``cites``, the person's runs and sources once read (engineering_citations.py, carried to the walk's end),
``objects`` (``{children, from, prefixes, after, held}``: whether every ``CHILD#`` page is read, where their Query
resumes, the prefixes still to clear (the run's own, then a page of its children's seeds; only those, each checked, a
child's seeds again against its ``CHILD#`` row before they go), S3's markers (``{key, version}``) the first one resumes
at past a page of kept versions only (None: its start), and whether a child under way kept its seeds). A part
carried without ``mode`` (from before
7.582.00) at stage 0 is read as ``detect``, past it as ``clear``: its META was cleared already, so that one run's
objects are not reached (once, across the deploy). (8.00.00, G71) ``since``, ``recheck``, ``recheck_over`` and
``late``: the scope's late pass (engineering_late.py). One of the wrong shape fails the job (ValueError).
"""
from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from datetime import datetime
from typing import Any, Final, TypedDict

from engineering.rows import ACTOR_PREFIX, NOTE_PREFIX
from jobs.retention import (
    engineering_citations,
    engineering_late,
    engineering_lineage,
    engineering_messages,
    engineering_objects,
    exports,
    person_fields,
    runs,
    workspaces,
)
from jobs.retention.engineering_lineage import (
    FIRST_MONTH,
    STORE_ENGINEERING,
    checked_month,
    next_month,
    run_partition,
    runlist_partition,
)
from shared.agents_store import META_SK
from shared.dynamo_values import value_at
from shared.engineering_people import ENDED, PERSON_PREFIX
from shared.erasure_redact import LiteralRedactor
from shared.ingest_tables import table_view
from shared.project_walk import checked_key, merged, query_page, sort_key
from shared.retention import (
    ENGINEERING_ACTORS_COUNTER,
    ENGINEERING_OBJECTS_COUNTER,
    ENGINEERING_RUNS_HELD_COUNTER,
    ENGINEERING_RUNS_UNDER_WAY_COUNTER,
    FREE_TEXT_COUNTER,
)
from shared.scoped_query import SK_BEGINS, SK_EQUALS
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

__all__ = ['actors_start', 'actors_step']

#: What an erased person's id becomes, and on the board ``human:`` before it (shared/engineering_people.py
#: ``PERSON_PREFIX``); only an ended run (its ``ENDED``) is rewritten.
ERASED_ACTOR: Final = 'erased:person'
#: A child run's ``parent`` map (runtime/runs.py ``start``: ``{run_id, mode, by, at, …}``, on its META and its runs list
#: row), whose ``by`` is who restarted it.
PARENT: Final = 'parent'
_PARENT_BY: Final = (PARENT, 'by')
#: META's paths that name a person, and the other rows' fields (the module docstring).
META_PATHS: Final = (('started_by',), ('stop_requested_by',), _PARENT_BY)
ROW_FIELDS: Final = ('actor', 'posted_by', 'updated_by', 'lease_agent', 'by', 'asked_by')
_ROW_PATHS: Final = tuple((field,) for field in ROW_FIELDS)
#: (8.00.00, stream A5; D1) The free text a person typed on a run's rows, under the free-text rule (the erased address
#: becomes ``[removed]``, shared/erasure_redact.py): a note row's ``note`` (``NOTE#``, engineering/run_history.py: a
#: signal's note, a caps raise's reason, a block's reason), and on a row of before 8.00.00 its inline ``note`` (a
#: ``RUNLOG#`` signal's or caps raise's) or ``reason`` (a ``TASKLOG#`` block's; a go's, ``GO#``). A platform's reason
#: holds no address, so it never matches.
ROW_TEXT: Final = ('note', 'reason')
#: The sort-key prefixes of a run's rows that hold a person's id, in the order walked: the status history and signals,
#: the board's tasks and their history (``TASK`` holds both), the step records, a person's go, the directions, a
#: parent's child rows, the reactions' hand trigger (learning/reactions.py ``ASK_SK``), (8.00.00, G70) the reactions
#: reads (``REACTIONS#<read_at>``, their ``asked_by``: ``human:<sub>`` for a person's hand trigger) and the run's
#: conversation (``MSG#``, engineering_messages.py: last, so a part carried from before keeps its stage).
ROW_PREFIXES: Final = ('RUNLOG#', 'TASK', 'STEP#', 'GO#', 'DIRECTION#v', 'CHILD#', 'REACTIONS_ASK', 'REACTIONS#',
                       engineering_messages.PREFIX)
#: Every stage past a run's META, in the order walked, each a sort-key prefix of the run's partition: ``ROW_PREFIXES``,
#: then (8.00.00, stream R3A) the actor rows (engineering/rows.py ``ACTOR_PREFIX``, written by
#: engineering/run_history.py): who made each change of the history written since 8.00.00 in the run's audit partition,
#: whose rows name nobody, read and rewritten as the run's other rows (``actor``, one of ``ROW_FIELDS``) after
#: ``ROW_PREFIXES``, so a part carried from before keeps its stage; then (Stream A5) the note rows
#: (engineering/rows.py ``NOTE_PREFIX``), last.
_STAGES: Final = (*ROW_PREFIXES, ACTOR_PREFIX, NOTE_PREFIX)
#: The rows one step reads of a runs list or of one prefix of a run.
PAGE: Final = 100
#: A runs list row's sort key (``RUN#<started_at>#<run>``, runtime/runs.py ``runlist_key``): the cursor carries the
#: listed runs by it, so a child run's list row is updated with its META.
_LISTED: Final = re.compile(r'\ARUN#[^#\x00-\x1f]{1,64}#([0-9A-HJKMNP-TV-Z]{26})\Z')
_PART: Final = frozenset({'scope', 'month', 'from', 'listed', 'runs', 'stage', 'at'})
#: (7.500.00) The part's mark of a run under way being read past its META (True only; a 7.499.00 part has none).
LIVE: Final = 'live'
#: (7.589.00) The person's runs and sources (engineering_citations.py ``person_state``), once read: carried.
CITES: Final = 'cites'
#: (7.582.00) What the walk does with the first listed run (the module docstring); its objects' state in ``objects``.
_MODE: Final = 'mode'
DETECT: Final = 'detect'
REACHED_OBJECTS: Final = 'objects'
CLEAR: Final = 'clear'
_MODES: Final = frozenset({DETECT, REACHED_OBJECTS, CLEAR})
#: A parent's row per child run (engineering/runtime/restart.py ``CHILD#<child>``).
_CHILD: Final = re.compile(r'\ACHILD#([0-9A-HJKMNP-TV-Z]{26})\Z')
#: (7.582.00's landing review) The objects state's mark that its children were read a second time, just before the clear.
_RELISTED: Final = 'relisted'


class ActorTools(TypedDict, total=False):
    """``actors_step``'s optional keywords, which a caller passing them through (person_walks.py ``scope_step``)
    unpacks: ``clock``, the wall clock the last month is read from; ``objects``, a reached run's object erasure;
    ``text``, the erased address's free-text rule."""

    clock: Callable[[], datetime]
    objects: engineering_objects.EngineeringObjects | None
    text: LiteralRedactor | None


class EngineeringBucketUnset(RuntimeError):
    """A run the erasure reaches has objects in voc-eng-workspace, and this function was given no bucket
    (``ENGINEERING_WORKSPACE_BUCKET``): the job fails before it clears the run, never ending past its objects."""

    #: The failed job's next step (the handler shows a class's fixed text).
    what_to_do = ('this deployment\'s erasure was not given the engineering agents\' bucket: an administrator deploys '
                  'again with -c engineeringAgents=true, then runs the erasure again')


_BAD_PART: Final = 'a carried engineering actors walk is not one'


def _read(paths: tuple[tuple[str, ...], ...]) -> dict[str, Any]:
    """A Query's projection of the keys and ``paths`` (a nested one by its own names)."""
    names = {'#pk': 'pk', '#sk': 'sk'}
    projected = ['#pk', '#sk']
    for n, path in enumerate(paths):
        parts = [f'#f{n}_{depth}' for depth in range(len(path))]
        names.update(zip(parts, path, strict=True))
        projected.append('.'.join(parts))
    return {'ProjectionExpression': ', '.join(projected), 'ExpressionAttributeNames': names}


#: (7.589.00) META's ``feedback`` too (its cited review ids, read whole as the lineage pass reads it: IAM's
#: ``dynamodb:Attributes`` names the top-level attribute): a run that cites the person's erased reviews is reached.
_FEEDBACK: Final = ('feedback',)
_META_READ: Final = _read((('status',), *META_PATHS, _FEEDBACK))
_ROW_READ: Final = _read((*_ROW_PATHS, *((field,) for field in ROW_TEXT)))
_LIST_READ: Final = _read(())


def actor_scopes(run: Mapping[str, Any], scope: WorkspaceScope | None) -> tuple[str, ...]:
    """(8.00.00 per workspace) The engineering scopes the run walks the runs of, in the person walk's ``scope``
    (board_ballots.py walks the deployment's scope, then every listed workspace's; a workspace's own job its own): in
    the job's own scope (runs.py ``walk_scope``) the job's fixed scopes (engineering_lineage.py ``fixed_scopes``: the
    deployment's ``walked_scopes()``, or a workspace's job its own id); for the deployment's job in a listed
    workspace's scope, that workspace's id unless the deployment's scopes hold it already (default's, after the
    cut-over); else none. So each job walks each scope's runs once (D8: a workspace's own job never another's)."""
    own = runs.walk_scope(run)
    here = None if scope is None else scope.ws
    if here == (None if own is None else own.ws):
        return engineering_lineage.fixed_scopes(run) if engineering_lineage.engineering_job(run) else ()
    if own is None and here is not None and here not in engineering_lineage.walked_scopes():
        return (here,)
    return ()


def walks_here(run: Mapping[str, Any], scope: WorkspaceScope | None) -> bool:
    """(7.593.00; 8.00.00 per workspace) Whether the run walks any engineering runs in ``scope`` (``actor_scopes``)."""
    return bool(actor_scopes(run, scope))


def actors_start(run: Mapping[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None,
                 clock: Callable[[], datetime] = workspaces.utc_now) -> dict[str, Any] | None:
    """The walk's first part in ``scope``: where the run walks engineering runs there (``walks_here``), with
    voc-engineering; else None. ``clock``: when the walk begins there (engineering_late.py ``since``)."""
    if not walks_here(run, scope) or tables.get(STORE_ENGINEERING) is None:
        return None
    return _scope_start(0, engineering_late.stamp(clock))


def _scope_start(index: int, since: str) -> dict[str, Any]:
    return {'scope': index, 'month': FIRST_MONTH, 'from': None, 'listed': False, 'runs': [], 'stage': 0, 'at': None,
            _MODE: DETECT, engineering_late.SINCE: since}


def actors_step(run: dict[str, Any], tables: Mapping[str, Any], scope: WorkspaceScope | None, carried: object,
                people: Collection[str], started: Callable[[], None],
                clock: Callable[[], datetime] = workspaces.utc_now,
                objects: engineering_objects.EngineeringObjects | None = None,
                text: LiteralRedactor | None = None) -> dict[str, Any] | None:
    """One step from ``carried``: of the first listed run (its META, a page of one of its prefixes, of its children or
    of its objects), of the month's runs list, or none (the next month or scope); the part for the next step, None
    once every scope is walked. ``objects`` deletes a reached run's objects (None: the bucket is not configured, and a
    reached run fails the job); ``text`` (8.00.00, G70) the erased address's free-text rule, for the run's
    conversation (None: no address, so a message names the person by its sender alone). A part of the wrong shape, or one carried in a scope the run does not walk them in
    (``walks_here``: another workspace's, or a scope other than the job's own), fails the job (ValueError)."""
    if not walks_here(run, scope):
        raise ValueError(_BAD_PART)   # (no other scope's part names the engineering runs)
    scopes = actor_scopes(run, scope)
    part = _checked(carried, scopes)
    run[runs.ENGINEERING_RUNS_WALKED] = True   # (what the settle rule asks of a workspace job's row: runs.py)
    # The run partitions name their walked scope themselves (``WS#<scope>#RUN#…``): the table as the deployment's,
    # whichever job walks them.
    view = table_view(None, tables[STORE_ENGINEERING])
    walked = scopes[part['scope']]
    if part['runs']:
        if part[_MODE] == REACHED_OBJECTS:
            return _objects_step(run, view, tables, walked, part, objects, started, people)
        return _run_step(run, view, tables, walked, part, people, started, text or LiteralRedactor(''))
    if not part['listed']:
        # (8.00.00, G71) In the late pass only the runs started since the walk began (engineering_late.py).
        condition, values = engineering_late.listing_condition(part)
        rows, following = query_page(view, runlist_partition(walked, part['month']), part['from'], Limit=PAGE,
                                     **merged(sort_key(condition, values), _LIST_READ))
        listed = [str(row.get('sk') or '') for row in rows]
        return {**part, 'runs': [sk for sk in listed if _LISTED.fullmatch(sk)], 'from': following,
                'listed': following is None}
    if part['month'] < max(FIRST_MONTH, clock().strftime('%Y-%m')):
        return {**part, 'month': next_month(part['month']), 'from': None, 'listed': False}
    late, over = engineering_late.start(part)
    if late is not None:
        if over:
            workspaces.count(run, ENGINEERING_RUNS_UNDER_WAY_COUNTER)   # (more read clean than the late pass rereads)
        return late
    if part['scope'] + 1 >= len(scopes):
        return None
    # (7.589.00) the person's state, once read, goes on with the walk: read once a job.
    return {**_scope_start(part['scope'] + 1, engineering_late.stamp(clock)),
            **({CITES: part[CITES]} if CITES in part else {})}


def _next_run(part: dict[str, Any]) -> dict[str, Any]:
    """The part for the listed run after the first (read from its META, in ``detect``)."""
    return {**{name: value for name, value in part.items() if name not in (LIVE, REACHED_OBJECTS)},
            'runs': part['runs'][1:], 'stage': 0, 'at': None, _MODE: DETECT}


def _reached(part: dict[str, Any], walked: str, run_id: str) -> dict[str, Any]:
    """The part that deletes the first listed run's objects (its children read first)."""
    return {**{name: value for name, value in part.items() if name != LIVE}, 'stage': 0, 'at': None, _MODE: REACHED_OBJECTS,
            REACHED_OBJECTS: {'children': False, 'from': None, 'prefixes': engineering_objects.run_prefixes(walked, run_id),
                      'after': None, 'held': False}}


def _run_step(run: dict[str, Any], view: Any, tables: Mapping[str, Any], walked: str, part: dict[str, Any],
              people: Collection[str], started: Callable[[], None], text: LiteralRedactor) -> dict[str, Any]:
    """One Query of the first listed run: its META at stage 0, else a page of its ``stage``-th prefix. A run under
    way is read on until it names the person, counted then; an ended run is read the same way (``detect``) until it
    does, then its objects go (``_reached``), then its values are cleared from its META again (``clear``: an ended
    child run's list row with its META); the part for the next step (the next run once it is done)."""
    listed = part['runs'][0]
    run_id = listed.rsplit('#', 1)[-1]
    partition = run_partition(walked, run_id)
    stage, mode = part['stage'], part[_MODE]
    if stage == 0:
        return _meta_step(run, view, tables, walked, part, people, started)
    prefix = _STAGES[stage - 1]
    conversation = prefix == engineering_messages.PREFIX
    reading = bool(part.get(LIVE)) or mode == DETECT
    rows, following = query_page(
        view, partition, part['at'], ConsistentRead=True, Limit=PAGE,
        **merged(sort_key(SK_BEGINS, {':sk': prefix}), engineering_messages.READ if conversation else _ROW_READ))
    if reading:
        if _page_names(rows, conversation, people, text):
            if not part.get(LIVE):
                return _reached(part, walked, run_id)
            _count_under_way(run, part)
            return _next_run(part)
    else:
        for row in rows:
            if conversation:
                _clear_message(run, view, row, people, text, started)
            else:
                _clear(run, view, row, _ROW_PATHS, people, started)
                redact_text(run, view, row, ROW_TEXT, text, started)
    if following is not None:
        return {**part, 'at': following}
    # Past the last prefix: a run read to its end naming nobody is done (nothing to clear), as is one cleared; one under
    # way read clean is noted for the scope's late pass (8.00.00, G71: engineering_late.py).
    if stage < len(_STAGES):
        return {**part, 'stage': stage + 1, 'at': None}
    return _next_run(engineering_late.noted_clean(part) if part.get(LIVE) else part)


def _count_under_way(run: dict[str, Any], part: Mapping[str, Any]) -> None:
    """The first listed run, under way and naming the person, counted in ``engineering_runs_under_way``; one started
    since the walk began in the scope only by the late pass (it reads it again), so it counts once."""
    if part.get(engineering_late.LATE) or not engineering_late.after_since(part):
        workspaces.count(run, ENGINEERING_RUNS_UNDER_WAY_COUNTER)


def _live_meta_step(run: dict[str, Any], tables: Mapping[str, Any], walked: str, part: dict[str, Any],
                    people: Collection[str], meta: Mapping[str, Any]) -> dict[str, Any]:
    """(7.500.00) A run under way's META, read, never written: counted once it names the person, its META first; its
    rows read on otherwise. (7.589.00) One citing the person is counted too: its ids stay until a job of the address
    completes the runs (engineering_lineage.py ``_unsettled``), so a later one finds it by them; with no person to
    match, nothing in its rows names anyone this walk looks for."""
    if _names(meta, META_PATHS, people):
        _count_under_way(run, part)
        return _next_run(part)
    citing, part = _cited(run, tables, walked, part, meta)
    if citing:
        _count_under_way(run, part)
        return _next_run(part)
    return {**part, 'stage': 1, 'at': None, LIVE: True, _MODE: DETECT} if people else _next_run(part)


def _meta_step(run: dict[str, Any], view: Any, tables: Mapping[str, Any], walked: str, part: dict[str, Any],
               people: Collection[str], started: Callable[[], None]) -> dict[str, Any]:
    """The first listed run's META (``_run_step``'s stage 0): a run under way read on, an ended one read (``detect``:
    reached when it names the person or, 7.589.00, cites one of their erased reviews) or cleared (``clear``)."""
    listed = part['runs'][0]
    run_id = listed.rsplit('#', 1)[-1]
    rows, _ = query_page(view, run_partition(walked, run_id), None, ConsistentRead=True, Limit=1,
                         **merged(sort_key(SK_EQUALS, {':sk': META_SK}), _META_READ))
    if not rows:
        return _next_run(part)   # (listed, but no META: nothing of it to reach)
    meta = rows[0]
    if meta.get('status') not in ENDED or part.get(engineering_late.LATE):
        # (8.00.00, G71) The late pass reads every run as one under way: read, counted, never written.
        return _live_meta_step(run, tables, walked, part, people, meta)
    if part[_MODE] == DETECT:
        if _names(meta, META_PATHS, people):
            return _reached(part, walked, run_id)
        citing, part = _cited(run, tables, walked, part, meta)
        if citing:
            return _reached(part, walked, run_id)
        return {**part, 'stage': 1, 'at': None} if people else _next_run(part)
    # A child run's list row keeps the same ``parent`` (its start writes both): the same restarter there. It is
    # cleared first, under the META's value as read: a job stopped between the two leaves the META naming the
    # person, so a rerun reads it again and finishes (the list row's update then misses on its marker). Cleared
    # the other way, a rerun would read the META's marker and never match the list row again.
    list_row = {'pk': runlist_partition(walked, part['month']), 'sk': listed,
                PARENT: {'by': value_at(meta, _PARENT_BY)}}
    _clear(run, view, list_row, (_PARENT_BY,), people, started)
    _clear(run, view, meta, META_PATHS, people, started)
    return {**part, 'stage': 1, 'at': None}


def _cited(run: dict[str, Any], tables: Mapping[str, Any], walked: str, part: dict[str, Any],
           meta: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    """Whether a run of scope ``walked`` cites one of the person's erased reviews in its META (engineering_citations.py,
    that scope's tombstones), and the part with the person's state, read once a job (at the first META that cites
    anything) and carried from then on."""
    ids = engineering_lineage.ids_of(meta)
    if not ids:
        return False, part
    state = part.get(CITES) or engineering_citations.person_state(tables['aggregates'], run)
    return engineering_citations.cites(tables['aggregates'], state, ids, walked), {**part, CITES: state}


def _objects_step(run: dict[str, Any], view: Any, tables: Mapping[str, Any], walked: str, part: dict[str, Any],
                  objects: engineering_objects.EngineeringObjects | None, started: Callable[[], None],
                  people: Collection[str]) -> dict[str, Any]:
    """One step of a reached run's objects: a page of its first prefix (the job's record put before the first delete;
    a child's seeds only once that child has ended), or, its prefixes done, a page of its ``CHILD#`` rows (their seeds
    the next prefixes, a page at a time); then ``clear`` from its META, or, when a child under way kept its seeds, the
    next run, the parent left naming the person and counted under way, so a rerun once the child ends reaches it."""
    if objects is None:
        raise EngineeringBucketUnset('a reached engineering run has objects and no bucket is configured')
    state = dict(part[REACHED_OBJECTS])
    run_id = part['runs'][0].rsplit('#', 1)[-1]
    if is_workspace_id(walked):
        # Its exports may hold copies of these objects: noted (closed at once, swept in the exports phase) first.
        exports.note_workspace(run, scope_from_message({WORKSPACE_FIELD: walked}), tables['aggregates'])
    if state['prefixes']:
        return _prefix_step(run, view, walked, run_id, part, state, objects, started)
    if not state['children']:
        rows, following = query_page(view, run_partition(walked, run_id), state['from'], ConsistentRead=True,
                                     Limit=PAGE, **merged(sort_key(SK_BEGINS, {':sk': 'CHILD#'}), _LIST_READ))
        children = [found.group(1) for row in rows if (found := _CHILD.fullmatch(str(row.get('sk') or '')))]
        return {**part, REACHED_OBJECTS: {**state, 'prefixes': [engineering_objects.seed_prefix(walked, child)
                                                        for child in children],
                                  'children': following is None, 'from': following}}
    if not state.get(_RELISTED):
        # (7.582.00's landing review) A restart that landed since the children were read made a child whose seeds hold
        # this run's steering: they are read again just before the clear, and a new one's seeds go first (one already
        # walked lists nothing more).
        return {**part, REACHED_OBJECTS: {**state, 'children': False, 'from': None, _RELISTED: True}}
    if state['held']:
        # (one reached by a citation alone keeps the ids that reach it: the erasure is not complete, so no lineage
        # pass takes them, engineering_lineage.py ``_unsettled``)
        workspaces.count(run, ENGINEERING_RUNS_HELD_COUNTER)
        return _next_run(part)
    if not people:
        return _next_run(part)   # (reached by a citation alone: no value of it names anyone to clear)
    return {**{name: value for name, value in part.items() if name != REACHED_OBJECTS}, 'stage': 0, 'at': None,
            _MODE: CLEAR}


def _prefix_step(run: dict[str, Any], view: Any, walked: str, run_id: str, part: dict[str, Any],
                 state: dict[str, Any], objects: engineering_objects.EngineeringObjects,
                 started: Callable[[], None]) -> dict[str, Any]:
    """A page of a reached run's first prefix (``_objects_step``): a child's seeds only once that child has ended, the
    child named on the job's row while it has not; the job's record put before the first delete."""
    prefix, *rest = state['prefixes']
    if prefix.endswith('/_seed/'):
        child = prefix.split('/')[3]
        if not _is_child(view, walked, run_id, child):
            raise ValueError(_BAD_PART)   # (a carried seed of a run this one never restarted)
        if not _ended(view, walked, child):
            runs.note_holding_run(run, child)   # (named on the job's row: the run an admin waits for)
            return {**part, REACHED_OBJECTS: {**state, 'prefixes': rest, 'after': None, 'held': True}}   # (it reads them)
    started()   # (the job's record before its first change, as every change of this phase)
    deleted, after, more = objects.step(prefix, state['after'])
    if deleted:
        workspaces.count(run, ENGINEERING_OBJECTS_COUNTER, deleted)
    if more:
        return {**part, REACHED_OBJECTS: {**state, 'after': after}}
    return {**part, REACHED_OBJECTS: {**state, 'prefixes': rest, 'after': None}}


def _is_child(view: Any, walked: str, run_id: str, child: str) -> bool:
    """Whether the run ``run_id`` of scope ``walked`` has the ``CHILD#<child>`` row a restart writes (round 2: a carried
    seed prefix is deleted only for a child the reached run itself names)."""
    rows, _ = query_page(view, run_partition(walked, run_id), None, ConsistentRead=True, Limit=1,
                         **merged(sort_key(SK_EQUALS, {':sk': f'CHILD#{child}'}), _LIST_READ))
    return bool(rows)


def _ended(view: Any, walked: str, run_id: str) -> bool:
    """Whether the run ``run_id`` of scope ``walked`` has ended (its META's ``status``; a run without one has not)."""
    rows, _ = query_page(view, run_partition(walked, run_id), None, ConsistentRead=True, Limit=1,
                         **merged(sort_key(SK_EQUALS, {':sk': META_SK}), _META_READ))
    return bool(rows) and rows[0].get('status') in ENDED


def _erased_value(value: object, people: Collection[str]) -> str | None:
    """What ``value`` becomes when it names the person: one of their subs, the marker; the board's ``human:<sub>``,
    ``human:`` and the marker; None for any other value (another person's, an agent's, the runtime's)."""
    if not isinstance(value, str) or not value:
        return None
    if value in people:
        return ERASED_ACTOR
    if value.startswith(PERSON_PREFIX) and value.removeprefix(PERSON_PREFIX) in people:
        return f'{PERSON_PREFIX}{ERASED_ACTOR}'
    return None


def _names(row: Mapping[str, Any], paths: tuple[tuple[str, ...], ...], people: Collection[str]) -> bool:
    """Whether any of ``paths`` of ``row`` names the person (``_erased_value``'s match)."""
    return any(_erased_value(value_at(row, path), people) is not None for path in paths)


def _clear(run: dict[str, Any], view: Any, row: Mapping[str, Any], paths: tuple[tuple[str, ...], ...],
           people: Collection[str], started: Callable[[], None]) -> None:
    """Each of ``paths`` of ``row`` that names the person set to the marker while it still holds the value read
    (``started`` called first; each counted; a row whose value differs, or that is gone, is left)."""
    key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
    for path in paths:
        value = value_at(row, path)
        marker = _erased_value(value, people)
        if marker is None:
            continue
        started()
        if person_fields.cleared(view, key, path, str(value), marker):
            workspaces.count(run, ENGINEERING_ACTORS_COUNTER)


def _page_names(rows: Sequence[Mapping[str, Any]], conversation: bool, people: Collection[str],
                text: LiteralRedactor) -> bool:
    """Whether any row of a prefix's page names the person: a conversation row by its message
    (engineering_messages.py ``names``), any other by its people fields."""
    if conversation:
        return any(engineering_messages.names(row, people, text) for row in rows)
    return any(_names(row, _ROW_PATHS, people) or any(text.holds(row.get(field)) for field in ROW_TEXT)
               for row in rows)


def rewrite_fields(run: dict[str, Any], view: Any, row: Mapping[str, Any], fields: Iterable[str],
                   started: Callable[[], None], rewrite: Callable[[str], str | None], counter: str) -> None:
    """Each of ``fields`` of ``row`` holding a string ``rewrite`` changes (it answers the new value, or None to leave
    it) set to it while it still holds the value read (``started`` called first: the job's record before its first
    change; each counted in ``counter``)."""
    key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
    for field in fields:
        value = row.get(field)
        if not isinstance(value, str) or (new := rewrite(value)) is None:
            continue
        started()
        if person_fields.cleared(view, key, (field,), value, new):
            workspaces.count(run, counter)


def redact_text(run: dict[str, Any], view: Any, row: Mapping[str, Any], fields: Iterable[str], text: LiteralRedactor,
                started: Callable[[], None]) -> None:
    """(8.00.00, stream A5) Each of ``fields`` of ``row`` that holds the erased address rewritten without it
    (``rewrite_fields``; each counted in ``free_text_redacted``): a run's ``ROW_TEXT`` here, a knowledge row's typed
    texts in engineering_knowledge.py."""
    rewrite_fields(run, view, row, fields, started,
                   lambda value: text.text(value)[0] if text.holds(value) else None, FREE_TEXT_COUNTER)


def _clear_message(run: dict[str, Any], view: Any, row: Mapping[str, Any], people: Collection[str],
                   text: LiteralRedactor, started: Callable[[], None]) -> None:
    """(8.00.00, G70) A conversation row that names the person written back without them (engineering_messages.py
    ``rewrite``) while it still holds the body read (``started`` called first): its sender counted as an actor cleared,
    its summary as free text redacted; a row whose body differs, or that is gone, is left."""
    change = engineering_messages.rewrite(row, people, text, ERASED_ACTOR)
    if change is None:
        return
    started()
    key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
    message = engineering_messages.MESSAGE
    if person_fields.cleared(view, key, (message,), str(row[message]), change.body):
        if change.sender:
            workspaces.count(run, ENGINEERING_ACTORS_COUNTER)
        if change.summary:
            workspaces.count(run, FREE_TEXT_COUNTER)


def _checked(carried: object, scopes: Sequence[str]) -> dict[str, Any]:
    """A carried part, checked (the module docstring's cursor; ``scope`` an index into ``scopes``, the run's in the
    walk's scope: ``actor_scopes``); ValueError otherwise."""
    if not isinstance(carried, Mapping) or frozenset(carried) - {LIVE, _MODE, REACHED_OBJECTS, CITES,
                                                                  *engineering_late.KEYS} != _PART:
        raise ValueError(_BAD_PART)
    late = engineering_late.checked(carried, _LISTED, _BAD_PART)   # (8.00.00, G71)
    mode = carried.get(_MODE, DETECT if carried['stage'] == 0 else CLEAR)   # (a part from before 7.582.00)
    if mode not in _MODES or (mode == REACHED_OBJECTS) != (REACHED_OBJECTS in carried) or (
            mode == REACHED_OBJECTS and (LIVE in carried or not carried['runs'] or engineering_late.LATE in late)):
        raise ValueError(_BAD_PART)   # (the late pass reaches no run's objects: it only reads)
    index, stage, runs = carried['scope'], carried['stage'], carried['runs']
    if LIVE in carried and (carried[LIVE] is not True or stage == 0 or not runs):
        raise ValueError(_BAD_PART)   # (only a run under way read past its META carries it)
    if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(scopes):
        raise ValueError(_BAD_PART)
    if isinstance(stage, bool) or not isinstance(stage, int) or not 0 <= stage <= len(_STAGES):
        raise ValueError(_BAD_PART)
    if not isinstance(runs, list) or len(runs) > PAGE or not all(
            isinstance(listed, str) and _LISTED.fullmatch(listed) for listed in runs):
        raise ValueError(_BAD_PART)
    if not isinstance(carried['listed'], bool):
        raise ValueError(_BAD_PART)
    return {'scope': index, 'month': checked_month(carried['month'], _BAD_PART), 'from': checked_key(carried['from']),
            'listed': carried['listed'], 'runs': list(runs), 'stage': stage, 'at': checked_key(carried['at']),
            **({LIVE: True} if LIVE in carried else {}), _MODE: mode, **late,
            **({CITES: engineering_citations.checked_state(carried[CITES])} if CITES in carried else {}),
            **({REACHED_OBJECTS: _checked_objects(carried[REACHED_OBJECTS], scopes[index],
                                                  str(runs[0]).rsplit('#', 1)[-1])} if mode == REACHED_OBJECTS
               else {})}


def _checked_objects(carried: object, walked: str, run_id: str) -> dict[str, Any]:
    """A carried objects state (``{children, from, prefixes, after, held}``, the module docstring), checked: each prefix
    the reached run's own (``run_prefixes``) or a seed prefix of a run of the same scope (``seed_prefix`` of a run id),
    which ``_objects_step`` deletes only once that run's ``CHILD#`` row under the reached run is read (security's round
    1, commit's round 2): a carried state points the deletes at nothing but this run's own and its children's seeds."""
    names = frozenset({'children', 'from', 'prefixes', 'after', 'held'})
    if not isinstance(carried, Mapping) or frozenset(carried) - {_RELISTED} != names \
            or not isinstance(carried['children'], bool) or not isinstance(carried['held'], bool) \
            or carried.get(_RELISTED, True) is not True:
        raise ValueError(_BAD_PART)   # (``relisted``: true or absent; a state from before it reads its children again)
    state = engineering_objects.checked_objects({'prefixes': carried['prefixes'], 'after': carried['after']},
                                                _BAD_PART, scope=walked, run_id=run_id)
    return {'children': carried['children'], 'from': checked_key(carried['from']), **state, 'held': carried['held'],
            **({_RELISTED: True} if _RELISTED in carried else {})}

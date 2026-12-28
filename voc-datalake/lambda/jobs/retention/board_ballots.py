"""voc-retention: an erasure by email reaches the prioritization board's ballots (7.170.00; TENETS.md D5;
docs/prioritization.md "Storage", docs/multi-workspace.md 3h-S3c).

What a board holds about a signed-in person (voc-aggregates, the deployment's ``PRIORITIZATION`` and each workspace's
``WS#{ws}#PRIORITIZATION``, and since 8.00.00 (G164) its ballots' own partition, ``PRIORITIZATION_BALLOTS`` /
``WS#{ws}#PRIORITIZATION_BALLOTS``, shared/prioritization_keys.py; a board's walk reads the board's partition, then the
ballots' own, board_partitions.py, so a ballot not moved yet and its copy both go): their ballot on each row they scored,
``BALLOT#{row_id}#user:{sub}`` (its ``reviewer`` ``user:{sub}``, the axis numbers, ``notes``, free text, and
``updated_at``; an MCP token's ballot is keyed by its minter's sub); a row's ``lineage_ack.acknowledged_by`` (a sub,
never published) with its ``acknowledged_at``; and the scoring setup's ``CONFIG.updated_by`` (the editor's name or
username, api/projects_handler.py ``_setup_editor_label``) with its ``updated_at`` and, since 7.171.00, ``updated_by_sub``. The Cognito ``sub`` is the one
identity a ballot holds.

An erasure DELETES each ballot of the person (the owner's choice, 2026-11-29: an erasure removes the data, it does not
keep a de-identified copy): one DeleteItem per ballot, conditioned only on the ballot still existing, so the count is
exact (a ballot saved since its read is the person's all the same and goes with it; one gone meanwhile is left gone,
uncounted). The board's read (api/projects_handler.py) computes a row's scores from its ballots at every read, so it
then counts without it: a row's ``reviewer_count``, its means and its composite move, and a row left with no vote reads
as the read defines (its legacy pre-ballot value counts again, if it has one; else it reads as never scored). Nothing
stored holds a total to recompute. A delete refused for any reason but its condition is raised. A row's
``first_ballot_at`` and ``ballot_writes`` are never touched. A row's ``lineage_ack.acknowledged_by`` that names the sub
is REMOVEd (the mark stays: it is about the set; a missing ``acknowledged_by`` marks an erased acknowledger), and the
scoring setup's ``CONFIG.updated_by`` becomes "Team member" (shared/document_comments.py ``TEAM_MEMBER_NAME``) when its
editor was the person; in the same conditioned update, their ``acknowledged_at`` and ``updated_at`` are cut to the day.
The editor is matched by the sub the setup keeps beside its label (``updated_by_sub``, shared/prioritization_axes.py
``EDITOR_SUB_FIELD``, the ballots' subject), REMOVEd with it: a colleague of the very same name is never taken for them.
A setup saved before that sub was kept holds a label only (compared stripped and cut as the setup stores it,
``value.strip()[:128].rstrip()``). Since 8.00.00 (G102) a label that is the person's username, unique in the user pool,
is theirs and becomes "Team member" the same way (``updated_at`` cut to the day), in one update conditioned on the label
as read and no sub kept since. A label that is only their directory ``name``, which a colleague may share, is left and
listed on the job's review list by its route (``prioritization/config``, a workspace's under ``ws/{ws}/``), as a whole
file is, for an admin to clear if it is this person. A value that is not a string is left alone.

The audit trail: ONE record pair per JOB, ``AUDIT#tombstone#prioritization`` / ``ballots#{job}`` (a workspace's own job:
``{ws}#ballots#{job}``, with its ``workspace_id``), put only if new before the job's first change, and its outcome
``ballots#{job}#done`` at the phase's end, both naming nothing but the job and its legal basis: no board, row, person or
key, so the trail does not say which boards the person voted on. The job row keeps the totals (``board_ballots_erased``;
a lower bound if a listing re-walk reaches a board twice, which finds nothing more). What still links, outside the
trail: the job's total (whoever holds the address learns how many ballots the person had), a comparison of the boards
before and after (point-in-time recovery, an export: which rows' ``reviewer_count`` dropped), and on a board the marks
of an erased person's labels (a lineage acknowledgement without its acknowledger, a setup reading "Team member", each
with a day-only time). A job that finds no ballot or mark of the person writes neither (one whose only ballot goes
between its read and its delete writes both, having erased nothing); a rerun finds nothing and writes nothing; a
hand-over keeps the first. The table's point-in-time recovery keeps the original rows for up to 35 days, as for every
erasure.

The same walk takes the person off the rows that only record who saved or started them (VBF-2, person_fields.py:
Radar's settings ``updated_by`` and latest scan's ``requested_by``): once per scope, as that scope's board ends,
matched by the saved subs and the account's username (the cursor's ``usernames``, never saved), counted in
``radar_people_fields_cleared``; then (7.451.00, VBF-2 part b1) the scope's agents and workflows, a page a step (the
scope's part carrying ``fields``: person_fields.py ``agents_step``), counted in ``agent_people_fields_cleared``, an
agent the person owns turned off and ownerless (7.462.00, part b2), counted in ``agents_turned_off``; then (7.498.00)
the decision lines of their runs' journals (in the same walk), the scope's personas they copied (``personas``,
``persona_copiers_cleared``) and, in the deployment's scope, the plans they approved (``plans``); and (7.499.00) the
ended engineering runs they started or acted on (``engineering``, ``engineering_actors_cleared``; a run under way left,
``engineering_runs_under_way``), where the job walks engineering runs (engineering_actors.py ``actor_scopes``: its own
scope, and, 8.00.00 per workspace, for the deployment's job each listed workspace's own; an address no account holds
walks those runs alone, ``CITED_ONLY`` then ``CITED_LISTED``): person_walks.py, engineering_actors.py.
``board_ballots_walked`` and ``board_ballots_complete`` cover those rows too, but for the engineering runs under way
naming the person: their own flag, ``engineering_runs_complete`` (7.526.00, runs.py ``board_ballots_fields``).

Not reached: a room vote (``BALLOT#{row_id}#anon:{ballot_id}``, api/ballots_handler.py): it holds no person key, and
its optional ``display_name`` is the voter's own free text (TENETS.md D5's gap; the voter's device keeps the vote's
``ballot_id``, the path a fix needs).

Who: directory.py (the user directory, at most two ``AdminGetUser`` calls, as typed then lower-cased; a VERIFIED email
only; ``guard_address``), as the agents' memory resolves its person. An account holding the address unverified is not
taken for the person: the deployment's job counts it (``board_ballots_accounts_not_erased``, its row then saying
``board_ballots_complete: false``); a workspace's own job treats it exactly as no account (no count, complete), since
the directory is the deployment's and any signal would tell the workspace's admins about a deployment account (the
deployment's own erasure owns that case). What a workspace's own erasure does show its admins, on their own board only:
whether the address's verified account voted, acknowledged a row's lineage or edited the setup there (a
``reviewer_count`` that drops, an acknowledgement cut to the day, a setup label that becomes "Team member"). Without a
user pool configured (``USER_POOL_ID`` empty) the phase does not apply. The subs are SAVED before anything is erased
(``BOARD_BALLOTS#{sha256 of the address}`` in the job's own scope's partition) and taken off once every board is walked,
so a job cut short is finished by the next erasure of the address in the same scope, even once the account is gone. The
username and name travel in the cursor only, never saved: a rerun after the account is deleted no longer lists a legacy
setup's label (a setup with a sub is matched from the saved subs). Since 8.00.00 an account the users
API remembered for the address (directory.py ``with_identities``) is taken too, so a deleted account's ballots, or those
of an account whose email changed, are reached by its remembered sub and username. Not reached either: an account
deleted, or whose email changed, before 8.00.00 remembered it and before any erasure of the address reached its
ballots (no account, no saved sub: the job reads complete; the operator's path in the upgrade notes).

Which boards: the deployment's erasure by email without a source walks the deployment's board, then every workspace's
the platform lists (workspaces.py ``listing_page``, as ``workspace_projects`` does): every one, not only the person's
memberships, because a former member's ballots stay on a board they left. A workspace's own erasure by email walks
that workspace's board only (its cursor may name no other, ``workspaces.checked_page``). Every other erasure (by
author, source id, CSV row, or of one source) does not apply. Each step reads one strongly consistent Query page of
one board (``BOARD_PAGE`` rows): every page of every listed workspace's board, per deployment erasure that names a
person.

The cursor: ``{resolved: true, people: [sub, …], labels: [str, …], usernames?: [str], recorded?: true, …}`` with the workspace walk's own
state (workspaces.py) and, the deployment's first, its ``deployment`` part (a board's part: ``{from: key}``), then
``deployment_done``; one of the wrong shape fails the job (ValueError).
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import engineering_actors, person_fields, person_walks, workspaces
from jobs.retention.board_partitions import BALLOTS, board_part, next_part
from jobs.retention.copies import tombstone_record
from jobs.retention.directory import Directory, PersonPhase, resolve
from jobs.retention.engineering_lineage import STORE_ENGINEERING
from jobs.retention.engineering_objects import EngineeringObjects
from jobs.retention.members import STORE_MEMBERS
from jobs.retention.project_people import DEPLOYMENT
from jobs.retention.runs import BOARD_BALLOTS_WALKED, email_without_source, job_scope, note_review_file, walk_scope
from shared.aws import is_conditional_check_failure
from shared.document_comments import TEAM_MEMBER_NAME
from shared.erasure_redact import LiteralRedactor
from shared.ingest_tables import table_view
from shared.prioritization_axes import CONFIG_SK, EDITOR_SUB_FIELD
from shared.prioritization_ballots import ballots_pk
from shared.prioritization_keys import PRIORITIZATION_PK, ROW_SK_PREFIX, USER_BALLOT_KIND, parse_ballot_sk
from shared.project_walk import query_page
from shared.retention import BOARD_BALLOTS_COUNTER, BOARD_BALLOTS_NOT_ERASED_COUNTER
from shared.row_lineage_ack import LINEAGE_ACK_FIELD
from shared.scoped_keys import scoped_object_key, scoped_pk
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

__all__ = ['BoardBallotEraser', 'applies']

#: The tombstones' source and partition (``AUDIT#tombstone#prioritization``).
SOURCE: Final = 'prioritization'
#: The saved row's sort key in the job's partition (its string set is ``SAVED_PEOPLE``, as the participants' row's).
SAVED_PREFIX: Final = 'BOARD_BALLOTS#'
#: (7.589.00) The cursor's mark of an address no account holds: the engineering runs' walk alone (citations only).
CITED_ONLY: Final = 'cited_only'
#: (8.00.00 per workspace) The cited-only walk's listed workspaces (workspaces.py's listing walk, nested), once the
#: deployment's own scope is walked.
CITED_LISTED: Final = 'cited_listed'
#: The most people a cursor carries, and a saved row may name.
MAX_SAVED: Final = 50
#: The labels a cursor carries: one account's username and name.
MAX_LABELS: Final = 2
#: The cursor's field of the account's username as Cognito holds it (person_fields.py matches the rows that record a
#: saver by it; a cursor from before VBF-2 has none, and matches by ``sub`` only), and the most it carries: one.
USERNAMES: Final = 'usernames'
MAX_USERNAMES: Final = 1
#: How long ``CONFIG.updated_by`` is, at most (api/projects_handler.py ``_setup_editor_label``).
MAX_LABEL_CHARS: Final = 128
SAVED_FOR: Final = timedelta(days=30)
EMPTIED_FOR: Final = timedelta(days=1)
#: The rows one step reads of a board.
BOARD_PAGE: Final = 100
#: A signed-in reviewer's segment of a ballot's key.
USER_KIND: Final = USER_BALLOT_KIND
#: The deployment's own board is walked first by the deployment's job: the cursor's ``DEPLOYMENT`` part (the name
#: project_people.py's walk gives its own), then ``DEPLOYMENT_DONE``.
DEPLOYMENT_DONE: Final = workspaces.DEPLOYMENT_DONE
#: The route a setup is listed by on the job's review list (a workspace's under ``ws/{ws}/``), as a product
#: description is (project_people.py): a label kept without its editor's sub that matches the person's name.
SETUP_ROUTE: Final = 'prioritization/config'
#: Set in the cursor once the job's first record is put.
JOB_RECORDED: Final = 'recorded'
_BAD_STATE: Final = 'a carried board ballot person is not one'
_ANY_LABEL: Final = re.compile(rf'\A.{{1,{MAX_LABEL_CHARS}}}\Z', re.DOTALL)
_DAY: Final = re.compile(r'\A\d{4}-\d{2}-\d{2}')


def applies(run: Mapping[str, Any], directory_configured: bool) -> bool:
    """An erasure by email that is not limited to a source, the deployment's or a workspace's own, with the user pool
    configured (``USER_POOL_ID``)."""
    return email_without_source(run) and directory_configured


def _ballot_of(sk: str) -> tuple[str, str] | None:
    """``(row_id, sub)`` of a signed-in reviewer's ballot key, else None (a room vote, a row)."""
    parsed = parse_ballot_sk(sk)
    if parsed is None or not parsed[1].startswith(USER_KIND):
        return None
    return parsed[0], parsed[1][len(USER_KIND):]


def _label(value: object) -> str | None:
    """A stored or directory label as compared: as the setup stores it, stripped and cut, then stripped again
    (``value.strip()[:128].rstrip()``); None for none or not text."""
    if not isinstance(value, str):
        return None
    label = value.strip()[:MAX_LABEL_CHARS].rstrip()
    return label or None


def _day(value: object) -> str | None:
    """An ISO time cut to its day, or None when it is none."""
    day = _DAY.match(value) if isinstance(value, str) else None
    return day.group(0) if day else None


def _team_member_set(config: Mapping[str, Any], read: dict[str, Any]) -> tuple[dict[str, str], dict[str, Any], str]:
    """A setup's ``updated_by`` set to "Team member" and its ``updated_at`` cut to the day: the names, the values
    (with ``read``, the condition's) and the SET clause its two rewrites share."""
    names = {'#by': 'updated_by', '#sub': EDITOR_SUB_FIELD}
    values: dict[str, Any] = {':team': TEAM_MEMBER_NAME, **read}
    expression = 'SET #by = :team'
    day = _day(config.get('updated_at'))
    if day is not None:
        names['#at'], values[':day'] = 'updated_at', day
        expression += ', #at = :day'
    return names, values, expression


def _board_part(carried: object) -> dict[str, Any]:
    """A carried board's part (``{from, ballots}``: board_partitions.py), checked; ValueError otherwise."""
    return board_part(carried, _BAD_STATE)


def record_stage(aggregates: Any, run: Mapping[str, Any], name: str, kind: str, stage: str) -> None:
    """A ballots walk's job record (``{name}#{job}`` at ``stage`` ``start``, else its outcome ``…#done``), in the
    job's scope, marked ``kind``, put only if new (this walk's, and room_ballots.py's)."""
    job = run.get('job_id') or run['run_id']
    ref = f'{name}#{job}' if stage == 'start' else f'{name}#{job}#done'
    action = 'erasing' if stage == 'start' else 'erased'
    # A deletion's record (the ballots go): its time is ``deleted_at`` (copies.py ``tombstone_record``).
    item = tombstone_record(run, SOURCE, ref, SOURCE, now_iso(), job_scope(run), action=action)
    try:
        aggregates.put_item(Item={**item, 'kind': kind}, ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


class StartRecorded:
    """A job's ``start`` record, put before its first change and once per job (``_record`` puts it only if new)."""

    _recorded: bool

    def _record(self, stage: str) -> None:
        raise NotImplementedError

    def _started(self) -> None:
        """The job's record before its first change (once per job)."""
        if not self._recorded:
            self._record('start')
            self._recorded = True


class BoardBallotEraser(StartRecorded, PersonPhase):
    """One erasure's walk of the prioritization boards (the module docstring), one step at a time."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any], value: str, directory: Directory, *,
                 clock: Callable[[], datetime] = workspaces.utc_now,
                 objects: EngineeringObjects | None = None) -> None:
        # The phase's saved row of the address (directory.py), its cap read as the module holds it at each use.
        super().__init__(run, tables, value, directory, clock, prefix=SAVED_PREFIX, cap=lambda: MAX_SAVED,
                         error=_BAD_STATE)
        self._tables = tables
        self._workspaces = tables.get(STORE_MEMBERS)
        self._people: frozenset[str] = frozenset()
        self._labels: frozenset[str] = frozenset()
        self._usernames: frozenset[str] = frozenset()
        self._recorded = False
        # (7.582.00) The engineering runs' object erasure, for the actors walk (engineering_actors.py).
        self._objects = objects
        # (8.00.00, G70) The address in the engineering runs' conversations (engineering_messages.py), the shared rule.
        self._text = LiteralRedactor(value)

    # ── The walk ──────────────────────────────────────────────────────────────────────────────────────────────────

    def step(self, cursor: Mapping[str, Any] | None) -> dict[str, Any] | None:
        """One step from ``cursor`` (None: the start): resolve and save the people; then one page of the next board;
        None once every board is walked (the job's outcome record put, the saved subs taken off)."""
        only = workspaces.named(self._run)
        if not cursor:
            # An address no account can hold (``guard_address`` refused it) has no person to resolve, but its reviews
            # were erased all the same (7.589.00): like an address no account holds, below.
            people, labels, usernames = self._resolve() if self._address is not None else ([], [], [])
            if not people:
                return self._cited_only_start()
            here: dict[str, Any] = workspaces.start(self._run, self._clock)
            if only is None:
                here[DEPLOYMENT] = {}
            return {**here, 'resolved': True, 'people': people, 'labels': labels, USERNAMES: usernames}
        here = dict(cursor)
        if here.get('resolved') is not True or (self._address is None and here.get(CITED_ONLY) is not True):
            raise ValueError(_BAD_STATE)
        people = self._saved.checked(here.get('people'))
        labels = workspaces.checked_strings(here.get('labels'), cap=MAX_LABELS, pattern=_ANY_LABEL, error=_BAD_STATE)
        usernames = workspaces.checked_strings(here.get(USERNAMES, []), cap=MAX_USERNAMES, pattern=_ANY_LABEL,
                                               error=_BAD_STATE)
        self._people, self._labels, self._usernames = frozenset(people), frozenset(labels), frozenset(usernames)
        self._recorded = here.get(JOB_RECORDED) is True
        if here.get(CITED_ONLY) is True:
            return self._cited_only_step(here, people)
        moved = self._walk(here, only, people)
        return None if moved is None else {**moved, **({JOB_RECORDED: True} if self._recorded else {})}

    def _cited_only_start(self) -> dict[str, Any] | None:
        """(7.589.00) No person to match: an address no account holds may be a reviewer whose reviews an engineering
        run cites, so the job walks the engineering runs alone (``CITED_ONLY``), never a board: in its own scope, then
        (8.00.00 per workspace) the deployment's job in every listed workspace's (``CITED_LISTED``); a job, or a build,
        that walks no engineering run ends the phase here."""
        own = walk_scope(self._run)   # (the scope ``walks_here`` reads)
        start = engineering_actors.actors_start(self._run, self._tables, own, self._clock)   # (None in a scope that walks no run)
        base = {'resolved': True, 'people': [], 'labels': [], USERNAMES: [], CITED_ONLY: True}
        if start is None:
            return self._cited_listing(base, walked=False)
        return {**base, 'at': {person_walks.ENGINEERING_PART: start}}

    def _cited_listing(self, base: dict[str, Any], *, walked: bool) -> dict[str, Any] | None:
        """(8.00.00 per workspace) The cited-only walk's listed workspaces, after the job's own scope: the deployment's
        job with voc-workspaces and voc-engineering (each listed workspace's runs, engineering_actors.py
        ``actor_scopes``); else the phase ends here (its outcome once the own scope was ``walked``, as before)."""
        if workspaces.named(self._run) is not None or self._workspaces is None \
                or self._tables.get(STORE_ENGINEERING) is None:
            if walked:
                self._finish([])
            else:
                self._run[BOARD_BALLOTS_WALKED] = True
            return None
        return {**base, CITED_LISTED: workspaces.listing_start(self._clock())}

    def _cited_only_step(self, here: dict[str, Any], people: list[str]) -> dict[str, Any] | None:
        """(7.589.00) One step of the engineering runs' walk alone, for an address no account holds (``CITED_ONLY``):
        only a run citing its reviews is reached, in the job's own scope (``at``), then the listed workspaces'
        (``CITED_LISTED``); the phase's outcome once it ends."""
        if people:
            raise ValueError(_BAD_STATE)
        recorded = {JOB_RECORDED: True} if self._recorded else {}
        if CITED_LISTED in here:
            return self._cited_listed_step(here, recorded)
        own = walk_scope(self._run)
        if not isinstance(here.get('at'), dict) or not engineering_actors.walks_here(self._run, own):
            raise ValueError(_BAD_STATE)   # (a job's own scope walks its own runs only)
        moved = person_walks.scope_step(self._run, self._tables, own, here['at'], self._people, self._usernames,
                                        self._started, self._clock, self._objects, self._text)
        if moved is None:
            listed = self._cited_listing({name: value for name, value in here.items() if name != 'at'}, walked=True)
            return None if listed is None else {**listed, **recorded}
        return {**here, 'at': moved, **recorded}

    def _cited_listed_step(self, here: dict[str, Any], recorded: dict[str, Any]) -> dict[str, Any] | None:
        """(8.00.00 per workspace) One step of the cited-only walk in the listed workspaces: a page of the listing, or
        one step of the first listed workspace's engineering runs (none where the deployment's scopes hold it)."""
        if workspaces.named(self._run) is not None or self._workspaces is None or not isinstance(
                here[CITED_LISTED], Mapping):
            raise ValueError(_BAD_STATE)
        state = dict(here[CITED_LISTED])
        page = workspaces.checked_page(self._run, state)
        if not page:
            if state.get('listing_done'):
                self._finish([])
                return None
            moved = workspaces.listing_page(self._run, self._workspaces, state, self._clock())
        else:
            moved = workspaces.page_step(state, page, state.get('at') or {}, self._cited_scope_step)
        return {**here, CITED_LISTED: moved, **recorded}

    def _cited_scope_step(self, scope: WorkspaceScope | None, at: object) -> dict[str, Any] | None:
        """One step of a listed workspace's engineering runs, its part started first (None where it walks none)."""
        if not at:
            start = engineering_actors.actors_start(self._run, self._tables, scope, self._clock)
            if start is None:
                return None
            at = {person_walks.ENGINEERING_PART: start}
        if not isinstance(at, Mapping):
            raise ValueError(_BAD_STATE)
        return person_walks.scope_step(self._run, self._tables, scope, at, self._people, self._usernames,
                                       self._started, self._clock, self._objects, self._text)

    def _walk(self, here: dict[str, Any], only: str | None, people: list[str]) -> dict[str, Any] | None:
        if DEPLOYMENT in here:
            return self._deployment_step(here, only)
        if only is None and here.get(DEPLOYMENT_DONE) is not True:
            # The deployment's cursor names neither its board nor its end: walking on would skip that board.
            raise ValueError("a deployment's cursor names neither the deployment's board nor its end")
        page = workspaces.checked_page(self._run, here)
        if not page:
            if here.get('listing_done') or self._workspaces is None:
                self._finish(people)
                return None
            return workspaces.listing_page(self._run, self._workspaces, here, self._clock())
        return workspaces.page_step(here, page, here.get('at') or {}, self._scope_step)

    def _deployment_step(self, here: dict[str, Any], only: str | None) -> dict[str, Any]:
        """One page of the deployment's own board; once it is walked, the cursor without its ``deployment`` part, the
        listing's start taken again (the deployment's walk's time is not the listing's window), ``deployment_done``. A
        one-workspace job never walks it (ValueError)."""
        if only is not None:
            raise ValueError("a one-workspace job carried the deployment's board")
        moved = self._scope_step(None, here[DEPLOYMENT])
        if moved is not None:
            return {**here, DEPLOYMENT: moved}
        rest = {name: value for name, value in here.items() if name != DEPLOYMENT}
        return {**rest, **workspaces.listing_start(self._clock()), DEPLOYMENT_DONE: True}

    def _board_page(self, scope: WorkspaceScope | None, at: dict[str, Any]) -> dict[str, Any] | None:
        """One strongly consistent page of the scope's board, each row judged: its partition, then (8.00.00, G164) its
        ballots' own (board_partitions.py); the board's part for its next page, None at its end (a page answering with
        the key it started from fails the job: ``StuckQuery``)."""
        pk = ballots_pk(scope) if at[BALLOTS] else scoped_pk(scope, PRIORITIZATION_PK)
        items, following = query_page(table_view(scope, self._aggregates), pk,
                                      at['from'] or None, ConsistentRead=True, Limit=BOARD_PAGE)
        for item in items:
            self._judge(scope, item)
        return next_part(at, following)

    def _scope_step(self, scope: WorkspaceScope | None, carried: object) -> dict[str, Any] | None:
        """One step of a scope: a page of its board; once the board is walked, the person taken off its Radar rows
        that record who saved or started them, then its agents and workflows, its personas' copiers, (the
        deployment's scope) plan mode's approvers and (the job's own scope, ``walks_here``) the engineering runs a page
        a step (person_walks.py, the scope's part carrying the current walk's), the job's record put before the first
        change. None once the scope is done."""
        if person_walks.carries(carried):
            return person_walks.scope_step(self._run, self._tables, scope, carried, self._people, self._usernames,
                                           self._started, self._clock, self._objects, self._text)
        moved = self._board_page(scope, _board_part(carried))
        if moved is not None:
            return moved
        person_fields.clear_scope(self._run, self._tables, scope, self._people, self._usernames, self._started)
        return person_walks.scope_start(self._run, self._tables, scope, self._clock)

    def _judge(self, scope: WorkspaceScope | None, item: Mapping[str, Any]) -> None:
        sk = str(item.get('sk') or '')
        ballot = _ballot_of(sk)
        if ballot is not None:
            if ballot[1] in self._people and self._erase_ballot(scope, item):
                workspaces.count(self._run, BOARD_BALLOTS_COUNTER)
            return
        if sk.startswith(ROW_SK_PREFIX):
            ack = item.get(LINEAGE_ACK_FIELD)
            if not isinstance(ack, Mapping):
                return
            by = ack.get('acknowledged_by')
            if isinstance(by, str) and by in self._people:
                self._drop_acknowledger(scope, item, by, _day(ack.get('acknowledged_at')))
        elif sk == CONFIG_SK:
            editor = item.get(EDITOR_SUB_FIELD)
            if isinstance(editor, str) and editor:
                if editor in self._people:   # the editor by their sub: a namesake is never taken for them
                    self._replace_editor(scope, item, editor)
            elif (label := _label(item.get('updated_by'))) is not None and label in self._username_labels():
                # (8.00.00, G102) Saved before its editor's sub was kept, a label only: the person's username, unique in
                # the user pool, so it is theirs: rewritten to "Team member" while it still reads so.
                self._replace_legacy_label(scope, item)
            elif label is not None and label in self._labels:
                # Their directory name only, which a colleague may share: never rewritten; listed for an admin to clear
                # if it is them.
                note_review_file(self._run, scoped_object_key(scope, SETUP_ROUTE))

    # ── Resolve and save ──────────────────────────────────────────────────────────────────────────────────────────

    def _resolve(self) -> tuple[list[str], list[str], list[str]]:
        """The verified account the address names (one at most, directory.py), with whom an earlier job of the
        address left saved, all saved before any is erased; that account's username and name as labels; and its
        username as Cognito holds it. An account held but not taken is counted on the deployment's job; a workspace's
        job reads it as no account."""
        found = resolve(self._directory, self._typed, str(self._address))
        if workspaces.named(self._run) is None:
            workspaces.count(self._run, BOARD_BALLOTS_NOT_ERASED_COUNTER, found.held)
        people = self._saved.with_saved([account.sub for account in found.taken])
        labels = sorted({label for account in found.taken for label in (_label(account.username), _label(account.name))
                         if label is not None})
        usernames = sorted({account.username for account in found.taken if _ANY_LABEL.fullmatch(account.username)})
        self._saved.add(people, SAVED_FOR)
        return people, labels, usernames

    def _finish(self, people: list[str]) -> None:
        """Every board walked: the job's outcome record (when it changed anything), each person taken off the saved
        row, its ``ttl`` brought ``EMPTIED_FOR`` ahead."""
        if self._recorded:
            self._record('done')
        for sub in people:
            self._saved.take_off(sub)
        self._saved.expire(EMPTIED_FOR)
        self._run[BOARD_BALLOTS_WALKED] = True

    # ── The writes ────────────────────────────────────────────────────────────────────────────────────────────────

    def _record(self, stage: str) -> None:
        """The job's record (``ballots#{job}``, or its outcome ``…#done``), put only if new: the job only. A workspace's
        own job's in the workspace's form; the deployment's, whatever board it reached, the deployment's."""
        record_stage(self._aggregates, self._run, 'ballots', 'board_ballots', stage)

    def _erase_ballot(self, scope: WorkspaceScope | None, item: Mapping[str, Any]) -> bool:
        """One ballot deleted while it exists. Whether it was deleted (False: gone meanwhile, its row deleted or
        another run erased it)."""
        self._started()
        try:
            self._delete(scope, {'pk': str(item['pk']), 'sk': str(item['sk'])})
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
            return False
        return True

    def _delete(self, scope: WorkspaceScope | None, key: dict[str, str]) -> None:
        """One DeleteItem of the ballot, only if it exists (its condition's failure: gone meanwhile). The key is a row
        ``_board_page`` read from the scope's own board."""
        table_view(scope, self._aggregates).delete_item(key, ConditionExpression='attribute_exists(sk)')

    def _drop_acknowledger(self, scope: WorkspaceScope | None, row: Mapping[str, Any], sub: str,
                           day: str | None) -> None:
        """``lineage_ack.acknowledged_by`` REMOVEd and ``acknowledged_at`` cut to the day, while it still names the
        sub (else nothing to do)."""
        self._started()
        names = {'#ack': LINEAGE_ACK_FIELD, '#by': 'acknowledged_by'}
        values: dict[str, Any] = {':sub': sub}
        expression = 'REMOVE #ack.#by'
        if day is not None:
            names['#at'], values[':day'] = 'acknowledged_at', day
            expression += ' SET #ack.#at = :day'
        self._update(scope, row, expression, '#ack.#by = :sub', names, values)

    def _replace_editor(self, scope: WorkspaceScope | None, config: Mapping[str, Any], editor: str) -> None:
        """``CONFIG.updated_by`` set to "Team member", ``updated_at`` cut to the day and the editor's sub REMOVEd, while
        the setup still names ``editor`` (their sub)."""
        self._started()
        names, values, expression = _team_member_set(config, {':sub': editor})
        self._update(scope, config, expression + ' REMOVE #sub', '#sub = :sub', names, values)

    def _username_labels(self) -> frozenset[str]:
        """The person's usernames as a setup label is compared (``_label``)."""
        return frozenset(label for label in (_label(name) for name in self._usernames) if label is not None)

    def _replace_legacy_label(self, scope: WorkspaceScope | None, config: Mapping[str, Any]) -> None:
        """(8.00.00, G102) A legacy setup's ``updated_by`` (no editor's sub) that is the person's username set to "Team
        member", ``updated_at`` cut to the day, while it still holds that label and no sub (a setup saved since is
        left)."""
        self._started()
        names, values, expression = _team_member_set(config, {':old': config.get('updated_by')})
        self._update(scope, config, expression, '#by = :old AND attribute_not_exists(#sub)', names, values)

    def _update(self, scope: WorkspaceScope | None, row: Mapping[str, Any], expression: str, condition: str,
                names: dict[str, str], values: dict[str, Any]) -> None:
        """One conditioned UpdateItem (a row changed meanwhile is left: it no longer names the person as read)."""
        try:
            table_view(scope, self._aggregates).update_item(
                {'pk': row['pk'], 'sk': row['sk']}, UpdateExpression=expression, ConditionExpression=condition,
                ExpressionAttributeNames=names, ExpressionAttributeValues=values)
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise

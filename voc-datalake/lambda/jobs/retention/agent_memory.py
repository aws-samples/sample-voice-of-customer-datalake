"""voc-retention: an erasure by email reaches the engineering agents' memory (7.84.00, projects 3g3-b; TENETS.md D5;
docs/multi-workspace.md, the project plan's 3g3-b).

With the engineering agents (on by default; ``-c engineeringAgents=false`` leaves them out) the agents' memory
(voc-engineering, engineering/agent_memory/store.py) keeps a
person's memories, and their name on the rows they wrote, approved or confirmed elsewhere, under their USER ID: the
Cognito ``sub`` of a signed-in user of this deployment (``WS#<scope>#AMEM#PERSON#<sub>``, an engineering scope: the
deployment's ``ENGINEERING_SCOPE`` or, since 8.00.00, any workspace's id, shared/engineering_scope.py), never their
address. Its erasure, ``erase_person_memories``, was
an administrator's call on the store only; this phase makes it for the person the erased address names, in every
erasure by email without a source: the deployment's in every scope (below), a workspace's own in that workspace's
memory only (D8).

How the address is resolved to a ``sub``: the user directory, the one place that ties an address to an account. One
``AdminGetUser`` of the user pool with the address as its ``Username``: the pool signs in by email
(``signInAliases: { email: true, username: true }``, lib/stacks/core-auth.ts), and Cognito takes an alias wherever a username is asked for
(the users API's ``_refuse_last_platform_admin`` relies on the same); an email is an alias once it is verified, and an
alias names one account at most. Every pool made since #105 matches it whatever its case (``signInCaseSensitive:
false``), so the users API storing an address as it was typed costs nothing here. A pool made before #105
(``-c omitUserPoolUsernameConfiguration=true``, its username configuration create-only) matches the exact spelling
only: the job asks again with the address lower-cased (two calls at most), and an address stored in a third spelling
is not found there (erase again with the stored spelling). An account is taken for the person only when its ``email``
is the address (compared lower-cased) and is VERIFIED: one found by a username equal to the address that holds the
address unverified could be anyone's typing, so nothing is erased for it and the job counts it
(``agent_memory_accounts_not_erased``, its row then saying ``agent_memory_complete: false``). An address the guard's
rule refuses (participants.py ``guard_address``) names nobody, and nothing is read. A directory error other than "no
such user" fails the job. Not reached: an account deleted before the erasure (``DELETE /users/{username}`` removes the
sign-in, not its data, and the address no longer names it), an account whose email changed since (an erasure of its
current address reaches it), and an account whose email is unverified and is not its username (the pool resolves no
alias for it): for the last two an admin erases by the account's current, verified address too.

Saved before anything is erased, as the participants' ids are (participants.py): the subs a lookup resolves, with
those an earlier job of the address left, go into the job's partition of voc-aggregates (``JOB#erasure`` /
``AGENT_MEMORY#{sha256 of the lower-cased address}``, a string set ``people``, its ``ttl`` ``SAVED_FOR`` ahead), and
each is taken off once erased; once empty the row's ``ttl`` is brought to ``EMPTIED_FOR``. So a job cut short (a
failure, or a hand-over, which carries them in its cursor too) is finished by the next erasure of the address, even
once the account is gone. At most ``MAX_SAVED`` (past it the job fails, named).

Each person is erased by the store's own erasure (engineering/agent_memory/erasure.py ``erase_person_rows``): first
the tombstone (``AUDIT#tombstone#agent_memory_person`` / the sub's sha256, the job's legal basis, the actor: the admin
who started the job, ``kind`` ``erasure``, the job id; a rerun keeps the first) and a delete record (``AUDIT#delete``),
then every row naming them in another scope de-identified, then their partition deleted. The tombstone also refuses
the person to the memory from then on (store.py ``_erased``), a lasting refusal even for a person the memory never
held (no delete record is written then: nothing was deleted); an operator lifts it only by deleting that one
tombstone row with the account's own credentials (no role of the app may: the audit-row guard). (8.01.00, G74) One
page of one person's erasure in one scope a step (erasure.py ``erase_person_page``: the tombstone, a page of the count,
of one partition's de-identification or of the deletes), its position carried in the cursor (``page``), so a person
with a large memory is erased across hand-overs; a job cut short is finished by the next (the erasure reads what is
left). Counted (on the deployment's job only:
default's own counts none of these, 3g3-c part 4, so its admins learn nothing of the deployment's accounts):
``agent_memory_people_erased`` (rows of theirs deleted) and ``agent_memory_people_refused`` (the tombstone only),
and an account held unverified. The job and audit rows say ``agent_memory_walked`` (the phase ended) and
``agent_memory_complete`` (walked, and no account left unverified): the rerun rule is every such erasure whose row does
not say ``agent_memory_complete: true``. Default's own job says complete only as far as its admins may know: an
account it skipped as unverified is logged for the operators (the job id alone) and not counted, so its row can say
``agent_memory_complete: true`` with that account's memory left; the deployment's own erasure of the address owns that
case, and says it.

Every scope (D5): the deployment's job erases each person in the deployment's scopes (engineering_lineage.py
``fixed_scopes``, the lineage pass's ``walked_scopes``: ``default``,
whose rows M2 leaves until its cleanup, then default's id once ``ENGINEERING_WORKSPACE`` or, while a default migrates,
7.580.00's ``MIGRATION_DEFAULT_WORKSPACE`` names it; ``default`` alone without the setting), then (8.00.00 per
workspace) in every workspace the platform lists (engineering_scopes.py, the listing a page at a time), one person in
one scope a step; a workspace's own job in its own scope only, its tombstone keyed by the workspace's id
(erasure.py ``tombstone_sks``: the person refused to that workspace's memory alone, D8; the deployment's refuses
them everywhere).

The cursor: ``{resolved: true, pending: [sub, …]}``, and while the first is being erased, ``scopes`` (its position,
engineering_scopes.py), ``deleted`` (whether a scope walked so far deleted a row of theirs) and (8.01.00) ``page``
(where their erasure in that scope resumes, erasure.py ``checked_position``); one of the wrong shape fails the job
(ValueError).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from typing import Any, Final

from engineering.agent_memory.erasure import checked_position, erase_person_page
from jobs.retention import engineering_lineage, engineering_scopes, workspaces
from jobs.retention.directory import Directory, PersonPhase, resolve
from jobs.retention.engineering_lineage import STORE_ENGINEERING
from jobs.retention.members import STORE_MEMBERS
from jobs.retention.participants import erasure_actor
from jobs.retention.runs import AGENT_MEMORY_WALKED, email_without_source, job_scope
from shared.logging import logger
from shared.retention import AGENT_MEMORY_COUNTER, AGENT_MEMORY_NOT_ERASED_COUNTER, AGENT_MEMORY_REFUSED_COUNTER

# The user directory's lookup and the saved row are directory.py's (7.170.00: shared with board_ballots.py); this
# module exports only its phase.
__all__ = ['AgentMemoryEraser', 'applies']

#: The saved row's sort key in the deployment's job partition (its string set is ``SAVED_PEOPLE``, as the
#: participants' row's).
SAVED_PREFIX: Final = 'AGENT_MEMORY#'
#: The most people a cursor carries, and a saved row may name.
MAX_SAVED: Final = 50
SAVED_FOR: Final = timedelta(days=30)
EMPTIED_FOR: Final = timedelta(days=1)
_BAD_STATE: Final = 'a carried agent memory person is not one'
#: (8.00.00 per workspace) The cursor's scope position of the person being erased (engineering_scopes.py), and whether
#: any scope walked so far deleted a row of theirs.
SCOPES: Final = 'scopes'
DELETED: Final = 'deleted'
#: (8.01.00, G74) Where the first pending person's erasure in the current scope resumes (erasure.py).
PAGE: Final = 'page'
_CURSOR_KEYS: Final = frozenset({'resolved', 'pending', SCOPES, DELETED, PAGE})


def applies(run: Mapping[str, Any], tables: Mapping[str, Any], directory_configured: bool) -> bool:
    """An erasure by email without a source, the deployment's or (8.00.00 per workspace) any workspace's own
    (engineering_lineage.py ``engineering_job``: each in its own engineering scopes), with voc-engineering and the user
    pool configured (the engineering agents)."""
    return (email_without_source(run) and engineering_lineage.engineering_job(run) and STORE_ENGINEERING in tables
            and directory_configured)


class AgentMemoryEraser(PersonPhase):
    """One erasure's walk of the agents' memory (the module docstring), one step at a time."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any], value: str, directory: Directory, *,
                 client: Any, clock: Callable[[], datetime] = workspaces.utc_now) -> None:
        """``client``: a low-level DynamoDB client (the store's erasure writes typed values; a resource's client
        would serialize them again)."""
        # The phase's saved row of the address (directory.py), its cap read as the module holds it at each use.
        super().__init__(run, tables, value, directory, clock, prefix=SAVED_PREFIX, cap=lambda: MAX_SAVED,
                         error=_BAD_STATE)
        self._client, self._table = client, tables[STORE_ENGINEERING].name
        # (8.00.00 per workspace) voc-workspaces, whose listing the deployment's job walks past its fixed scopes.
        self._workspaces = tables.get(STORE_MEMBERS)

    def step(self, cursor: Mapping[str, Any] | None) -> dict[str, Any] | None:
        """One step from ``cursor`` (None: the start): resolve and save the people; then erase the next one in the next
        scope of the job's (``_erase``); None once every one is erased in every scope (the saved row's ``ttl`` brought
        forward)."""
        if self._address is None:
            self._run[AGENT_MEMORY_WALKED] = True   # an address no account can hold: nothing to reach
            return None
        if not cursor:
            return {'resolved': True, 'pending': self._resolve()}
        if cursor.get('resolved') is not True or not frozenset(cursor) <= _CURSOR_KEYS \
                or not isinstance(cursor.get(DELETED, False), bool):
            raise ValueError(_BAD_STATE)
        pending = self._saved.checked(cursor.get('pending'))
        if pending:
            page = None if cursor.get(PAGE) is None else checked_position(cursor[PAGE])
            if page is not None and SCOPES not in cursor:
                raise ValueError(_BAD_STATE)   # (a page is of one scope's erasure: its position is carried with it)
            return self._erase(pending, cursor.get(SCOPES), cursor.get(DELETED) is True, page)
        if SCOPES in cursor or PAGE in cursor:
            raise ValueError(_BAD_STATE)   # (a scope position names the person being erased: none is left)
        # The emptied saved row's ``ttl`` ``EMPTIED_FOR`` ahead (a row naming someone again keeps its own).
        self._saved.expire(EMPTIED_FOR)
        self._run[AGENT_MEMORY_WALKED] = True
        return None

    # ── Resolve and save ──────────────────────────────────────────────────────────────────────────────────────────

    def _resolve(self) -> list[str]:
        """The verified account the address names (one at most: the alias rule; more than one verified, which the
        rule rules out, is taken for none and counted), and whom an earlier job of the address left saved; all saved
        before any is erased. An account held but not taken is counted on the deployment's job only: default's own job
        (3g3-c part 4) reads it as no account, as board_ballots.py's does, so its admins learn nothing of the
        deployment's directory."""
        found = resolve(self._directory, self._typed, str(self._address))
        # Keyed on the job's own row (``job_scope``), defensive: an erasure by email is never run as the deployment's
        # scope, but were a default's job so run (7.469.00's shape) it would keep default's row and get no counts.
        if job_scope(self._run) is None:
            workspaces.count(self._run, AGENT_MEMORY_NOT_ERASED_COUNTER, found.held)
        elif found.held:
            # For the operators only: the job and that one was skipped, never the address or an account's sub.
            logger.info('Agent memory erasure skipped an account that holds the address unverified',
                        extra={'job_id': str(self._run.get('job_id') or '')})
        people = self._saved.with_saved([account.sub for account in found.taken])
        self._saved.add(people, SAVED_FOR)
        return people

    # ── Erase ─────────────────────────────────────────────────────────────────────────────────────────────────────

    def _erase(self, pending: list[str], position: object, deleted: bool,
               page: dict[str, Any] | None = None) -> dict[str, Any]:
        """The first pending person erased from the memory of the next scope the job walks (``position``, absent: its
        first; engineering_scopes.py: the deployment's scopes, ``default`` and the id once the scope is default's, then
        for the deployment's job every listed workspace's; a workspace's own job its own), each erasure its tombstone and
        delete record first, the tombstone once (a later scope's keeps the first). Once every scope is walked the person
        is taken off the saved row, counted erased when any row of theirs was deleted in any scope (``deleted``, carried
        between scopes), else refused (the tombstone only), on the deployment's job only (a workspace's own job counts
        neither: whether the deployment's directory holds the person is not its admins' to learn). A step cut short is
        finished by the next: each erasure reads what is left. (8.01.00, G74) One page a step (``page``: where the
        person's erasure in the scope resumes): the scope is left once its last page is done."""
        sub = pending[0]
        fixed = engineering_lineage.fixed_scopes(self._run)
        here = engineering_scopes.first(fixed) if position is None else position
        if not isinstance(here, Mapping):
            raise ValueError(_BAD_STATE)
        walked = engineering_scopes.current(self._run, fixed, here, erasure=True)
        done = erase_person_page(self._client, self._table, walked, sub, actor=erasure_actor(self._run),
                                 legal_basis=str(self._run.get('legal_basis') or ''), now=self._clock(),
                                 everywhere=engineering_lineage.deployment_walk(self._run), position=page)
        deleted = deleted or done.erasure.deleted > 0
        if done.position is not None:
            return {'resolved': True, 'pending': pending, SCOPES: dict(here), DELETED: deleted, PAGE: done.position}
        moved = engineering_scopes.following(self._run, fixed, here, self._workspaces, self._clock, erasure=True)
        if moved is not None:
            return {'resolved': True, 'pending': pending, SCOPES: moved, DELETED: deleted}
        if job_scope(self._run) is None:   # (the job's own row, as in ``_resolve``)
            workspaces.count(self._run, AGENT_MEMORY_COUNTER if deleted else AGENT_MEMORY_REFUSED_COUNTER)
        self._saved.take_off(sub)
        return {'resolved': True, 'pending': pending[1:]}

"""voc-retention: an erasure by email's person, resolved in the user directory and saved under the job (7.170.00).

The two phases that reach rows keyed by a signed-in person's Cognito ``sub`` (agent_memory.py, the engineering agents'
memory, since 7.84.00; board_ballots.py, the prioritization ballots, since 7.170.00) resolve the erased address the
same way and save whom they found the same way; this module is that one copy, and each phase picks what it does with
the accounts.

How the address is resolved (agent_memory.py's docstring has the long form): one ``AdminGetUser`` of the user pool with
the address as its ``Username`` (the pool signs in by email, and Cognito takes a verified email alias wherever a
username is asked for), then, only when that names nobody (a pool made before #105, whose aliases match the exact
spelling), the address lower-cased: two calls at most, never a listing. An account is taken for the person only when
its ``email`` is the address (compared lower-cased), its ``sub`` is a sub, and that email is VERIFIED; more than one
verified (which the alias rule rules out) is taken for none. The accounts that hold the address but are not taken are
the phase's to count (``held``). A directory error other than "no such user" is raised: the job fails.

Remembered accounts (8.00.00, G64, ``with_identities``): the users API remembers which account an address named when it
creates or deletes one (shared/identity_rows.py); each such account is taken for the person beside the pool's own
answer, so a deleted account, or one whose email changed, is still found by its ``sub`` and username.

Saved before anything is erased: the subs a lookup resolves, with those an earlier job of the address left, go into
the job's partition of voc-aggregates (``JOB#erasure`` or ``WS#{ws}#JOB#erasure`` / ``{prefix}{sha256 of the
lower-cased address}``, a string set ``people``, its ``ttl`` ahead), and are taken off once erased; once empty the
row's ``ttl`` is brought forward. So a job cut short is finished by the next erasure of the address, even once the
account is gone (participants.py ``add_saved``, ``take_off_saved``, ``expire_saved``).
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import workspaces
from jobs.retention.participants import SAVED_PEOPLE, add_saved, expire_saved, guard_address, take_off_saved, ttl_ahead
from jobs.retention.runs import job_scope
from shared import identity_rows
from shared.digests import sha256_hex
from shared.erasure_jobs import job_partition
from shared.ingest_tables import table_view

#: A Cognito ``sub`` (a UUID): the person key of the agents' memory and of a signed-in reviewer's ballot.
SUB: Final = re.compile(r'\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\Z')
#: Cognito's answer for a username or alias that names no account.
_NO_SUCH_USER: Final = 'UserNotFoundException'


@dataclass(frozen=True)
class Account:
    """One account of the user directory: its ``sub``, its email as stored, whether that email is verified, and its
    username and ``name`` (empty when absent; the prioritization board's setup names its editor by them)."""

    sub: str
    email: str
    verified: bool
    username: str = ''
    name: str = ''
    #: (8.00.00, G64) an account the address is remembered for (shared/identity_rows.py), not one the pool answered
    remembered: bool = False


#: The directory's lookup of an address (as the erasure got it, trimmed): every account whose email it may be.
Directory = Callable[[str], list[Account]]


def cognito_directory(client: Any, pool_id: str) -> Directory:
    """The user pool's lookup (the module docstring): the address as typed, then lower-cased; the first account
    found, or none. Any error but "no such user" is raised (the job fails)."""
    def lookup(address: str) -> list[Account]:
        for spelled in dict.fromkeys((address, address.lower())):
            account = _account(client, pool_id, spelled)
            if account is not None:
                return [account]
        return []
    return lookup


def _account(client: Any, pool_id: str, username: str) -> Account | None:
    try:
        user = client.admin_get_user(UserPoolId=pool_id, Username=username)
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') == _NO_SUCH_USER:
            return None
        raise
    attributes = {a.get('Name'): a.get('Value') for a in user.get('UserAttributes') or []}
    return Account(str(attributes.get('sub') or ''), str(attributes.get('email') or ''),
                   attributes.get('email_verified') == 'true', str(user.get('Username') or ''),
                   str(attributes.get('name') or ''))


@dataclass(frozen=True)
class Resolved:
    """What the directory says of an address: the account taken for the person (one at most), and how many accounts
    hold the address without being taken (unverified, or more than one verified)."""

    taken: list[Account]
    held: int


def resolve(directory: Directory, typed: str, address: str) -> Resolved:
    """The address's person in ``directory`` (the module docstring): ``typed`` is asked, ``address`` (the guard's
    lower-cased form) is what an account's email must be. A remembered account (``with_identities``) is the person's
    too, beside the pool's one verified account (never counted as held)."""
    answered = directory(typed)
    remembered = [account for account in answered if account.remembered and SUB.fullmatch(account.sub)]
    matching = [account for account in answered if not account.remembered
                and account.email.strip().lower() == address and SUB.fullmatch(account.sub)]
    verified = [account for account in matching if account.verified]
    taken = verified if len(verified) == 1 else []
    people = {account.sub: account for account in taken}
    for account in remembered:
        people.setdefault(account.sub, account)
    return Resolved(list(people.values()), len(matching) - len(taken))


def with_identities(directory: Directory, aggregates: Any) -> Directory:
    """(8.00.00, G64) ``directory`` and the accounts the address is remembered for (shared/identity_rows.py: written by
    the users API when it creates an account and before it deletes one), so an erasure still finds a deleted account's
    ``sub`` and username, or an account whose email changed since: each such account is taken for the person."""
    def lookup(address: str) -> list[Account]:
        found = directory(address)
        return [*found, *(Account(row['sub'], address.strip().lower(), True, row['username'], remembered=True)
                          for row in identity_rows.remembered(aggregates, address))]
    return lookup


class PersonPhase:
    """What each phase that reaches rows keyed by the erased person's ``sub`` starts from: the run, voc-aggregates,
    the address as typed and guarded (participants.py ``guard_address``), the directory, the clock, and the phase's
    saved row (``SavedPeople``, under ``prefix``, at most ``cap()`` people, ``error`` its malformed-state message)."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any], value: str, directory: Directory,
                 clock: Callable[[], datetime], *, prefix: str, cap: Callable[[], int], error: str) -> None:
        self._run = run
        self._aggregates = tables['aggregates']
        self._typed = value.strip()
        self._address = guard_address(value)
        self._directory = directory
        self._clock = clock
        self._saved = SavedPeople(run, self._aggregates, prefix, self._address, cap=cap, error=error, clock=clock)


class SavedPeople:
    """The saved row of one phase's people for one address, in the run's job partition (the module docstring): the
    job's own scope, so a workspace's job cut short is finished by that workspace's next erasure of the address.
    ``cap``: the most people it may name, read at each use (a phase's module constant, which a test may patch)."""

    def __init__(self, run: Mapping[str, Any], aggregates: Any, prefix: str, address: str | None, *,
                 cap: Callable[[], int], error: str, clock: Callable[[], datetime]) -> None:
        self._run, self._aggregates, self._prefix, self._address = run, aggregates, prefix, str(address or '')
        self._cap, self._error, self._clock = cap, error, clock

    def checked(self, carried: object) -> list[str]:
        """A carried or saved list of subs (at most ``cap``, each a sub); ValueError(``error``) otherwise."""
        return workspaces.checked_strings(carried, cap=self._cap(), pattern=SUB, error=self._error)

    def view(self) -> Any:
        """voc-aggregates in the job's scope (its partition holds the saved row)."""
        return table_view(job_scope(self._run), self._aggregates)

    def key(self) -> dict[str, str]:
        return {'pk': job_partition(job_scope(self._run)), 'sk': f'{self._prefix}{sha256_hex(self._address)}'}

    def saved(self) -> list[str]:
        """Whom an earlier job of the address left saved (strongly consistent)."""
        item = self.view().get_item(self.key(), ConsistentRead=True).get('Item')
        people = (item or {}).get(SAVED_PEOPLE)
        return [] if people is None else self.checked(people)

    def with_saved(self, subs: Sequence[str]) -> list[str]:
        """``subs`` and the saved people, sorted; past ``cap`` the job fails (RuntimeError)."""
        people = sorted({*subs, *self.saved()})
        if len(people) > self._cap():
            raise RuntimeError('More people were saved for one address than an erasure carries')
        return people

    def add(self, people: Sequence[str], ahead: timedelta) -> None:
        if people:
            add_saved(self.view(), self.key(), people, ttl_ahead(self._clock, ahead))

    def take_off(self, sub: str) -> None:
        take_off_saved(self.view(), self.key(), sub)

    def expire(self, ahead: timedelta) -> None:
        expire_saved(self.view(), self.key(), ttl_ahead(self._clock, ahead))

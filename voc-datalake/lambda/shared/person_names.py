"""The names of the people who decided a knowledge pack or tenets version (the KB-1 P3), read at answer time.

The knowledge and tenets stores keep only a person's sub (``approved_by``, ``decided_by``): this module resolves a
sub to the name the user pool holds now (its ``name``, else ``given_name`` and ``family_name``, else the address:
shared/workspace_members.py ``account_by_sub``) for the routes' answers alone. No name is ever written to a store,
so an erasure has nothing new to remove: a deleted account resolves to no name in a new answer (at most
``TTL_SECONDS`` after the delete, the per-container cache's life), and the screen shows the sub.

Bounds, so a slow or throttling pool never holds an answer up long: one ``ListUsers`` per distinct person not cached,
at most ``MAX_NAMES`` people an answer (the rest show their sub), at most ``MAX_CACHED`` kept per container; each call
on a client of its own with short timeouts and no retry (``LOOKUP_CONFIG``: at most ``CALL_SECONDS``), started only
while it can end within ``BUDGET_SECONDS`` of the answer's first, so an answer spends about that asking at most (the
people not asked show their sub; not a hard wall: the connect timeout is per address tried and name resolution has
none, so a broken network can take longer for the one call in flight). Any failed look-up ends the answer's asking
and pauses every look-up of the container for ``PAUSE_SECONDS`` (kept names are still answered); it never fails the
answer, the client's own creation included (and the routes catch anything else, ``_named``), and is said in a warning
that names no one (subs identify people).
"""
from __future__ import annotations

import os
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from functools import cache
from typing import Any, Final

from botocore.config import Config
from botocore.exceptions import BotoCoreError

from shared.logging import logger
from shared.workspace_members import account_by_sub

#: How long a name read is kept (seconds): a renamed or deleted person shows as they are now within it.
TTL_SECONDS: Final = 300
#: The most people one answer names (a pack's or a connection's decisions are a handful of administrators).
MAX_NAMES: Final = 20
#: The most people a container keeps (oldest read dropped first).
MAX_CACHED: Final = 200
#: The look-up client's own settings: a call that cannot answer quickly is a failed look-up, never a retried one.
LOOKUP_CONFIG: Final = Config(connect_timeout=1, read_timeout=1, retries={'max_attempts': 1, 'mode': 'standard'})
#: How long one call takes at most on a working network (seconds): its connect and read timeouts.
CALL_SECONDS: Final = 2.0
#: The most time one answer spends asking (seconds): a call starts only while it can end within it, so the people not
#: asked by then show their sub.
BUDGET_SECONDS: Final = 3.0
#: After a failed look-up the container asks nobody for this long (seconds), so a throttled pool is not asked again
#: by every answer (it is shared with the users page, the members page and the project picker).
PAUSE_SECONDS: Final = 30.0

Lookup = Callable[[str], str | None]


def cognito_lookup(cognito: Any, user_pool_id: str) -> Lookup:
    """A sub's display name in the pool (its name, else its address), or None for no account."""
    def lookup(sub: str) -> str | None:
        account = account_by_sub(cognito, user_pool_id, sub)
        return None if account is None else (account.name or account.email or None)
    return lookup


@dataclass
class PersonNames:
    """Subs to names through ``lookup``, kept ``ttl`` seconds by ``clock``."""

    lookup: Lookup
    clock: Callable[[], float] = time.monotonic
    ttl: float = TTL_SECONDS
    cached: dict[str, tuple[float, str | None]] = field(default_factory=dict)
    #: Until when (``clock``) nobody is asked, after a failed look-up.
    paused_until: float = float('-inf')

    def names(self, subs: Iterable[str | None]) -> dict[str, str]:
        """The name of each of the first ``MAX_NAMES`` distinct subs that has one: a kept name always; asked while
        no look-up of this answer failed, the pause is over and a call can end within ``BUDGET_SECONDS``."""
        wanted = list(dict.fromkeys(sub for sub in subs if sub))[:MAX_NAMES]
        found: dict[str, str] = {}
        start = self.clock()
        asking = start >= self.paused_until
        for sub in wanted:
            fresh = self._fresh(sub)
            if fresh is not None:
                name = fresh[1]
            elif asking and self.clock() - start + CALL_SECONDS <= BUDGET_SECONDS:
                try:
                    name = self._ask(sub)
                except Exception:  # noqa: BLE001 - an odd answer pauses the asking as an AWS error does
                    logger.warning('Left approver names out: the user pool look-up failed')
                    self.paused_until = self.clock() + PAUSE_SECONDS
                    asking = False
                    continue
            else:
                continue
            if name:
                found[sub] = name
        return found

    def _fresh(self, sub: str) -> tuple[float, str | None] | None:
        hit = self.cached.get(sub)
        return hit if hit is not None and self.clock() - hit[0] < self.ttl else None

    def _ask(self, sub: str) -> str | None:
        name = self.lookup(sub)
        self.cached.pop(sub, None)
        if len(self.cached) >= MAX_CACHED:
            self.cached.pop(next(iter(self.cached)))
        self.cached[sub] = (self.clock(), name)
        return name


_resolver: PersonNames | None = None


@cache
def _client() -> Any:
    """The look-up's own Cognito client (``LOOKUP_CONFIG``), not the shared one with its long timeouts and retries;
    made once per container (a failure to make it is not cached: the next answer tries again)."""
    import boto3
    return boto3.client('cognito-idp', config=LOOKUP_CONFIG)


def _nobody(_sub: str) -> str | None:
    return None


def resolver() -> PersonNames:
    """The container's resolver: the pool ``APPROVER_NAMES_USER_POOL_ID`` names, or none (nobody named) where it is
    not set or its client cannot be made. Its own variable, not ``USER_POOL_ID``: the stack sets it only beside the
    role's ``ListUsers`` grant on that pool (lib/stacks/api-approver-names.ts ``grantApproverNames``), so a function
    without the grant never asks."""
    global _resolver  # (one per container, so its cache lives across answers)
    if _resolver is None:
        pool = os.environ.get('APPROVER_NAMES_USER_POOL_ID', '')
        if not pool:
            _resolver = PersonNames(_nobody)
            return _resolver
        try:
            _resolver = PersonNames(cognito_lookup(_client(), pool))
        except BotoCoreError:
            # (not kept: the next answer tries to make it again)
            logger.warning('Left approver names out: the user pool client could not be made')
            return PersonNames(_nobody)
    return _resolver

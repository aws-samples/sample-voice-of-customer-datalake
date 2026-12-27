"""The actor a stored write names (TENETS.md D4: who or what made it).

An actor is ``{sub, kind}``: ``shared/delete_audit.py`` ``actor_from_event`` tells a person (``user``), an admin, an
agent, an MCP token, a plan step and the system apart. A plan step acts as its approver, so its ``sub`` is the
approver's; the plan that made the write is named by one more field, ``plan_id`` (``plan:{plan_id}``, the step's
principal claim, agents/plan_identity.py), kept only beside ``kind: plan``.

Every stamp that rebuilds an actor from a mapping goes through ``stamped_actor``: the fields this module names are
kept, each bounded, and nothing else reaches a row.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Final

#: Each actor field is cut to this many characters.
MAX_ACTOR_CHARS: Final = 200
#: The kind of a plan step's actor (``actor_from_event``).
PLAN_ACTOR_KIND: Final = 'plan'
#: The field naming the plan behind a plan step's write.
PLAN_ID_FIELD: Final = 'plan_id'
#: A job config's field naming who asked for the job (its route's caller), for the rows the job writes.
REQUESTED_BY_CONFIG: Final = 'requested_by'
_NO_ACTOR: Final = {'sub': '', 'kind': ''}


def _bounded(value: object) -> str:
    """A non-blank string cut to ``MAX_ACTOR_CHARS``, else ''."""
    return value[:MAX_ACTOR_CHARS] if isinstance(value, str) and value.strip() else ''


def stamped_actor(actor: Mapping[str, object], *, fallback: Mapping[str, str]) -> dict[str, str]:
    """``actor``'s ``{sub, kind}`` (``fallback``'s for a missing one) and, for a plan step, its ``plan_id``."""
    stamped = {'sub': _bounded(actor.get('sub')) or fallback['sub'],
               'kind': _bounded(actor.get('kind')) or fallback['kind']}
    plan_id = _bounded(actor.get(PLAN_ID_FIELD))
    if plan_id and stamped['kind'] == PLAN_ACTOR_KIND:
        stamped[PLAN_ID_FIELD] = plan_id
    return stamped


def stored_actor(value: object) -> dict[str, str] | None:
    """The actor a stored job config names (``REQUESTED_BY_CONFIG``), stamped; None for one that names none (a job
    started before its route recorded it)."""
    if not isinstance(value, Mapping):
        return None
    stamped = stamped_actor({str(key): field for key, field in value.items()}, fallback=_NO_ACTOR)
    return stamped if stamped['sub'] and stamped['kind'] else None

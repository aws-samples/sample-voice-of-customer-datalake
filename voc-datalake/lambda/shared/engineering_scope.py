"""The engineering agents' scope (docs/multi-workspace.md "3g3-c"), read once, from one place.

The engineering module keys its data under one scope: ``WS#<scope>#…`` in voc-engineering, ``ws/<scope>/…`` in the
voc-eng-workspace bucket, ``CONNECTIONS#<scope>…``, ``ISSUE_RUN#<scope>`` and ``ISSUE_TRIAGE#<scope>`` in voc-agents,
the runtime's ``ws`` session tag and the board's and bus's ``ws``. It is ``default`` until the migration's cut-over moves
the deployment's data into its default workspace; from then on the stack sets ``ENGINEERING_WORKSPACE`` (``-c
engineeringWorkspace``, lib/utils/engineering-workspace.ts) to that workspace's id on every Lambda, and the runtime hands
it to every agent's session (runtime/interface.py), so everything that names the scope names the id instead.

* ``ENGINEERING_WORKSPACE_ENV`` unset or empty: ``default``, byte for byte the names of before.
* Set: it must be exactly a workspace id (shared/workspace_ids.py ``is_workspace_id``); anything else raises
  ``ValueError`` at this module's import (fail closed: a mistyped scope never writes beside the right one).

``ENGINEERING_SCOPE`` is the one module-level read; every reader takes it from here.

The standard library and shared/workspace_ids.py only (re, through shared/plugin_identity.py): engineering/connectors/
identity.py reads the scope through here, and the agents' images ship this module, those two and shared/__init__.py
beside it (templates/orchestration/images/*/Dockerfile). Nothing here imports ``engineering.*``: the agents' heartbeat
and the Agents API read the scope from here too.
"""
from __future__ import annotations

import os
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Final

from shared.workspace_ids import is_workspace_id

#: The variable the stack sets to the scope's workspace id (only with ``-c engineeringWorkspace``).
ENGINEERING_WORKSPACE_ENV: Final = 'ENGINEERING_WORKSPACE'
#: The scope when the variable is unset or empty: the engineering module's fixed scope of before the cut-over.
DEFAULT_ENGINEERING_SCOPE: Final = 'default'
#: The variable that names voc-eng-workspace, the engineering runs' bucket (its connectors and voc-retention read it).
ENGINEERING_WORKSPACE_BUCKET_ENV: Final = 'ENGINEERING_WORKSPACE_BUCKET'


def engineering_workspace(environ: Mapping[str, str] | None = None) -> str:
    """The scope ``environ`` (default ``os.environ``) names: ``default`` when ``ENGINEERING_WORKSPACE`` is unset or
    empty, else its value, which must be a workspace id (``ValueError`` otherwise, its value never echoed)."""
    value = (os.environ if environ is None else environ).get(ENGINEERING_WORKSPACE_ENV, '')
    if value == '':
        return DEFAULT_ENGINEERING_SCOPE
    if not is_workspace_id(value):
        raise ValueError(f'{ENGINEERING_WORKSPACE_ENV} is set but is not a workspace id (ws_ and 26 Crockford base32 '
                         'characters): unset it for the scope default, or set the default workspace\'s id')
    return value


#: The scope, read once at import from the process's environment: every module that keys engineering data takes this
#: one value (engineering/connectors/identity.py ``WORKSPACE``, agents_store.py, engineering_agent_runs.py, the knowledge
#: routes, the retention lineage), so no two of them can read it apart. A malformed value raises here.
ENGINEERING_SCOPE: Final = engineering_workspace()


# --------------------------------------------------------------------------
# Every workspace's own engineering agents (8.00.00, W4): the scope is the request's or the run's. ``ENGINEERING_SCOPE``
# stays the deployment's own scope (a request or run that names no workspace: ``default``, or, on a deployment whose
# engineering data the migration moved, default's id); a request or run inside a workspace acts in that workspace's
# id, set for the request or invocation with ``use_scope`` and read with ``current_scope``. Every key the engineering
# module builds reads ``current_scope`` at use time (engineering/connectors/identity.py ``workspace``), never at import,
# so a warm container that serves two workspaces never keys one's rows under the other's.
# --------------------------------------------------------------------------

_CURRENT: ContextVar[str | None] = ContextVar('engineering_scope', default=None)


def is_scope(value: object) -> bool:
    """Whether ``value`` spells an engineering scope: ``default`` or a workspace id."""
    return isinstance(value, str) and (value == DEFAULT_ENGINEERING_SCOPE or is_workspace_id(value))


def scope_of(workspace_id: str | None) -> str:
    """The engineering scope of a request or run in ``workspace_id`` (None: the deployment's own scope)."""
    if workspace_id is None:
        return ENGINEERING_SCOPE
    if not is_workspace_id(workspace_id):
        raise ValueError('an engineering scope is a workspace id (ws_ and 26 Crockford base32 characters)')
    return workspace_id


def current_scope() -> str:
    """The scope the running request or invocation acts in: the one ``use_scope`` set, else the deployment's own."""
    value = _CURRENT.get()
    return ENGINEERING_SCOPE if value is None else value


def workspace_id_of_scope(scope: str) -> str | None:
    """The workspace id a scope names, or None for ``default`` (the deployment's rows before any cut-over)."""
    return None if scope == DEFAULT_ENGINEERING_SCOPE else scope


@contextmanager
def use_scope(scope: str) -> Generator[str]:
    """Run the block in ``scope`` (``default`` or a workspace id; ``ValueError`` otherwise), restoring the one before
    on the way out (also on an error), so nothing of one invocation leaks into the next."""
    if not is_scope(scope):
        raise ValueError('an engineering scope is default or a workspace id')
    token = _CURRENT.set(scope)
    try:
        yield scope
    finally:
        _CURRENT.reset(token)


#: The field an engineering request or hand-off carries its scope in (the Agents API to voc-engineering-start, the start
#: and the runtime to the runtime): set by the sender from ``current_scope``, entered by the receiver's handler.
SCOPE_FIELD: Final = 'engineering_scope'


def scoped_request(request: Mapping[str, object]) -> dict[str, object]:
    """``request`` with the current scope in ``SCOPE_FIELD`` when it is not the deployment's own (the receiver runs
    in it: ``scope_of_event``; without the field, in the deployment's own, so a deployment's request is as before)."""
    scope = current_scope()
    return dict(request) if scope == ENGINEERING_SCOPE else {**request, SCOPE_FIELD: scope}


def scope_of_event(event: Mapping[str, object]) -> str:
    """The scope an invocation runs in: its ``SCOPE_FIELD`` (``default`` or a workspace id; ``ValueError`` for anything
    else, fail closed), or the deployment's own when it names none (a sender of before, a schedule)."""
    value = event.get(SCOPE_FIELD)
    if value is None:
        return ENGINEERING_SCOPE
    if not is_scope(value):
        raise ValueError('the event names an engineering scope that is neither default nor a workspace id')
    return str(value)

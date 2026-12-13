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
from collections.abc import Mapping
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

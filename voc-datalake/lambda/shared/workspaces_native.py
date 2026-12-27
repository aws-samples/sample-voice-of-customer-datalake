"""The deployment's workspaces switch, the one place it is read (lib/utils/workspaces-native.ts: with
``-c workspacesNative=true`` every Lambda carries ``PROJECTS_RESOLVE=true``, LOCKSTEP).

Its own module (8.00.00, G32) so that code outside the projects API reads it with nothing else: the projects seam
(shared/project_request_scope.py ``RESOLVE``) and the plugin ingestors (plugins/_shared/base_ingestor.py, which refuse
a run that names no workspace while it is on). Only the standard library: an ingestor's bundle imports it.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Final

#: The variable and its one value (lib/utils/workspaces-native.ts ``PROJECTS_RESOLVE_ENV``, ``PROJECTS_RESOLVE_ON``).
RESOLVE_ENV: Final = 'PROJECTS_RESOLVE'
RESOLVE_ON: Final = 'true'


def resolve_switch(env: Mapping[str, str]) -> bool:
    """Whether ``env`` turns the switch on: ``PROJECTS_RESOLVE`` exactly ``true``; anything else is off."""
    return env.get(RESOLVE_ENV) == RESOLVE_ON


def workspaces_native() -> bool:
    """Whether this deployment is on workspaces (the switch in this Lambda's environment, read at each call)."""
    return resolve_switch(os.environ)

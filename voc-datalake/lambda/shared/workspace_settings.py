"""The key of a workspace's settings row: ``WS#{ws}#SETTINGS#{kind}`` (docs/multi-workspace.md, "Per-workspace
configuration": a workspace kind of settings moves under its workspace; a deployment kind keeps ``SETTINGS#{kind}``).

The one place such a key is built (lambda/shared/test/test_settings_scopes.py holds the deployment-wide keys to the
code and leaves this module out on purpose), always from a workspace the request resolved (shared/request_workspace.py)
and a kind that is a plain name.
"""
from __future__ import annotations

import re
from typing import Final

from shared.workspace_ids import ws_key

__all__ = ['WORKSPACE_SETTINGS_KINDS', 'settings_key']

_KIND: Final = re.compile(r'[a-z_]+')

#: The kinds of settings a workspace keeps in voc-aggregates, ``WS#{ws}#SETTINGS#{kind}`` (written since the config
#: cut-over, 7.08.00, and the brand, resolved-problems and company-context slices): what the workspace's delete sweeps
#: (jobs/workspace_delete/sweeps.py, whose registry lockstep, test/families.py and test/test_registry.py, holds it to
#: every kind the code builds that key for) and, since 7.614.00, what its export holds (jobs/workspace_export/
#: entities.py ``settings``). In-app micro-feedback's settings since 7.66.00 (shared/app_feedback.py); the leadership
#: view's baselines since 7.70.00 (shared/adoption.py). Its AI-model picks since 8.00.00 (shared/model_picks.py, read by
#: every call attributed to it: shared/model_config.py). The design system's (shared/company_context.py
#: ``design_system_key``): its ``config`` row and its references' ``REF#`` rows share the one partition.
WORKSPACE_SETTINGS_KINDS: Final = ('adoption', 'app_feedback', 'brand', 'categories', 'company_context',
                                   'design_system', 'dimensions', 'email_intake', 'model', 'resolved_problems',
                                   'sources')


def settings_key(ws: str, kind: str) -> dict[str, str]:
    """``{'pk': 'WS#{ws}#SETTINGS#{kind}', 'sk': 'config'}``. ValueError for a malformed workspace id or kind."""
    if _KIND.fullmatch(kind) is None:
        raise ValueError('not a settings kind')
    return {'pk': ws_key(ws, f'SETTINGS#{kind}'), 'sk': 'config'}

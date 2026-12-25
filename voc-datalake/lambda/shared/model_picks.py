"""Where a scope's AI-model picks live (docs/multi-workspace.md, "Per-workspace configuration": the ``model`` kind is a
workspace's, over the deployment's default).

A request that names a workspace reads and writes that workspace's picks, ``WS#{ws}#SETTINGS#model`` (built by
shared/workspace_settings.py); one that names none keeps the deployment's row (shared/model_config.py
``MODEL_SETTINGS_PK``), as before. Below a workspace's picks, a surface on Automatic runs the deployment's default:
the pick for all surfaces an older deployment stored in its own row (its pin from before the split, which outranks the
pin made at deploy, ``model_default``), else the pin made at deploy, else the surface's built-in default. A workspace
never reads another workspace's picks, nor the deployment's per-surface picks.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared.model_config import ALLOWED_MODEL_IDS, MODEL_SETTINGS_PK, MODEL_SETTINGS_SK
from shared.workspace_settings import settings_key

__all__ = ['MODEL_KIND', 'deployment_floor', 'picks_key']

#: The settings kind of the picks (shared/workspace_settings.py).
MODEL_KIND: Final = 'model'


def picks_key(ws: str | None) -> dict[str, str]:
    """The picks row of workspace ``ws``, or the deployment's for None. ValueError for a malformed workspace id."""
    if ws is None:
        return {'pk': MODEL_SETTINGS_PK, 'sk': MODEL_SETTINGS_SK}
    return settings_key(ws, MODEL_KIND)


def deployment_floor(deployment_picks: Mapping[str, Any] | None, pinned: object) -> str | None:
    """What a workspace's surface on Automatic runs below the workspace's own picks: the deployment's pick for all
    surfaces (``deployment_picks['model_id']``, an older deployment's pin), else ``pinned`` (the pin made at deploy),
    each only while allowlisted; None when neither is."""
    legacy = (deployment_picks or {}).get('model_id')
    if isinstance(legacy, str) and legacy in ALLOWED_MODEL_IDS:
        return legacy
    return pinned if isinstance(pinned, str) and pinned in ALLOWED_MODEL_IDS else None

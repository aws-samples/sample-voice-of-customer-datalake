"""Where a scope's AI-model picks live (docs/multi-workspace.md, "Per-workspace configuration": the ``model`` kind is a
workspace's, over the deployment's default).

A request that names a workspace reads and writes that workspace's picks, ``WS#{ws}#SETTINGS#model`` (built by
shared/workspace_settings.py); one that names none keeps the deployment's row (shared/model_config.py
``MODEL_SETTINGS_PK``), as before. Below a workspace's picks, a surface on Automatic runs the deployment's default:
the pick for all surfaces an older deployment stored in its own row (its pin from before the split, which outranks the
pin made at deploy, ``model_default``), else the pin made at deploy, else the surface's built-in default. A workspace
never reads another workspace's picks, nor the deployment's per-surface picks.

The key and the floor are shared/model_config.py's, the inference side's, so the AI models page and every call read the
same rows (since 8.00.00 a call attributed to a workspace reads that workspace's picks there).
"""
from __future__ import annotations

from shared.model_config import MODEL_KIND, deployment_floor, picks_key

__all__ = ['MODEL_KIND', 'deployment_floor', 'picks_key']

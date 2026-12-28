"""The two retention scripts M3's counters' rebuild uses (scripts/workspaces/migration_counters.py), typed for pyright
without a change to its configuration (7.603.00: pyrightconfig.json is a sensitive file, which no session edits, so
it gets no ``extraPaths`` entry): scripts/retention/rebuild_aggregates.py (the counters' own rebuild) and the paged
Scan it reads with, scripts/operator_common.py's ``scan_all``.

At run time both are imported by name after scripts/retention/, beside this folder, is put on ``sys.path``, as the
scripts there import each other. For pyright the same files are read under ``TYPE_CHECKING`` as
``scripts.retention.*`` (a namespace package it resolves from voc-datalake/, its root), so every name keeps its own
type (no stub to drift, no ``ignore``). At run time the rebuild takes the modules this one imported: a test that
replaces one of their functions replaces it for the rebuild too."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Final

#: scripts/retention/, beside this folder.
RETENTION: Final = Path(__file__).resolve().parents[1] / 'retention'

if TYPE_CHECKING:
    from scripts.operator_common import scan_all
    from scripts.retention import rebuild_aggregates as rebuild
else:
    if str(RETENTION) not in sys.path:
        sys.path.insert(0, str(RETENTION))
    import rebuild_aggregates as rebuild

    from operator_common import scan_all

__all__ = ['RETENTION', 'rebuild', 'scan_all']

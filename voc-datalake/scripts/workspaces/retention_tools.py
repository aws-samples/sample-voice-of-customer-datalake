"""The two retention scripts M3's counters' rebuild uses (scripts/workspaces/migration_counters.py), typed for pyright
without its configuration (7.603.00; voc-lead's 22:27 of 12-15: pyrightconfig.json is a sensitive file, so no
``extraPaths`` entry): scripts/retention/rebuild_aggregates.py (the counters' own rebuild) and retention_common.py's
``scan_all``.

At run time both are loaded by path, from scripts/retention/, beside this folder, as the scripts there load each
other. For pyright the same modules are read under ``TYPE_CHECKING`` by their path from voc-datalake/
(``scripts.retention``, a namespace package it resolves from its root), so every name keeps its own type (no stub
to drift, no ``ignore``). The modules are the same objects either way: a test that replaces one of their functions
replaces it for the rebuild too."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Final

#: scripts/retention/, beside this folder.
RETENTION: Final = Path(__file__).resolve().parents[1] / 'retention'

if TYPE_CHECKING:
    from scripts.retention import rebuild_aggregates as rebuild
    from scripts.retention.retention_common import scan_all
else:
    if str(RETENTION) not in sys.path:
        sys.path.insert(0, str(RETENTION))
    import rebuild_aggregates as rebuild
    from retention_common import scan_all

__all__ = ['RETENTION', 'rebuild', 'scan_all']

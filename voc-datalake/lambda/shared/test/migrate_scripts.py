"""Helpers for the tests of the migration's operator scripts (scripts/workspaces/migrate_copy.py and the scripts it
loads): load a script by path for one test module, and read a table's rows by key."""
from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

from shared.test.repo_paths import load_module_from_path

#: The modules loading migrate_copy.py brings in by name (it loads migrate_default.py, which loads S0's script, its
#: backfill and the projects handler), removed again after the test module unless they were there before.
LOADED_BY_MIGRATE_COPY: tuple[str, ...] = (
    'migrate_copy', 'migrate_default', 'switch_projects', 'backfill_review_registries', 'projects_handler')


def loaded_script(name: str, path: Path, brings: tuple[str, ...]) -> Iterator[ModuleType]:
    """The script at ``path`` loaded as ``name``, for a module-scoped fixture to yield from; afterwards the module
    table and ``sys.path`` are as they were (each of ``brings`` removed unless it was loaded before)."""
    saved = list(sys.path)
    before = {module for module in brings if module in sys.modules}
    module = load_module_from_path(name, path)
    try:
        yield module
    finally:
        for loaded in brings:
            if loaded not in before:
                sys.modules.pop(loaded, None)
        sys.path[:] = saved


def rows_by_key(table: Any) -> dict[tuple[str, str], dict[str, Any]]:
    """Every row of a ``pk`` + ``sk`` table (one Scan: the tests' tables are small), by its key."""
    return {(item['pk'], item['sk']): item for item in table.scan()['Items']}

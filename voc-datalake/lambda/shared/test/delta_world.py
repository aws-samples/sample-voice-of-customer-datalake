"""The world of M3's delta-gone tests: every table the step walks, built from the script itself, so a copy step's new
table is in every delta test's world at once (a train's landing fix had to add one table to three worlds by hand).
Its own module, so only the tests that build such a world read it."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from types import ModuleType
from typing import Any


def delta_tables(script: ModuleType, seeded: Mapping[str, Iterable[Mapping[str, Any]]] | None = None, *,
                 optional: bool = False) -> dict[str, list[dict[str, Any]]]:
    """Every table M3's delta-gone step walks (migrate_copy.py ``gone_tables``) but voc-aggregates, which
    shared/test/migrate_scripts.py ``copy_deployment`` makes itself, and except the tables a deployment may leave out
    (migrate_default.py ``OPTIONAL_FAMILY_TABLES``: voc-engineering, absent under -c engineeringAgents=false), unless ``optional``: so the
    walk's skip of a table not deployed stays tested. ``seeded``'s rows in their own tables, every other one empty.
    A seeded table the world does not hold is a mistake in the test (ValueError)."""
    left_out = {'voc-aggregates', *(() if optional else script.m1.OPTIONAL_FAMILY_TABLES)}
    walked = [table for table in script.gone_tables() if table not in left_out]
    extra = set(seeded or {}) - set(walked)
    if extra:
        raise ValueError(f'not walked by delta-gone: {sorted(extra)}')
    return {table: [dict(row) for row in (seeded or {}).get(table, ())] for table in walked}

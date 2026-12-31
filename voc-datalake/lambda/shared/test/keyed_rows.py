"""A moto table's rows by key, for the operator scripts' specs (the backfills) that check what a run wrote."""
from __future__ import annotations

from typing import Any


def rows_by_key(table: Any) -> dict[tuple[str, str], dict]:
    """Every row of ``table`` (a scan), keyed ``(pk, sk)``."""
    return {(row['pk'], row['sk']): row for row in table.scan()['Items']}

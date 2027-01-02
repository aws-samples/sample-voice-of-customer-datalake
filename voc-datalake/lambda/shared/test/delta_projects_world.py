"""What the review links' and the projects' delta-gone tests share: a world's rows taken out of the deployment, the
step run in a freeze's pass, a family's tombstones, and a store whose project reads live again after the walk."""
from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from typing import Any

from shared.test.migrate_scripts import rows_by_key, run_copy_step


def gone(dep: Any, *keys: dict[str, str]) -> None:
    """Each of ``keys`` deleted from the deployment's voc-projects."""
    for key in keys:
        dep.projects.delete_item(Key=key)


def delta(script: Any, store: Any, holder: str, freeze: str) -> dict[str, Any]:
    """M3's delta-gone step, applied, in the pass of the freeze at ``freeze``."""
    return run_copy_step(script, 'delta-gone', dataclasses.replace(store, delta=freeze), holder)


def tombstones(dep: Any, family: str) -> list[dict[str, Any]]:
    """The delta's tombstones of ``family`` in default's control partition."""
    return [row for (pk, sk), row in rows_by_key(dep.workspaces).items()
            if (pk, str(sk).rsplit('#', 1)[0]) == (f'WS#{dep.ws}', f'MIGRATION#tombstone#{family}')]


def live_again(store: Any, meta: dict[str, str], status: str = 'active') -> Any:
    """``store`` whose reads of the project's ``meta`` answer the deployment's row the first time (the judging walk's
    read) and, from then on, the same row in ``status`` (by default live: a restore by hand before the apply)."""
    reads: list[int] = []

    def read_source(table: str, key: Any) -> Any:
        row = store.read_source(table, key)
        if key != meta:
            return row
        reads.append(1)
        return row if len(reads) == 1 else {**dict(row or {}), 'status': status}

    return dataclasses.replace(store, read_source=read_source)


def met_first(store: Any, first: Callable[[Mapping[str, Any]], bool]) -> Any:
    """``store`` whose scan of default answers each page's rows that ``first`` picks before the others, so a test
    meets them first whatever moto's order."""
    def scan_default(table: str, ws: str, cursor: Any) -> Any:
        items, after = store.scan_default(table, ws, cursor)
        return sorted(items, key=lambda item: not first(item)), after

    return dataclasses.replace(store, scan_default=scan_default)


def logging_deletes(store: Any, log: list[Any], entry: Callable[[Mapping[str, Any]], Any]) -> Any:
    """``store`` whose every delete of a copy row is logged first, as ``entry`` names it."""
    def delete_copy(table: str, copy: Any) -> bool:
        log.append(entry(copy))
        return store.delete_copy(table, copy)

    return dataclasses.replace(store, delete_copy=delete_copy)

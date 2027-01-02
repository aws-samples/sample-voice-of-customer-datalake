"""The engineering module's rows as the workspace export and hard delete suites seed them (docs/multi-workspace.md
3g3-c parts 3 and 4): one row of each kind voc-engineering keeps under a scope, and the moto names of its table and of
voc-eng-workspace."""
from __future__ import annotations

from typing import Any, Final

ENGINEERING_TABLE: Final = 'test-engineering'
ENGINEERING_BUCKET: Final = 'test-eng-workspace'
RUN: Final = '01JD0000000000000000000001'


def engineering_rows_of(scope: str) -> list[dict[str, Any]]:
    """A row of each kind the engineering module keeps under ``scope`` (core-stack.ts' layout of voc-engineering)."""
    return [{'pk': pk, 'sk': sk, 'body': f'kept by {scope}'} for pk, sk in (
        (f'WS#{scope}#RUN#{RUN}', 'META'), (f'WS#{scope}#RUN#{RUN}', 'MSG#00000001'),
        (f'WS#{scope}#RUN#{RUN}', 'TASK#t1'), (f'WS#{scope}#RUNLIST#2026-11', f'2026-11-20T09:00:00#{RUN}'),
        (f'WS#{scope}#REPO#conn-1', 'KPACK#style'), (f'WS#{scope}#AMEM#PERSON#sub-ada', 'MEM#m1'),
        (f'WS#{scope}#SPEND#2026-11', 'TOTAL'))]


def row_keys(rows: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """Each row's ``(pk, sk)``, sorted."""
    return sorted((row['pk'], row['sk']) for row in rows)

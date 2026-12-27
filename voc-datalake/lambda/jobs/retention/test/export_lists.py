"""Test support (8.00.00, G81): the workspaces a run noted for the ``exports`` phase, read back from its list's rows
(jobs/retention/run_lists.py), in the list's order."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from jobs.retention import exports
from jobs.retention.run_lists import MAX_PAGE, RunList


def noted_workspaces(aggregates: Any, run: Mapping[str, Any]) -> list[str]:
    """Every workspace in ``run``'s exports list, cleared or not."""
    listing = RunList.of(run, aggregates, exports.EXPORTS_LIST)
    members: list[str] = []
    more = True
    while more:
        page, more = listing.page(members[-1] if members else None, MAX_PAGE)
        members.extend(page)
        more = more and bool(page)
    return members

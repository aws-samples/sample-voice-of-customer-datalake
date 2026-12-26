"""A run's board and its published reports, over one DynamoDB client and table.

The run views (``engineering/views.py``) and the report builder (``engineering/reports/handler.py``) each read both;
they build them here, once, so the two are never wired differently.
"""
from __future__ import annotations

from typing import Any

from engineering.board.store import BoardStore
from engineering.bus.publish import new_event_id
from engineering.reports.store import ReportStore
from engineering.workspace.store import WorkspaceStore


class RunStores:
    def __init__(self, client: Any, table: str, workspace: WorkspaceStore) -> None:
        """``client`` is a low-level DynamoDB client; the stores share it."""
        self.client, self.table = client, table
        self.board_store = BoardStore(client, table, new_id=new_event_id)
        self.report_store = ReportStore(client, table, workspace)

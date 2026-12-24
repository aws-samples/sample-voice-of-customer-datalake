"""A workspace's hard delete and its inbox (E1; jobs/workspace_delete/sweeps.py): its caps and counters are swept with
its settings; its claim of its slug (``EMAIL_INBOX#{slug}`` in voc-aggregates) stays, as its slug guard does (the slug
is never a workspace's again, and the claim routes nowhere once the workspace is not active), so the job has no stage
and no grant for it.
"""
from __future__ import annotations

from unittest.mock import MagicMock

from jobs.workspace_delete import sweeps
from shared import email_intake_settings as inbox
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def test_the_completed_deletes_record_names_the_kept_claim():
    from jobs.workspace_delete.handler import KEPT
    assert 'EMAIL_INBOX#{slug}' in KEPT['inbox_claim']


def test_the_inboxs_caps_and_counters_are_swept_with_the_settings():
    ctx = MagicMock()
    ctx.scope = WorkspaceScope(WS)
    partitions = set(sweeps._settings(ctx))
    assert inbox.workspace_config_key(WS)['pk'] in partitions
    assert inbox.workspace_stats_key(WS, '2026-12-04')['pk'] in partitions

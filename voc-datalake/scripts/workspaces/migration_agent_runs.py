"""3g3-r1, the agents' runs (docs/multi-workspace.md, the row families' "Agents and workflows"): the rules of the
``agent-runs`` copy step that the generic engine (migration_copy.py) does not hold. The step is
scripts/workspaces/migrate_copy.py's; this module holds the decisions.

- **The rows** (voc-agents, the family ``agent_runs``; shared/agents_store.py): a run's own row, in its agent's
  partition (``AGENT#{agent}`` / ``RUN#{run}``, ``run_key``), and its journal (``RUN#{run}`` / ``EVT#{seq:08d}``,
  ``append_event``). Each moves under default's prefix, every attribute as it is: default's copies are the runs'
  history, which default's members read on the agent's page.
- **Registered before the rows** (migration_copy.py ``_runs_listing``): default's hard delete reaches a run's journal
  only through ``WS#{d}#AGENT_REGISTRY`` / ``RUN#{run}`` (jobs/workspace_delete/sweeps.py ``_AGENT_REGISTRY_KINDS``),
  so each is registered before any of its rows is written; a run's own row goes with its agent's partition, which
  is registered as the agent's.
- **Only a finished run is copied** (``runs_item``): a run queued or running, or one still in the active listing
  (``gsi1pk`` ``RUNS_ACTIVE``), refuses the step (``active_run``): quiescence waits for the runs (M1's quiet check,
  ``agent_runs_active``), and this is the step's own check, as the agents step's is. A run never moves mid-run.
- **Refused before any write** (``runs_item``, in the dry run too): an id not shaped like one (``malformed_id``: the
  delete drops such a registry row and reaches nothing), a row form the family does not have (``unknown_run_row``),
  a journal row carrying a listing index (``unknown_listing_index``: no journal row is listed), and a run's row whose
  status is none of the store's (``unknown_run_status``).
- **What it is not:** no run starts in default yet (3g3-r2), and the runs are not in default's export yet (its
  manifest counts and names them: jobs/workspace_export/agents.py).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, as migration_copy.py puts it

import migration_copy as copier

from shared.agent_ids import AGENT_ID_RE, RUN_ID_RE
from shared.agents_store import ACTIVE_RUN_STATUSES, TERMINAL_RUN_STATUSES

__all__ = ['ACTIVE_RUN', 'FAMILY', 'MALFORMED_ID', 'UNKNOWN_LISTING_INDEX', 'UNKNOWN_RUN_ROW', 'UNKNOWN_RUN_STATUS',
           'runs_item']

FAMILY: Final = 'agent_runs'
AGENT_PREFIX: Final = 'AGENT#'
RUN_PREFIX: Final = 'RUN#'
#: A journal row's sort key: ``EVT#`` and its sequence, eight digits (shared/agents_store.py ``append_event``).
EVENT_SK: Final = re.compile(r'EVT#\d{8}')
MALFORMED_ID: Final = 'malformed_id'
UNKNOWN_RUN_ROW: Final = 'unknown_run_row'
UNKNOWN_LISTING_INDEX: Final = 'unknown_listing_index'
UNKNOWN_RUN_STATUS: Final = 'unknown_run_status'
ACTIVE_RUN: Final = 'active_run'


def _refused(reason: str) -> copier.ItemRefused:
    """A row the agent-runs step will not copy: the engine's own ItemRefused for the family (``agent_runs``), which
    migrate_copy.py ``REFUSALS`` names first, with its ``reason``."""
    return copier.ItemRefused(FAMILY, reason)


def runs_item(item: dict[str, Any]) -> dict[str, Any]:
    """A copied run's row or journal row (the keys' rewrite done; the source's keys in ``migrated_from``), as it is;
    Refused for whatever the copy cannot take (the module docstring)."""
    source = item[copier.MIGRATED_FROM]
    pk, sk = str(source['pk']), str(source['sk'])
    if pk.startswith(RUN_PREFIX):
        return _journal_row(item, pk, sk)
    if pk.startswith(AGENT_PREFIX) and sk.startswith(RUN_PREFIX):
        return _run_row(item, pk, sk)
    raise _refused(UNKNOWN_RUN_ROW)


def _journal_row(item: dict[str, Any], pk: str, sk: str) -> dict[str, Any]:
    """A journal row: its run's id shaped as one, an ``EVT#`` row, no listing index."""
    if not RUN_ID_RE.fullmatch(pk.removeprefix(RUN_PREFIX)):
        raise _refused(MALFORMED_ID)
    if not EVENT_SK.fullmatch(sk):
        raise _refused(UNKNOWN_RUN_ROW)
    if 'gsi1pk' in item:
        raise _refused(UNKNOWN_LISTING_INDEX)
    return item


def _run_row(item: dict[str, Any], pk: str, sk: str) -> dict[str, Any]:
    """A run's own row: both ids shaped as theirs, a finished run (no active listing, a terminal status)."""
    if not (AGENT_ID_RE.fullmatch(pk.removeprefix(AGENT_PREFIX)) and RUN_ID_RE.fullmatch(sk.removeprefix(RUN_PREFIX))):
        raise _refused(MALFORMED_ID)
    status = item.get('status')
    if 'gsi1pk' in item or status in ACTIVE_RUN_STATUSES:
        raise _refused(ACTIVE_RUN)
    if status not in TERMINAL_RUN_STATUSES:
        raise _refused(UNKNOWN_RUN_STATUS)
    return item

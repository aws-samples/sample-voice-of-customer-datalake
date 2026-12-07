"""3h-M2, the agents and workflows (docs/multi-workspace.md, the row families' "Agents and workflows"): the rules of the
``agents`` copy step that the generic engine (migration_copy.py) does not hold. The step is
scripts/workspaces/migrate_copy.py's; this module holds the decisions, every store injected.

- **The rows** (voc-agents, the family ``agents``): an agent's ``AGENT#{id}`` / ``META`` (its listing index's
  ``gsi1pk`` ``AGENTS``) and its pause and resume history ``LOG#…``; a stored workflow's ``WORKFLOW#{id}`` /
  ``CURRENT`` (``gsi1pk`` ``WORKFLOWS``) and its ``REV#…`` revisions (shared/agents_store.py). Each moves under
  default's prefix, its listing index's partition too (the engine's rewrite), every other attribute as it is. An
  agent's runs (``RUN#`` rows, the run journals) are another family, ``agent_runs``, a blocker until 3g3-r.
- **Registered before the rows** (migration_copy.py ``_agents_listing``): default's hard delete and export reach an
  agent's or a workflow's partition only through ``WS#{d}#AGENT_REGISTRY`` / ``AGENT#{id}`` or ``WORKFLOW#{id}``
  (jobs/workspace_delete/sweeps.py, jobs/workspace_export/agents.py), so each is registered before any of its rows is
  written, as agents_store.py writes one with its first row.
- **An agent turned on is copied off** (``agents_item``): no run starts in a workspace yet (api/agents_handler.py
  ``_workspace_agent_fields``: a workspace's agent turned on is a 409, its edits merging the stored value), so a copy
  left on would refuse every edit of it in default. It is copied with ``enabled`` false and ``migration_enabled``
  true, which keeps that it was on, for 3g3-r (the runs in a workspace) to turn it back on; a paused one's pause
  ends with it, as turning an agent off ends it, kept in ``migration_paused``. The owners' decision,
  proposed: the other way is ``ENABLED_AGENT`` refusing the step until the operator turns them off.
- **Refused before any write** (``agents_item``, in the dry run too): an id not shaped like one (``malformed_id``: the
  delete drops such a registry row and reaches nothing), a row form the family does not have (``unknown_agent_row``),
  a listing index other than its own (``unknown_listing_index``), an engineering agent or flow (``engineering_agent``,
  ``engineering_flow``: the deployment's until 3g3-c, which a workspace refuses), and an agent with a live run
  (``active_run``: quiescence waits for runs; this is the step's own check).
- **An owner who will not be default's member stops the step** (``owners_are_members``, the step's page guard): an
  agent's runs act as its ``owner_sub``, who must be one of the workspace's members (agents_handler.py
  ``OWNER_NOT_A_MEMBER``): one read per distinct owner on the page, before anything of it is written.
"""
from __future__ import annotations

import re
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, as migration_copy.py puts it

import migration_copy as copier

from shared.agent_ids import AGENT_ID_RE, WORKFLOW_ID_RE
from shared.agents_store import is_engineering_agent
from shared.workflow_schema import SCHEMA_V2, decode_definition

FAMILY: Final = 'agents'
AGENT_PREFIX: Final = 'AGENT#'
WORKFLOW_PREFIX: Final = 'WORKFLOW#'
META_SK: Final = 'META'
LOG_PREFIX: Final = 'LOG#'
CURRENT_SK: Final = 'CURRENT'
REVISION_PREFIX: Final = 'REV#'
#: Each partition's head, the id shape it holds, and its rows: the sort keys that carry the listing index (and its
#: partition) and the prefixes of the ones that carry none.
PARTITIONS: Final[Mapping[str, tuple[re.Pattern[str], str, str, str]]] = {
    AGENT_PREFIX: (AGENT_ID_RE, META_SK, 'AGENTS', LOG_PREFIX),
    WORKFLOW_PREFIX: (WORKFLOW_ID_RE, CURRENT_SK, 'WORKFLOWS', REVISION_PREFIX),
}
MALFORMED_ID: Final = 'malformed_id'
UNKNOWN_AGENT_ROW: Final = 'unknown_agent_row'
UNKNOWN_LISTING_INDEX: Final = 'unknown_listing_index'
ENGINEERING_AGENT: Final = 'engineering_agent'
ENGINEERING_FLOW: Final = 'engineering_flow'
ACTIVE_RUN: Final = 'active_run'
OWNER_NOT_MEMBER: Final = 'owner_not_member'
#: The refusal of an agent turned on, should the owners choose it over copying it off (not used: see the docstring).
ENABLED_AGENT: Final = 'agent_enabled'
#: Kept on a copy whose source was on, for 3g3-r to turn it back on.
MIGRATION_ENABLED: Final = 'migration_enabled'
#: Kept on a copy whose source was paused (when, by whom), for 3g3-r to restore the pause with it.
MIGRATION_PAUSED: Final = 'migration_paused'
#: An agent's pause (shared/agents_store.py ``set_paused``), which a copy turned off does not keep.
PAUSE_FIELDS: Final = ('paused', 'paused_at', 'paused_by')


class Refused(copier.ItemRefused):
    """A row the agents step will not copy: the engine's ItemRefused for the family (``agents``), with its ``reason``,
    named in migrate_copy.py ``REFUSALS`` too, so the step stops on it by name even when this module and the engine
    were loaded apart."""

    def __init__(self, reason: str) -> None:
        super().__init__(FAMILY, reason)


def partition_of(pk: str) -> tuple[str, str] | None:
    """``(head, id)`` of a source partition (``AGENT#{id}``, ``WORKFLOW#{id}``) whose id has its shape, else None."""
    for head, (shape, *_rest) in PARTITIONS.items():
        if pk.startswith(head):
            row_id = pk.removeprefix(head)
            return (head, row_id) if shape.fullmatch(row_id) else None
    return None


def agents_item(item: dict[str, Any]) -> dict[str, Any]:
    """A copied agent or workflow row (the keys' rewrite done; the source's keys in ``migrated_from``), an agent
    turned on copied off; Refused for whatever the copy cannot take (the module docstring)."""
    source = item[copier.MIGRATED_FROM]
    pk, sk = str(source['pk']), str(source['sk'])
    found = partition_of(pk)
    if found is None:
        raise Refused(MALFORMED_ID)
    head, _row_id = found
    _shape, listed_sk, listing, history = PARTITIONS[head]
    ws_prefix = str(item['pk']).removesuffix(pk)
    if sk == listed_sk:
        if item.get('gsi1pk') not in (None, f'{ws_prefix}{listing}'):
            raise Refused(UNKNOWN_LISTING_INDEX)
    elif sk.startswith(history):
        if 'gsi1pk' in item:
            raise Refused(UNKNOWN_LISTING_INDEX)
    else:
        raise Refused(UNKNOWN_AGENT_ROW)
    if head == WORKFLOW_PREFIX:
        if (decode_definition(item.get('definition')) or {}).get('schema') == SCHEMA_V2:
            raise Refused(ENGINEERING_FLOW)
        return item
    if sk != META_SK:
        return item
    if is_engineering_agent(item):
        raise Refused(ENGINEERING_AGENT)
    if item.get('active_run_id'):
        raise Refused(ACTIVE_RUN)
    if item.get('enabled') is True:
        return _copied_off(item)
    return item


def _copied_off(item: Mapping[str, Any]) -> dict[str, Any]:
    """An agent turned on, copied off (``migration_enabled`` kept): as turning an agent off ends its pause
    (shared/agents_store.py: a paused agent is always an enabled one), a paused one's pause ends too, kept in
    ``migration_paused`` (when and by whom it was paused) for 3g3-r to restore with it; no history row is written for
    either (the copy's ``migrated_at`` says when it was made so)."""
    copied = {name: value for name, value in item.items() if name not in PAUSE_FIELDS}
    copied.update({'enabled': False, MIGRATION_ENABLED: True})
    if item.get('paused') is True:
        copied['paused'] = False
        copied[MIGRATION_PAUSED] = {'at': item.get('paused_at'), 'by': item.get('paused_by')}
    return copied


def owners_are_members(is_member: Callable[[str, str], bool], ws: str,
                       by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
    """Refused (``owner_not_member``) when a page's agent acts as someone who will not be default's member: its
    ``owner_sub`` (one read per distinct owner on the page, before anything of it is written). An agent naming no
    owner acts as no one and is not checked."""
    owners = {str(row['owner_sub']) for row in by_family.get(FAMILY, ())
              if str(row.get('pk', '')).startswith(AGENT_PREFIX) and row.get('sk') == META_SK
              and isinstance(row.get('owner_sub'), str) and row.get('owner_sub')}
    for sub in sorted(owners):
        if not is_member(ws, sub):
            raise Refused(OWNER_NOT_MEMBER)

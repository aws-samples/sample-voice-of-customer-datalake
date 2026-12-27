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
  ends with it, as turning an agent off ends it, kept in ``migration_paused``. The step's report counts them
  (``agents_disabled``). Taken by voc-eval3 and voc-lead (2026-12-07) over refusing the step until the operator turns
  them off.
- **The engineering agents and flows move with the others** (3g3-c Option A's rest, slice 3a): an engineering
  agent (``engineering`` settings: a connection id, a language, a feedback type, each scope-free, resolved under the
  engineering scope's own connections, which E3 copies) and an engineering flow (``voc-workflow/2``) are default's
  after the cut-over, copied as any agent or workflow (an enabled one off, turned back on by M3's opening, once the
  step 7 deploy makes the scope default's id). Their seed markers (``AGENTSEED#<slug>``) move with them (``seed_item``,
  8.00.00), so default never seeds one of them again, an archived one included.
- **Refused before any write** (``agents_item``, in the dry run too): an id not shaped like one (``malformed_id``: the
  delete drops such a registry row and reaches nothing), a row form the family does not have (``unknown_agent_row``),
  a listing index other than its own (``unknown_listing_index``), and an agent with a live run (``active_run``:
  quiescence waits for runs; this is the step's own check).
- **An owner who will not be default's member stops the step** (``owners_are_members``, the step's page guard): an
  agent's runs act as its ``owner_sub``, who must be one of the workspace's members (agents_handler.py
  ``OWNER_NOT_A_MEMBER``): one read per distinct owner on the page, before anything of it is written.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Final

import migration_copy as copier

from shared.agent_ids import AGENT_ID_RE, WORKFLOW_ID_RE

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
ACTIVE_RUN: Final = 'active_run'
OWNER_NOT_MEMBER: Final = 'owner_not_member'
#: Kept on a copy whose source was on, for 3g3-r to turn it back on; the step's report counts the copies holding it
#: (migration_copy.py ``COUNTED_MARKS``: ``agents_disabled``).
MIGRATION_ENABLED: Final = copier.COUNTED_MARKS[FAMILY][0]
#: Kept on a copy whose source was paused (when, by whom), for 3g3-r to restore the pause with it.
MIGRATION_PAUSED: Final = 'migration_paused'
#: An agent's pause (shared/agents_store.py ``set_paused``), which a copy turned off does not keep.
PAUSE_FIELDS: Final = ('paused', 'paused_at', 'paused_by')


class Refused(copier.FamilyRefused):
    """A row the agents step will not copy (the family ``agents``), named in migrate_copy.py ``REFUSALS``."""

    of = FAMILY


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
    if head == WORKFLOW_PREFIX or sk != META_SK:
        return item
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


#: (8.00.00) The seed markers (shared/agent_seed.py): each tells that its agent was seeded once (or skipped), so a
#: copied marker keeps default's admin's first listing from seeding a second one beside the copied agent, or again
#: after an administrator archived it (an archived engineering agent is not "an active agent of its name", so only its
#: marker stops a reseed). The deployment's ``AGENTSEED`` / ``META`` ("Autonomous Product") becomes default's registry
#: row ``SEED#autonomous-product``, and each engineering agent's ``AGENTSEED#<slug>`` / ``META`` its ``SEED#<slug>``
#: (Issue triage, Bug fixer, Feature builder), each as it stands (its state, its agent's id: the copied agent's, same
#: id); a claim that never settled stays claimable there as here. Create-only as every copy (migration_copy.py
#: ``copy_page``: a rerun finds its own copy and writes nothing). Default's hard delete and export already know these
#: rows: a ``SEED#`` registry row names no partition (jobs/workspace_delete/sweeps.py ``_agent_partitions``) and leaves
#: with the registry, and the export skips it as bookkeeping (jobs/workspace_export/agents.py ``SEED_SK_PREFIX``).
#: LOCKSTEP with lambda/shared/agent_seed.py ``marker_key`` (a workspace's ``SEED#<automation id>``), ``DEFAULT_SEED``
#: and ``ENGINEERING_SEEDS`` (the bundle's ``seed_marker``, templates/orchestration/automations/*.yaml), held by
#: lambda/shared/test/test_migration_keys_lockstep.py.
SEED_FAMILY: Final = 'agent_seed'
DEPLOYMENT_SEED_KEY: Final[Mapping[str, str]] = {'pk': 'AGENTSEED', 'sk': META_SK}
SEED_SK_PREFIX: Final = 'SEED#'
WORKSPACE_SEED_SK: Final = f'{SEED_SK_PREFIX}autonomous-product'
#: The engineering automations whose deployment marker is ``AGENTSEED#<id>`` / ``META``, copied as ``SEED#<id>``.
ENGINEERING_SEED_AUTOMATIONS: Final = ('issue-triage', 'bug-fixer', 'feature-builder')
ENGINEERING_SEED_PREFIX: Final = f'{DEPLOYMENT_SEED_KEY["pk"]}#'
REGISTRY_PART: Final = 'AGENT_REGISTRY'
UNKNOWN_SEED_ROW: Final = 'unknown_seed_row'


class SeedRefused(copier.FamilyRefused):
    """A seed marker the agents step will not copy (the family ``agent_seed``), named in migrate_copy.py
    ``REFUSALS``."""

    of = SEED_FAMILY


def seed_sk(source: Mapping[str, Any]) -> str | None:
    """The registry sort key default holds a deployment marker under (``SEED#autonomous-product`` for ``AGENTSEED``,
    ``SEED#<id>`` for a known engineering automation's ``AGENTSEED#<id>``), the sort key ``META``; None for any other
    row."""
    if source.get('sk') != META_SK:
        return None
    pk = str(source.get('pk', ''))
    if pk == DEPLOYMENT_SEED_KEY['pk']:
        return WORKSPACE_SEED_SK
    automation_id = pk.removeprefix(ENGINEERING_SEED_PREFIX)
    if pk.startswith(ENGINEERING_SEED_PREFIX) and automation_id in ENGINEERING_SEED_AUTOMATIONS:
        return f'{SEED_SK_PREFIX}{automation_id}'
    return None


def seed_item(item: dict[str, Any]) -> dict[str, Any]:
    """A deployment seed marker as default's registry row (``seed_sk``), every other attribute as it is; SeedRefused
    (``unknown_seed_row``, naming the row) for any other row of ``AGENTSEED`` or ``AGENTSEED#…``."""
    source = item[copier.MIGRATED_FROM]
    sk = seed_sk(source)
    if sk is None:
        raise SeedRefused(UNKNOWN_SEED_ROW, row=source)
    ws_prefix = str(item['pk']).removesuffix(str(source['pk']))
    return {**item, 'pk': f'{ws_prefix}{REGISTRY_PART}', 'sk': sk}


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

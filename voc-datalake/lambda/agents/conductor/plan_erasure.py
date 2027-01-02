"""A plan write step re-checked against erasures just before it runs (8.00.00, review retention-04 residual; TENETS.md
D1, D5; docs/assistant-plan-mode.md → "Erasure").

voc-retention's plan walk takes an erased address out of a plan's text and declines a write still waiting for its
approver (jobs/retention/plan_steps.py). A write already approved (``approved_pending_json``) is pinned to its
fingerprint and never rewritten, and a write step reads its arguments from the plan and its earlier steps' outputs,
which the walk may not have reached yet. So ``plan_prepare`` asks, for a write step, whether anything it hands the
runner (the step, the outputs it may use, the approved write) names an address an erasure by email ran on since the
plan was approved (shared/erased_addresses.py: one strongly consistent Query per address, never a Scan). If one does,
the step fails with ``ERASED_WRITE_ERROR`` (no retry: the same write would name the same address) and its dependents
are skipped, as a declined step's are. A read that fails pauses the step on its retry instead (``Unchecked``).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import erased_addresses
from shared.aws import get_dynamodb_resource
from shared.migration_freeze import aware_time
from shared.tables import optional_aggregates_table

__all__ = ['refusal']

ERASED_WRITE_ERROR: Final = 'Not run: the write named a person whose data was erased after the plan was approved.'
UNCHECKED_ERROR: Final = 'Not run: whether the write names a person whose data was erased could not be checked.'
#: What the runner is handed that the write can name (never the approver's claims or the page's window).
CHECKED_FIELDS: Final = ('step', 'resolved', 'think_outputs', 'approved_pending')


@dataclass(frozen=True)
class Refusal:
    """Why a write step does not run, and whether it pauses on its retry (a read that may pass) or fails."""

    error: str
    retry: bool


class Unchecked(Exception):
    """The erased addresses' record could not be read (or the plan's approval time is not one)."""


def names_erased_address(event: Mapping[str, Any], meta: Mapping[str, Any]) -> bool:
    """Whether the plan-step ``event`` names an address erased since the plan (``meta``) was approved (the module
    docstring); False without any address. Unchecked when the record cannot be read."""
    addresses = erased_addresses.addresses_in({name: event.get(name) for name in CHECKED_FIELDS})
    if not addresses:
        return False
    approved_at = aware_time(meta.get('created_at'))   # (a plan is stored when it is approved)
    table = optional_aggregates_table(get_dynamodb_resource)
    if approved_at is None or table is None:
        raise Unchecked
    workspace = meta.get('workspace_id')
    try:
        return erased_addresses.erased_since(table, addresses, approved_at,
                                             workspace if isinstance(workspace, str) and workspace else None)
    except (ClientError, BotoCoreError) as error:
        raise Unchecked from error


def refusal(definition: Mapping[str, Any], event: Mapping[str, Any], meta: Mapping[str, Any]) -> Refusal | None:
    """Why the step must not run, or None: a think step writes nothing, and a write naming no address erased since the
    plan was approved runs."""
    if definition.get('kind') != 'write':
        return None
    try:
        return Refusal(ERASED_WRITE_ERROR, retry=False) if names_erased_address(event, meta) else None
    except Unchecked:
        return Refusal(UNCHECKED_ERROR, retry=True)

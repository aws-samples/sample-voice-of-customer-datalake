"""What the plan conductor knows about a plan at one instant: META, step rows, step definitions.

Shared by ``plan_decide`` (walk the plan) and ``plan_execution`` (run one step) so both read outputs,
dependencies and caps the same way.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

from agents import notices
from shared import agents_store, plan_schema
from shared import plans_store as ps
from shared.e2e_tag import TEST_RUN_KEY, carried_run_id, tag_carried_run
from shared.logging import logger
from shared.plan_schema import ADMIN_ONLY_PACKS, ADMIN_ONLY_WRITE_TOOLS, ADMIN_READ_PACKS, FREE_PLACEHOLDER, PLAN_LIMITS

# Writes that start a background job (their output is a job or execution id): the per-plan jobs cap.
JOB_OUTPUTS: Final = ('job_id', 'execution_id')
# The contract's list (schema.ts JOB_TOOLS), which the validators also count before approval.
JOB_TOOLS: Final = frozenset(plan_schema.JOB_TOOLS)


def _started_a_job(row: Mapping[str, Any], definition: Mapping[str, Any]) -> bool:
    """A job's output, or a done write step of a job tool: a run_agent step answers a run_id, not a job id, and a
    step's outputs keep only the names it declared (write-step.ts ``declaredOutputs``)."""
    outputs = row.get('outputs')
    if isinstance(outputs, dict) and any(name in outputs for name in JOB_OUTPUTS):
        return True
    return row.get('status') == ps.STEP_DONE and write_tool(definition) in JOB_TOOLS


def table() -> Any:
    found = agents_store.get_agents_table()
    if found is None:
        raise RuntimeError('AGENTS_TABLE is not configured')
    return found


@dataclass(frozen=True)
class PlanState:
    meta: dict
    rows: dict[str, dict]           # step id → step row
    definitions: dict[str, dict]    # step id → voc-plan/1 step
    order: list[str]
    now: datetime

    @property
    def plan_id(self) -> str:
        return str(self.meta['plan_id'])

    @property
    def at(self) -> ps.PlanAt:
        """Where the plan's rows are (its META's own key, shared/plans_store.py ``at_of``)."""
        return ps.at_of(self.meta)

    def status(self, step_id: str) -> str:
        return str(self.rows.get(step_id, {}).get('status') or '')

    def after(self, step_id: str) -> list[str]:
        return list(self.definitions.get(step_id, {}).get('after') or [])

    def dependencies_done(self, step_id: str) -> bool:
        return all(self.status(dep) == ps.STEP_DONE for dep in self.after(step_id))

    def outputs(self, *, think: bool) -> dict[str, str]:
        """``{"sN.name": value}`` of every done step (think steps' text apart from ids)."""
        found: dict[str, str] = {}
        for step_id, row in self.rows.items():
            is_think = self.definitions.get(step_id, {}).get('kind') == 'think'
            if row.get('status') != ps.STEP_DONE or is_think != think:
                continue
            outputs = row.get('outputs')
            for name, value in (outputs.items() if isinstance(outputs, dict) else ()):
                found[f'{step_id}.{name}'] = str(value)
        return found

    def jobs_started(self) -> int:
        """The steps that started a background job: a job or execution id, or a done step of a job tool."""
        return sum(1 for step_id, row in self.rows.items() if _started_a_job(row, self.definitions.get(step_id, {})))


def e2e_run(meta: Mapping[str, Any] | None) -> str | None:
    """The e2e run id the plan's approval stored on its META (shared/plans_store.py ``create_plan``), when it still is
    one by the token's rule (shared/e2e_tag.py ``carried_run_id``); None for a plan approved by anyone else."""
    return carried_run_id((meta or {}).get(TEST_RUN_KEY))


def tag_lines(meta: Mapping[str, Any] | None) -> None:
    """The conductor's lines from here on carry the plan's ``test_run`` (its handler's ``with_test_run_tag`` reset it
    for the invocation, which has no User-Agent), so a log sweep drops an e2e plan's lines as it drops its requests'."""
    tag_carried_run(logger, e2e_run(meta))


def load(plan: ps.PlanRef, now: datetime | None = None) -> PlanState | None:
    meta = ps.get_meta(table(), plan)
    tag_lines(meta)
    if meta is None:
        return None
    rows = ps.get_steps(table(), plan)
    return PlanState(
        meta=meta, rows={str(row['step_id']): row for row in rows}, definitions=ps.plan_steps_by_id(meta),
        order=[str(row['step_id']) for row in rows], now=now or agents_store.utc_now(),
    )


def journal(plan: ps.PlanRef, kind: str, summary: str, *, now: datetime, step_id: str | None = None,
            meta: Mapping[str, Any] | None = None, methodology_block: object = None) -> None:
    """One plan journal row for a status change, and the approver's ``runs`` notice (agents/notices.py).

    ``methodology_block``: a finished methodology step's block, stored (bounded) on the row.
    """
    ps.append_event(table(), plan, kind, summary, now=now, step_id=step_id,
                    **({} if methodology_block is None else {'methodology_block': methodology_block}))
    notices.plan_changed(ps.at(plan).plan_id, kind, meta=meta, step_id=step_id)


def _has_free_field(value: object) -> bool:
    if isinstance(value, str):
        return value == FREE_PLACEHOLDER
    if isinstance(value, list):
        return any(_has_free_field(item) for item in value)
    if isinstance(value, dict):
        return any(_has_free_field(item) for item in value.values())
    return False


def write_tool(definition: Mapping[str, Any]) -> str | None:
    write = definition.get('write')
    tool = write.get('tool') if isinstance(write, dict) else None
    return tool if isinstance(tool, str) else None


def uses_model(definition: Mapping[str, Any]) -> bool:
    """A think step, or a write with a ``{{free}}`` field the step agent writes."""
    if definition.get('kind') == 'think':
        return True
    write = definition.get('write')
    return definition.get('kind') == 'write' and isinstance(write, dict) and _has_free_field(write.get('args'))


def needs_admin(definition: Mapping[str, Any]) -> bool:
    """An admin-only pack or write tool: the step may forward ``admins`` (after the re-check)."""
    tool = write_tool(definition)
    return definition.get('pack') in ADMIN_ONLY_PACKS or tool in ADMIN_ONLY_WRITE_TOOLS


def admin_reads(definition: Mapping[str, Any]) -> bool:
    """A think step whose pack has admin-only read tools (``get_source_run`` in ``scrapers``): it runs with
    ``admins`` when the approver still is one (re-checked), as an ordinary chat on that page would."""
    return definition.get('kind') == 'think' and definition.get('pack') in ADMIN_READ_PACKS


def cap_problem(state: PlanState, definition: Mapping[str, Any]) -> str | None:
    """Why the per-plan caps refuse this step now, or None."""
    if uses_model(definition) and int(state.meta.get('model_calls') or 0) >= PLAN_LIMITS['modelCalls']:
        return f"The plan has spent its {PLAN_LIMITS['modelCalls']} model calls."
    tool = write_tool(definition)
    if tool in JOB_TOOLS and state.jobs_started() >= PLAN_LIMITS['jobs']:
        return f"The plan has started its {PLAN_LIMITS['jobs']} background jobs."
    return None

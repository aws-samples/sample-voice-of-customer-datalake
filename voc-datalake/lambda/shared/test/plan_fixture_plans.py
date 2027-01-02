"""The shared ``voc-plan/1`` fixtures (``fixtures/plans/*.json``) as plans, for the Python plan suites."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from shared import plans_store

FIXTURES = Path(__file__).with_name('fixtures') / 'plans'


def fixture_plan(name: str = 'valid-small-non-admin') -> dict:
    """The ``plan`` of one fixture file (a fresh copy each call)."""
    return json.loads((FIXTURES / f'{name}.json').read_text(encoding='utf-8'))['plan']


def active_slots(table: Any, sub: str) -> int:
    """The approver's ``PLANCAP`` counter (the value the create transaction checks)."""
    item = table.get_item(Key=plans_store.cap_key(sub)).get('Item') or {}
    return int(item.get('active') or 0)


def legacy_workspace_plan(table: Any, workspace: str, *, approver: plans_store.Approver, now: datetime,
                          registry: bool = True, plan: dict | None = None) -> str:
    """A plan approved in ``workspace`` before 8.00.00, as the code of the time stored it (review cdk-08 #2): its rows
    at ``PLAN#{id}``, listed on ``PLANS#{sub}``, its META naming the workspace, and (``registry``; a plan approved
    before 7.617.00 has none) its row in the workspace's agents registry. Its id."""
    meta = plans_store.create_plan(table, plan or fixture_plan(), approver=approver, conversation_id=None, now=now)
    plan_id = str(meta['plan_id'])
    table.update_item(Key=plans_store.plan_key(plan_id), UpdateExpression='SET workspace_id = :ws',
                      ExpressionAttributeValues={':ws': workspace})
    # (8.00.00) the code of the time put no row in the deployment's plans registry, which create_plan now does
    table.delete_item(Key=plans_store.deployment_registry_key(plan_id))
    if registry:
        table.put_item(Item=plans_store.registry_row(workspace, plan_id, str(meta['created_at'])))
    return plan_id

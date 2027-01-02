"""Test support for the erasure's walks of the rows that record who did something (VBF-2, 7.498.00): the run
journals, plan mode's approvers and the personas' copiers (test_run_journal_erasure.py, test_plan_approver_erasure.py,
test_persona_copier_erasure.py).

``recorded`` collects every Query, UpdateItem and DeleteItem one table is sent while an erasure runs, and
``granted`` / ``matches`` read what lib/stacks/retention-people-fields.ts (or retention-worker.ts) grants, so each
file holds the calls its walk sends to the lists IAM holds them to.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Final

from jobs.retention.test.test_agent_owner_erasure import _granted_attributes, _top_level
from jobs.retention.test.wire_requests import wire_requests
from shared import plans_store
from shared.test.plan_fixture_plans import fixture_plan

STACKS: Final = Path(__file__).resolve().parents[4] / 'lib' / 'stacks'
RETENTION_WORKER: Final = STACKS / 'retention-worker.ts'
#: The one workspace id the policies' patterns stand for (`WORKSPACE_ID_PATTERN`: `ws_` and 26 characters).
WORKSPACE_PATTERN: Final = '${WORKSPACE_ID_PATTERN}'
#: When the plan specs' plans are approved, cancelled and hidden (test_plan_approver_erasure.py,
#: test_plan_text_erasure.py).
PLANS_AT: Final = datetime(2026, 11, 20, 9, 0, tzinfo=UTC)


def approved_plan(table: Any, sub: str, username: str, workspace: str | None = None, *,
                  plan: dict | None = None) -> plans_store.PlanAt:
    """``plan`` (the fixture plan by default) as ``sub`` approved it at ``PLANS_AT`` (shared/plans_store.py
    ``create_plan``: its META, its steps, a slot of its cap row; in ``workspace``, its registry row too, and since
    8.00.00 its rows in that workspace's layer): where it is."""
    return plans_store.at_of(plans_store.create_plan(
        table, fixture_plan() if plan is None else plan, approver=plans_store.Approver(sub=sub, username=username), conversation_id=None, now=PLANS_AT,
        approval_workspace=workspace))


def granted(constant: str) -> set[str]:
    """The attributes, or partitions, a list of retention-people-fields.ts names (its own, and a list it spreads)."""
    return _granted_attributes(constant)


def _list_body(source: Path, constant: str) -> str:
    """The text between the brackets of ``const {constant} = [...]`` in ``source`` (LookupError: no such list), its
    whole-line ``//`` comments left out (an apostrophe in one, ``a document's``, would pair with the next quote)."""
    found = re.search(rf'const {constant} = \[(.*?)\];', source.read_text(encoding='utf-8'), re.DOTALL)
    if found is None:
        raise LookupError(f'{source.name} names no list {constant}')
    return re.sub(r'^\s*//[^\n]*$', '', found.group(1), flags=re.MULTILINE)


def worker_list(constant: str) -> set[str]:
    """The strings a list of retention-worker.ts names."""
    return set(re.findall(r"'([^']+)'", _list_body(RETENTION_WORKER, constant)))


def partitions(constant: str) -> list[str]:
    """A partition list of retention-people-fields.ts, each pattern as IAM reads it (`*` any characters, the
    workspace id one id's 29 characters, `?` each)."""
    return [value.replace(WORKSPACE_PATTERN, 'ws_' + '?' * 26)
            for value in re.findall(r"[`']([^`']+)[`']", _list_body(STACKS / 'retention-people-fields.ts', constant))]


def matches(key: str, patterns: list[str]) -> bool:
    return any(fnmatchcase(key, pattern) for pattern in patterns)


def named(request: dict[str, Any]) -> set[str]:
    """The top-level attributes a request names (test_agent_owner_erasure.py's reading), with its key's."""
    return {*_top_level(request), *(request.get('Key') or {})}


def partition_of(request: dict[str, Any]) -> str:
    """The partition a Query names (``:p``, shared/ws_repo.py ``partition_query``) or a write's key."""
    key = request.get('Key')
    if key:
        return str(key['pk']['S'])
    return str((request.get('ExpressionAttributeValues') or {}).get(':p', {}).get('S', ''))


def walked(first: dict[str, Any] | None, step: Callable[[dict[str, Any]], dict[str, Any] | None], *,
           cap: int = 80) -> list[dict[str, Any]]:
    """Every part a walk hands on from ``first`` to its end, each given to ``step`` as a hand-over carries it (JSON);
    AssertionError past ``cap`` steps."""
    parts, part = [], first
    for _ in range(cap):
        if part is None:
            return parts
        parts.append(part)
        part = step(json.loads(json.dumps(part)))
    raise AssertionError('the walk did not end')


@contextmanager
def recorded(client: Any, table_name: str) -> Generator[list[tuple[str, dict[str, Any]]]]:
    """Every Query, UpdateItem and DeleteItem sent to ``table_name`` through ``client`` meanwhile, as sent."""
    with wire_requests(client, lambda operation, body: body.get('TableName') == table_name
                       and operation in ('Query', 'UpdateItem', 'DeleteItem')) as sent:
        yield sent

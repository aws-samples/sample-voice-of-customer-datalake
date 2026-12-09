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
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Final

from jobs.retention.test.test_agent_owner_erasure import _granted_attributes, _top_level

STACKS: Final = Path(__file__).resolve().parents[4] / 'lib' / 'stacks'
RETENTION_WORKER: Final = STACKS / 'retention-worker.ts'
#: The one workspace id the policies' patterns stand for (`WORKSPACE_ID_PATTERN`: `ws_` and 26 characters).
WORKSPACE_PATTERN: Final = '${WORKSPACE_ID_PATTERN}'


def granted(constant: str) -> set[str]:
    """The attributes, or partitions, a list of retention-people-fields.ts names (its own, and a list it spreads)."""
    return _granted_attributes(constant)


def _list_body(source: Path, constant: str) -> str:
    """The text between the brackets of ``const {constant} = [...]`` in ``source`` (LookupError: no such list)."""
    found = re.search(rf'const {constant} = \[(.*?)\];', source.read_text(encoding='utf-8'), re.DOTALL)
    if found is None:
        raise LookupError(f'{source.name} names no list {constant}')
    return found.group(1)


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
    sent: list[tuple[str, dict[str, Any]]] = []

    def record(model: Any, params: dict[str, Any], **_kwargs: Any) -> None:
        body = json.loads(params.get('body') or b'{}')
        if body.get('TableName') == table_name and model.name in ('Query', 'UpdateItem', 'DeleteItem'):
            sent.append((model.name, body))

    events = client.meta.events
    events.register('before-call.dynamodb', record)
    try:
        yield sent
    finally:
        events.unregister('before-call.dynamodb', record)

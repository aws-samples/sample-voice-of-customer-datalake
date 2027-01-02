"""Test support for the proposal writer's suites: a fictional run's coach, its failure, its lesson and its scorecard
line, the shared Fixer skill's accepted v1, and a client that records every write it is asked for."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from engineering.agent_memory.model import MemoryInput, Provenance, RunContext, Scope
from engineering.knowledge.store import Actor
from engineering.learning.retrospective import RunRecord, ScoreLine
from engineering.skills.model import MadeWith, Reason
from engineering.skills.store import SHARED, SkillStore, SkillVersion
from engineering.skills.test.fixtures import RUN, SONNET, content

WS = 'default'
CONN = 'conn-harbor'
AT = datetime(2026, 11, 16, tzinfo=UTC)
#: The run's coach, as coach/proposer.py ``coach_actor`` names it.
COACH = Actor(f'coach-{RUN}', 'agent', connection=CONN)
ADMIN = Actor('admin-sub-1', 'person', admin=True)
NO_GO = Reason(RUN, 'no_go', 'The gate caught an untested change.')
MADE = MadeWith(SONNET, 'coach-prompt/1')
CASE = 'slug-cut-bug'
SCOPE = Scope('role', connection=CONN, role='fixer')
RUN_CONTEXT = RunContext(agent=COACH, run_id=RUN, role='fixer')
LESSON = MemoryInput(subject='fixer no go', kind='lesson',
                     statement='A fixer change got a NO-GO from the quality gate before it reached a pull request.',
                     provenance=Provenance(run_id=RUN, task_id='t-slug'), confidence=0.8)
RUN_RECORD = RunRecord(ws=WS, run_id=RUN, connection=CONN, status='done', started_at='2026-11-16T08:00:00Z',
                       ended_at='2026-11-16T09:00:00Z', tasks=(), history={}, agents=())
LINE = ScoreLine('fixer', 'fixer@1', tasks_done=2, tasks_failed=1, attempts=3, cost_usd=Decimal('1.25'), seconds=300)
#: The writes a client is asked for (DynamoDB's low-level names), and each single write's kind.
WRITES = ('put_item', 'update_item', 'transact_write_items', 'delete_item', 'batch_write_item')
KIND_OF = {'put_item': 'Put', 'update_item': 'Update', 'delete_item': 'Delete', 'batch_write_item': 'BatchWrite'}


def seed_run(dynamo: Any, table: str, *, ws: str = WS, run_id: str = RUN, connection: str = CONN,
             names: str = RUN) -> None:
    """The run's own row as runtime/runs.py ``start`` writes it (the attributes the writer reads, and one more): the
    writer refuses a learning write for a run it cannot read there (8.00.00 review)."""
    dynamo.put_item(TableName=table, Item={'pk': {'S': f'WS#{ws}#RUN#{run_id}'}, 'sk': {'S': 'META'},
                                           'run_id': {'S': names}, 'connection': {'S': connection},
                                           'status': {'S': 'active'}})


def shared_v1(client: Any, table: str) -> SkillVersion:
    """The shared Fixer skill's first version, an administrator's, accepted (the Agents API's write, direct here)."""
    store = SkillStore(client, table, now=lambda: AT)
    proposed = store.propose_version(WS, SHARED, 'fixer', content(), proposer=ADMIN,
                                     reason=Reason(comment='The first Fixer skill.'), base=None)
    return store.accept_version(WS, SHARED, 'fixer', proposed.version.version, ADMIN).version


@dataclass
class Recording:
    """A low-level client that records each write it is asked for, by operation, before it makes it."""

    client: Any
    writes: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    def __getattr__(self, name: str) -> Any:
        found = getattr(self.client, name)
        if name not in WRITES:
            return found

        def recorded(**kwargs: Any) -> Any:
            self.writes.append((name, kwargs))
            return found(**kwargs)

        return recorded

    def items(self) -> list[tuple[str, dict[str, Any]]]:
        """Every write, a transaction's items one by one: (``Put`` | ``Update`` | ``Delete`` | ``ConditionCheck`` |
        ``BatchWrite``, its request)."""
        flat: list[tuple[str, dict[str, Any]]] = []
        for name, request in self.writes:
            if name == 'transact_write_items':
                flat += [(kind, body) for entry in request['TransactItems'] for kind, body in entry.items()]
            else:
                flat.append((KIND_OF[name], request))
        return flat

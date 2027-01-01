"""Where the agents' memory puts its log rows (8.00.00, stream A4; engineering/agent_memory/store.py ``_log_key``).

A person's decision on a repository or role memory (an administrator's approval, a forget, a restore) is an audit row
in the scope's own audit partition, ``WS#<ws>#AUDIT#engineering#memory#REPO#<connection>`` (or ``#ROLE#…``): put only
if new, covered by the audit-row guard, the person by their sub alone, so an erasure has nothing in it to rewrite. An
agent's or the platform's log row names no person and stays in the memory's partition, as does any decision on a
person's own memory (their erasure deletes that partition whole, keeping them only as a hash).
"""
from __future__ import annotations

import pytest

from engineering.agent_memory import store as memory_store
from engineering.agent_memory.model import AgentMemoryError, Scope
from engineering.agent_memory.repository import RepositoryEntry
from engineering.agent_memory.store import APPROVED
from engineering.agent_memory.test.test_store import (
    ADMIN,
    DANA,
    DANA_HERE,
    REPO,
    ROLE,
    RUN_A,
    WS,
    World,
    decision_rows,
    learn,
    learned_and_approved,
    lesson,
    scope_rows,
    world,
)
from engineering.board.test.table import TABLE

__all__ = ['world']   # (the fixture, imported for pytest)


def test_the_audit_partitions_are_the_scopes_under_the_engineering_audit():
    assert memory_store._log_pk(WS, REPO) == 'WS#default#AUDIT#engineering#memory#REPO#conn-harbor'
    assert memory_store._log_pk(WS, ROLE) == 'WS#default#AUDIT#engineering#memory#ROLE#conn-harbor#fixer'
    with pytest.raises(AgentMemoryError):
        memory_store._log_pk(WS, DANA_HERE)


@pytest.mark.parametrize('scope', [REPO, ROLE], ids=['repository', 'role'])
def test_an_administrators_decision_is_an_audit_row_naming_them_by_their_sub_alone(world: World,
                                                                                   scope: Scope) -> None:
    memory_id = learned_and_approved(world, scope, lesson(kind='lesson' if scope.kind == 'role' else 'convention'))
    world.store.forget_agent_memory(WS, scope, memory_id, by=ADMIN)
    [approved, forgotten] = decision_rows(world, scope)
    assert (approved['event']['S'], forgotten['event']['S']) == (APPROVED, 'forgotten')
    assert {row['by']['S'] for row in (approved, forgotten)} == {ADMIN.id}
    assert set(approved) == {'pk', 'sk', 'event', 'by', 'by_kind', 'at', 'version'}
    assert approved['sk']['S'] == f'LOG#{memory_id}#000002'
    assert scope_rows(world, scope, 'LOG#') == []   # (nothing of theirs left beside the memory)


def test_an_agents_log_row_and_a_persons_own_memorys_stay_in_the_memorys_partition(world: World) -> None:
    """Dana's approval of what agents learned of her stays in her own partition (deleted whole by her erasure), and no
    audit row is written for it."""
    made = learn(world, DANA_HERE, lesson('Dana wants the migration called out first.', subject='migrations',
                                          kind='preference'))
    world.store.approve_agent_memory(WS, DANA_HERE, made.memory.memory_id, 1, by=DANA)
    assert [row['event']['S'] for row in scope_rows(world, DANA_HERE, 'LOG#')] == [APPROVED]
    assert [row['by']['S'] for row in scope_rows(world, DANA_HERE, 'LOG#')] == [DANA.id]
    assert world.client.scan(TableName=TABLE, FilterExpression='begins_with(pk, :a)',
                             ExpressionAttributeValues={':a': {'S': 'WS#default#AUDIT#'}})['Items'] == []


def test_an_agents_log_row_stays_in_the_memorys_partition(world: World) -> None:
    """A repository memory a run remembers is approved at once by the run's agent: its log row names no person."""
    world.store.remember_repository(WS, REPO.connection, [RepositoryEntry('build', 'npm ci then npm test.')],
                                    run_id=RUN_A, step='remember', commit='a' * 40)
    assert [row['by_kind']['S'] for row in scope_rows(world, REPO, 'LOG#')] == ['agent']
    assert decision_rows(world, REPO) == []

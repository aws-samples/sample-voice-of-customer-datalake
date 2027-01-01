"""(8.00.00, stream A3) The skills' and the Registry cards' log rows in audit partitions of their own.

A skill version's log rows (``LOG#<version>#<event>``: accepted, rejected, rolled back, benchmarked, promoted from)
and a card's (``LOG#<version>#created``) were written in the scope's and the card's own partitions, beside rows that
change (a version's status, the HEAD's counter), so the audit-row guard could not cover them (TENETS.md D4). Since
8.00.00 they go to ``WS#<ws>#AUDIT#engineering#skill#<connection>#<role>`` and ``WS#<ws>#AUDIT#engineering#card#<id>``;
those written before stay where they are (no migration, D1), and the readers read both."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from moto import mock_aws

from engineering.board.test.table import TABLE, create_table
from engineering.knowledge.store import Actor
from engineering.registry.cards import AgentCardStore, check_request
from engineering.registry.test.test_cards import BODY, ROLES, accepted, make
from engineering.skills.model import Reason
from engineering.skills.store import SHARED, SkillRef, SkillStore
from engineering.skills.test.fixtures import content

WS = 'default'
CONN = 'conn-harbor'
ADMIN = Actor('admin-sub-1', 'person', admin=True)
SKILL_PK = f'WS#{WS}#SKILL##fixer'
SKILL_LOG_PK = f'WS#{WS}#AUDIT#engineering#skill##fixer'
CARD_PK = f'WS#{WS}#AGENTCARD#fixer-python'
CARD_LOG_PK = f'WS#{WS}#AUDIT#engineering#card#fixer-python'


@pytest.fixture
def skills() -> Iterator[SkillStore]:
    with mock_aws():
        yield SkillStore(create_table(), TABLE)


def _sort_keys(store: Any, partition: str, prefix: str = 'LOG#') -> list[str]:
    found = store.client.query(TableName=TABLE, KeyConditionExpression='pk = :pk AND begins_with(sk, :p)',
                               ExpressionAttributeValues={':pk': {'S': partition}, ':p': {'S': prefix}})
    return sorted(item['sk']['S'] for item in found['Items'])


def test_a_skills_decisions_are_logged_in_its_audit_partition_never_its_own(skills: SkillStore) -> None:
    accepted(skills)
    rejected = skills.propose_version(WS, SHARED, 'fixer', content(), proposer=ADMIN, base=SkillRef(SHARED, 1),
                                      reason=Reason(comment='Again.'))
    skills.reject_version(WS, SHARED, 'fixer', rejected.version.version, ADMIN, 'Not now.')
    assert _sort_keys(skills, SKILL_LOG_PK) == ['LOG#000001#accepted', 'LOG#000002#rejected']
    assert _sort_keys(skills, SKILL_PK) == []
    assert [(event.version, event.event) for event in skills.events(WS, SHARED, 'fixer', 1, 2)] == [
        (1, 'accepted'), (2, 'rejected')]


def test_a_promotions_source_is_logged_in_the_shared_skills_audit_partition(skills: SkillStore) -> None:
    accepted(skills)
    proposed = skills.propose_version(WS, CONN, 'fixer', content(), proposer=ADMIN, base=SkillRef(SHARED, 1),
                                      reason=Reason(comment='A connection of its own.'))
    skills.accept_version(WS, CONN, 'fixer', proposed.version.version, ADMIN)
    skills.promote_version(WS, 'fixer', SkillRef(CONN, 1), content(), by=ADMIN, base=SkillRef(SHARED, 1),
                           reason=Reason(comment='In general terms.'))
    assert 'LOG#000002#promoted_from' in _sort_keys(skills, SKILL_LOG_PK)
    assert skills.promotion_source(WS, 'fixer', 2, ADMIN) == SkillRef(CONN, 1)


def test_the_log_rows_written_before_are_still_read(skills: SkillStore) -> None:
    """A row written before 8.00.00 in the scope's own partition: read with the new ones, in version order."""
    accepted(skills)
    old = {'version': {'N': '1'}, 'by': {'S': 'earlier-admin'}, 'at': {'S': '2026-11-01T09:00:00+00:00'}}
    skills.client.put_item(TableName=TABLE, Item={'pk': {'S': SKILL_PK}, 'sk': {'S': 'LOG#000001#benchmarked'},
                                                  **old, 'event': {'S': 'benchmarked'}})
    skills.client.put_item(TableName=TABLE, Item={'pk': {'S': SKILL_PK}, 'sk': {'S': 'LOG#000007#promoted_from'},
                                                  **old, 'version': {'N': '7'}, 'event': {'S': 'promoted_from'},
                                                  'source_connection': {'S': CONN}, 'source_version': {'N': '3'}})
    assert [(event.version, event.event, event.by) for event in skills.events(WS, SHARED, 'fixer', 1, 1)] == [
        (1, 'accepted', 'admin-sub'), (1, 'benchmarked', 'earlier-admin')]
    assert skills.promotion_source(WS, 'fixer', 7, ADMIN) == SkillRef(CONN, 3)


def test_a_cards_creation_is_logged_in_its_audit_partition_and_read_with_those_before(skills: SkillStore) -> None:
    skill = accepted(skills)
    cards = AgentCardStore(skills.client, TABLE)
    cards.save(make(check_request(BODY, ROLES), skill), expected_version=0, by='admin-sub')
    assert _sort_keys(skills, CARD_LOG_PK) == ['LOG#000001#created']
    assert _sort_keys(skills, CARD_PK) == []
    skills.client.put_item(TableName=TABLE, Item={'pk': {'S': CARD_PK}, 'sk': {'S': 'LOG#000000#created'},
                                                  'version': {'N': '0'}, 'event': {'S': 'created'},
                                                  'username': {'S': 'earlier'}, 'at': {'S': '2026-11-01'}})
    # (R3A: a row since names its maker by their sub alone, named at answer time; one of before keeps its username)
    assert [(event['version'], event['by'], event['by_sub']) for event in cards.events('fixer-python')] == [
        (1, '', 'admin-sub'), (0, 'earlier', '')]

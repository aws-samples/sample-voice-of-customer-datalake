"""One person's erasure from the agents' memory, a page a step across hand-overs (8.00.00, G74; TENETS.md D5;
engineering/agent_memory/erasure.py ``erase_person_page``, jobs/retention/agent_memory.py).

Before 8.00.00 one person's erasure in one scope was one call (``whole_partition`` of their partition and of each
partition their ``REF#`` rows name, then a delete per row) with no hand-over inside it, so a large memory timed out
every try. Now each step does one bounded page and answers where the next resumes. In moto, the pages forced to one
row each:

- every page carried as JSON resumes where the last stopped: the person's rows are all deleted, the rows naming them
  elsewhere all name one ``erased-…`` id of the run (a confirmation re-keyed), the tombstone and one delete record
  (its counts the person's rows and partitions, as before) are written once, before anything is deleted;
- the store's one-go call does the same;
- the retention phase hands the position over between invocations (a new eraser a step) and finishes the erasure;
- a carried position of the wrong shape fails the job.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key

from engineering.agent_memory import erasure as memory_erasure
from engineering.connectors.identity import DEFAULT_WORKSPACE as ENGINEERING_WORKSPACE
from jobs.retention import agent_memory, runs
from jobs.retention.directory import cognito_directory
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.test_engineering_erasure import ADDRESS, BASIS, ENGINEERING_TABLE, JOB_ID, _account
from shared.delete_audit import AUDIT_PK

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

PERSON: Final = 'b6a3e0c2-4f1d-4b8e-9c2a-7d5e1f0a3b9c'
NOW: Final = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
ACTOR: Final = {'sub': 'sub-admin', 'kind': 'erasure'}
SHARED: Final = (f'WS#{ENGINEERING_WORKSPACE}#AMEM#REPO#conn-1', f'WS#{ENGINEERING_WORKSPACE}#AMEM#ROLE#fixer')


def _rows(eng: Mapping[str, Any], pk: str) -> list[dict[str, Any]]:
    return eng['engineering'].query(KeyConditionExpression=Key('pk').eq(pk), ConsistentRead=True)['Items']


def _seed(eng: Mapping[str, Any], person: str) -> str:
    """The person's own partition (memories and two ``REF#`` rows), and two shared partitions naming them (a memory's
    author, a version's approver, a confirmation of theirs), with another person's row beside them: their own
    partition key."""
    table = eng['engineering']
    own = memory_erasure.person_partition(ENGINEERING_WORKSPACE, person)
    for n in range(4):
        table.put_item(Item={'pk': own, 'sk': f'MEM#m{n}', 'author': person, 'statement': f'Note {n}'})
    for shared in SHARED:
        table.put_item(Item={'pk': own, 'sk': f'REF#{shared}', 'partition': shared})
        table.put_item(Item={'pk': shared, 'sk': 'MEM#s1', 'author': person, 'statement': 'Squash merges'})
        table.put_item(Item={'pk': shared, 'sk': 'MEM#s1#V#2', 'approved_by': person, 'by': 'agent-7'})
        table.put_item(Item={'pk': shared, 'sk': 'MEM#s2', 'author': 'someone-else'})
    table.put_item(Item={'pk': SHARED[0], 'sk': 'CONF#s1#abc', 'source': f'person:{person}', 'at': '2026-12-01'})
    return own


def _paged(eng: Mapping[str, Any], person: str) -> list[dict[str, Any] | None]:
    """Every page of the erasure, each position carried as JSON; the positions handed on."""
    positions: list[dict[str, Any] | None] = []
    position: dict[str, Any] | None = None
    for _step in range(200):
        page = memory_erasure.erase_person_page(eng['client'], ENGINEERING_TABLE, ENGINEERING_WORKSPACE, person,
                                                actor=ACTOR, legal_basis=BASIS, now=NOW, position=position)
        positions.append(page.position)
        if page.position is None:
            return positions
        position = json.loads(json.dumps(page.position))
    raise AssertionError('the erasure did not end')


def _erased(eng: Mapping[str, Any], own: str, person: str) -> None:
    assert _rows(eng, own) == []
    shared = [row for pk in SHARED for row in _rows(eng, pk)]
    assert person not in json.dumps(shared, default=str)
    aliases = {str(row.get('author') or row.get('approved_by') or row.get('source', '').removeprefix('person:'))
               for row in shared if row['sk'] != 'MEM#s2'}
    assert len(aliases) == 1
    assert next(iter(aliases)).startswith('erased-')
    assert [row['author'] for row in shared if row['sk'] == 'MEM#s2'] == ['someone-else'] * 2
    [record] = _rows(eng, AUDIT_PK)
    assert (record['target']['rows'], record['target']['partitions']) == ('6', '2')
    assert len(_rows(eng, memory_erasure.TOMBSTONE_PK)) == 1


def test_one_row_a_page_resumes_every_phase_and_erases_the_person(engineering):
    own = _seed(engineering, PERSON)

    with patch.object(memory_erasure, 'COUNT_PAGE', 2), patch.object(memory_erasure, 'ROW_PAGE', 1):
        positions = _paged(engineering, PERSON)

    assert len(positions) > 10
    phases = [position['phase'] for position in positions if position is not None]
    assert phases.index('count') < phases.index('deidentify') < phases.index('delete')
    assert any(position['from'] is not None for position in positions if position and position['phase'] == 'count')
    _erased(engineering, own, PERSON)


def test_the_store_s_one_go_call_does_the_same(engineering):
    own = _seed(engineering, PERSON)

    with patch.object(memory_erasure, 'ROW_PAGE', 1):
        done = memory_erasure.erase_person_rows(engineering['client'], ENGINEERING_TABLE, ENGINEERING_WORKSPACE,
                                                PERSON, actor=ACTOR, legal_basis=BASIS, now=NOW)

    assert (done.deleted, done.partitions) == (6, 2)
    assert done.deidentified == 5   # (a memory and a version in each shared partition, and the confirmation)
    _erased(engineering, own, PERSON)


def test_the_retention_phase_hands_the_position_over_and_finishes(aws, engineering):
    sub = _account(engineering, ADDRESS)
    own = _seed(engineering, sub)
    run = {**runs.new_run({}, 'erase'), 'field': 'email', 'job_id': JOB_ID, 'legal_basis': BASIS,
           'started_by_sub': 'sub-admin'}
    tables = {'aggregates': aws['aggregates'], 'engineering': engineering['engineering']}
    directory = cognito_directory(engineering['cognito'], engineering['pool'])

    carried: list[dict[str, Any]] = []
    with patch.object(memory_erasure, 'ROW_PAGE', 1):
        cursor = agent_memory.AgentMemoryEraser(run, tables, ADDRESS, directory, client=engineering['client']).step(None)
        for _step in range(200):
            if cursor is None:
                break
            carried.append(cursor)
            # Each step a new invocation: only the cursor is carried.
            eraser = agent_memory.AgentMemoryEraser(run, tables, ADDRESS, directory, client=engineering['client'])
            cursor = eraser.step(json.loads(json.dumps(cursor)))

    assert cursor is None
    assert any(agent_memory.PAGE in part for part in carried)
    _erased(engineering, own, sub)


@pytest.mark.parametrize('position', [
    'count', {'phase': 'count'}, {'phase': 'count', 'from': None, 'rows': -1, 'refs': 0},
    {'phase': 'count', 'from': 'key', 'rows': 0, 'refs': 0}, {'phase': 'count', 'from': None, 'rows': True, 'refs': 0},
    {'phase': 'delete', 'from': None}, {'phase': ['delete']},
    {'phase': 'deidentify', 'alias': 'dana', 'refs_from': None, 'refs_done': False, 'partition': None, 'from': None},
    {'phase': 'deidentify', 'alias': 'erased-0123456789abcdef', 'refs_from': None, 'refs_done': False,
     'partition': 'WS#default#RUN#x', 'from': None},
    {'phase': 'deidentify', 'alias': 'erased-0123456789abcdef', 'refs_from': {'pk': 'x'}, 'refs_done': False,
     'partition': None, 'from': None},
], ids=lambda position: repr(position)[:60])
def test_a_carried_position_of_the_wrong_shape_fails(position):
    with pytest.raises(ValueError, match='agent memory erasure position'):
        memory_erasure.checked_position(position)

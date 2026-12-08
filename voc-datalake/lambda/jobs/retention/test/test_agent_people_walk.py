"""voc-retention: person_fields.py's walk of one scope's agents and workflows, a page a step (VBF-2 part b).

The erasure's own cases, end to end: test_agent_people_fields.py. Here, ``agents_step`` alone, against moto's
voc-agents with its listing index: the agents' listing, then each agent's partition page by page, then the
workflows'; the walk's part after every step (a hand-over may come at any of them), a listing and a partition each
longer than a page; a listing row that names no id is skipped; of a row saved again between its read and its write,
the field that moved is left and the others still go (a decision's nested name too); a decision whose ``by_sub`` alone
names the person; a row deleted meanwhile is not made again; a malformed carried part fails the job.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final
from unittest.mock import patch

import pytest

from jobs.retention import person_fields
from jobs.retention.test import test_agent_people_fields as e2e
from jobs.retention.test.test_agent_people_fields import (
    AGENT,
    CLEARED,
    RUN,
    TEAM_MEMBER,
    USERNAME,
    WORKFLOW,
    _agent_rows,
    _row,
    _workflow_rows,
)
from jobs.retention.test.test_board_ballots import PERSON, STAMP, _run
from shared import agents_store
from shared.ingest_tables import table_view

OTHER: Final = '00000000-0000-4000-8000-000000000002'

#: voc-agents with its listing index (test_agent_people_fields.py's fixture).
agents = e2e.agents


class _Starts:
    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> None:
        self.calls += 1


def _walk(run: dict[str, Any], tables: Mapping[str, Any], starts: _Starts, *, cap: int = 50) -> list[dict[str, Any]]:
    """Every part the walk hands on, from its start to its end (at most ``cap`` steps)."""
    parts, part = [], person_fields.agents_start(tables)
    for _ in range(cap):
        if part is None:
            return parts
        parts.append(part)
        part = person_fields.agents_step(run, tables, None, part, [PERSON], [USERNAME], starts)
    raise AssertionError('the walk did not end')


class TestTheWalk:
    def test_it_lists_the_agents_then_walks_each_then_the_workflows(self, agents):
        _agent_rows(agents, None, PERSON, USERNAME)
        _workflow_rows(agents, None, PERSON, USERNAME)
        run, starts = _run(), _Starts()

        parts = _walk(run, {'agents': agents}, starts)

        assert [(p['listing'], p['ids'], p['listed']) for p in parts] == [
            (0, [], False), (0, [AGENT], True), (0, [], True), (1, [], False), (1, [WORKFLOW], True), (1, [], True)]
        assert run.get(CLEARED) == e2e.SEEDED
        assert starts.calls == 5   # once per row changed: META, LOG, RUN, CURRENT, REV

    def test_a_partition_longer_than_a_page_is_walked_across_steps(self, agents):
        _agent_rows(agents, None, PERSON, USERNAME)
        run = _run()

        with patch.object(person_fields, 'AGENTS_PAGE', 1):
            parts = _walk(run, {'agents': agents}, _Starts())

        assert any(p['at'] is not None for p in parts)   # the agent's partition resumed mid-way
        assert _row(agents, None, 'run').get('requested_by') is None
        assert run.get(CLEARED) == 8   # META 3, LOG 2, RUN 1 and its decision 2

    def test_a_listing_longer_than_a_page_is_walked_across_steps(self, agents):
        second = 'ag_0000000000b2'
        _agent_rows(agents, None, PERSON, USERNAME)
        agents.put_item(Item={'pk': f'AGENT#{second}', 'sk': 'META', 'gsi1pk': 'AGENTS', 'gsi1sk': 'Zeta',
                              'agent_id': second, 'created_by': PERSON})
        run = _run()

        with patch.object(person_fields, 'AGENTS_PAGE', 1):
            parts = _walk(run, {'agents': agents}, _Starts())

        assert any(p['listing'] == 0 and p['from'] is not None for p in parts)   # the listing resumed mid-way
        assert 'created_by' not in agents.get_item(Key={'pk': f'AGENT#{second}', 'sk': 'META'})['Item']
        assert _row(agents, None, 'meta').get('created_by') is None

    def test_a_listing_row_naming_no_id_is_skipped(self, agents):
        agents.put_item(Item={'pk': 'AGENT#not-an-id', 'sk': 'META', 'gsi1pk': 'AGENTS', 'gsi1sk': 'x',
                              'agent_id': 'not-an-id', 'created_by': PERSON})
        run = _run()

        parts = _walk(run, {'agents': agents}, _Starts())

        assert all(p['ids'] == [] for p in parts)
        assert CLEARED not in run

    def test_another_person_s_fields_are_left(self, agents):
        _agent_rows(agents, None, OTHER, 'blake')
        run, starts = _run(), _Starts()

        _walk(run, {'agents': agents}, starts)

        assert _row(agents, None, 'meta')['created_by'] == OTHER
        assert (CLEARED in run, starts.calls) == (False, 0)

    def test_without_voc_agents_there_is_no_walk(self):
        assert person_fields.agents_start({}) is None


class TestARowSavedAgain:
    def test_the_field_that_moved_is_left_and_the_others_still_go(self, agents):
        _agent_rows(agents, None, PERSON, USERNAME)
        stale = dict(_row(agents, None, 'meta'))
        agents.update_item(Key={'pk': stale['pk'], 'sk': 'META'}, UpdateExpression='SET updated_by = :o',
                           ExpressionAttributeValues={':o': OTHER})   # an admin saved it after the walk's read
        run = _run()

        person_fields._clear_agent_row(run, table_view(None, agents), stale, [PERSON], [USERNAME], _Starts())

        meta = _row(agents, None, 'meta')
        assert (meta.get('created_by'), meta['updated_by'], meta.get('paused_by')) == (None, OTHER, TEAM_MEMBER)
        assert run.get(CLEARED) == 2

    def test_a_decision_s_name_that_moved_is_left_and_the_rest_still_go(self, agents):
        _agent_rows(agents, None, PERSON, USERNAME)
        stale = dict(_row(agents, None, 'run'))
        agents.update_item(Key={'pk': stale['pk'], 'sk': stale['sk']}, UpdateExpression='SET decision.by_username = :o',
                           ExpressionAttributeValues={':o': 'blake'})
        run = _run()

        person_fields._clear_agent_row(run, table_view(None, agents), stale, [PERSON], [USERNAME], _Starts())

        row = _row(agents, None, 'run')
        assert row.get('requested_by') is None
        assert row['decision'] == {'decision': 'stop', 'note': 'Done.', 'at': STAMP, 'by_username': 'blake'}
        assert run.get(CLEARED) == 2

    def test_a_decision_whose_sub_alone_names_the_person(self, agents):
        _agent_rows(agents, None, OTHER, 'blake')
        agents.update_item(Key=agents_store.run_key(AGENT, RUN, workspace=None),
                           UpdateExpression='SET decision.by_sub = :p', ExpressionAttributeValues={':p': PERSON})
        run = _run()

        person_fields._clear_agent_row(run, table_view(None, agents), _row(agents, None, 'run'), [PERSON], [USERNAME],
                                       _Starts())

        row = _row(agents, None, 'run')
        assert (row['requested_by'], row['decision'].get('by_sub'), row['decision']['by_username']) == (
            OTHER, None, 'blake')
        assert run.get(CLEARED) == 1

    def test_a_row_deleted_meanwhile_is_not_made_again(self, agents):
        _agent_rows(agents, None, PERSON, USERNAME)
        stale = dict(_row(agents, None, 'meta'))
        agents.delete_item(Key={'pk': stale['pk'], 'sk': 'META'})
        run = _run()

        person_fields._clear_agent_row(run, table_view(None, agents), stale, [PERSON], [USERNAME], _Starts())

        assert 'Item' not in agents.get_item(Key={'pk': stale['pk'], 'sk': 'META'})
        assert CLEARED not in run


BAD_PARTS = [
    None, {}, {'listing': 0},
    {'listing': 2, 'from': None, 'listed': False, 'ids': [], 'at': None},
    {'listing': True, 'from': None, 'listed': False, 'ids': [], 'at': None},
    {'listing': 0, 'from': None, 'listed': 'no', 'ids': [], 'at': None},
    {'listing': 0, 'from': None, 'listed': False, 'ids': [WORKFLOW], 'at': None},
    {'listing': 0, 'from': None, 'listed': False, 'ids': 'x', 'at': None},
    {'listing': 0, 'from': 'x', 'listed': False, 'ids': [], 'at': None},
    {'listing': 0, 'from': None, 'listed': False, 'ids': [], 'at': None, 'extra': 1},
    {'listing': 0, 'from': None, 'listed': False, 'ids': [AGENT], 'at': 'x'},
    {'listing': 0, 'from': None, 'listed': False, 'ids': [AGENT] * (person_fields.AGENTS_PAGE + 1), 'at': None},
]


@pytest.mark.parametrize('bad', BAD_PARTS)
def test_a_malformed_part_fails_the_job(agents, bad):
    with pytest.raises(ValueError, match=r'a carried (agents walk|key) is not'):
        person_fields.agents_step(_run(), {'agents': agents}, None, bad, [PERSON], [USERNAME], _Starts())

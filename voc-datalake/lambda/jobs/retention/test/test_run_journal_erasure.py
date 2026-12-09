"""voc-retention: an erasure by email takes the person's username off a decided run's journal (7.498.00, VBF-2, TENETS.md
D5; jobs/retention/person_fields.py, in board_ballots.py's walk).

A person's decision on a run that needed one is journalled as one line that begins with their username
(shared/agent_run_resume.py ``decided_summary``: "Closed by avery: …", "avery decided: …"), on the run's own journal
partition (``RUN#{run}`` / ``EVT#…``, a workspace's ``WS#{ws}#RUN#{run}``, which the 7.433.00 migration's copies are).
End to end in moto, as test_agent_people_fields.py:

- each decision line of the person's becomes "Team member"'s, the rest of the line kept, on the deployment's run and
  a listed workspace's; counted in ``agent_people_fields_cleared``;
- another person's decision line, another kind of event whose text starts with the same words and the runtime's own
  decision lines are left; a rerun finds nothing;
- the journal is walked a page a step, its place carried in the agents walk's part across a hand-over (JSON); a
  carried journal of the wrong shape fails the job;
- the Query reads the keys, ``kind`` and ``summary`` only and the update writes ``summary`` only, of the journal
  partitions RetentionPeopleFieldsPolicy names (lib/stacks/retention-people-fields.ts).
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

import pytest

from jobs.retention import person_fields
from jobs.retention.test import test_agent_people_fields as people
from jobs.retention.test.people_records_support import (
    granted,
    matches,
    named,
    partition_of,
    partitions,
    recorded,
    walked,
)
from jobs.retention.test.test_agent_people_walk import _Starts
from jobs.retention.test.test_board_ballots import (
    ADDRESS,
    OTHER_ADDRESS,
    PERSON,
    SECOND_JOB,
    STAMP,
    _account,
    _erase,
    _run,
)
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_radar_people_fields import _job
from jobs.retention.test.test_workspace_erasure import WS
from shared import agent_run_resume, agents_store

CLEARED: Final = people.CLEARED
USERNAME: Final = people.USERNAME
RUN: Final = people.RUN

pool = people.pool
agents = people.agents


def _journal_pk(ws: str | None, run: str = RUN) -> str:
    return f'RUN#{run}' if ws is None else f'WS#{ws}#RUN#{run}'


def _event(table: Any, ws: str | None, seq: int, kind: str, summary: str, run: str = RUN) -> None:
    table.put_item(Item={'pk': _journal_pk(ws, run), 'sk': f'EVT#{seq:08d}', 'run_id': run, 'seq': seq, 'at': STAMP,
                         'kind': kind, 'summary': summary, 'role': 'system'})


def _summary(table: Any, ws: str | None, seq: int, run: str = RUN) -> str:
    return table.get_item(Key={'pk': _journal_pk(ws, run), 'sk': f'EVT#{seq:08d}'}, ConsistentRead=True)['Item'][
        'summary']


def _decided(decision: str, username: str, note: str | None) -> str:
    return agent_run_resume.decided_summary({'decision': decision, 'note': note, 'by_username': username})


def _journal(table: Any, ws: str | None, username: str) -> None:
    """A decided run's journal, as the runtime and the decision route write it: queued, a node's line, the decision."""
    _event(table, ws, 1, 'decision', 'Run queued (manual)')
    _event(table, ws, 2, 'node_finished', f'{username} decided: nothing, the reviewer says.')
    _event(table, ws, 3, 'decision', _decided('stop', username, 'Done.'))


def _decided_run(pool: Any, agents: Any, ws: str | None = None) -> str:
    """The person's account, and a run of theirs in ``ws`` they decided, with its journal; their sub."""
    avery = _account(pool, ADDRESS, username=USERNAME)
    people._agent_rows(agents, ws, avery, USERNAME)
    _journal(agents, ws, USERNAME)
    return avery


class TestTheDeploymentsErasure:
    def test_the_person_s_decision_line_names_team_member_the_rest_kept(self, aws, pool, agents, worker_context):
        _decided_run(pool, agents)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert [_summary(agents, None, seq) for seq in (1, 2, 3)] == [
            'Run queued (manual)', f'{USERNAME} decided: nothing, the reviewer says.', 'Closed by Team member: Done.']
        assert _job(aws).get(CLEARED) == len(people.FIELDS['meta'] + people.FIELDS['log'] + people.FIELDS['run']) + 1

    def test_a_resumed_run_s_line_too(self, aws, pool, agents, worker_context):
        avery = _account(pool, ADDRESS, username=USERNAME)
        people._agent_rows(agents, None, avery, USERNAME)
        _event(agents, None, 4, 'decision', _decided('accept', USERNAME, 'Ship it.'))

        _erase(aws, worker_context)

        assert _summary(agents, None, 4) == 'Team member decided: accept and continue — Ship it.'

    def test_a_listed_workspace_s_copy_of_the_journal_is_reached(self, aws, pool, agents, worker_context):
        _list_workspace(aws, WS, 'Acme')
        _decided_run(pool, agents, WS)

        _erase(aws, worker_context)

        assert _summary(agents, WS, 3) == 'Closed by Team member: Done.'

    def test_another_person_s_line_is_left_and_a_rerun_finds_nothing(self, aws, pool, agents, worker_context):
        _decided_run(pool, agents)
        _account(pool, OTHER_ADDRESS, username='blake')
        _event(agents, None, 5, 'decision', _decided('another_round', 'blake', None))
        _erase(aws, worker_context)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert (_summary(agents, None, 3), _summary(agents, None, 5)) == (
            'Closed by Team member: Done.', 'blake decided: one more round')
        assert CLEARED not in _job(aws, SECOND_JOB)

    def test_a_username_that_begins_with_the_person_s_keeps_its_lines(self, aws, pool, agents, worker_context):
        """'avery2' is not 'avery': each lead ends at its colon or its space, so neither line is taken."""
        _decided_run(pool, agents)
        _account(pool, OTHER_ADDRESS, username=f'{USERNAME}2')
        theirs = (_decided('stop', f'{USERNAME}2', 'Mine.'), _decided('accept', f'{USERNAME}2', None))
        for seq, line in enumerate(theirs, start=6):
            _event(agents, None, seq, 'decision', line)

        _erase(aws, worker_context)

        assert (_summary(agents, None, 6), _summary(agents, None, 7)) == theirs
        assert theirs == (f'Closed by {USERNAME}2: Mine.', f'{USERNAME}2 decided: accept and continue')
        assert _summary(agents, None, 3) == 'Closed by Team member: Done.'

    def test_the_journal_s_calls_are_the_ones_iam_grants(self, aws, pool, agents, worker_context):
        _decided_run(pool, agents)

        with recorded(aws['aggregates'].meta.client, people.AGENTS_TABLE) as sent:
            _erase(aws, worker_context)

        journal = [(op, request) for op, request in sent if partition_of(request).startswith('RUN#')]
        assert sorted({op for op, _ in journal}) == ['Query', 'UpdateItem']
        reads, writes = granted('RUN_JOURNAL_ATTRIBUTES'), granted('RUN_JOURNAL_WRITE_ATTRIBUTES')
        for op, request in journal:
            assert matches(partition_of(request), partitions('RUN_JOURNAL_PARTITIONS'))
            assert named(request) <= (reads if op == 'Query' else writes), request
        assert all(request['Select'] == 'SPECIFIC_ATTRIBUTES' for op, request in journal if op == 'Query')
        assert all(request.get('ReturnValues', 'NONE') == 'NONE' for op, request in journal if op == 'UpdateItem')


def _walk(run: dict[str, Any], tables: dict[str, Any]) -> list[dict[str, Any]]:
    """Every part of the deployment's agents walk, each carried as JSON (a hand-over)."""
    return walked(person_fields.agents_start(tables),
                  lambda part: person_fields.agents_step(run, tables, None, part, [PERSON], [USERNAME], _Starts()))


class TestTheWalk:
    def test_a_journal_longer_than_a_page_is_walked_across_steps(self, agents):
        people._agent_rows(agents, None, PERSON, USERNAME)
        _journal(agents, None, USERNAME)
        run = _run()

        with patch.object(person_fields, 'JOURNAL_PAGE', 1):
            parts = _walk(run, {'agents': agents})

        assert any(part.get('journals') for part in parts)   # the journal resumed in a later step
        assert _summary(agents, None, 3) == 'Closed by Team member: Done.'

    def test_a_step_reads_the_first_journal_page_of_a_few_decided_runs_the_others_after(self, agents):
        runs = [f'ar_00000000{n:04x}' for n in range(1, 4)]
        people._agent_rows(agents, None, PERSON, USERNAME)
        for run_id in runs:
            agents.put_item(Item={**agents_store.run_key(people.AGENT, run_id, workspace=None),
                                  'run_id': run_id, 'decision': {'by_username': USERNAME, 'by_sub': PERSON}})
            _event(agents, None, 1, 'decision', _decided('stop', USERNAME, 'Done.'), run=run_id)
        starts = _Starts()
        queried: list[str] = []
        real = person_fields._journal_page

        def counted(*args: Any) -> Any:
            queried.append(args[3])
            return real(*args)

        with patch.object(person_fields, 'JOURNALS_A_STEP', 1), patch.object(person_fields, '_journal_page', counted):
            first = person_fields.agents_step(_run(), {'agents': agents}, None, {
                'listing': 0, 'from': None, 'listed': True, 'ids': [people.AGENT], 'at': None}, [PERSON], [USERNAME],
                starts)
            assert first is not None
            assert (len(queried), [entry['at'] for entry in first['journals']]) == (1, [None] * 3)
            _walk(_run(), {'agents': agents})

        assert [_summary(agents, None, 1, run_id) for run_id in runs] == ['Closed by Team member: Done.'] * 3

    def test_a_run_without_a_decision_has_its_journal_left_unread(self, agents):
        people._agent_rows(agents, None, PERSON, USERNAME)
        agents.update_item(Key={'pk': f'AGENT#{people.AGENT}', 'sk': f'RUN#{RUN}'}, UpdateExpression='REMOVE decision')
        _journal(agents, None, USERNAME)

        _walk(_run(), {'agents': agents})

        assert _summary(agents, None, 3) == f'Closed by {USERNAME}: Done.'


BAD_JOURNALS = ['x', [{'run': 'not-a-run', 'at': {'pk': 'p', 'sk': 's'}}], [{'run': RUN}],
                [{'run': RUN, 'at': 'x'}], [{'run': RUN, 'at': {'pk': 'p'}, 'extra': 1}],
                [{'run': RUN, 'at': {'pk': 'p'}}] * (person_fields.AGENTS_PAGE + 1)]


@pytest.mark.parametrize('bad', BAD_JOURNALS)
def test_a_malformed_carried_journal_fails_the_job(agents, bad):
    part = {'listing': 0, 'from': None, 'listed': True, 'ids': [], 'at': None, 'journals': bad}
    with pytest.raises(ValueError, match=r'a carried (agents walk|key) is not'):
        person_fields.agents_step(_run(), {'agents': agents}, None, part, [PERSON], [USERNAME], _Starts())

"""A goal report's learning sections and the reports a run's end asks for (8.00.00, reports/learning.py,
reports/requests.py): what the agents learned, what improved since the last run, on moto."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest

from engineering.board.model import Task
from engineering.board.test.table import TABLE, engineering_table
from engineering.reports.learning import NO_EARLIER, NOT_WRITTEN, improved, learned
from engineering.reports.render import render_markdown
from engineering.reports.requests import MAX_COMMIT_REPORTS, end_of_run_requests, gate_head, goal_request

WS, CONN = 'default', 'conn-harbor'
EARLIER, RUN = '01JC0000000000000000000000', '01JD0000000000000000000000'
SHA, OTHER = 'a1b2c3d4' * 5, 'f6e5d4c3' * 5


def _score(client: Any, version: str, run_id: str, done: int, failed: int, cost: str) -> None:
    role = version.split('@', 1)[0]
    client.put_item(TableName=TABLE, Item={
        'pk': {'S': f'WS#{WS}#SCORE#{CONN}#{role}#{version}'}, 'sk': {'S': f'RUN#{run_id}'},
        'schema': {'S': 'voc-scorecard/1'}, 'connection': {'S': CONN}, 'role': {'S': role},
        'version': {'S': version}, 'run_id': {'S': run_id}, 'tasks_done': {'N': str(done)},
        'tasks_failed': {'N': str(failed)}, 'needs_human': {'N': '0'}, 'attempts': {'N': str(done + failed)},
        'cost_usd': {'N': cost}})


@pytest.fixture
def client() -> Iterator[Any]:
    with engineering_table() as dynamo:
        yield dynamo


def test_what_the_agents_learned_is_the_runs_learning_loop_outcomes(client: Any) -> None:
    client.put_item(TableName=TABLE, Item={
        'pk': {'S': f'WS#{WS}#RUN#{RUN}'}, 'sk': {'S': 'LEARNED#t-1#1#no_go'}, 'proposed_version': {'N': '4'},
        'coach': {'S': 'proposed'}, 'memory_id': {'S': 'amem_1'}, 'lesson': {'S': 'drafted'}})
    client.put_item(TableName=TABLE, Item={
        'pk': {'S': f'WS#{WS}#RUN#{RUN}'}, 'sk': {'S': 'LEARNED#t-2#1#failed'}, 'proposed_version': {'N': '0'},
        'coach': {'S': 'the fixer role has no skill yet'}, 'memory_id': {'S': ''}, 'lesson': {'S': 'drafted'}})
    assert learned(client, TABLE, WS, RUN) == [
        {'failure': 't-1#1#no_go', 'proposed_version': 4, 'coach': 'proposed', 'memory_id': 'amem_1',
         'lesson': 'drafted'},
        {'failure': 't-2#1#failed', 'proposed_version': None, 'coach': 'the fixer role has no skill yet',
         'memory_id': None, 'lesson': 'drafted'}]


def test_what_improved_compares_a_version_with_the_roles_newest_earlier_run(client: Any) -> None:
    _score(client, 'fixer@1', EARLIER, 1, 1, '1.0')    # (the previous version's run: the version is new)
    _score(client, 'fixer@2', RUN, 2, 0, '0.75')
    _score(client, 'hunter@3', RUN, 1, 0, '0.25')     # (no earlier run of the role)
    rows = improved(client, TABLE, WS, RUN, CONN, [('fixer', 'fixer@2'), ('hunter', 'hunter@3'),
                                                   ('builder', 'builder@1'), ('mapper', 'v3')])
    fixer, hunter, builder = (next(row for row in rows if row['role'] == role) for role in ('fixer', 'hunter', 'builder'))
    assert (fixer['now']['pass_rate'], fixer['before']['pass_rate'], fixer['before']['version']) == (1.0, 0.5, 'fixer@1')
    assert fixer['changed'] == {'tasks_done': 1, 'tasks_failed': -1, 'needs_human': 0, 'attempts': 0,
                                'pass_rate': 0.5, 'cost_usd': '-0.25'}
    assert (hunter['before'], hunter['note']) == (None, NO_EARLIER)
    assert (builder['now'], builder['note']) == (None, NOT_WRITTEN)
    assert 'mapper' not in {row['role'] for row in rows}   # (a label off <role>@<n>: no scorecard partition)


def test_the_same_versions_previous_run_is_the_last_run(client: Any) -> None:
    _score(client, 'fixer@2', EARLIER, 1, 1, '1.0')
    _score(client, 'fixer@2', RUN, 2, 0, '0.75')
    (fixer,) = improved(client, TABLE, WS, RUN, CONN, [('fixer', 'fixer@2')])
    assert (fixer['before']['run_id'], fixer['now']['run_id']) == (EARLIER, RUN)


def test_a_goal_reports_markdown_says_both(client: Any) -> None:
    _score(client, 'fixer@2', RUN, 2, 0, '0.75')
    report = {'level': 'goal', 'subject': RUN, 'version': 1, 'run_id': RUN,
              'run': {'goal': 'g', 'repo': 'r', 'flow': 'f', 'status': 'done'}, 'tasks': {'by_state': {}},
              'cost': {'events': 0, 'microvm_seconds': 0, 'input_tokens': 0, 'output_tokens': 0, 'usd': '0',
                       'budget': None},
              'time': {'started_at': '', 'ended_at': '', 'seconds': None}, 'agents': [],
              'findings': {'total': 0, 'skipped_lines': 0, 'by_severity': {}, 'top': []}, 'flow': None,
              'learned': [{'failure': 't-1#1#no_go', 'proposed_version': 4, 'coach': 'proposed',
                           'memory_id': 'amem_1', 'lesson': 'drafted'}],
              'improved': improved(client, TABLE, WS, RUN, CONN, [('fixer', 'fixer@2')])}
    markdown = render_markdown(report)
    assert '### What the agents learned' in markdown
    assert 'proposed v4' in markdown
    assert '### What improved since the last run' in markdown
    assert '`fixer@2`: 100% passed' in markdown   # (the version as text.cell writes it: a code span)


def _task(task_id: str, role: str, keys: list[str], state: str = 'done',
          updated_at: str = '2026-11-12T09:00:00Z') -> Task:
    return Task(task_id=task_id, role=role, state=state, title=task_id, spec='{}', spec_hash='', depth=0, priority=0,
                attempt=1, result_keys=tuple(keys), updated_at=updated_at)


def _shard(sha: str) -> str:
    return f'ws/default/runs/{RUN}/hunter-1/commits/{sha}/core/attempt-1/shard-0.jsonl'


def _gate(sha: str, attempt: int = 1) -> str:
    return f'ws/default/runs/{RUN}/final-go-2/commits/{sha}/_gate/attempt-{attempt}/record.json'


def test_a_runs_end_asks_for_each_commits_report_its_pull_requests_and_its_goal_report() -> None:
    tasks = [_task('t-1', 'hunter', [_shard(OTHER), _shard(SHA)]),
             _task('t-2', 'final-go', [_gate(OTHER)], updated_at='2026-11-12T09:00:00Z'),
             _task('t-3', 'final-go', [_gate(SHA)], updated_at='2026-11-12T09:10:00Z')]
    assert gate_head(tasks) == SHA   # (the last final go to end)
    assert end_of_run_requests(RUN, tasks, 42) == [
        {'run_id': RUN, 'level': 'commit', 'subject': SHA}, {'run_id': RUN, 'level': 'commit', 'subject': OTHER},
        {'run_id': RUN, 'level': 'pr', 'subject': '42', 'head': SHA}, goal_request(RUN)]


def test_no_pull_request_or_no_gate_record_asks_for_no_pull_request_report() -> None:
    hunt = [_task('t-1', 'hunter', [_shard(SHA)])]
    assert [request['level'] for request in end_of_run_requests(RUN, hunt, 42)] == ['commit', 'goal']
    gated = [*hunt, _task('t-2', 'final-go', [_gate(SHA)])]
    assert [request['level'] for request in end_of_run_requests(RUN, gated, None)] == ['commit', 'goal']
    open_go = [*hunt, _task('t-2', 'final-go', [_gate(SHA)], state='in_progress')]
    assert gate_head(open_go) == ''   # (a final go not ended has no verdict)


def test_a_runs_commit_reports_are_bounded() -> None:
    shas = [f'{n:040x}' for n in range(MAX_COMMIT_REPORTS + 5)]
    requests = end_of_run_requests(RUN, [_task('t-1', 'hunter', [_shard(sha) for sha in shas])], None)
    assert len(requests) == MAX_COMMIT_REPORTS + 1

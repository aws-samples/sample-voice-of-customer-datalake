"""(8.00.00, the owner's decision of 2026-12-26) The local fake run of the Understand flow as 7.47.00 stored it, end to
end on the local fake runtime (local_fake.py's world: moto, voc-engineering-runtime's own handler, the board's API,
each agent the harness's own entry on a real checkout of the case's fixture, on a scripted model).

The coordinator lists the case's package (``fan_out``), a mapper reads it and writes its notes, the reduce is done, the
understander reads the repository, and the flow reaches its "Remember the repository" step (``memory``, ``mode:
write``, ``scope: repo``), which the platform runs as the coordinator reads the flow (the runtime's ``flow_step``,
in process): what the mapper's notes say is saved as the connection's repository memory, by topic, with the run, the
step and the commit, and the step's record lists it by id. Then the run waits at its approval step, at a person.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import boto3

from engineering.agent_memory.model import Scope
from engineering.agent_memory.store import AgentMemoryStore
from engineering.flow.step_memory import MEMORY_ATTRIBUTE, decode
from engineering.orchestration.test.local_fake import RUN, FakeRunError, LocalRun, Out, _finish, _local_run, _post
from engineering.runtime.test import conftest as runtime_world
from engineering.runtime.test.harness_fakes import use

PACKAGE = 'calculator'
#: The mapper's notes on the package, each citing the lines it read.
NOTES = (
    {'kind': 'architecture', 'subject': 'module layout', 'citations': [f'{PACKAGE}/ops.py:1'],
     'claim': 'The four operations and the percentage helper live in calculator/ops.py.'},
    {'kind': 'convention', 'subject': 'type hints', 'citations': [f'{PACKAGE}/ops.py:4'],
     'claim': 'Every operation takes and returns floats, with type hints.'},
)


def _memory_step(run: LocalRun) -> None:
    """What the memory step recorded, as its ``done`` row says, and the repository's memory it saved."""
    for found in run.world.api.flows.record.rows('default', RUN):
        record = decode(str(found.get(MEMORY_ATTRIBUTE, {}).get('S', '')))
        if record is not None:
            ids = ', '.join(f'{item.memory_id} v{item.version}' for item in record.saved) or 'none'
            run.out(f'    the {found["step"]["S"]} step: {record.summary()} (memories: {ids})')
    store = AgentMemoryStore(boto3.client('dynamodb', region_name='us-east-1'), runtime_world.TABLE,
                             is_user=lambda _user: False)
    for head in store.approved_heads('default', [Scope('repository', 'conn-1')]):
        run.out(f'    the repository\'s memory: {head.subject}: {head.statement}')


def run_understand(flow: Mapping[str, Any], repo: Path, *, out: Out = print, issue: int | None = None) -> int:
    """The Understand ``flow`` (as 7.47.00 stored it) on ``repo`` (an eval case's fixture with its package
    ``calculator``), to its approval step: the module's doc."""
    if issue is not None:
        raise FakeRunError('an Understand run reads the repository: it names no issue (leave --issue out)')

    def play(run: LocalRun) -> str:
        case = run.case
        if not any(path.startswith(f'{PACKAGE}/') for path in case.files):
            raise FakeRunError(f'the scripted mapper reads the package {PACKAGE}: this fixture has none')
        run.coordinate([[use('read_flow')], [use('fan_out', step='map', shards=[PACKAGE])]])
        run.step_done('map')
        errors = run.coordinate([[use('read_flow')], *_post('mapper', 'mapper', 'task-1', f'Read {PACKAGE}',
                                                            language=case.language, shard=PACKAGE)],
                                ('mapper-2', lambda: run.agent('mapper-2', [
                                    [use('read_file', path=f'{PACKAGE}/ops.py')],
                                    [use('write_notes', package=PACKAGE, shard='s1', notes=list(NOTES))],
                                    _finish(f'two notes on {PACKAGE}')])))
        if errors:
            raise FakeRunError(f'the mapper was refused: {errors}')
        run.step_done('mapper')
        errors = run.coordinate([[use('read_flow')], *_post('understander', 'understander', 'task-2',
                                                            'Draft the knowledge pack', language=case.language)],
                                ('understander-3', lambda: run.agent('understander-3', [
                                    [use('list_files', path='')],
                                    _finish(f'the repository is one package, {PACKAGE}, mapped')])))
        if errors:
            raise FakeRunError(f'the understander was refused: {errors}')
        run.step_done('understander')
        # (the memory step is ready now: the platform runs it as the coordinator reads the flow)
        run.coordinate([[use('read_flow')], [use('save_checkpoint', note='the flow waits at its approval')]])
        _memory_step(run)
        run.step_done('memory')
        return 'the flow waits at its approval, at a person'

    return _local_run(flow, repo, play, out=out, issue=None)

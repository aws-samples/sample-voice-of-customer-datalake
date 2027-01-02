"""(8.00.00, the owner's decision of 2026-12-26) A flow's memory write of scope ``repo`` on moto
(runtime/repo_memory.py): what an Understand run's mappers recorded, saved as the connection's repository memory with its
run, step and commit, read as the run's end reads it for the knowledge pack; nothing to save passes and says why; and
the next run on that repository recalls it in its ``repo`` read (runtime/flow_steps.py)."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

from engineering.agent_memory.model import Scope
from engineering.agent_memory.store import AgentMemoryStore
from engineering.board.test.table import TABLE
from engineering.flow.conductor import BoardState, Flow, conduct
from engineering.flow.test.fixtures import STORED_7_47
from engineering.knowledge.test.fixtures import BUCKET
from engineering.learning.loop import StepLearned
from engineering.runtime.company_memory import CompanyAnswer
from engineering.runtime.flow_steps import PlatformSteps, RunFacts, Written
from engineering.runtime.repo_memory import NO_COMMIT, NO_CONNECTION, NOTHING, remember_repository
from engineering.runtime.test.test_engineering_understand_end import (
    API,
    API_NOTE,
    CONN,
    RUN,
    SHA,
    WEB,
    WEB_NOTE,
    World,
    _fan_out,
    _key,
    _meta,
    _notes,
    _task,
)
from engineering.runtime.test.test_engineering_understand_end import world as world  # (the moto world, a fixture)
from engineering.runtime.test.test_flow_steps import RUN as NEXT_RUN
from engineering.runtime.test.test_flow_steps import Learner, Recorder

FACTS = RunFacts(CONN, 'Understand the repository', 'starter-sub-1', commit=SHA, repo='lumen-fixtures/harbor')
REPO = Scope('repository', CONN)


def store(world: World) -> AgentMemoryStore:
    return AgentMemoryStore(world.client, TABLE, is_user=lambda _user: False,
                            now=lambda: datetime(2026, 12, 26, 10, 0, tzinfo=UTC))


def _mapped_run(world: World) -> None:
    """An active Understand run: two packages fanned out, a done mapper of each with its notes recorded."""
    _meta(world, status='active')
    _fan_out(world, (WEB, API))
    web, api = _key(WEB, 'mapper-1'), _key(API, 'mapper-2')
    _task(world, 't-1', WEB, (web,), agent='mapper-1')
    _task(world, 't-2', API, (api,), agent='mapper-2')
    _notes(world, web, WEB_NOTE)
    _notes(world, api, API_NOTE)


def save(world: World, facts: RunFacts = FACTS, run_id: str = RUN) -> Written:
    return remember_repository('default', run_id, 'memory', facts, client=world.client, table=TABLE,
                               workspace=world.workspace, store=store(world))


def test_an_understand_runs_mapper_notes_and_packages_are_saved_as_the_repositorys_memory(world: World):
    _mapped_run(world)
    written = save(world)
    assert [(item.scope, item.subject, item.version, item.outcome) for item in written.saved] == [
        ('repository', 'packages', 1, 'created'), ('repository', 'conventions', 1, 'created'),
        ('repository', 'layout', 1, 'created')]
    assert written.notes == ()
    heads = {head.subject: head.statement for head in store(world).approved_heads('default', [REPO])}
    assert heads == {'packages': f'2 packages mapped: {WEB}, {API}.',
                     'conventions': f'{WEB}: {WEB_NOTE.claim}',
                     'layout': f'{API}: {API_NOTE.claim}'}


def test_a_notes_object_that_cannot_be_read_is_named_and_the_rest_saved(world: World):
    _mapped_run(world)
    world.s3.delete_object(Bucket=BUCKET, Key=_key(API, 'mapper-2'))
    written = save(world)
    assert [item.subject for item in written.saved] == ['packages', 'conventions']
    assert written.notes == ((f'not read: the notes of {API} (missing, too large or refused), so what they hold is '
                              'not saved'),)


def test_the_runs_cited_review_hashes_go_with_its_entries(world: World):
    """The store checks each entry against the reviews the run cites (agent_memory/store.py remember_repository)."""
    _mapped_run(world)
    asked: list[tuple[str, ...]] = []

    class Recording(AgentMemoryStore):
        def remember_repository(self, *args: Any, review_hashes: Sequence[str] = (), **kwargs: Any) -> Any:
            asked.append(tuple(review_hashes))
            return super().remember_repository(*args, review_hashes=review_hashes, **kwargs)

    recording = Recording(world.client, TABLE, is_user=lambda _user: False,
                          now=lambda: datetime(2026, 12, 26, 10, 0, tzinfo=UTC))
    hashes = ('7:' + 'a' * 32,)
    remember_repository('default', RUN, 'memory', replace(FACTS, review_hashes=hashes), client=world.client,
                        table=TABLE, workspace=world.workspace, store=recording)
    assert asked == [hashes]


def test_nothing_to_save_passes_and_says_why(world: World):
    _meta(world, status='active')
    assert save(world).notes == (NOTHING,)
    assert save(world, RunFacts('', 'goal', 'starter-sub-1', commit=SHA)).notes == (NO_CONNECTION,)
    assert save(world, RunFacts(CONN, 'goal', 'starter-sub-1')).notes == (NO_COMMIT,)


def test_the_next_run_on_the_repository_recalls_it_in_its_repo_read(world: World):
    _mapped_run(world)
    saved = {item.subject: item.memory_id for item in save(world).saved}
    flow = Flow.from_definition(STORED_7_47['issue-triage'])   # (its memory step reads the repository's memory)
    recorder = Recorder()
    steps = PlatformSteps(
        plan=lambda _run: conduct(flow, BoardState(completed=frozenset(recorder.rows))),
        facts=lambda _run: FACTS, record=recorder, memory=store(world),
        company=lambda *_args: CompanyAnswer(note='company memory not recalled here'),
        learning=lambda: Learner(StepLearned('memory')), hand_on=lambda _event: None)
    assert steps.run('default', NEXT_RUN, 'memory')['outcome'] == 'done'
    recalled = recorder.memory('memory')
    assert recalled is not None
    assert sorted(item.memory_id for item in recalled.agent) == sorted(saved.values())
    assert {(item.scope, item.connection) for item in recalled.agent} == {('repository', CONN)}

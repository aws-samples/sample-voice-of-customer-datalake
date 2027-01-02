"""An Understand run's end (KB-1, 7.114.00, runtime/understand_end.py), on moto: the done mappers' recorded notes become
one draft knowledge pack version per package, once per run, for an administrator to approve.

The run here is a fictional Understand run on a fictional repository: its map step fanned out two packages, a mapper
of each recorded its notes, and the run ended. Before 7.114.00 nothing drafted them: the flow promised drafts and its
retrospective made none.
"""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Literal

import pytest
from botocore.exceptions import ClientError

from engineering.board.test.table import TABLE
from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import Pack
from engineering.knowledge.store import Actor, PackError, PackStore, PackVersion
from engineering.knowledge.test.fixtures import BUCKET, note_line, pack_tables
from engineering.runtime import handler, triage_end
from engineering.workspace.store import WorkspaceStore
from engineering.workspace.test.agent_keys import agent_shard_key

RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0AB'
LATER_RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0AC'
SHA = 'd4' * 20
OTHER_SHA = 'e5' * 20
CONN = 'conn-lumen'
WEB, API = 'packages/web', 'packages/api'
ADMIN = Actor('admin-sub-1', 'person', admin=True)


@dataclass
class World:
    client: Any
    s3: Any
    workspace: WorkspaceStore

    def store(self) -> PackStore:
        return PackStore(self.client, TABLE, self.workspace)


@pytest.fixture
def world() -> Iterator[World]:
    with pack_tables() as (client, s3, workspace):
        yield World(client, s3, workspace)


def _run_pk(run_id: str) -> dict[str, str]:
    return {'S': f'WS#default#RUN#{run_id}'}


def _meta(world: World, run_id: str = RUN, *, status: str = 'done', connection: str = CONN,
          commit: str = SHA) -> None:
    item: dict[str, Any] = {'pk': _run_pk(run_id), 'sk': {'S': 'META'}, 'run_id': {'S': run_id},
                            'status': {'S': status}, 'repo': {'S': 'lumen-fixtures/harbor'},
                            'flow': {'S': 'understand-repository'}, 'commit': {'S': commit}}
    if connection:
        item['connection'] = {'S': connection}
    world.client.put_item(TableName=TABLE, Item=item)


def _fan_out(world: World, packages: tuple[str, ...], run_id: str = RUN) -> None:
    world.client.put_item(TableName=TABLE, Item={
        'pk': _run_pk(run_id), 'sk': {'S': 'STEP#map#fan_out'}, 'kind': {'S': 'step_record'}, 'step': {'S': 'map'},
        'record': {'S': 'fan_out'}, 'by': {'S': 'coordinator-1'}, 'at': {'S': '2026-11-28T10:00:00+00:00'},
        'shards': {'L': [{'S': package} for package in packages]}})


def _task(world: World, task_id: str, shard: str, keys: tuple[str, ...], *, agent: str, role: str = 'mapper',
          state: str = 'done', run_id: str = RUN) -> None:
    item: dict[str, Any] = {
        'pk': _run_pk(run_id), 'sk': {'S': f'TASK#{task_id}'}, 'task_id': {'S': task_id}, 'role': {'S': role},
        'state': {'S': state}, 'attempt': {'N': '1'}, 'updated_at': {'S': '2026-11-28T10:30:00+00:00'},
        'flow_step': {'S': 'mapper'}, 'shard': {'S': shard}, 'launched_agent': {'S': agent}}
    if keys:
        item['result_keys'] = {'SS': list(keys)}
    world.client.put_item(TableName=TABLE, Item=item)


def _key(package: str, agent: str, *, run_id: str = RUN, sha: str = SHA, shard: str = 's1') -> str:
    return agent_shard_key('default', run_id, agent, sha, package, 1, f'{shard}.jsonl')


def _notes(world: World, key: str, *notes: Note) -> None:
    world.s3.put_object(Bucket=BUCKET, Key=key, Body=''.join(f'{note_line(note)}\n' for note in notes).encode())


WEB_NOTE = Note('convention', WEB, 'Routes live under src/routes.', (f'{WEB}/src/routes/home.ts:3',), 'routing')
API_NOTE = Note('architecture', API, 'The server starts in src/server.ts.', (f'{API}/src/server.ts:1', 'b1' * 20),
                'startup')


def _understand_run(world: World, *, run_id: str = RUN) -> tuple[str, str]:
    """An ended Understand run: two packages fanned out, a done mapper of each with its notes recorded."""
    _meta(world, run_id)
    _fan_out(world, (WEB, API), run_id)
    web, api = _key(WEB, 'mapper-1', run_id=run_id), _key(API, 'mapper-2', run_id=run_id)
    _task(world, 't-1', WEB, (web,), agent='mapper-1', run_id=run_id)
    _task(world, 't-2', API, (api,), agent='mapper-2', run_id=run_id)
    _notes(world, web, WEB_NOTE)
    _notes(world, api, API_NOTE)
    return web, api


class _Loop:
    """The learning loop's retrospective, answered as a run with nothing to learn from would."""

    @staticmethod
    def retrospective(_ws: str, run_id: str, *, at_a_person: bool = False) -> Any:
        from engineering.learning.loop import Summary
        assert at_a_person is False
        return Summary(run_id, 0, 0, 0, ())


@pytest.fixture
def ending(world: World, monkeypatch: pytest.MonkeyPatch) -> World:
    """``handler._retrospect`` on the world's table and bucket: the run end's stores are the world's, and the
    retrospective's other steps (the manifest, the reactions schedule, Learn) do nothing here."""
    monkeypatch.setattr(triage_end, 'run_end_stores', lambda: (world.client, TABLE, world.workspace))
    monkeypatch.setattr(handler, '_manifest_at_end', lambda _run_id: None)
    monkeypatch.setattr(handler, '_reactions_at_end', lambda _run_id: None)
    monkeypatch.setattr(handler, '_learning', _Loop)
    return world


def _drafts(world: World, package: str) -> list[tuple[int, str, str, str, str, str, int]]:
    return [(v.version, v.status, v.author, v.author_kind, v.reason, v.built_from, v.base_version)
            for v in world.store().versions('default', CONN, package)]


def _run_row(world: World, run_id: str = RUN) -> dict[str, Any] | None:
    return world.client.get_item(TableName=TABLE, Key={'pk': {'S': f'WS#default#REPO#{CONN}'},
                                                       'sk': {'S': f'KPACKRUN#{run_id}'}}).get('Item')


def _draft(world: World, run_id: str = RUN, store: PackStore | None = None) -> Any:
    from engineering.runtime.understand_end import draft_pack
    return draft_pack(run_id, client=world.client, table=TABLE, workspace=world.workspace,
                      store=store or world.store())


def test_an_understand_runs_retrospective_drafts_each_mapped_packages_pack(ending: World) -> None:
    """The regression (KB-1): an ended Understand run whose mappers recorded two packages' notes drafted nothing at
    its retrospective; now each package gets one draft version, by its mapper, built from the run's commit."""
    _understand_run(ending)
    handler._retrospect(RUN)
    assert _drafts(ending, WEB) == [(1, 'draft', 'mapper-1', 'agent', 'refresh', SHA, 0)]
    assert _drafts(ending, API) == [(1, 'draft', 'mapper-2', 'agent', 'refresh', SHA, 0)]
    web = ending.store().load('default', CONN, WEB, 1)
    assert [note.claim for note in web.pack.documents['convention']] == ['Routes live under src/routes.']
    assert 'Routes live under src/routes.' in web.documents['convention']


def test_a_second_retrospective_drafts_nothing_more(ending: World) -> None:
    from engineering.runtime.understand_end import DRAFTED, KEPT
    _understand_run(ending)
    assert _draft(ending).outcome == DRAFTED
    assert _draft(ending).outcome == KEPT   # (the run's KPACKRUN# row: once)
    handler._retrospect(RUN)
    assert [len(_drafts(ending, package)) for package in (WEB, API)] == [1, 1]
    row = _run_row(ending)
    assert row is not None
    assert ([p['S'] for p in row['packages']['L']], row['unreadable']['L']) == ([WEB, API], [])


def test_a_mappers_notes_recorded_under_another_packages_key_are_not_read_and_are_logged_by_its_task(
        world: World, caplog: pytest.LogCaptureFixture) -> None:
    # (7.216.00, the b- check's P2: the mapper of `tests` wrote its notes under the root's key, `.`; the run's end
    # rightly read none of them as `tests`' own, but said nothing, and `tests` was neither drafted nor reported. The
    # harness now writes under the task's package: harness_main's test. Here the run's end names such a task.)
    from engineering.runtime.understand_end import NO_NOTES
    _meta(world)
    _fan_out(world, ('tests',))
    under_root = _key('.', 'mapper-3')
    _task(world, 't-3', 'tests', (under_root,), agent='mapper-3')
    _notes(world, under_root, Note('convention', '.', 'Each test names its fixture.', ('tests/test_a.py:1',)))
    assert _draft(world).outcome == NO_NOTES
    assert world.store().versions('default', CONN, 'tests') == []
    assert [(r.__dict__['task_id'], r.__dict__['package'], r.__dict__['refused']) for r in caplog.records
            if 'not under its package' in r.getMessage()] == [('t-3', 'tests', 1)]
    # (and the run names every fanned-out package left with no notes of its own, whatever the cause)
    assert [(r.__dict__['run_id'], r.__dict__['packages']) for r in caplog.records
            if 'no mapper notes of their own' in r.getMessage()] == [(RUN, ['tests'])]


def test_a_package_whose_notes_are_all_dropped_is_logged_with_its_run_and_why(
        world: World, caplog: pytest.LogCaptureFixture) -> None:
    # (7.216.00: its own notes read, every one dropped: not drafted, and the run's log says which package and why)
    key = _web_run(world)
    _notes(world, key, Note('convention', WEB, 'Only cites another package.', (f'{API}/src/server.ts:9',)))
    _draft(world)
    assert _drafts(world, WEB) == []
    assert [(r.__dict__['run_id'], r.__dict__['package'], r.__dict__['dropped']) for r in caplog.records
            if 'left with no notes' in r.getMessage()] == [(RUN, WEB, {'citation': 1})]


def test_a_note_about_another_package_is_dropped(world: World) -> None:
    _meta(world)
    _fan_out(world, (WEB, API))
    key = _key(WEB, 'mapper-1')
    _task(world, 't-1', WEB, (key,), agent='mapper-1')
    elsewhere = Note('convention', 'packages/elsewhere', 'Not a package of this run.', ('packages/elsewhere/a.ts:1',))
    # (a package the run fanned out, in another package's notes: the claim is that mapper's to make)
    api_in_web = Note('convention', API, 'Said of the server by the web mapper.', (f'{API}/src/server.ts:2',))
    _notes(world, key, WEB_NOTE, elsewhere, api_in_web)
    _draft(world)
    (web,) = world.store().versions('default', CONN, WEB)
    claims = [n.claim for kind in ('convention', 'architecture')
              for n in world.store().load('default', CONN, WEB, web.version).pack.documents[kind]]
    assert claims == ['Routes live under src/routes.']
    assert world.store().versions('default', CONN, API) == []   # (no mapper of its own recorded notes)


def _web_run(world: World, run_id: str = RUN) -> str:
    """An ended run that fanned out the web package alone, its one done mapper's notes key (no object yet)."""
    _meta(world, run_id)
    _fan_out(world, (WEB,), run_id)
    key = _key(WEB, 'mapper-1', run_id=run_id)
    _task(world, 't-1', WEB, (key,), agent='mapper-1', run_id=run_id)
    return key


def test_a_citation_outside_the_notes_package_is_removed_and_a_note_left_with_none_dropped(world: World) -> None:
    key = _web_run(world)
    kind = 'test-strategy'
    mixed = Note(kind, WEB, 'Tests sit beside the app.', (f'{WEB}/test/app.test.ts:4', f'{API}/src/server.ts:9'))
    outside = Note(kind, WEB, 'Only cites another package.', (f'{API}/src/server.ts:9',))
    prefix_only = Note(kind, WEB, 'Cites a sibling sharing the prefix.', ('packages/webby/src/a.ts:1',))
    _notes(world, key, mixed, outside, prefix_only)
    _draft(world)
    notes = world.store().load('default', CONN, WEB, 1).pack.documents[kind]
    assert [(n.claim, n.citations) for n in notes] == [('Tests sit beside the app.', (f'{WEB}/test/app.test.ts:4',))]


def test_a_missing_notes_object_names_its_package_and_the_others_are_drafted(world: World) -> None:
    from engineering.runtime.understand_end import DRAFTED
    _web, api = _understand_run(world)
    world.s3.delete_object(Bucket=BUCKET, Key=api)
    answer = _draft(world)
    assert (answer.outcome, answer.drafted, answer.unreadable) == (DRAFTED, (WEB,), (API,))
    assert len(_drafts(world, WEB)) == 1
    assert _drafts(world, API) == []
    row = _run_row(world)
    assert row is not None
    assert ([p['S'] for p in row['packages']['L']], [p['S'] for p in row['unreadable']['L']]) == ([WEB], [API])


def test_a_package_with_one_unreadable_shard_is_not_drafted_at_all(world: World) -> None:
    _meta(world)
    _fan_out(world, (WEB,))
    first, second = _key(WEB, 'mapper-1', shard='s1'), _key(WEB, 'mapper-1', shard='s2')
    _task(world, 't-1', WEB, (first, second), agent='mapper-1')
    _notes(world, first, WEB_NOTE)
    _draft(world)
    assert _drafts(world, WEB) == []
    row = _run_row(world)
    assert row is not None
    assert [p['S'] for p in row['unreadable']['L']] == [WEB]


def test_only_the_mappers_own_keys_are_read(world: World) -> None:
    from engineering.runtime.understand_end import NO_NOTES
    _meta(world)
    _fan_out(world, (WEB, API))
    foreign = (_key(WEB, 'mapper-1', run_id=LATER_RUN), _key(WEB, 'mapper-9'), _key(WEB, 'mapper-1', sha=OTHER_SHA),
               _key(API, 'mapper-1'))
    _task(world, 't-1', WEB, foreign, agent='mapper-1')
    _task(world, 't-2', WEB, (_key(WEB, 'hunter-1'),), agent='hunter-1', role='hunter')
    _task(world, 't-3', WEB, (_key(WEB, 'mapper-3'),), agent='mapper-3', state='failed')
    _task(world, 't-4', 'packages/unlisted', (_key('packages/unlisted', 'mapper-4'),), agent='mapper-4')
    for key in (*foreign, _key(WEB, 'hunter-1'), _key(WEB, 'mapper-3'), _key('packages/unlisted', 'mapper-4')):
        _notes(world, key, WEB_NOTE)
    assert _draft(world).outcome == NO_NOTES
    assert _drafts(world, WEB) == []
    assert _run_row(world) is None


def test_a_draft_starts_from_the_packages_latest_approved_version(world: World) -> None:
    _understand_run(world)
    _draft(world)
    world.store().approve('default', CONN, WEB, 1, ADMIN)
    _understand_run(world, run_id=LATER_RUN)
    _draft(world, LATER_RUN)
    assert _drafts(world, WEB)[-1] == (2, 'draft', 'mapper-1', 'agent', 'refresh', SHA, 1)
    assert _drafts(world, API)[-1][0] == 2


@pytest.mark.parametrize(('meta', 'answer'), [
    ({'status': 'active'}, 'not_ended'), ({'connection': ''}, 'no_connection'), ({'commit': ''}, 'no_commit'),
])
def test_nothing_is_drafted_for_a_run_not_ended_or_without_its_connection_or_commit(
        world: World, meta: dict[str, str], answer: str) -> None:
    _understand_run(world)
    _meta(world, **meta)
    assert _draft(world).outcome == answer
    assert (_drafts(world, WEB), _run_row(world)) == ([], None)


def test_a_failure_is_logged_and_the_retrospective_goes_on(ending: World, monkeypatch: pytest.MonkeyPatch) -> None:
    from engineering.runtime.understand_end import draft_pack_at_end

    def broken() -> Any:
        raise KeyError('ENGINEERING_TABLE')

    _understand_run(ending)
    monkeypatch.setattr(triage_end, 'run_end_stores', broken)
    assert draft_pack_at_end(RUN).outcome == 'failed'
    assert handler._retrospect(RUN)['run_id'] == RUN
    assert _drafts(ending, WEB) == []


def _refused(_package: str) -> ClientError:
    return ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}},
                       'UpdateItem')


@dataclass(frozen=True)
class _FailingFor(PackStore):
    """A store whose publish of ``package`` fails as DynamoDB would."""

    package: str = WEB

    def publish(self, ws: str, connection: str, pack: Pack, *, author: Actor, reason: Literal['refresh', 'edit'],
                built_from: str, base_version: int = 0) -> PackVersion:
        if pack.package == self.package:
            raise _refused(pack.package)
        return super().publish(ws, connection, pack, author=author, reason=reason, built_from=built_from,
                               base_version=base_version)


@dataclass(frozen=True)
class _OutcomeRefusedFor(PackStore):
    """A store whose record of ``package``'s outcome fails as DynamoDB would (its publish succeeds)."""

    package: str = WEB

    def record_outcome(self, ws: str, connection: str, run_id: str, package: str, *, drafted: bool) -> None:
        if package == self.package:
            raise _refused(package)
        super().record_outcome(ws, connection, run_id, package, drafted=drafted)


def test_an_outcome_that_cannot_be_recorded_still_drafts_the_next_package(world: World) -> None:
    from engineering.runtime.understand_end import DRAFTED
    _understand_run(world)
    answer = _draft(world, store=_OutcomeRefusedFor(world.client, TABLE, world.workspace))
    assert (answer.outcome, answer.drafted, answer.failed) == (DRAFTED, (WEB, API), ())
    assert [len(_drafts(world, package)) for package in (WEB, API)] == [1, 1]
    row = _run_row(world)
    assert row is not None
    assert row['drafted']['SS'] == [API]   # (WEB's line is the one missing)


def test_the_handler_passes_the_invocations_time_left_to_the_drafts(
        ending: World, monkeypatch: pytest.MonkeyPatch) -> None:
    _understand_run(ending)
    monkeypatch.setattr(handler, '_remaining_ms', lambda: 0)
    handler._retrospect(RUN)
    assert (_drafts(ending, WEB), _drafts(ending, API)) == ([], [])
    row = _run_row(ending)
    assert row is not None
    assert ('drafted' in row, 'failed' in row) == (False, False)   # (both claimed, both still to draft)


def test_a_recorded_key_that_is_not_a_jsonl_object_is_not_read(world: World) -> None:
    from engineering.runtime.understand_end import NO_NOTES
    _meta(world)
    _fan_out(world, (WEB,))
    key = _key(WEB, 'mapper-1').removesuffix('.jsonl') + '.json'
    _task(world, 't-1', WEB, (key,), agent='mapper-1')
    _notes(world, key, WEB_NOTE)
    assert _draft(world).outcome == NO_NOTES
    assert _drafts(world, WEB) == []


def test_a_task_with_no_launched_agent_is_read_only_under_a_mapper_key(world: World) -> None:
    _meta(world)
    _fan_out(world, (WEB, API))
    web, api = _key(WEB, 'mapper-1'), _key(API, 'hunter-1')
    _task(world, 't-1', WEB, (web,), agent='')
    _task(world, 't-2', API, (api,), agent='')
    _notes(world, web, WEB_NOTE)
    _notes(world, api, API_NOTE)
    answer = _draft(world)
    assert (answer.drafted, _drafts(world, API)) == ((WEB,), [])


def test_a_publish_that_fails_for_one_package_still_drafts_the_next_and_is_recorded(world: World) -> None:
    from engineering.runtime.understand_end import DRAFTED
    _understand_run(world)
    answer = _draft(world, store=_FailingFor(world.client, TABLE, world.workspace))
    assert (answer.outcome, answer.drafted, answer.failed) == (DRAFTED, (API,), (WEB,))
    assert (_drafts(world, WEB), len(_drafts(world, API))) == ([], 1)
    row = _run_row(world)
    assert row is not None
    assert ([p['S'] for p in row['packages']['L']], row['drafted']['SS'], row['failed']['SS']) == (
        [WEB, API], [API], [WEB])


def test_a_loop_stopped_partway_leaves_the_row_naming_which_were_drafted(world: World) -> None:
    from engineering.runtime.understand_end import OUT_OF_TIME, PUBLISH_MARGIN_MS, draft_pack
    _understand_run(world)
    left = iter([PUBLISH_MARGIN_MS + 1, PUBLISH_MARGIN_MS - 1])   # (time for the first publish, not the second)
    answer = draft_pack(RUN, client=world.client, table=TABLE, workspace=world.workspace, store=world.store(),
                        remaining_ms=lambda: next(left))
    assert (answer.outcome, answer.drafted, answer.left) == ('drafted', (WEB,), (API,))
    row = _run_row(world)
    assert row is not None
    assert ([p['S'] for p in row['packages']['L']], row['drafted']['SS'], 'failed' in row) == ([WEB, API], [WEB], False)
    assert _drafts(world, API) == []   # (still to draft: on the claim, in neither set)
    nothing = iter([0])
    _understand_run(world, run_id=LATER_RUN)
    assert draft_pack(LATER_RUN, client=world.client, table=TABLE, workspace=world.workspace, store=world.store(),
                      remaining_ms=lambda: next(nothing)).outcome == OUT_OF_TIME


def test_a_stray_notes_object_the_task_never_recorded_is_not_read(world: World) -> None:
    key = _web_run(world)
    stray = _key(WEB, 'mapper-1', shard='planted')   # (the same prefix, never recorded on the task)
    _notes(world, key, WEB_NOTE)
    _notes(world, stray, Note('convention', WEB, 'Planted beside the real shard.', (f'{WEB}/src/app.ts:1',)))
    _draft(world)
    claims = [n.claim for n in world.store().load('default', CONN, WEB, 1).pack.documents['convention']]
    assert claims == ['Routes live under src/routes.']


def test_a_drafts_author_names_whole_agent_ids_within_its_bound() -> None:
    from engineering.runtime.understand_end import MAX_AUTHOR, author_of
    agents = {f'mapper-{n:03d}-{"x" * 40}' for n in range(6)}
    author = author_of(agents)
    assert len(author) <= MAX_AUTHOR
    assert all(part in agents for part in author.split(','))
    assert author.split(',') == sorted(agents)[:len(author.split(','))]
    assert author_of({'mapper-1', 'mapper-2'}) == 'mapper-1,mapper-2'


def test_every_publish_failing_answers_failed(world: World) -> None:
    from engineering.runtime.understand_end import FAILED
    _notes(world, _web_run(world), WEB_NOTE)
    answer = _draft(world, store=_FailingFor(world.client, TABLE, world.workspace))
    assert (answer.outcome, answer.drafted, answer.failed) == (FAILED, (), (WEB,))


def test_a_refused_claim_or_an_unreadable_meta_answers_failed_and_is_logged(
        world: World, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    from engineering.runtime import understand_end

    def refused(*_args: Any, **_kwargs: Any) -> bool:
        raise PackError('not a run id')

    _understand_run(world)
    with monkeypatch.context() as patched:
        patched.setattr(PackStore, 'claim_run', refused)
        assert _draft(world).outcome == 'failed'
    assert 'engineering pack: the draft failed' in caplog.text
    caplog.clear()

    def unreadable(*_args: Any) -> Any:
        raise _refused('META')

    monkeypatch.setattr(understand_end, 'ended_meta', unreadable)
    assert _draft(world).outcome == 'failed'
    assert 'engineering pack: the draft failed' in caplog.text
    assert (_drafts(world, WEB), _run_row(world)) == ([], None)


def test_a_package_left_with_no_notes_is_not_drafted_over_its_approved_version(world: World) -> None:
    from engineering.runtime.understand_end import DRAFTED, NO_NOTES
    _understand_run(world)
    _draft(world)
    world.store().approve('default', CONN, WEB, 1, ADMIN)
    _meta(world, LATER_RUN)
    _fan_out(world, (WEB, API), LATER_RUN)
    web, api = _key(WEB, 'mapper-1', run_id=LATER_RUN), _key(API, 'mapper-2', run_id=LATER_RUN)
    _task(world, 't-1', WEB, (web,), agent='mapper-1', run_id=LATER_RUN)
    _task(world, 't-2', API, (api,), agent='mapper-2', run_id=LATER_RUN)
    _notes(world, web)   # (an empty shard: no notes left)
    _notes(world, api, API_NOTE)
    answer = _draft(world, LATER_RUN)
    assert (answer.outcome, answer.drafted, answer.empty) == (DRAFTED, (API,), (WEB,))
    assert [v.version for v in world.store().versions('default', CONN, WEB)] == [1]
    row = _run_row(world, LATER_RUN)
    assert row is not None
    assert [p['S'] for p in row['packages']['L']] == [API]
    third = '01JD3R4NZXQ7Y2W8K4M6P9T0AD'
    _notes(world, _web_run(world, third))
    assert _draft(world, third).outcome == NO_NOTES
    assert _run_row(world, third) is None


def _object_of(size: int) -> bytes:
    line = f'{note_line(WEB_NOTE)}\n'.encode()
    return line + b'\n' * (size - len(line))


@pytest.mark.parametrize(('extra', 'drafted'), [(0, True), (1, False)])
def test_a_notes_object_is_read_up_to_its_limit_exactly(world: World, extra: int, drafted: bool) -> None:
    from engineering.runtime.understand_end import MAX_NOTES_BYTES
    assert MAX_NOTES_BYTES == 200 * (8 * 1024 + 1)   # (MAX_NOTES lines of MAX_LINE_BYTES, and their newlines)
    world.s3.put_object(Bucket=BUCKET, Key=_web_run(world), Body=_object_of(MAX_NOTES_BYTES + extra))
    answer = _draft(world)
    assert (answer.drafted, answer.unreadable) == (((WEB,), ()) if drafted else ((), (WEB,)))

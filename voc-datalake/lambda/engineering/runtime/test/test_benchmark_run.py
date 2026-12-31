"""The coach's benchmark step (8.00.00, G249; runtime/benchmark_run.py): a proposed version measured in a VM of its own,
the gate's verdict recorded on it, and the VM ended on every way out but a hand-on: recorded, not measured, held by
Learn's budget, capped, an exec that failed or timed out, a result that does not read, a refused record, an
exception."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any

import pytest

from engineering.benchmark.exchange import result_body
from engineering.benchmark.runner import CaseResult, Scorecard
from engineering.runtime import benchmark_run
from engineering.runtime.benchmark_run import (
    CAP_SECONDS,
    CAPPED,
    FAILED,
    HANDED_ON,
    HELD,
    NOT_MEASURED,
    RECORD_FAILED,
    RECORDED,
    Ports,
    Prepared,
    State,
    step,
)
from engineering.runtime.interface import (
    AgentSpec,
    AgentStatus,
    CacheMount,
    Command,
    ExecResult,
    HandedSession,
    RuntimeRefused,
    RuntimeSession,
)
from engineering.skills.model import BenchmarkRun

RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0AB'
SHA = 'c3' * 20
NOW = 1_800_000_000
GAIN = 'divide-floor-bug'
REQUEST = f'ws/default/runs/{RUN}/_bench/fixer-v000007.json'
RESULT = f'ws/default/runs/{RUN}/fixer-999/commits/{SHA}/_bench/attempt-1/v000007.json'


def _state(**changes: Any) -> State:
    return State(**{'run_id': RUN, 'failure': 't-1#1#no_go', 'connection': 'conn-lumen', 'role': 'fixer',
                    'version': 7, 'started_at': NOW, **changes})


def _card(name: str, gained: bool) -> Scorecard:
    return Scorecard(name, (CaseResult('slug-cut-bug', True, 'the check passed', 100, 20),
                            CaseResult(GAIN, gained, 'the check passed' if gained else 'the check failed (exit 1)',
                                       200, 30)))


GOOD = result_body(_card('fixer@6', False), _card('fixer@7', True), [('own-case', 'the fixture is too large')])


@dataclass
class _Runtime:
    """The AgentCore runtime as a step reaches it: what it started, handed, polled and ended."""

    answers: list[ExecResult | None] = field(default_factory=lambda: [ExecResult(exit_code=0)])
    started: list[AgentSpec] = field(default_factory=list)
    handed: list[Any] = field(default_factory=list)
    commands: list[Command] = field(default_factory=list)
    ended: list[str] = field(default_factory=list)
    fail_on: str = ''

    def run(self, spec: AgentSpec) -> RuntimeSession:
        self.started.append(spec)
        return RuntimeSession(vm_id='vm-1', agent_id=spec.agent_id, endpoint='arn:aws:runtime/bench')

    def hand_session(self, vm: RuntimeSession, session: HandedSession, mount: CacheMount | None) -> None:
        assert vm.vm_id == 'vm-1'   # (the session goes to the runtime it started)
        assert mount is None   # (no cache: the session clones nothing)
        self.handed.append(session)

    def start_exec(self, vm: RuntimeSession, command: Command) -> str:
        assert vm.vm_id == 'vm-1'
        if self.fail_on == 'start_exec':
            raise RuntimeRefused('the runner refused it')
        self.commands.append(command)
        return 'exec1'

    def poll_exec(self, vm: RuntimeSession, exec_id: str) -> ExecResult | None:
        assert (vm.vm_id, exec_id) == ('vm-1', 'exec1')
        return self.answers.pop(0) if self.answers else None

    def terminate(self, vm: RuntimeSession) -> None:
        self.ended.append(vm.vm_id)
        if self.fail_on == 'terminate':
            raise RuntimeRefused('the session would not stop')

    # (a benchmark session is never held, resumed or asked for its harness's report)
    def suspend(self, vm: RuntimeSession) -> None:
        raise AssertionError(f'a benchmark session is never suspended: {vm.vm_id}')

    def resume(self, vm: RuntimeSession) -> None:
        raise AssertionError(f'a benchmark session is never resumed: {vm.vm_id}')

    def status(self, vm: RuntimeSession) -> AgentStatus:
        raise AssertionError(f"a benchmark session's status is never read: {vm.vm_id}")


@dataclass(frozen=True)
class _BenchSession:
    """The launcher's role session a benchmark step hands its runtime (its credentials never read here)."""

    name: str = 'the bench session'

    def process_credentials(self) -> dict[str, Any]:
        return {}


@dataclass
class _World:
    runtime: _Runtime = field(default_factory=_Runtime)
    prepared: Prepared = field(default_factory=lambda: Prepared(commit=SHA, failure_case=GAIN, request_key=REQUEST,
                                                                 result_key=RESULT))
    held: str = ''
    result: bytes | None = GOOD
    record_error: Exception | None = None
    recorded: list[tuple[BenchmarkRun, str]] = field(default_factory=list)
    spent: list[tuple[int, int]] = field(default_factory=list)
    handed_on: list[dict[str, Any]] = field(default_factory=list)
    now: float = NOW

    def record(self, _state: State, run: BenchmarkRun, comment: str) -> None:
        if self.record_error is not None:
            raise self.record_error
        self.recorded.append((run, comment))

    def ports(self) -> Ports:
        return Ports(runtime=self.runtime, bench_session=lambda _state: _BenchSession(),
                     spec=lambda state: AgentSpec(run_id=state.run_id, agent_id=state.agent_id, role=state.role,
                                                  task_id=benchmark_run.TASK_ID, language='python', egress=(),
                                                  connection=state.connection),
                     prepare=lambda _state: self.prepared, allowed=lambda _state: self.held,
                     read=lambda _state: self.result, record=self.record,
                     spend=lambda _state, tokens_in, tokens_out: self.spent.append((tokens_in, tokens_out)),
                     hand_on=self.handed_on.append, argv=('/usr/bin/python3', '-I', '/opt/voc/harness.py', 'benchmark'),
                     clock=lambda: self.now, sleep=lambda _seconds: None)


def test_a_proposed_version_is_measured_in_its_own_session_and_its_verdict_recorded() -> None:
    world = _World()
    assert step(_state(), world.ports()) == {'outcome': RECORDED}
    [spec] = world.runtime.started
    assert (spec.agent_id, spec.role, spec.run_id, spec.connection) == ('fixer-999', 'fixer', RUN, 'conn-lumen')
    assert world.runtime.handed == [_BenchSession()]
    [command] = world.runtime.commands
    assert command.argv[-3:] == ('benchmark', '--request-key', REQUEST)
    assert (command.repository_code, command.network) == (False, True)   # (the harness's: each check runs as code)
    [(run, comment)] = world.recorded
    assert (run.passed, run.failure_case, run.before, run.after, run.cases) == (
        True, GAIN, 0.5, 1.0, ('slug-cut-bug', GAIN))
    assert run.gained
    assert RUN in run.run_ref
    assert "1 of the connection's cases did not load and were left out: own-case" in comment
    assert world.spent == [(600, 100)]
    assert world.runtime.ended == ['vm-1']


def test_a_version_with_no_gain_is_recorded_as_failed() -> None:
    world = _World(result=result_body(_card('fixer@6', False), _card('fixer@7', False), []))
    assert step(_state(), world.ports()) == {'outcome': RECORDED}
    [(run, _comment)] = world.recorded
    assert (run.passed, run.gained) == (False, False)
    assert world.runtime.ended == ['vm-1']


@pytest.mark.parametrize(('change', 'outcome'), [
    ({'prepared': Prepared(not_measured="the platform measures a coach's version only")}, NOT_MEASURED),
    ({'held': "learn budget: Learn has $0.0000 left of its 5% of the run's $50.00 cap"}, HELD),
], ids=['not-measured', 'held-by-the-budget'])
def test_a_version_that_is_not_measured_starts_no_session(change: dict[str, Any], outcome: str) -> None:
    world = _World(**change)
    assert step(_state(), world.ports()) == {'outcome': outcome}
    assert (world.runtime.started, world.recorded, world.runtime.ended) == ([], [], [])


def test_a_step_out_of_time_hands_on_its_running_session_and_the_next_one_finishes_it() -> None:
    world = _World(runtime=_Runtime(answers=[]))
    timed = replace(world.ports(), time_left=lambda: 0.0)   # (no time left for a poll)
    assert step(_state(), timed) == {'outcome': HANDED_ON}
    assert world.runtime.ended == []   # (the session runs on, for the next step)
    [event] = world.handed_on
    following = State.from_event(event)
    assert (following.vm_id, following.exec_id, following.request_key, following.failure_case) == (
        'vm-1', 'exec1', REQUEST, GAIN)
    world.runtime.answers = [ExecResult(exit_code=0)]
    assert step(following, world.ports()) == {'outcome': RECORDED}
    assert world.runtime.started[1:] == []   # (no second session)
    assert world.runtime.ended == ['vm-1']


def test_a_benchmark_past_its_cap_ends_its_session_and_records_nothing() -> None:
    world = _World(runtime=_Runtime(answers=[]))
    world.now = NOW + CAP_SECONDS
    started = _state(vm_id='vm-1', endpoint='arn:aws:runtime/bench', exec_id='exec1', result_key=RESULT,
                     failure_case=GAIN)
    assert step(started, world.ports()) == {'outcome': CAPPED}
    assert (world.recorded, world.runtime.ended) == ([], ['vm-1'])


@pytest.mark.parametrize('answer', [ExecResult(exit_code=1, stderr_tail='the benchmark could not run'),
                                    ExecResult(exit_code=0, timed_out=True)], ids=['failed', 'timed-out'])
def test_a_session_that_could_not_measure_ends_and_records_nothing(answer: ExecResult) -> None:
    world = _World(runtime=_Runtime(answers=[answer]))
    assert step(_state(), world.ports()) == {'outcome': FAILED}
    assert (world.recorded, world.spent, world.runtime.ended) == ([], [], ['vm-1'])


@pytest.mark.parametrize('result', [None, b'not json', result_body(_card('a', False), Scorecard(
    'b', (CaseResult('other-case', True, 'ok'),)), [])], ids=['missing', 'unreadable', 'other-cases'])
def test_a_result_the_gate_cannot_decide_records_nothing(result: bytes | None) -> None:
    world = _World(result=result)
    assert step(_state(), world.ports()) == {'outcome': FAILED}
    assert (world.recorded, world.runtime.ended) == ([], ['vm-1'])


def test_a_readable_result_s_tokens_are_booked_even_when_the_gate_cannot_decide_it() -> None:
    """(8.00.00 review, engineering-12) The tokens the session spent reach the run's Learn spend whatever the gate
    makes of the result; only a result that does not read books nothing (it says no count)."""
    world = _World(result=result_body(_card('a', False), Scorecard('b', (CaseResult('other-case', True, 'ok'),)), []))
    assert step(_state(), world.ports()) == {'outcome': FAILED}
    assert world.spent
    assert world.recorded == []


def test_a_refused_record_is_said_and_the_session_ended() -> None:
    from engineering.skills.store import SkillConflict
    world = _World(record_error=SkillConflict("version 7's benchmark is recorded already"))
    assert step(_state(), world.ports()) == {'outcome': RECORD_FAILED}
    assert world.runtime.ended == ['vm-1']


def test_a_step_that_fails_after_its_session_started_ends_it_and_never_raises() -> None:
    world = _World(runtime=_Runtime(fail_on='start_exec'))
    assert step(_state(), world.ports()) == {'outcome': FAILED}
    assert world.runtime.ended == ['vm-1']


def test_a_session_that_will_not_stop_is_left_to_its_idle_timeout() -> None:
    world = _World(runtime=_Runtime(fail_on='terminate'))
    assert step(_state(), world.ports()) == {'outcome': RECORDED}
    assert world.runtime.ended == ['vm-1']


@pytest.mark.parametrize('event', [
    {}, {'benchmark': {}}, {'benchmark': {**_state().to_event()['benchmark'], 'version': True}},
    {'benchmark': {**_state().to_event()['benchmark'], 'role': 'nobody'}},
    {'benchmark': {**_state().to_event()['benchmark'], 'run_id': 'not-a-run'}},
    {'benchmark': {**_state().to_event()['benchmark'], 'failure': ''}},
], ids=['none', 'empty', 'a-bool-version', 'an-unknown-role', 'a-bad-run', 'no-failure'])
def test_an_event_off_its_shape_is_refused_before_any_session(event: dict[str, Any]) -> None:
    with pytest.raises(RuntimeRefused):
        State.from_event(event)


def test_a_state_goes_through_its_event_unchanged() -> None:
    state = _state(commit=SHA, failure_case=GAIN, request_key=REQUEST, result_key=RESULT, vm_id='vm-1',
                   endpoint='arn:aws:runtime/bench', exec_id='exec1')
    assert State.from_event(state.to_event()) == state
    assert state.to_event()['action'] == benchmark_run.ACTION

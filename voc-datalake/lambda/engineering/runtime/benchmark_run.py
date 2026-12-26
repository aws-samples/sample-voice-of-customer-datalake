"""The coach's benchmark step in production (8.00.00, G249): a proposed skill version measured in an agent session of
its own, and the gate's verdict recorded on it.

A case's check runs code a model wrote. In a Lambda a child process could read the function's credentials, so the
checks never run here: like a Kiro key's models listing (kiro_models_run.py), ``step``

1. at its first invocation (handed on by the coach's ``_learn_from``, runtime/handler.py, once the coach proposed a
   version): checks Learn's budget for the run (``Ports.allowed``), then prepares the request (``Ports.prepare``: the
   proposed version, its base, the connection's own cases, written once under the run's ``_bench/`` keys,
   benchmark/exchange.py); a version that cannot be measured (none proposed by the coach, no base, its expected case
   not among the role's cases) is answered ``not_measured`` and nothing starts;
2. starts a VM of its own for the version's role, as an agent of the failed run (``<role>-999``, the run's ``ws``,
   ``run`` and ``connection`` tags), hands it a **benchmark session** (launcher.py ``bench_for``: Bedrock and the run's
   objects only) and starts ``harness.py benchmark`` there (runtime/harness/benchmark_cmd.py), which runs every check
   as ``code`` without network;
3. polls the exec for at most ``STEP_SECONDS`` and hands itself on with its state alone, until the exec ends or
   ``CAP_SECONDS`` pass (``capped``);
4. once it ended: reads the scorecards the session wrote under its own keys, decides (benchmark/gate.py: no regression,
   a gain on the expected case), records the verdict on the version (``Ports.record``: skills/store.py
   ``record_benchmark`` as the platform's step, once) and counts the sessions' tokens in the run's Learn spend
   (``Ports.spend``). An administrator still accepts or rejects the version;
5. **always ends the VM**, in a ``finally`` on every way out (recorded, not measured, capped, an exec that failed, a
   result that does not read, a refused record, an exception); only a hand-on that went through leaves it running, for
   the next step. The VM's own idle timeout is the backstop only.

``step`` never raises once a VM may exist (an asynchronous invoke's retry would start a second one). The runtime, the
sessions, the stores, the hand-on and the clock are passed in (``Ports``), so each way out has its test
(test/test_benchmark_run.py).
"""
from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Any, Final

from engineering.benchmark.cases import BenchmarkError
from engineering.benchmark.exchange import BenchResult, read_result
from engineering.benchmark.gate import benchmark_run, decide
from engineering.runtime.interface import (
    ROLES,
    AgentRuntime,
    AgentSpec,
    Command,
    HandedSession,
    RuntimeRefused,
    RuntimeSession,
    check_id,
    check_run_id,
)
from engineering.skills.model import BenchmarkRun
from shared.logging import logger

__all__ = ['ACTION', 'Ports', 'Prepared', 'State', 'step']

ACTION: Final = 'benchmark'
STEP_SECONDS: Final = 240
POLL_SECONDS: Final = 10
MAX_POLLS: Final = STEP_SECONDS // POLL_SECONDS + 1
#: The longest one runtime call can take (the listing's bounded client: kiro_models_run.CALL_WORST_SECONDS), and what
#: a step keeps of its function's time after its last poll: the poll, the VM's end or the hand-on, the read and the
#: record.
CALL_WORST_SECONDS: Final = 50
RESERVE_SECONDS: Final = 2 * CALL_WORST_SECONDS + 30
#: How long a benchmark may take in all (two skills on at most a few dozen cases), and the exec's own limit.
CAP_SECONDS: Final = 3 * 60 * 60
EXEC_SECONDS: Final = CAP_SECONDS
#: The benchmark session's agent index (of the failed run: no agent of a run is launched past index 99).
BENCH_INDEX: Final = 999
TASK_ID: Final = 'benchmark'
MAX_VERSION: Final = 999_999
#: The comment a record carries at most (skills/model.py ``Reason``'s bound).
MAX_COMMENT: Final = 2_000
#: An exec that ended well (``_poll``'s, never an outcome).
_DONE: Final = 'done'
#: Outcomes.
RECORDED, NOT_MEASURED, HELD, CAPPED, FAILED, RECORD_FAILED, HANDED_ON = (
    'recorded', 'not_measured', 'held', 'capped', 'failed', 'record_failed', 'handed_on')


@dataclass(frozen=True)
class State:
    """What one step hands the next: the version measured (the run, its failure, its connection, the role and the
    version number), when it started, and once prepared and started its keys, its expected case, its VM and exec."""

    run_id: str
    failure: str
    connection: str
    role: str
    version: int
    started_at: int
    commit: str = ''
    failure_case: str = ''
    request_key: str = ''
    result_key: str = ''
    vm_id: str = ''
    endpoint: str = ''
    exec_id: str = ''

    @classmethod
    def from_event(cls, event: Mapping[str, Any]) -> State:
        """The state an event carries, or ``RuntimeRefused``: ids as ids, a whole start and version."""
        raw = event.get('benchmark')
        if not isinstance(raw, Mapping):
            raise RuntimeRefused('a benchmark is {run_id, failure, connection, role, version, started_at}')
        version, started = raw.get('version'), raw.get('started_at')
        if type(version) is not int or not 0 < version <= MAX_VERSION or type(started) is not int:
            raise RuntimeRefused("a benchmark's version and start are whole numbers")
        texts = {name: str(raw.get(name) or '') for name in ('failure', 'commit', 'failure_case', 'request_key',
                                                            'result_key', 'vm_id', 'endpoint', 'exec_id')}
        if texts['vm_id']:
            check_id('vm_id', texts['vm_id'])
        if not texts['failure'] or len(texts['failure']) > 200:
            raise RuntimeRefused("a benchmark names its run's failure")
        if raw.get('role') not in ROLES:
            raise RuntimeRefused('a benchmark measures an agent role')
        return cls(run_id=check_run_id(str(raw.get('run_id', ''))),
                   connection=check_id('connection', str(raw.get('connection', ''))),
                   role=str(raw.get('role')), version=version, started_at=started, **texts)

    def to_event(self) -> dict[str, Any]:
        return {'action': ACTION, 'benchmark': {
            'run_id': self.run_id, 'failure': self.failure, 'connection': self.connection, 'role': self.role,
            'version': self.version, 'started_at': self.started_at, 'commit': self.commit,
            'failure_case': self.failure_case, 'request_key': self.request_key, 'result_key': self.result_key,
            'vm_id': self.vm_id, 'endpoint': self.endpoint, 'exec_id': self.exec_id}}

    @property
    def agent_id(self) -> str:
        return f'{self.role}-{BENCH_INDEX}'


@dataclass(frozen=True)
class Prepared:
    """What ``Ports.prepare`` answers: the request written (its key, where the session answers, the run's commit and the
    expected case), or why the version is not measured (``not_measured``)."""

    commit: str = ''
    failure_case: str = ''
    request_key: str = ''
    result_key: str = ''
    not_measured: str = ''


@dataclass(frozen=True)
class Ports:
    """What a step reaches: the runtime, the benchmark session, the VM's spec, the request's preparation, Learn's budget
    and spend, the result's read, the record, the hand-on, the harness's argv, the clock and the wait."""

    runtime: AgentRuntime
    bench_session: Callable[[State], HandedSession]
    spec: Callable[[State], AgentSpec]
    prepare: Callable[[State], Prepared]
    #: Why Learn's budget holds the run's benchmark ('' when it does not).
    allowed: Callable[[State], str]
    read: Callable[[State], bytes | None]
    record: Callable[[State, BenchmarkRun, str], None]
    spend: Callable[[State, int, int], None]
    hand_on: Callable[[dict[str, Any]], None]
    argv: tuple[str, ...]
    clock: Callable[[], float] = time.time
    sleep: Callable[[float], None] = time.sleep
    time_left: Callable[[], float] | None = None

    def deadline(self) -> float:
        now = self.clock()
        bound = now + STEP_SECONDS
        return bound if self.time_left is None else min(bound, now + self.time_left() - RESERVE_SECONDS)


@dataclass
class _Held:
    state: State
    vm: RuntimeSession | None
    handed: bool = False


def _start(held: _Held, ports: Ports) -> str:
    """The benchmark's first step (the module's doc, 1 and 2): '' once its VM runs, else its outcome."""
    refused = ports.allowed(held.state)
    if refused:
        logger.info('engineering benchmark: Learn\'s budget holds it', extra=_extra(held.state, reason=refused))
        return HELD
    prepared = ports.prepare(held.state)
    if prepared.not_measured:
        logger.info('engineering benchmark: the version is not measured',
                    extra=_extra(held.state, reason=prepared.not_measured))
        return NOT_MEASURED
    held.state = replace(held.state, commit=prepared.commit, failure_case=prepared.failure_case,
                         request_key=prepared.request_key, result_key=prepared.result_key)
    vm = ports.runtime.run(ports.spec(held.state))
    held.vm = vm
    held.state = replace(held.state, vm_id=vm.vm_id, endpoint=vm.endpoint)
    ports.runtime.hand_session(vm, ports.bench_session(held.state), None)
    exec_id = ports.runtime.start_exec(vm, Command(argv=(*ports.argv, '--request-key', held.state.request_key),
                                                   timeout_seconds=EXEC_SECONDS, repository_code=False,
                                                   network=True))
    held.state = replace(held.state, exec_id=exec_id)
    return ''


def _poll(held: _Held, ports: Ports, deadline: float) -> str:
    """'' while the exec runs and this step has time; ``capped`` past the cap; ``_DONE`` once it ended (0),
    ``failed`` for any other end."""
    vm = held.vm
    if vm is None:
        return FAILED
    for _ in range(MAX_POLLS):
        if ports.clock() >= deadline:
            return ''
        done = ports.runtime.poll_exec(vm, held.state.exec_id)
        if done is not None:
            if not done.ok:
                logger.warning('engineering benchmark: the session could not measure the version', extra=_extra(
                    held.state, exit_code=done.exit_code, timed_out=done.timed_out))
            return _DONE if done.ok else FAILED
        if ports.clock() - held.state.started_at >= CAP_SECONDS:
            return CAPPED
        ports.sleep(POLL_SECONDS)
    return ''


def _finish(state: State, ports: Ports) -> str:
    """The scorecards read, the gate decided and recorded, the tokens counted (the module's doc, 4)."""
    body = ports.read(state)
    if body is None:
        logger.warning('engineering benchmark: the session wrote no result', extra=_extra(state))
        return FAILED
    try:
        result = read_result(body)
        verdict = decide(result.baseline, result.candidate, state.failure_case)
    except BenchmarkError as refused:
        logger.warning('engineering benchmark: the result is not one the gate decides',
                       extra=_extra(state, reason=str(refused)[:300]))
        return FAILED
    ports.spend(state, *_tokens(result))
    run = replace(benchmark_run(result.baseline, result.candidate, verdict),
                  run_ref=f'benchmark of {state.role} v{state.version}, run {state.run_id}')
    try:
        ports.record(state, run, _comment(result))
    except Exception as error:  # noqa: BLE001 - a refused or failed record leaves the version unmeasured, logged
        logger.warning('engineering benchmark: the verdict was not recorded',
                       extra=_extra(state, error_type=type(error).__name__, reason=str(error)[:300]))
        return RECORD_FAILED
    logger.info('engineering benchmark: recorded', extra=_extra(state, passed=run.passed, before=run.before,
                                                                 after=run.after, cases=len(run.cases)))
    return RECORDED


def _tokens(result: BenchResult) -> tuple[int, int]:
    rows = (*result.baseline.results, *result.candidate.results)
    return sum(row.input_tokens for row in rows), sum(row.output_tokens for row in rows)


def _comment(result: BenchResult) -> str:
    said = 'Measured by the platform in a benchmark session of its own: each check run as code, without network.'
    if result.refused:
        said += (f" {len(result.refused)} of the connection's cases did not load and were left out: "
                 + ', '.join(case_id for case_id, _why in result.refused[:10]))
    return said[:MAX_COMMENT]


def _extra(state: State, **more: Any) -> dict[str, Any]:
    return {'run_id': state.run_id, 'role': state.role, 'version': state.version, 'connection_id': state.connection,
            **more}


def _advance(held: _Held, ports: Ports) -> str:
    deadline = ports.deadline()
    if ports.clock() - held.state.started_at >= CAP_SECONDS:
        return CAPPED
    if held.vm is None:
        started = _start(held, ports)
        if started:
            return started
    polled = _poll(held, ports, deadline)
    if not polled:
        ports.hand_on(held.state.to_event())
        held.handed = True
        return HANDED_ON
    return _finish(held.state, ports) if polled == _DONE else polled


def step(state: State, ports: Ports) -> dict[str, str]:
    """One step of the benchmark (the module's doc): ``{outcome}``, one of ``recorded``, ``not_measured``, ``held``,
    ``capped``, ``failed``, ``record_failed`` or ``handed_on``."""
    vm = RuntimeSession(vm_id=state.vm_id, agent_id=state.agent_id, endpoint=state.endpoint) if state.vm_id else None
    held = _Held(state=state, vm=vm)
    try:
        outcome = _advance(held, ports)
    except Exception as error:  # noqa: BLE001 - never raised: a retried invoke would start a second VM
        logger.warning('engineering benchmark: a step failed', extra=_extra(state, error_type=type(error).__name__))
        outcome = FAILED
    finally:
        if held.vm is not None and not held.handed:
            _terminate(ports.runtime, held.vm, state)
    if outcome == CAPPED:
        logger.warning('engineering benchmark: capped; nothing recorded', extra=_extra(state))
    return {'outcome': outcome}


def _terminate(runtime: AgentRuntime, vm: RuntimeSession, state: State) -> None:
    try:
        runtime.terminate(vm)
    except Exception as error:  # noqa: BLE001 - the VM's idle timeout is the backstop
        logger.warning('engineering benchmark: its VM could not be ended; its idle timeout ends it',
                       extra=_extra(state, error_type=type(error).__name__))

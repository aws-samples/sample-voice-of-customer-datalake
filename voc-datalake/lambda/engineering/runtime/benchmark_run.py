"""The coach's benchmark step in production (8.00.00, G249): a proposed skill version measured in an agent session of
its own, and the gate's verdict recorded on it.

A case's check runs code a model wrote. In a Lambda a child process could read the function's credentials, so the
checks never run here: like a Kiro key's models listing (kiro_models_run.py), ``step``

1. at its first invocation (handed on by the coach's ``_learn_from``, runtime/handler.py, once the coach proposed a
   version): prepares the request (``Ports.prepare``: the proposed version, its base, the connection's own cases,
   benchmark/exchange.py); a version that cannot be measured (none proposed by the coach, no base, its expected case
   not among the role's cases) is answered ``not_measured`` and nothing starts. Then (8.00.00, review engineering-12;
   the owner's decision #13) admits it on Learn's budget for the run (``Ports.allowed``): its worst case, its cases x 2
   skills x a case's token budget (benchmark/limits.py ``CASE_TOKENS_IN`` / ``CASE_TOKENS_OUT``, which the session
   holds each case to: benchmark/case_budget.py) at the role model's price, plus its session's ``MAX_SESSION_SECONDS``, must fit
   what is left of Learn's share (else ``held``, nothing written). Only then is the request written, once, under the
   run's ``_bench/`` keys (``Ports.write_request``: one already there is a step that started before, ``not_measured``);
2. starts a VM of its own for the version's role, as an agent of the failed run (``<role>-999``, the run's ``ws``,
   ``run`` and ``connection`` tags), hands it a **benchmark session** (launcher.py ``bench_for``: Bedrock and the run's
   objects only) and starts ``harness.py benchmark`` there (runtime/harness/benchmark_cmd.py), which runs every check
   as ``code`` without network;
3. polls the exec for at most ``STEP_SECONDS`` and hands itself on with its state alone, until the exec ends or
   ``CAP_SECONDS`` pass (``capped``);
4. once it ended: reads the scorecards the session wrote under its own keys, decides (benchmark/gate.py: no regression,
   a gain on the expected case) and records the verdict on the version (``Ports.record``: skills/store.py
   ``record_benchmark`` as the platform's step, once). An administrator still accepts or rejects the version;
5. **always ends the VM**, in a ``finally`` on every way out (recorded, capped, an exec that failed, a result that does
   not read, a refused record, an exception); only a hand-on that went through leaves it running, for the next step.
   The VM's own idle timeout is the backstop only. Once ended, what it spent is booked in the run's Learn spend, on
   every way out (8.00.00, the owner's decision #13): the tokens (``Ports.spend``: the larger of the result's and the
   session's running count, ``Ports.running``, which it writes as each answer comes, so a session cut short is
   counted too) and the VM's seconds since the benchmark started (``Ports.session_spend``, priced as every session's).

``step`` never raises once a VM may exist (an asynchronous invoke's retry would start a second one). The runtime, the
sessions, the stores, the hand-on and the clock are passed in (``Ports``), so each way out has its test
(test/test_benchmark_run.py).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Any, Final

from engineering.benchmark.cases import BenchmarkError
from engineering.benchmark.exchange import BenchResult, read_result
from engineering.benchmark.gate import benchmark_run, decide
from engineering.runtime.interface import (
    ROLES,
    Command,
    HandedSession,
    RuntimeRefused,
    RuntimeSession,
    check_id,
    check_run_id,
)
from engineering.runtime.step_time import StepPorts, guarded_step, resumed_vm, step_deadline
from engineering.skills.model import BenchmarkRun
from shared.logging import logger
from shared.status_words import DONE

__all__ = ['MAX_SESSION_SECONDS', 'Ports', 'Prepared', 'State', 'step']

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
#: (8.00.00) The most seconds a benchmark's VM is booked for and admitted on: its cap, and the step that finds it past.
MAX_SESSION_SECONDS: Final = CAP_SECONDS + STEP_SECONDS
#: The benchmark session's agent index (of the failed run: no agent of a run is launched past index 99).
BENCH_INDEX: Final = 999
TASK_ID: Final = 'benchmark'
MAX_VERSION: Final = 999_999
#: The comment a record carries at most (skills/model.py ``Reason``'s bound).
MAX_COMMENT: Final = 2_000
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
    #: (8.00.00) The request's body, written only once the benchmark is admitted, and how many cases it may run at most
    #: (the role's shipped cases and the connection's live ones): what admission sizes its worst case on.
    body: str = ''
    cases: int = 0


@dataclass(frozen=True, kw_only=True)
class Ports(StepPorts[State]):
    """What a step reaches beside every one-VM step's ports (step_time.py ``StepPorts``): the benchmark session, the
    request's preparation, Learn's budget and spend, the result's read and the record."""

    bench_session: Callable[[State], HandedSession]
    prepare: Callable[[State], Prepared]
    #: Why Learn's budget holds the run's benchmark of that many cases at most ('' when it does not).
    allowed: Callable[[State, int], str]
    #: The request written once at its key (False: one is there already).
    write_request: Callable[[str, str], bool]
    read: Callable[[State], bytes | None]
    record: Callable[[State, BenchmarkRun, str], None]
    spend: Callable[[State, int, int], None]
    #: The session's running count (its tokens so far, both skills'), ``(0, 0)`` before any.
    running: Callable[[State], tuple[int, int]]
    #: The VM's seconds, priced and booked.
    session_spend: Callable[[State, int], None]


@dataclass
class _Held:
    state: State
    vm: RuntimeSession | None
    handed: bool = False
    #: The tokens the readable result counted (None: none read this step).
    result_tokens: tuple[int, int] | None = None


def _start(held: _Held, ports: Ports) -> str:
    """The benchmark's first step (the module's doc, 1 and 2): '' once its VM runs, else its outcome."""
    prepared = ports.prepare(held.state)
    if prepared.not_measured:
        logger.info('engineering benchmark: the version is not measured',
                    extra=_extra(held.state, reason=prepared.not_measured))
        return NOT_MEASURED
    refused = ports.allowed(held.state, prepared.cases)
    if refused:
        logger.info('engineering benchmark: Learn\'s budget holds it', extra=_extra(held.state, reason=refused))
        return HELD
    if not ports.write_request(prepared.request_key, prepared.body):
        logger.info('engineering benchmark: the version is not measured',
                    extra=_extra(held.state, reason='a benchmark of this version started already'))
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
    """'' while the exec runs and this step has time; ``capped`` past the cap; ``DONE`` once it ended (0),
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
            return DONE if done.ok else FAILED
        if ports.clock() - held.state.started_at >= CAP_SECONDS:
            return CAPPED
        ports.sleep(POLL_SECONDS)
    return ''


def _finish(held: _Held, ports: Ports) -> str:
    """The scorecards read, the gate decided and recorded (the module's doc, 4); the tokens the result counted kept
    for the booking (5)."""
    state = held.state
    body = ports.read(state)
    if body is None:
        logger.warning('engineering benchmark: the session wrote no result', extra=_extra(state))
        return FAILED
    try:
        result = read_result(body)
    except BenchmarkError as refused:
        logger.warning('engineering benchmark: the result is not one the gate decides',
                       extra=_extra(state, reason=str(refused)[:300]))
        return FAILED
    # (8.00.00 review: the tokens a readable result spent are booked whatever the gate makes of it: at the VM's end)
    held.result_tokens = _tokens(result)
    try:
        verdict = decide(result.baseline, result.candidate, state.failure_case)
    except BenchmarkError as refused:
        logger.warning('engineering benchmark: the gate could not decide the result (its tokens are booked)',
                       extra=_extra(state, reason=str(refused)[:300]))
        return FAILED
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
    deadline = step_deadline(ports.clock, ports.time_left, step=STEP_SECONDS, reserve=RESERVE_SECONDS)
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
    return _finish(held, ports) if polled == DONE else polled


def step(state: State, ports: Ports) -> dict[str, str]:
    """One step of the benchmark (the module's doc): ``{outcome}``, one of ``recorded``, ``not_measured``, ``held``,
    ``capped``, ``failed``, ``record_failed`` or ``handed_on``."""
    held = _Held(state=state, vm=resumed_vm(state))
    outcome = guarded_step(held, ports, _advance, _failed, _terminate)
    if outcome == CAPPED:
        logger.warning('engineering benchmark: capped; nothing recorded', extra=_extra(state))
    return {'outcome': outcome}


def _failed(held: _Held, _ports: Ports, error: Exception) -> str:
    logger.warning('engineering benchmark: a step failed', extra=_extra(held.state, error_type=type(error).__name__))
    return FAILED


def _terminate(held: _Held, ports: Ports, vm: RuntimeSession) -> None:
    try:
        ports.runtime.terminate(vm)
    except Exception as error:  # noqa: BLE001 - the VM's idle timeout is the backstop
        logger.warning('engineering benchmark: its VM could not be ended; its idle timeout ends it',
                       extra=_extra(held.state, error_type=type(error).__name__))
    _book(held, ports)


def _book(held: _Held, ports: Ports) -> None:
    """What the ended session spent, in the run's Learn spend (the module's doc, 5): its tokens, the larger of the
    result's and its running count (a case its budget stopped is in the running count only), then its VM's seconds.
    Never raised: each part that fails is logged, the other still booked."""
    state = held.state
    try:
        running = ports.running(state)
    except Exception as error:  # noqa: BLE001 - the result's count, or nothing, is booked instead
        logger.warning('engineering benchmark: its running count could not be read',
                       extra=_extra(state, error_type=type(error).__name__))
        running = (0, 0)
    counted = held.result_tokens or (0, 0)
    for what, book in (('tokens', lambda: ports.spend(state, max(counted[0], running[0]), max(counted[1], running[1]))),
                       ('seconds', lambda: ports.session_spend(state, _seconds(state, ports)))):
        try:
            book()
        except Exception as error:  # noqa: BLE001 - logged: the run's spend misses that part
            logger.warning('engineering benchmark: its spend could not be booked',
                           extra=_extra(state, part=what, error_type=type(error).__name__))


def _seconds(state: State, ports: Ports) -> int:
    """The benchmark's seconds since it started (its VM's at most: an upper bound), whole, within its cap."""
    return max(0, min(int(ports.clock() - state.started_at) + 1, MAX_SESSION_SECONDS))

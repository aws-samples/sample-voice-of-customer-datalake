"""The benchmark step's ports on the runtime's clients (8.00.00, G249; runtime/benchmark_wiring.py ``ports_for``,
``ports_from_env``): the VM's spec and session, Learn's budget and spend, the result's read and record, the hand-on
(only by the runtime function), and a version the platform does not measure (no longer proposed, no base, a role no
case runs)."""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

import pytest

from engineering.benchmark.case_budget import count_body, count_key, running_prefix
from engineering.benchmark.connection_cases import CaseStore
from engineering.benchmark.exchange import MAX_RESULT_BYTES
from engineering.benchmark.limits import CASE_TOKENS_IN, CASE_TOKENS_OUT
from engineering.runtime import benchmark_wiring
from engineering.runtime.benchmark_run import MAX_SESSION_SECONDS, State
from engineering.runtime.benchmark_wiring import ARGV, LANGUAGE, ports_for, ports_from_env, prepare_with, worst_usd
from engineering.runtime.caps import STANDARD_SIZE, SessionPricing, SessionRates
from engineering.runtime.harness.skills import SKILLS
from engineering.runtime.interface import RuntimeRefused
from engineering.skills.store import PlatformStep, SkillStore
from engineering.skills.test.test_store import coach_version, store
from engineering.spend import MICROVM, Usage
from engineering.test.fake_clients import OnceObjects, RecordingReads

__all__ = ['store']   # (the fixture, taken from the store's tests)

RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0AB'
SHA = 'c3' * 20
STATE = State(run_id=RUN, failure='t-1#1#no_go', connection='conn-harbor', role='fixer', version=1, started_at=0,
              commit=SHA)


@dataclass
class _Launcher:
    asked: list[dict[str, Any]] = field(default_factory=list)

    def bench_for(self, **who: Any) -> str:
        self.asked.append(who)
        return 'session'


#: The sessions' rates of the fake supervisor: $0.36 an hour of a session running (a vCPU's alone).
VCPU_HOUR = Decimal('0.36')


@dataclass
class _Sessions:
    pricing: SessionPricing = field(default_factory=lambda: SessionPricing(
        rates=SessionRates(VCPU_HOUR, Decimal(0), Decimal(0), Decimal(0))))


@dataclass
class _Supervisor:
    launcher: _Launcher = field(default_factory=_Launcher)
    bucket: str = 'run-cache'
    workspace_bucket: str = 'eng-workspace'
    sessions: _Sessions = field(default_factory=_Sessions)


def _price(model: str, tokens_in: int, tokens_out: int) -> Decimal:
    """$1 a million tokens in and $5 a million out, whatever the model."""
    assert model == 'm-fixer'
    return (Decimal(tokens_in) + 5 * Decimal(tokens_out)) / 1_000_000


@dataclass
class _Budget:
    recorded: list[tuple[str, str, int, int]] = field(default_factory=list)
    used: list[tuple[str, str, Usage]] = field(default_factory=list)
    admitted: list[tuple[str, float, Decimal, str]] = field(default_factory=list)
    price: Any = _price

    def admits(self, run_id: str, share: float, worst: Decimal, what: str) -> str:
        self.admitted.append((run_id, share, worst, what))
        return f'{run_id} {share} {worst} {what}'

    def record(self, run_id: str, model: str, tokens_in: int, tokens_out: int) -> None:
        self.recorded.append((run_id, model, tokens_in, tokens_out))

    def record_usage(self, run_id: str, model: str, usage: Usage) -> None:
        self.used.append((run_id, model, usage))


@dataclass
class _Skills:
    recorded: list[tuple[Any, ...]] = field(default_factory=list)

    def record_benchmark(self, *args: Any) -> None:
        self.recorded.append(args)


def _ports(budget: _Budget | None = None, **overrides: Any) -> Any:
    options: dict[str, Any] = {
        'supervisor': _Supervisor(), 'runtime': object(), 'skills': _Skills(), 'cases': object(),
        'workspace': RecordingReads(b'{}'), 'budget': budget, 'share': lambda _run: 0.25, 'price_model': lambda role: f'm-{role}',
        'commit': lambda _run: SHA, 'hand_on': lambda _event: None, 'clock': lambda: 0.0, 'sleep': lambda _s: None,
        'time_left': None}
    return ports_for(**{**options, **overrides})


def test_the_vm_runs_the_python_image_with_its_roles_egress_and_a_benchmark_session() -> None:
    supervisor = _Supervisor()
    ports = _ports(supervisor=supervisor)
    spec = ports.spec(STATE)
    assert (spec.run_id, spec.agent_id, spec.role, spec.language, spec.connection, spec.commit, spec.workspace_bucket) == (
        RUN, STATE.agent_id, 'fixer', LANGUAGE, 'conn-harbor', SHA, 'eng-workspace')
    assert spec.egress
    assert ports.bench_session(STATE) == 'session'
    assert supervisor.launcher.asked == [{'role': 'fixer', 'connection': 'conn-harbor', 'run_id': RUN,
                                          'agent_id': STATE.agent_id}]
    assert ports.argv == ARGV
    assert ARGV[-1] == 'benchmark'


def test_learns_budget_holds_and_counts_the_sessions_tokens_at_the_skills_model() -> None:
    budget = _Budget()
    ports = _ports(budget)
    ports.spend(STATE, 0, 0)   # (nothing spent: nothing recorded)
    ports.spend(STATE, 10, 2)
    assert budget.recorded == [(RUN, 'm-fixer', 10, 2)]
    unbudgeted = _ports(None)
    assert unbudgeted.allowed(STATE, 4) == ''
    unbudgeted.spend(STATE, 10, 2)   # (no budget: nothing to count, no error)
    unbudgeted.session_spend(STATE, 60)


def test_a_benchmark_is_admitted_on_its_cases_times_two_skills_times_a_cases_budget_and_its_capped_seconds() -> None:
    # (8.00.00, review engineering-12; the owner's decision #13)
    budget = _Budget()
    _ports(budget).allowed(STATE, 4)
    one_case = _price('m-fixer', CASE_TOKENS_IN, CASE_TOKENS_OUT)
    vm = VCPU_HOUR * STANDARD_SIZE.vcpus * MAX_SESSION_SECONDS / 3600
    [(run_id, share, worst, what)] = budget.admitted
    assert (run_id, share, what) == (RUN, 0.25, 'a benchmark of 4 cases')
    assert worst == one_case * 4 * 2 + vm
    assert worst == worst_usd(_price, lambda _role, seconds: VCPU_HOUR * STANDARD_SIZE.vcpus * seconds / 3600,
                              'm-fixer', 'fixer', 4)


def test_the_vms_seconds_are_priced_at_the_sessions_rates_and_booked_under_microvm() -> None:
    budget = _Budget()
    _ports(budget).session_spend(STATE, 3600)
    _ports(budget).session_spend(STATE, 0)   # (none: nothing booked)
    [(run_id, model, usage)] = budget.used
    assert (run_id, model, usage.microvm_seconds, usage.tokens_in, usage.tokens_out) == (RUN, MICROVM, 3600, 0, 0)
    assert usage.usd == VCPU_HOUR * STANDARD_SIZE.vcpus


def test_the_running_count_is_read_beside_the_result_by_key_and_the_request_written_once() -> None:
    state = dataclasses.replace(STATE, result_key='ws/default/runs/r/fixer-999/_bench/attempt-1/v000001.json')
    prefix = running_prefix(state.result_key)
    objects = {count_key(prefix, number): count_body(number * 10, number) for number in range(1, 6)}
    reads: list[str] = []

    @dataclass
    class _Objects:
        def read_bytes(self, key: str, limit: int) -> bytes | None:
            assert limit == benchmark_wiring.MAX_COUNT_BYTES
            reads.append(key)
            return objects.get(key)

    assert _ports(workspace=_Objects()).running(state) == (50, 5)
    assert all(key.startswith(prefix) for key in reads)
    assert _ports(workspace=_Objects()).running(STATE) == (0, 0)   # (no result key: nothing to read)
    once = OnceObjects()
    ports = _ports(workspace=once)
    assert ports.write_request('ws/default/runs/r/_bench/fixer-v000001.json', '{}') is True
    assert ports.write_request('ws/default/runs/r/_bench/fixer-v000001.json', '{"again": 1}') is False
    assert once.objects == {'ws/default/runs/r/_bench/fixer-v000001.json': '{}'}   # (never a second session)


def test_the_result_is_read_at_its_key_and_recorded_as_the_platforms_step() -> None:
    workspace, skills = RecordingReads(b'{}'), _Skills()
    ports = _ports(workspace=workspace, skills=skills)
    with pytest.raises(RuntimeRefused, match='no result key'):
        ports.read(STATE)
    assert ports.read(dataclasses.replace(STATE, result_key='ws/default/x.json')) == b'{}'
    assert workspace.reads == [('ws/default/x.json', MAX_RESULT_BYTES)]
    run = object()
    ports.record(STATE, run, 'gate passed')
    [(ws, connection, role, version, recorded, step, comment)] = skills.recorded
    assert (ws, connection, role, version, recorded, comment) == ('default', 'conn-harbor', 'fixer', 1, run,
                                                                 'gate passed')
    assert isinstance(step, PlatformStep)


@dataclass(frozen=True)
class _Run:
    commit: str


@dataclass
class _Runs:
    commits: dict[str, str]

    def get(self, run_id: str) -> _Run | None:
        commit = self.commits.get(run_id)
        return None if commit is None else _Run(commit)


@dataclass
class _Learning:
    budget: Any = None


def test_from_the_env_the_hand_on_is_the_runtime_functions_own_and_the_commit_the_runs(
        monkeypatch: pytest.MonkeyPatch) -> None:
    from shared import aws
    sent: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setenv('ENGINEERING_TABLE', 'voc-engineering')
    monkeypatch.setenv('ENGINEERING_WORKSPACE_BUCKET', 'eng-workspace')
    monkeypatch.setattr(aws, 'get_dynamodb_client', object)
    monkeypatch.setattr(aws, 'get_s3_client', object)
    monkeypatch.setattr(aws, 'invoke_lambda_async', lambda name, event: sent.append((name, event)))
    common: dict[str, Any] = {'supervisor': _Supervisor(), 'runtime': object(), 'learning': _Learning(),
                              'share': lambda _run: 0.5, 'runs': _Runs({RUN: SHA}), 'clock': lambda: 0.0,
                              'sleep': lambda _s: None}
    ports = ports_from_env(function_name='voc-engineering-runtime', remaining_ms=lambda: 5000, **common)
    ports.hand_on({'action': 'benchmark'})
    assert sent == [('voc-engineering-runtime', {'action': 'benchmark'})]
    assert ports.time_left is not None
    assert ports.time_left() == 5.0
    unnamed = ports_from_env(function_name='', remaining_ms=None, **common)
    assert unnamed.time_left is None
    with pytest.raises(RuntimeRefused, match='only by the runtime function'):
        unnamed.hand_on({'action': 'benchmark'})


def test_a_roles_tokens_are_priced_at_its_shipped_skills_model() -> None:
    priced = benchmark_wiring._skill_model
    assert priced('fixer') == SKILLS['fixer'].model
    assert priced('no-such-role') == ''


@pytest.mark.parametrize(('change', 'why'), [
    ({'status': 'accepted'}, 'no longer proposed'),
    ({'base': None}, 'no base'),
    ({'role': 'coach'}, 'no benchmark case runs the coach'),
], ids=['accepted', 'no-base', 'no-case-runs-the-role'])
def test_a_version_the_platform_does_not_measure_says_why(store: SkillStore, monkeypatch: pytest.MonkeyPatch,
                                                          change: dict[str, Any], why: str) -> None:
    found = dataclasses.replace(coach_version(store), **change)
    monkeypatch.setattr(SkillStore, 'version', lambda _store, *_where: found)
    prepared = prepare_with(store, CaseStore(store.client, store.table), lambda _run: SHA)(STATE)
    assert why in prepared.not_measured

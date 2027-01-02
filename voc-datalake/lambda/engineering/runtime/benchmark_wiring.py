"""The benchmark step's ports on voc-engineering-runtime's own clients (8.00.00, G249; runtime/benchmark_run.py).

``ports_for`` builds what ``benchmark_run.step`` reaches, from what the runtime's handler holds (its supervisor's
launcher and buckets, the listing's bounded AgentCore runtime, Learn's budget and settings, its hand-on), so the handler
adds two lines and this module keeps the stores:

- ``prepare``: the proposed version and its base read from the skills store (a version the coach proposed, still
  proposed, unmeasured, with a base and an expected case, of a role a benchmark case runs: else ``not_measured``), the
  connection's live cases (benchmark/connection_cases.py), the request's body and how many cases it may run at most
  (the role's shipped cases, by the bundle's evals, and the connection's live ones);
- ``write_request``: the request written once under the run's ``_bench/`` keys (a request already there is a step
  that started before: ``not_measured``, never a second session);
- ``read``: the session's answer at its own key (``None`` when it is not there: 403 read as missing, no listing), and
  ``running``: its running count beside it (benchmark/case_budget.py ``latest``, by key, no listing either);
- ``record``: ``SkillStore.record_benchmark`` as the platform's benchmark step (``PlatformStep``), written by
  voc-engineering-proposals (stream A4: proposals/stores.py ``ProposingSkillStore``; this role only reads a skill's
  rows);
- ``allowed``, ``spend`` and ``session_spend``: Learn's share of the run's cost cap (learning/budget.py). A benchmark
  is admitted on its worst case (8.00.00, the owner's decision #13, ``worst_usd``): its cases x 2 skills x a case's
  token budget at the skill's model's price, plus its VM's ``MAX_SESSION_SECONDS`` at the sessions' rates
  (runtime/caps.py ``SessionPricing``); its tokens are booked at that model's price, its VM's seconds under the
  ledger's ``microvm``.
"""
from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Final

from engineering.benchmark.case_budget import count_key, latest, running_prefix
from engineering.benchmark.cases import ROLE_OF
from engineering.benchmark.connection_cases import CaseStore
from engineering.benchmark.exchange import MAX_RESULT_BYTES, BenchRequest
from engineering.benchmark.limits import CASE_TOKENS_IN, CASE_TOKENS_OUT
from engineering.connectors.identity import current_ws
from engineering.orchestration import bundle
from engineering.runtime import egress
from engineering.runtime.benchmark_run import MAX_SESSION_SECONDS, TASK_ID, Ports, Prepared, State
from engineering.runtime.checkpoints import artifact_prefix, run_prefix
from engineering.runtime.harness.skills import HARNESS_ENTRY, SKILLS
from engineering.runtime.interface import AgentRuntime, AgentSpec, RuntimeRefused
from engineering.skills.model import BenchmarkRun, SkillError
from engineering.skills.store import PROPOSED, PlatformStep, SkillStore, SkillVersion
from engineering.spend import MICROVM, Usage

#: The image a benchmark runs in: the python one holds both of a check's tools (python3 and node: its Dockerfile).
LANGUAGE: Final = 'python'
ARGV: Final = (*HARNESS_ENTRY[:-1], 'benchmark')
#: The skills one benchmark runs on each case: the baseline and the candidate.
SKILLS_MEASURED: Final = 2
#: A running count object's bound (its body is a few dozen bytes).
MAX_COUNT_BYTES: Final = 1024


def shipped_cases(role: str) -> int:
    """How many shipped cases ``role`` runs (the bundle's evals of its kinds, ``cases.ROLE_OF``; the images hold the
    same cases: benchmark_cmd.py ``EVALS``)."""
    kinds = {kind for kind, runs in ROLE_OF.items() if runs == role}
    return sum(1 for case in bundle.load()['evals'] if case.get('kind') in kinds)


def worst_usd(price: Callable[[str, int, int], Decimal], session: Callable[[str, int], Decimal], model: str,
              role: str, cases: int) -> Decimal:
    """The most a benchmark of ``cases`` cases can cost (the module's doc): each case's budget for each skill at
    ``model``'s price, and its VM's capped seconds."""
    tokens = price(model, CASE_TOKENS_IN, CASE_TOKENS_OUT) * cases * SKILLS_MEASURED
    return tokens + session(role, MAX_SESSION_SECONDS)


def request_key(state: State) -> str:
    """The request's key, the runtime's own under the run (``ws/<ws>/runs/<run>/_bench/<role>-v<nnnnnn>.json``): the
    session's role reads it (the run's keys), no agent writes it (its own keys only)."""
    return f'{run_prefix(state.run_id)}_bench/{state.role}-v{state.version:06d}.json'


def result_key(state: State, commit: str) -> str:
    """Where the session answers: its own agent keys at the run's commit
    (``…/<role>-999/commits/<sha>/_bench/attempt-1/v<nnnnnn>.json``)."""
    return f'{artifact_prefix(state.run_id, state.agent_id, commit, 1, "bench")}v{state.version:06d}.json'


def _measurable(found: SkillVersion) -> str:
    """Why the version is not measured here ('' when it is)."""
    if found.proposed_by_kind != 'agent':
        return "the platform measures a coach's version only"
    if found.status != PROPOSED or found.benchmark_run is not None:
        return 'the version is no longer proposed, or is measured already'
    if found.base is None or not found.expected_case:
        return 'the version names no base or no expected case'
    if found.role not in ROLE_OF.values():
        return f'no benchmark case runs the {found.role}'
    return ''


def prepare_with(skills: SkillStore, cases: CaseStore, commit: Callable[[str], str]) -> Callable[[State], Prepared]:
    """``Ports.prepare`` on these stores (the module's doc); ``commit``: the run's commit, by its id."""

    def prepare(state: State) -> Prepared:
        ws = current_ws()
        try:
            found = skills.version(ws, state.connection, state.role, state.version)
        except SkillError as refused:
            return Prepared(not_measured=str(refused)[:300])
        why = _measurable(found)
        if why or found.base is None:
            return Prepared(not_measured=why or 'no base')
        base = skills.version(ws, found.base.connection, state.role, found.base.version)
        sha = commit(state.run_id)
        if not sha:
            return Prepared(not_measured='the run names no commit')
        answer_at = result_key(state, sha)
        live = cases.live_cases(ws, state.connection)
        request = BenchRequest(role=state.role, failure_case=found.expected_case, baseline=base.skill.to_record(),
                               candidate=found.skill.to_record(), connection_cases=live, result_key=answer_at)
        return Prepared(commit=sha, failure_case=found.expected_case, request_key=request_key(state),
                        result_key=answer_at, body=request.to_body().decode('utf-8'),
                        cases=shipped_cases(state.role) + len(live))

    return prepare


@dataclass(frozen=True)
class _LearnSpend:
    """Learn's share of the run's cost cap as the step reaches it (the module's doc): ``budget`` None counts nothing."""

    budget: Any
    share: Callable[[str], float]
    price_model: Callable[[str], str]
    pricing: Any

    def vm_usd(self, role: str, seconds: int) -> Decimal:
        return Decimal(self.pricing.cost(role, running=seconds, held=0).usd)

    def allowed(self, state: State, count: int) -> str:
        if self.budget is None:
            return ''
        worst = worst_usd(self.budget.price, self.vm_usd, self.price_model(state.role), state.role, count)
        return str(self.budget.admits(state.run_id, self.share(state.run_id), worst, f'a benchmark of {count} cases'))

    def spend(self, state: State, tokens_in: int, tokens_out: int) -> None:
        if self.budget is not None and (tokens_in or tokens_out):
            self.budget.record(state.run_id, self.price_model(state.role), tokens_in, tokens_out)

    def session_spend(self, state: State, seconds: int) -> None:
        if self.budget is not None and seconds > 0:
            self.budget.record_usage(state.run_id, MICROVM,
                                     Usage(usd=self.vm_usd(state.role, seconds), microvm_seconds=seconds))


@dataclass(frozen=True)
class _BenchObjects:
    """The benchmark's objects in the workspace bucket: its request (written once), its result and its running count
    (each read by key, no listing)."""

    workspace: Any

    def write_request(self, key: str, body: str) -> bool:
        return bool(self.workspace.put_once(key, body, 'application/json'))

    def read(self, state: State) -> bytes | None:
        if not state.result_key:
            raise RuntimeRefused('the benchmark names no result key')
        found: bytes | None = self.workspace.read_bytes(state.result_key, MAX_RESULT_BYTES)
        return found

    def running(self, state: State) -> tuple[int, int]:
        if not state.result_key:
            return 0, 0
        prefix = running_prefix(state.result_key)
        return latest(lambda number: self.workspace.read_bytes(count_key(prefix, number), MAX_COUNT_BYTES))


def ports_for(*, supervisor: Any, runtime: AgentRuntime, skills: SkillStore, cases: CaseStore, workspace: Any,
              budget: Any, share: Callable[[str], float], price_model: Callable[[str], str],
              commit: Callable[[str], str], hand_on: Callable[[dict[str, Any]], None], clock: Callable[[], float],
              sleep: Callable[[float], None], time_left: Callable[[], float] | None) -> Ports:
    """The step's ports (the module's doc). ``price_model``: the model a role's tokens are priced at (its skill's);
    the VM's seconds at the supervisor's session pricing (``supervisor.sessions.pricing``)."""
    learn = _LearnSpend(budget, share, price_model, supervisor.sessions.pricing)
    objects = _BenchObjects(workspace)

    def spec(state: State) -> AgentSpec:
        allowlist = egress.egress_allowlist(role=state.role, language=LANGUAGE,
                                            region=os.environ.get('AWS_REGION', 'us-east-1'), bucket=supervisor.bucket,
                                            workspace_bucket=supervisor.workspace_bucket)
        return AgentSpec(run_id=state.run_id, agent_id=state.agent_id, role=state.role, task_id=TASK_ID,
                         language=LANGUAGE, egress=allowlist, connection=state.connection, commit=state.commit,
                         workspace_bucket=supervisor.workspace_bucket)

    def bench_session(state: State) -> Any:
        return supervisor.launcher.bench_for(role=state.role, connection=state.connection, run_id=state.run_id,
                                             agent_id=state.agent_id)

    def record(state: State, run: BenchmarkRun, comment: str) -> None:
        skills.record_benchmark(current_ws(), state.connection, state.role, state.version, run, PlatformStep(), comment)

    return Ports(runtime=runtime, bench_session=bench_session, spec=spec, prepare=prepare_with(skills, cases, commit),
                 allowed=learn.allowed, write_request=objects.write_request, read=objects.read, record=record,
                 spend=learn.spend, running=objects.running, session_spend=learn.session_spend, hand_on=hand_on,
                 argv=ARGV, clock=clock, sleep=sleep, time_left=time_left)


def _skill_model(role: str) -> str:
    """The model a role's benchmark tokens are priced at: its card's (the coach never changes a skill's model)."""
    shipped = SKILLS.get(role)
    return shipped.model if shipped is not None else ''


def ports_from_env(*, supervisor: Any, runtime: AgentRuntime, learning: Any, share: Callable[[str], float],
                   runs: Any, function_name: str, clock: Callable[[], float], sleep: Callable[[float], None],
                   remaining_ms: Callable[[], int] | None) -> Ports:
    """``ports_for`` on this function's table and workspace bucket (``ENGINEERING_TABLE``,
    ``ENGINEERING_WORKSPACE_BUCKET``), Learn's budget (``learning.budget``) and its own hand-on: an asynchronous
    invoke of ``function_name`` (none: the step is refused, never run here)."""
    from engineering.proposals.stores import ProposingSkillStore, proposal_writer
    from engineering.workspace.store import WorkspaceStore
    from shared.aws import get_dynamodb_client, get_s3_client, invoke_lambda_async
    from shared.engineering_scope import scoped_request
    client, table = get_dynamodb_client(), os.environ['ENGINEERING_TABLE']
    # (no ListBucket: a result never written answers 403, read as missing)
    workspace = WorkspaceStore(get_s3_client(), os.environ['ENGINEERING_WORKSPACE_BUCKET'], denied_is_missing=True)

    def hand_on(event: dict[str, Any]) -> None:
        if not function_name:
            raise RuntimeRefused('a benchmark is handed on only by the runtime function')
        invoke_lambda_async(function_name, scoped_request(event))

    def commit(run_id: str) -> str:
        run = runs.get(run_id)
        return str(run.commit) if run is not None else ''

    # (stream A4) the record through voc-engineering-proposals: this role holds no write on a skill's rows
    skills = ProposingSkillStore(client, table, writer=proposal_writer(client, table))
    return ports_for(supervisor=supervisor, runtime=runtime, skills=skills,
                     cases=CaseStore(client, table), workspace=workspace, budget=learning.budget, share=share,
                     price_model=_skill_model, commit=commit, hand_on=hand_on, clock=clock, sleep=sleep,
                     time_left=(lambda: remaining_ms() / 1000) if remaining_ms is not None else None)

"""moto's S3 and voc-agents, fakes of the ports the runtime does not own, and a supervisor on the local fake."""
import functools
import json
import sys
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

import boto3
import pytest
from moto import mock_aws

from engineering.runtime.caps import Timings
from engineering.runtime.checkout_cache import Found
from engineering.runtime.checkpoints import CheckpointReader
from engineering.runtime.interface import ROLES, AgentSpec, Command
from engineering.runtime.launcher import Launcher
from engineering.runtime.ports import Budget, BudgetAlert, FlowStop, Lease
from engineering.runtime.runs import RunCaps, RunStore
from engineering.runtime.sessions import AgentSession, SessionStore
from engineering.runtime.supervisor import Supervisor
from engineering.runtime.test.local_runtime import LocalAgentRuntime
from shared.test.moto_tables import create_pk_sk_table

BUCKET = 'voc-raw-test'
#: voc-eng-workspace's stand-in, where the handler's wiring writes and reads the agents' keys.
WORKSPACE_BUCKET = 'voc-eng-workspace-test'
TABLE = 'voc-engineering-test'
RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0AB'
COMMIT = 'a' * 40
ROLE_ARN_PREFIX = 'arn:aws:iam::111111111111:role/'
ROLE_ARNS = {role: f'{ROLE_ARN_PREFIX}voc-engineering-{role}' for role in ROLES}
#: ENGINEERING_AGENT_ROLES as the stack writes it (launcher.py agent_role_arns): the prefix and each role's name.
AGENT_ROLES_ENV = json.dumps({'arn_prefix': ROLE_ARN_PREFIX,
                              'names': {role: arn.removeprefix(ROLE_ARN_PREFIX) for role, arn in ROLE_ARNS.items()}})


@dataclass
class FakeSts:
    calls: list[dict[str, Any]] = field(default_factory=list)
    clock: list[float] = field(default_factory=lambda: [1000.0])

    def assume_role(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {'Credentials': {'AccessKeyId': 'ASIAFAKEFAKEFAKE', 'SecretAccessKey': 'fake-secret',
                                'SessionToken': f'fake-session-{len(self.calls)}',
                                'Expiration': self.clock[0] + kwargs['DurationSeconds']}}


@dataclass
class FakeBoard:
    leases: dict[str, Lease] = field(default_factory=dict)
    reposted: list[tuple[str, str]] = field(default_factory=list)
    attempts: list[int] = field(default_factory=list)
    refreshed: list[tuple[str, str, int]] = field(default_factory=list)
    #: What a refresh answers (False: the task is not the holder's any more).
    refreshes: bool = True

    def lease(self, run_id: str, task_id: str) -> Lease | None:
        return self.leases.get(f'{run_id}/{task_id}')

    def refresh(self, run_id: str, task_id: str, *, agent_id: str, attempt: int) -> bool:
        self.refreshed.append((f'{run_id}/{task_id}', agent_id, attempt))
        return self.refreshes

    def repost(self, run_id: str, task_id: str, reason: str, *, attempt: int) -> None:
        self.reposted.append((f'{run_id}/{task_id}', reason))
        self.attempts.append(attempt)


@dataclass
class FakeBus:
    events: list[dict[str, Any]] = field(default_factory=list)

    def emit(self, run_id: str, to: str, kind: str, summary: str, refs: Mapping[str, str] | None = None, *,
             task_id: str = '', attempt: int = 1) -> None:
        self.events.append({'run_id': run_id, 'to': to, 'kind': kind, 'summary': summary, 'refs': dict(refs or {}),
                            'task_id': task_id, 'attempt': attempt})

    def kinds(self) -> list[str]:
        return [event['kind'] for event in self.events if event['kind'] != 'run.health']


@dataclass
class FakeControl:
    spend: Budget = field(default_factory=lambda: Budget(tokens=0, cost_usd=0.0, max_tokens=None, max_cost_usd=None))
    stops: set[str] = field(default_factory=set)
    humans: list[tuple[str, str]] = field(default_factory=list)
    #: The plain-words detail the last decision point of each run was given with (7.51.03), when it had one.
    details: dict[str, str] = field(default_factory=dict)
    started: int = 0
    #: The alert the next tick's check gives (None: no alert); ``sent``, each one the supervisor closed.
    alert: BudgetAlert | None = None
    sent: list[BudgetAlert] = field(default_factory=list)
    released: list[BudgetAlert] = field(default_factory=list)
    #: The runs started with a coordinator to launch, and when (``coordinator_awaited``).
    awaited: dict[str, int] = field(default_factory=dict)
    #: The runs among them whose checkout fill began since (``coordinator_awaited``'s second answer).
    filling: set[str] = field(default_factory=set)
    #: The decision point each run's flow waits at (``flow_stop``): none by default.
    flow_points: dict[str, str] = field(default_factory=dict)
    #: (7.71.02) The runs whose flow finished (``flow_finished``), and each run ended done (``end_done``).
    finished_flows: set[str] = field(default_factory=set)
    ended: set[str] = field(default_factory=set)

    def budget(self, run_id: str) -> Budget:
        assert run_id
        return self.spend

    def started_at(self, run_id: str) -> int:
        assert run_id
        return self.started

    def stop_requested(self, run_id: str) -> bool:
        return run_id in self.stops

    def needs_human(self, run_id: str, reason: str, detail: str = '') -> None:
        self.humans.append((run_id, reason))
        if detail:
            self.details[run_id] = detail

    def is_active(self, run_id: str) -> bool:
        """Active until stopped, ended or sent to a person (a Resume is the test's to model)."""
        return (run_id not in self.stops and run_id not in self.ended
                and all(run != run_id for run, _reason in self.humans))

    def end_done(self, run_id: str) -> None:
        self.ended.add(run_id)

    def flow_finished(self, run_id: str) -> bool:
        return run_id in self.finished_flows

    def flow_stop(self, run_id: str) -> FlowStop | None:
        """The decision point a test's flow waits at (``flow_points``), waiting there once the run was sent to it,
        until the run is stopped."""
        point = None if run_id in self.stops else self.flow_points.get(run_id)
        return None if point is None else FlowStop(point, waiting=(run_id, point) in self.humans)

    def coordinator_awaited(self, run_id: str) -> tuple[int, bool] | None:
        """Only for a run the test started with a coordinator to launch (``awaited``), while it is active; ``filling``
        names the runs whose checkout fill began since."""
        since = self.awaited.get(run_id)
        return None if since is None or not self.is_active(run_id) else (since, run_id in self.filling)

    def budget_alert(self, run_id: str, now: int) -> BudgetAlert | None:
        assert run_id
        assert now >= 0
        return self.alert

    def alert_not_sent(self, run_id: str, alert: BudgetAlert) -> None:
        assert run_id
        self.released.append(alert)

    def alert_sent(self, run_id: str, alert: BudgetAlert, now: int) -> None:
        assert run_id
        assert now >= 0
        self.sent.append(alert)
        self.alert = None


#: The generation ReadyCache answers: every commit's entry is READY there.
READY_GENERATION = 1500


class ReadyCache:
    """The checkout cache with every commit's entry READY (``checkout_cache.CheckoutCache``'s launch-side calls)."""

    def look(self, connection: str, commit: str, repository: str) -> Found:
        assert commit   # (a launch always names the run's commit)
        return Found('ready', READY_GENERATION, READY_GENERATION, refusal=f'{connection} {repository}')


#: The supervisor every test builds: no boot wait (7.71.02's ``BOOT_WAIT_SECONDS``, 40 s in production, is wall-clock
#: time, so a tick whose fake boot command never ends waited for it), each boot command polled on the next tick as
#: before 7.71.02. A test of the wait, or of a boot's commands chained within one tick, sets its own ``boot_wait``.
QuickSupervisor = functools.partial(Supervisor, boot_wait=0)


@pytest.fixture(autouse=True)
def no_boot_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    """The handler's own supervisor (``handler._supervisor``) is a ``QuickSupervisor`` in every test here."""
    from engineering.runtime import handler
    monkeypatch.setattr(handler, 'Supervisor', QuickSupervisor)


@pytest.fixture(autouse=True)
def start_dial_unread(monkeypatch: pytest.MonkeyPatch) -> None:
    """(8.00.00, G173) A start here writes no ``dial`` (the run as one started before 8.00.00: the broker alone reads
    the way of working), so the tests that drive a flow to its pull request need no aggregates table; the dial's own
    tests (test_engineering_start_dial.py) put the real reader back."""
    from engineering.runtime import handler
    monkeypatch.setattr(handler, '_start_dial', lambda _actor: '')


def quick_checkout(_commit: str, _paths: Sequence[str], _generation: int) -> list[Command]:
    """A checkout that needs no cache: one command that writes the file a harness can look for."""
    return [Command(argv=(sys.executable, '-c', "open('checked-out', 'w')"), timeout_seconds=30, repository_code=False)]


def harness(code: str) -> tuple[str, ...]:
    return (sys.executable, '-c', code)


@pytest.fixture
def aws() -> Iterator[tuple[Any, Any]]:
    with mock_aws():
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        s3.create_bucket(Bucket=WORKSPACE_BUCKET)
        # voc-engineering's shape (lib/stacks/core-stack.ts): pk/sk strings, no index.
        table = create_pk_sk_table(TABLE)
        yield s3, table


#: The supervisor's schedule rule and the engineering bus (moto's), as voc-engineering-runtime's wiring names them.
SCHEDULE = 'voc-engineering-supervisor'
BUS = 'voc-engineering'
#: The board API's function URL the agents are handed.
BOARD_URL = 'https://abc123def.lambda-url.us-east-1.on.aws/'
#: The connector broker's function URL the agents are handed.
BROKER_URL = 'https://brk456ghi.lambda-url.us-east-1.on.aws/'
#: The deployment's agent runtimes (the local fake runs every language; the handler's checks read these).
IMAGE_ARNS = {'python': {'standard': 'arn:aws:bedrock-agentcore:us-east-1:123456789012:runtime/voc_eng_python-a1b2c3'},
              'java': {'standard': 'arn:aws:bedrock-agentcore:us-east-1:123456789012:runtime/voc_eng_java-d4e5f6'}}


class NoPullRequest:
    """The broker's function URL as urllib's opener reaches it: every reactions read answers no recorded pull request;
    the requests it was sent are kept."""

    def __init__(self) -> None:
        self.sent: list[Any] = []

    def open(self, request: Any, timeout: float) -> Any:
        from engineering.runtime.test.broker_stub import Answer
        del timeout
        self.sent.append(request)
        return Answer(b'{"result": {"reactions": null}}')


class FakeCredentials:
    """The runtime's own role's credentials, fictional."""

    def get_frozen_credentials(self) -> Any:
        from botocore.credentials import ReadOnlyCredentials
        return ReadOnlyCredentials('AKIDEXAMPLE', 'secret', 'session-token')


@pytest.fixture
def wired(aws: tuple[Any, Any], monkeypatch: pytest.MonkeyPatch) -> Any:
    """voc-engineering-runtime's handler wired from its environment on moto and the local fake, with RUN started;
    moto's EventBridge client."""
    from engineering.runtime import handler
    from shared import aws as shared_aws
    assert aws is not None  # moto's S3 and voc-engineering are up for the handler's own clients
    monkeypatch.setattr(handler, '_runtime', LocalAgentRuntime)
    # Every run's commit is in the checkout cache (READY); test_engineering_checkout_cache.py drives the real one.
    monkeypatch.setattr(handler, '_checkout_cache', ReadyCache)
    # The broker's function URL, for the runtime's reactions read, answers no recorded pull request (the broker's own
    # tests drive a real one): no function URL is called from a test, and the call is signed with fake credentials.
    from engineering.learning import reactions_broker
    monkeypatch.setattr(reactions_broker, '_OPENER', NoPullRequest())
    monkeypatch.setattr(handler, '_own_credentials', FakeCredentials)
    # (the hard cap's row lives in voc-agents; here the same moto table holds it)
    for name, value in {'RAW_DATA_BUCKET': BUCKET, 'ENGINEERING_WORKSPACE_BUCKET': WORKSPACE_BUCKET, 'ENGINEERING_TABLE': TABLE,
                        'ENGINEERING_SETTINGS_TABLE': TABLE,
                        'SUPERVISOR_RULE_NAME': SCHEDULE, 'ENGINEERING_AGENT_ROLES': AGENT_ROLES_ENV,
                        'ENGINEERING_BUS_NAME': BUS, 'ENGINEERING_BOARD_URL': BOARD_URL,
                        'ENGINEERING_BROKER_URL': BROKER_URL,
                        'ENGINEERING_AGENT_RUNTIMES': json.dumps(IMAGE_ARNS),
                        'ENGINEERING_BENCHMARK_CASES': json.dumps(['slug-cut-bug']),
                        'AWS_DEFAULT_REGION': 'us-east-1', 'AWS_REGION': 'us-east-1'}.items():
        monkeypatch.setenv(name, value)
    for client in ('_dynamodb_resource', '_dynamodb_client', '_s3_client', '_lambda_client', '_eventbridge_client'):
        monkeypatch.setattr(shared_aws, client, None)
    monkeypatch.setattr(handler, '_supervisor_cache', None)
    monkeypatch.setattr(handler, '_learning_cache', None)
    handler._sts_client.cache_clear()
    events = boto3.client('events', region_name='us-east-1')
    events.put_rule(Name=SCHEDULE, ScheduleExpression='rate(1 minute)', State='DISABLED')
    events.create_event_bus(Name=BUS)
    handler.lambda_handler({'action': 'start_run', 'run_id': RUN, 'max_tasks': 50, 'goal': 'fix the parser',
                            'repo': 'example/app', 'flow': 'bug-hunt'}, None)
    return events


@dataclass
class World:
    supervisor: Supervisor
    runtime: LocalAgentRuntime
    store: SessionStore
    board: FakeBoard
    bus: FakeBus
    control: FakeControl
    sts: FakeSts
    s3: Any
    runs: RunStore

    def launch(self, agent_id: str = 'fixer-1', role: str = 'fixer', code: str = 'pass', now: int = 1000,
               task_id: str = 'task-1', attempt: int = 1, kiro: bool = False) -> AgentSession:
        # `kiro`: the harness argv names Kiro's adapter (after `-c <code>`, only the code's own argv).
        argv = harness(code) + (('--adapter', 'kiro') if kiro else ())
        session = AgentSession(
            run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id=agent_id, role=role, task_id=task_id, language='python', egress=('pypi.org',),
            connection='conn-1', commit=COMMIT, paths=('src',), harness=argv, vm_id='', endpoint='',
            started_at=now, last_tick_at=now, task_attempt=attempt)
        vm = self.runtime.run(session.spec())
        self.board.leases[f'01JD3R4NZXQ7Y2W8K4M6P9T0AB/{task_id}'] = Lease(task_id=task_id, agent_id=agent_id, renewed_at=now,
                                                     last_progress_at=now, attempt=attempt)
        return self.store.create(replace(session, vm_id=vm.vm_id, endpoint=vm.endpoint))

    def session(self, agent_id: str = 'fixer-1') -> AgentSession:
        found = self.store.get('01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id)
        assert found is not None
        return found

    def renew(self, now: int, progress: bool = True, task_id: str = 'task-1', agent_id: str = 'fixer-1') -> None:
        lease = self.board.leases[f'01JD3R4NZXQ7Y2W8K4M6P9T0AB/{task_id}']
        self.board.leases[f'01JD3R4NZXQ7Y2W8K4M6P9T0AB/{task_id}'] = Lease(
            task_id=task_id, agent_id=agent_id, renewed_at=now,
            last_progress_at=now if progress else lease.last_progress_at, attempt=lease.attempt)


@pytest.fixture
def world(aws: tuple[Any, Any]) -> World:
    s3, table = aws
    runs = RunStore(table)
    runs.start(RUN, caps=RunCaps(max_tasks=50), now=0)
    runtime, store, sts = LocalAgentRuntime(), SessionStore(table, runs), FakeSts()
    board, bus, control = FakeBoard(), FakeBus(), FakeControl()
    supervisor = QuickSupervisor(runtime=runtime, sessions=store, board=board, bus=bus, control=control,
                                launcher=Launcher(sts, ROLE_ARNS), checkpoints=CheckpointReader(s3, BUCKET),
                                bucket=BUCKET, workspace_bucket=BUCKET, timings=Timings(), checkout=quick_checkout)
    return World(supervisor, runtime, store, board, bus, control, sts, s3, runs)


def recorded_launches(monkeypatch: pytest.MonkeyPatch) -> list[AgentSpec]:
    """Each spec the wired handler's supervisor starts an agent with, kept in order as the runtime still starts it."""
    from engineering.runtime import handler
    supervisor = handler._supervisor()
    specs: list[AgentSpec] = []
    started = supervisor.runtime.run
    monkeypatch.setattr(supervisor.runtime, 'run', lambda spec: specs.append(spec) or started(spec))
    return specs

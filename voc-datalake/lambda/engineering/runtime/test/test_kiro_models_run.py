"""(7.615.00, slice D2b-2; voc-lead's 09:47, its six conditions) A Kiro key's models listing, the runtime's half
(engineering/runtime/kiro_models_run.py): the VM is ended on every way out (listed, unread, capped, an exception, a
failed poll, a failed write, a failed hand-on), a hand-on alone leaves it for the next step and carries the listing's
state only; the role is one on Kiro, its session a Kiro one; the row holds ``{models, listed_at, cli_version, unread}``
and no part of the key or the CLI's other output, nor does any log line (a canary)."""
from __future__ import annotations

import json
import logging
from dataclasses import replace
from typing import Any, cast

import pytest

from engineering.runtime import handler, kiro_models_run
from engineering.runtime.harness.kiro_pin import KIRO_CLI_VERSION
from engineering.runtime.interface import (
    AgentRuntime,
    AgentSpec,
    Command,
    ExecResult,
    HandedSession,
    RuntimeRefused,
    RuntimeSession,
)
from engineering.runtime.kiro_models_run import STEP_SECONDS, Ports, State, step
from shared.engineering_kiro_listing import CAP_SECONDS

LISTING = '01KDK3Q8Z6W9R4T2Y7V5N3M1BC'
KIRO = frozenset({'fixer', 'hunter'})
CANARY = 'kiro-canary-7Qw2Lp9ZxV4tR8mN3bH6'
T0 = 1_766_050_000


class FakeRuntime:
    """The runtime's calls, in order; each exec's results as given (None while it runs), or a fault to raise."""

    def __init__(self, polls: list[ExecResult | None] | None = None, fail: str = '') -> None:
        self.calls: list[tuple[str, Any]] = []
        self.polls = list(polls or [])
        self.fail = fail

    def _maybe_fail(self, name: str) -> None:
        if self.fail == name:
            raise RuntimeError(f'{name} failed')

    def run(self, spec: Any) -> RuntimeSession:
        self.calls.append(('run', spec))
        self._maybe_fail('run')
        return RuntimeSession(vm_id='vm-1', agent_id=spec.agent_id, endpoint='arn:runtime')

    def hand_session(self, vm: RuntimeSession, session: Any, mount: Any) -> None:
        self.calls.append(('hand_session', (vm.vm_id, session, mount)))
        self._maybe_fail('hand_session')

    def start_exec(self, vm: RuntimeSession, command: Command) -> str:
        assert vm.vm_id == 'vm-1'
        self.calls.append(('start_exec', command))
        self._maybe_fail('start_exec')
        return 'exec-1'

    def poll_exec(self, vm: RuntimeSession, exec_id: str) -> ExecResult | None:
        assert vm.vm_id == 'vm-1'
        self.calls.append(('poll_exec', exec_id))
        self._maybe_fail('poll_exec')
        return self.polls.pop(0) if self.polls else None

    def terminate(self, vm: RuntimeSession) -> None:
        self.calls.append(('terminate', vm.vm_id))
        self._maybe_fail('terminate')

    def named(self, name: str) -> list[Any]:
        return [arg for called, arg in self.calls if called == name]


def _logged(caplog: pytest.LogCaptureFixture) -> str:
    """Every captured record whole, its extra fields included (the app's JSON logger writes them; caplog's text drops
    them: voc-eval2's 11:51)."""
    return caplog.text + ''.join(repr(vars(record)) for record in caplog.records)


class Clock:
    def __init__(self, now: float) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def _ports(runtime: FakeRuntime, clock: Clock, *, write_fails: bool = False, hand_on_fails: bool = False,
           written: list[dict[str, Any]] | None = None, handed: list[dict[str, Any]] | None = None) -> Ports:
    rows = written if written is not None else []
    events = handed if handed is not None else []

    def write(item: dict[str, Any]) -> None:
        if write_fails:
            raise RuntimeError('the table refused it')
        rows.append(item)

    def hand_on(event: dict[str, Any]) -> None:
        if hand_on_fails:
            raise RuntimeError('the invoke failed')
        events.append(event)

    # (the fakes hold only what a step calls: cast, as the runtime's Protocol and the spec's checks need no more here)
    return Ports(runtime=cast('AgentRuntime', runtime),
                 kiro_session=lambda state: cast('HandedSession', ('kiro-session', state.role)),
                 spec=lambda state: cast('AgentSpec', _Spec(state.agent_id)), write=write, hand_on=hand_on,
                 argv=('/usr/bin/python3', '-I', '/opt/voc/harness.py', 'kiro-models'), clock=clock, sleep=clock.sleep)


class _Spec:
    def __init__(self, agent_id: str) -> None:
        self.agent_id = agent_id


def _printed(models: list[str], unread: str = '') -> ExecResult:
    return ExecResult(exit_code=0, stdout_tail=json.dumps({'models': models, 'unread': unread}) + '\n')


def _new(started_at: int = T0) -> State:
    return State(id=LISTING, started_at=started_at, role='fixer')


def _running(started_at: int = T0) -> State:
    return State(id=LISTING, started_at=started_at, role='fixer', vm_id='vm-1', endpoint='arn:runtime',
                 exec_id='exec-1')


def test_a_listing_writes_its_names_and_ends_its_vm() -> None:
    runtime, clock, rows = FakeRuntime([None, _printed(['claude-opus-5.5', 'claude-sonnet-5.5'])]), Clock(T0), []
    answer = step(_new(), _ports(runtime, clock, written=rows))
    [command] = runtime.named('start_exec')
    assert (answer, rows, runtime.named('terminate'), command.repository_code, command.network) == (
        {'outcome': 'listed'},
        [{'pk': 'KIRO_LISTING#engineering', 'sk': LISTING, 'models': ['claude-opus-5.5', 'claude-sonnet-5.5'],
          'listed_at': '2025-12-18T09:26:45+00:00', 'cli_version': KIRO_CLI_VERSION, 'unread': ''}],
        ['vm-1'], False, True)


def test_a_workspaces_listing_is_written_in_its_own_partition() -> None:
    """(8.00.00, W7d) A listing in a workspace's scope writes ``KIRO_LISTING#<ws>``, which its hard delete removes."""
    from shared.engineering_scope import use_scope
    ws, rows = 'ws_01JDA7K3M9Q2R5T8V0W4X6Y1A1', []
    with use_scope(ws):
        step(_new(), _ports(FakeRuntime([_printed(['claude-opus-5.5'])]), Clock(T0), written=rows))
    assert [(row['pk'], row['sk']) for row in rows] == [(f'KIRO_LISTING#{ws}', LISTING)]


def test_the_vm_gets_the_roles_kiro_session_and_no_cache() -> None:
    runtime = FakeRuntime([_printed(['claude-opus-5.5'])])
    step(_new(), _ports(runtime, Clock(T0)))
    assert runtime.named('hand_session') == [('vm-1', ('kiro-session', 'fixer'), None)]


@pytest.mark.parametrize(('polls', 'fail', 'unread'), [
    ([ExecResult(exit_code=3)], '', 'the listing exited 3'),
    ([ExecResult(exit_code=0, timed_out=True)], '', 'the listing took too long'),
    ([_printed([], 'kiro-cli exited 1')], '', 'kiro-cli exited 1'),
    ([ExecResult(exit_code=0, stdout_tail='not json')], '', 'the listing printed no answer'),
], ids=['exit', 'timed-out', 'unread', 'no-answer'])
def test_an_unread_listing_writes_why_and_ends_its_vm(polls: list[ExecResult | None], fail: str, unread: str) -> None:
    runtime, rows = FakeRuntime(polls, fail), []
    answer = step(_new(), _ports(runtime, Clock(T0), written=rows))
    assert (answer, [(row['models'], row['unread']) for row in rows], runtime.named('terminate')) == (
        {'outcome': 'unread'}, [([], unread)], ['vm-1'])


def test_a_listing_past_its_cap_when_handed_on_is_ended_without_another_poll() -> None:
    runtime, rows = FakeRuntime(), []
    answer = step(_running(), _ports(runtime, Clock(T0 + CAP_SECONDS), written=rows))
    assert (answer, [row['unread'] for row in rows], runtime.named('poll_exec'), runtime.named('terminate')) == (
        {'outcome': 'capped'}, ['the listing took longer than 15 minutes'], [], ['vm-1'])


def test_a_listing_that_reaches_its_cap_while_polled_is_ended() -> None:
    runtime, rows = FakeRuntime(), []
    answer = step(_running(T0 - CAP_SECONDS + 30), _ports(runtime, Clock(T0), written=rows))
    assert (answer, [row['unread'] for row in rows], runtime.named('terminate')) == (
        {'outcome': 'capped'}, ['the listing took longer than 15 minutes'], ['vm-1'])


def test_a_step_out_of_time_hands_on_the_listings_state_alone_and_leaves_its_vm() -> None:
    runtime, clock, handed = FakeRuntime(), Clock(T0), []
    answer = step(_new(), _ports(runtime, clock, handed=handed))
    assert (answer, handed, runtime.named('terminate'), clock.now - T0 >= STEP_SECONDS) == (
        {'outcome': 'handed_on'},
        [{'action': 'kiro_models', 'listing': {'id': LISTING, 'started_at': T0, 'role': 'fixer', 'vm_id': 'vm-1',
                                               'endpoint': 'arn:runtime', 'exec_id': 'exec-1'}}],
        [], True)


def test_the_next_step_polls_the_same_exec_and_starts_no_vm() -> None:
    runtime = FakeRuntime([_printed(['claude-opus-5.5'])])
    answer = step(_running(), _ports(runtime, Clock(T0 + 300)))
    assert (answer, runtime.named('run'), runtime.named('poll_exec'), runtime.named('terminate')) == (
        {'outcome': 'listed'}, [], ['exec-1'], ['vm-1'])


@pytest.mark.parametrize(('fail', 'ended'), [
    ('hand_session', ['vm-1']), ('start_exec', ['vm-1']), ('poll_exec', ['vm-1']), ('run', []),
], ids=['hand-session', 'start-exec', 'poll-exec', 'never-started'])
def test_a_failure_writes_failed_and_ends_the_vm_once_there_is_one(fail: str, ended: list[str]) -> None:
    """A failure once the VM is there ends it; one before it started (``run``) has nothing to end."""
    runtime, rows = FakeRuntime(fail=fail), []
    answer = step(_new(), _ports(runtime, Clock(T0), written=rows))
    assert (answer, [row['unread'] for row in rows], runtime.named('terminate')) == (
        {'outcome': 'failed'}, ['the listing could not run'], ended)


def test_a_failed_write_still_ends_the_vm_and_is_not_written_twice() -> None:
    runtime = FakeRuntime([_printed(['claude-opus-5.5'])])
    answer = step(_new(), _ports(runtime, Clock(T0), write_fails=True))
    assert (answer, runtime.named('terminate')) == ({'outcome': 'failed'}, ['vm-1'])


def test_a_failed_hand_on_ends_the_vm() -> None:
    runtime, rows = FakeRuntime(), []
    answer = step(_new(), _ports(runtime, Clock(T0), hand_on_fails=True, written=rows))
    assert (answer, [row['unread'] for row in rows], runtime.named('terminate')) == (
        {'outcome': 'failed'}, ['the listing could not run'], ['vm-1'])


def test_a_terminate_that_fails_is_logged_and_the_step_still_answers(caplog: pytest.LogCaptureFixture) -> None:
    runtime = FakeRuntime([_printed(['claude-opus-5.5'])], fail='terminate')
    with caplog.at_level(logging.WARNING):
        answered = step(_new(), _ports(runtime, Clock(T0)))
    warned = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert (answered, any('its idle timeout ends it' in m for m in warned)) == ({'outcome': 'listed'}, True)


def test_no_part_of_the_key_or_the_clis_other_output_reaches_the_row_or_a_log(caplog: pytest.LogCaptureFixture) -> None:
    printed = json.dumps({'models': ['claude-opus-5.5'], 'unread': '', 'key': CANARY, 'raw': f'{CANARY} said'})
    runtime, rows = FakeRuntime([ExecResult(exit_code=0, stdout_tail=f'{CANARY}\n{printed}\n',
                                            stderr_tail=CANARY)]), []
    with caplog.at_level(logging.DEBUG):
        step(_new(), _ports(runtime, Clock(T0), written=rows))
    blob = json.dumps(rows) + _logged(caplog)
    assert ([CANARY[start:start + 5] for start in range(len(CANARY) - 4) if CANARY[start:start + 5] in blob],
            sorted(rows[0])) == ([], ['cli_version', 'listed_at', 'models', 'pk', 'sk', 'unread'])


@pytest.mark.parametrize('printed', [f'{CANARY}\u0000', CANARY, 'kiro-cli exited 1 ' + CANARY, 'not JSON.',
                                     'not the pinned kiro-cli ' + CANARY, 'not the pinned kiro-cli 1.2.3' + CANARY],
                         ids=['nul', 'canary', 'own-words-and-more', 'own-words-with-a-dot', 'pin-as-canary',
                              'pin-and-canary'])
def test_an_unread_reason_not_the_modules_own_is_not_kept(printed: str) -> None:
    """voc-eval2's 10:52: only harness/kiro_listing.py's own reasons, whole, reach the row; the canary itself, which
    fits any plain character class, never does."""
    runtime, rows = FakeRuntime([_printed([], printed)]), []
    step(_new(), _ports(runtime, Clock(T0), written=rows))
    assert rows[0]['unread'] == 'not read'


@pytest.mark.parametrize('printed', ['kiro-cli exited 1', 'not the pinned kiro-cli 3.12.0', 'the key could not be read'])
def test_the_modules_own_reasons_are_kept(printed: str) -> None:
    runtime, rows = FakeRuntime([_printed([], printed)]), []
    step(_new(), _ports(runtime, Clock(T0), written=rows))
    assert rows[0]['unread'] == printed


class SlowRuntime(FakeRuntime):
    """Every poll takes a minute of the clock (a slow AgentCore answer), and still runs."""

    def __init__(self, clock: Clock) -> None:
        super().__init__()
        self.clock = clock
        self.polled_at: list[float] = []

    def poll_exec(self, vm: RuntimeSession, exec_id: str) -> ExecResult | None:
        self.polled_at.append(self.clock.now)
        self.clock.now += 60
        return super().poll_exec(vm, exec_id)


def test_a_step_with_slow_polls_hands_on_while_its_function_still_has_room() -> None:
    """voc-eval2's 10:52: the step's end is bounded by its function's time left, so its last call and its hand-on (or
    the VM's end) fit before the function ends: its finally always runs."""
    clock = Clock(T0)
    runtime, handed = SlowRuntime(clock), []
    function_end = T0 + 300
    ports = replace(_ports(runtime, clock, handed=handed), time_left=lambda: function_end - clock.now)
    answer = step(_new(), ports)
    assert (answer, len(handed), clock.now + kiro_models_run.CALL_WORST_SECONDS <= function_end,
            all(at + kiro_models_run.RESERVE_SECONDS <= function_end for at in runtime.polled_at)) == (
        {'outcome': 'handed_on'}, 1, True, True)


def test_a_failures_message_reaches_no_log_line(caplog: pytest.LogCaptureFixture) -> None:
    """voc-eval2's 10:52: a fault whose message quotes the key (as an SDK's may) is logged by its type alone."""

    class Quoting(FakeRuntime):
        def hand_session(self, vm: RuntimeSession, session: Any, mount: Any) -> None:
            del vm, session, mount
            raise RuntimeError(f'refused: {CANARY}')

    with caplog.at_level(logging.DEBUG):
        answer = step(_new(), _ports(Quoting(), Clock(T0)))
    assert (answer, [CANARY[start:start + 5] for start in range(len(CANARY) - 4)
                     if CANARY[start:start + 5] in _logged(caplog)]) == ({'outcome': 'failed'}, [])


@pytest.mark.parametrize(('listing', 'roles', 'said'), [
    ({'id': LISTING, 'started_at': T0}, frozenset(), 'no role runs on Kiro'),
    ({'id': LISTING, 'started_at': T0, 'role': 'mapper'}, KIRO, 'the mapper does not run on Kiro'),
    ({'id': 'not-a-ulid', 'started_at': T0}, KIRO, 'run_id must be a ULID'),
    ({'id': LISTING, 'started_at': 'now'}, KIRO, 'whole seconds'),
    ({'id': LISTING, 'started_at': T0, 'vm_id': 'a b'}, KIRO, 'vm_id'),
], ids=['no-kiro-role', 'native-role', 'id', 'start', 'vm-id'])
def test_a_listing_for_a_role_not_on_kiro_or_off_its_shape_is_refused(listing: dict[str, Any], roles: frozenset[str],
                                                                       said: str) -> None:
    with pytest.raises(RuntimeRefused, match=said):
        State.from_event({'listing': listing}, roles)


def test_with_no_role_named_the_first_role_on_kiro_lists() -> None:
    assert State.from_event({'listing': {'id': LISTING, 'started_at': T0}}, KIRO).role == 'fixer'


# -- the handler's wiring -------------------------------------------------------------------------------------------

class FakeLauncher:
    def __init__(self) -> None:
        self.asked: list[dict[str, Any]] = []

    def session_for(self, **kwargs: Any) -> str:
        self.asked.append(kwargs)
        return 'role-session'


class FakeSupervisor:
    def __init__(self, runtime: FakeRuntime) -> None:
        self.runtime, self.launcher = runtime, FakeLauncher()
        self.bucket, self.workspace_bucket = 'raw-bucket', 'workspace-bucket'


@pytest.fixture
def wired(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    runtime = FakeRuntime([_printed(['claude-opus-5.5'])])
    supervisor = FakeSupervisor(runtime)
    rows: list[dict[str, Any]] = []
    monkeypatch.setattr(handler, '_supervisor', lambda: supervisor)
    monkeypatch.setattr(handler, '_listing_runtime', lambda: runtime)
    monkeypatch.setattr(handler, '_write_kiro_listing', rows.append)
    monkeypatch.setattr(handler, 'clock', lambda: float(T0))
    monkeypatch.setattr(handler, '_kiro_sleep', lambda _seconds: None)
    monkeypatch.setenv('ENGINEERING_HARNESS', 'kiro:fixer')
    monkeypatch.setenv('ENGINEERING_KIRO_KEY_PARAMETER', '/test-voc/engineering-kiro/api-key')
    return {'runtime': runtime, 'supervisor': supervisor, 'rows': rows}


def test_the_runtimes_action_lists_in_a_kiro_session_with_the_pinned_cli(wired: dict[str, Any]) -> None:
    answer = handler.lambda_handler({'action': 'kiro_models', 'listing': {'id': LISTING, 'started_at': T0}}, None)
    [spec] = wired['runtime'].named('run')
    [command] = wired['runtime'].named('start_exec')
    [asked] = wired['supervisor'].launcher.asked
    assert (answer, asked['kiro'], asked['role'], asked['run_id'], spec.role, spec.run_id,
            command.argv[:4], command.argv[4:], wired['runtime'].named('terminate')) == (
        {'outcome': 'listed'}, True, 'fixer', LISTING, 'fixer', LISTING,
        ('/opt/voc/python/bin/python3', '-I', '/opt/voc/harness.py', 'kiro-models'),
        ('--kiro-version', KIRO_CLI_VERSION, '--kiro-key-parameter', '/test-voc/engineering-kiro/api-key'),
        ['vm-1'])


def test_a_native_deployment_lists_nothing_and_starts_no_vm(wired: dict[str, Any],
                                                            monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('ENGINEERING_HARNESS', 'native')
    with pytest.raises(RuntimeRefused, match='no role runs on Kiro'):
        handler.lambda_handler({'action': 'kiro_models', 'listing': {'id': LISTING, 'started_at': T0}}, None)
    assert wired['runtime'].calls == []


def test_the_start_function_hands_the_listing_on_and_never_starts_a_vm(wired: dict[str, Any],
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    handed: list[dict[str, Any]] = []
    monkeypatch.setattr(handler, '_hand_on_runtime', handed.append)
    answer = handler.start_handler({'action': 'list_kiro_models', 'actor': 'alice',
                                    'listing': {'id': LISTING, 'started_at': T0}}, None)
    assert (answer, [event['action'] for event in handed], sorted(handed[0]['listing']),
            wired['runtime'].calls) == (
        {'status': 'started', 'listing': LISTING}, ['kiro_models'],
        ['endpoint', 'exec_id', 'id', 'role', 'started_at', 'vm_id'], [])


def test_the_start_function_refuses_a_listing_with_no_key_parameter(wired: dict[str, Any],
                                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('ENGINEERING_KIRO_KEY_PARAMETER', '')
    with pytest.raises(RuntimeRefused, match='no Kiro key parameter'):
        handler.start_handler({'action': 'list_kiro_models', 'listing': {'id': LISTING, 'started_at': T0}}, None)
    assert wired['runtime'].calls == []


class _Table:
    def __init__(self) -> None:
        self.puts: list[dict[str, Any]] = []

    def put_item(self, **kwargs: Any) -> None:
        self.puts.append(kwargs)


def test_the_runtime_writes_its_row_create_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """voc-lead's 09:52: the result is put with attribute_not_exists, never over a row (IAM can't hold a put to it:
    the role's grant is PutItem on KIRO_LISTING#* alone, engineering-runtime.test.ts)."""
    table = _Table()
    monkeypatch.setattr(handler, '_settings_table', lambda _name: table)
    monkeypatch.setenv('ENGINEERING_SETTINGS_TABLE', 'voc-agents')
    handler._write_kiro_listing({'pk': 'KIRO_LISTING#engineering', 'sk': LISTING, 'models': []})
    assert [put.get('ConditionExpression') for put in table.puts] == ['attribute_not_exists(pk)']


def test_a_handed_on_step_with_no_function_name_ends_its_vm(wired: dict[str, Any]) -> None:
    wired['runtime'].polls = []
    answer = handler.lambda_handler({'action': 'kiro_models', 'listing': {'id': LISTING, 'started_at': T0}}, None)
    assert (answer, wired['runtime'].named('terminate')) == ({'outcome': 'failed'}, ['vm-1'])


def test_the_listings_client_is_bounded_as_its_reserve_counts() -> None:
    """voc-eval2's 11:51: ``CALL_WORST_SECONDS`` (50) rests on the client's bounds: 20 s reads, 5 s connects, two
    attempts in all."""
    client = handler._listing_client()
    config = client.meta.config
    attempts = config.retries['total_max_attempts']   # (the first attempt included; max_attempts would count retries)
    assert ((config.read_timeout, config.connect_timeout, attempts, config.retries.get('mode')),
            attempts * (config.read_timeout + config.connect_timeout) <= kiro_models_run.CALL_WORST_SECONDS) == (
        (20, 5, 2, 'standard'), True)

"""(The engineering model plan, part E) The comparison's driver (benchmark/drive.py): every send of every call reserved
on the ledger at its worst case before it goes (a resend that would pass a cap never goes) and settled after (a
throttle at $0, the answer at its own usage, any other send, a timeout or a crash at the worst case); refused when it
would pass a cap (the command's, the ledger's across commands, never above $150); one command a ledger, held on the
file itself; an arm is a bundle's skills, Old's held to git's bytes; a fake rehearsal sends nothing."""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from engineering.benchmark import drive
from engineering.benchmark.runner import Attempt, BenchmarkError, CaseResult
from engineering.benchmark.test.fixtures import CASES, REVIEW, SLUG
from engineering.runtime.caps import TokenPrices, token_usd
from engineering.runtime.harness.converse_loop import ModelTimedOut
from engineering.runtime.harness.skills import bundle_path

SONNET = 'global.anthropic.claude-sonnet-5-5'
HAIKU = 'global.anthropic.claude-haiku-5-5'
US_SONNET = 'us.anthropic.claude-sonnet-5-5'
#: A made-up model id with no price row (no model of that name exists).
UNPRICED = 'global.example.unpriced-model-1'
#: Arm Old's bundle, as the plan names it (literals: the test reads what the driver must use).
OLD_COMMIT = 'ca7c71ccb7fa6629c47f847a8cb716ab2736a400'
OLD_PATH = 'voc-datalake/templates/orchestration/bundle.json'
#: Each scripted answer's usage: 5k in and 1k out (inside any call's own bound), $0.02 on Sonnet 5.5 ($2 / $10).
USAGE = (5_000, 1_000)
CALL_ON_SONNET = Decimal('0.02')
REQUEST = {'modelId': SONNET, 'messages': [], 'inferenceConfig': {'maxTokens': 32_000}}
PRICES = drive.comparison_prices()
def _bound(model: str, request: dict[str, Any]) -> Decimal:
    """A priced, capped request's worst case (never None: the tests' requests all have both)."""
    bound = drive.worst_call_usd(PRICES, model, request)
    assert bound is not None
    return bound


BOUND = _bound(SONNET, REQUEST)
#: The helper check itself (the autouse fixture stubs it for every other test).
REAL_GIT_HELPER = drive._git_helper
REAL_TREE_STATE = drive.tree_state


@pytest.fixture(autouse=True)
def _a_home_with_no_credential_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each test as a user whose home holds no credential file (a measured run refuses otherwise: tested apart)."""
    home = tmp_path / 'home'
    home.mkdir()
    monkeypatch.setenv('HOME', str(home))
    monkeypatch.setattr(drive, 'password_home', lambda: home)
    for name in drive.CREDENTIAL_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(drive, '_git_helper', lambda: False)
    monkeypatch.setattr(drive, 'tree_state', lambda _repository, **_kwargs: {'commit': '0' * 40, 'changes': False})


def answer(usage: dict[str, int] | None = None) -> dict[str, Any]:
    return {'output': {'message': {'role': 'assistant', 'content': [{'text': 'nothing'}]}}, 'stopReason': 'end_turn',
            'usage': usage if usage is not None else {'inputTokens': USAGE[0], 'outputTokens': USAGE[1]}}


class Counted:
    """A model that answers each call with no tool (a session ends after two: the nudge, then done) and ``USAGE``."""

    def __init__(self, reply: dict[str, Any] | None = None, fail: BaseException | None = None) -> None:
        self.calls: list[str] = []
        self._reply, self._fail = reply, fail

    def converse(self, **request: Any) -> dict[str, Any]:
        self.calls.append(str(request['modelId']))
        if self._fail is not None:
            raise self._fail
        return dict(self._reply) if self._reply is not None else answer()


class Boto:
    """botocore's events around one scripted call: each attempt's ``before-send`` handlers (a raise there stops the
    send), then its outcome to the ``needs-retry`` handlers: ``ok`` (answered), ``throttle`` (429), ``500``; or
    ``timeout``: ``ModelTimedOut`` raised before them, as the harness's own first handler raises it."""

    def __init__(self, attempts: list[str]) -> None:
        self.attempts, self.sent = attempts, 0
        self.handlers: dict[str, list[Any]] = {}
        self.meta = SimpleNamespace(events=SimpleNamespace(
            register=lambda name, handler: self.handlers.setdefault(name, []).append(handler)))

    def _emit(self, event: str, **kwargs: Any) -> None:
        for handler in self.handlers.get(f'{event}.bedrock-runtime.Converse', []):
            handler(**kwargs)

    def converse(self, **request: Any) -> dict[str, Any]:
        for outcome in self.attempts:
            self._emit('before-send', request=request)
            self.sent += 1
            if outcome == 'timeout':
                raise ModelTimedOut('the model did not answer within 600 s')
            status, code = {'ok': (200, ''), 'throttle': (429, 'ThrottlingException'),
                            '500': (500, 'InternalServerException')}[outcome]
            self._emit('needs-retry', response=(SimpleNamespace(status_code=status), {'Error': {'Code': code}}),
                       caught_exception=None)
            if outcome == 'ok':
                return answer()
        raise ConnectionError('retries exhausted')


def _drive(tmp_path: Path, *argv: str, client: Any = None, cases: tuple[str, ...] = (SLUG,), new: bool = True,
           say: Any = None, out: Path | None = None, ledger: Path | None = None) -> tuple[object, dict[str, Any]]:
    """The command's exit code (or what it raised: pinned as an answer, so a crash is red at the test's assert) and
    its out file."""
    out = out or tmp_path / 'out.json'
    try:
        code: object = drive.main(['--ledger', str(ledger or tmp_path / 'ledger.jsonl'),
                                   *(['--new-ledger'] if new else []), '--out', str(out), '--region', 'us-west-2',
                                   *argv], client=client, cases=[CASES[case] for case in cases],
                                  say=say or (lambda _line: None))
    except Exception as error:   # noqa: BLE001 — a refusal is an exit code, never a crash
        code = error
    return code, (json.loads(out.read_text()) if out.is_file() else {})


def _ledger(tmp_path: Path) -> list[dict[str, Any]]:
    path = tmp_path / 'ledger.jsonl'
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def _calls(tmp_path: Path) -> list[dict[str, Any]]:
    return [line for line in _ledger(tmp_path) if line['kind'] == 'call']


def _ledger_with(tmp_path: Path, *lines: dict[str, Any]) -> Path:
    path = tmp_path / 'ledger.jsonl'
    path.write_text(''.join(json.dumps(line) + '\n' for line in lines))
    return path


def _metered(tmp_path: Path, client: Any, cap: Decimal = Decimal(10), sends: drive.Sends | None = None,
             ) -> tuple[drive.Ledger, drive.Metered, object]:
    """One call through a meter on a fresh ledger: the ledger, the meter, and what the call answered or raised."""
    ledger = drive.Ledger.open(_ledger_with(tmp_path), cap, Decimal(150), new=False)
    metered = drive.Metered(client, ledger, PRICES, {}, sends)
    try:
        got: object = metered.converse(**REQUEST)
    except Exception as error:   # noqa: BLE001 — pinned as an answer
        got = error
    ledger.close()
    return ledger, metered, got


def _settle_write_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                        fail: Callable[[Callable[[int, bytes], None], int, bytes], None],
                        ) -> tuple[drive.Ledger, drive.Metered]:
    """A meter on a fresh ledger whose settle (a ``"call"`` line) is written by ``fail`` (given the real writer)."""
    ledger = drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False)
    metered = drive.Metered(Counted(), ledger, PRICES, {})
    real = drive._write_all

    def write(fd: int, body: bytes) -> None:
        if b'"call"' in body:
            fail(real, fd, body)
            return
        real(fd, body)

    monkeypatch.setattr(drive, '_write_all', write)
    return ledger, metered


def _recording_git(monkeypatch: pytest.MonkeyPatch,
                   answer: Callable[[tuple[str, ...]], subprocess.CompletedProcess[bytes]]) -> list[tuple[str, ...]]:
    """``drive._git`` answered by ``answer``; the argv of every call, in order."""
    asked: list[tuple[str, ...]] = []

    def git(_repository: Path, *argv: str) -> subprocess.CompletedProcess[bytes]:
        asked.append(argv)
        return answer(argv)

    monkeypatch.setattr(drive, '_git', git)
    return asked


# ── the ledger: reserved, settled, one command at a time ─────────────────────────────────────────────────────────

def test_each_call_is_reserved_before_it_is_sent_and_settled_from_its_own_usage(tmp_path: Path):
    model = Counted()
    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=model)
    lines = _ledger(tmp_path)
    assert (code, model.calls, [line['kind'] for line in lines]) == (0, [SONNET] * 2, ['reserve', 'call'] * 2)
    assert [(line['tokens_in'], Decimal(line['usd'])) for line in _calls(tmp_path)] == [(USAGE[0], CALL_ON_SONNET)] * 2
    assert [line['id'] for line in lines[::2]] == [line['id'] for line in lines[1::2]]
    [session] = out['sessions']
    assert (session['case'], session['ending'], Decimal(session['usd']), session['tokens_in']) == (
        SLUG, 'done', 2 * CALL_ON_SONNET, 2 * USAGE[0])
    assert (Decimal(out['spent_usd']), Decimal(out['ledger_usd']), out['stopped'], out['unfinished']) == (
        2 * CALL_ON_SONNET, 2 * CALL_ON_SONNET, '', [])
    assert (out['ledger'], out['ledger_before_usd'], sorted(out['tree'])) == (
        str((tmp_path / 'ledger.jsonl').resolve()), '0', ['changes', 'commit'])


def test_a_reservation_no_call_settled_counts_at_its_worst_case():
    """A command that died mid-send left its reservation: the next counts it as spent."""
    text = ''.join(json.dumps(line) + '\n' for line in (
        {'kind': 'reserve', 'id': 'x', 'usd': '1.25'}, {'kind': 'reserve', 'id': 'y', 'usd': '0.75'},
        {'kind': 'call', 'id': 'y', 'usd': '0.02'}))
    assert drive.spent_in(text) == Decimal('1.27')


def test_a_command_refuses_a_ledger_another_command_holds_even_by_another_name(tmp_path: Path):
    path = _ledger_with(tmp_path)
    (tmp_path / 'other-name.jsonl').symlink_to(path)
    model = Counted()
    with drive.Ledger.open(path, Decimal(10), Decimal(150), new=False):
        codes = [_drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=model, new=False, ledger=name)[0]
                 for name in (path, tmp_path / 'other-name.jsonl')]
    assert (codes, model.calls) == ([drive.EXIT_REFUSED] * 2, [])


@pytest.mark.parametrize(('exists', 'new'), [(False, False), (True, True)], ids=['missing', 'new-but-there'])
def test_a_ledger_is_started_only_on_purpose(tmp_path: Path, exists: bool, new: bool):
    if exists:
        _ledger_with(tmp_path)
    model = Counted()
    assert (_drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=model, new=new)[0], model.calls) == (
        drive.EXIT_REFUSED, [])


@pytest.mark.parametrize('line', [b'{"usd": "1"', b'{"kind": "call", "id": "x", "usd": "-1"}',
                                  b'{"kind": "call", "id": "x", "usd": "NaN"}', b'{"kind": "call", "id": "x"}',
                                  b'{"kind": "call", "usd": "1"}', b'{"case": "no kind", "usd": "1"}', b'\xff\xfe'],
                         ids=['torn', 'negative', 'nan', 'no-usd', 'no-id', 'no-kind', 'not-text'])
def test_a_ledger_line_that_does_not_read_refuses_the_command(tmp_path: Path, line: bytes):
    (tmp_path / 'ledger.jsonl').write_bytes(line + b'\n')
    model = Counted()
    assert (_drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=model, new=False)[0], model.calls) == (
        drive.EXIT_REFUSED, [])


def test_a_ledger_changed_under_its_command_stops_it(tmp_path: Path):
    ledger = drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False)
    with (tmp_path / 'ledger.jsonl').open('a') as stream:   # (another hand, behind the lock's back)
        stream.write('{"kind": "call", "id": "z", "usd": "0"}\n')
    try:
        ledger.reserve(BOUND, {})
        refused = ''
    except drive.CapReached as error:
        refused = str(error)
    ledger.close()
    assert ('changed under this command' in refused, ledger.outstanding) == (True, {})


# ── the caps, send by send ───────────────────────────────────────────────────────────────────────────────────────

def test_a_call_whose_worst_case_passes_the_cap_is_never_sent_and_its_session_is_capped(tmp_path: Path):
    """The fixer's two calls fit $0.50 ($0.04 spent); the PR reviewer's first call's worst case (Opus) does not: it is
    never sent, its session is ``capped`` (not a fail of the arm), and every later session is left unfinished."""
    model, said = Counted(), []
    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '0.5', '--repeats', '2', client=model,
                       cases=(SLUG, REVIEW), say=said.append)
    assert (code, len(model.calls), len(_calls(tmp_path))) == (drive.EXIT_STOPPED, 2, 2)
    assert said[-1].startswith('a: passed 0/1 of the done sessions and 0/1 of those ended by the arm (2 ran)'), said[-1]
    assert [(s['case'], s['ending']) for s in out['sessions']] == [(SLUG, 'done'), (REVIEW, 'capped')]
    assert (out['endings'], out['passed_of_done']) == (
        {'done': 1, 'paused': 0, 'failed': 0, 'capped': 1, 'error': 0}, '0/1')
    assert (out['unfinished'], "this command's cap" in out['stopped']) == ([f'{SLUG}#2', f'{REVIEW}#2'], True)
    assert Decimal(out['ledger_usd']) == 2 * CALL_ON_SONNET <= Decimal('0.5')


def test_the_ledgers_cap_holds_across_commands(tmp_path: Path):
    """An earlier command's spend, in the ledger, counts: $149.90 of $150 leaves no room for a send."""
    _ledger_with(tmp_path, {'kind': 'call', 'id': 'x', 'usd': '149.9'})
    model = Counted()
    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=model, new=False)
    assert (code, model.calls, len(_ledger(tmp_path))) == (drive.EXIT_STOPPED, [], 1)
    assert ("the comparison's cap" in out['stopped'], Decimal(out['ledger_usd'])) == (True, Decimal('149.9'))


def test_a_call_that_raises_counts_at_its_worst_case(tmp_path: Path):
    """A call that timed out may still be billed: its reservation settles at its worst case, never at 0."""
    _ledger, metered, got = _metered(tmp_path, Counted(fail=TimeoutError('read timeout')))
    assert (str(got), [(Decimal(c['usd']), c['failed']) for c in _calls(tmp_path)]) == (
        'read timeout', [(BOUND, 'TimeoutError')])
    assert metered.usd == BOUND


@pytest.mark.parametrize(('attempts', 'costs'), [
    (['500', 'ok'], ['bound', 'usage']), (['throttle', 'ok'], ['0', 'usage']),
    (['500', 'timeout'], ['bound', 'bound']), (['throttle', '500', 'ok'], ['0', 'bound', 'usage']),
], ids=['500-then-ok', 'throttle-then-ok', '500-then-timeout', 'throttle-500-ok'])
def test_each_send_is_reserved_before_it_goes_and_settled_by_its_own_outcome(tmp_path: Path, attempts: list[str],
                                                                            costs: list[str]):
    sends = drive.Sends()
    boto = Boto(attempts)
    ledger, _meter, _got = _metered(tmp_path, sends.watch(boto), sends=sends)
    kinds = [line['kind'] for line in _ledger(tmp_path)]
    priced = {'bound': BOUND, '0': Decimal(0), 'usage': token_usd(PRICES, SONNET, *USAGE)}
    assert (boto.sent, kinds.count('reserve'), [Decimal(c['usd']) for c in _calls(tmp_path)]) == (
        len(attempts), len(attempts), [priced[cost] for cost in costs])
    assert ledger.total == sum((priced[cost] for cost in costs), Decimal(0))


def test_a_read_timeout_after_a_resend_is_the_arms_and_each_send_counts_at_its_worst_case(tmp_path: Path):
    """The harness's ``ModelTimedOut`` from botocore's retry handlers after a 500: both sends at their worst case,
    neither the client's failure nor a stop (the arm's slowness: the command goes on)."""
    sends = drive.Sends()
    ledger, metered, got = _metered(tmp_path, sends.watch(Boto(['500', 'timeout'])), sends=sends)
    assert (type(got).__name__, metered.errored, ledger.refused, metered.usd) == (
        'ModelTimedOut', '', '', 2 * BOUND)


def test_a_resend_that_would_pass_the_cap_is_never_sent(tmp_path: Path):
    """The first send fits the cap; the resend after its 500 does not: it is refused in botocore's before-send, never
    goes, and the first counts at its worst case."""
    sends = drive.Sends()
    boto = Boto(['500', 'ok'])
    ledger, metered, got = _metered(tmp_path, sends.watch(boto), cap=BOUND * Decimal('1.5'), sends=sends)
    assert (type(got).__name__, boto.sent, metered.capped) == ('CapReached', 1, True)
    assert ([Decimal(c['usd']) for c in _calls(tmp_path)], ledger.total <= BOUND * Decimal('1.5')) == ([BOUND], True)


@pytest.mark.parametrize(('response', 'caught', 'throttle'), [
    ((SimpleNamespace(status_code=200), {}), None, False),
    ((SimpleNamespace(status_code=429), {'Error': {'Code': 'TooManyRequestsException'}}), None, True),
    ((SimpleNamespace(status_code=400), {'Error': {'Code': 'ThrottlingException'}}), None, True),
    ((SimpleNamespace(status_code=503), {'Error': {'Code': 'ServiceUnavailableException'}}), None, False),
    (None, ConnectionError('reset'), False),
], ids=['ok', '429', 'throttle', '503', 'connection'])
def test_only_a_throttle_counts_as_never_billed(response: Any, caught: Any, throttle: bool):
    assert drive.throttled(response, caught) is throttle


def test_a_calls_worst_case_is_its_request_bytes_and_its_own_output_cap():
    request = {**REQUEST, 'messages': [{'role': 'user', 'content': [{'text': 'é' * 1000}]}],
               'inferenceConfig': {'maxTokens': 4_000}}
    size = len(json.dumps(request, ensure_ascii=False).encode())
    prices = TokenPrices()
    assert drive.worst_call_usd(prices, SONNET, request) == token_usd(
        prices, SONNET, size + drive.INPUT_MARGIN_TOKENS, 4_000)
    try:
        uncapped: object = drive.worst_call_usd(prices, SONNET, {'modelId': SONNET})
    except Exception as error:   # noqa: BLE001 — pinned as an answer: no output cap is no bound, never a crash
        uncapped = error
    assert (size >= 2000, uncapped) == (True, None)


@pytest.mark.parametrize(('usage', 'why', 'at_least_bound'), [
    ({'inputTokens': 10_000_000, 'outputTokens': 1}, 'the bound failed', False),
    ({'inputTokens': 1, 'outputTokens': 40_000}, 'the bound failed', False),
    ({'inputTokens': 1, 'outputTokens': 1, 'cacheReadInputTokens': 5}, 'cache tokens', True),
    ({}, 'no usage', True),
], ids=['input-past', 'output-past', 'cache', 'no-usage'])
def test_an_answer_past_its_bound_with_cache_tokens_or_no_usage_stops_the_command(
        tmp_path: Path, usage: dict[str, int], why: str, at_least_bound: bool):
    ledger, _meter, got = _metered(tmp_path, Counted(reply=answer(usage)), cap=Decimal(100))
    calls = _calls(tmp_path)
    assert (type(got).__name__, len(calls), why in ledger.refused) == ('dict', 1, True), got
    assert Decimal(calls[0]['usd']) >= (BOUND if at_least_bound else Decimal(0))


def test_a_call_is_priced_by_the_profile_it_was_sent_through(tmp_path: Path):
    """The Price List's in-region rows (us.) are 10% above the global ones: Sonnet 5.5's $2.20 / $11.00."""
    assert (PRICES.of(US_SONNET).input, PRICES.of(US_SONNET).output) == (Decimal('2.2'), Decimal('11.0'))
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False) as ledger:
        drive.Metered(Counted(), ledger, PRICES, {}).converse(**{**REQUEST, 'modelId': US_SONNET})
        spent = ledger.spent
    assert spent == token_usd(PRICES, US_SONNET, *USAGE) == Decimal('0.022')


@pytest.mark.parametrize('request_', [{**REQUEST, 'modelId': UNPRICED}, {'modelId': SONNET, 'messages': []}],
                         ids=['no-price', 'no-output-cap'])
def test_a_call_the_ledger_cannot_bound_is_never_sent(tmp_path: Path, request_: dict[str, Any]):
    """A model with no row would be priced at the dearest listed (which may be below its own); a call with no output
    cap has no worst case: each is refused, and the ledger stops there."""
    assert UNPRICED not in PRICES.prices
    model = Counted()
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False) as ledger:
        try:
            drive.Metered(model, ledger, PRICES, {}).converse(**request_)
            refused = ''
        except Exception as error:   # noqa: BLE001 — pinned as an answer: a CapReached, never another error
            refused = f'{type(error).__name__}: {error}'
        spent = ledger.spent
    assert (model.calls, spent, refused.startswith('CapReached'), 'could not bound it' in refused,
            _ledger(tmp_path)) == ([], Decimal(0), True, True, [])


# ── the arms ─────────────────────────────────────────────────────────────────────────────────────────────────────

def _bundle_with(role: str, **skill: Any) -> bytes:
    bundle = json.loads(bundle_path().read_text())
    agent = next(agent for agent in bundle['agents'] if agent.get('id') == role)
    agent['skill'] = {**agent['skill'], **skill}
    return json.dumps(bundle).encode()


def _old_bundle_without_history(monkeypatch: pytest.MonkeyPatch) -> None:
    """Arm Old's bundle as the tree's, for a test of something else: a depth-1 clone (CI's checkout) holds no
    ``OLD_COMMIT``, so the real read refuses the run first (the read itself is tested on its own below)."""
    monkeypatch.setattr(drive, 'old_bundle_bytes', lambda _repository: bundle_path().read_bytes())


def test_arm_old_runs_the_skills_of_the_bundle_git_holds_and_names_it_in_every_session(tmp_path: Path,
                                                                                     monkeypatch: pytest.MonkeyPatch):
    old = _bundle_with('fixer', version=99, model=HAIKU)
    monkeypatch.setattr(drive, 'old_bundle_bytes', lambda repository: old if repository == drive.REPOSITORY else b'')
    model = Counted()
    code, out = _drive(tmp_path, '--arm', 'old', '--cap-usd', '10', '--repeats', '2', client=model)
    digest = hashlib.sha256(old).hexdigest()
    assert (code, model.calls, out['old_bundle'], out['bundle_sha256']) == (
        0, [HAIKU] * 4, f'{OLD_COMMIT}:{OLD_PATH}', digest)
    assert [(s['arm'], s['bundle_sha256'], s['skill'], s['model']) for s in out['sessions']] == [
        ('old', digest, 'fixer@99', HAIKU)] * 2
    assert ((tmp_path / 'out.old-bundle.json').read_bytes(), Decimal(out['sessions'][0]['usd'])) == (
        old, 2 * token_usd(TokenPrices(), HAIKU, *USAGE))


def test_arm_olds_bundle_is_read_from_git_at_its_commit_without_the_callers_git_settings(
        monkeypatch: pytest.MonkeyPatch):
    asked: list[tuple[list[str], dict[str, Any]]] = []

    def git(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        asked.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0, b'not the bundle', b'')

    monkeypatch.setenv('GIT_DIR', '/elsewhere')
    monkeypatch.setattr(drive.subprocess, 'run', git)
    try:
        drive.old_bundle_bytes(drive.REPOSITORY)
        refused = ''
    except ValueError as error:
        refused = str(error)
    [(argv, kwargs)] = asked
    assert argv == ['git', '--no-replace-objects', '-c', 'core.fsmonitor=false', '-C', str(drive.REPOSITORY), 'show',
                    f'{OLD_COMMIT}:{OLD_PATH}']
    assert ('GIT_DIR' in kwargs['env'], kwargs['env'].get('GIT_NO_LAZY_FETCH'), kwargs.get('timeout'),
            'its sha256 differs' in refused) == (False, '1', 60, True)


@pytest.mark.parametrize('answer_', [128, FileNotFoundError('git'), subprocess.TimeoutExpired('git', 60)],
                         ids=['no-history', 'no-git', 'hangs'])
def test_arm_old_is_refused_when_git_cannot_give_its_bundle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                            answer_: Any):
    def git(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        if isinstance(answer_, BaseException):
            raise answer_
        return subprocess.CompletedProcess(argv, answer_, b'', b'fatal: invalid object name')

    monkeypatch.setattr(drive.subprocess, 'run', git)
    model, said = Counted(), []
    code = _drive(tmp_path, '--arm', 'old', '--cap-usd', '10', client=model, say=said.append)[0]
    why = 'a clone with its history' if answer_ == 128 else 'git could not run'
    assert (code, model.calls, any(why in line for line in said)) == (drive.EXIT_REFUSED, [], True)


def test_the_limits_come_from_the_plan_and_both_arms_bundles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    old = _bundle_with('pr-reviewer', model=SONNET, effort=None)
    monkeypatch.setattr(drive, 'old_bundle_bytes', lambda _repository: old)
    _code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=Counted(), cases=(SLUG, REVIEW))
    limits = out['limits']
    fixer, reviewer = (limits.split(f'{role}: ')[1].split(').')[0] for role in ('fixer', 'pr-reviewer'))
    assert ('2 case(s) x 1 repeat(s) (1 review case(s): pagination-review)' in limits,
            fixer.endswith('(the same skill'), reviewer.endswith('(its model and effort differ')) == (True, True, True)
    assert ('At most 2 session(s) for this arm' in limits, 'not a judge of which arm is better' in limits,
            'this run sent to us-west-2' in limits) == (True, True, True)


def test_a_skills_differences_are_named_part_by_part():
    fixer = drive.skills_of(bundle_path().read_bytes())['fixer']
    assert [drive._differences(fixer, other) for other in (
        replace(fixer, instructions='other words'), replace(fixer, tool_policy=('read_file',)),
        replace(fixer, harness='cli', instructions='x'))] == [
        'the same model, effort, harness and tools: the skill text differs', 'its tool policy differs',
        'its harness differs, and the skill text']


def test_the_limits_say_when_the_other_arms_bundle_cannot_be_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def no_git(_repository: Path) -> bytes:
        raise ValueError('git could not run')

    monkeypatch.setattr(drive, 'old_bundle_bytes', no_git)
    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=Counted())
    assert (code, "the other arm's could not be read" in out.get('limits', '')) == (0, True)


def test_the_fake_rehearsal_builds_no_client_sends_nothing_and_fails_each_case(tmp_path: Path,
                                                                               monkeypatch: pytest.MonkeyPatch):
    built: list[str] = []
    for owner, name in ((drive, 'bedrock'), (drive, 'bedrock_client'), (__import__('boto3'), 'client')):
        monkeypatch.setattr(owner, name, lambda *_args, _name=name, **_kwargs: built.append(_name))
    code, out = _drive(tmp_path, '--arm', 'a', '--models', 'fake', '--cap-usd', '5', cases=(SLUG, REVIEW))
    assert (code, built, out.get('spent_usd', 'none')) == (0, [], '0')
    assert [s['passed'] for s in out['sessions']] == [False] * 2
    assert [Decimal(line['usd']) for line in _calls(tmp_path)] == [Decimal(0)] * 4


# ── the out file ─────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_out_file_is_replaced_whole_after_every_session_and_says_what_the_run_can_say(tmp_path: Path):
    seen: list[int] = []

    def say(_line: str) -> None:
        out = tmp_path / 'out.json'
        seen.append(len(json.loads(out.read_text())['sessions']) if out.exists() else 0)

    _code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=Counted(), cases=(SLUG, REVIEW), say=say)
    assert (seen[:2], (tmp_path / 'out.json.partial').exists()) == ([1, 2], False)
    assert ('the coordinator, hunter, commit reviewer, final go and committer' in out['limits'],
            'not a sandbox' in out['limits'], 'no command past $150.00' in out['limits'],
            'no statistics are computed' in out['limits'], 'less than its case would cost' in out['limits'],
            'stopped says so' in out['limits'], "the account's bill after each run" in out['limits']) == (
        True, True, True, True, True, True, True)
    assert ('whose model or effort the plan moved' in out['limits'], "arm A's new plan reviewer" in out['limits'],
            'evidence and no guard' in out['limits']) == (True, True, True)
    assert 'no Old-against-A comparison at all: the flows run arm A only' in out['limits']


def test_an_out_file_that_cannot_be_written_stops_the_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def cannot(path: Path, _body: bytes, _mode: int = 0o644) -> None:
        raise OSError(28, f'No space left on device: {path}')

    monkeypatch.setattr(drive, '_fresh', cannot)
    model, said = Counted(), []
    code, _out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', '--repeats', '2', client=model, say=said.append)
    assert (code, len(model.calls), 'the out file could not be written' in (said or [''])[-1]) == (
        drive.EXIT_STOPPED, 2, True)


def test_a_sessions_why_names_no_account_or_role(tmp_path: Path):
    """A client's refusal names the caller's role, session and account: masked in the shared out file."""
    denied = PermissionError('User: arn:aws:sts::123456789012:assumed-role/runner/someone is not authorized '
                             '(account 123456789012)')
    _code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=Counted(fail=denied))
    why = (out.get('sessions') or [{}])[0].get('why', '')
    assert ('123456789012' in why, 'someone' in why, '<arn>' in why, 'not authorized' in why) == (
        False, False, True, True), why


@pytest.mark.parametrize(('ending', 'capped', 'want'), [
    ('paused', False, 'paused'), ('done', False, 'done'), ('', False, 'failed'), ('done', True, 'capped')])
def test_a_sessions_ending_is_its_loops_own_unless_capped_or_failed(tmp_path: Path, ending: str, capped: bool,
                                                                     want: str):
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False) as ledger:
        metered = drive.Metered(Counted(), ledger, PRICES, {}, capped=capped)
    assert metered.ending(CaseResult(SLUG, False, 'why', ending=ending)) == want


def test_passes_are_counted_over_done_sessions_and_over_those_the_arm_ended():
    def session(ending: str, passed: bool) -> drive.Session:
        return drive.Session(arm='a', bundle='b', bundle_sha256='h', case=SLUG, role='fixer', skill='fixer@1',
                             model=SONNET, effort='', repeat=1, ending=ending, passed=passed, why='', tokens_in=0,
                             tokens_out=0, usd=Decimal(0), seconds=0.0)

    sessions = [session('done', True), session('done', False), session('paused', True), session('failed', False),
                session('capped', True), session('error', True)]
    assert drive.tally(sessions) == ({'done': 2, 'paused': 1, 'failed': 1, 'capped': 1, 'error': 1}, '1/2', '2/4')


# ── refused before anything is sent ──────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('argv', [
    ('--arm', 'a', '--cap-usd', '10', '--repeats', '4'), ('--arm', 'a', '--cap-usd', '0'),
    ('--arm', 'a', '--cap-usd', '151'), ('--arm', 'a', '--cap-usd', '10', '--total-cap-usd', '151'),
    ('--arm', 'a', '--cap-usd', 'NaN'), ('--arm', 'a', '--cap-usd', 'Infinity', '--total-cap-usd', 'Infinity'),
    ('--arm', 'a', '--cap-usd', 'abc'), ('--arm', 'a', '--cap-usd', '10', '--cases', 'no-such-case'),
], ids=['repeats', 'no-cap', 'cap-past-total', 'total-past-150', 'nan', 'infinity', 'not-a-number', 'unknown-case'])
def test_a_refused_argument_runs_nothing(tmp_path: Path, argv: tuple[str, ...]):
    model = Counted()
    try:
        code, _out = _drive(tmp_path, *argv, client=model)
    except SystemExit as exit_:   # (argparse's own refusal of a type)
        code = exit_.code
    assert (code, model.calls, _ledger(tmp_path)) == (drive.EXIT_REFUSED, [], [])


@pytest.mark.parametrize('where', ['out-folder', 'ledger-folder', 'out-is-ledger', 'old-bundle-is-ledger',
                                   'partial-is-ledger', 'out-is-a-folder'])
def test_a_path_that_cannot_be_written_or_would_overwrite_the_ledger_is_refused(tmp_path: Path, where: str):
    model = Counted()
    out, ledger = tmp_path / 'out.json', tmp_path / 'ledger.jsonl'
    if where == 'out-folder':
        out = tmp_path / 'no-such-folder' / 'o.json'
    elif where == 'ledger-folder':
        ledger = tmp_path / 'no-such-folder' / 'l.jsonl'
    elif where == 'out-is-ledger':
        out = ledger
    elif where == 'old-bundle-is-ledger':
        ledger = tmp_path / 'out.old-bundle.json'
    elif where == 'out-is-a-folder':
        out = tmp_path / 'a-folder'
        out.mkdir()
    else:
        ledger = tmp_path / 'out.json.partial'
    code, _out = _drive(tmp_path, '--arm', 'old', '--cap-usd', '10', client=model, out=out, ledger=ledger)
    assert (code, model.calls, ledger.exists()) == (drive.EXIT_REFUSED, [], False)


@pytest.mark.parametrize('link', ['hard', 'symbolic'])
def test_a_file_written_beside_out_that_is_the_ledger_by_a_link_is_refused(tmp_path: Path, link: str):
    ledger = _ledger_with(tmp_path, {'kind': 'call', 'id': 'x', 'usd': '1'})
    partial = tmp_path / 'out.json.partial'
    (partial.hardlink_to if link == 'hard' else partial.symlink_to)(ledger)
    model = Counted()
    code, _out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=model, new=False)
    try:
        kept: object = drive.spent_in(ledger.read_text())
    except (OSError, ValueError) as error:   # (pinned as an answer: a ledger overwritten reads as this)
        kept = type(error).__name__
    assert (code, model.calls, kept) == (drive.EXIT_REFUSED, [], Decimal(1))


def test_a_send_past_the_long_context_limit_is_never_sent(tmp_path: Path):
    model = Counted()
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(100), Decimal(150), new=False) as ledger:
        metered = drive.Metered(model, ledger, PRICES, {})
        try:
            metered.converse(**{**REQUEST, 'messages': [{'role': 'user', 'content': [{'text': 'x' * 200_000}]}]})
            refused = ''
        except Exception as error:   # noqa: BLE001 — pinned as an answer
            refused = f'{type(error).__name__}: {error}'
    assert (model.calls, refused.startswith('CapReached'), 'long-context' in refused, metered.capped,
            _ledger(tmp_path)) == ([], True, True, True, [])


def test_a_call_bedrocks_client_failed_before_its_first_send_costs_nothing(tmp_path: Path):
    """Missing credentials fail while the request is signed, before any before-send: nothing went."""
    sends = drive.Sends()
    boto = Boto([])   # (no attempt: the client raises before sending)
    ledger, _meter, got = _metered(tmp_path, sends.watch(boto), sends=sends)
    assert (type(got).__name__, [(Decimal(c['usd']), c.get('unsent')) for c in _calls(tmp_path)], ledger.total) == (
        'ConnectionError', [(Decimal(0), True)], Decimal(0))


def test_a_ledger_that_cannot_be_written_caps_the_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    ledger = drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False)

    def full(*_args: Any) -> int:
        raise OSError(28, 'No space left on device')

    monkeypatch.setattr(drive.os, 'write', full)
    model = Counted()
    metered = drive.Metered(model, ledger, PRICES, {})
    try:
        metered.converse(**REQUEST)
        raised = ''
    except OSError as error:
        raised = type(error).__name__
    monkeypatch.undo()
    ledger.close()
    assert (raised, model.calls, metered.capped, 'could not be written' in ledger.refused) == ('OSError', [], True,
                                                                                                True)


def test_a_ledger_replaced_at_its_path_stops_its_command(tmp_path: Path):
    path = _ledger_with(tmp_path)
    ledger = drive.Ledger.open(path, Decimal(10), Decimal(150), new=False)
    path.rename(tmp_path / 'moved.jsonl')
    path.write_text('')   # (another file of the same size at the ledger's name)
    try:
        ledger.reserve(BOUND, {})
        refused = ''
    except drive.CapReached as error:
        refused = str(error)
    ledger.close()
    assert 'changed under this command' in refused


@pytest.mark.parametrize('usage', [None, {'inputTokens': None, 'outputTokens': 1}, {'inputTokens': True,
                                                                                  'outputTokens': 1}],
                         ids=['none', 'count-none', 'count-bool'])
def test_an_answer_whose_usage_is_no_counts_stops_the_command_at_its_worst_case(tmp_path: Path, usage: Any):
    reply = {**answer(), 'usage': usage}
    ledger, metered, got = _metered(tmp_path, Counted(reply=reply), cap=Decimal(100))
    calls = _calls(tmp_path)
    assert (type(got).__name__, [Decimal(c['usd']) for c in calls], 'no usage' in ledger.refused, metered.usd) == (
        'dict', [BOUND], True, BOUND)


@pytest.mark.parametrize('usage', [None, {'inputTokens': None, 'outputTokens': 1}], ids=['none', 'count-none'])
def test_a_session_whose_answer_had_no_usage_is_the_meters_never_the_arms(tmp_path: Path, usage: Any):
    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=Counted(reply={**answer(), 'usage': usage}))
    assert (code, [s['ending'] for s in out.get('sessions', [])], out.get('passed_of_ended_by_the_arm')) == (
        drive.EXIT_STOPPED, ['capped'], '0/0')


def test_a_send_outside_the_meter_is_refused():
    sends = drive.Sends()
    try:
        sends._sending(request={})
        refused = ''
    except drive.CapReached as error:
        refused = str(error)
    assert 'outside the meter' in refused


def test_a_session_records_its_resends_and_throttles(tmp_path: Path):
    sends = drive.Sends()
    _led, metered, _got = _metered(tmp_path, sends.watch(Boto(['throttle', '500', 'ok'])), sends=sends)
    assert (metered.resent, metered.throttles) == (2, 1)


def test_bedrocks_client_that_cannot_be_built_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def broken(_region: str) -> Any:
        raise RuntimeError('no credentials')

    monkeypatch.setattr(drive, 'bedrock', broken)
    said: list[str] = []
    code, _out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', say=said.append)
    assert (code, (tmp_path / 'ledger.jsonl').exists(), "client could not be built" in said[-1]) == (
        drive.EXIT_REFUSED, False, True)


def test_a_model_client_that_fails_stops_the_command_and_its_session_is_an_error_not_the_arms(tmp_path: Path):
    """Credentials expiring mid-run, an access denial, a fault after the retries: never the arm's; the command stops so
    no later session fails the same way."""
    model, said = Counted(fail=RuntimeError('ExpiredToken')), []
    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', '--repeats', '2', client=model, say=said.append)
    assert (code, [s['ending'] for s in out['sessions']], out['unfinished']) == (
        drive.EXIT_STOPPED, ['error'], [f'{SLUG}#2'])
    assert ('the model call failed (RuntimeError)' in out['stopped'], out['passed_of_ended_by_the_arm']) == (
        True, '0/0')


def test_a_check_this_machine_could_not_run_is_an_error_not_the_arms(tmp_path: Path):
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False) as ledger:
        metered = drive.Metered(Counted(), ledger, PRICES, {})
    result = CaseResult(SLUG, False, 'the check could not run: OSError: No space left on device', ending='done')
    assert metered.ending(result) == 'error'


def test_the_long_context_guard_reads_the_last_answers_measured_tokens_and_caps_that_session_alone(tmp_path: Path):
    """A request of 300 KB whose last answer measured 50,000 tokens is far from 200,000: sent. One whose last answer
    measured 195,000 tokens is past it: never sent, its session capped, the command going on."""
    big = {**REQUEST, 'messages': [{'role': 'user', 'content': [{'text': 'x' * 300_000}]}]}
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(100), Decimal(150), new=False) as ledger:
        near, far = drive.Metered(Counted(), ledger, PRICES, {}), drive.Metered(Counted(), ledger, PRICES, {})
        near.last_size, near.last_input, near.last_model = drive._size(big), 50_000, SONNET
        far.last_size, far.last_input, far.last_model = drive._size(big), 195_000, SONNET
        sent: list[str] = []
        for metered in (near, far):
            try:
                metered.converse(**big)
                sent.append('sent')
            except drive.CapReached as error:
                sent.append(str(error))
        stopped = ledger.refused
    assert (sent[0], near.capped, far.capped, 'long-context' in sent[1], stopped) == ('sent', False, True, True, '')


def test_a_short_write_goes_on_to_the_last_byte(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    real, wrote = drive.os.write, []

    def short(fd: int, data: Any) -> int:
        piece = bytes(data[:3])
        wrote.append(piece)
        return real(fd, piece)

    path = tmp_path / 'f'
    fd = drive.os.open(path, drive.os.O_WRONLY | drive.os.O_CREAT)
    monkeypatch.setattr(drive.os, 'write', short)
    drive._write_all(fd, b'abcdefgh')
    monkeypatch.undo()
    drive.os.close(fd)
    assert (path.read_bytes(), len(wrote)) == (b'abcdefgh', 3)


def test_a_partial_left_as_a_link_is_replaced_never_written_through(tmp_path: Path):
    target = tmp_path / 'someone-elses-file'
    target.write_text('keep')
    (tmp_path / 'out.json.partial').symlink_to(target)
    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=Counted())
    assert (code, target.read_text(), len(out['sessions'])) == (0, 'keep', 1)


@pytest.mark.parametrize('cache', ['5', -1, 3], ids=['text', 'negative', 'count'])
def test_a_cache_field_that_is_any_count_or_none_stops_the_command(tmp_path: Path, cache: Any):
    usage = {'inputTokens': 1, 'outputTokens': 1, 'cacheWriteInputTokens': cache}
    ledger, _meter, _got = _metered(tmp_path, Counted(reply=answer(usage)), cap=Decimal(100))
    assert ('cache tokens' in ledger.refused, [Decimal(c['usd']) for c in _calls(tmp_path)]) == (True, [BOUND])


def test_a_resend_the_ledger_could_not_reserve_caps_the_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    sends = drive.Sends()
    boto = Boto(['500', 'ok'])
    ledger = drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False)
    metered = drive.Metered(sends.watch(boto), ledger, PRICES, {}, sends)
    real = drive._write_all

    def second_fails(fd: int, body: bytes) -> None:
        if b'"reserve"' in body and len(ledger.outstanding) >= 1:
            raise OSError(28, 'No space left on device')
        real(fd, body)

    monkeypatch.setattr(drive, '_write_all', second_fails)
    with contextlib.suppress(OSError):
        metered.converse(**REQUEST)
    monkeypatch.undo()
    ledger.close()
    assert (boto.sent, metered.capped, metered.errored, metered.usd >= BOUND) == (1, True, '', True)


def test_credential_files_this_user_can_read_refuse_a_bedrock_run_unless_accepted(tmp_path: Path):
    (tmp_path / 'home' / '.aws').mkdir()
    (tmp_path / 'home' / '.aws' / 'credentials').write_text('[default]\n')
    model, said = Counted(), []
    refused, _out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=model, say=said.append)
    accepted, out = _drive(tmp_path / 'home', '--arm', 'a', '--cap-usd', '10', '--accept-credential-files',
                           client=model)
    assert (refused, '.aws/credentials' in said[-1], accepted, out.get('accepted_credential_files'),
            out.get('credentials_readable_of_those'), bool(out.get('user'))) == (
        drive.EXIT_REFUSED, True, 0, True, ['~/.aws/credentials'], True)
    checked = out.get('credentials_checked') or {}
    assert ('$AWS_CONFIG_FILE' in checked.get('variables', []), '.ssh' in checked.get('paths', []),
            str(tmp_path / 'home') in checked.get('homes', []),
            'credential.<url>.helper' in checked.get('git', '')) == (True, True, True, True)


@pytest.mark.parametrize(('stdout', 'code', 'want'), [
    (b'credential.https://forge.example.helper !forge auth git-credential\n', 0, True),
    (b'credential.helper osxkeychain\n', 0, True),
    (b'credential.helper \n', 0, False),
    (b'credential.helper osxkeychain\ncredential.helper \n', 0, False),
    (b'credential.helper osxkeychain\ncredential.helper \ncredential.helper store\n', 0, True),
    (b'', 1, False),
    (b'', 128, True),
    (b'url.https://someone:a-token@forge.example/.insteadof https://forge.example/\n', 0, True),
    (b'http.https://forge.example/.extraheader AUTHORIZATION: bearer a-token\n', 0, True),
    (b'url.ssh://git@forge.example/.insteadof https://forge.example/\n', 0, False),
    (b'http.extraheader AUTHORIZATION: bearer a-token\n', 0, True),
    (b'remote.origin.url https://someone:a-token@forge.example/repo\n', 0, True),
    (b'remote.origin.pushurl https://a-token@forge.example/repo\n', 0, True),
    (b'url.https://a-token@forge.example/.pushinsteadof https://forge.example/\n', 0, True),
    (b'remote.origin.url https://forge.example/repo\nremote.mirror.url git@forge.example:repo\n', 0, False),
    (b'url.https://forge.example/.insteadof git@forge.example:\n', 0, False),
    (b'remote.origin.url HTTPS://someone:a-token@forge.example/repo\n', 0, True),
], ids=['for-one-url', 'for-every-url', 'reset-to-none', 'set-then-reset', 'reset-then-set', 'none',
        'git-cannot-say', 'a-token-in-a-url-rewrite', 'an-extra-header', 'an-ssh-user-in-a-rewrite',
        'an-extra-header-for-every-url', 'a-token-in-a-remote', 'a-token-in-a-push-url', 'a-token-in-a-push-rewrite',
        'plain-remotes', 'a-plain-rewrite', 'an-upper-case-scheme'])
def test_a_git_credential_helper_is_seen_for_every_url_or_for_one(monkeypatch: pytest.MonkeyPatch, stdout: bytes,
                                                                 code: int, want: bool):
    asked: list[tuple[str, ...]] = []

    def git(_repository: Path, *argv: str) -> subprocess.CompletedProcess[bytes]:
        """git config as it answers: only the settings whose name the asked pattern matches (none: exit 1)."""
        asked.append(argv)
        pattern = re.compile(argv[-1].encode())
        lines = [line for line in stdout.splitlines(keepends=True) if pattern.search(line.partition(b' ')[0])]
        return subprocess.CompletedProcess(['git'], code if code > 1 else (0 if lines else 1), b''.join(lines), b'')

    monkeypatch.setattr(drive, '_git', git)
    assert REAL_GIT_HELPER() == want, asked


@pytest.mark.parametrize('source', ['password-home', 'variable', 'token-variable', 'git-helper'])
def test_credentials_beyond_the_home_also_refuse_a_bedrock_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                              source: str):
    other = tmp_path / 'passwd-home'
    (other / '.ssh').mkdir(parents=True)
    if source == 'password-home':
        monkeypatch.setattr(drive, 'password_home', lambda: other)
    elif source == 'variable':
        named = tmp_path / 'elsewhere.ini'
        named.write_text('[default]\n')
        monkeypatch.setenv('AWS_SHARED_CREDENTIALS_FILE', str(named))
    elif source == 'token-variable':
        token = tmp_path / 'web-identity-token'
        token.write_text('a token\n')
        monkeypatch.setenv('AWS_WEB_IDENTITY_TOKEN_FILE', str(token))
    else:
        monkeypatch.setattr(drive, '_git_helper', lambda: True)
    model = Counted()
    assert (_drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=model)[0], model.calls) == (drive.EXIT_REFUSED, [])


def test_a_model_timeout_is_the_arms_own_and_the_command_goes_on(tmp_path: Path):
    """The harness's read timeout is the model's slowness, as in a run: the session fails, counted as the arm's, the
    send at its worst case, and the next session still runs."""
    model = Counted(fail=ModelTimedOut('the model did not answer within 600 s'))
    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', '--repeats', '2', client=model)
    assert (code, [s['ending'] for s in out['sessions']], out['stopped'], out['passed_of_ended_by_the_arm']) == (
        0, ['failed', 'failed'], '', '0/2')


@pytest.mark.parametrize(('extra', 'named'), [
    ({'serviceTier': {'type': 'priority'}}, 'serviceTier'),
    ({'additionalModelRequestFields': {'anthropic_beta': ['context-1m']}}, 'anthropic_beta'),
    ({'messages': [{'role': 'user', 'content': [{'text': 'x'}, {'cachePoint': {'type': 'default'}}]}]}, 'cachePoint'),
    ({'system': [{'text': 'rules'}, {'cachePoint': {'type': 'default'}}]}, 'cachePoint'),
    ({'additionalModelRequestFields': {'output_config': {'effort': 'high', 'budget_tokens': 1}}}, 'output_config'),
    ({'additionalModelRequestFields': 'thinking'}, 'additionalModelRequestFields'),
    ({'toolConfig': {'tools': [{'toolSpec': {'name': 'read'}}, {'cachePoint': {'type': 'default'}}]}}, 'cachePoint'),
    ({'toolConfig': {'tools': [{'systemTool': {'name': 'a-provider-tool'}}]}}, 'systemTool'),
    ({'additionalModelRequestFields': {'output_config': 'high'}}, 'output_config'),
], ids=['service-tier', 'model-field', 'cache-point', 'system-cache-point', 'more-than-the-effort',
        'model-fields-not-a-mapping', 'tool-cache-point', 'a-tool-that-is-no-tool-spec', 'effort-not-a-mapping'])
def test_a_request_field_the_meter_does_not_price_is_never_sent(tmp_path: Path, extra: dict[str, Any], named: str):
    model = Counted()
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False) as ledger:
        try:
            drive.Metered(model, ledger, PRICES, {}).converse(**{**REQUEST, **extra})
            refused = ''
        except drive.CapReached as error:
            refused = str(error)
    assert (model.calls, named in refused, _ledger(tmp_path)) == ([], True, [])


def test_the_estimate_is_the_bytes_once_the_model_changed(tmp_path: Path):
    """A fallback's new conversation on another model (its own tokenizer): the last answer's tokens say nothing."""
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False) as ledger:
        metered = drive.Metered(Counted(), ledger, PRICES, {})
    metered.last_size, metered.last_input, metered.last_model = 1_000, 50_000, 'global.anthropic.claude-opus-5-5'
    grown = {**REQUEST, 'messages': [{'role': 'user', 'content': [{'text': 'x' * 5_000}]}]}
    assert metered.input_estimate(grown) == drive._size(grown) + drive.INPUT_MARGIN_TOKENS


def test_the_estimate_is_the_bytes_once_the_conversation_shrank(tmp_path: Path):
    """A shorter request than the last on the same model (a new conversation): never the last answer's tokens less
    the bytes dropped, which would under-count it."""
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False) as ledger:
        metered = drive.Metered(Counted(), ledger, PRICES, {})
    metered.last_size, metered.last_input, metered.last_model = 400_000, 190_000, SONNET
    short = {**REQUEST, 'messages': [{'role': 'user', 'content': [{'text': 'x' * 5_000}]}]}
    assert metered.input_estimate(short) == drive._size(short) + drive.INPUT_MARGIN_TOKENS


def test_an_answer_past_the_long_context_limit_stops_the_command_at_its_worst_case_at_least(tmp_path: Path):
    big = {**REQUEST, 'messages': [{'role': 'user', 'content': [{'text': 'x' * 260_000}]}]}
    usage = {'inputTokens': 205_000, 'outputTokens': 10}
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(100), Decimal(150), new=False) as ledger:
        metered = drive.Metered(Counted(reply=answer(usage)), ledger, PRICES, {})
        metered.last_size, metered.last_input, metered.last_model = drive._size(big), 1, SONNET
        with contextlib.suppress(drive.CapReached):
            metered.converse(**big)
        refused = ledger.refused
    calls = _calls(tmp_path)
    assert (len(calls), 'long-context' in refused) == (1, True), refused
    assert Decimal(calls[0]['usd']) >= _bound(SONNET, big)


def test_the_estimate_counts_the_bytes_added_since_the_last_answer(tmp_path: Path):
    with drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False) as ledger:
        metered = drive.Metered(Counted(), ledger, PRICES, {})
    metered.last_size, metered.last_input, metered.last_model = 1_000, 50_000, SONNET
    grown = {**REQUEST, 'messages': [{'role': 'user', 'content': [{'text': 'x' * 5_000}]}]}
    assert metered.input_estimate(grown) == 50_000 + drive._size(grown) - 1_000 + drive.INPUT_MARGIN_TOKENS


def test_a_settle_that_cannot_be_written_counts_in_the_session_at_its_worst_case(tmp_path: Path,
                                                                                monkeypatch: pytest.MonkeyPatch):
    def settle_fails(_real: Callable[[int, bytes], None], _fd: int, _body: bytes) -> None:
        raise OSError(28, 'No space left on device')

    ledger, metered = _settle_write_fails(tmp_path, monkeypatch, settle_fails)
    try:
        got: object = type(metered.converse(**REQUEST)).__name__
    except Exception as error:   # noqa: BLE001 — pinned as an answer
        got = error
    monkeypatch.undo()
    ledger.close()
    assert (got, metered.usd, ledger.total, metered.capped) == ('dict', BOUND, BOUND, True)


def test_the_old_bundle_that_cannot_be_written_says_the_new_ledger_was_started(tmp_path: Path,
                                                                              monkeypatch: pytest.MonkeyPatch):
    def cannot(_path: Path, _body: bytes, _mode: int = 0o644) -> None:
        raise PermissionError(13, 'Permission denied')

    monkeypatch.setattr(drive, '_fresh', cannot)
    _old_bundle_without_history(monkeypatch)
    said: list[str] = []
    code, _out = _drive(tmp_path, '--arm', 'old', '--cap-usd', '10', client=Counted(), say=said.append)
    assert (code, 'the ledger was started' in said[-1]) == (drive.EXIT_REFUSED, True)


def test_a_check_tool_this_machine_has_not_is_refused_before_anything_is_sent(tmp_path: Path):
    model, said = Counted(), []
    tools = drive.Tools(python3='', node='/usr/bin/node', git='/usr/bin/git')
    code = drive.main(['--arm', 'a', '--cap-usd', '10', '--ledger', str(tmp_path / 'l.jsonl'), '--new-ledger',
                       '--region', 'us-west-2', '--out', str(tmp_path / 'o.json')], client=model, cases=[CASES[SLUG]],
                      tools=tools, say=said.append)
    assert (code, model.calls, 'python3' in said[-1]) == (drive.EXIT_REFUSED, [], True)


def test_case_ids_are_read_without_their_spaces(tmp_path: Path):
    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', '--cases', f' {SLUG} ,', client=Counted())
    assert (code, [s['case'] for s in out.get('sessions', [])]) == (0, [SLUG])


def test_an_attempt_with_an_unknown_ending_is_refused():
    try:
        Attempt(ending='finished')
        refused = ''
    except BenchmarkError as error:
        refused = str(error)
    assert 'ending' in refused


def test_a_bedrock_run_names_its_region(tmp_path: Path):
    model = Counted()
    code = drive.main(['--arm', 'a', '--cap-usd', '10', '--ledger', str(tmp_path / 'l.jsonl'), '--new-ledger',
                       '--out', str(tmp_path / 'o.json')], client=model, cases=[CASES[SLUG]], say=lambda _line: None)
    assert (code, model.calls, (tmp_path / 'l.jsonl').exists()) == (drive.EXIT_REFUSED, [], False)


def test_a_cache_point_key_the_model_wrote_in_a_tools_input_is_sent():
    """Only where Converse takes a cache point: a key of that name in a tool's input is the model's data."""
    request = {**REQUEST, 'messages': [{'role': 'assistant', 'content': [
        {'toolUse': {'toolUseId': 't', 'name': 'write', 'input': {'cachePoint': 'a value'}}}]}]}
    assert drive._unpriced_fields(request) == []


def test_what_is_left_of_an_arn_the_runners_bound_cut_is_masked():
    cut = 'the candidate failed: Access… 6789012:assumed-role/runner/someone is not authorized'
    masked = drive.masked(cut)
    assert ('someone' in masked, 'runner' in masked, 'not authorized' in masked) == (False, False, True), masked


def test_a_path_in_a_checks_why_is_no_principal():
    why = 'src/models/user/profile.py:12: AssertionError; /home/user/x.py; src/role/a.py; user/profile.py:3'
    assert drive.masked(why) == why


@pytest.mark.parametrize(('diff', 'others', 'want'), [
    (b'', b'', ''), (b'diff --git a/x b/x', b'', 'hash'), (b'', b'new.py\0', 'hash')],
    ids=['clean', 'a-diff', 'an-untracked-file'])
def test_the_tree_records_the_sha256_of_the_run_codes_changes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                             diff: bytes, others: bytes, want: str):
    (tmp_path / 'new.py').write_text('print(1)\n')
    answers = {'rev-parse': b'a' * 40 + b'\n', 'status': b' M x\n', 'diff': diff, 'ls-files': others}

    def git(argv: tuple[str, ...]) -> subprocess.CompletedProcess[bytes]:
        if '-v' in argv:   # (the tracked files' tags: none hidden)
            return subprocess.CompletedProcess(['git'], 0, b'H x\0', b'')
        verb = next(word for word in argv if word in answers)
        return subprocess.CompletedProcess(['git'], 0, answers[verb], b'')

    asked = _recording_git(monkeypatch, git)
    state = REAL_TREE_STATE(tmp_path)
    expected = hashlib.sha256(diff)
    if others:
        expected.update(b'\0new.py\0print(1)\n')
    assert (state['commit'], state['run_code_changes_sha256'],
            all(argv[-len(drive.RUN_CODE):] == drive.RUN_CODE for argv in asked if 'diff' in argv or 'ls-files' in argv)
            ) == ('a' * 40, expected.hexdigest() if want else '', True)


@pytest.mark.parametrize('accepted', [False, True])
def test_the_limits_say_aws_calls_with_accepted_credential_files_are_outside_the_ledger(tmp_path: Path,
                                                                                      accepted: bool):
    flag = ('--accept-credential-files',) if accepted else ()
    _code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', *flag, client=Counted())
    limits_ = out.get('limits', '')
    assert ('the checks could use those too' in limits_, 'outside the ledger' in limits_,
            "its own spend past $10.00" in limits_) == (accepted, True, True)


def test_a_suite_that_does_not_load_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def broken() -> Any:
        raise BenchmarkError('a fixture holds a link: x')

    monkeypatch.setattr(drive, 'load_suite', broken)
    model, said = Counted(), []
    try:
        code: object = drive.main(['--arm', 'a', '--cap-usd', '10', '--ledger', str(tmp_path / 'l.jsonl'),
                                   '--new-ledger', '--region', 'us-west-2', '--out', str(tmp_path / 'o.json')],
                                  client=model, say=said.append)
    except Exception as error:   # noqa: BLE001 — pinned as an answer
        code = error
    assert (code, model.calls, 'does not load' in (said or [''])[-1]) == (drive.EXIT_REFUSED, [], True)


def test_git_that_cannot_say_whether_its_settings_hold_a_token_counts_as_one(monkeypatch: pytest.MonkeyPatch):
    def git(_repository: Path, *argv: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(['git'], 128 if 'insteadof' in argv[-1] else 1, b'', b'')

    monkeypatch.setattr(drive, '_git', git)
    assert REAL_GIT_HELPER() is True


def test_the_tree_is_diffed_with_gits_own_diff_whatever_the_users_settings(tmp_path: Path,
                                                                          monkeypatch: pytest.MonkeyPatch):
    asked = _recording_git(monkeypatch, lambda argv: subprocess.CompletedProcess(
        ['git'], 0, b'a' * 40 if 'rev-parse' in argv else b'', b''))
    REAL_TREE_STATE(tmp_path)
    [diff] = [argv for argv in asked if 'diff' in argv]
    assert ({'--no-ext-diff', '--no-textconv', '--no-color', '--no-renames', 'diff.noprefix=false'} - set(diff),
            diff[diff.index('diff') - 1]) == (set(), '--no-optional-locks')


@pytest.mark.parametrize('kind', ['link', 'pipe', 'too-large', 'its-own-out-file', 'its-own-file-by-a-linked-folder'])
def test_an_untracked_file_is_hashed_as_git_holds_it_and_bounded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                                kind: str):
    name = 'x'
    if kind == 'link':
        (tmp_path / 'target').write_text('what the link points at')
        (tmp_path / name).symlink_to(tmp_path / 'target')
    elif kind == 'pipe':
        os.mkfifo(tmp_path / name)
    elif kind == 'too-large':
        with (tmp_path / name).open('wb') as big:
            big.truncate(drive.MAX_HASHED_BYTES + 1)
    else:
        (tmp_path / name).write_text('{}')

    def git(_repository: Path, *argv: str) -> subprocess.CompletedProcess[bytes]:
        out = b'a' * 40 if 'rev-parse' in argv else (
            b'H x\0' if '-v' in argv else name.encode() + b'\0' if 'ls-files' in argv else b'')
        return subprocess.CompletedProcess(['git'], 0, out, b'')

    monkeypatch.setattr(drive, '_git', git)
    (tmp_path / 'by-a-link').symlink_to(tmp_path)
    skip = {'its-own-out-file': [tmp_path / name], 'its-own-file-by-a-linked-folder': [tmp_path / 'by-a-link' / name]}
    found: list[dict[str, Any]] = []
    # (in a thread of its own: a read that waits on the pipe is red here, never a hung run)
    hashing = threading.Thread(target=lambda: found.append(REAL_TREE_STATE(tmp_path, skip=skip.get(kind, ()))),
                               daemon=True)
    hashing.start()
    hashing.join(timeout=10)
    want = {'link': hashlib.sha256(b'\0x\0link:' + os.fsencode(tmp_path / 'target')).hexdigest(), 'pipe': None,
            'too-large': None, 'its-own-out-file': '', 'its-own-file-by-a-linked-folder': ''}[kind]
    assert [state['run_code_changes_sha256'] for state in found] == [want]


def test_a_ledger_edited_in_place_to_the_same_size_stops_the_next_send(tmp_path: Path):
    path = _ledger_with(tmp_path, {'kind': 'call', 'id': 'earlier', 'usd': '1.00'})
    model = Counted()
    with drive.Ledger.open(path, Decimal(10), Decimal(150), new=False) as ledger:
        path.write_bytes(path.read_bytes().replace(b'"1.00"', b'"0.00"'))   # (the same size, in place)
        try:
            drive.Metered(model, ledger, PRICES, {}).converse(**REQUEST)
            refused = ''
        except drive.CapReached as error:
            refused = str(error)
    assert (model.calls, 'changed under this command' in refused) == ([], True)


def test_a_ledger_edited_after_the_last_write_stops_the_command(tmp_path: Path):
    """A check's code runs after its session's last ledger write: the end of the command looks again."""
    path = tmp_path / 'ledger.jsonl'

    def edit(_line: str) -> None:
        body = path.read_bytes()
        path.write_bytes(body.replace(b'"usd": "0.', b'"usd": "1.', 1))

    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '10', client=Counted(), say=edit)
    assert (code, 'changed under this command' in out.get('stopped', '')) == (drive.EXIT_STOPPED, True)


@pytest.mark.parametrize('tag', [b'h', b'S'], ids=['assume-unchanged', 'skip-worktree'])
def test_a_run_code_file_git_was_told_to_ignore_leaves_the_tree_unknown(tmp_path: Path,
                                                                        monkeypatch: pytest.MonkeyPatch, tag: bytes):
    """Marked assume-unchanged or skip-worktree, a changed file is clean to diff and status: never a clean tree."""
    def git(_repository: Path, *argv: str) -> subprocess.CompletedProcess[bytes]:
        out = b'a' * 40 if 'rev-parse' in argv else (tag + b' x.py\0' if '-v' in argv else b'')
        return subprocess.CompletedProcess(['git'], 0, out, b'')

    monkeypatch.setattr(drive, '_git', git)
    assert REAL_TREE_STATE(tmp_path)['run_code_changes_sha256'] is None


def test_the_command_leaves_its_ledger_and_its_own_files_out_of_the_trees_hash(tmp_path: Path,
                                                                             monkeypatch: pytest.MonkeyPatch):
    skipped: list[tuple[Path, ...]] = []

    def recorded(_repository: Path, skip: tuple[Path, ...] = ()) -> dict[str, Any]:
        skipped.append(tuple(skip))
        return {'commit': '0' * 40, 'changes': False, 'run_code_changes_sha256': str(len(skipped))}

    monkeypatch.setattr(drive, 'tree_state', recorded)
    _old_bundle_without_history(monkeypatch)
    _code, out = _drive(tmp_path, '--arm', 'old', '--cap-usd', '10', client=Counted())
    want = {tmp_path / 'ledger.jsonl', tmp_path / 'out.json', tmp_path / 'out.json.partial',
            tmp_path / 'out.old-bundle.json'}
    assert ([set(skip) >= want for skip in skipped], out.get('tree', {}).get('run_code_changes_sha256'),
            out.get('tree_after', {}).get('run_code_changes_sha256')) == ([True, True], '1', '2')


def test_a_ledger_changed_after_the_command_reached_its_own_cap_is_said_changed(tmp_path: Path):
    """The command's own cap first, then a change: the change is the reason, and said apart."""
    path = tmp_path / 'ledger.jsonl'

    def edit(_line: str) -> None:
        with path.open('a') as ledger:
            ledger.write('{"kind": "call", "id": "planted", "usd": "0"}\n')

    code, out = _drive(tmp_path, '--arm', 'a', '--cap-usd', '0.01', client=Counted(), say=edit)
    assert (code, out.get('stopped', '').startswith('the ledger changed'), out.get('ledger_changed')) == (
        drive.EXIT_STOPPED, True, True)


def test_a_ledger_write_that_failed_partway_is_said_as_such_never_as_a_change(tmp_path: Path,
                                                                            monkeypatch: pytest.MonkeyPatch):
    """Its own bytes, past what the command knows, are the failed write's: the reason stays the write's."""
    def half_then_fails(real: Callable[[int, bytes], None], fd: int, body: bytes) -> None:
        real(fd, body[: len(body) // 2])
        raise OSError(5, 'Input/output error')

    ledger, metered = _settle_write_fails(tmp_path, monkeypatch, half_then_fails)
    try:
        metered.converse(**REQUEST)
    except Exception as error:   # noqa: BLE001 — pinned as an answer
        _ = error
    monkeypatch.undo()
    ledger.verify()
    ledger.close()
    assert (ledger.refused.startswith('the ledger could not be written'), ledger.ledger_changed) == (True, False)


def test_a_change_found_while_writing_after_a_stop_is_said_changed(tmp_path: Path):
    """Found by a write, not only at the end: it takes the place of the earlier reason and is said apart."""
    path = _ledger_with(tmp_path)
    with drive.Ledger.open(path, Decimal(10), Decimal(150), new=False) as ledger:
        ledger.stop("this command's cap: $9.99 spent or reserved of $10.00")
        with path.open('a') as other:
            other.write('{"kind": "call", "id": "planted", "usd": "0"}\n')
        settled = ledger.settle('a-send', Decimal(0), {})
    assert (settled, ledger.refused.startswith('the ledger changed'), ledger.ledger_changed) == (False, True, True)


def test_after_a_failed_ledger_write_nothing_more_is_written_and_its_reason_stays(tmp_path: Path,
                                                                                monkeypatch: pytest.MonkeyPatch):
    """A resend then an answer: two settles. The first one's sync fails after its whole line was written; the second
    writes nothing after those bytes, and the end says the write failed, never a change."""
    sends = drive.Sends()
    ledger = drive.Ledger.open(_ledger_with(tmp_path), Decimal(10), Decimal(150), new=False)
    metered = drive.Metered(sends.watch(Boto(['500', 'ok'])), ledger, PRICES, {}, sends)
    real = drive._sync
    synced: list[int] = []

    def first_settle_fails(fd: int) -> None:
        synced.append(fd)
        if len(synced) == 3:   # (two reservations, then the first settle)
            raise OSError(5, 'Input/output error')
        real(fd)

    monkeypatch.setattr(drive, '_sync', first_settle_fails)
    try:
        metered.converse(**REQUEST)
    except Exception as error:   # noqa: BLE001 — pinned as an answer
        _ = error
    monkeypatch.undo()
    ledger.verify()
    ledger.close()
    kinds = [line['kind'] for line in _ledger(tmp_path)]
    assert (kinds, ledger.refused.startswith('the ledger could not be written'), ledger.ledger_changed) == (
        ['reserve', 'reserve', 'call'], True, False)


#: The packages the commands message installs in the run's venv (its pins file: one line each, the gate's versions),
#: by their import names: the driver must load with no other (boto3 and botocore and theirs, the Lambdas' logging
#: and its tracer, through the benchmark's model config). A package added to either must be added to both.
RUN_VENV: frozenset[str] = frozenset({'boto3', 'botocore', 'jmespath', 's3transfer', 'urllib3', 'dateutil', 'six',
                                      'certifi', 'aws_lambda_powertools', 'aws_xray_sdk', 'typing_extensions', 'wrapt'})


def test_the_driver_imports_only_what_the_run_venv_installs():
    """The loop's check imports the driver too: a third-party package outside the run's venv stops every command."""
    lambda_root = Path(drive.__file__).resolve().parents[2]
    code = ('import sys; sys.path.insert(0, sys.argv[1]); import engineering.benchmark.drive; '
            'import sysconfig; site = [sysconfig.get_paths()[k] for k in ("purelib", "platlib")]; '
            'print(" ".join(sorted({n.split(".")[0] for n, m in list(sys.modules.items()) '
            'if getattr(m, "__file__", None) and any(m.__file__.startswith(s) for s in site)})))')
    argv = [sys.executable, '-I', '-c', code, str(lambda_root)]
    done = subprocess.run(argv,  # noqa: S603 — this interpreter, the test's own code
                          capture_output=True, text=True, check=False, timeout=120)
    assert (done.returncode, set(done.stdout.split()) - RUN_VENV) == (0, set()), done.stderr[-2000:]


@pytest.mark.parametrize('kind', ['call', 'reserve'])
def test_a_ledger_that_repeats_a_line_for_one_send_is_refused(tmp_path: Path, kind: str):
    """A second line for a send would replace what the first counted (a $0 settle after a paid one)."""
    path = _ledger_with(tmp_path, {'kind': kind, 'id': 'one-send', 'usd': '1.00'},
                        {'kind': kind, 'id': 'one-send', 'usd': '0'})
    try:
        drive.Ledger.open(path, Decimal(10), Decimal(150), new=False).close()
        refused = ''
    except ValueError as error:
        refused = str(error)
    assert f'repeats a {kind}' in refused

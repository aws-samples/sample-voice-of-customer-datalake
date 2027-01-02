"""The benchmark in its own session (8.00.00, G249): every check handed to an executor (in production the session's
runner, as ``code``), a refused patch never reaching it, a timeout said so; the harness's ``benchmark`` command reading
its request, running both skills on the role's cases and writing the scorecards once."""
from __future__ import annotations

import io
import itertools
import json
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from engineering.benchmark.case_budget import CaseBudget, count_key, read_count, running_prefix
from engineering.benchmark.cases import CommandCheck
from engineering.benchmark.exchange import BenchRequest, read_result
from engineering.benchmark.process import TRAVERSE_MODE, WRITABLE_MODE, Executor, Outcome, open_to_group
from engineering.benchmark.runner import Tools, run_case
from engineering.benchmark.test.fixtures import CASES, DIVIDE, SLUG, Answers, Scripted, attempt, known_fix
from engineering.runtime.harness import benchmark_cmd
from engineering.runtime.harness.skills import SKILLS

TOOLS = Tools.installed()
RESULT_KEY = ('ws/default/runs/01JD0000000000000000000000/fixer-999/commits/' + 'a' * 40
              + '/_bench/attempt-1/v000002.json')


@dataclass
class _Recording:
    """An executor's ``run`` that records each check and answers ``outcome`` (or runs it here, when None)."""

    outcome: Outcome | None = None
    seen: list[tuple[tuple[str, ...], Path, dict[str, str], float]] = field(default_factory=list)

    def __call__(self, argv: Sequence[str], *, cwd: Path, env: Mapping[str, str], timeout_seconds: float) -> Outcome:
        self.seen.append((tuple(argv), cwd, dict(env), timeout_seconds))
        if self.outcome is not None:
            return self.outcome
        from engineering.benchmark.process import run_command
        return run_command(argv, cwd=cwd, env=env, timeout_seconds=timeout_seconds)


def test_a_check_runs_through_the_executor_on_its_repository_and_environment(tmp_path: Path) -> None:
    recording = _Recording()
    prepared: list[tuple[Path, Path]] = []
    executor = Executor(run=recording, scratch=tmp_path, prepare=lambda tree, home: prepared.append((tree, home)))
    result = run_case(CASES[SLUG], Answers('fix', known_fix(SLUG)), TOOLS, executor)
    assert result.passed, result.why
    [(argv, cwd, env, timeout)] = recording.seen
    assert argv[0] == TOOLS.python3
    assert argv[1:3] == ('-I', '-P')
    [(tree, home)] = prepared
    assert tree.is_relative_to(tmp_path)
    assert cwd.is_relative_to(tree)
    assert home == Path(env['HOME'])
    assert timeout == _command_check().timeout_seconds
    assert not any(name.startswith('AWS') for name in env)


def test_a_refused_patch_never_reaches_the_executor(tmp_path: Path) -> None:
    recording = _Recording()
    cheat = attempt(diff='--- a/../x.py\n+++ b/../x.py\n@@ -0,0 +1 @@\n+x\n')
    result = run_case(CASES[SLUG], Answers('cheat', cheat), TOOLS, Executor(run=recording, scratch=tmp_path))
    assert not result.passed
    assert result.why.startswith('refused:')
    assert recording.seen == []


def _command_check() -> CommandCheck:
    """The command check of the ``SLUG`` case (a bug case: its check runs a command)."""
    check = CASES[SLUG].check
    assert isinstance(check, CommandCheck)
    return check


def test_a_check_the_executor_timed_out_fails_its_case_saying_so(tmp_path: Path) -> None:
    executor = Executor(run=_Recording(Outcome(None, 'still running')), scratch=tmp_path)
    result = run_case(CASES[SLUG], Answers('fix', known_fix(SLUG)), TOOLS, executor)
    assert not result.passed
    assert result.why == f'the check timed out after {_command_check().timeout_seconds} s: still running'


def test_a_checks_copy_is_opened_to_the_group_and_nothing_above_its_scratch(tmp_path: Path) -> None:
    scratch = tmp_path / 'scratch'
    tree, home = scratch / 'case' / 'check' / 'repo', scratch / 'case' / 'check' / 'home'
    (tree / 'src').mkdir(parents=True)
    home.mkdir()
    (tree / 'src' / 'a.py').write_text('x = 1\n')
    (tree / 'src' / 'a.py').chmod(0o600)
    before = tmp_path.stat().st_mode & 0o7777
    open_to_group(scratch, tree, home)
    assert (tree / 'src').stat().st_mode & 0o7777 == WRITABLE_MODE
    assert (tree / 'src' / 'a.py').stat().st_mode & 0o777 == 0o660
    assert (scratch / 'case').stat().st_mode & 0o7777 == TRAVERSE_MODE
    assert scratch.stat().st_mode & 0o7777 == TRAVERSE_MODE
    assert tmp_path.stat().st_mode & 0o7777 == before


@dataclass
class _Runner:
    """The session's runner as the harness calls it: each command recorded, then run here (or answered)."""

    answer: dict[str, Any] | None = None
    seen: list[tuple[list[str], dict[str, Any]]] = field(default_factory=list)

    def run(self, argv: Sequence[str], *, timeout_seconds: int, repository_code: bool = True, network: bool = False,
            in_checkout: bool = True, on_wait: Callable[[], None] | None = None) -> dict[str, Any]:
        del on_wait
        self.seen.append((list(argv), {'timeout_seconds': timeout_seconds, 'repository_code': repository_code,
                                       'network': network, 'in_checkout': in_checkout}))
        if self.answer is not None:
            return self.answer
        command, cwd, env = _unwrapped(list(argv))
        done = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True,  # noqa: S603 - the check's own argv as the harness hands it to the runner, no shell
                              timeout=timeout_seconds, check=False)
        return {'exit_code': done.returncode, 'stdout_tail': done.stdout, 'stderr_tail': done.stderr,
                'timed_out': False}


def _unwrapped(argv: list[str]) -> tuple[list[str], str | None, dict[str, str] | None]:
    """``env -i -C <dir> NAME=VALUE... <command>`` as its command, directory and environment (GNU env's ``-C``, which
    the images have; run here without it, so the tests run where env has no ``-C``)."""
    if argv[:3] != ['/usr/bin/env', '-i', '-C']:
        return argv, None, None
    cwd, rest = argv[3], argv[4:]
    pairs = list(itertools.takewhile(lambda part: '=' in part and not part.startswith('/'), rest))
    return rest[len(pairs):], cwd, dict(pair.split('=', 1) for pair in pairs)


def test_the_sessions_executor_hands_each_check_to_the_runner_as_code_with_its_own_environment(tmp_path: Path) -> None:
    runner = _Runner({'exit_code': 0, 'stdout_tail': 'ok', 'stderr_tail': '', 'timed_out': False})
    executor = benchmark_cmd.runner_executor(runner, tmp_path)
    outcome = executor.run(['/usr/bin/python3', '-I', 'test.py'], cwd=tmp_path / 'repo', env={'HOME': '/h', 'B': 'x'},
                           timeout_seconds=2.5)
    [(argv, how)] = runner.seen
    assert argv == ['/usr/bin/env', '-i', '-C', str(tmp_path / 'repo'), 'B=x', 'HOME=/h', '/usr/bin/python3', '-I',
                    'test.py']
    assert how == {'timeout_seconds': 3, 'repository_code': True, 'network': False, 'in_checkout': False}
    assert outcome == Outcome(0, 'ok')
    assert executor.scratch == tmp_path


@pytest.mark.parametrize(('answer', 'outcome'), [
    ({'exit_code': 2, 'stdout_tail': '1 failed', 'stderr_tail': '', 'timed_out': False}, Outcome(2, '1 failed')),
    ({'exit_code': None, 'stdout_tail': '', 'stderr_tail': 'killed', 'timed_out': True}, Outcome(None, 'killed')),
    ({'exit_code': 'x', 'stdout_tail': '', 'stderr_tail': '', 'timed_out': False}, Outcome(1, '')),
], ids=['failed', 'timed-out', 'unreadable'])
def test_the_runners_answer_becomes_the_checks_outcome(tmp_path: Path, answer: dict[str, Any],
                                                       outcome: Outcome) -> None:
    executor = benchmark_cmd.runner_executor(_Runner(answer), tmp_path)
    assert executor.run(['/bin/true'], cwd=tmp_path, env={}, timeout_seconds=1) == outcome


def _request(connection_cases: tuple[Any, ...] = ()) -> BenchRequest:
    record = SKILLS['fixer'].to_record()
    return BenchRequest(role='fixer', failure_case=DIVIDE, baseline={**record, 'version': 1},
                        candidate={**record, 'version': 2},
                        connection_cases=connection_cases, result_key=RESULT_KEY)


def _scripted(monkeypatch: pytest.MonkeyPatch) -> None:
    """The skills answered by script: the baseline (its record's version) fails the failure's case, the candidate
    fixes it."""
    def candidate(skill: Any, model_for: Any) -> Scripted:
        del model_for
        solves = frozenset(CASES) - ({DIVIDE} if skill.version == 1 else set())
        return Scripted(f'fixer@{skill.version}', solves)
    monkeypatch.setattr(benchmark_cmd, 'SkillCandidate', candidate)


def test_measure_runs_both_skills_on_the_roles_cases_alone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _scripted(monkeypatch)
    runner = _Runner()
    body = benchmark_cmd.measure(_request(), model_for=lambda _case: None, runner=runner,
                                 evals=CASES[SLUG].directory.parents[2], scratch_base=str(tmp_path / 'bench'))
    result = read_result(body)
    fixer_cases = {case_id for case_id, case in CASES.items() if case.kind == 'bug'}
    assert set(result.baseline.case_ids) == set(result.candidate.case_ids) == fixer_cases   # (no review, no feature)
    baseline, candidate = result.baseline.result(DIVIDE), result.candidate.result(DIVIDE)
    assert baseline is not None
    assert candidate is not None
    assert not baseline.passed
    assert candidate.passed
    assert runner.seen
    assert all(how['repository_code'] and not how['network'] for _argv, how in runner.seen)


class _S3:
    def __init__(self, objects: dict[str, bytes]) -> None:
        self.objects = objects
        self.puts: list[dict[str, Any]] = []

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, Any]:
        assert Bucket == 'voc-eng-workspace'
        return {'Body': io.BytesIO(self.objects[Key])}

    def put_object(self, **arguments: Any) -> None:
        self.puts.append(arguments)


def test_the_command_writes_its_scorecards_once_at_the_requests_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                                    capsys: pytest.CaptureFixture[str]) -> None:
    _scripted(monkeypatch)
    monkeypatch.setattr(benchmark_cmd, 'SCRATCH_BASE', str(tmp_path))
    monkeypatch.setattr(benchmark_cmd, 'measure', lambda request, **_: json.dumps({'k': request.role}).encode())
    s3 = _S3({'req': _request().to_body()})
    code = benchmark_cmd.run_benchmark('req', {'VOC_WORKSPACE_BUCKET': 'voc-eng-workspace'}, s3=s3,
                                       bedrock=object, runner=_Runner())
    assert code == 0
    [put] = s3.puts
    assert (put['Key'], put['IfNoneMatch'], put['Body']) == (RESULT_KEY, '*', b'{"k": "fixer"}')
    assert json.loads(capsys.readouterr().out) == {'result_key': RESULT_KEY}


def test_each_case_runs_within_its_budget_and_the_sessions_running_count_is_written_as_it_goes(
        monkeypatch: pytest.MonkeyPatch) -> None:
    # (8.00.00, review engineering-12; the owner's decision #13)
    clients: list[Any] = []

    @dataclass
    class _Bedrock:
        def converse(self, **_request: Any) -> dict[str, Any]:
            return {'usage': {'inputTokens': 30, 'outputTokens': 4}}

    def measured(_request: Any, *, model_for: Any, **_: Any) -> bytes:
        for case in ('a', 'b'):
            client = model_for(case)
            clients.append(client)
            client.converse(modelId='m', inferenceConfig={'maxTokens': 100})
        return b'{}'

    monkeypatch.setattr(benchmark_cmd, 'measure', measured)
    s3 = _S3({'req': _request().to_body()})
    assert benchmark_cmd.run_benchmark('req', {'VOC_WORKSPACE_BUCKET': 'voc-eng-workspace'}, s3=s3,
                                       bedrock=_Bedrock, runner=_Runner()) == 0
    assert all(isinstance(client, CaseBudget) for client in clients)
    assert clients[0] is not clients[1]   # (a budget per case)
    counts, result = s3.puts[:-1], s3.puts[-1]
    prefix = running_prefix(RESULT_KEY)
    assert [put['Key'] for put in counts] == [count_key(prefix, 1), count_key(prefix, 2)]
    assert all(put['IfNoneMatch'] == '*' for put in counts)
    assert read_count(counts[-1]['Body']) == (60, 8)   # (both cases' tokens, the last count holds them all)
    assert result['Key'] == RESULT_KEY


def test_a_request_off_its_shape_writes_nothing_and_says_so(capsys: pytest.CaptureFixture[str]) -> None:
    s3 = _S3({'req': _request().to_body().replace(b'voc-bench-request/1', b'other')})
    code = benchmark_cmd.run_benchmark('req', {'VOC_WORKSPACE_BUCKET': 'voc-eng-workspace'}, s3=s3,
                                       bedrock=object, runner=_Runner())
    assert (code, s3.puts) == (benchmark_cmd.EXIT_FAILED, [])
    assert capsys.readouterr().err == 'the benchmark could not run: BenchmarkError\n'


def test_a_running_count_is_there_when_its_head_answers_and_not_when_s3_says_404() -> None:
    """(REVIEW-3 engineering-01) What ``RunningCount.landed`` asks after a failed write: a 404 is not there, any other
    error is not known (raised, so the count writes the number again), an answer is there."""
    from botocore.exceptions import ClientError

    class _Head:
        def __init__(self, code: str | None) -> None:
            self.code = code

        def head_object(self, *, Bucket: str, Key: str) -> dict[str, Any]:
            assert (Bucket, Key) == ('voc-eng-workspace', 'k')
            if self.code is not None:
                raise ClientError({'Error': {'Code': self.code, 'Message': 'x'}}, 'HeadObject')
            return {}

    assert benchmark_cmd._there(_Head(None), 'voc-eng-workspace', 'k') is True
    assert benchmark_cmd._there(_Head('404'), 'voc-eng-workspace', 'k') is False
    with pytest.raises(ClientError):
        benchmark_cmd._there(_Head('403'), 'voc-eng-workspace', 'k')

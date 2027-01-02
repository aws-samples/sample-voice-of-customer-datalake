"""The harness's ``benchmark`` command (8.00.00, G249): a coach's proposed skill version measured against the version it
was written on, in an agent session of its own.

``harness.py benchmark --request-key <key>`` (runtime/benchmark_run.py starts it, as the agent user, in a session whose
role session may only call Bedrock and read and write the run's objects: runtime/launcher.py ``bench_for``):

1. reads the ``voc-bench-request/1`` the runtime wrote under the run's ``_bench/`` keys (benchmark/exchange.py), from
   the workspace bucket the session names (``VOC_WORKSPACE_BUCKET``);
2. takes the cases the role runs: the shipped ones of its kinds (``EVALS``, the image's copy of
   templates/orchestration/evals) and the connection's own, materialized under ``/work/bench`` and loaded with every
   rule of a shipped case (``exchange.suite_for``; a connection case that does not load is refused, named);
3. runs both skills on them on the harness's own Converse loop (benchmark/candidate.py ``SkillCandidate``, the session's
   Bedrock client, each case and skill within its token budget, every answer's tokens in the running count written as
   it goes: benchmark/case_budget.py): the baseline first, then the candidate, each case's patch read and refused before git sees it
   (benchmark/runner.py), and **each case's check handed to the session's runner as repository code**
   (``runner_executor``): run as ``code``, in namespaces of its own, without network, with no credential in its
   environment and none it can read (the agent user's are root-owned ``/run/voc``, readable by the agent user only), its
   environment built from nothing (``env -i``, runner.py ``check_environment``), killed at its timeout by the runner;
4. writes the ``voc-bench-result/1`` (both scorecards, the refused cases) once, at the request's ``result_key`` (under
   this session's own agent keys), and prints one line, ``{"result_key": ...}``; nonzero when it could not.

The gate's verdict is never made here: the runtime reads the scorecards, decides (benchmark/gate.py) and records it on
the version (skills/store.py ``record_benchmark``, as the platform's benchmark step), so nothing this session says can
pass a version by itself.
"""
from __future__ import annotations

import json
import math
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from engineering.benchmark.candidate import SkillCandidate
from engineering.benchmark.case_budget import CaseBudget, RunningCount, count_key, running_prefix
from engineering.benchmark.exchange import (
    MAX_REQUEST_BYTES,
    BenchRequest,
    read_request,
    result_body,
    scratch_directory,
    suite_for,
)
from engineering.benchmark.process import MAX_WHY, Executor, Outcome, open_to_group, printable
from engineering.benchmark.runner import CaseView, run_suite
from engineering.runtime.harness.runner_client import ENV
from engineering.runtime.harness.skills import Skill
from engineering.runtime.harness.tools import Runs

#: The image's copy of the eval cases (templates/orchestration/images/*/Dockerfile).
EVALS: Final = '/opt/voc/evals'
#: Where a benchmark's copies are made: the session's ``/work``, which ``code`` may reach (the ``work`` group's).
SCRATCH_BASE: Final = '/work/bench'
EXIT_FAILED: Final = 1


def runner_executor(runner: Runs, scratch: Path) -> Executor:
    """Each check through the session's runner as repository code (the module's doc, step 3)."""

    def run(argv: Sequence[str], *, cwd: Path, env: Mapping[str, str], timeout_seconds: float) -> Outcome:
        pairs = [f'{name}={value}' for name, value in sorted(env.items())]
        done = runner.run([ENV, '-i', '-C', str(cwd), *pairs, *argv],
                          timeout_seconds=max(1, math.ceil(timeout_seconds)), repository_code=True, network=False,
                          in_checkout=False)
        output = printable(f"{done.get('stdout_tail', '')}\n{done.get('stderr_tail', '')}").strip()[-MAX_WHY:]
        if done.get('timed_out'):
            return Outcome(None, output)
        code = done.get('exit_code')
        return Outcome(code if type(code) is int else 1, output)

    return Executor(run=run, scratch=scratch, prepare=lambda tree, home: open_to_group(scratch, tree, home))


def _get(s3: Any, bucket: str, key: str, limit: int) -> bytes:
    return bytes(s3.get_object(Bucket=bucket, Key=key)['Body'].read(limit + 1))


def _there(s3: Any, bucket: str, key: str) -> bool:
    """Whether ``key`` is in the bucket (a running count whose write's answer was lost); raises when S3 cannot say."""
    try:
        s3.head_object(Bucket=bucket, Key=key)
    except Exception as error:
        if getattr(error, 'response', {}).get('Error', {}).get('Code') in {'404', 'NoSuchKey', 'NotFound'}:
            return False
        raise
    return True


def measure(request: BenchRequest, *, model_for: Callable[[CaseView], Any], runner: Runs,
            evals: Path = Path(EVALS), scratch_base: str = SCRATCH_BASE) -> bytes:
    """Both skills' scorecards on the role's cases (steps 2 and 3), as the result's body."""
    scratch = scratch_directory(scratch_base)   # (each check's copy and home opened to its user by open_to_group)
    cases, refused = suite_for(request.role, evals, request.connection_cases, scratch / 'cases')
    executor = runner_executor(runner, scratch)
    baseline = run_suite(cases, SkillCandidate(Skill.from_record(request.baseline), model_for), executor=executor)
    candidate = run_suite(cases, SkillCandidate(Skill.from_record(request.candidate), model_for), executor=executor)
    return result_body(baseline, candidate, refused)


def run_benchmark(request_key: str, env: Mapping[str, str], *, s3: Any, bedrock: Callable[[], Any],
                  runner: Runs) -> int:
    """The command (the module's doc): 0 once the result is written, ``EXIT_FAILED`` (said on stderr, never a
    request's text) when it could not be."""
    bucket = env.get('VOC_WORKSPACE_BUCKET', '')
    try:
        request = read_request(_get(s3, bucket, request_key, MAX_REQUEST_BYTES))
        client = bedrock()
        prefix = running_prefix(request.result_key)
        count = RunningCount(write=lambda number, body: s3.put_object(
            Bucket=bucket, Key=count_key(prefix, number), Body=body, IfNoneMatch='*', ContentType='application/json'),
            landed=lambda number: _there(s3, bucket, count_key(prefix, number)))
        # (each case and skill its own budget, one running count for them all: benchmark/case_budget.py)
        body = measure(request, model_for=lambda _case: CaseBudget(client, count), runner=runner)
        s3.put_object(Bucket=bucket, Key=request.result_key, Body=body, IfNoneMatch='*',
                      ContentType='application/json')
    except Exception as error:  # noqa: BLE001 - one line on stderr; the runtime reads no result and records nothing
        sys.stderr.write(f'the benchmark could not run: {type(error).__name__}\n')
        return EXIT_FAILED
    sys.stdout.write(json.dumps({'result_key': request.result_key}) + '\n')
    return 0

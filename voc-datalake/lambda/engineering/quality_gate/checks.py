"""The deterministic gate: run a plan's checks, judge each one, and name the tree they judged.

What counts as a failure, per check: an exit code other than 0, a timeout, or a missing tool. A check that looked
at nothing fails too (an ``empty_exit_codes`` exit, or output without ``expect_output``): a gate that scanned
nothing must not pass. A failing setup step (the dependency step) stops the rest of the plan.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from engineering.quality_gate.packs import (
    EMPTY_EXIT,
    EMPTY_OUTPUT,
    FAILED,
    MISSING_TOOL,
    NOTHING_STOP,
    SETUP_FAILED,
    SETUP_STOP,
    TIMED_OUT,
    TOOLS_STOP,
    GatePlan,
    PlannedCheck,
    Tool,
)
from engineering.quality_gate.runner import CommandResult, CommandRunner
from engineering.quality_gate.text import clip, redact

_HASH = re.compile(r'[0-9a-f]{40}(?:[0-9a-f]{24})?\Z')
VERSION_TIMEOUT_S = 60
VERSION_CHARS = 200
GIT_TIMEOUT_S = 600
#: Every git command the gate runs: no hooks, file-system monitor, pager, external diff, submodule recursion or
#: config but its own (system and global config dropped); the checkout's own ``.git/config`` is still read, so its
#: filter drivers are switched off per command (``hardened_git``), and nothing the repository's code planted there
#: runs through it. With recursion off no command runs git inside a submodule, where ``.git/modules/<name>/config``
#: names drivers of its own (a planted ``submodule.recurse=true`` made ``reset --hard`` do that).
GIT = ('git', '-c', 'core.hooksPath=/dev/null', '-c', 'core.fsmonitor=false', '-c', 'core.pager=cat',
       '-c', 'diff.external=', '-c', 'submodule.recurse=false', '--no-pager')
GIT_ENV = {'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_OPTIONAL_LOCKS': '0'}
#: The checkout's own config's filter keys (``filter.<driver>.<key>``, a driver name may hold dots) and its
#: ``core.worktree``, which would point ``clean -ffdx`` at another directory (a checkout naming one is refused).
FILTERS_ARGV = (*GIT, 'config', '--name-only', '--includes', '--get-regexp', r'^(filter\.|core\.worktree$)')
_FILTER_KEY = re.compile(r'filter\.(?P<driver>[^\s=]+)\.[a-z]+\Z')
#: The filter drivers a checkout's config may name; past it (or a key git could not take back as ``-c``) it is
#: refused, as is a listing cut to its tail.
MAX_FILTER_DRIVERS = 20


class GateError(RuntimeError):
    """The gate could not do its job (as opposed to a check that failed)."""


@dataclass(frozen=True)
class CheckResult:
    key: str
    name: str
    kind: str
    root: str
    status: str
    reason: str
    exit_code: int | None = None
    duration_s: float = 0.0
    output: str = ''

    @property
    def blocking(self) -> bool:
        return self.status != 'pass'

    def summary(self) -> dict[str, object]:
        """What the gate record keeps: never the output."""
        return {'key': self.key, 'name': self.name, 'kind': self.kind, 'root': self.root, 'status': self.status,
                'reason': self.reason, 'exit_code': self.exit_code, 'duration_s': round(self.duration_s, 1)}


@dataclass(frozen=True)
class GateRun:
    results: tuple[CheckResult, ...]
    tool_versions: Mapping[str, str] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return all(not result.blocking for result in self.results)

    @property
    def failures(self) -> tuple[CheckResult, ...]:
        return tuple(result for result in self.results if result.blocking)


def judge(check: PlannedCheck, result: CommandResult) -> tuple[str, str]:
    """``(status, reason)`` of one command's result under its check's rules."""
    if result.missing:
        return 'missing_tool', MISSING_TOOL.format(tool=check.argv[0])
    if result.timed_out:
        return 'timeout', TIMED_OUT.format(timeout_s=check.timeout_s)
    if result.exit_code in check.empty_exit_codes:
        return 'empty', EMPTY_EXIT.format(code=result.exit_code)
    if result.exit_code != 0:
        return 'fail', FAILED.format(code=result.exit_code)
    # The runner watched the whole stream for the pattern; the kept tail is the fallback for one that does not.
    if check.expect_output and not result.expect_seen and not re.search(check.expect_output, result.output):
        return 'empty', EMPTY_OUTPUT
    return 'pass', 'ok'


def run_plan(plan: GatePlan, runner: CommandRunner) -> GateRun:
    """Every check of ``plan`` in order; a failing setup step stops the rest."""
    results: list[CheckResult] = []
    setup_failed = ''
    for check in plan.checks:
        if setup_failed:
            results.append(CheckResult(key=check.key, name=check.name, kind=check.kind, root=check.root,
                                       status='fail', reason=SETUP_FAILED.format(setup=setup_failed)))
            continue
        run = runner.run(check.argv, cwd=check.root, timeout_s=check.timeout_s, network=check.kind == 'setup',
                         expect=check.expect_output)
        status, reason = judge(check, run)
        results.append(CheckResult(key=check.key, name=check.name, kind=check.kind, root=check.root, status=status,
                                   reason=reason, exit_code=run.exit_code, duration_s=run.duration_s,
                                   output=redact(run.output)))
        if check.kind == 'setup' and status != 'pass':
            setup_failed = check.name
    return GateRun(results=tuple(results), tool_versions=tool_versions(plan.needs.tools, runner))


def stop_reason(plan: GatePlan, ran: GateRun) -> str:
    """The gate's own reason to stop (7.54.00, ``packs.STOPS``), '' when its checks judged the code: a setup step
    that failed (nothing ran after it), a plan with no check, or failures that are all missing tools."""
    if not plan.checks:
        return NOTHING_STOP
    if any(result.kind == 'setup' and result.blocking for result in ran.results):
        return SETUP_STOP
    if ran.failures and all(result.status == 'missing_tool' for result in ran.failures):
        return TOOLS_STOP
    return ''


def tool_versions(tools: tuple[Tool, ...], runner: CommandRunner) -> dict[str, str]:
    """The first line of each tool's version output (redacted, clipped), or ``missing``."""
    versions = {}
    for tool in tools:
        run = runner.run(tool.version_argv, timeout_s=VERSION_TIMEOUT_S)
        first = run.output.strip().splitlines()[0] if run.output.strip() and run.exit_code == 0 else ''
        line = clip(redact(first), VERSION_CHARS)
        versions[tool.name] = line or 'missing'
    return versions


def hardened_git(git_runner: CommandRunner) -> tuple[str, ...]:
    """``GIT`` with every filter driver the checkout's own config names switched off (its smudge, clean and process
    commands empty, not required): a ``.gitattributes`` line naming it then runs nothing during a reset or a status.
    ``GateError`` when the config cannot be read, names drivers this cannot switch off, or names a ``core.worktree``
    (a reset and a clean of the checkout must act on the checkout)."""
    listed = git_runner.run(FILTERS_ARGV, timeout_s=VERSION_TIMEOUT_S, env=GIT_ENV)
    lines = listed.output.split()
    if listed.exit_code not in (0, 1) or (listed.exit_code == 1 and lines):   # (1: no filter key at all)
        raise GateError(f'git config could not be read: {listed.output.strip()[:200]}')
    if 'core.worktree' in lines:
        raise GateError("the checkout's own git config names a work tree elsewhere (core.worktree)")
    matches = [_FILTER_KEY.fullmatch(line) for line in lines]
    drivers = sorted({match.group('driver') for match in matches if match is not None})
    if None in matches or len(drivers) > MAX_FILTER_DRIVERS:
        raise GateError("the checkout's own git config names filter drivers the gate cannot switch off")
    off = [arg for driver in drivers for key in ('smudge=', 'clean=', 'process=', 'required=false')
           for arg in ('-c', f'filter.{driver}.{key}')]
    return (*GIT, *off)


def reset_checkout(git_runner: CommandRunner) -> None:
    """Put the checkout back to HEAD exactly, removing every file the last round's checks wrote.

    Run as the agent before a round's dependency step, so nothing repository code left behind (a planted
    .npmrc, a changed lock file) reaches the one step that has network. The flows commit before the gate, so
    nothing of theirs is lost.
    """
    git = hardened_git(git_runner)
    for args in (('reset', '--hard', '--quiet', 'HEAD'), ('clean', '-ffdxq')):
        result = git_runner.run([*git, *args], timeout_s=GIT_TIMEOUT_S, env=GIT_ENV)
        if result.exit_code != 0:
            raise GateError(f'git {args[0]} failed: {result.output.strip()[:200]}')


def tree_hash(git_runner: CommandRunner) -> str:
    """The tree id of the checkout's HEAD: the flows commit before the gate, so HEAD is the tree it judges.

    The same tree id on the pull request's head commit proves the PR is that tree. ``git_runner`` runs as the
    agent, not as the sandbox user that ran the repository's code.
    """
    result = git_runner.run([*GIT, 'rev-parse', '--verify', 'HEAD^{tree}'], timeout_s=VERSION_TIMEOUT_S,
                            env=GIT_ENV)
    tree = result.output.strip()
    if result.exit_code != 0 or not _HASH.match(tree):
        raise GateError(f'the checkout has no committed tree: {tree[:200]}')
    status = git_runner.run([*hardened_git(git_runner), 'status', '--porcelain', '--untracked-files=no',
                             '--ignore-submodules'], timeout_s=VERSION_TIMEOUT_S, env=GIT_ENV)
    if status.exit_code != 0 or status.output.strip():
        raise GateError(f'the checkout has uncommitted changes, so HEAD is not the tree that was checked: '
                        f'{status.output.strip()[:200]}')
    return tree

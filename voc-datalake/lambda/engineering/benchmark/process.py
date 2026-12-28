"""How a benchmark case's commands run (8.00.00, G249: moved out of runner.py with the executor seam).

``run_command`` runs an argv without a shell, in a directory, with exactly the environment given, its process group
killed at its timeout, its output's scrubbed and printable end kept (``Outcome``). It runs the runner's own git, and,
on this machine, each case's check: ``LOCAL``, the ``Executor`` the tests and the operator's ``drive.py`` use. An
``Executor`` says where the check runs instead: the agent session's (runtime/harness/benchmark_cmd.py) hands it to the
session's runner as repository code (the ``code`` user, its own namespaces, no network), under ``/work``, with each
case's copy opened to the ``work`` group first (``open_to_group``).

The standard library and the runner's own scrubbing only, so the agents' images ship it.
"""
from __future__ import annotations

import contextlib
import os
import re
import signal
import stat
import subprocess
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from engineering.runtime.unit_runner import scrub_text

#: How much of a check's output a result keeps (its end, where test runners say what failed).
MAX_WHY: Final = 1_000
#: Control characters but the newline and the tab (C0, DEL and C1).
_CONTROL: Final = re.compile(r'[\x00-\x08\x0b-\x1f\x7f-\x9f]')


@dataclass(frozen=True)
class Outcome:
    exit_code: int | None
    output: str

    @property
    def timed_out(self) -> bool:
        return self.exit_code is None


def printable(text: str) -> str:
    """``text`` without NUL and the other control characters (newlines and tabs kept), so a check's output can
    always become a reason the skills store records."""
    return _CONTROL.sub('', text)


def run_command(argv: Sequence[str], *, cwd: Path, env: Mapping[str, str], timeout_seconds: float) -> Outcome:
    """``argv`` without a shell, in ``cwd``, with exactly ``env``; its process group killed at the timeout and once
    it ends (a child that called ``setsid`` has left the group and escapes it). The output goes to a file (memory
    stays bounded) and its scrubbed end is kept."""
    with tempfile.TemporaryFile() as output:
        process = subprocess.Popen(  # noqa: S603 — a case's checked argv or the runner's own git, never a shell string
            list(argv), cwd=cwd, env=dict(env), stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
            start_new_session=True)
        timed_out = False
        try:
            process.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            timed_out = True
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(process.pid, signal.SIGKILL)
        process.wait()
        size = output.seek(0, os.SEEK_END)
        output.seek(max(size - MAX_WHY * 4, 0))
        text = scrub_text(printable(output.read().decode('utf-8', errors='replace')))[-MAX_WHY:]
    return Outcome(None if timed_out else process.returncode, text.strip())


def _keep(_tree: Path, _home: Path) -> None:
    """``LOCAL``'s preparation of a check's tree and home: none (its check runs as this process's user)."""


@dataclass(frozen=True)
class Executor:
    """Where a case's check runs: ``run`` (``run_command``'s signature), under ``scratch`` (None: the system's
    temporary directory), each check's repository and home handed to ``prepare`` first (the session's: opened to the
    group its runner's ``code`` user is in)."""

    #: (a callable default is a ``field``: kept on the instance, never bound as a method, as CodeQL also reads it)
    run: Callable[..., Outcome] = field(default=run_command)
    scratch: Path | None = None
    prepare: Callable[[Path, Path], None] = field(default=_keep)


LOCAL: Final = Executor()
#: A directory a check's user only passes through (the group's ``r-x``), and one it writes in (``rwx``, setgid so
#: what it makes stays the group's).
TRAVERSE_MODE: Final = 0o2750
WRITABLE_MODE: Final = 0o2770


def open_to_group(scratch: Path, tree: Path, home: Path) -> None:
    """``tree`` and ``home`` (both under ``scratch``) readable and writable by the scratch's group, every directory
    between them and ``scratch`` passable, and nothing else opened (never a link: a fixture holds none, the tree is
    walked once its patch is applied)."""
    for writable in (tree, home):
        for directory, _names, files in os.walk(writable, followlinks=False):
            os.chmod(directory, WRITABLE_MODE)
            for name in files:
                held = (Path(directory) / name).lstat()
                if stat.S_ISREG(held.st_mode):   # (a link is never followed, and Linux has no lchmod)
                    os.chmod(Path(directory) / name, stat.S_IMODE(held.st_mode) | 0o660)  # noqa: S103 - the scratch's group only, never others: the check's user reads and writes its copy
        parent = writable.parent
        while parent != scratch.parent and parent.is_relative_to(scratch):
            os.chmod(parent, TRAVERSE_MODE)
            parent = parent.parent

"""A command's output as ``run`` shows it (8.00.00): each stream whole when it is short, else its head and its tail
with the bytes between them said, and the whole stream in a file of the agent's own whose path the result names, which
``read_file`` pages as it pages a checkout's file.

The whole stream comes from the runner's pages (``unit_runner.CommandJob.output``: masked as a tail is, at most
``MAX_OUTPUT_BYTES``) through ``RunnerClient.output``. The file is under the agent's home (``AgentContext.outputs_dir``,
``$HOME/.voc/outputs``), which repository code can neither read nor write; it is written once, never through a link,
read back without following one, and the newest ``MAX_OUTPUT_FILES`` are kept. A runner that pages nothing (a test's)
keeps the result as it was: each stream's tail.

The idea is pi's (earendil-works/pi, MIT: its bash tool keeps a bounded part of the output and names a file with all of
it); this code and its wording are the platform's own.
"""
from __future__ import annotations

import contextlib
import os
import re
import secrets
import stat
import time
from collections.abc import Callable, Mapping
from typing import Any, Final, Protocol, runtime_checkable

from engineering.runtime.harness.workspace import OutsideCheckout
from engineering.runtime.unit_runner import MAX_OUTPUT_BYTES, OUTPUT_STREAMS

#: What ``run`` shows of a long stream: its first and last bytes, each cut at a line end when one is near.
HEAD_BYTES: Final = 2_000
TAIL_BYTES: Final = 6_000
#: A stream the runner says is at most this long is whole in its tail (the runner keeps 4,000 characters): no page read.
SHOWN_WHOLE_BYTES: Final = 3_000
MAX_OUTPUT_FILES: Final = 40
#: The pages one stream is read in at most (the runner's own bound, ``MAX_OUTPUT_BYTES``, comes first).
MAX_PAGES: Final = 1_000
OUTPUT_NAME: Final = re.compile(r'run-\d{20}-[0-9a-f]{8}-(?:stdout|stderr)\.txt')

Fenced = Callable[[str, str], str]


@runtime_checkable
class OutputPages(Protocol):
    """A runner that pages a finished command's whole streams (``RunnerClient.output``)."""

    def output(self, exec_id: str, stream: str, offset: int) -> dict[str, Any]: ...


class Outputs:
    """The agent's own output files, in ``directory``."""

    def __init__(self, directory: str) -> None:
        self.directory = directory

    def save(self, stream: str, text: str) -> str:
        """``text`` in a new file of its own (never through a link), the oldest past ``MAX_OUTPUT_FILES`` removed; its
        path."""
        os.makedirs(self.directory, mode=0o700, exist_ok=True)
        path = os.path.join(self.directory, f'run-{time.time_ns():020d}-{secrets.token_hex(4)}-{stream}.txt')
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8', errors='replace') as file:
            file.write(text)
        names = sorted(name for name in os.listdir(self.directory) if OUTPUT_NAME.fullmatch(name))
        for name in names[:-MAX_OUTPUT_FILES]:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(os.path.join(self.directory, name))
        return path

    def name_of(self, path: str) -> str | None:
        """The output file's name when ``path`` names one of this directory's (as ``save`` answered it), else None."""
        name = os.path.basename(path)
        if not self.directory or os.path.dirname(path) != self.directory or not OUTPUT_NAME.fullmatch(name):
            return None
        return name

    def read(self, name: str, limit: int) -> tuple[bytes, bool]:
        """The output file's first ``limit`` bytes and whether it holds more; ``OutsideCheckout`` when it is gone, a
        link or not a plain file."""
        directory = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            try:
                fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
            except OSError as error:
                raise OutsideCheckout(f'no output file {name} (only the newest {MAX_OUTPUT_FILES} are kept)') from error
            with os.fdopen(fd, 'rb') as file:
                info = os.fstat(file.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
                    raise OutsideCheckout(f'{name} is not a plain file')
                data = file.read(limit + 1)
        finally:
            os.close(directory)
        return data[:limit], len(data) > limit


def whole(pages: OutputPages, exec_id: str, stream: str) -> tuple[str, bool]:
    """The stream's output, page by page, and whether the runner stopped (at ``MAX_OUTPUT_BYTES``) before its end;
    ``OSError`` for a page off its shape."""
    parts: list[str] = []
    offset, size = 0, 0
    for _ in range(MAX_PAGES):
        page = pages.output(exec_id, stream, offset)
        text, end, size = page.get('text'), page.get('end'), page.get('bytes')
        if not isinstance(text, str) or type(end) is not int or type(size) is not int or end < offset:
            raise OSError('the runner answered a page off its shape')
        parts.append(text)
        if page.get('more') is not True or end == offset:
            return ''.join(parts), size > end
        offset = end
    return ''.join(parts), size > offset


def head_and_tail(text: str) -> tuple[str, str, int]:
    """``text``'s first ``HEAD_BYTES`` and last ``TAIL_BYTES`` (each cut at a line end within its second half), and the
    bytes between them; ``(text, '', 0)`` when it fits."""
    data = text.encode('utf-8')
    if len(data) <= HEAD_BYTES + TAIL_BYTES:
        return text, '', 0
    head, tail = data[:HEAD_BYTES], data[-TAIL_BYTES:]
    line_end = head.rfind(b'\n')
    if line_end >= HEAD_BYTES // 2:
        head = head[:line_end + 1]
    line_start = tail.find(b'\n')
    if 0 <= line_start < TAIL_BYTES // 2:
        tail = tail[line_start + 1:]
    return (head.decode('utf-8', errors='ignore'), tail.decode('utf-8', errors='ignore'),
            len(data) - len(head) - len(tail))


def _kept(outputs: Outputs | None, stream: str, text: str, *, capped: bool) -> str:
    """Where the whole stream is, as the result says it."""
    if outputs is None:
        return 'The whole output is not kept in this session.'
    try:
        path = outputs.save(stream, text)
    except OSError:
        return 'The whole output could not be kept.'
    first = f' (its first {MAX_OUTPUT_BYTES // (1024 * 1024)} MB)' if capped else ''
    return f'The whole output{first} is in {path}: read it with read_file (that path, in pages: offset and limit).'


def stream_text(result: Mapping[str, Any], stream: str, data: Fenced, *, pages: object,
                outputs: Outputs | None) -> str:
    """One stream of ``result`` as ``run`` shows it: whole, fenced as ``stream``; or, when longer than a head and a
    tail, the platform's line (its size, the bytes not shown, where the whole is), then its head and tail fenced."""
    tail = str(result.get(f'{stream}_tail', ''))
    size, exec_id = result.get(f'{stream}_bytes'), result.get('exec_id')
    if (type(size) is not int or size <= SHOWN_WHOLE_BYTES or not isinstance(exec_id, str)
            or not isinstance(pages, OutputPages)):
        return data(stream, tail)
    try:
        text, capped = whole(pages, exec_id, stream)
    except (OSError, ValueError):
        return f'{stream}: {size:,} bytes; only its tail is shown (its pages could not be read).\n{data(stream, tail)}'
    first, last, dropped = head_and_tail(text)
    if not dropped:
        return data(stream, text)
    if capped:
        # (past the runner's cap the pages end before the stream does: its tail is the result's own, the real end)
        last = tail
        dropped = max(size - len(first.encode('utf-8')) - len(last.encode('utf-8')), 0)
    line = (f'{stream}: {size:,} bytes, of which {dropped:,} in the middle are not shown. '
            f'{_kept(outputs, stream, text, capped=capped)}')
    return '\n'.join((line, data(f'{stream}:head', first), data(f'{stream}:tail', last)))


def ran_text(result: Mapping[str, Any], data: Fenced, *, pages: object, outputs: Outputs | None) -> str:
    """A command's result as ``run`` shows it: its exit code, then each stream (``stream_text``)."""
    head = f'exit code {result.get("exit_code")}' + (' (timed out)' if result.get('timed_out') else '')
    return '\n'.join((head, *(stream_text(result, stream, data, pages=pages, outputs=outputs)
                              for stream in OUTPUT_STREAMS)))

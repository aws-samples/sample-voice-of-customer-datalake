"""Whether a refresh's commit still holds a kept citation (7.210.00): the check an Understand run's draft makes.

The Understand flow's mapper agent writes its notes in its own session (``write_notes``, runtime/harness/role_tools.py)
and the run's end drafts each package's pack from them (runtime/understand_end.py ``draft_pack``, through
``refresh.publish_refresh``). A claim the draft keeps from the latest approved version (its people's edits included)
cites the commit that version was built from: ``citation_check`` tells the reduce (knowledge/reduce.py ``check``)
whether the refresh's commit still holds each such ``path:line``, so one it no longer holds is marked stale for the
draft's approver.

``Sources`` is what the check reads: the package's files and their sizes, and how to read one (the commits and pull
requests a shard may cite too, for a caller that lists them). Since 8.00.00 the run's end builds it from the mapper's
listing of its package (runtime/listing.py: the files, their sizes and their line counts as the mapper numbers lines,
``lines``), and a listing that is not ``complete`` never says a path is gone.

(8.00.00) Before, this module also held ``understand_package``, the map step run in one process with a model client of
its own and a publish from inside the session, which the agent's role cannot do; nothing ran it, and the flow's mapper
agent and the run's end do that work, so it is gone.
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from engineering.knowledge.workspaces import ROOT
from engineering.runtime.outputs import cited_span, lines_of

if TYPE_CHECKING:   # (the map step's shards: the run's end, a Lambda, never loads them)
    from engineering.knowledge.shards import Entry


@dataclass(frozen=True)
class ListedFile:
    """(8.00.00) A file a mapper's listing names: its repository path and its size in bytes (``shards.Entry``'s
    shape)."""

    ref: str
    size: int


@dataclass(frozen=True)
class Sources:
    """What was listed for the package, and how to read one item's text (None: gone)."""

    files: Sequence[ListedFile | Entry]
    commits_newest_first: Sequence[ListedFile | Entry]
    pull_requests: Sequence[ListedFile | Entry]
    read: Callable[[str], str | None]
    #: (8.00.00) The files' line counts as the mapper numbers them, where known (a mapper's listing,
    #: runtime/listing.py): a file named here is never read.
    lines: Mapping[str, int] | None = None
    #: (8.00.00) ``files`` is every file of the package: False for a listing cut at its bound, where a path it does not
    #: name is not known gone.
    complete: bool = True


def _unread(_ref: str) -> None:
    """The run's end reads no repository file: a file its listing did not count is not known."""


def listing_sources(files: Mapping[str, tuple[int, int | None]], *, complete: bool) -> Sources:
    """(8.00.00) The sources of a mapper's listing (runtime/listing.py: path -> its size and line count, or None),
    as an Understand run's end checks its draft's kept citations against them: no file is read."""
    counted = {path: lines for path, (_size, lines) in files.items() if lines is not None}
    return Sources(files=[ListedFile(path, size) for path, (size, _lines) in files.items()], commits_newest_first=(),
                   pull_requests=(), read=_unread, lines=counted, complete=complete)


#: (7.210.00) What checking a refresh's kept citations may read: at most this many files, each at most this big, and
#: this many bytes in all (the sizes the listing gives); past any of them a citation is not known (not marked).
MAX_CHECKED_FILES = 200
MAX_CHECKED_FILE_BYTES = 2 * 1024 * 1024
MAX_CHECKED_BYTES = 32 * 1024 * 1024


def _owner(path: str, packages: Collection[str]) -> str:
    """The package a repository path belongs to: the longest package path it is under, else the root ``.``."""
    under = [p for p in packages if p != ROOT and path.startswith(f'{p}/')]
    return max(under, key=len) if under else ROOT


def citation_check(sources: Sources, package: str = ROOT, packages: Collection[str] = ()
                   ) -> Callable[[str], bool | None]:
    """Whether the refresh's commit holds a kept ``path:line`` citation (7.210.00): False when a path of ``package``
    (``packages``: every package's path, to tell its files from another's) is not among its files (and the listing is
    ``complete``), or the line (a span's last, ``path:first-last``) is past the file's end as the mapper numbers lines;
    True when it is there; None when not known (a commit, a review comment, another package's path, which a person's
    edit may cite, a file that cannot be read, or past the read bounds). Each file is read once, and a file whose line
    count ``sources.lines`` holds is never read."""
    sizes = {entry.ref: entry.size for entry in sources.files}
    known = dict(sources.lines or {})
    lengths: dict[str, int | None] = {}
    spent = 0

    def check(citation: str) -> bool | None:
        nonlocal spent
        span = None if citation.startswith('https://') else cited_span(citation)
        if span is None or span[1] < 1:
            return None
        path, _, last = span
        if path not in sizes:
            return False if sources.complete and _owner(path, packages) == package else None
        if path in known:
            return last <= known[path]
        if path not in lengths:
            size = sizes[path]
            if (len(lengths) >= MAX_CHECKED_FILES or size > MAX_CHECKED_FILE_BYTES
                    or spent + size > MAX_CHECKED_BYTES):
                return None
            spent += size
            text = sources.read(path)
            lengths[path] = None if text is None else len(lines_of(text))
        length = lengths[path]
        return None if length is None else last <= length

    return check

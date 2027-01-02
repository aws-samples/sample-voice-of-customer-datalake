"""``edit_file`` (8.00.00): one file of the checkout changed by replacing exact text, not rewritten whole by the model.

``old_text`` must appear in the file exactly once, or, with ``replace_all``, at least once (every place is replaced);
otherwise nothing is written and the refusal says how many times it appears. The file keeps its line ends: in a file
whose every line ends in CRLF, ``old_text`` and ``new_text`` are matched and written with CRLF (the model reads them
as ``read_file`` shows them). The path rules are ``write_file``'s (``Workspace.read_bytes`` and ``Workspace.write``: no
link, no hard link, no ``..``, no ``.git``, at most 1 MB), and an executable file stays executable. A file that is not
UTF-8 text is refused (rewriting it would change bytes the edit never named).

The idea is pi's (earendil-works/pi, MIT: its edit tool applies exact text replacements); this code and its wording
are the platform's own.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from engineering.runtime.harness.workspace import MAX_WRITE_BYTES, OutsideCheckout, Workspace


@dataclass(frozen=True)
class Edited:
    """What ``edit`` did: the places it replaced and the bytes it wrote."""

    replaced: int
    written: int


def _texts(arguments: Mapping[str, Any]) -> tuple[str, str, bool]:
    old, new, every = arguments.get('old_text'), arguments.get('new_text'), arguments.get('replace_all')
    if not isinstance(old, str) or not old:
        raise ValueError('old_text must be the exact text to replace, not empty')
    if not isinstance(new, str):
        raise ValueError('new_text must be a string (empty to delete old_text)')
    if every is not None and not isinstance(every, bool):
        raise ValueError('replace_all is true or false')
    if new == old:
        raise ValueError('new_text is old_text: nothing would change')
    return old, new, every is True


def _crlf_file(text: str) -> bool:
    """Every line end of ``text`` is a CRLF (and it has one)."""
    return '\r\n' in text and text.count('\r\n') == text.count('\n')


def _as_crlf(text: str) -> str:
    """``text`` with every line end a CRLF (one it already has kept as one)."""
    return text.replace('\r\n', '\n').replace('\n', '\r\n')


def edit(workspace: Workspace, path: str, arguments: Mapping[str, Any]) -> Edited:
    """Replace ``old_text`` with ``new_text`` in the checkout's file ``path`` (``ValueError`` or ``OutsideCheckout``
    when it cannot: nothing is written then)."""
    old, new, every = _texts(arguments)
    found = workspace.read_bytes(path, MAX_WRITE_BYTES)
    if found.cut:
        raise OutsideCheckout(f'{path} is over {MAX_WRITE_BYTES // (1024 * 1024)} MB: no file that large is written')
    try:
        text = found.data.decode('utf-8')
    except UnicodeDecodeError as error:
        raise ValueError(f'{path} is not UTF-8 text, so it is not edited') from error
    if _crlf_file(text):
        old, new = _as_crlf(old), _as_crlf(new)
    count = text.count(old)
    if count == 0:
        raise ValueError(f'old_text is not in {path}: read the file again and give the text exactly as it is there, '
                         'spaces and line ends included')
    if count > 1 and not every:
        raise ValueError(f'old_text appears {count} times in {path}: give more of the text around the place you mean, '
                         f'so that it appears once, or set replace_all to replace all {count}')
    changed = text.replace(old, new) if every else text.replace(old, new, 1)
    written = workspace.write(path, changed, executable=found.executable)
    return Edited(count if every else 1, written)

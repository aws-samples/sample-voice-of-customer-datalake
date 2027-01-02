"""A key's Kiro models, from ``kiro-cli chat --list-models --format json`` (7.615.00, slice D2b; the Mac VoC's point 5,
voc-lead's 21:45 and 21:51: "a non-zero exit or unparsed JSON read as unread").

The JSON form's shape is not documented and has not been seen with a key (the first listing on a deployment is its
check). So only the plain shapes a model list has are read: an array of names, or of objects naming each model by
``name``, ``id``, ``model_id`` or ``modelId`` (the first of those it holds), at the top or under ``models``. Anything
else is unread, by its kind (``unread``), and lists nothing: every role then stays on the native harness. A name is
kept only in Kiro's shape (kiro_pin's spelling: lower case, digits, dots and dashes), since names reach the agents
table and the Registry.

``list_models`` runs the listing in the image (``harness.py kiro-models``): the pinned kiro-cli only (its ``--version``
as ``KiroAcp.check`` reads it), the key read with the session's own role (a Kiro session's: slice C) and handed to
kiro-cli's environment only (``kiro.kiro_env``, the adapter's own), never its argv, a log or the answer; a failure
says its kind and lists nothing. Run in the image only; the runtime reads what it printed with
harness/kiro_printed.py.
"""
from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable, Mapping
from typing import Any, Final

# (the listing's value and its names' shape: one home, the runtime's reader, harness/kiro_printed.py)
from engineering.runtime.harness.kiro_printed import NAME, Listing
from engineering.runtime.harness.kiro_printed import unread as _unread

__all__ = ['list_models']

#: kiro-cli's listing, its JSON form (the CLI reference: "JSON output for scripting").
LISTING_ARGV: Final = ('chat', '--list-models', '--format', 'json')
#: How long the listing may take (no message is sent: no credit is spent).
LISTING_SECONDS: Final = 120

#: The fields an object may name its model by, in the order read.
_NAME_FIELDS: Final = ('name', 'id', 'model_id', 'modelId')
def _name(entry: Any) -> str | None:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        return next((entry[field] for field in _NAME_FIELDS if isinstance(entry.get(field), str)), None)
    return None


def read_listing(exit_code: int, output: str) -> Listing:
    """``kiro-cli``'s exit code and standard output, as a listing (the module docstring)."""
    if exit_code != 0:
        return _unread(f'kiro-cli exited {exit_code}')
    try:
        parsed = json.loads(output)
    except ValueError:
        return _unread('not JSON')
    entries = parsed.get('models') if isinstance(parsed, dict) else parsed
    if not isinstance(entries, list):
        return _unread('not a list of models')
    names = [_name(entry) for entry in entries]
    if any(name is None for name in names):
        return _unread('a model with no name')
    if not names:
        return _unread('no model listed')
    if not all(NAME.fullmatch(str(name)) for name in names):
        return _unread('a name off its shape')
    return Listing(models=tuple(dict.fromkeys(str(name) for name in names)), unread='')


def list_models(*, binary: str, version: str, home: str, harness_env: Mapping[str, str], key: Callable[[], str],
                run: Callable[..., Any] = subprocess.run) -> Listing:
    """The key's models (the module docstring); ``run`` is ``subprocess.run``'s shape."""
    # (the image's: never at a Lambda's import)
    from engineering.runtime.harness.kiro import PATH, kiro_env

    plain = {'PATH': PATH, 'HOME': home, 'LANG': 'C.UTF-8'}
    os.makedirs(os.path.join(home, 'tmp'), mode=0o700, exist_ok=True)
    shown = run([binary, '--version'], capture_output=True, text=True, timeout=60, env=plain, check=False).stdout
    if not version or str(shown).strip().split()[-1:] != [version]:
        return _unread(f'not the pinned kiro-cli {version}')
    try:
        secret = key()
    except Exception:  # noqa: BLE001 - its kind only: a reader's error may quote what it asked
        return _unread('the key could not be read')
    try:
        done = run([binary, *LISTING_ARGV], capture_output=True, text=True, timeout=LISTING_SECONDS,
                   env=kiro_env(home, harness_env, secret), cwd=home, check=False)
    except subprocess.TimeoutExpired:
        return _unread('kiro-cli took too long')
    return read_listing(int(done.returncode), str(done.stdout))

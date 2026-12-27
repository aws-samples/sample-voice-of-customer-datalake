"""The audit rows of a person's engineering writes (8.00.00, G204; TENETS.md D4): the agent memory's curation, a skill's
promotion, a knowledge pack's edit, a run's raised caps and a hand-started Learn pass.

Each write keeps its own record first, in the same transaction as the change: the store's create-only rows (a memory's
``LOG#`` and version rows, a skill version's row and ``LOG#`` rows, a pack version's author and base, a run's
``RUNLOG#…#caps_raised`` row), who, when and what. Beside it, the scope's engineering audit gets one create-only row per
write (shared/audit_rows.py ``put_new_audit_row``) in the deployment's ``AUDIT#engineering`` or, inside a workspace,
its own ``WS#{ws}#SETTINGS#engineering`` partition (shared/engineering_settings_view.py ``SettingsView.audit_key``, as
the Kiro key's rows): ``done`` once the write went through, ``failed`` when it failed (a store or service out of reach),
none for a request the store refused before it wrote anything (``refusals``: a 4xx changes nothing, the audit
included). A row holds who (``actor``), what (``kind``), when and the ids the write named (a connection, a role, a
memory, a version, a run): never what was written (a statement, a skill's text, a claim, a reason).
"""
from __future__ import annotations

import contextlib
import secrets
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.audit_rows import put_new_audit_row
from shared.engineering_settings_view import settings_view
from shared.logging import logger

__all__ = ['AUDITED_IDS', 'audited']

#: The ids a row may name, each a short text (a number is written as its digits): nothing else reaches it.
AUDITED_IDS: Final = frozenset({'connection', 'scope', 'role', 'memory_id', 'version', 'package', 'run_id', 'flow',
                                'week', 'source_connection', 'source_version', 'caps'})
MAX_ID_TEXT: Final = 200


def _ids(ids: Mapping[str, object]) -> dict[str, str]:
    unknown = set(ids) - AUDITED_IDS
    if unknown:
        raise ValueError(f'an engineering audit row names ids only, never {sorted(unknown)}')
    return {name: str(value)[:MAX_ID_TEXT] for name, value in ids.items() if value not in (None, '')}


def _row(table: Any, kind: str, status: str, *, by: str, at: datetime, ids: Mapping[str, str],
         error: str = '') -> None:
    view = settings_view(table)
    item: dict[str, Any] = {**view.audit_key(f'{at.isoformat()}#{secrets.token_hex(4)}#{status}'), 'kind': kind,
                            'status': status, 'actor': by, 'at': at.isoformat(), **ids}
    if view.workspace is not None:
        item['workspace_id'] = view.workspace.ws
    if error:
        item['error_code'] = error[:MAX_ID_TEXT]
    put_new_audit_row(view, item)


def audited[T](table: Any, kind: str, *, by: str, ids: Mapping[str, object], write: Callable[[], T],
               refusals: tuple[type[Exception], ...] = (),
               clock: Callable[[], datetime] = lambda: datetime.now(UTC)) -> T:
    """``write()``, then its ``done`` row (``kind``: what, ``by``: who, ``ids``: which); when it raises one of
    ``refusals`` (the store's own refusals, before anything is written) no row, else a ``failed`` row with the error's
    type; raised again either way. ``table``: voc-agents (the running scope's view of it is taken here)."""
    named = _ids(ids)
    try:
        answer = write()
    except refusals:
        raise
    except Exception as error:
        with contextlib.suppress(ClientError, BotoCoreError):   # (the write's own error is what the caller answers)
            _row(table, kind, 'failed', by=by, at=clock(), ids=named, error=type(error).__name__)
        raise
    try:
        _row(table, kind, 'done', by=by, at=clock(), ids=named)
    except (ClientError, BotoCoreError):
        # (the write went through and its own record holds it: never answered "not saved" for its audit row alone)
        logger.exception('engineering: a write\'s audit row could not be put', extra={'kind': kind})
    return answer

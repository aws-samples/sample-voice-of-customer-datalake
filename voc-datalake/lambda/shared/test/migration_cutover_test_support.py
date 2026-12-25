"""Helpers shared by the tests of the cut-over, its checks and M4's rollback (scripts/workspaces/migrate_cutover.py,
migrate_rollback.py, migration_m3_checks.py, migration_rollback_compare.py and migration_counters.py): the scripts
loaded by path, M2's participants world after the delta pass, the parts stubbed, an AWS fault, a held store's renewal
log and the command line's refusals before any read."""
from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, copy_deployment, loaded_script, run_copy_step
from shared.test.repo_paths import repo_root

_WORKSPACES: Final = repo_root() / 'scripts' / 'workspaces'

#: A person and a list as the deployment holds them, before M2's participants step.
PERSON: Final = {'pk': 'PERSON#per_1', 'sk': 'META', 'email': 'pat@example.com', 'status': 'active',
                 'gsi1pk': 'PEOPLE', 'gsi1sk': 'pat@example.com', 'updated_at': '2026-12-01T00:00:00+00:00'}
LIST: Final = {'pk': 'LIST#lst_1', 'sk': 'META', 'name': 'Beta testers', 'gsi1pk': 'LISTS', 'gsi1sk': 'beta testers'}


def _held(ok: bool, what: object) -> None:
    """A helper's own check: an AssertionError naming ``what`` fails the test that called it."""
    if not ok:
        raise AssertionError(what)


def rollback_script() -> Iterator[ModuleType]:
    """migrate_rollback.py loaded by path, for a module-scoped fixture to yield from."""
    yield from loaded_script('migrate_rollback', _WORKSPACES / 'migrate_rollback.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover', 'migrate_rollback', 'migration_unroute',
                              'migration_routes', 'migration_rollback_compare', 'migration_last_check',
                              'migration_verify', 'migration_people', 'migration_quiet'))


def m3_checks_script() -> Iterator[ModuleType]:
    """migration_m3_checks.py loaded by path, for a module-scoped fixture to yield from."""
    yield from loaded_script('migration_m3_checks', _WORKSPACES / 'migration_m3_checks.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migration_m3_checks', 'migration_last_check',
                              'migration_last_check_tokens', 'migration_readback', 'migration_verify',
                              'migration_routes', 'migration_people', 'migration_quiet'))


def participants_world(m2: ModuleType, rows: Iterable[Mapping[str, Any]], holder: str,
                       freeze: str) -> Iterator[SimpleNamespace]:
    """M2's participants step over ``rows``, then the delta pass's from ``freeze``: the delta's store, default's id and
    the participants table."""
    for found in copy_deployment(m2, (), tables={'voc-participants': [dict(row) for row in rows]}):
        copied = run_copy_step(m2, 'participants', found.store, holder)
        _held(copied.get('status') == 'ready', f'the participants step: {copied}')
        delta = dataclasses.replace(found.store, delta=freeze)
        passed = run_copy_step(m2, 'participants', delta, holder)
        _held(passed.get('status') == 'ready', f'the delta pass: {passed}')
        yield SimpleNamespace(store=delta, ws=found.ws, participants=found.tables['voc-participants'])


def stub_part(name: str, answers: Mapping[str, dict[str, Any]], ran: list[str], default: str,
              counted: str) -> Callable[..., Any]:
    """A part logging ``name`` into ``ran`` and answering ``answers[name]`` (ready with ``{name}_{counted}`` by
    default), asserting it is given ``default`` and a renewal that holds."""
    def part(_store: Any, ws: str, renew: Callable[[], bool]) -> dict[str, Any]:
        given = (ws, renew())
        _held(given == (default, True), f'{name} was given {given}, not ({default!r}, True)')
        ran.append(name)
        return answers.get(name, {'status': 'ready', 'summary': {f'{name}_{counted}': 1}})
    return part


def faulty_part(fault: str, operation: str) -> Callable[..., Any]:
    """A part raising an AWS error: a throttled ``operation`` for ``throttle``, else a lost connection."""
    from botocore.exceptions import ClientError, EndpointConnectionError

    def faulty(_store: Any, _ws: str, _renew: Callable[[], bool]) -> dict[str, Any]:
        if fault == 'throttle':
            raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, operation)
        raise EndpointConnectionError(endpoint_url='https://dynamodb')
    return faulty


class RenewLog:
    """A held store as far as a renewal goes: each holder logged, every renewal held."""

    def __init__(self) -> None:
        self.renewed: list[str] = []

    def renew_lock(self, holder: str) -> bool:
        self.renewed.append(holder)
        return True


def no_region(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No region anywhere: neither the environment nor an AWS config file names one."""
    for name in ('AWS_DEFAULT_REGION', 'AWS_REGION', 'AWS_PROFILE', 'AWS_DEFAULT_PROFILE'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('AWS_CONFIG_FILE', str(tmp_path / 'no-config'))


def stacks_never_read(script: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    """A clean checkout whose stacks fail the test if read."""
    def never(*_args: Any) -> Any:
        raise AssertionError('the stacks were read')

    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc1234', True))
    monkeypatch.setattr(script.m1, 'read_deployment', never)


def reported(script: ModuleType, tmp_path: Path, argv: list[str]) -> dict[str, Any]:
    """The command line run with ``argv`` and ``--report``: the report it wrote."""
    path = tmp_path / 'report.json'
    script.main([*argv, '--report', str(path)])
    return json.loads(path.read_text())

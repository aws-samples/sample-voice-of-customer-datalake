"""The checkout and dependency caches act in the run's own engineering scope (8.00.00 review, D8).

Connection ids repeat across workspaces: a workspace's run must fill with its own connection's credential, under its
own claim row and its own S3 keys, and its sessions mount only that prefix. Before the fix the writer ran in the
deployment's scope whatever run it filled for.
"""
from __future__ import annotations

import io
import json
import re
from dataclasses import dataclass, field
from typing import Any

import pytest

from engineering.connectors import cache
from engineering.connectors.cache_layout import (
    EntryRefused,
    claim_key,
    connection_prefix,
    deps_prefix,
    entry_prefix,
    ready_key,
)
from engineering.connectors.deps_store import deps_event
from engineering.connectors.hosts import FetchAccess
from engineering.connectors.identity import current_ws
from engineering.connectors.test.fill_claims import FakeClaims
from engineering.connectors.test.test_cache import COMMIT, CONNECTION, GEN, FakeStore, Tokens, filler
from engineering.runtime import unit_runner
from engineering.runtime.checkout_cache import CheckoutCache
from engineering.runtime.interface import CacheMount, RuntimeRefused
from shared.engineering_parameters import scoped_prefix
from shared.engineering_scope import SCOPE_FIELD, scope_of_event, use_scope
from shared.workspace_ids import WORKSPACE_ID_TEXT

WS_A = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0AA'
WS_B = 'ws_01JD3R4NZXQ7Y2W8K4M6P9T0BB'
LOCK = 'a' * 64
PARAMETERS = '/voc/engineering/'


@dataclass
class ScopeTokens(Tokens):
    """The fetch access, recording the scope and the credential path it was asked under."""

    scoped: list[tuple[str, str]] = field(default_factory=list)

    def __call__(self, connection: str) -> FetchAccess:
        self.scoped.append((current_ws(), f'{scoped_prefix(PARAMETERS)}{connection}'))
        return super().__call__(connection)


@dataclass
class KeyClaims(FakeClaims):
    """FakeClaims that also records each claim's partition."""

    partitions: list[str] = field(default_factory=list)

    def take(self, key: Any, holder: str, now: float) -> float | None:
        self.partitions.append(key['pk']['S'])
        return super().take(key, holder, now)


def test_one_connection_id_in_two_scopes_has_two_entries_claims_and_mounts() -> None:
    keys = {}
    for scope in ('default', WS_A, WS_B):
        with use_scope(scope):
            keys[scope] = (entry_prefix(CONNECTION, COMMIT, GEN), claim_key(CONNECTION, COMMIT, GEN)['pk']['S'],
                           deps_prefix(CONNECTION, LOCK, GEN, 'npm'), CacheMount(bucket='b', connection=CONNECTION).prefix)
    assert keys[WS_A] == (f'engineering/cache/{WS_A}/{CONNECTION}/{COMMIT}/g{GEN}/', f'WS#{WS_A}#CACHE#{CONNECTION}',
                          f'engineering/cache/{WS_A}/{CONNECTION}/deps/{LOCK}/g{GEN}/',
                          f'engineering/cache/{WS_A}/{CONNECTION}/')
    assert keys['default'][0] == f'engineering/cache/default/{CONNECTION}/{COMMIT}/g{GEN}/'
    # No scope's key is under another's mount.
    for scope, (entry, _claim, deps, _mount) in keys.items():
        for other, (_entry, _c, _d, mount) in keys.items():
            assert entry.startswith(mount) == deps.startswith(mount) == (scope == other)


def test_a_workspace_runs_fill_reads_its_own_credential_and_claims_and_writes_under_its_own_scope(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    tokens, claims, store = ScopeTokens(), KeyClaims(), FakeStore()
    monkeypatch.setattr(cache, '_filler', lambda: filler(tmp_path, tokens=tokens, claims=claims, store=store))
    event = {'connection': CONNECTION, 'commit': COMMIT, 'generation': GEN, SCOPE_FIELD: WS_A}
    assert cache.lambda_handler(event, None)['status'] == 'filled'
    assert tokens.scoped == [(WS_A, f'{PARAMETERS}ws/{WS_A}/{CONNECTION}')]
    assert claims.partitions == [f'WS#{WS_A}#CACHE#{CONNECTION}']
    assert store.objects
    assert all(key.startswith(f'engineering/cache/{WS_A}/{CONNECTION}/') for key in store.objects)
    assert current_ws() == 'default'   # (left as it was after the invocation)


def test_a_fill_that_names_no_scope_is_the_deployments_and_a_malformed_one_is_refused(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    tokens = ScopeTokens()
    monkeypatch.setattr(cache, '_filler', lambda: filler(tmp_path, tokens=tokens))
    cache.lambda_handler({'connection': CONNECTION, 'commit': COMMIT, 'generation': GEN}, None)
    assert tokens.scoped == [('default', f'{PARAMETERS}{CONNECTION}')]
    for scope in ('ws_bad', 'other', 7):
        with pytest.raises(EntryRefused):
            cache.lambda_handler({'connection': CONNECTION, 'commit': COMMIT, 'generation': GEN, SCOPE_FIELD: scope},
                                 None)


def test_a_dependency_fill_is_handed_on_in_the_scope_it_was_started_in() -> None:
    assert SCOPE_FIELD not in deps_event(CONNECTION, LOCK, GEN, 'npm')
    with use_scope(WS_B):
        event = deps_event(CONNECTION, LOCK, GEN, 'npm', 1)
    assert event[SCOPE_FIELD] == WS_B
    assert scope_of_event(event) == WS_B


@dataclass
class RecordingLambda:
    payloads: list[dict[str, Any]] = field(default_factory=list)

    def invoke(self, **kwargs: Any) -> dict[str, Any]:
        self.payloads.append(json.loads(kwargs['Payload']))
        return {'Payload': io.BytesIO(json.dumps({'status': 'filled'}).encode())}


def test_the_runtime_asks_the_writer_to_fill_in_the_runs_own_scope() -> None:
    function = RecordingLambda()
    checkout = CheckoutCache(s3=None, bucket='b', lambda_client=function, function_name='voc-engineering-cache')
    checkout.fill(CONNECTION, COMMIT, GEN)
    with use_scope(WS_A):
        checkout.fill(CONNECTION, COMMIT, GEN)
    assert [payload.get(SCOPE_FIELD) for payload in function.payloads] == [None, WS_A]
    with use_scope(WS_A):
        assert ready_key(CONNECTION, COMMIT, GEN).startswith(connection_prefix(CONNECTION))


def test_the_runner_mounts_only_a_scoped_connection_prefix() -> None:
    assert f'(?:default|{WORKSPACE_ID_TEXT})' == unit_runner.SCOPE_TEXT
    for prefix in (f'engineering/cache/default/{CONNECTION}/', f'engineering/cache/{WS_A}/{CONNECTION}/'):
        assert unit_runner._PREFIX_RE.match(prefix)
    for prefix in (f'engineering/cache/{CONNECTION}/', f'engineering/cache/{WS_A}/', 'engineering/cache/ws_x/c/'):
        assert not unit_runner._PREFIX_RE.match(prefix)
    with pytest.raises(RuntimeRefused):
        CacheMount(bucket='b', connection=CONNECTION, scope='ws_x')
    assert re.fullmatch(WORKSPACE_ID_TEXT, WS_A)

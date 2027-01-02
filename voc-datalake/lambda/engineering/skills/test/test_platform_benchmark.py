"""The platform's benchmark step records a coach's version's benchmark (8.00.00, G249; skills/store.py ``PlatformStep``):
once, as the platform, held to the version's expected case; never a person's version, and acceptance still an
administrator's."""
from __future__ import annotations

import json
from dataclasses import replace

import pytest

from engineering.skills.model import SkillError
from engineering.skills.store import BENCHMARK_STEP, PlatformStep, SkillConflict, SkillForbidden, SkillStore
from engineering.skills.test.fixtures import stricter
from engineering.skills.test.test_store import (
    ADMIN,
    CONN,
    GAINED,
    WHY,
    WS,
    coach_version,
    row,
    shared_v1,
    store,
)

__all__ = ['store']   # (the fixture, taken from the store's tests)


def test_the_platform_records_a_coachs_version_once_as_itself(store: SkillStore) -> None:
    coach_version(store)
    recorded = store.record_benchmark(WS, CONN, 'fixer', 1, GAINED, PlatformStep(), 'Measured in a session of its own.')
    assert recorded.benchmark_run is not None
    assert (recorded.benchmark_run.by, recorded.benchmark_run.by_kind) == (BENCHMARK_STEP, 'platform')
    assert recorded.benchmark_passed
    assert recorded.status == 'proposed'   # (an administrator still accepts it)
    log = row(store, CONN, 'LOG#000001#benchmarked')
    assert (log['by']['S'], log['comment']['S']) == (BENCHMARK_STEP, 'Measured in a session of its own.')
    stored = json.loads(row(store, CONN, 'VER#000001')['benchmark_run']['S'])
    assert stored['by_kind'] == 'platform'
    with pytest.raises(SkillConflict, match='recorded already'):
        store.record_benchmark(WS, CONN, 'fixer', 1, GAINED, PlatformStep())


def test_the_platform_never_records_a_persons_version(store: SkillStore) -> None:
    v1 = shared_v1(store)
    store.propose_version(WS, CONN, 'fixer', stricter(), proposer=ADMIN, reason=WHY, base=v1.ref)
    with pytest.raises(SkillForbidden, match="measures a coach's version only") as refused:
        store.record_benchmark(WS, CONN, 'fixer', 1, GAINED, PlatformStep())
    assert refused.value.kind == 'forbidden'
    assert store.version(WS, CONN, 'fixer', 1).benchmark_run is None


def test_the_platforms_record_names_the_coachs_expected_case(store: SkillStore) -> None:
    coach_version(store)
    with pytest.raises(SkillError):
        store.record_benchmark(WS, CONN, 'fixer', 1, replace(GAINED, failure_case='pagination-review'),
                               PlatformStep())
    assert store.version(WS, CONN, 'fixer', 1).benchmark_run is None

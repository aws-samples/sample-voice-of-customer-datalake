"""The benchmark step's preparation on its stores (8.00.00, G249 and G251; runtime/benchmark_wiring.py, on moto): a
coach's proposed version, its base and the connection's live cases written once as the session's request; anything
else not measured."""
from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from engineering.benchmark.connection_cases import CaseStore
from engineering.benchmark.exchange import read_request
from engineering.benchmark.test.test_benchmark_exchange import own_case
from engineering.runtime.benchmark_run import State
from engineering.runtime.benchmark_wiring import prepare_with, request_key, result_key
from engineering.skills.store import SkillStore
from engineering.skills.test.fixtures import stricter
from engineering.skills.test.test_store import ADMIN, CASE, CONN, WHY, WS, coach_version, shared_v1, store

__all__ = ['store']   # (the fixture, taken from the store's tests)

RUN = '01JD3R4NZXQ7Y2W8K4M6P9T0AB'
SHA = 'c3' * 20


@dataclass
class _Workspace:
    objects: dict[str, str] = field(default_factory=dict)

    def put_once(self, key: str, body: str, content_type: str) -> bool:
        assert content_type == 'application/json'
        if key in self.objects:
            return False
        self.objects[key] = body
        return True


def _state(version: int = 1) -> State:
    return State(run_id=RUN, failure='t-1#1#no_go', connection=CONN, role='fixer', version=version, started_at=0)


def test_a_coachs_version_is_prepared_with_its_base_and_the_connections_live_cases(store: SkillStore) -> None:
    proposed = coach_version(store)
    cases = CaseStore(store.client, store.table, now=lambda: '2026-12-01T09:00:00+00:00')
    cases.save(WS, CONN, 'own-add-bug', expected_version=0, case=own_case(), by='admin-sub-1')
    cases.save(WS, CONN, 'own-gone', expected_version=0, case=own_case('own-gone'), by='admin-sub-1')
    cases.save(WS, CONN, 'own-gone', expected_version=1, case=None, by='admin-sub-1', reason='No longer true.')
    workspace = _Workspace()
    prepared = prepare_with(store, cases, workspace, lambda _run: SHA)(_state())
    assert (prepared.not_measured, prepared.commit, prepared.failure_case) == ('', SHA, CASE)
    assert prepared.request_key == request_key(_state()) == f'ws/default/runs/{RUN}/_bench/fixer-v000001.json'
    assert prepared.result_key == result_key(_state(), SHA)
    request = read_request(workspace.objects[prepared.request_key].encode())
    assert (request.role, request.failure_case, request.result_key) == ('fixer', CASE, prepared.result_key)
    assert request.candidate == proposed.skill.to_record()
    assert request.baseline == store.version(WS, '', 'fixer', 1).skill.to_record()
    assert [case.id for case in request.connection_cases] == ['own-add-bug']   # (the retired one is not run)
    again = prepare_with(store, cases, workspace, lambda _run: SHA)(_state())
    assert again.not_measured == 'a benchmark of this version started already'   # (never a second session)


def test_a_persons_version_is_not_measured_by_the_platform(store: SkillStore) -> None:
    v1 = shared_v1(store)
    store.propose_version(WS, CONN, 'fixer', stricter(), proposer=ADMIN, reason=WHY, base=v1.ref)
    workspace = _Workspace()
    prepared = prepare_with(store, CaseStore(store.client, store.table), workspace, lambda _run: SHA)(_state())
    assert prepared.not_measured == "the platform measures a coach's version only"
    assert workspace.objects == {}


@pytest.mark.parametrize(('version', 'commit', 'why'), [
    (9, SHA, 'no such skill version'), (1, '', 'the run names no commit'),
], ids=['no-such-version', 'no-commit'])
def test_a_version_that_cannot_be_prepared_is_not_measured(store: SkillStore, version: int, commit: str,
                                                           why: str) -> None:
    coach_version(store)
    prepared = prepare_with(store, CaseStore(store.client, store.table), _Workspace(), lambda _run: commit)(
        _state(version))
    assert why in prepared.not_measured

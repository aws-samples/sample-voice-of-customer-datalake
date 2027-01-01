"""The platform's benchmark record through voc-engineering-proposals (8.00.00, stream A4; proposals/wire.py op
``benchmark``). voc-engineering-runtime's role only reads a skill's rows, and the audit-row guard denies it the
skills' history partition, so before this the record could not land: it is the writer's now, always as the platform's
benchmark step, with the store's own checks; the runtime's benchmark wiring sends it there by name."""
from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from engineering.board.test.table import TABLE, engineering_table
from engineering.proposals import stores, wire
from engineering.proposals.stores import ProposalWriter, ProposingSkillStore, local_sender
from engineering.proposals.test.fixtures import ADMIN, AT, CASE, COACH, CONN, MADE, NO_GO, WS, Recording, seed_run
from engineering.proposals.test.fixtures import shared_v1 as proposals_shared_v1
from engineering.proposals.writer import answer
from engineering.runtime.benchmark_run import State
from engineering.runtime.benchmark_wiring import ports_from_env
from engineering.skills.model import Reason
from engineering.skills.store import BENCHMARK_STEP, PlatformStep, SkillForbidden, SkillStore
from engineering.skills.test.fixtures import RUN, stricter
from engineering.skills.test.test_store import GAINED

VER_PK = f'WS#{WS}#SKILL#{CONN}#fixer'
HISTORY_PK = f'WS#{WS}#AUDIT#engineering#skill#{CONN}#fixer'
COMMENT = 'Measured in a session of its own.'


@dataclass
class _Learning:
    budget: Any = None


@pytest.fixture
def client() -> Iterator[Recording]:
    with engineering_table() as dynamo:
        seed_run(dynamo, TABLE)
        yield Recording(dynamo)


def _coach_version(client: Recording) -> None:
    """The coach's version 1 of the connection, proposed through the writer on the shared v1 (as the runtime does)."""
    v1 = proposals_shared_v1(client.client, TABLE)
    proposed = answer(wire.skill_request(WS, CONN, 'fixer', stricter(), proposer=COACH, reason=NO_GO, base=v1.ref,
                                         benchmark=None, expected_case=CASE, made_with=MADE), client, TABLE)
    assert proposed == {'ok': True, 'version': 1}
    client.writes.clear()


def _item(client: Recording, pk: str, sk: str) -> Mapping[str, Any] | None:
    found: Mapping[str, Any] | None = client.client.get_item(
        TableName=TABLE, Key={'pk': {'S': pk}, 'sk': {'S': sk}}).get('Item')
    return found


def _granted() -> set[str]:
    """lib/stacks/engineering-proposals.ts SKILL_BENCHMARK_ATTRIBUTES: quoted names alone, so nothing widens it unseen."""
    stack = (Path(__file__).parents[4] / 'lib/stacks/engineering-proposals.ts').read_text(encoding='utf-8')
    found = re.search(r"\bSKILL_BENCHMARK_ATTRIBUTES = \[([^\]]*)\]", stack)
    assert found is not None
    assert re.fullmatch(r"(?:\s*'[^']+'\s*,?)*\s*", found.group(1)), found.group(1)
    return set(re.findall(r"'([^']+)'", found.group(1)))


#: An expression's words that are no attribute name.
_KEYWORDS = frozenset({'SET', 'AND', 'OR', 'NOT', 'attribute_not_exists', 'attribute_exists'})


def _named(update: Mapping[str, Any]) -> set[str]:
    """The attributes an UpdateItem names: its keys, its ``#name``s and every bare word of its expressions that is no
    keyword or value placeholder."""
    expressions = f"{update['UpdateExpression']} {update.get('ConditionExpression', '')}"
    bare = {word for word in re.findall(r'(?<![#:\w])[A-Za-z_]\w*', expressions) if word not in _KEYWORDS}
    return {*update['Key'], *update.get('ExpressionAttributeNames', {}).values(), *bare}


def test_the_writer_records_a_coachs_benchmark_as_the_platform_in_the_skills_history(client: Recording) -> None:
    _coach_version(client)
    found = answer(wire.benchmark_request(WS, CONN, 'fixer', 1, GAINED, COMMENT), client, TABLE, now=lambda: AT)
    assert found == {'ok': True, 'version': 1}
    version = SkillStore(client.client, TABLE).version(WS, CONN, 'fixer', 1)
    assert version.benchmark_run is not None
    assert (version.benchmark_run.by, version.benchmark_run.by_kind, version.benchmark_passed) == (
        BENCHMARK_STEP, 'platform', True)
    assert version.status == 'proposed'   # (an administrator still accepts it)
    log = _item(client, HISTORY_PK, 'LOG#000001#benchmarked')
    assert log is not None
    assert (log['by']['S'], log['comment']['S']) == (BENCHMARK_STEP, COMMENT)
    # One transaction: the version row's update and the history row, put only if new, in its audit partition.
    items = client.items()
    assert [(kind, body.get('Key', body.get('Item', {})).get('pk')) for kind, body in items] == [
        ('Update', {'S': VER_PK}), ('Put', {'S': HISTORY_PK})]
    assert items[1][1]['ConditionExpression'] == 'attribute_not_exists(pk)'


def test_the_records_update_names_the_writers_grant_alone(client: Recording) -> None:
    """The version row's update names exactly what the writer's IAM statement allows (``ProposalSkillBenchmark``):
    never ``current_version`` or any attribute an administrator's decision writes."""
    _coach_version(client)
    assert answer(wire.benchmark_request(WS, CONN, 'fixer', 1, GAINED, ''), client, TABLE)['ok'] is True
    [(kind, update)] = [(kind, body) for kind, body in client.items() if kind == 'Update']
    assert (kind, _named(update)) == ('Update', _granted())
    assert 'current_version' not in _granted()


def test_the_writer_records_once_and_never_a_persons_version(client: Recording) -> None:
    _coach_version(client)
    request = wire.benchmark_request(WS, CONN, 'fixer', 1, GAINED, '')
    assert answer(request, client, TABLE)['ok'] is True
    again = answer(request, client, TABLE)
    assert again['error']['type'] == 'SkillConflict'
    store = SkillStore(client.client, TABLE, now=lambda: AT)
    person = store.propose_version(WS, CONN, 'fixer', stricter(), proposer=ADMIN, reason=Reason(comment='Mine.'),
                                   base=store.version(WS, CONN, 'fixer', 1).base)
    client.writes.clear()
    refused = answer(wire.benchmark_request(WS, CONN, 'fixer', person.version.version, GAINED, ''), client, TABLE)
    assert refused['error']['type'] == 'SkillForbidden'
    assert client.writes == []


@pytest.mark.parametrize(('change', 'refusal'), [
    ({'run': {'before': 0.5}}, 'SkillError'),
    ({'run': replace(GAINED, failure_case='pagination-review').to_json()}, 'SkillError'),
    ({'version': 0}, 'ProposalRefused'),
    ({'role': ''}, 'ProposalRefused'),
])
def test_a_benchmark_request_off_its_shape_or_case_is_refused(client: Recording, change: dict[str, Any],
                                                              refusal: str) -> None:
    _coach_version(client)
    found = answer({**wire.benchmark_request(WS, CONN, 'fixer', 1, GAINED, ''), **change}, client, TABLE)
    assert found['error']['type'] == refusal
    assert client.writes == []


def test_the_runtimes_store_sends_the_platforms_record_and_refuses_a_persons(client: Recording) -> None:
    _coach_version(client)
    sent: list[Mapping[str, Any]] = []
    local = local_sender(client, TABLE)

    def send(request: Mapping[str, Any]) -> Mapping[str, Any]:
        sent.append(request)
        return local(request)

    skills = ProposingSkillStore(client.client, TABLE, writer=ProposalWriter(send))
    with pytest.raises(SkillForbidden, match="a person's is the Agents API's"):
        skills.record_benchmark(WS, CONN, 'fixer', 1, GAINED, ADMIN)
    assert sent == []
    recorded = skills.record_benchmark(WS, CONN, 'fixer', 1, GAINED, PlatformStep(), COMMENT)
    assert [request['op'] for request in sent] == [wire.BENCHMARK]
    assert recorded.benchmark_run is not None
    assert recorded.benchmark_run.by_kind == 'platform'


def test_the_benchmark_wirings_record_is_sent_to_the_writer_by_name(client: Recording,
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    """voc-engineering-runtime's ``record`` port asks voc-engineering-proposals (its ``ENGINEERING_PROPOSALS_FUNCTION``),
    which lands the record: the runtime's own client writes nothing."""
    from shared import aws
    _coach_version(client)
    invoked: list[str] = []

    def invoke_json(_lambda: Any, name: str, request: Mapping[str, Any]) -> Mapping[str, Any]:
        invoked.append(name)
        return answer(request, client, TABLE, now=lambda: AT)

    runtime_client = Recording(client.client)
    monkeypatch.setenv('ENGINEERING_TABLE', TABLE)
    monkeypatch.setenv('ENGINEERING_WORKSPACE_BUCKET', 'eng-workspace')
    monkeypatch.setenv(stores.FUNCTION_ENV, 'voc-engineering-proposals')
    monkeypatch.setattr(aws, 'get_dynamodb_client', lambda: runtime_client)
    monkeypatch.setattr(aws, 'get_s3_client', object)
    monkeypatch.setattr(stores, '_lambda_client', object)
    monkeypatch.setattr(stores, 'invoke_json', invoke_json)
    # (the record reads none of the supervisor, the runtime or the budget)
    unused: dict[str, Any] = {'supervisor': SimpleNamespace(sessions=SimpleNamespace(pricing=None)),
                              'runtime': object(), 'learning': _Learning(), 'runs': object()}
    ports = ports_from_env(share=lambda _run: 0.5, function_name='', clock=lambda: 0.0, sleep=lambda _s: None,
                           remaining_ms=None, **unused)
    ports.record(State(run_id=RUN, failure='t-1#1#no_go', connection=CONN, role='fixer', version=1, started_at=0),
                 GAINED, COMMENT)
    assert invoked == ['voc-engineering-proposals']
    assert runtime_client.writes == []
    assert _item(client, HISTORY_PK, 'LOG#000001#benchmarked') is not None

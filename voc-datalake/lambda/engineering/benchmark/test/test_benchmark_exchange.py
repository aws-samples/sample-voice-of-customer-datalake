"""What the runtime and a benchmark session exchange (8.00.00, G249 and G251; benchmark/exchange.py): a request and a
result read back strictly, a connection's case loaded with every rule of a shipped one, the role's cases alone."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from engineering.benchmark.cases import BenchmarkError
from engineering.benchmark.exchange import (
    BenchRequest,
    ConnectionCase,
    checked_case,
    read_request,
    read_result,
    result_body,
    suite_for,
)
from engineering.benchmark.limits import CASE_ID
from engineering.benchmark.runner import CaseResult, Scorecard
from engineering.benchmark.test.fixtures import CASES, SLUG, SUITE_DIR
from engineering.bus.schema import WS
from engineering.runtime.harness.skills import SKILLS

RECORD = SKILLS['fixer'].to_record()
COMMAND = {'argv': ['python3', '-m', 'unittest'], 'cwd': '', 'timeout_seconds': 30, 'protected': ['test_add.py']}


def own_case(case_id: str = 'own-add-bug', *, kind: str = 'bug', files: dict[str, str] | None = None,
             **record: Any) -> ConnectionCase:
    """A connection's own bug case: ``add`` is wrong and its test says so."""
    found = files if files is not None else {
        'calc.py': 'def add(a, b):\n    return a - b\n',
        'test_add.py': 'import unittest\nfrom calc import add\n\n\nclass T(unittest.TestCase):\n'
                       '    def test_add(self):\n        self.assertEqual(add(2, 2), 4)\n'}
    return ConnectionCase(case_id, {'schema': 'voc-bench/1', 'id': case_id, 'kind': kind, 'title': 'add adds',
                                    'task': 'Fix add.', 'fixture': 'repo', 'check': COMMAND, **record}, found)


def test_the_case_id_is_the_skills_stores_own_shape() -> None:
    assert CASE_ID.pattern == WS.pattern


def test_a_connections_case_loads_as_a_shipped_one_does(tmp_path: Path) -> None:
    case = own_case().materialize(tmp_path)
    assert (case.id, case.kind, case.title) == ('own-add-bug', 'bug', 'add adds')
    assert (case.fixture / 'calc.py').read_text().startswith('def add')
    assert ConnectionCase.from_json(json.loads(json.dumps(own_case().to_json()))) == own_case()


@pytest.mark.parametrize(('make', 'message'), [
    (lambda: own_case(files={'../escape.py': 'x'}), 'not a plain relative path'),
    (lambda: own_case(files={'.git/config': 'x'}), r'plain relative path|\.git'),
    (lambda: own_case(files={}), '1-100 fixture files'),
    (lambda: own_case(files={'a.py': 'x' * (256 * 1024 + 1)}), 'at most 262144 bytes'),
    (lambda: own_case('Bad_Id'), 'whose id is the case'),
    (lambda: ConnectionCase('own-x', {'schema': 'voc-bench/1', 'id': 'other'}, {'a.py': ''}), 'whose id is the case'),
    # (8.00.00 review: a lone surrogate a JSON body can carry is a refusal, never an encoding error's 500)
    (lambda: own_case(files={'a.py': 'x\ud800'}), 'UTF-8 text'),
    (lambda: own_case(title='add \udfff adds'), 'UTF-8 text'),
], ids=['dot-dot', 'git', 'no-files', 'a-file-too-big', 'a-bad-id', 'another-id', 'a-surrogate-in-a-file',
        'a-surrogate-in-the-record'])
def test_a_connections_case_off_its_bounds_is_refused(make: Any, message: str) -> None:
    with pytest.raises(BenchmarkError, match=message):
        make()


def test_a_case_the_session_would_not_load_is_refused_before_it_is_stored() -> None:
    with pytest.raises(BenchmarkError, match='protected path'):
        checked_case(own_case(check={**COMMAND, 'protected': ['missing_test.py']}))
    with pytest.raises(BenchmarkError, match='twice, or under a file'):
        checked_case(own_case(files={'a': 'x', 'a/b.py': 'y'}))


def test_the_role_runs_its_kinds_shipped_cases_then_its_connections(tmp_path: Path) -> None:
    review = own_case('own-review', kind='review', check={'findings': [{'file': 'calc.py', 'lines': [1, 2],
                                                                       'rule': 'wrong-op'}], 'max_false_positives': 0})
    cases, refused = suite_for('fixer', SUITE_DIR, (own_case(), review, own_case(SLUG), own_case(
        'own-broken', check={**COMMAND, 'argv': ['bash']})), tmp_path)
    shipped_bugs = sorted(case_id for case_id, case in CASES.items() if case.kind == 'bug')
    assert [case.id for case in cases] == [*shipped_bugs, 'own-add-bug']
    assert [case_id for case_id, _why in refused] == ['own-review', SLUG, 'own-broken']
    assert dict(refused)['own-review'] == 'a review case, which the fixer does not run'
    assert dict(refused)[SLUG] == 'a case of this id runs already'


def test_a_request_goes_through_its_object_unchanged_and_nothing_else_reads_as_one() -> None:
    request = BenchRequest(role='fixer', failure_case=SLUG, baseline={**RECORD, 'version': 1},
                           candidate={**RECORD, 'version': 2}, connection_cases=(own_case(),), result_key='ws/k')
    assert read_request(request.to_body()) == request
    for body in (b'[]', b'not json', request.to_body().replace(b'voc-bench-request/1', b'voc-bench-request/2')):
        with pytest.raises(BenchmarkError):
            read_request(body)
    with pytest.raises(BenchmarkError, match="both skills are the fixer's records"):
        BenchRequest(role='fixer', failure_case=SLUG, baseline={**RECORD, 'name': 'builder'}, candidate=RECORD,
                     connection_cases=(), result_key='ws/k')
    with pytest.raises(BenchmarkError, match='measures one of'):
        BenchRequest(role='committer', failure_case=SLUG, baseline=RECORD, candidate=RECORD, connection_cases=(),
                     result_key='ws/k')


def _card(name: str) -> Scorecard:
    return Scorecard(name, (CaseResult(SLUG, True, 'the check passed', 10, 2, 0.01, 3.5, 'done'),))


def test_a_result_goes_through_its_object_unchanged_and_one_off_its_shape_is_refused() -> None:
    body = result_body(_card('fixer@1'), _card('fixer@2'), [('own-x', 'the fixture is too large')])
    read = read_result(body)
    assert (read.baseline, read.candidate, read.refused) == (_card('fixer@1'), _card('fixer@2'),
                                                             (('own-x', 'the fixture is too large'),))
    data = json.loads(body)
    for broken in ({**data, 'schema': 'other'}, {**data, 'refused': [['only-one']]},
                   {**data, 'baseline': {'candidate': 'x', 'results': []}},
                   {**data, 'candidate': {'candidate': 'x', 'results': [{**data['candidate']['results'][0],
                                                                         'input_tokens': -1}]}}):
        with pytest.raises(BenchmarkError):
            read_result(json.dumps(broken).encode())

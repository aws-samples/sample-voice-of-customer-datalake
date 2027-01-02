"""What the runtime and a benchmark session exchange (8.00.00, G249 and G251): the request it is started with, the
scorecards it answers with, and a connection's own cases as they travel.

The runtime (runtime/benchmark_run.py) writes a ``voc-bench-request/1`` object under the run's own ``_bench/`` keys,
which the session's role reads and no agent writes: the role whose version is measured, the version it was written on
(``baseline``) and the proposed one (``candidate``), both as ``voc-skill/1`` records, the case the coach said it would
gain on, the connection's own cases (``ConnectionCase``: a ``voc-bench/1`` record and its fixture's files as text, at
most ``MAX_CONNECTION_CASES``) and where to write the answer (a key under the session's own agent keys). The session
(runtime/harness/benchmark_cmd.py) runs both skills on the role's cases (``suite_for``: the shipped ones of the kinds
the role runs, ``cases.ROLE_OF``, then the connection's) and writes a ``voc-bench-result/1``: the two scorecards and the
connection cases it refused. Everything read here is data from the other side: read strictly, bounded, refused with a
plain ``BenchmarkError``.

A connection's case reaches a check only through ``materialize``: its files written under a fresh directory by plain
relative paths (no ``..``, no absolute path, no ``.git``), then ``cases.load_case``, every rule of a shipped case
applying to it. The Agents API checks a case the same way before it stores it
(engineering/benchmark/connection_cases.py).

The standard library and the benchmark's own modules only, so the agents' images ship it.
"""
from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from engineering.benchmark.cases import (
    CASE_FILE,
    CASE_SCHEMA,
    MAX_CASE_BYTES,
    MAX_FILE_BYTES,
    ROLE_OF,
    BenchmarkError,
    Case,
    load_case,
    load_suite,
    plain_path,
)
from engineering.benchmark.limits import CASE_ID, MAX_BENCHMARK_CASES
from engineering.benchmark.process import MAX_WHY, TRAVERSE_MODE
from engineering.benchmark.runner import CaseResult, Scorecard

REQUEST_SCHEMA: Final = 'voc-bench-request/1'
RESULT_SCHEMA: Final = 'voc-bench-result/1'
#: A connection's own cases one benchmark runs at most, and the bounds of one as it travels and is stored (a
#: DynamoDB item holds it, far under 400 KB).
MAX_CONNECTION_CASES: Final = 10
MAX_CASE_FILES: Final = 100
MAX_STORED_CASE_BYTES: Final = 256 * 1024
#: A skill record (skills/model.py ``MAX_RECORD_BYTES``), a request with two and every connection case, and a result.
MAX_RECORD_BYTES: Final = 64 * 1024
MAX_REQUEST_BYTES: Final = 2 * MAX_RECORD_BYTES + MAX_CONNECTION_CASES * MAX_STORED_CASE_BYTES + 64 * 1024
MAX_RESULT_BYTES: Final = 1024 * 1024
MAX_KEY: Final = 1024
MAX_TOKENS: Final = 10**9
#: A result's seconds and dollars at most (a session lives 8 hours; a case costs a few dollars), a case id's length.
MAX_RESULT_SECONDS: Final = 10.0**6
MAX_RESULT_USD: Final = 10.0**4
MAX_CASE_ID: Final = 63
REQUEST_FIELDS: Final = frozenset({'schema', 'role', 'failure_case', 'baseline', 'candidate', 'connection_cases',
                                   'result_key'})
RESULT_FIELDS: Final = frozenset({'schema', 'baseline', 'candidate', 'refused'})
RESULT_ROW_FIELDS: Final = frozenset({'case_id', 'passed', 'why', 'input_tokens', 'output_tokens', 'cost_usd',
                                      'seconds', 'ending'})


def _object(value: object, fields: frozenset[str], what: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or frozenset(value) != fields:
        raise BenchmarkError(f'{what} has exactly its fields: {", ".join(sorted(fields))}')
    return value


def _text(value: object, limit: int, what: str) -> str:
    if not isinstance(value, str) or not value or len(value) > limit or '\x00' in value:
        raise BenchmarkError(f'{what} is text of 1-{limit} characters')
    return value


def _utf8_size(text: str) -> int:
    """``text``'s UTF-8 size; ``BenchmarkError`` for text that is not UTF-8 (a lone surrogate a JSON body can carry,
    8.00.00 review: a 400 saying so, never an encoding error)."""
    try:
        return len(text.encode('utf-8'))
    except UnicodeEncodeError:
        raise BenchmarkError("a connection's case is UTF-8 text (it holds a lone surrogate)") from None


def _json_bytes(value: object) -> int:
    return _utf8_size(json.dumps(value, ensure_ascii=False, separators=(',', ':')))


@dataclass(frozen=True)
class ConnectionCase:
    """A connection's own case: its ``voc-bench/1`` record (``fixture`` names the folder its files go in) and its
    fixture's files, repository path -> text."""

    id: str
    record: Mapping[str, Any]
    files: Mapping[str, str]

    def __post_init__(self) -> None:
        if not CASE_ID.match(self.id) or self.record.get('id') != self.id or self.record.get('schema') != CASE_SCHEMA:
            raise BenchmarkError(f"a connection's case is a {CASE_SCHEMA} record whose id is the case's")
        if not 0 < len(self.files) <= MAX_CASE_FILES:
            raise BenchmarkError(f"a connection's case holds 1-{MAX_CASE_FILES} fixture files")
        for path, text in self.files.items():
            plain_path(path, "a fixture file's path")
            if _utf8_size(text) > MAX_FILE_BYTES:
                raise BenchmarkError(f'a fixture file is text of at most {MAX_FILE_BYTES} bytes')
        if _json_bytes(self.record) > MAX_CASE_BYTES or _json_bytes(self.to_json()) > MAX_STORED_CASE_BYTES:
            raise BenchmarkError(f"a connection's case is at most {MAX_STORED_CASE_BYTES} bytes")

    def to_json(self) -> dict[str, Any]:
        return {'id': self.id, 'record': dict(self.record), 'files': dict(self.files)}

    @classmethod
    def from_json(cls, data: object) -> ConnectionCase:
        found = _object(data, frozenset({'id', 'record', 'files'}), "a connection's case")
        record, files = found['record'], found['files']
        if not isinstance(found['id'], str) or not isinstance(record, Mapping) or not isinstance(files, Mapping):
            raise BenchmarkError("a connection's case is {id, record, files}")
        if not all(isinstance(path, str) for path in files):
            raise BenchmarkError("a fixture file's path is text")
        if not all(isinstance(text, str) for text in files.values()):
            raise BenchmarkError(f'a fixture file is text of at most {MAX_FILE_BYTES} bytes')
        return cls(id=found['id'], record=dict(record), files=dict(files))

    def materialize(self, root: Path) -> Case:
        """The case written under ``root/<id>/`` (``case.json`` and its fixture's files) and loaded as a shipped one
        is (``cases.load_case``: every bound, path and link rule)."""
        directory = root / self.id
        fixture = plain_path(self.record.get('fixture'), 'the fixture')
        directory.mkdir(parents=True)
        (directory / CASE_FILE).write_text(json.dumps(self.record, ensure_ascii=False), encoding='utf-8')
        for path, text in sorted(self.files.items()):
            target = directory / fixture / plain_path(path, "a fixture file's path")
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                with open(target, 'x', encoding='utf-8') as out:
                    out.write(text)
            except (FileExistsError, NotADirectoryError) as exc:
                raise BenchmarkError(f'the fixture names {path!r} twice, or under a file') from exc
        return load_case(directory)


def checked_case(case: ConnectionCase) -> Case:
    """``case`` materialized in a throwaway directory and loaded (refused with its ``BenchmarkError``): what the
    Agents API checks before it stores one."""
    with tempfile.TemporaryDirectory(prefix='voc-bench-case-') as scratch:
        return case.materialize(Path(scratch))


@dataclass(frozen=True)
class BenchRequest:
    role: str
    failure_case: str
    baseline: Mapping[str, Any]
    candidate: Mapping[str, Any]
    connection_cases: tuple[ConnectionCase, ...]
    result_key: str

    def __post_init__(self) -> None:
        if self.role not in ROLE_OF.values():
            raise BenchmarkError(f'a benchmark measures one of {", ".join(sorted(ROLE_OF.values()))}')
        if not CASE_ID.match(self.failure_case):
            raise BenchmarkError("the failure's case is a case id")
        if len(self.connection_cases) > MAX_CONNECTION_CASES:
            raise BenchmarkError(f"a benchmark runs at most {MAX_CONNECTION_CASES} of the connection's cases")
        for record in (self.baseline, self.candidate):
            if _json_bytes(record) > MAX_RECORD_BYTES or record.get('name') != self.role:
                raise BenchmarkError(f"both skills are the {self.role}'s records, each at most "
                                     f'{MAX_RECORD_BYTES} bytes')
        _text(self.result_key, MAX_KEY, "the result's key")

    def to_body(self) -> bytes:
        return json.dumps({
            'schema': REQUEST_SCHEMA, 'role': self.role, 'failure_case': self.failure_case,
            'baseline': dict(self.baseline), 'candidate': dict(self.candidate),
            'connection_cases': [case.to_json() for case in self.connection_cases], 'result_key': self.result_key,
        }, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def read_request(body: bytes) -> BenchRequest:
    if len(body) > MAX_REQUEST_BYTES:
        raise BenchmarkError(f'a benchmark request is at most {MAX_REQUEST_BYTES} bytes')
    try:
        data = _object(json.loads(body.decode('utf-8')), REQUEST_FIELDS, 'a benchmark request')
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BenchmarkError('a benchmark request is JSON') from exc
    cases, baseline, candidate = data['connection_cases'], data['baseline'], data['candidate']
    if data['schema'] != REQUEST_SCHEMA or not isinstance(cases, list):
        raise BenchmarkError(f'not a {REQUEST_SCHEMA} request')
    if not isinstance(baseline, Mapping) or not isinstance(candidate, Mapping):
        raise BenchmarkError('both skills are records')
    return BenchRequest(role=_text(data['role'], 40, 'the role'),
                        failure_case=_text(data['failure_case'], MAX_CASE_ID, 'the case'),
                        baseline=dict(baseline), candidate=dict(candidate),
                        connection_cases=tuple(ConnectionCase.from_json(case) for case in cases),
                        result_key=_text(data['result_key'], MAX_KEY, "the result's key"))


def suite_for(role: str, shipped: Path, connection_cases: Sequence[ConnectionCase],
              scratch: Path) -> tuple[tuple[Case, ...], tuple[tuple[str, str], ...]]:
    """The cases ``role`` is measured on: the shipped suite's of its kinds (``ROLE_OF``), then the connection's of
    them, each materialized under ``scratch``; and the connection's cases refused, with why (one whose id a shipped
    case has, one of another role's kind, one that does not load)."""
    kinds = {kind for kind, runs in ROLE_OF.items() if runs == role}
    found = [case for case in load_suite(shipped) if case.kind in kinds]
    refused: list[tuple[str, str]] = []
    for own in connection_cases:
        if any(case.id == own.id for case in found):
            refused.append((own.id, 'a case of this id runs already'))
            continue
        try:
            case = own.materialize(scratch)
        except (BenchmarkError, OSError) as exc:
            refused.append((own.id, str(exc)[:MAX_WHY]))
            continue
        if case.kind not in kinds:
            refused.append((own.id, f'a {case.kind} case, which the {role} does not run'))
            continue
        found.append(case)
    if not 0 < len(found) <= MAX_BENCHMARK_CASES:
        raise BenchmarkError(f'the {role} is measured on 1-{MAX_BENCHMARK_CASES} cases')
    return tuple(found), tuple(refused)


def _row(result: CaseResult) -> dict[str, Any]:
    return {'case_id': result.case_id, 'passed': result.passed, 'why': result.why[:MAX_WHY],
            'input_tokens': result.input_tokens, 'output_tokens': result.output_tokens, 'cost_usd': result.cost_usd,
            'seconds': result.seconds, 'ending': result.ending}


def _card(scorecard: Scorecard) -> dict[str, Any]:
    return {'candidate': scorecard.candidate, 'results': [_row(result) for result in scorecard.results]}


def result_body(baseline: Scorecard, candidate: Scorecard, refused: Sequence[tuple[str, str]]) -> bytes:
    """The session's answer: both scorecards and the connection cases it refused."""
    return json.dumps({'schema': RESULT_SCHEMA, 'baseline': _card(baseline), 'candidate': _card(candidate),
                       'refused': [[case_id, why[:MAX_WHY]] for case_id, why in refused]},
                      ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def _amount(value: object, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float) or not 0 <= value <= high:
        raise BenchmarkError(f'an amount is a number from 0 to {high}')
    return float(value)


def _count(value: object) -> int:
    if type(value) is not int or not 0 <= value <= MAX_TOKENS:
        raise BenchmarkError(f'tokens are whole numbers from 0 to {MAX_TOKENS}')
    return value


def _result(raw: object) -> CaseResult:
    row = _object(raw, RESULT_ROW_FIELDS, "a case's result")
    if not isinstance(row['passed'], bool) or not isinstance(row['why'], str) or row['ending'] not in ('', 'done',
                                                                                                        'paused'):
        raise BenchmarkError("a case's result says passed or not, why and how its session ended")
    return CaseResult(case_id=_text(row['case_id'], MAX_CASE_ID, "a result's case"), passed=row['passed'],
                      why=row['why'][:MAX_WHY], input_tokens=_count(row['input_tokens']),
                      output_tokens=_count(row['output_tokens']), cost_usd=_amount(row['cost_usd'], MAX_RESULT_USD),
                      seconds=_amount(row['seconds'], MAX_RESULT_SECONDS), ending=row['ending'])


def _scorecard(raw: object) -> Scorecard:
    card = _object(raw, frozenset({'candidate', 'results'}), 'a scorecard')
    results = card['results']
    if not isinstance(results, list):
        raise BenchmarkError("a scorecard's results are a list")
    return Scorecard(_text(card['candidate'], 200, "a scorecard's candidate"), tuple(_result(row) for row in results))


@dataclass(frozen=True)
class BenchResult:
    baseline: Scorecard
    candidate: Scorecard
    refused: tuple[tuple[str, str], ...]


def read_result(body: bytes) -> BenchResult:
    """A session's answer read strictly (``BenchmarkError`` for anything off its shape)."""
    if len(body) > MAX_RESULT_BYTES:
        raise BenchmarkError(f'a benchmark result is at most {MAX_RESULT_BYTES} bytes')
    try:
        data = _object(json.loads(body.decode('utf-8')), RESULT_FIELDS, 'a benchmark result')
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BenchmarkError('a benchmark result is JSON') from exc
    refused = data['refused']
    if data['schema'] != RESULT_SCHEMA or not isinstance(refused, list) or len(refused) > MAX_CONNECTION_CASES:
        raise BenchmarkError(f'not a {RESULT_SCHEMA} result')
    pairs = tuple((_text(pair[0], MAX_CASE_ID, 'a refused case'), _text(pair[1], MAX_WHY, 'why'))
                  for pair in refused if isinstance(pair, list) and len(pair) == 2)
    if len(pairs) != len(refused):
        raise BenchmarkError('a refused case is [id, why]')
    return BenchResult(_scorecard(data['baseline']), _scorecard(data['candidate']), pairs)


def scratch_directory(base: str) -> Path:
    """A fresh directory under ``base`` for one benchmark's copies (the session's ``/work``): ``base`` one the checks'
    user (the group's) may only pass through, never write in."""
    os.makedirs(base, exist_ok=True)
    os.chmod(base, TRAVERSE_MODE)
    return Path(tempfile.mkdtemp(prefix='voc-bench-', dir=base))

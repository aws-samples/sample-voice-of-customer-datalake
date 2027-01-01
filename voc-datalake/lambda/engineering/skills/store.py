"""Versioned skills: every change a new version (D1), used only once an administrator accepts it (D4).

Rows in the ``voc-engineering`` table, one partition per scope: the workspace, the connection (``''`` for the shared
skill every connection's agents fall back to) and the agent role::

    WS#<ws>#SKILL#<connection>#<role> / HEAD                       versions (the counter), current_version,
                                                                   seeded_version (a template seed's number)
    WS#<ws>#SKILL#<connection>#<role> / VER#<version:06d>          a version: its record, diff, why, status, who
    WS#<ws>#SKILL#<connection>#<role> / RUN#<run>#<failure>        the coach's one proposal for a run's failure
    WS#<ws>#SKILL#<connection>#<role> / NOTE#LOG#<version:06d>#<event>
                                                                   a person's comment on that log row (create-only)
    WS#<ws>#AUDIT#engineering#skill#<connection>#<role>
                                      / LOG#<version:06d>#<event>  accepted, rejected, rolled_back, benchmarked or
                                                                   promoted_from: who and when (create-only)

The log rows' partition is an audit partition of their own since 8.00.00 (stream A3; ``_log_pk``), which the audit-row
guard covers (lib/utils/audit-row-guard.ts: the Agents API, and for a coach's version's ``benchmarked`` row the
proposals function's role, ``EngineeringProposalsRole``, may put a row there; no role may change or remove one), so a
log row names who by their id alone and a person's comment is its note row in the scope's partition (stream R3A:
``_log``), which an erasure can reach; those written before it stay in the scope's partition (no migration, D1), their
comment inline, and the readers read both.

- **Propose** (the coach after a failure, or a person): an atomic ``ADD`` on the counter gives the version, then
  its row (``attribute_not_exists``): status ``proposed``, the ``voc-skill/1`` record, its base (the version it was
  written on: the scope's current one, or the shared skill's for a connection that has none of its own), its diff
  from that base and the summary line, why (the run, the failure, a person's comment), the benchmark before and
  after when measured, and who proposed it. The coach (an agent) writes only the version of the connection its run
  is for (``Actor.connection``, from the run's record), from that run's failure, once per run and failure kind (the
  ``RUN#`` row, created in the same transaction), naming the benchmark case it expects to gain on (the row's
  ``expected_case``) and how it was made (``made_with_model``, the model that answered, an allowed one, and
  ``made_with_prompt``, the coach's prompt version: D4), and never one that changes the tool policy, the model or the harness
  (``model.PERSON_ONLY_FIELDS``). The shared skill's versions are a person's; a run and its failure belong
  to a connection's version. A version row stays under ``MAX_ITEM_BYTES``, checked before it is written.
- **Promote**: an administrator writes a new shared version from what a connection's version taught. It is refused
  when it adds an instruction line or example text of at least ``MIN_COPIED_TEXT`` characters (case and spacing
  aside) that the connection's version adds to the shared skill too; anything else the administrator carries. The
  source is kept only in the version's ``promoted_from`` log row, which only an administrator reads
  (``promotion_source``): the shared version every connection reads does not name another connection.
- **Benchmark**: the platform's benchmark step for a coach's version (8.00.00, ``PlatformStep``:
  runtime/benchmark_run.py, which measures it in an agent session of its own, each case's check run as ``code`` without
  network), or an administrator, records a proposed version's benchmark gate (never the coach, which would vouch for
  its own version; ``BenchmarkRun``: the pass rates before and after, the cases, the verdict and its reasons, the
  failure's case) on its ``VER#`` row, with who and when, once: the row's ``benchmark_run`` (and ``benchmark_gate``:
  passed with a gain on a named failure's case) is written only where there is none, in one transaction with its
  create-only ``LOG#<version>#benchmarked`` row, so a second record is refused (D1). A failed or mis-recorded benchmark
  makes that version final: it is never accepted, and the coach cannot propose again for the same run and failure kind
  (its ``RUN#`` row); a new proposal comes from a new failure (another run), or an administrator writes the fix as
  their own version, which needs no benchmark. The failure's case is the one the record names (the step's: the
  version's own), and for a version the coach proposed it must be the case the proposal said it would gain on (its
  ``expected_case``, written with the row and never changed): a benchmark naming another case, or none, is refused,
  before the write and as its condition. The step records only a coach's version, and acceptance still waits for an
  administrator. A person's version is recorded as before, whatever case it names. The row with it stays under
  ``MAX_ITEM_BYTES`` too, checked before it is written.
- **Accept / reject**: an administrator only. Accepting moves the scope's ``current_version`` to the version in one
  transaction with its status, who and when, and its log row; it is refused when the base is no longer current
  (the scope, or for a connection with no version of its own the shared skill, moved meanwhile), checked before and
  again inside the transaction. A version an agent (the coach) proposed is accepted only once its recorded
  benchmark passed with a gain on the failure's case (checked before, and as the transaction's condition); a
  person's version is accepted as before, measured or not. A rejected version stays, as every version does.
- **Roll back**: an administrator only, within the version's own scope: a new version restoring an earlier
  accepted one's record, current at once and logged as ``rolled_back``, so the history stays whole.
- **Seed** (6.29.00): an administrator starts a role's shared skill as its first version, proposed and accepted,
  only while the shared skill has no version, so a seed never writes over a history. Since 7.50.00 the record is the
  role's bundled template (``seed_from_template``: skills/templates.py, the documented seed path, template adoption;
  8.00.00, G204: the 6.29.00 seed from the harness's shipped record, never routed, is gone), and every version
  names how it was made
  (``provenance``: ``template``, ``person``, ``coach``, ``rollback`` or ``promotion``, and a template's
  ``template_version``), additive attributes a version written before reads as ``person`` and 0. The coach proposes only on a
  version the store holds, so a role's first is a person's: this seed, or one they write. Since 8.00.00 (REVIEW-3)
  a seed takes its number in its own transaction (``_seed_number``: the counter only while unchanged since read, no
  version row below it, ``seeded_version`` set), so a failed seed spends nothing, and a shared version whose number was
  taken before a seed's, still unwritten, is refused (``_after_any_seed``).
- **Read**: ``current`` is the connection's own current version, else the shared skill's, else None (the role runs
  on its shipped skill, which the harness still reads from the image, not from this store); ``versions`` pages through a scope's history. A connection's versions are
  read only as the connection is (the routes check that access; this store does not). The administrators' reads
  (7.07.00, engineering/skills/views.py): ``head`` (the scope's counter and current version), ``lines`` (the history
  newest first, each row read without its record and diff), ``detail`` (one row: the version and its line) and
  ``events`` (a page's log rows, the ``READABLE_EVENTS`` only: never a promoted version's source).

Each change returns an ``Announcement``: the bus event (``skill.proposed``, ``skill.accepted``,
``skill.rolled_back``) the caller publishes, with the summary line made from the diff.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, Literal, TypedDict, Unpack

from botocore.exceptions import ClientError

from engineering.bus.schema import WS
from engineering.connectors.identity import AGENT_ROLES
from engineering.knowledge.store import Actor
from engineering.rows import RoleStore, get_row, transact_or_refuse
from engineering.rows import create_only as _put
from engineering.rows import number_value as _number
from engineering.rows import text_value as _text
from engineering.skills.diff import Event, SkillDiff, diff, from_json, summary, to_json
from engineering.skills.model import (
    CASE_ID,
    Benchmark,
    BenchmarkRun,
    MadeWith,
    Reason,
    Skill,
    SkillContent,
    SkillError,
    normalised,
)
from engineering.skills.templates import TemplateSkill
from engineering.workspace.layout import CONNECTION
from shared.dynamo_paging import query_all
from shared.ids import is_key_collision
from shared.model_config import ALLOWED_MODEL_IDS

PROPOSED, ACCEPTED, REJECTED = 'proposed', 'accepted', 'rejected'
#: The log events beside the statuses: a rollback's new version, a promoted version's source, a recorded benchmark.
ROLLED_BACK, PROMOTED_FROM, BENCHMARKED = 'rolled_back', 'promoted_from', 'benchmarked'
SHARED: Final = ''
HEAD: Final = 'HEAD'
#: How a refusal starts when what the person saw moved before the write (a screen reads it again on this alone).
CHANGED: Final = 'it changed since you opened it'
#: The bus types a change is announced as, by what happened.
ANNOUNCED: Final[Mapping[Event, str]] = {'proposed': 'skill.proposed', 'accepted': 'skill.accepted',
                                         'rolled_back': 'skill.rolled_back'}
#: A line or example text shorter than this (normalised) is too generic to count as a connection's own text.
MIN_COPIED_TEXT: Final = 20
#: A version row's size (DynamoDB's count: names and values), well below DynamoDB's 400 KB item limit. The worst
#: case (a 64 KB record whose diff removes and adds two full 64 KB records' text in 500 lines) stays under it.
MAX_ITEM_BYTES: Final = 256 * 1024
#: Versions a page of ``versions`` holds at most.
MAX_PAGE: Final = 100
#: The highest version number a key holds (``VER#<version:06d>``, sorted as text).
MAX_VERSION: Final = 999_999
#: The numbers a template seed still seeds over when none has a version row (each checked in its transaction):
#: spent by failed proposals, or by a failed seed before 8.00.00, which took its number ahead of its transaction.
MAX_SEED_GAP: Final = 20


class SkillNotFound(SkillError):
    kind = 'not_found'


class SkillForbidden(SkillError):
    kind = 'forbidden'


class SkillConflict(SkillError):
    kind = 'conflict'


@dataclass(frozen=True)
class SkillRef:
    """A version of a scope: ``connection`` is ``''`` for the shared skill."""

    connection: str
    version: int


def _label(ref: SkillRef, scope: str) -> str:
    return f'shared v{ref.version}' if ref.connection != scope and not ref.connection else f'v{ref.version}'


def _rate(value: Any) -> float | None:
    return float(value['N']) if isinstance(value, dict) and 'N' in value else None


def _ref(connection: Any, version: Any) -> SkillRef | None:
    number = _number(version)
    return SkillRef(_text(connection), number) if number else None


#: A version row's text attributes its record and its history line both read as they are stored.
_SHARED_TEXTS: Final = ('summary', 'proposed_by', 'proposed_by_kind', 'created_at', 'accepted_by', 'accepted_at',
                        'rejected_by', 'rejected_at', 'expected_case')


def _shared_fields(item: Mapping[str, Any]) -> dict[str, Any]:
    """What a version row and its history line read alike: its number and status, who proposed, accepted or
    rejected it and when, the version a rollback restored, its base, how it was made (``person`` and 0 for a version
    written before 7.50.00)."""
    return {'version': _number(item.get('version')), 'status': _text(item.get('status')),
            **{name: _text(item.get(name)) for name in _SHARED_TEXTS},
            'restores': _number(item.get('restores')), 'base': _ref(item.get('base_connection'), item.get('base_version')),
            'provenance': _text(item.get('provenance')) or 'person',
            'template_version': _number(item.get('template_version'))}


def item_bytes(item: Mapping[str, Any]) -> int:
    """A low-level item's size as DynamoDB counts it for its strings and numbers: each name and value's bytes."""
    size = 0
    for name, value in item.items():
        size += len(name.encode('utf-8'))
        if isinstance(value, dict):
            size += sum(len(str(v).encode('utf-8')) for v in value.values())
    return size


@dataclass(frozen=True)
class RecordedBenchmark:
    """A version's benchmark gate as recorded on it: the run, when, and who recorded it (an administrator, or the
    platform's benchmark step: ``by_kind`` ``platform``)."""

    run: BenchmarkRun
    at: str
    by: str
    by_kind: str

    def stored_json(self) -> str:
        """The ``benchmark_run`` attribute's text: UTF-8 JSON, measured as ``BenchmarkRun`` bounds it."""
        return self.run.stored_json(at=self.at, by=self.by, by_kind=self.by_kind)

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> RecordedBenchmark:
        own = ('at', 'by', 'by_kind')
        if not all(isinstance(data.get(name), str) for name in own):
            raise SkillError('a recorded benchmark says when and who ran it')
        run = BenchmarkRun.from_json({name: value for name, value in data.items() if name not in own})
        return cls(run, at=data['at'], by=data['by'], by_kind=data['by_kind'])


def _made_with(model: Any, prompt: Any) -> MadeWith | None:
    found = _text(model), _text(prompt)
    return MadeWith(*found) if any(found) else None


def _recorded(value: Any) -> RecordedBenchmark | None:
    text = _text(value)
    if not text:
        return None
    data = json.loads(text)
    if not isinstance(data, dict):
        raise SkillError('a recorded benchmark is an object')
    return RecordedBenchmark.from_json(data)


@dataclass(frozen=True)
class SkillVersion:
    role: str
    connection: str
    version: int
    status: str
    skill: Skill
    base: SkillRef | None
    reason: Reason
    #: The pass rates the proposer gave with the proposal: their claim, never measured here. Once ``benchmark_run``
    #: is recorded, its rates are the ones to trust (``trusted_rates``).
    benchmark: Benchmark
    diff: SkillDiff
    summary: str
    proposed_by: str
    proposed_by_kind: str
    created_at: str
    accepted_by: str = ''
    accepted_at: str = ''
    rejected_by: str = ''
    rejected_at: str = ''
    #: The earlier version a rollback restored (0 for any other version).
    restores: int = 0
    #: Its benchmark gate, once recorded (``SkillStore.record_benchmark``): authoritative from then on.
    benchmark_run: RecordedBenchmark | None = None
    #: The benchmark case the proposal expects to gain on (the coach's; ``''``: none named), written with the row.
    expected_case: str = ''
    #: How the coach's proposal was made (the model that answered, the prompt's version), written with the row;
    #: None for a person's version.
    made_with: MadeWith | None = None
    #: How it was made (7.50.00: ``PROVENANCES``; ``person`` for a version written before) and, for a template's
    #: seed, the template version it was seeded from (0: none).
    provenance: str = 'person'
    template_version: int = 0

    @property
    def trusted_rates(self) -> Benchmark:
        """The pass rates a reader trusts: the recorded benchmark's once there is one, else the proposer's claim."""
        recorded = self.benchmark_run
        return Benchmark(recorded.run.before, recorded.run.after) if recorded else self.benchmark

    @property
    def benchmark_passed(self) -> bool:
        """Its recorded benchmark passed with a gain on a named failure's case (``BenchmarkRun.gained``, stored as
        ``benchmark_gate``, which acceptance's condition tests): what a coach's version needs."""
        recorded = self.benchmark_run
        return recorded is not None and recorded.run.gained

    @property
    def ref(self) -> SkillRef:
        return SkillRef(self.connection, self.version)

    @property
    def label(self) -> str:
        """What a run records it used: ``<role>@<version>``, ``<role>@<connection>/<version>`` for a connection's."""
        return f'{self.role}@{self.connection}/{self.version}' if self.connection else self.skill.label

    @classmethod
    def from_item(cls, item: Mapping[str, Any]) -> SkillVersion:
        try:
            skill = Skill.from_record(json.loads(_text(item.get('record'))))
            change = from_json(json.loads(_text(item.get('diff'))))
            recorded = _recorded(item.get('benchmark_run'))
        except ValueError as exc:   # json.JSONDecodeError and SkillError are ValueErrors
            raise SkillError(f'a stored version is not a readable skill: {exc}') from exc
        return cls(role=skill.name, connection=_text(item.get('connection')), skill=skill,
                   reason=Reason(_text(item.get('reason_run')), _text(item.get('reason_failure')),
                                 _text(item.get('reason_comment'))),
                   benchmark=Benchmark(_rate(item.get('benchmark_before')), _rate(item.get('benchmark_after'))),
                   diff=change, benchmark_run=recorded,
                   made_with=_made_with(item.get('made_with_model'), item.get('made_with_prompt')),
                   **_shared_fields(item))


#: What a history line reads of a version row: everything but its record and its diff (most of a row's up to
#: ``MAX_ITEM_BYTES``), so a page of lines stays small.
LINE_ATTRIBUTES: Final = (
    'version', 'status', 'summary', 'reason_run', 'reason_failure', 'reason_comment', 'proposed_by',
    'proposed_by_kind', 'created_at', 'accepted_by', 'accepted_at', 'rejected_by', 'rejected_at', 'restores',
    'base_connection', 'base_version', 'benchmark_before', 'benchmark_after', 'benchmark_run', 'expected_case',
    'provenance', 'template_version')
#: The log events a reader is answered. ``promoted_from`` is never one: it names another connection, and only
#: ``promotion_source`` reads it.
READABLE_EVENTS: Final = (ACCEPTED, REJECTED, ROLLED_BACK, BENCHMARKED)


@dataclass(frozen=True)
class VersionLine:
    """A version as its scope's history shows it, read without its record and its diff: its status, the summary
    line, why (the run, the failure, a comment), who proposed it and when, who accepted or rejected it and when, the
    version a rollback restored, its base, the proposer's claimed pass rates and the recorded (measured) benchmark."""

    version: int
    status: str
    summary: str
    reason_run: str
    reason_failure: str
    reason_comment: str
    proposed_by: str
    proposed_by_kind: str
    created_at: str
    accepted_by: str
    accepted_at: str
    rejected_by: str
    rejected_at: str
    restores: int
    base: SkillRef | None
    #: The proposer's pass rates: only their claim.
    claimed: Benchmark
    #: The benchmark an administrator recorded on it: the rates readers trust.
    measured: RecordedBenchmark | None
    expected_case: str
    #: How it was made, and a template's version (7.50.00; ``person`` and 0 for a version written before).
    provenance: str = 'person'
    template_version: int = 0

    @classmethod
    def from_item(cls, item: Mapping[str, Any]) -> VersionLine:
        try:
            measured = _recorded(item.get('benchmark_run'))
        except ValueError as exc:   # json.JSONDecodeError and SkillError are ValueErrors
            raise SkillError(f'a stored version is not readable: {exc}') from exc
        return cls(reason_run=_text(item.get('reason_run')), reason_failure=_text(item.get('reason_failure')),
                   reason_comment=_text(item.get('reason_comment')),
                   claimed=Benchmark(_rate(item.get('benchmark_before')), _rate(item.get('benchmark_after'))),
                   measured=measured, **_shared_fields(item))


@dataclass(frozen=True)
class LinePage:
    """A page of a scope's history, newest first; ``next_before`` is the ``before`` of the next page (None: the last
    page)."""

    lines: Sequence[VersionLine]
    next_before: int | None


@dataclass(frozen=True)
class LogEvent:
    """A version's log row as a reader sees it: what happened, who, when, and the comment given with it."""

    version: int
    event: str
    by: str
    at: str
    comment: str


@dataclass(frozen=True)
class ScopeHead:
    """A scope's ``HEAD`` row: its current version (0: none accepted yet) and how many version numbers it has handed
    out (a proposal refused after its number was taken leaves a gap)."""

    current_version: int
    versions: int


@dataclass(frozen=True)
class VersionPage:
    """A page of a scope's versions, oldest first; ``next_after`` is the ``after`` of the next page (None: the
    last page)."""

    versions: Sequence[SkillVersion]
    next_after: int | None


@dataclass(frozen=True)
class Announcement:
    """A change for the bus to carry: ``id`` is the same for the same change, so publishing it twice is one."""

    id: str
    type: str
    ws: str
    role: str
    connection: str
    from_version: SkillRef | None
    to_version: SkillRef
    summary: str


@dataclass(frozen=True)
class Change:
    version: SkillVersion
    #: None when nothing changed (accepting the accepted version again).
    announcement: Announcement | None


@dataclass(frozen=True)
class Proposed:
    """A new version proposed, and its ``skill.proposed`` announcement: a proposal always has one."""

    version: SkillVersion
    announcement: Announcement


class ProposalOptions(TypedDict, total=False):
    """``propose_version``'s optional keywords: the version's benchmark (None: none recorded), the benchmark case it
    should gain on, the model and prompt that made it, and the template a person adopted it from (0: none)."""

    benchmark: Benchmark | None
    expected_case: str
    made_with: MadeWith | None
    template_version: int


#: The skills' partitions and (8.00.00, stream A3) their log rows' audit partitions, after ``WS#<ws>#``.
SKILL_FAMILY: Final = 'SKILL#'
SKILL_AUDIT_FAMILY: Final = 'AUDIT#engineering#skill#'
#: (8.00.00, stream R3A) A note row's sort-key prefix, in the scope's partition: a person's comment on a log row.
NOTE_PREFIX: Final = 'NOTE#'


def _scoped(ws: str, connection: str, role: str, family: str) -> str:
    """``WS#<ws>#<family><connection>#<role>``, the scope checked first."""
    if not WS.fullmatch(ws):
        raise SkillError('not a workspace id')
    if connection and not CONNECTION.fullmatch(connection):
        raise SkillError('not a connection id')
    if role not in AGENT_ROLES:
        raise SkillError('not an agent role')
    return f'WS#{ws}#{family}{connection}#{role}'


def _pk(ws: str, connection: str, role: str) -> str:
    return _scoped(ws, connection, role, SKILL_FAMILY)


def _log_pk(ws: str, connection: str, role: str) -> str:
    """(8.00.00, stream A3) The scope's log rows' audit partition,
    ``WS#<ws>#AUDIT#engineering#skill#<connection>#<role>``."""
    return _scoped(ws, connection, role, SKILL_AUDIT_FAMILY)


def _log_key(ws: str, connection: str, role: str, sk: str) -> dict[str, Any]:
    return {'pk': {'S': _log_pk(ws, connection, role)}, 'sk': {'S': sk}}


#: (8.00.00, G249) The platform's benchmark step, as a recorded benchmark names it (``by``; ``by_kind`` ``platform``).
BENCHMARK_STEP: Final = 'platform:benchmark'


@dataclass(frozen=True)
class PlatformStep:
    """(8.00.00, G249) The platform's own benchmark step (runtime/benchmark_run.py): it measured a coach's proposed
    version in a session of its own and records the gate's verdict on it. Never a person and never an agent: no route
    builds one (an API caller is always an ``Actor``), and it records only a coach's version, whose acceptance still
    waits for an administrator."""

    id: str = BENCHMARK_STEP
    kind: Literal['platform'] = 'platform'


def _benchmarker(by: Actor | PlatformStep) -> None:
    """Who may record a benchmark: an administrator, or the platform's benchmark step."""
    if not isinstance(by, PlatformStep):
        _admin(by, 'records the benchmark of')


def _admin(actor: Actor, what: str) -> None:
    if not (actor.kind == 'person' and actor.admin):
        raise SkillForbidden(f'only an administrator {what} a skill version')


def _own_text(change: SkillDiff) -> set[str]:
    """What a diff adds, normalised, without the lines too short to be anybody's own."""
    texts = [line for op, line in change.instructions if op == '+']
    texts += [part for op, example in change.examples if op == '+' for part in (example.situation, example.action)]
    return {norm for norm in map(normalised, texts) if len(norm) >= MIN_COPIED_TEXT}


def _unmeasured(found: SkillVersion) -> str:
    """Why a coach's version is not acceptable yet, from its recorded benchmark."""
    if found.benchmark_run is None:
        return 'has no recorded benchmark'
    run = found.benchmark_run.run
    if not run.passed:
        return 'failed its benchmark'
    return 'gained nothing: its pass rate did not rise' if run.failure_case else 'names no failure case'


def _expected_case(case: str) -> str:
    if case and not CASE_ID.match(case):
        raise SkillError('an expected case is a benchmark case id: lower case letters, digits and hyphens')
    return case


def _coach_made(expected_case: str, made_with: MadeWith | None) -> None:
    """The coach's proposal names the case it expects to gain on, and how it was made (D4): with an allowed model."""
    if not expected_case:
        raise SkillError("the coach's version names the benchmark case it expects to gain on")
    if made_with is None:
        raise SkillError("the coach's version records the model that answered and the prompt it was asked with")
    if made_with.model not in ALLOWED_MODEL_IDS:
        raise SkillError("the coach's version was made with one of the deployment's allowed models")


def _made_attributes(expected_case: str, made_with: MadeWith | None) -> dict[str, Any]:
    """A proposal's own attributes on its version row, written with the row and never updated (``''``: none)."""
    return {'expected_case': {'S': expected_case},
            'made_with_model': {'S': made_with.model if made_with else ''},
            'made_with_prompt': {'S': made_with.prompt if made_with else ''}}


#: How a version was made (7.50.00): its ``provenance`` attribute.
PROVENANCES: Final = ('template', 'person', 'coach', 'rollback', 'promotion')


def _provenance(kind: str, template_version: int = 0) -> dict[str, Any]:
    """A version's provenance attributes (additive: a version written before 7.50.00 has none)."""
    if kind not in PROVENANCES:
        raise ValueError(f'a version is made as one of {", ".join(PROVENANCES)}, not {kind!r}')
    return {'provenance': {'S': kind}, 'template_version': {'N': str(template_version)}}


def _case_mismatch(found: SkillVersion, run: BenchmarkRun) -> str:
    """Why ``run`` is not a benchmark of the coach's version ``found`` ('' when it is): it names the case the
    proposal said it would gain on."""
    if found.proposed_by_kind != 'agent' or run.failure_case == found.expected_case:
        return ''
    expected = found.expected_case or 'no case (it was proposed before versions named one)'
    return (f"version {found.version} is the coach's, proposed to gain on {expected}: its benchmark names that "
            f"failure's case, not {run.failure_case or 'none'}")


def _found(item: dict[str, Any] | None) -> dict[str, Any]:
    if item is None:
        raise SkillNotFound('no such skill version')
    return item


@dataclass(frozen=True)
class SkillStore(RoleStore):
    def partition(self, ws: str, connection: str, role: str) -> str:
        return _pk(ws, connection, role)

    def _current(self, ws: str, connection: str, role: str) -> int:
        head = get_row(self.client, self.table, self._key(ws, connection, role, HEAD)) or {}
        return _number(head.get('current_version'))

    def resolved(self, ws: str, connection: str, role: str) -> SkillRef | None:
        """The version ``current`` reads: the connection's own current one, else the shared skill's."""
        own = self._current(ws, connection, role)
        if own:
            return SkillRef(connection, own)
        shared = self._current(ws, SHARED, role) if connection else 0
        return SkillRef(SHARED, shared) if shared else None

    def version(self, ws: str, connection: str, role: str, version: int) -> SkillVersion:
        found = get_row(self.client, self.table, self._key(ws, connection, role, f'VER#{version:06d}'))
        return SkillVersion.from_item(_found(found))

    def versions(self, ws: str, connection: str, role: str, *, after: int = 0, limit: int = 50) -> VersionPage:
        """The scope's versions after version ``after``, oldest first, at most ``limit`` (1 to ``MAX_PAGE``) of
        them (D1: none is ever replaced or removed)."""
        if isinstance(limit, bool) or not 0 < limit <= MAX_PAGE or after < 0:
            raise SkillError(f'a page holds 1-{MAX_PAGE} versions, after a version number')
        answer = self.client.query(
            TableName=self.table, ConsistentRead=True, Limit=limit,
            KeyConditionExpression='pk = :pk AND sk BETWEEN :first AND :last',
            ExpressionAttributeValues={':pk': {'S': _pk(ws, connection, role)},
                                       ':first': {'S': f'VER#{after + 1:06d}'}, ':last': {'S': 'VER#999999'}})
        page = [SkillVersion.from_item(item) for item in answer.get('Items', [])]
        more = bool(page) and 'LastEvaluatedKey' in answer
        return VersionPage(page, page[-1].version if more else None)

    def detail(self, ws: str, connection: str, role: str, version: int) -> tuple[SkillVersion, VersionLine]:
        """One version row, read once: the whole version, and its line as the history shows it."""
        item = _found(get_row(self.client, self.table, self._key(ws, connection, role, f'VER#{version:06d}')))
        return SkillVersion.from_item(item), VersionLine.from_item(item)

    def head(self, ws: str, connection: str, role: str) -> ScopeHead | None:
        """The scope's ``HEAD`` row, one GetItem (None: nobody has proposed a version in this scope)."""
        found = get_row(self.client, self.table, self._key(ws, connection, role, HEAD))
        if found is None:
            return None
        return ScopeHead(_number(found.get('current_version')), _number(found.get('versions')))

    def lines(self, ws: str, connection: str, role: str, *, before: int = 0, limit: int = 20) -> LinePage:
        """The scope's versions below version ``before`` (0: from the newest), newest first, at most ``limit`` (1 to
        ``MAX_PAGE``): one Query of the scope's partition, each row read without its record and its diff."""
        if isinstance(limit, bool) or not 0 < limit <= MAX_PAGE or not 0 <= before <= MAX_VERSION:
            raise SkillError(f'a page holds 1-{MAX_PAGE} versions, below a version number')
        if before == 1:
            return LinePage((), None)
        names = {f'#a{index}': name for index, name in enumerate(LINE_ATTRIBUTES)}
        answer = self.client.query(
            TableName=self.table, ConsistentRead=True, Limit=limit, ScanIndexForward=False,
            KeyConditionExpression='pk = :pk AND sk BETWEEN :first AND :last',
            ProjectionExpression=', '.join(names), ExpressionAttributeNames=names,
            ExpressionAttributeValues={':pk': {'S': _pk(ws, connection, role)}, ':first': {'S': 'VER#000001'},
                                       ':last': {'S': f'VER#{before - 1:06d}' if before else f'VER#{MAX_VERSION}'}})
        page = [VersionLine.from_item(item) for item in answer.get('Items', [])]
        more = bool(page) and 'LastEvaluatedKey' in answer and page[-1].version > 1
        return LinePage(page, page[-1].version if more else None)

    def events(self, ws: str, connection: str, role: str, low: int, high: int) -> list[LogEvent]:
        """The log rows of versions ``low`` to ``high`` (at most ``MAX_PAGE`` versions), oldest first: the
        ``READABLE_EVENTS`` only: filtered by DynamoDB before it answers, so a promoted version's source does not
        reach this code, and dropped here again should any other row come back. One Query of the scope's partition (a
        page of versions' log rows fits one DynamoDB page; a short one is followed), at most ``len(READABLE_EVENTS)``
        rows a version, and (8.00.00, stream A3) one of its log rows' audit partition, the rows written since; merged in
        the sort key's order."""
        if not 0 < low <= high <= MAX_VERSION or high - low >= MAX_PAGE:
            raise SkillError(f'the events of 1-{MAX_PAGE} versions are read at once')
        rows = sorted((*self._log_rows(_log_pk(ws, connection, role), low, high),
                       *self._log_rows(_pk(ws, connection, role), low, high)),
                      key=lambda item: _text(item.get('sk')))
        notes = self._notes(ws, connection, role, low, high) if any('note_sk' in item for item in rows) else {}
        return [LogEvent(_number(item.get('version')), _text(item.get('event')), _text(item.get('by')),
                         _text(item.get('at')), notes.get(_text(item.get('note_sk')), _text(item.get('comment'))))
                for item in rows if _text(item.get('event')) in READABLE_EVENTS]

    def _notes(self, ws: str, connection: str, role: str, low: int, high: int) -> dict[str, str]:
        """(Stream R3A) The note rows of versions ``low`` to ``high``'s log rows (a person's comments), by sort key:
        one Query of the scope's partition."""
        request: dict[str, Any] = {
            'TableName': self.table, 'ConsistentRead': True,
            'KeyConditionExpression': 'pk = :pk AND sk BETWEEN :first AND :last',
            'ExpressionAttributeValues': {':pk': {'S': _pk(ws, connection, role)},
                                          ':first': {'S': f'{NOTE_PREFIX}LOG#{low:06d}#'},
                                          ':last': {'S': f'{NOTE_PREFIX}LOG#{high:06d}#~'}}}
        return {_text(item.get('sk')): _text(item.get('note'))
                for item in query_all(self.client, request, max_items=len(READABLE_EVENTS) * (high - low + 1))}

    def _log_rows(self, partition: str, low: int, high: int) -> list[dict[str, Any]]:
        """One partition's readable log rows of versions ``low`` to ``high`` (``events``)."""
        request: dict[str, Any] = {
            'TableName': self.table, 'ConsistentRead': True,
            'KeyConditionExpression': 'pk = :pk AND sk BETWEEN :first AND :last',
            'FilterExpression': '#e IN (' + ', '.join(f':e{index}' for index in range(len(READABLE_EVENTS))) + ')',
            'ProjectionExpression': '#s, #v, #e, #b, #t, #c, #n',
            'ExpressionAttributeNames': {'#s': 'sk', '#v': 'version', '#e': 'event', '#b': 'by', '#t': 'at',
                                         '#c': 'comment', '#n': 'note_sk'},
            'ExpressionAttributeValues': {
                ':pk': {'S': partition}, ':first': {'S': f'LOG#{low:06d}#'}, ':last': {'S': f'LOG#{high:06d}#~'},
                **{f':e{index}': {'S': event} for index, event in enumerate(READABLE_EVENTS)}}}
        return query_all(self.client, request, max_items=len(READABLE_EVENTS) * (high - low + 1))

    def current(self, ws: str, connection: str, role: str) -> SkillVersion | None:
        """The skill the role's agents run for ``connection`` (``''``: the shared one), None when there is none."""
        ref = self.resolved(ws, connection, role)
        if ref is None:
            return None
        found = self.version(ws, ref.connection, role, ref.version)
        if found.status != ACCEPTED:
            raise SkillConflict('the current version is not marked accepted')
        return found

    def promotion_source(self, ws: str, role: str, version: int, by: Actor) -> SkillRef | None:
        """The connection's version a shared version was promoted from (None: it was not promoted), for an
        administrator only: no connection's reader learns another connection's name from the shared skill."""
        _admin(by, 'reads the source of')
        sort_key = f'LOG#{version:06d}#{PROMOTED_FROM}'
        item = (get_row(self.client, self.table, _log_key(ws, SHARED, role, sort_key))
                or get_row(self.client, self.table, self._key(ws, SHARED, role, sort_key)))   # (written before 8.00.00)
        return _ref(item.get('source_connection'), item.get('source_version')) if item else None

    def _announce(self, ws: str, event: Event, row: SkillVersion, from_version: SkillRef | None) -> Announcement:
        digest = hashlib.sha256(f'{ws}#{row.connection}#{row.role}#{row.version}#{event}'.encode()).hexdigest()
        return Announcement(id=f'skill-{event}-{digest[:24]}', type=ANNOUNCED[event], ws=ws, role=row.role,
                            connection=row.connection, from_version=from_version, to_version=row.ref,
                            summary=row.summary if event == 'proposed' else summary(
                                row.role, event, _label(from_version, row.connection) if from_version else '',
                                _label(row.ref, row.connection), row.diff, restores=row.restores,
                                scope=row.connection))

    def _next_version(self, ws: str, connection: str, role: str) -> int:
        counted = self.client.update_item(
            TableName=self.table, Key=self._key(ws, connection, role, HEAD), UpdateExpression='ADD versions :one',
            ExpressionAttributeValues={':one': {'N': '1'}}, ReturnValues='UPDATED_NEW')
        return int(counted['Attributes']['versions']['N'])

    def _seed_number(self, ws: str, connection: str, role: str) -> tuple[int, list[dict[str, Any]]]:
        """(REVIEW-3 engineering-02) A template seed's number and the items that take it in the seed's own
        transaction: the counter, as read, set to the next number (and ``seeded_version``) only while nobody has
        taken one since, and no version row under any lower number. A seed whose transaction fails spends nothing; a
        counter some failed write left with no row is seeded over (the first ``ADD`` a failed seed spent blocked
        every later seed)."""
        head = self._key(ws, connection, role, HEAD)
        taken = _number((get_row(self.client, self.table, head) or {}).get('versions'))
        if taken > MAX_SEED_GAP:
            raise SkillConflict(f'the {role} skill has {taken} version numbers taken: it is not seeded')
        version = taken + 1
        values = {':v': {'N': str(version)}, **({':taken': {'N': str(taken)}} if taken else {})}
        take = {'Update': {'TableName': self.table, 'Key': head, 'ExpressionAttributeValues': values,
                           'UpdateExpression': 'SET versions = :v, seeded_version = :v',
                           'ConditionExpression': 'versions = :taken' if taken else 'attribute_not_exists(versions)'}}
        unwritten = [{'ConditionCheck': {'TableName': self.table, 'ConditionExpression': 'attribute_not_exists(pk)',
                                         'Key': self._key(ws, connection, role, f'VER#{number:06d}')}}
                     for number in range(1, version)]
        return version, [take, *unwritten]

    def _after_any_seed(self, ws: str, role: str, version: int) -> dict[str, Any]:
        """A shared version's check that no template seed took a higher number meanwhile: a seed writes only as the
        skill's first version, so a proposal whose number was taken before it, still unwritten, is refused."""
        return {'ConditionCheck': {
            'TableName': self.table, 'Key': self._key(ws, SHARED, role, HEAD),
            'ConditionExpression': 'attribute_not_exists(seeded_version) OR seeded_version < :v',
            'ExpressionAttributeValues': {':v': {'N': str(version)}}}}

    def _item(self, ws: str, connection: str, skill: Skill, *, status: str, base: SkillRef | None, reason: Reason,
              benchmark: Benchmark, change: SkillDiff, line: str, by: Actor, restores: int = 0,
              made: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """The version row; ``made``: a proposal's own attributes (``_made_attributes``), written with it only."""
        item: dict[str, Any] = {
            **self._key(ws, connection, skill.name, f'VER#{skill.version:06d}'),
            'role': {'S': skill.name}, 'connection': {'S': connection}, 'version': {'N': str(skill.version)},
            'status': {'S': status}, 'record': {'S': json.dumps(skill.to_record(), sort_keys=True)},
            'diff': {'S': json.dumps(to_json(change), sort_keys=True)}, 'summary': {'S': line},
            'base_connection': {'S': base.connection if base else ''},
            'base_version': {'N': str(base.version if base else 0)},
            'reason_run': {'S': reason.run_id}, 'reason_failure': {'S': reason.failure},
            'reason_comment': {'S': reason.comment}, 'proposed_by': {'S': by.id},
            'proposed_by_kind': {'S': by.kind}, 'created_at': {'S': self.now().isoformat()},
            'restores': {'N': str(restores)}, **(made or _made_attributes('', None))}
        for name, rate in (('benchmark_before', benchmark.before), ('benchmark_after', benchmark.after)):
            if rate is not None:
                item[name] = {'N': repr(rate)}
        size = item_bytes(item)
        if size > MAX_ITEM_BYTES:
            raise SkillError(f'the version row would be {size} bytes, over its {MAX_ITEM_BYTES}-byte cap: '
                             'write a shorter skill or a smaller change')
        return item

    def _base(self, ws: str, connection: str, role: str, base: SkillRef | None) -> SkillContent | None:
        if base is None:
            return None
        if base.connection not in {connection, SHARED}:
            raise SkillError("a version is written on its own scope's version, or the shared skill's")
        found = self.version(ws, base.connection, role, base.version)
        if found.status != ACCEPTED:
            raise SkillConflict('a version is written on an accepted version')
        return found.skill.content

    def propose_version(self, ws: str, connection: str, role: str, content: SkillContent, *, proposer: Actor,
                        reason: Reason, base: SkillRef | None, **options: Unpack[ProposalOptions]) -> Proposed:
        """``content`` as the scope's next version, proposed. ``base``: the version it was written on, as
        ``resolved`` named it then (None for the first one); accepting it needs that one still current. The
        options (``ProposalOptions``): ``expected_case``, the benchmark case it should gain on, which the coach's
        proposal names (its recorded benchmark must name the same one); ``made_with``, the model that answered and
        the prompt's version, which the coach's proposal records too (D4); ``template_version``, the bundled template
        a person adopted it from (7.50.00, "Template updated"; its provenance is then ``template``), 0 for none."""
        template_version = options.get('template_version', 0)
        if template_version and proposer.kind != 'person':
            raise SkillForbidden('only a person adopts a template: the coach proposes its own versions')
        return self._propose(ws, connection, role, content, proposer=proposer, reason=reason, base=base,
                             benchmark=options.get('benchmark') or Benchmark(),
                             expected_case=_expected_case(options.get('expected_case', '')),
                             made_with=options.get('made_with'), template_version=template_version)

    def _coach_guard(self, ws: str, connection: str, role: str, proposer: Actor, reason: Reason) -> dict[str, Any]:
        """The coach's checks; its ``RUN#<run>#<failure>`` row, the one proposal for that run's failure."""
        if not connection:
            raise SkillForbidden("the coach writes a connection's version only: the shared skill is a person's")
        if proposer.connection != connection:
            raise SkillForbidden("the coach writes only the skill of the connection its run is for")
        if not (reason.run_id and reason.failure):
            raise SkillError("the coach's version names the run and the failure it came from")
        if self.coach_proposed(ws, connection, role, reason):
            raise SkillConflict(f"the coach has proposed a version for this run's {reason.failure} already")
        return {**self._run_key(ws, connection, role, reason), 'by': {'S': proposer.id}}

    def _run_key(self, ws: str, connection: str, role: str, reason: Reason) -> dict[str, Any]:
        return self._key(ws, connection, role, f'RUN#{reason.run_id}#{reason.failure}')

    def coach_proposed(self, ws: str, connection: str, role: str, reason: Reason) -> bool:
        """Whether the coach has proposed a version for ``reason``'s run and failure kind already (its ``RUN#``
        row): what the coach reads before it spends a model call. The proposal's transaction holds it again."""
        return get_row(self.client, self.table, self._run_key(ws, connection, role, reason)) is not None

    def _propose(self, ws: str, connection: str, role: str, content: SkillContent, *, proposer: Actor,
                 reason: Reason, base: SkillRef | None, benchmark: Benchmark,
                 promoted_from: SkillRef | None = None, expected_case: str = '',
                 made_with: MadeWith | None = None, template_version: int = 0, first_only: bool = False) -> Proposed:
        """A proposed version under the next number; with ``first_only`` (a template seed) only as the first, so two
        seeds at once leave one version (the other writes nothing: ``SkillConflict``; ``_seed_number``)."""
        _pk(ws, connection, role)
        guard = self._coach_guard(ws, connection, role, proposer, reason) if proposer.kind == 'agent' else None
        if not connection and reason.from_a_run:
            raise SkillError("the shared skill's why is a person's comment: a run and its failure belong to a "
                             "connection's version (promote one by writing it again without its text)")
        base_content = self._base(ws, connection, role, base)
        changed = content.person_fields_changed(base_content)
        if proposer.kind == 'agent' and changed:
            raise SkillForbidden(f'only a person changes {", ".join(changed)}: the coach proposes instructions '
                                 'and examples only')
        if proposer.kind == 'agent':
            _coach_made(expected_case, made_with)
        provenance = ('coach' if proposer.kind == 'agent' else 'promotion' if promoted_from is not None
                      else 'template' if template_version else 'person')
        made = {**_made_attributes(expected_case, made_with), **_provenance(provenance, template_version)}
        Skill(role, 1, content)   # refused before a version number is spent
        change = diff(base_content, content)
        line = summary(role, 'proposed', _label(base, connection) if base else '', 'v?', change, scope=connection)
        self._item(ws, connection, Skill(role, 999_999, content), status=PROPOSED, base=base, reason=reason,
                   benchmark=benchmark, change=change, line=line, by=proposer, made=made)   # the size, before a number
        if first_only:
            version, taking = self._seed_number(ws, connection, role)
        else:
            version = self._next_version(ws, connection, role)
            taking = [] if connection else [self._after_any_seed(ws, role, version)]
        skill = Skill(role, version, content)
        line = summary(role, 'proposed', _label(base, connection) if base else '',
                       _label(SkillRef(connection, version), connection), change, scope=connection)
        item = self._item(ws, connection, skill, status=PROPOSED, base=base, reason=reason, benchmark=benchmark,
                          change=change, line=line, by=proposer, made=made)
        puts = [_put(item, self.table)]
        if guard is not None:
            puts.append(_put({**guard, 'version': {'N': str(version)}}, self.table))
        if promoted_from is not None:
            puts.append(_put({**_log_key(ws, connection, role, f'LOG#{version:06d}#{PROMOTED_FROM}'),
                              'event': {'S': PROMOTED_FROM}, 'by': {'S': proposer.id}, 'at': {'S': self.now().isoformat()},
                              'version': {'N': str(version)}, 'source_connection': {'S': promoted_from.connection},
                              'source_version': {'N': str(promoted_from.version)}}, self.table))
        puts.extend(taking)
        try:
            self.client.transact_write_items(TransactItems=puts)
        except ClientError as exc:
            seeded = range(0 if first_only else len(puts) - len(taking), len(puts))
            if any(is_key_collision(exc, put_index=i) for i in seeded):
                raise SkillConflict(f'the {role} skill was seeded meanwhile: it has a version already') from exc
            if is_key_collision(exc, put_index=0):
                raise SkillConflict(f'version {version} already has a row: the counter is behind') from exc
            if guard is not None and is_key_collision(exc, put_index=1):
                raise SkillConflict(f"the coach has proposed a version for this run's {reason.failure} "
                                    'already') from exc
            raise
        row = SkillVersion.from_item(item)
        return Proposed(row, self._announce(ws, 'proposed', row, base))

    def promote_version(self, ws: str, role: str, source: SkillRef, content: SkillContent, *, by: Actor,
                        reason: Reason, base: SkillRef | None) -> Proposed:
        """An administrator's new shared version, written from ``source`` (a connection's accepted version):
        refused when it adds an instruction line or example text of ``MIN_COPIED_TEXT`` characters or more (case
        and spacing aside) that ``source`` adds to the shared skill too. ``base``: the shared version it is
        written on."""
        _admin(by, 'promotes')
        if not source.connection:
            raise SkillError("a promotion is written from a connection's version")
        if base is not None and base.connection:
            raise SkillError("a promoted version is written on the shared skill's version")
        found = self.version(ws, source.connection, role, source.version)
        if found.status != ACCEPTED:
            raise SkillConflict('only an accepted version is promoted')
        shared = self._base(ws, SHARED, role, base)
        copied = _own_text(diff(shared, found.skill.content)) & _own_text(diff(shared, content))
        if copied:
            raise SkillError(f'the shared skill is written without {source.connection}\'s text: {len(copied)} '
                             'line(s) or example text(s) are copied from its version; write them in general terms')
        return self._propose(ws, SHARED, role, content, proposer=by, reason=reason, base=base,
                             benchmark=Benchmark(), promoted_from=source)

    def seed_from_template(self, ws: str, role: str, template: TemplateSkill, *, by: Actor) -> Change | None:
        """The shared skill's first version from the role's bundled ``template`` (7.50.00): an administrator's
        version on no base, accepted, its provenance ``template`` and its ``template_version``; only while the shared
        skill has no version at all (None once it has one: a seed never writes over anyone's history, and of two
        seeds at once only the first writes one)."""
        _admin(by, 'seeds')
        if template.role != role:
            raise SkillError(f'{template.label} is not a template of the {role} role')
        if self.versions(ws, SHARED, role, limit=1).versions:
            return None
        content = Skill.from_record(template.record).content
        try:
            proposed = self._propose(ws, SHARED, role, content, proposer=by, base=None, benchmark=Benchmark(),
                                     reason=Reason(comment=f'Seeded from the template {template.label}.'),
                                     template_version=template.version, first_only=True)
            return self.accept_version(ws, SHARED, role, proposed.version.version, by)
        except SkillConflict:   # (another seed, or a person, got there first)
            return None

    def _transact(self, items: list[dict[str, Any]], conflict: str) -> None:
        transact_or_refuse(self.client, items, SkillConflict(conflict))

    def _log(self, ws: str, connection: str, role: str, version: int, event: str, by: Actor | PlatformStep, at: str,
             comment: str = '', announcement: Announcement | None = None) -> list[dict[str, Any]]:
        """The create-only log row of ``event``, in the scope's log rows' audit partition (``_log_pk``);
        ``announcement``, the change's bus event, is kept on it (its id, type
        and line: its record, D4; since 8.00.00 also said on the bus after the transaction, by the coach for a
        proposal, runtime/coach_voice.py, and by the Agents API for a decision, skills/announce.py). (8.00.00, stream
        R3A) The audit-row guard lets no role change a row there, so no erasure could take an address out of one: a
        person's ``comment`` (what they typed) is a note row of the scope's partition, ``NOTE#<the log row's sort
        key>`` (``{note}``, create-only, after it in the transaction), which the log row names by ``note_sk``; the
        platform's benchmark step's comment (its own text) stays on the row. Both rows' puts, in that order."""
        sort_key = f'LOG#{version:06d}#{event}'
        item = {**_log_key(ws, connection, role, sort_key), 'by': {'S': by.id},
                'at': {'S': at}, 'version': {'N': str(version)}, 'event': {'S': event}}
        note: dict[str, Any] | None = None
        if comment and isinstance(by, PlatformStep):
            item['comment'] = {'S': comment}
        elif comment:
            item['note_sk'] = {'S': f'{NOTE_PREFIX}{sort_key}'}
            note = {**self._key(ws, connection, role, f'{NOTE_PREFIX}{sort_key}'), 'note': {'S': comment}}
        if announcement is not None:
            item.update({'announcement_id': {'S': announcement.id}, 'announcement_type': {'S': announcement.type},
                         'announcement_summary': {'S': announcement.summary}})
        return [_put(item, self.table), *([] if note is None else [_put(note, self.table)])]

    def record_benchmark(self, ws: str, connection: str, role: str, version: int, run: BenchmarkRun,
                         by: Actor | PlatformStep, comment: str = '') -> SkillVersion:
        """Record ``run``, a proposed version's benchmark gate, on its row: once (create-only), with the
        administrator who ran it, or (8.00.00) the platform's benchmark step for a coach's version (``PlatformStep``),
        and when (and ``comment``, the reason, on its log row). ``benchmark_gate`` beside it is what acceptance's
        condition reads: the gate passed with a gain on a named failure's case (``BenchmarkRun.gained``). For the
        coach's version, the failure's case ``run`` names must be the version's ``expected_case``."""
        _benchmarker(by)
        run.check_recordable()   # (a new record's own rule; a stored one is read as it was written)
        if comment:
            Reason(comment=comment)
        key = self._key(ws, connection, role, f'VER#{version:06d}')
        item = _found(get_row(self.client, self.table, key))
        found = SkillVersion.from_item(item)
        if found.benchmark_run is not None:
            raise SkillConflict(f"version {version}'s benchmark is recorded already: a version is measured once")
        if found.status != PROPOSED:
            raise SkillConflict(f'version {version} is {found.status}: only a proposed version is benchmarked')
        if isinstance(by, PlatformStep) and found.proposed_by_kind != 'agent':
            raise SkillForbidden(f"the platform's benchmark step measures a coach's version only: version {version} is "
                                 "a person's")
        mismatch = _case_mismatch(found, run)
        if mismatch:
            raise SkillError(mismatch)
        at = self.now().isoformat()
        value = {'S': RecordedBenchmark(run, at=at, by=by.id, by_kind=by.kind).stored_json()}
        gate = {'BOOL': run.gained}
        size = item_bytes({**item, 'benchmark_run': value, 'benchmark_gate': gate})
        if size > MAX_ITEM_BYTES:
            raise SkillError(f'the version row with its benchmark would be {size} bytes, over its '
                             f'{MAX_ITEM_BYTES}-byte cap: record fewer cases or shorter reasons')
        update: dict[str, Any] = {
            'TableName': self.table, 'Key': key, 'UpdateExpression': 'SET benchmark_run = :run, benchmark_gate = :gate',
            'ConditionExpression': '#s = :proposed AND attribute_not_exists(benchmark_run)',
            'ExpressionAttributeNames': {'#s': 'status'},
            'ExpressionAttributeValues': {':run': value, ':gate': gate, ':proposed': {'S': PROPOSED}}}
        if found.proposed_by_kind == 'agent':
            # The case the row holds, as the pre-check read it: a version written before rows named one has none.
            expected = 'expected_case = :case' if found.expected_case else 'attribute_not_exists(expected_case)'
            update['ConditionExpression'] += f' AND {expected}'
            if found.expected_case:
                update['ExpressionAttributeValues'][':case'] = {'S': found.expected_case}
        self._transact([
            {'Update': update},
            *self._log(ws, connection, role, version, BENCHMARKED, by, at, comment),
        ], f"{CHANGED}: version {version}'s benchmark was recorded, or the version changed, meanwhile; read it again")
        return self.version(ws, connection, role, version)

    def accept_version(self, ws: str, connection: str, role: str, version: int, by: Actor,
                       comment: str = '') -> Change:
        """An administrator accepts a proposed version: it becomes the scope's current one (``comment``, their
        reason, on its log row with the ``skill.accepted`` announcement). A coach's version is accepted only once its
        recorded benchmark passed with a gain on the failure's case."""
        _admin(by, 'accepts')
        if comment:
            Reason(comment=comment)
        found = self.version(ws, connection, role, version)
        if found.status == ACCEPTED:
            return Change(found, None)
        if found.status != PROPOSED:
            raise SkillConflict(f'version {version} is {found.status}')
        coach = found.proposed_by_kind == 'agent'
        if coach and not found.benchmark_passed:
            raise SkillConflict(f"version {version} is the coach's and {_unmeasured(found)}: it is accepted only "
                                "once its benchmark passed, with no regression and a gain on the failure's case")
        resolved = self.resolved(ws, connection, role)
        if resolved != found.base:
            now = _label(resolved, connection) if resolved else 'none'
            raise SkillConflict(f'version {version} was written on '
                                f'{_label(found.base, connection) if found.base else "no version"}, and {now} '
                                'is current now: propose it again on the current version')
        at = self.now().isoformat()
        base = found.base
        own = base is not None and base.connection == connection
        head: dict[str, Any] = {'TableName': self.table, 'Key': self._key(ws, connection, role, HEAD),
                                'UpdateExpression': 'SET current_version = :v',
                                'ExpressionAttributeValues': {':v': {'N': str(version)}}}
        if own and base:
            head['ConditionExpression'] = 'current_version = :base'
            head['ExpressionAttributeValues'][':base'] = {'N': str(base.version)}
        else:
            head['ConditionExpression'] = 'attribute_not_exists(current_version)'
        accept: dict[str, Any] = {
            'TableName': self.table, 'Key': self._key(ws, connection, role, f'VER#{version:06d}'),
            'UpdateExpression': 'SET #s = :accepted, accepted_by = :by, accepted_at = :at',
            'ConditionExpression': '#s = :proposed', 'ExpressionAttributeNames': {'#s': 'status'},
            'ExpressionAttributeValues': {':accepted': {'S': ACCEPTED}, ':proposed': {'S': PROPOSED},
                                          ':by': {'S': by.id}, ':at': {'S': at}}}
        if coach:
            accept['ConditionExpression'] += ' AND benchmark_gate = :gained'
            accept['ExpressionAttributeValues'][':gained'] = {'BOOL': True}
        # (the announcement is the same before the write as after: its id and line come from the version alone)
        announcement = self._announce(ws, 'accepted', found, base)
        items: list[dict[str, Any]] = [
            {'Update': accept},
            {'Update': head},
            *self._log(ws, connection, role, version, ACCEPTED, by, at, comment, announcement),
        ]
        if connection and not own:
            # Written on the shared skill (or on nothing): the shared skill must not have moved either.
            check: dict[str, Any] = {'TableName': self.table, 'Key': self._key(ws, SHARED, role, HEAD)}
            if base:
                check['ConditionExpression'] = 'current_version = :base'
                check['ExpressionAttributeValues'] = {':base': {'N': str(base.version)}}
            else:
                check['ConditionExpression'] = 'attribute_not_exists(current_version)'
            items.append({'ConditionCheck': check})
        self._transact(items, f'{CHANGED}: the version or the current one changed meanwhile; read them again')
        return Change(self.version(ws, connection, role, version), announcement)

    def reject_version(self, ws: str, connection: str, role: str, version: int, by: Actor,
                       comment: str = '') -> SkillVersion:
        """An administrator rejects a proposed version (it stays, marked rejected, with who, when and why)."""
        _admin(by, 'rejects')
        if comment:
            Reason(comment=comment)
        found = self.version(ws, connection, role, version)
        if found.status == REJECTED:
            return found
        if found.status != PROPOSED:
            raise SkillConflict(f'version {version} is {found.status}')
        at = self.now().isoformat()
        self._transact([
            {'Update': {'TableName': self.table, 'Key': self._key(ws, connection, role, f'VER#{version:06d}'),
                        'UpdateExpression': 'SET #s = :rejected, rejected_by = :by, rejected_at = :at',
                        'ConditionExpression': '#s = :proposed', 'ExpressionAttributeNames': {'#s': 'status'},
                        'ExpressionAttributeValues': {':rejected': {'S': REJECTED}, ':proposed': {'S': PROPOSED},
                                                      ':by': {'S': by.id}, ':at': {'S': at}}}},
            *self._log(ws, connection, role, version, REJECTED, by, at, comment),
        ], f'{CHANGED}: the version changed meanwhile; read it again')
        return self.version(ws, connection, role, version)

    def roll_back_to(self, ws: str, connection: str, role: str, to_version: int, by: Actor,
                     comment: str = '', expected_current: int | None = None) -> Change:
        """An administrator's one click: a new version of the same scope restoring ``to_version`` (an earlier
        accepted one), current at once and logged as ``rolled_back``; every version before it stays.
        ``expected_current``: the scope's current version the person saw (refused, ``CHANGED``, when it is not the
        one read here; the transaction's condition then holds that same one)."""
        _admin(by, 'rolls back')
        target = self.version(ws, connection, role, to_version)
        if target.status != ACCEPTED:
            raise SkillConflict(f'version {to_version} was never accepted: only an accepted version is restored')
        current = self._current(ws, connection, role)
        if expected_current is not None and current != expected_current:
            shown, now = (f'v{n}' if n else 'none' for n in (expected_current, current))
            raise SkillConflict(f'{CHANGED}: the current version was {shown} and is {now} now; read it again')
        if current == to_version:
            raise SkillConflict(f'version {to_version} is current already')
        if not current:
            raise SkillConflict('this scope has no current version of its own to roll back')
        base = SkillRef(connection, current)
        change = diff(self.version(ws, connection, role, current).skill.content, target.skill.content)
        reason = Reason(comment=comment or f'rolled back to v{to_version}')
        version = self._next_version(ws, connection, role)
        skill = Skill(role, version, target.skill.content)
        at = self.now().isoformat()
        line = summary(role, 'rolled_back', _label(base, connection), _label(SkillRef(connection, version), connection),
                       change, restores=to_version, scope=connection)
        item = self._item(ws, connection, skill, status=ACCEPTED, base=base, reason=reason,
                          benchmark=Benchmark(), change=change, line=line, by=by, restores=to_version,
                          made={**_made_attributes('', None), **_provenance('rollback', target.template_version)})
        item.update({'accepted_by': {'S': by.id}, 'accepted_at': {'S': at}})
        row = SkillVersion.from_item(item)
        announcement = self._announce(ws, 'rolled_back', row, base)
        self._transact([
            _put(item, self.table),
            {'Update': {'TableName': self.table, 'Key': self._key(ws, connection, role, HEAD),
                        'UpdateExpression': 'SET current_version = :v', 'ConditionExpression': 'current_version = :cur',
                        'ExpressionAttributeValues': {':v': {'N': str(version)}, ':cur': {'N': str(current)}}}},
            *self._log(ws, connection, role, version, ROLLED_BACK, by, at, reason.comment, announcement),
        ], f'{CHANGED}: the current version changed meanwhile; read it again')
        return Change(row, announcement)

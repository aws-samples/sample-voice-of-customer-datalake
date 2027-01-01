"""The proposal writer's wire (8.00.00, G155): what voc-engineering-runtime sends voc-engineering-proposals, and back.

Eleven operations, each one store write the learning loop, a flow's memory step, a benchmark or a run's end makes, and
nothing else:

- ``skill``: a coach's proposed version (``SkillStore.propose_version``, an agent's: create-only rows and the
  counter's ``ADD``, never ``HEAD.current_version`` or an existing version);
- ``lesson``: a lesson draft at a role's scope, or its confirmation (``AgentMemoryStore.learn_agent_memory``);
- ``scorecard``: a version's create-only row for a run (``ScorecardStore.write``);
- ``scorecard_human``: a version's create-only human edits row (``ScorecardStore.write_human``);
- ``repo_memory`` (8.00.00, the owner's decision of 2026-12-26): a flow's memory write of scope ``repo``, what a run
  learned of its repository (``AgentMemoryStore.remember_repository``: each entry a new memory or its next version,
  create-only, written as the run's step, never a person's memory or a role's);
- (8.00.00, the PR #606 review, cdk-04) a run's knowledge drafts, in its repository's partition
  (proposals/knowledge_writes.py): ``tenets_draft`` (``TenetsStore.draft``), and a pack refresh's four writes,
  ``pack_count`` (the counter's ``ADD``), ``pack_version`` (the version's row, create-only), ``pack_claim`` (the run's
  ``KPACKRUN#`` row, create-only) and ``pack_outcome`` (its ``drafted`` or ``failed``): an agent's, never an
  acceptance or an approval, and the counter rows are only ever moved, never replaced;
- ``benchmark`` (8.00.00, stream A4): the platform's benchmark record of a coach's proposed version
  (``SkillStore.record_benchmark`` as ``PlatformStep``, never a person: the version row's ``benchmark_run`` and
  ``benchmark_gate``, set once, and its create-only ``benchmarked`` history row in the skill's audit partition).

A request names its arguments as plain JSON; the writer rebuilds every value through the model's own types, so it
checks them as a store's caller would. A store's refusal is answered ``{"ok": false, "error": {"type", "message"}}``
and raised again on the runtime's side as the same class (``REFUSALS``), so its callers catch it as before.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Final

from engineering.agent_memory.model import (
    MAX_FEEDBACK_IDS,
    MAX_STATEMENT,
    AgentMemoryError,
    MemoryInput,
    Provenance,
    RunContext,
    Scope,
)
from engineering.agent_memory.repository import TOPICS, RepositoryEntry, RepositorySaved
from engineering.agent_memory.store import AgentMemoryConflict, AgentMemoryForbidden, AgentMemoryNotFound
from engineering.knowledge.store import Actor, PackConflict, PackError, PackForbidden, PackNotFound, PackUnavailable
from engineering.learning.retrospective import ScoreLine
from engineering.learning.scorecard import SCORE_COUNTS, ScorecardError
from engineering.skills.model import Benchmark, BenchmarkRun, MadeWith, Reason, Skill, SkillContent, SkillError
from engineering.skills.store import SkillConflict, SkillForbidden, SkillNotFound, SkillRef
from shared.review_sentences import MAX_HASHED_SENTENCES, SENTENCE_HASH_RE

SKILL: Final = 'skill'
LESSON: Final = 'lesson'
SCORECARD: Final = 'scorecard'
SCORECARD_HUMAN: Final = 'scorecard_human'
REPO_MEMORY: Final = 'repo_memory'
TENETS_DRAFT: Final = 'tenets_draft'
PACK_COUNT: Final = 'pack_count'
PACK_VERSION: Final = 'pack_version'
PACK_CLAIM: Final = 'pack_claim'
PACK_OUTCOME: Final = 'pack_outcome'
BENCHMARK: Final = 'benchmark'
#: (8.00.00, review cdk-04) The knowledge drafts' operations (proposals/knowledge_writes.py).
KNOWLEDGE_OPS: Final = (TENETS_DRAFT, PACK_COUNT, PACK_VERSION, PACK_CLAIM, PACK_OUTCOME)
OPS: Final = (SKILL, LESSON, SCORECARD, SCORECARD_HUMAN, REPO_MEMORY, *KNOWLEDGE_OPS, BENCHMARK)
#: The longest text a request field carries (a store bounds each value more tightly itself).
MAX_FIELD: Final = 64_000
#: The review texts one lesson may cite, at most.
MAX_REVIEW_TEXTS: Final = 50
#: The repository memory entries one request carries, at most: one a topic (agent_memory/repository.py ``TOPICS``).
MAX_REPO_ENTRIES: Final = len(TOPICS)
#: A repository memory version's step id (the flow step's, ``str(event['step'])[:64]`` at the runtime) and commit.
MAX_STEP: Final = 64
MAX_COMMIT: Final = 64
#: The sentence hashes of the reviews a run cites, at most (runtime/runs.py: 50 ids, 20 hashes each).
MAX_REVIEW_HASHES: Final = MAX_FEEDBACK_IDS * MAX_HASHED_SENTENCES


class ProposalRefused(ValueError):
    """A request the writer does not take: an unknown operation, a field off its shape, another scope's write."""


class ProposalWriterFailed(RuntimeError):
    """The writer could not be asked, or failed without a refusal (its error is in its log)."""


#: The refusals the writer answers by name, raised again by the runtime's stores as the same class.
REFUSALS: Final[Mapping[str, type[Exception]]] = {cls.__name__: cls for cls in (
    SkillError, SkillForbidden, SkillConflict, SkillNotFound,
    AgentMemoryError, AgentMemoryForbidden, AgentMemoryConflict, AgentMemoryNotFound,
    ScorecardError, PackError, PackForbidden, PackConflict, PackNotFound, PackUnavailable, ProposalRefused)}


# ── reading a request (the writer's side) ───────────────────────────────────
def text(request: Mapping[str, Any], name: str, *, empty: bool = True) -> str:
    value = request.get(name, '')
    if not isinstance(value, str) or len(value) > MAX_FIELD or (not empty and not value):
        raise ProposalRefused(f'{name} is text')
    return value


def whole(request: Mapping[str, Any], name: str) -> int:
    value = request.get(name)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ProposalRefused(f'{name} is a whole number')
    return value


def part(request: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    value = request.get(name)
    if not isinstance(value, Mapping):
        raise ProposalRefused(f'{name} is an object')
    return value


def optional_part(request: Mapping[str, Any], name: str) -> Mapping[str, Any] | None:
    return None if request.get(name) is None else part(request, name)


def texts(request: Mapping[str, Any], name: str, limit: int) -> tuple[str, ...]:
    value = request.get(name, [])
    if not isinstance(value, list) or len(value) > limit or not all(isinstance(item, str) for item in value):
        raise ProposalRefused(f'{name} is a list of at most {limit} texts')
    return tuple(value)


def _rate(request: Mapping[str, Any], name: str) -> float | None:
    value = request.get(name)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ProposalRefused(f'{name} is a number')
    return float(value)


def skill_arguments(request: Mapping[str, Any]) -> dict[str, Any]:
    """A ``skill`` request's ``propose_version`` arguments, its proposer always an agent of the request's connection."""
    connection, role = text(request, 'connection'), text(request, 'role', empty=False)
    record = part(request, 'record')
    content: SkillContent = Skill.from_record(record).content
    proposer = part(request, 'proposer')
    reason = part(request, 'reason')
    base = optional_part(request, 'base')
    benchmark = optional_part(request, 'benchmark')
    made_with = optional_part(request, 'made_with')
    return {
        'connection': connection, 'role': role, 'content': content,
        'proposer': Actor(text(proposer, 'id', empty=False), 'agent', connection=text(proposer, 'connection')),
        'reason': Reason(text(reason, 'run_id'), text(reason, 'failure'), text(reason, 'comment')),
        'base': None if base is None else SkillRef(text(base, 'connection'), whole(base, 'version')),
        'benchmark': None if benchmark is None else Benchmark(_rate(benchmark, 'before'), _rate(benchmark, 'after')),
        'expected_case': text(request, 'expected_case'),
        'made_with': None if made_with is None else MadeWith(text(made_with, 'model'), text(made_with, 'prompt')),
    }


def lesson_arguments(request: Mapping[str, Any]) -> dict[str, Any]:
    """A ``lesson`` request's ``learn_agent_memory`` arguments: always a role's scope, its run's agent an agent."""
    scope, memory, run = part(request, 'scope'), part(request, 'memory'), part(request, 'run')
    provenance = part(memory, 'provenance')
    confidence = memory.get('confidence')
    if isinstance(confidence, bool) or not isinstance(confidence, int | float):
        raise ProposalRefused('a lesson\'s confidence is a number')
    review_by = text(memory, 'review_by')
    try:
        wanted = date.fromisoformat(review_by) if review_by else None
    except ValueError as exc:
        raise ProposalRefused('a lesson\'s review date is YYYY-MM-DD') from exc
    agent = Actor(text(run, 'agent_id', empty=False), 'agent', connection=text(run, 'connection'))
    return {
        'scope': Scope('role', connection=text(scope, 'connection'), role=text(scope, 'role')),
        'memory': MemoryInput(
            subject=text(memory, 'subject'), kind=text(memory, 'kind'), statement=text(memory, 'statement'),
            provenance=Provenance(run_id=text(provenance, 'run_id'), comment_url=text(provenance, 'comment_url'),
                                  task_id=text(provenance, 'task_id')),
            confidence=float(confidence), review_by=wanted,
            feedback_ids=texts(memory, 'feedback_ids', MAX_FEEDBACK_IDS)),
        'run': RunContext(agent=agent, run_id=text(run, 'run_id'), role=text(run, 'role')),
        'review_texts': texts(request, 'review_texts', MAX_REVIEW_TEXTS),
    }


def benchmark_arguments(request: Mapping[str, Any]) -> dict[str, Any]:
    """A ``benchmark`` request's ``record_benchmark`` arguments but its recorder (always the platform's step): the
    version's scope, its number, the run rebuilt through ``BenchmarkRun`` (its own checks) and the reason."""
    built = BenchmarkRun.from_json(part(request, 'run'))   # (off its shape: a SkillError, answered by name)
    version = whole(request, 'version')
    if not version:
        raise ProposalRefused('a benchmark names its version')
    return {'connection': text(request, 'connection', empty=False), 'role': text(request, 'role', empty=False),
            'version': version, 'run': built, 'comment': text(request, 'comment')}


def repo_memory_arguments(request: Mapping[str, Any]) -> dict[str, Any]:
    """A ``repo_memory`` request's ``remember_repository`` arguments: the connection, its entries (each a topic's
    subject and a statement within an agent memory's bound), and the run, step and commit each version names."""
    entries = request.get('entries')
    if not isinstance(entries, list) or not 0 < len(entries) <= MAX_REPO_ENTRIES:
        raise ProposalRefused(f'entries is a list of 1 to {MAX_REPO_ENTRIES} entries')
    built = []
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise ProposalRefused('an entry is an object')
        statement = text(entry, 'statement', empty=False)
        if len(statement) > MAX_STATEMENT:
            raise ProposalRefused(f"an entry's statement is at most {MAX_STATEMENT} characters")
        built.append(RepositoryEntry(text(entry, 'subject', empty=False), statement))
    step, commit = text(request, 'step', empty=False), text(request, 'commit', empty=False)
    if len(step) > MAX_STEP or len(commit) > MAX_COMMIT:
        raise ProposalRefused(f'step and commit are at most {MAX_STEP} characters')
    hashes = texts(request, 'review_hashes', MAX_REVIEW_HASHES)
    if not all(SENTENCE_HASH_RE.fullmatch(one) for one in hashes):
        raise ProposalRefused("review_hashes are a review sentence's hashes (<words>:<32 hex>)")
    return {'connection': text(request, 'connection', empty=False), 'entries': tuple(built),
            'run_id': text(request, 'run_id', empty=False), 'step': step, 'commit': commit, 'review_hashes': hashes}


def score_line(request: Mapping[str, Any]) -> ScoreLine:
    """A ``scorecard`` request's line."""
    line = part(request, 'line')
    try:
        cost = Decimal(text(line, 'cost_usd', empty=False))
    except InvalidOperation as exc:
        raise ProposalRefused('cost_usd is a decimal number') from exc
    if not cost.is_finite() or cost < 0:
        raise ProposalRefused('cost_usd is a decimal number')
    # (each of SCORE_COUNTS by name: the line's other fields are not counts)
    return ScoreLine(text(line, 'role', empty=False), text(line, 'version', empty=False), cost_usd=cost,
                     tasks_done=whole(line, 'tasks_done'), tasks_failed=whole(line, 'tasks_failed'),
                     needs_human=whole(line, 'needs_human'), reposts=whole(line, 'reposts'),
                     review_rounds=whole(line, 'review_rounds'), attempts=whole(line, 'attempts'),
                     seconds=whole(line, 'seconds'))


# ── writing a request (the runtime's side) ──────────────────────────────────
def actor_of(agent: Actor) -> dict[str, str]:
    """An agent proposer on the wire (``ProposalRefused`` for a person: a person's writes are the Agents API's)."""
    if agent.kind != 'agent':
        raise ProposalRefused("the proposal writer writes an agent's proposals only")
    return {'id': agent.id, 'connection': agent.connection}


def skill_request(ws: str, connection: str, role: str, content: SkillContent, *, proposer: Actor, reason: Reason,
                  base: SkillRef | None, benchmark: Benchmark | None, expected_case: str,
                  made_with: MadeWith | None) -> dict[str, Any]:
    return {
        'op': SKILL, 'ws': ws, 'connection': connection, 'role': role,
        # (any version number: the writer reads the content alone, and the store numbers the version)
        'record': Skill(role, 1, content).to_record(),
        'proposer': actor_of(proposer),
        'reason': {'run_id': reason.run_id, 'failure': reason.failure, 'comment': reason.comment},
        'base': None if base is None else {'connection': base.connection, 'version': base.version},
        'benchmark': None if benchmark is None else {'before': benchmark.before, 'after': benchmark.after},
        'expected_case': expected_case,
        'made_with': None if made_with is None else {'model': made_with.model, 'prompt': made_with.prompt},
    }


def lesson_request(ws: str, scope: Scope, memory: MemoryInput, *, run: RunContext,
                   review_texts: Sequence[str]) -> dict[str, Any]:
    if scope.kind != 'role':
        raise ProposalRefused("the proposal writer writes a role's lessons only")
    provenance = memory.provenance
    if provenance.person:
        raise AgentMemoryError("an agent's provenance is its run or a review comment, never a person")
    return {
        'op': LESSON, 'ws': ws, 'scope': {'connection': scope.connection, 'role': scope.role},
        'memory': {'subject': memory.subject, 'kind': memory.kind, 'statement': memory.statement,
                   'provenance': {'run_id': provenance.run_id, 'comment_url': provenance.comment_url,
                                  'task_id': provenance.task_id},
                   'confidence': memory.confidence,
                   'review_by': memory.review_by.isoformat() if memory.review_by else '',
                   'feedback_ids': list(memory.feedback_ids)},
        'run': {'agent_id': actor_of(run.agent)['id'], 'connection': run.agent.connection, 'run_id': run.run_id,
                'role': run.role},
        'review_texts': list(review_texts),
    }


def repo_memory_request(ws: str, connection: str, entries: Sequence[RepositoryEntry], *, run_id: str, step: str,
                        commit: str, review_hashes: Sequence[str] = ()) -> dict[str, Any]:
    return {'op': REPO_MEMORY, 'ws': ws, 'connection': connection,
            'entries': [{'subject': entry.subject, 'statement': entry.statement} for entry in entries],
            'run_id': run_id, 'step': step, 'commit': commit, 'review_hashes': list(review_hashes)}


def benchmark_request(ws: str, connection: str, role: str, version: int, run: BenchmarkRun,
                      comment: str) -> dict[str, Any]:
    return {'op': BENCHMARK, 'ws': ws, 'connection': connection, 'role': role, 'version': version,
            'run': run.to_json(), 'comment': comment}


def saved_of(saved: RepositorySaved) -> dict[str, Any]:
    return {'memory_id': saved.memory_id, 'version': saved.version, 'subject': saved.subject,
            'outcome': saved.outcome}


def saved_from(found: Mapping[str, Any]) -> list[RepositorySaved]:
    """A ``repo_memory`` answer's entries, as the store answers them (``ProposalWriterFailed`` off this shape)."""
    saved = found.get('saved')
    if not isinstance(saved, list):
        raise ProposalWriterFailed('the proposal writer answered no repository memory')
    built = []
    for item in saved:
        if not isinstance(item, Mapping):
            raise ProposalWriterFailed('the proposal writer answered no repository memory')
        version = item.get('version')
        if isinstance(version, bool) or not isinstance(version, int) or not all(
                isinstance(item.get(name), str) for name in ('memory_id', 'subject', 'outcome')):
            raise ProposalWriterFailed('the proposal writer answered no repository memory')
        built.append(RepositorySaved(str(item['memory_id']), version, str(item['subject']), str(item['outcome'])))
    return built


def run_of(ws: str, run_id: str, connection: str, status: str, started_at: str, ended_at: str) -> dict[str, str]:
    """The run's fields a scorecard row keeps (scorecard.py ``_version_row`` and ``write``), on the wire."""
    return {'ws': ws, 'run_id': run_id, 'connection': connection, 'status': status, 'started_at': started_at,
            'ended_at': ended_at}


def line_of(line: ScoreLine) -> dict[str, Any]:
    return {'role': line.role, 'version': line.version, 'cost_usd': str(line.cost_usd),
            **{name: int(getattr(line, name)) for name in SCORE_COUNTS}}


def refusal(exc: Exception) -> dict[str, Any]:
    """A refusal's answer: its class by name, its words (bounded)."""
    return {'ok': False, 'error': {'type': type(exc).__name__, 'message': str(exc)[:1000]}}


def raise_refusal(answer: Mapping[str, Any]) -> None:
    """Raise the refusal ``answer`` names as its own class; ``ProposalWriterFailed`` for an answer off this shape."""
    error = answer.get('error')
    if not isinstance(error, Mapping):
        raise ProposalWriterFailed('the proposal writer answered off its shape')
    cls = REFUSALS.get(str(error.get('type')))
    if cls is None:
        raise ProposalWriterFailed('the proposal writer answered an unknown refusal')
    raise cls(str(error.get('message') or 'refused')[:1000])

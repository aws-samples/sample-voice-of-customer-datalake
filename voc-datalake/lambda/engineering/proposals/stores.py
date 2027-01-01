"""The runtime's side of the proposal writer (8.00.00, G155): the three stores the learning loop uses, their reads
direct and their writes asked of voc-engineering-proposals.

``ProposingSkillStore``, ``ProposingMemoryStore`` and ``ProposingScorecardStore`` are the stores, each with its
learning writes sent through ``ProposalWriter`` (the skill store's two: a coach's proposal, and since stream A4 the
platform's benchmark record; the memory store's two: a role's lesson, and since 8.00.00 a flow's memory write of
scope ``repo``) (a synchronous invoke of the writer, or, with no function named, the
writer's own ``answer`` on this process's client: a local run, the tests). A refusal comes back as the class the store
raises, so the loop, the coach and the cross-run pass catch it as before; what the writer wrote is read back with the
runtime's own reads (``GetItem`` and ``Query`` on those partitions), so each answers the value the store answers.
"""
from __future__ import annotations

import os
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import cache
from typing import Any, Final, Unpack

from botocore.exceptions import BotoCoreError, ClientError

from engineering.agent_memory.model import MemoryInput, RunContext, Scope
from engineering.agent_memory.repository import RepositoryEntry, RepositorySaved
from engineering.agent_memory.store import AgentMemoryError, AgentMemoryStore, Learned
from engineering.knowledge.notes import CitationRules
from engineering.knowledge.store import Actor
from engineering.learning.retrospective import RunRecord, ScoreLine
from engineering.learning.scorecard import ScorecardStore
from engineering.proposals import wire
from engineering.proposals.writer import answer
from engineering.skills.model import BenchmarkRun, Reason, SkillContent
from engineering.skills.store import (
    PlatformStep,
    ProposalOptions,
    Proposed,
    SkillForbidden,
    SkillRef,
    SkillStore,
    SkillVersion,
)
from shared.aws import invoke_json
from shared.engineering_scope import scoped_request

#: How the writer is asked: a request in, its answer out.
Send = Callable[[Mapping[str, Any]], Mapping[str, Any]]
#: The variable naming voc-engineering-proposals on voc-engineering-runtime (lib/stacks/engineering-proposals.ts).
FUNCTION_ENV: Final = 'ENGINEERING_PROPOSALS_FUNCTION'
#: How long the runtime waits for the writer's answer: past the writer's own 30-second limit.
READ_TIMEOUT_SECONDS: Final = 40


@dataclass(frozen=True)
class ProposalWriter:
    """The writer, asked: its answer when it wrote, else the refusal it names raised as its own class."""

    send: Send

    def __call__(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        found = self.send(request)
        if found.get('ok') is not True:
            wire.raise_refusal(found)
        return found


def invoke_sender(lambda_client: Any, function_name: str) -> Send:
    """The writer asked by a synchronous invoke of ``function_name`` (the client should not retry by itself: a write
    retried after a dropped answer would be refused as made already, or counted once, never twice)."""

    def send(request: Mapping[str, Any]) -> Mapping[str, Any]:
        try:
            payload = invoke_json(lambda_client, function_name, scoped_request(request))
        except (ClientError, BotoCoreError, ValueError, KeyError, OSError) as exc:
            # (an invoke, a read or a decode failed: the write's outcome is unknown)
            raise wire.ProposalWriterFailed('the proposal writer could not be asked') from exc
        if payload is None:
            raise wire.ProposalWriterFailed('the proposal writer failed (see its log)')
        return payload

    return send


def local_sender(client: Any, table: str) -> Send:
    """The writer's own ``answer`` on this process's client, in the current scope (no function named: a local run)."""
    return lambda request: answer(request, client, table)


@cache
def _lambda_client() -> Any:
    """The Lambda client the writer is asked with (built once per container): it waits ``READ_TIMEOUT_SECONDS``,
    past the writer's own limit, and never retries by itself."""
    import boto3
    from botocore.config import Config
    return boto3.client('lambda', config=Config(read_timeout=READ_TIMEOUT_SECONDS, connect_timeout=5,
                                                retries={'total_max_attempts': 1}))


def proposal_writer(client: Any, table: str) -> ProposalWriter:
    """The learning loop's writer: voc-engineering-proposals, by the name ``FUNCTION_ENV`` holds (the stack sets it on
    voc-engineering-runtime); with none (a local run, the tests), the writer's own code on ``client``."""
    function = os.environ.get(FUNCTION_ENV, '')
    return ProposalWriter(invoke_sender(_lambda_client(), function) if function else local_sender(client, table))


@dataclass(frozen=True, kw_only=True)
class ProposingSkillStore(SkillStore):
    """The skills store, an agent's proposal and the platform's benchmark record written by the writer (a person's
    never: the Agents API's)."""

    writer: ProposalWriter = field(compare=False)

    def propose_version(self, ws: str, connection: str, role: str, content: SkillContent, *, proposer: Actor,
                        reason: Reason, base: SkillRef | None, **options: Unpack[ProposalOptions]) -> Proposed:
        if proposer.kind != 'agent':
            raise SkillForbidden("the runtime proposes a coach's version only: a person's is the Agents API's")
        if options.get('template_version', 0):
            raise SkillForbidden('only a person adopts a template: the coach proposes its own versions')
        number = self.writer(wire.skill_request(
            ws, connection, role, content, proposer=proposer, reason=reason, base=base,
            benchmark=options.get('benchmark'), expected_case=options.get('expected_case', ''),
            made_with=options.get('made_with'))).get('version')
        if isinstance(number, bool) or not isinstance(number, int):
            raise wire.ProposalWriterFailed('the proposal writer answered no version')
        row = self.version(ws, connection, role, number)
        return Proposed(row, self._announce(ws, 'proposed', row, base))

    def record_benchmark(self, ws: str, connection: str, role: str, version: int, run: BenchmarkRun,
                         by: Actor | PlatformStep, comment: str = '') -> SkillVersion:
        """(8.00.00, stream A4) The platform's benchmark step's record, written by the writer (this role only reads a
        skill's rows, and may not put in its history partition); a person's record is the Agents API's."""
        if not isinstance(by, PlatformStep):
            raise SkillForbidden("the runtime records the platform's benchmark step only: a person's is the Agents API's")
        self.writer(wire.benchmark_request(ws, connection, role, version, run, comment))
        return self.version(ws, connection, role, version)


@dataclass(frozen=True, kw_only=True)
class ProposingMemoryStore(AgentMemoryStore):
    """The agent memory store, a role's lesson and (8.00.00) a run's repository memory written by the writer (no other
    memory is written by the runtime)."""

    writer: ProposalWriter = field(compare=False)

    def learn_agent_memory(self, ws: str, scope: Scope, memory: MemoryInput, *, run: RunContext,
                           review_texts: Iterable[str], rules: CitationRules | None = None) -> Learned:
        if rules is not None:
            raise AgentMemoryError("the runtime learns a run's lessons only, never a review comment's")
        found = self.writer(wire.lesson_request(ws, scope, memory, run=run, review_texts=tuple(review_texts)))
        memory_id, confirmed = found.get('memory_id'), found.get('confirmed')
        if not isinstance(memory_id, str) or not memory_id or not isinstance(confirmed, bool):
            raise wire.ProposalWriterFailed('the proposal writer answered no memory')
        head = self._head(ws, scope, memory_id)
        return Learned(head, confirmed, self._proposal(ws, head) if confirmed else None)

    def remember_repository(self, ws: str, connection: str, entries: Sequence[RepositoryEntry], *, run_id: str,
                            step: str, commit: str, review_hashes: Sequence[str] = ()) -> list[RepositorySaved]:
        if not entries:
            return []
        return wire.saved_from(self.writer(wire.repo_memory_request(ws, connection, entries, run_id=run_id, step=step,
                                                                    commit=commit, review_hashes=review_hashes)))


def _written(found: Mapping[str, Any]) -> bool:
    written = found.get('written')
    if not isinstance(written, bool):
        raise wire.ProposalWriterFailed('the proposal writer answered no outcome')
    return written


@dataclass(frozen=True, kw_only=True)
class ProposingScorecardStore(ScorecardStore):
    """The scorecards' store, its two create-only writes made by the writer."""

    writer: ProposalWriter = field(compare=False)

    @staticmethod
    def _run(run: RunRecord) -> dict[str, str]:
        return wire.run_of(run.ws, run.run_id, run.connection, run.status, run.started_at, run.ended_at)

    def write(self, run: RunRecord, line: ScoreLine) -> bool:
        return _written(self.writer({'op': wire.SCORECARD, 'ws': run.ws, 'run': self._run(run),
                                     'line': wire.line_of(line)}))

    def write_human(self, run: RunRecord, role: str, version: str, read_at: str, *, changes_requested: int,
                    people_commits_after_merge: int, reverted: bool) -> bool:
        return _written(self.writer({
            'op': wire.SCORECARD_HUMAN, 'ws': run.ws, 'run': self._run(run), 'role': role, 'version': version,
            'read_at': read_at, 'changes_requested': changes_requested,
            'people_commits_after_merge': people_commits_after_merge, 'reverted': reverted}))

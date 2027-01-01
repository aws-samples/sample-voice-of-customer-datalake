"""voc-engineering-proposals' one function (8.00.00, G155): a learning loop's write, made with the stores' own code.

The engineering runtime holds no write on the skills' (``WS#<ws>#SKILL#…``), the roles' lessons'
(``WS#<ws>#AMEM#ROLE#…``), the scorecards' (``WS#<ws>#SCORE#…``), (8.00.00) the repositories' memories
(``WS#<ws>#AMEM#REPO#…``) or (the PR #606 review, cdk-04) the repositories' knowledge drafts (``WS#<ws>#REPO#…``:
proposals/knowledge_writes.py) partitions: it asks this writer, which takes only the operations of ``wire.OPS`` and makes
each with the store's own method, so every check the store runs runs here, on the writer's side of the boundary. What
the writer adds:

- the request's workspace is the scope the invocation runs in (shared/engineering_scope.py), so a run in one workspace
  never writes another's rows (D8), and that workspace is open (engineering/workspace_fence.py, the writers' fence:
  nothing is written in a workspace being deleted);
- the proposer, or the lesson's agent, is an agent (never a person: a person's writes are the Agents API's), and the
  coach of the run the request names (``coach-<run>``), so a request cannot speak as another run's coach;
- a lesson is a role's (never a repository's or a person's memory);
- (8.00.00 review) a skill proposal, a lesson and a scorecard row name a run of this workspace that started on the
  connection the request names in every part (the proposer's, a connection's base, the lesson's scope and agent, the
  scorecard's run), read from the run's own ``META`` row as a repository memory's is;
- (8.00.00) a repository memory is the request's connection's, written as the run's step (the store's
  ``engineering-run-<run>`` author, a run id the runtime's own check takes), never a person's or a role's memory; and
  (the owner's decision of 2026-12-26) the run is the request's workspace's and started on that connection, read from
  its own ``META`` row (its ``run_id`` and ``connection`` alone) before anything is written;
- (8.00.00, stream A4) a benchmark record is the platform's benchmark step's (``PlatformStep``), never a person's or
  an agent's: the store's own checks hold it to a coach's proposed version, measured once, on its expected case.

What the writes are, in the stores' code: a skill proposal's version row and its ``RUN#`` guard, both create-only, and
the version counter's ``ADD`` (``versions`` on ``HEAD`` alone: IAM holds that update to that attribute too); never an
accepted version written over, never ``HEAD.current_version`` (an administrator's accept, through the Agents API); a
lesson's draft (its head, version and confirmation rows, create-only) or a confirmation (a create-only row and the
head's ``ADD confirmations``, never its status or statement); a scorecard's or a human edits' row, create-only; a
repository memory's new memory or next version (create-only rows, and the head's update on the revision it was read
at); a coach's version's benchmark (``benchmark_run`` and ``benchmark_gate`` set once on its row, and its create-only
``benchmarked`` row in the skill's history partition, ``WS#<ws>#AUDIT#engineering#skill#…``, of which this function's
role is the named writer beside the Agents API's). Nothing is ever deleted.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any, Final

from engineering.agent_memory.store import AgentMemoryStore
from engineering.coach.proposer import COACH_KIND
from engineering.connectors.identity import current_ws
from engineering.learning.retrospective import RunRecord
from engineering.learning.scorecard import ScorecardStore
from engineering.proposals.knowledge_writes import KNOWLEDGE_WRITES, run_connection
from engineering.proposals.wire import (
    BENCHMARK,
    LESSON,
    OPS,
    REFUSALS,
    REPO_MEMORY,
    SCORECARD,
    SCORECARD_HUMAN,
    SKILL,
    ProposalRefused,
    benchmark_arguments,
    lesson_arguments,
    part,
    refusal,
    repo_memory_arguments,
    saved_of,
    score_line,
    skill_arguments,
    text,
    whole,
)
from engineering.runtime.interface import RuntimeRefused, check_run_id
from engineering.skills.store import PlatformStep, SkillStore
from engineering.workspace_fence import NOT_ACTIVE_MESSAGE, workspace_open


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _coach_of(run_id: str) -> str:
    return f'{COACH_KIND}-{run_id}'


def _require_run_on(client: Any, table: str, ws: str, run_id: str, *connections: str) -> None:
    """(8.00.00 review) The run a write names is this workspace's and started on the connection every part of the
    request names (``connections``), read from its own ``META`` row (``run_connection``) before anything is written:
    a request cannot write as a run that never was, or for another repository than its run's."""
    try:
        check_run_id(run_id)
    except RuntimeRefused as exc:
        raise ProposalRefused("a learning write names its run by its id") from exc
    found = run_connection(client, table, ws, run_id)
    if not found or any(connection != found for connection in connections):
        raise ProposalRefused("a learning write is a run of this workspace's, for the connection that run started on")


def _skill(request: Mapping[str, Any], client: Any, table: str, now: Callable[[], datetime]) -> dict[str, Any]:
    args = skill_arguments(request)
    if not args['reason'].run_id or args['proposer'].id != _coach_of(args['reason'].run_id):
        raise ProposalRefused("a proposal is the coach's of the run it names")
    base = args['base']
    _require_run_on(client, table, text(request, 'ws'), args['reason'].run_id, args['connection'],
                    args['proposer'].connection, *(() if base is None or not base.connection else (base.connection,)))
    proposed = SkillStore(client, table, now=now).propose_version(text(request, 'ws'), **args)
    return {'ok': True, 'version': proposed.version.version}


def _lesson(request: Mapping[str, Any], client: Any, table: str, now: Callable[[], datetime]) -> dict[str, Any]:
    args = lesson_arguments(request)
    run = args['run']
    if run.agent.id != _coach_of(run.run_id):
        raise ProposalRefused("a lesson is learned by the coach of the run it names")
    _require_run_on(client, table, text(request, 'ws'), run.run_id, args['scope'].connection, run.agent.connection)
    # A role's lessons only: no person memory is learned here, so no user is looked up.
    store = AgentMemoryStore(client, table, is_user=lambda _user: False, now=now)
    learned = store.learn_agent_memory(text(request, 'ws'), args['scope'], args['memory'], run=run,
                                       review_texts=args['review_texts'])
    return {'ok': True, 'memory_id': learned.memory.memory_id, 'confirmed': learned.confirmed}


def _run(request: Mapping[str, Any]) -> RunRecord:
    run = part(request, 'run')
    if text(run, 'ws') != text(request, 'ws'):
        raise ProposalRefused("a scorecard row is of the request's workspace")
    return RunRecord(ws=text(run, 'ws'), run_id=text(run, 'run_id'), connection=text(run, 'connection'),
                     status=text(run, 'status'), started_at=text(run, 'started_at'),
                     ended_at=text(run, 'ended_at'), tasks=(), history={}, agents=())


def _checked_run(request: Mapping[str, Any], client: Any, table: str) -> RunRecord:
    """The scorecard's run, once its own row says it is this workspace's and on the connection named (its status and
    times are the runtime's record of it: this role reads no more of the row)."""
    run = _run(request)
    _require_run_on(client, table, run.ws, run.run_id, run.connection)
    return run


def _scorecard(request: Mapping[str, Any], client: Any, table: str, now: Callable[[], datetime]) -> dict[str, Any]:
    written = ScorecardStore(client, table, now=now).write(_checked_run(request, client, table), score_line(request))
    return {'ok': True, 'written': written}


def _scorecard_human(request: Mapping[str, Any], client: Any, table: str,
                     now: Callable[[], datetime]) -> dict[str, Any]:
    reverted = request.get('reverted')
    if not isinstance(reverted, bool):
        raise ProposalRefused('reverted is true or false')
    written = ScorecardStore(client, table, now=now).write_human(
        _checked_run(request, client, table), text(request, 'role', empty=False), text(request, 'version', empty=False),
        text(request, 'read_at', empty=False), changes_requested=whole(request, 'changes_requested'),
        people_commits_after_merge=whole(request, 'people_commits_after_merge'), reverted=reverted)
    return {'ok': True, 'written': written}


def _repo_memory(request: Mapping[str, Any], client: Any, table: str,
                 now: Callable[[], datetime]) -> dict[str, Any]:
    args = repo_memory_arguments(request)
    try:
        check_run_id(args['run_id'])
    except RuntimeRefused as exc:
        raise ProposalRefused("a repository memory is written as a run's step, by its run id") from exc
    # (the owner's decision of 2026-12-26) The run is this workspace's and started on the request's connection, read
    # from its own row before anything is written: a request cannot write one repository's memory as another
    # repository's run.
    if run_connection(client, table, text(request, 'ws'), args['run_id']) != args['connection']:
        raise ProposalRefused("a repository memory is written by a run of that connection")
    # A repository's memories only: no person memory is written here, so no user is looked up.
    store = AgentMemoryStore(client, table, is_user=lambda _user: False, now=now)
    saved = store.remember_repository(text(request, 'ws'), args['connection'], args['entries'],
                                      run_id=args['run_id'], step=args['step'], commit=args['commit'],
                                      review_hashes=args['review_hashes'])
    return {'ok': True, 'saved': [saved_of(item) for item in saved]}


def _benchmark(request: Mapping[str, Any], client: Any, table: str, now: Callable[[], datetime]) -> dict[str, Any]:
    """(8.00.00, stream A4) The platform's benchmark record of a coach's version: always as ``PlatformStep``, so no
    request records a person's or an agent's verdict; the store refuses a person's version, one not proposed, one
    measured already, and a run on another case than the version's expected one (its run was checked when the coach
    proposed it, ``_skill``)."""
    args = benchmark_arguments(request)
    recorded = SkillStore(client, table, now=now).record_benchmark(text(request, 'ws'), by=PlatformStep(), **args)
    return {'ok': True, 'version': recorded.version}


#: Each operation's write (test_writer.py holds its keys equal to ``wire.OPS``).
WRITES: Final[Mapping[str, Callable[[Mapping[str, Any], Any, str, Callable[[], datetime]], dict[str, Any]]]] = {
    SKILL: _skill, LESSON: _lesson, SCORECARD: _scorecard, SCORECARD_HUMAN: _scorecard_human,
    REPO_MEMORY: _repo_memory, **KNOWLEDGE_WRITES, BENCHMARK: _benchmark,
}


def answer(request: Mapping[str, Any], client: Any, table: str,
           now: Callable[[], datetime] = _utc_now) -> dict[str, Any]:
    """``request``'s write, in the current scope, and what came of it: ``{"ok": true, ...}``, or a store's refusal
    (``wire.refusal``). Anything else (DynamoDB out of reach) raises: the caller's invoke reads it as a failure."""
    try:
        write = WRITES.get(text(request, 'op'))
        if write is None:
            raise ProposalRefused(f'the proposal writer makes {", ".join(OPS)} only')
        if text(request, 'ws', empty=False) != current_ws():
            raise ProposalRefused("a write is of the scope its invocation runs in")
        if not workspace_open():   # (W7d: the engineering writers' fence; a failed read raises, fail closed)
            raise ProposalRefused(NOT_ACTIVE_MESSAGE)
        return write(request, client, table, now)
    except tuple(REFUSALS.values()) as refused:
        return refusal(refused)

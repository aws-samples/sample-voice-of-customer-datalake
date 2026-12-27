"""The learning loop: an ended run's retrospective, written down, and its failures taken to the coach and to memory.

Two steps, each its own invocation of voc-engineering-runtime (``runtime/handler.py``'s ``retrospective`` action),
so no model call ever runs inside a run's end:

1. ``LearningLoop.retrospective(ws, run_id)`` (handed on once the ended run has no live agent): reads the run's
   record (``records.py``), builds its retrospective (``retrospective.py``), writes a scorecard row per skill
   version (``scorecard.py``, create-only) and the failures it takes to the coach (at most ``MAX_COACHED``, the
   first per role and failure kind), each by its key (``<task>#<attempt>#<how>``), once, in a create-only
   ``RETRO#coach`` row of the run's partition: a later retrospective of the same run reads that row back, so the
   bound of three per run holds whatever runs twice. It answers the keys for the caller to hand one by one to step
   2. A run that has not ended, or one with no connection (it launched no agent), is left alone.
2. ``LearningLoop.learn_from(ws, run_id, key)``: the same retrospective read again (the run has ended: its record
   no longer moves), the failure with that key (one the ``RETRO#coach`` row names, else refused), then:

   - its claim, a create-only ``LEARN#<key>`` row in the run's partition (who: the retrospective; when): a second
     invocation for the same failure (a duplicate asynchronous delivery, a second start) finds it and stops before
     anything else is written or asked, so each failure gets one lesson and costs at most one Converse call, ever;
   - one lesson draft in agent memory at the failed role's scope for the run's connection
     (``AgentMemoryStore.learn_agent_memory``: always a draft, for an administrator to approve), learned by the
     run's coach (``coach-<run>``, an agent of the run's connection) with the run and the task as its provenance: a
     line made by rule for the way the attempt failed, with no model or task text, so the same lesson from another
     run confirms it rather than adding one. It is written before the coach's call, so the call's outcome never
     takes it away. The coach's why is not drafted: the proposed version's reason holds it, and model-written
     drafts must not fill a role's scope (``MAX_PER_SCOPE``) ahead of an administrator's own memories;
   - the coach (``Coach.propose_for``: its own guard, once per run, role and failure kind, the ``RUN#`` row; a role
     with no skill yet, a refused answer or a guard already spent is an outcome, not an error), with the
     deployment's benchmark case ids; skipped when the deployment names none. The call is bounded to end well
     inside this invocation's limit (``coach/model.py``: a 200 s read timeout, one attempt, an 8,000-token cap);
     one that runs past its timeout or fails is recorded as ``timed_out`` or ``failed`` and not retried;
   - what came of it, a create-only ``LEARNED#<key>`` row beside the claim (the proposed version, the memory, or
     why not: D1, D4).

The coach's ``skill.proposed`` announcement is returned in the outcome for the caller to publish: voc-engineering-
runtime's role speaks on the bus only as the supervisor, so (8.00.00) the runtime says it with the coach role's own
session and source (``runtime/coach_voice.py``), after the proposal's transaction; the proposal is in the skills
store's history whatever comes of that.

Since 7.50.00 this is **Learn**, every flow's built-in last step, configured by the run's flow (``settings``:
``flow/settings.py``, the flow's ``learn``): on a run's end (done, failed, stopped), and on a run left at a person past
``after_needs_human_hours`` (``at_a_person``: the supervisor's sweep); off with ``learn.enabled: false`` (no scorecard,
no lesson, no coach); the failures it takes to the coach only of its ``roles`` when the flow names them. The coach
reads the failed attempt's transcript (``transcripts``: the agent's ``_transcripts/`` chunks, redacted when written,
cut to the evidence's bounds here, and fenced as data in the coach's prompt), and its calls count in the run's spend,
within ``learn.budget_share`` of the run's cost cap (``budget``: learning/budget.py); a proposal still needs the
benchmark gate and an administrator's accept (skills/store.py).

Since 8.00.00 people's reactions to the run's pull request are failures too (``reaction_failures.py``), inside the same
choice; one read after the ``RETRO#coach`` row (the usual case) never changes it: it is carried to the next run of that
role on the connection, whose own choice weighs it (``carry_reactions``, ``late_reactions.py``).

Since 8.00.00 a flow's learning loop and memory write steps run Learn mid-run too (``learn_at_step``, run by
``runtime/flow_steps.py``): each takes its share of the run's one choice of three (``steps.py``: ``RETRO#step#<step>``),
drafts its lessons at once (``LESSON#<key>``, once, which every later ``learn_from`` of the failure reuses), and its
failures' coach calls are ``learn_from``'s, taken while the run is still under way. The end weighs only the failures no
step weighed, within what the steps left, and its ``RETRO#coach`` names every key the run took, the steps' first.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any, Final

from botocore.exceptions import ClientError, ReadTimeoutError

from engineering.agent_memory.model import (
    MAX_STATEMENT,
    AgentMemoryError,
    MemoryInput,
    Provenance,
    RunContext,
    Scope,
)
from engineering.agent_memory.store import AgentMemoryStore
from engineering.coach.failure import MAX_EVIDENCE, MAX_EXCERPT, MAX_EXCERPTS, CoachError, Evidence, Failure
from engineering.coach.model import READ_TIMEOUT_SECONDS
from engineering.coach.proposer import Coach, coach_actor
from engineering.flow.settings import LearnSettings
from engineering.flow.step_memory import Lesson
from engineering.learning.late_reactions import LateKey, LateReactions, carried, carried_evidence, parse_late_key
from engineering.learning.reaction_failures import verdict, with_reaction_failures, writer_failures
from engineering.learning.reactions import Recorded
from engineering.learning.records import RunRecordReader
from engineering.learning.retrospective import (
    FailedAttempt,
    HostReactions,
    Retrospective,
    build_retrospective,
    coach_attempt,
    evidence,
    no_host_reactions,
    pick_to_coach,
    run_attempts,
)
from engineering.learning.scorecard import WRITER, ScorecardError, ScorecardStore
from engineering.learning.steps import (
    StepChoice,
    StepChoices,
    read_choices,
    read_lesson,
    weighed_keys,
    write_choice,
    write_lesson,
)
from engineering.rows import get_row, run_pk
from engineering.runtime.runs import ENDED
from engineering.skills.model import SkillError
from shared.aws import is_conditional_check_failure
from shared.logging import logger

#: How a coach's call that ended in error is recorded (the ``LEARNED#`` row's ``coach``, first word): it ran past
#: its read timeout, or it failed otherwise. Neither is retried.
COACH_TIMED_OUT: Final = 'timed_out'
COACH_FAILED: Final = 'failed'
#: The run's row naming the failures its retrospective takes to the coach, written once.
CHOSEN_SK: Final = 'RETRO#coach'
#: A learned lesson's confidence: the memory layer's floor for an automated write (it is a draft either way).
LESSON_CONFIDENCE: Final = 0.8
#: A run waiting at a person (runtime/runs.py): Learn's sweep takes one left there past its flow's hours.
NEEDS_HUMAN: Final = 'needs_human'
#: The transcript excerpts the coach reads of a failed attempt, at most, and each one's characters.
TRANSCRIPT_EXCERPTS: Final = 8
TRANSCRIPT_EXCERPT: Final = 1_500


def _default_settings(_run_id: str) -> LearnSettings:
    return LearnSettings()


def _no_transcripts(_run: Any, _failure: FailedAttempt) -> tuple[str, ...]:
    return ()


def _no_read(_ws: str, _run_id: str) -> Recorded | None:
    return None



def with_transcript(found: Evidence, excerpts: Sequence[str]) -> Evidence:
    """``found`` with the failed attempt's transcript excerpts (its last ones), cut to the evidence's bounds."""
    room = MAX_EVIDENCE - sum(map(len, (found.task, *found.conversation, *found.outputs, *found.comments)))
    kept: list[str] = []
    for excerpt in excerpts[-min(TRANSCRIPT_EXCERPTS, MAX_EXCERPTS):]:
        text = excerpt[:min(TRANSCRIPT_EXCERPT, MAX_EXCERPT)]
        if not text or len(text) > room:
            break
        kept.append(text)
        room -= len(text)
    return replace(found, conversation=(*found.conversation, *kept)) if kept else found


#: What a rule-made lesson says, per way an attempt failed (no model text, no task text: a run repeating it confirms
#: the same memory instead of adding one).
RULE_LESSONS: Final = {
    'no_go': 'A {role} change got a NO-GO from the quality gate before it reached a pull request.',
    'failed': 'A {role} attempt ended failed on its task.',
    'crashed': 'A {role} attempt crashed and the supervisor re-posted its task.',
    'timed_out': 'A {role} attempt stopped answering or let its lease run out, and its task was re-posted.',
    'pr_rejected': 'People closed a pull request carrying {role} work without merging it, or reverted its merge.',
    'heavy_edit': 'People changed most of the files of a merged pull request carrying {role} work soon after.',
}


@dataclass(frozen=True)
class Summary:
    """What a retrospective did: the scorecard rows written (and those written already), and the failures."""

    run_id: str
    scorecards_written: int
    scorecards_kept: int
    failure_count: int
    to_coach: tuple[str, ...]
    skipped: str = ''


@dataclass(frozen=True)
class Learned:
    """What came of one failure: the version the coach proposed (or why not), the lesson drafted (or why not), and
    the announcement for the caller to publish (``None`` when nothing was proposed)."""

    key: str
    proposed_version: int = 0
    #: ``proposed``, or why the coach proposed nothing.
    coach: str = ''
    #: The rule's lesson: its memory, and ``drafted``, ``confirmed`` (the same lesson was there already) or why it
    #: was not kept.
    memory_id: str = ''
    lesson: str = ''
    announcement: dict[str, Any] | None = None
    skipped: str = ''
    #: (8.00.00) The role whose version the coach proposed ('' when none): the benchmark step measures it.
    role: str = ''


@dataclass(frozen=True)
class StepLearned:
    """(8.00.00) What a flow's learning step did: the failures it took (their coach's calls for the caller to hand
    on), each one's lesson, or why it took none."""

    step: str
    keys: tuple[str, ...] = ()
    lessons: tuple[Lesson, ...] = ()
    skipped: str = ''


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _connection_or_none(retro: Retrospective, at_a_person: bool = False, *, mid_run: bool = False) -> str:
    """Why the run is not one Learn takes now ('' when it is): an ended run (or one left at a person, for the sweep),
    or (8.00.00, ``mid_run``) one under way, for a flow's learning step; either way one with a connection."""
    if not mid_run and retro.run.status not in ENDED and not (at_a_person and retro.run.status == NEEDS_HUMAN):
        return 'the run has not ended'
    if not retro.run.connection:
        return 'the run has no connection (it launched no agent)'
    return ''


@dataclass(frozen=True)
class LearningLoop:
    reader: RunRecordReader
    scorecards: ScorecardStore
    memory: AgentMemoryStore
    #: The coach, built when a failure is taken to it (the Bedrock adapter is made only then).
    coach: Callable[[], Coach]
    #: The deployment's benchmark case ids (the coach names one its version should gain on); empty: no coach call.
    cases: Sequence[str]
    reactions: HostReactions = no_host_reactions
    now: Callable[[], datetime] = _utc_now
    #: The run's Learn settings (its flow's ``learn``), the failed attempt's transcript excerpts, Learn's budget
    #: (None: unbounded) and the coach for the run (its model and its metering; None: ``coach``).
    settings: Callable[[str], LearnSettings] = _default_settings
    transcripts: Callable[[Any, FailedAttempt], tuple[str, ...]] = _no_transcripts
    budget: Any = None
    coach_for: Callable[[str, LearnSettings], Coach] | None = None
    #: (8.00.00) The run's latest recorded reactions read (``reactions.ReactionsStore.latest``): a pull request people
    #: rejected or heavily edited is a failure of its own (``reaction_failures.py``). None wired: no such failure.
    latest_read: Callable[[str, str], Recorded | None] = _no_read

    def _retro(self, ws: str, run_id: str) -> Retrospective | None:
        record = self.reader.read(ws, run_id)
        return None if record is None else with_reaction_failures(
            build_retrospective(record, self.reactions), verdict(self.latest_read(ws, run_id)))

    def _late(self) -> LateReactions:
        return LateReactions(self.reader.client, self.reader.table, self.now)

    def _stored_keys(self, ws: str, run_id: str) -> tuple[str, ...] | None:
        """The keys the run's ``RETRO#coach`` row names; None when there is none yet."""
        row = get_row(self.reader.client, self.reader.table, {'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': CHOSEN_SK}})
        if row is None:
            return None
        return tuple(str(value.get('S', '')) for value in row.get('keys', {}).get('L', []) if isinstance(value, dict))

    def _put_once(self, ws: str, run_id: str, sk: str, extra: dict[str, Any]) -> bool:
        """A create-only row of the run's (``RETRO#``, ``LEARN#``, ``LEARNED#``); False when it exists."""
        item = {'pk': {'S': run_pk(ws, run_id)}, 'sk': {'S': sk}, 'kind': {'S': 'learning'},
                'by': {'S': WRITER}, 'at': {'S': self.now().isoformat()}, **extra}
        try:
            self.reader.client.put_item(TableName=self.reader.table, Item=item,
                                        ConditionExpression='attribute_not_exists(pk)')
        except ClientError as exc:
            if is_conditional_check_failure(exc):
                return False
            raise
        return True

    def _chosen(self, ws: str, run_id: str, retro: Retrospective, roles: Sequence[str] = ()) -> tuple[str, ...]:
        """The failures the run's retrospective takes to the coach (of Learn's ``roles`` when its flow names them),
        as its ``RETRO#coach`` row recorded them the first time (written now when there is none): its own and those
        carried to it (``late_reactions.py``), most severe first, the first per role and kind, at most three. Since
        8.00.00 the run's learning steps' keys first (``steps.py``): the end weighs only the failures no step weighed,
        never a role and kind a step took, within what the steps left of the three."""
        stored = self._stored_keys(ws, run_id)
        if stored is not None:
            return stored
        taken = read_choices(self.reader.client, self.reader.table, ws, run_id)
        fresh = self._pick(ws, run_id, retro, self._candidates(ws, retro, roles, taken), taken)
        keys = (*taken.keys, *(failure.key for failure in fresh))
        if self._put_once(ws, run_id, CHOSEN_SK, {'keys': {'L': [{'S': key} for key in keys]}}):
            return keys
        return self._stored_keys(ws, run_id) or ()

    def _candidates(self, ws: str, retro: Retrospective, roles: Sequence[str],
                    taken: StepChoices) -> list[FailedAttempt]:
        """What a choice weighs now: the retrospective's failures and the carried ones (one read), most severe first,
        of Learn's ``roles``, but those an earlier step of the run weighed."""
        pending = self._late().pending_failures(ws, retro.run)
        return [failure for failure in sorted((*retro.failures, *pending), key=FailedAttempt.order)
                if failure.key not in taken.weighed and (not roles or failure.attempt.role in roles)]

    def _pick(self, ws: str, run_id: str, retro: Retrospective, candidates: Sequence[FailedAttempt],
              taken: StepChoices) -> tuple[FailedAttempt, ...]:
        """The failures a choice takes of ``candidates``: the first per role and kind no earlier choice took, within the
        room the run's earlier choices left, a carried one claimed as it is taken (``late_reactions.py``)."""
        late = self._late()
        return pick_to_coach(
            candidates, take=lambda failure: not failure.origin or late.take(ws, retro.run.connection, failure, run_id),
            seen=taken.seen, most=taken.room)

    def carry_reactions(self, ws: str, run_id: str) -> int:
        """The run's latest read's reaction failures its ``RETRO#coach`` does not name, carried to the next run of their
        role (``late_reactions.py``); none before its retrospective, with Learn off or for a role it does not learn."""
        settings = self.settings(run_id)
        recorded = self.latest_read(ws, run_id) if settings.enabled else None
        chosen = None if recorded is None else self._stored_keys(ws, run_id)
        record = None if chosen is None else self.reader.read(ws, run_id)
        if recorded is None or chosen is None or record is None or not record.connection:
            return 0
        return sum(self._late().carry(ws, record.connection, run_id, failure, recorded.read_at)
                   for failure in writer_failures(record, verdict(recorded))
                   if failure.key not in chosen and (not settings.roles or failure.attempt.role in settings.roles))

    def _carried(self, ws: str, retro: Retrospective, key: LateKey) -> tuple[FailedAttempt | None, Evidence | None]:
        """A carried failure the run chose, with its evidence from the origin run (read only); (None, None) if gone."""
        stored = self._late().get(ws, retro.run.connection, key)
        failure = None if stored is None else carried(run_attempts(retro.run), stored)
        if stored is None or failure is None:
            return None, None
        return failure, carried_evidence(
            key, stored, retro.run.run_id, self.reader.read(ws, key.origin), self.reactions,
            lambda found, run, attempt: with_transcript(found, self.transcripts(run, attempt)))

    def retrospective(self, ws: str, run_id: str, *, at_a_person: bool = False) -> Summary:
        """Step 1: the scorecards written, the failures to coach named (once). ``at_a_person``: the sweep's, of a run
        left at a person (its record still as it stands)."""
        settings = self.settings(run_id)
        if not settings.enabled:
            return Summary(run_id, 0, 0, 0, (), skipped="Learn is off for this run's flow")
        retro = self._retro(ws, run_id)
        if retro is None:
            return Summary(run_id, 0, 0, 0, (), skipped='no such run')
        skipped = _connection_or_none(retro, at_a_person)
        if skipped:
            return Summary(run_id, 0, 0, retro.failure_count, (), skipped=skipped)
        written = kept = 0
        for line in retro.scorecards:
            try:
                fresh = self.scorecards.write(retro.run, line)
            except ScorecardError as error:
                logger.warning('learning: a scorecard row was not written',
                               extra={'run_id': run_id, 'role': line.role, 'reason': str(error)})
                continue
            written, kept = written + fresh, kept + (not fresh)
        if retro.unattributed_no_go:
            logger.info('learning: NO-GOs with no judged task', extra={'run_id': run_id,
                                                                        'count': retro.unattributed_no_go})
        chosen = self._chosen(ws, run_id, retro, settings.roles)
        try:
            # A read recorded while this run's failures were chosen is carried, not lost (late_reactions.py).
            self.carry_reactions(ws, run_id)
        except Exception:
            logger.exception('learning: a late reaction was not carried', extra={'run_id': run_id})
        return Summary(run_id, written, kept, retro.failure_count, chosen)

    def learn_from(self, ws: str, run_id: str, key: str, *, at_a_person: bool = False) -> Learned:
        """Step 2: one failure the retrospective chose, to memory and to the coach, once. (8.00.00) Or one a flow's
        learning step chose (``learn_at_step``), while the run is still under way: its lesson drafted at the step
        already (``LESSON#``), the coach asked here."""
        settings = self.settings(run_id)
        if not settings.enabled:
            return Learned(key, skipped="Learn is off for this run's flow")
        retro = self._retro(ws, run_id)
        at_step = key in read_choices(self.reader.client, self.reader.table, ws, run_id).keys
        skipped = 'no such run' if retro is None else _connection_or_none(retro, at_a_person, mid_run=at_step)
        if retro is None or skipped:
            return Learned(key, skipped=skipped)
        chosen = (key,) if at_step else self._chosen(ws, run_id, retro, settings.roles)
        failure, found = self._failure(ws, retro, key) if key in chosen else (None, None)
        if failure is None:
            return Learned(key, skipped='not a failure this run\'s retrospective takes to the coach')
        if not self._put_once(ws, run_id, f'LEARN#{key}', {}):
            return Learned(key, skipped='this failure was taken to the coach already')
        if found is None:
            found = with_transcript(evidence(failure, retro.run, retro.reactions), self.transcripts(retro.run, failure))
        record = self._record(ws, run_id, retro, failure, found)
        # The lesson before the coach's call: whatever the call's outcome, the failure leaves its lesson (once: a
        # learning step's was drafted there).
        memory_id, lesson = self._lesson_once(record, failure, key)
        learned = self._coach(record, Learned(key, memory_id=memory_id, lesson=lesson), settings)
        self._put_once(ws, run_id, f'LEARNED#{key}', {
            'proposed_version': {'N': str(learned.proposed_version)}, 'coach': {'S': learned.coach[:400]},
            'memory_id': {'S': learned.memory_id}, 'lesson': {'S': learned.lesson[:400]}})
        return learned

    def learn_at_step(self, ws: str, run_id: str, step: str) -> StepLearned:
        """(8.00.00) A flow's learning step (a ``learning_loop``, a memory write) in a run under way: its share of the
        run's one choice of three (``steps.py``: the failures so far no earlier step weighed, never a role and kind
        one took), each one's lesson drafted now, before the step is recorded, so the later agents of its role
        recall it; their coach's calls are the caller's to hand on (``learn_from``, as at the run's end). Nothing
        is written with Learn off, for a run with no connection, or once the run's end has chosen."""
        settings = self.settings(run_id)
        if not settings.enabled:
            return StepLearned(step, skipped="Learn is off for this run's flow: no lesson is drafted here")
        retro = self._retro(ws, run_id)
        skipped = 'no such run' if retro is None else _connection_or_none(retro, mid_run=True)
        if retro is None or skipped:
            return StepLearned(step, skipped=skipped)
        if self._stored_keys(ws, run_id) is not None:
            return StepLearned(step, skipped="the run's Learn has chosen its failures already, at its end")
        taken = read_choices(self.reader.client, self.reader.table, ws, run_id)
        mine = taken.of(step)
        if mine is None:
            candidates = self._candidates(ws, retro, settings.roles, taken)
            picked = self._pick(ws, run_id, retro, candidates, taken)
            mine = StepChoice(step, tuple(failure.key for failure in picked),
                              tuple((failure.attempt.role, failure.kind) for failure in picked),
                              weighed_keys(candidates))
            if not write_choice(self.reader.client, self.reader.table, ws, run_id, mine, at=self.now().isoformat()):
                mine = read_choices(self.reader.client, self.reader.table, ws, run_id).of(step) or mine
        return StepLearned(step, mine.keys, tuple(self._step_lesson(ws, run_id, retro, key) for key in mine.keys))

    def _step_lesson(self, ws: str, run_id: str, retro: Retrospective, key: str) -> Lesson:
        """A learning step's lesson for one failure it took (drafted once, ``_lesson_once``)."""
        failure, found = self._failure(ws, retro, key)
        if failure is None:
            return Lesson(key, '', retro.run.connection, '', 'not kept: the failure is no longer in the run\'s record')
        record = self._record(ws, run_id, retro, failure, found or evidence(failure, retro.run, retro.reactions))
        memory_id, outcome = self._lesson_once(record, failure, key)
        return Lesson(key, failure.attempt.role, retro.run.connection, memory_id, outcome)

    def _failure(self, ws: str, retro: Retrospective, key: str) -> tuple[FailedAttempt | None, Evidence | None]:
        """The failure ``key`` names: a carried one with its origin's evidence, else one of the run's own (no evidence
        read yet)."""
        late = parse_late_key(key)
        if late is not None:
            return self._carried(ws, retro, late)
        return next((f for f in (*retro.to_coach, *retro.failures) if f.key == key), None), None

    @staticmethod
    def _record(ws: str, run_id: str, retro: Retrospective, failure: FailedAttempt, found: Evidence) -> Failure:
        return Failure(run_id=run_id, connection=retro.run.connection, role=failure.attempt.role,
                       task_id=failure.attempt.task.task_id, attempt=coach_attempt(failure.attempt.attempt),
                       kind=failure.kind, evidence=found, ws=ws)

    def _lesson_once(self, record: Failure, failure: FailedAttempt, key: str) -> tuple[str, str]:
        """The failure's lesson, drafted the first time it is asked for and recorded (``LESSON#``); what the first
        draft said every time after."""
        client, table = self.reader.client, self.reader.table
        kept = read_lesson(client, table, record.ws, record.run_id, key)
        if kept is not None:
            return kept
        return write_lesson(client, table, record.ws, record.run_id, key, self._lesson(record, failure),
                            at=self.now().isoformat())

    def _coach(self, record: Failure, learned: Learned, settings: LearnSettings | None = None) -> Learned:
        """``learned`` with the coach's proposal for the failure, or why there is none (an outcome, never raised)."""
        settings = settings or LearnSettings()
        if not self.cases:
            return replace(learned, coach='no benchmark cases in this deployment: the coach was not asked')
        try:
            refused = '' if self.budget is None else self.budget.allows(record.run_id, settings.budget_share,
                                                                      settings.model)
            if refused:
                logger.info('learning: Learn\'s budget holds the coach', extra={'run_id': record.run_id})
                return replace(learned, coach=refused)
            coach = self.coach_for(record.run_id, settings) if self.coach_for is not None else self.coach()
            proposal = coach.propose_for(record, self.cases)
        except (CoachError, SkillError) as refused:
            # A role with no skill yet, the guard spent, an answer refused: an outcome, recorded and logged.
            logger.info('learning: the coach proposed nothing', extra={'run_id': record.run_id, 'reason': str(refused)})
            return replace(learned, coach=str(refused))
        except ReadTimeoutError:
            # The call ran past its read timeout (coach/model.py: well inside this invocation's limit). Claimed, so
            # it is never made again; the lesson is drafted already.
            logger.warning('learning: the coach timed out', extra={'run_id': record.run_id, 'key': learned.key})
            return replace(learned, coach=f'{COACH_TIMED_OUT}: the call ran past {READ_TIMEOUT_SECONDS} s, nothing '
                                          'was proposed (not retried)')
        except Exception:
            # The model or the store could not be reached: the failure stays claimed (never a second call), and its
            # lesson is drafted already.
            logger.exception('learning: the coach failed', extra={'run_id': record.run_id, 'key': learned.key})
            return replace(learned, coach=f'{COACH_FAILED}: the call failed (see the log), nothing was proposed '
                                          '(not retried)')
        version = proposal.change.version
        return replace(learned, proposed_version=version.version, coach='proposed', role=record.role,
                       announcement={'source': proposal.source, 'message': proposal.message.to_dict()})

    def _lesson(self, record: Failure, failure: FailedAttempt) -> tuple[str, str]:
        """The rule's line for the failure as a lesson draft at the failed role's scope, on the subject of the role and
        how the attempt failed (``fixer no go``): the memory's id ('' when none was kept) and ``drafted``,
        ``confirmed`` (it was there already) or why it was not kept (never raised).

        ``review_texts`` is empty because an engineering run cites no customer reviews: its record holds none (no
        route attaches feedback to a run yet), and the lesson is the rule's own text. The memory's hygiene still
        runs, and the draft waits for an administrator."""
        scope = Scope('role', connection=record.connection, role=record.role)
        run = RunContext(agent=coach_actor(record), run_id=record.run_id, role=record.role)
        memory = MemoryInput(subject=f'{record.role} {failure.how.replace("_", " ")}', kind='lesson',
                             statement=RULE_LESSONS[failure.how].format(role=record.role)[:MAX_STATEMENT],
                             provenance=Provenance(run_id=record.run_id, task_id=record.task_id),
                             confidence=LESSON_CONFIDENCE)
        try:
            kept = self.memory.learn_agent_memory(record.ws, scope, memory, run=run, review_texts=())
        except AgentMemoryError as refused:
            logger.info('learning: a lesson was not kept', extra={'run_id': record.run_id, 'reason': str(refused)})
            return '', f'not kept: {refused}'
        except Exception:
            logger.exception('learning: a lesson could not be written', extra={'run_id': record.run_id})
            return '', 'not kept: the memory store failed (see the log)'
        return kept.memory.memory_id, 'confirmed' if kept.confirmed else 'drafted'

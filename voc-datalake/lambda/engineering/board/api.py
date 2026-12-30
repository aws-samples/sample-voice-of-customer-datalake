"""The board API: the only way an agent changes the board (agents never write it themselves).

Reached through a Lambda function URL with IAM authentication: the caller's role, run and agent come from its
assumed-role identity (``engineering.connectors.identity``), never from the body. Operations
(a JSON body with ``op``): ``post`` (a task for a role the caller may post for, within the run's caps), ``claim``
(an open task of the caller's own role; 7.71.02: answered with the run's issue and how its pull request opens,
``run``), ``renew`` (the heartbeat: the lease's expiry moves on), ``progress`` (the
holder's progress report: ``{task_id, epoch, step, waiting?}``, published as ``task.progress``), ``move`` (the
lease holder moves its task on), ``inbox`` (the caller's notices after a seq, ``board/inbox.py``: its own, its
role's, and the conductor's for the coordinator; it reads, it changes nothing) and ``knowledge`` (``{task_id, package}``: the
approved knowledge pack of one of the caller's task's paths, or of '' the root, as data; ``{version: null}`` when none
is approved; the paths are the task spec's, the ones its agent was launched on, and the root), ``skill`` (7.50.00: the
skill the caller's session runs, ``{label, record}``, by the label its launch recorded on its session row, never one
the caller names: skills/resolve.py) and ``memory`` (7.50.00, ``{task_id}``: the approved lessons of the caller's task,
its connection's repository memories and its role's there, fenced as data, as its run's flow sets the recall; the
caller holds the task's live lease, as for ``knowledge``) and ``direction`` (7.51.00: the run's direction, ``{version,
text}``, for any agent of the run; every ``inbox`` page names its version, ``direction``, so a harness reads it again
only when it moved). The run's coordinator also has ``set_direction`` (``{text}``: a new create-only version,
board/directions.py) and ``steer`` (``{to: {kind: agent | role, id}, text}``: a person's steering relayed to one agent
of the run or every agent of a role, published as ``msg.steer`` from the board's source as the conductor, the one
message the board sends as another kind than ``system``: bus/senders.py). The run's coordinator
also has ``tasks`` (its run's tasks, each with the ``agent`` on it: ``_worker``) and ``launch`` (``{task_id, role, language, paths}``: an agent for an open task,
through ``voc-engineering-runtime``'s ``launch`` action only, with the run's commit and connection from its META;
recorded on the task with its attempt and paths, so a retried launch launches the same agent and a repost's new
attempt a new one; the runtime's refusals answer 409, and a first launch's bad request or another task's session clears
the record with a ``launch_refused`` history row (``CLEARS_LAUNCH``) so the next launch numbers a new agent; a session
already there for the recorded agent answers 200). The board never chooses the agent's argv: the runtime derives it
from the role's skill, so a launch of a role with no skill yet, or in a language this deployment has no image for, is
refused (409) before an agent is numbered. In a run that follows its flow (its ``FLOW`` copy), every post names its
step (``flow_step``, and a map's ``shard``) and is taken, like a launch, only for a step the conductor says is live
(``flow_guard.py``); the coordinator also has ``flow`` (the conductor's plan, as data) and ``step`` (``{step, action:
complete | fan_out, shards?}``: a step it did itself, a board it closes, a map's shards). The coordinator claims the run's ``coordinate`` task, which only the run's start writes
(``BoardStore.coordinate_items``, in the start's transaction with META, which records the run's ``commit`` and
``connection``; a run started without them answers 409 to ``launch`` and ``knowledge``, since no retry can succeed).
``knowledge`` takes the caller's ``task_id`` and reads that one task's row: the caller must hold its live lease.
The run's start launches the coordinator itself (``coordinator-1``, the runtime's ``start_run``); this op launches
the rest. A coordinator acts only while it is the run's: every op of the coordinator role first checks the caller is
the coordinate task's recorded coordinator at the task's attempt (403 "the run has another coordinator now" for one
the runtime replaced, ``BoardStore.launch_coordinator``). Each change is published on the bus as the board
(``task.*``), after the row is
written: the row is the record, the event a notification. A failed publish answers 503 and the agent retries; every
operation is idempotent, and the event's id comes from the change itself, so the retry publishes the same event again
(a redelivery its receivers dedupe), including a retried post the board answered from its ``spec_hash`` dedupe. A
retried progress report is a new report (its time is part of it).

The supervisor re-posts a task whose lease ran out with ``repost_task`` (through its ``Board.repost`` port,
engineering/runtime/board_bus.py): the store's ``repost``, then the task published again as
``task.posted`` to its role, so the delivery function records it for the role's agents to read (it wakes
nobody). Only at the attempt the supervisor judged, so it never takes a newer claim away, and published only while
its own re-post is the task's last change (a retry after a lost event publishes the same event again; a task open
at the next attempt by a person's release was published by that person). The coordinate task is written only: no role reads a ``task.posted`` for it.
"""
from __future__ import annotations

import base64
import json
import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, Final, Protocol

from botocore.exceptions import BotoCoreError, ClientError

from engineering.agent_memory.model import AgentMemoryError, RunContext, Scope
from engineering.board import directions
from engineering.board.flow_guard import FlowGuard
from engineering.board.inbox import MAX_LIMIT, Inbox
from engineering.board.model import EVENT_OF, FINAL, NEEDS_HUMAN, OPEN, PERSON_PREFIX, Task
from engineering.board.platform_steps import LambdaStepRunner, StepRunner
from engineering.board.step_go import step_go
from engineering.board.store import COORDINATE_TASK, COORDINATOR, BoardError, BoardStore, Posted
from engineering.bus.publish import EventBridgePublisher, PublishError, change_event_id, new_event_id
from engineering.bus.schema import ID, ROLES, ULID, Message, MessageError, Party, Refs, fit_summary, summary_text
from engineering.connectors.identity import (
    Caller,
    UnknownCaller,
    agent_id,
    caller_from_event,
    current_ws,
    own_account,
)
from engineering.flow.conductor import FlowError
from engineering.flow.ledger import ReadRecord, read_gate_record
from engineering.flow.settings import memory_settings
from engineering.flow.step_memory import brief as step_brief
from engineering.freeze import write_refusal
from engineering.knowledge.store import Actor, PackError
from engineering.knowledge.workspaces import ROOT
from engineering.quality_gate.text import redact
from engineering.rows import Refused
from engineering.runtime.checkout import check_sparse_path
from engineering.runtime.egress import REGISTRY_HOSTS
from engineering.runtime.interface import MAX_TASK_PATHS, RuntimeRefused
from engineering.skills.model import SkillError
from engineering.skills.resolve import SkillVersions, record_for_label
from engineering.skills.resolve import kind_of as skill_error_kind
from engineering.skills.templates import Templates, bundled, parse_template_label
from engineering.workspace.layout import LayoutError
from shared.engineering_run_scopes import RunScopeError, scope_of_run_here
from shared.engineering_scope import SCOPE_FIELD, scope_of_event, use_scope
from shared.logging import logger, metrics

if TYPE_CHECKING:
    from engineering.agent_memory.recall import Recall
    from engineering.agent_memory.store import AgentMemory

BOARD_SOURCE = 'voc.engineering/board'
MAX_TITLE = 200
#: (item 4, the Tenets flow's knowledge) The packages a Tenets draft task is listed, at most, and the bytes one pack
#: it reads beyond its own task's paths may hold (a pack of 200 notes of 400 characters, with their citations and
#: the store's fences, is well under it).
MAX_TENETS_PACKAGES = 50
MAX_TENETS_PACK_BYTES = 200_000
#: (item 4) The check a step asserts when its task drafts the repository's tenets (templates/orchestration/flows/
#: tenets.yaml's draft step; orchestration/assertions.py).
TENETS_RECORDED = 'tenets.recorded'
#: Priorities and epochs are small numbers (DynamoDB's own limit is 38 digits).
MAX_INT = 1_000_000
STATUS = {'invalid': 400, 'forbidden': 403, 'not_found': 404, 'conflict': 409, 'cap': 429, 'unavailable': 503}
#: Who may post a task for whom (plan v3, 4.3 "Posting"): the coordinator plans the run, the hunter posts a fix task
#: per confirmed bug, the builder its own sub-tasks. A run's flow narrows it further (``flow_guard.py``: an agent other
#: than the coordinator posts only on a board step that names it a poster); a human's posts (from the UI) are not
#: agents' and do not come through this API.
POSTERS: Mapping[str, frozenset[str]] = {'coordinator': ROLES, 'hunter': frozenset({'fixer'}),
                                         'builder': frozenset({'builder'})}


#: The ops that write nothing: every other op, a new one too, is refused under M3's freeze and after the move while
#: the scope is the deployment's (engineering/freeze.py ``write_refusal``): the tasks' post, claim, renew, progress and
#: move, a launch, the run's direction, the coordinator's ``flow`` and ``step`` (the flow guard records the steps and
#: their verdicts, flow_guard.py) and its ``steer`` (the router records the relayed message in the conversation).
READ_OPS: Final = frozenset({'tasks', 'inbox', 'knowledge', 'knowledge_packages', 'skill', 'memory', 'direction'})


def _answer(status: int, body: Mapping[str, Any]) -> dict[str, Any]:
    return {'statusCode': status, 'headers': {'Content-Type': 'application/json'}, 'body': json.dumps(body)}


def _text(body: Mapping[str, Any], key: str, *, required: bool = True) -> str:
    value = body.get(key, '' if not required else None)
    if not isinstance(value, str) or (required and not value.strip()):
        raise BoardError('invalid', f'"{key}" is a string')
    return value.strip()


def _int(body: Mapping[str, Any], key: str, default: int) -> int:
    value = body.get(key, default)
    if type(value) is int and abs(value) <= MAX_INT:   # not a bool, which is an int too
        return value
    raise BoardError('invalid', f'"{key}" is a whole number of at most {MAX_INT} either way')


def _over(body: Mapping[str, Any]) -> bool:
    """``over``: a take or block may end another person's hold (false by default)."""
    over = body.get('over', False)
    if not isinstance(over, bool):
        raise BoardError('invalid', '"over" is true or false: end another person\'s hold only if you mean to')
    return over


def _object(raw_body: Any) -> dict[str, Any]:
    try:
        body = json.loads(raw_body) if isinstance(raw_body, str) else None
    except json.JSONDecodeError:
        body = None
    if not isinstance(body, dict):
        raise BoardError('invalid', 'the body is a JSON object')
    return body


def _event(task: Task, run_id: str) -> Message:
    """The task's last change as a board event; the same change always makes the same event."""
    at = datetime.fromisoformat(task.updated_at)
    kind = 'task.posted' if task.state == OPEN else EVENT_OF[task.state]
    to = Party('role', task.role) if task.state == OPEN else Party('run', run_id)
    return Message(event_id=change_event_id(at, run_id, task.task_id, task.state, str(task.attempt), task.updated_at),
                   ws=current_ws(), run_id=run_id, thread_id=task.task_id, task_id=task.task_id, attempt=task.attempt,
                   sender=Party('system', 'board'), to=to, type=kind,
                   summary=_summary(f'{task.title} ({task.state}, by {task.updated_by})'),
                   refs=Refs(s3=tuple(sorted(task.result_keys))),
                   at=at.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%S.%fZ'))


def _person_event(task: Task, run_id: str, subject: str, action: str) -> Message:
    """A person's change of a task (not a post) as a board event: to the run, never the role again (a re-prioritised
    open task is not a new post, and voc-msg/1 addresses a ``task.posted`` only to a role). Its type is the task's
    state, ``task.progress`` for an open one, and its summary names the action (``…: priority by a person``): a
    receiver tells it from an agent's report, whose summary starts ``progress:``, and from an agent's claim by its
    sender. Its id is the change itself (the action and the time written): a retry of it is the same event."""
    at = datetime.fromisoformat(task.updated_at)
    kind = 'task.progress' if task.state == OPEN else EVENT_OF[task.state]
    return Message(event_id=change_event_id(at, run_id, task.task_id, 'person', action, task.updated_at),
                   ws=current_ws(), run_id=run_id, thread_id=task.task_id, task_id=task.task_id, attempt=task.attempt,
                   sender=Party('human', subject), to=Party('run', run_id), type=kind,
                   summary=_summary(f'{task.title} ({task.state}): {action} by a person'),
                   at=at.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%S.%fZ'))


def _run_facts(meta: Mapping[str, Any] | None) -> dict[str, Any]:
    """What a claim answers of the run beside its task (7.71.02), from its META: the number of the issue it starts from
    (``issue``, when it has one) and how its pull request opens (``pull_request``: ``ready`` or ``draft``, as its start
    wrote it), and (8.00.00) the number of the pull request a review run reviews (``review``, META's ``review``). The
    harness's opening names them, so the understander's ``read_issue``, the PR author's wording and the PR reviewer's
    comment never rest on a model's guess (the first live Bug fixer run's understander tried issue 1, its task naming
    none)."""
    row = meta or {}
    number = row.get('issue', {}).get('M', {}).get('number', {}).get('N', '')
    mode = row.get('pull_request', {}).get('S', '')
    reviewed = row.get('review', {}).get('M', {}).get('number', {}).get('N', '')
    return {**({'issue': int(number)} if number.isdigit() else {}), **({'pull_request': mode} if mode else {}),
            **({'review': int(reviewed)} if reviewed.isdigit() else {})}


def _worker(task: Task) -> str | None:
    """Who works on the task, as the coordinator reads its board (7.54.00: who it waits for, whom it steers): its
    lease's holder (an agent; ``human`` for a person who took it, never their subject), else the agent launched for it
    at its attempt (booting, about to claim it); None for a task posted with no agent launched yet, or re-posted since
    its launch."""
    if task.lease_agent:
        return 'human' if task.lease_agent.startswith(PERSON_PREFIX) else task.lease_agent
    return task.launched_agent if task.launched_agent and task.launched_attempt == task.attempt else None


def _post_is_last(task: Task) -> bool:
    """The task is open and its post is still its last change (no later op, its poster the last to write it): an
    equal post now is a retry of that post, so its event again (the same id, from the post's own time)."""
    return task.state == OPEN and not task.updated_op and task.updated_by == task.posted_by


def _post_role(body: Mapping[str, Any]) -> str:
    """A post's role: one that claims tasks, never the coordinator's (its task is the run start's)."""
    role = _text(body, 'role')
    if role == COORDINATOR:
        raise BoardError('forbidden', 'the coordinate task is the run start\'s, never posted')
    if role not in ROLES:
        raise BoardError('invalid', 'unknown role')
    return role


def _post(store: BoardStore, flows: FlowGuard, run_id: str, body: Mapping[str, Any], *, role: str, actor: str,
          poster: str, person: bool = False) -> Posted:
    """A post's body read and written: ``{title, spec, priority?, parent_task?, step?, shard?}`` (an agent's or a
    person's); in a run that follows a flow, its step checked against the conductor's plan first (``FlowGuard``)."""
    title = _text(body, 'title')
    if len(title) > MAX_TITLE or redact(title) != title:
        raise BoardError('invalid', f'"title" is at most {MAX_TITLE} characters, with nothing secret in it')
    spec = body.get('spec', {})
    if not isinstance(spec, dict):
        raise BoardError('invalid', '"spec" is an object')
    parent_task = _text(body, 'parent_task', required=False)
    flow = flows.post_fields(run_id, body, role=role, poster=poster, spec=spec, parent_task=parent_task,
                             person=person)
    return store.post(current_ws(), run_id, role=role, title=title, spec=spec, parent_task=parent_task,
                      priority=_int(body, 'priority', 0), actor=actor, step=flow.step, shard=flow.shard,
                      slot=flow.slot, absent=flow.absent, answer_only=flow.retry)


def _summary(text: str) -> str:
    """A board event's summary: cut to a summary's bytes on a character boundary and redacted as a whole (its parts
    each passed alone; joined, they could read as a credential's line), cut again (a marker can be longer than what
    it hides)."""
    return fit_summary(redact(fit_summary(text)))


def _progress_summary(task: Task) -> str:
    """``progress: <title>: <step>``."""
    return _summary(f'progress: {task.title}: {task.step}' + (' (waiting)' if task.waiting else ''))


def _progress_event(task: Task, run_id: str) -> Message:
    """The holder's progress report as a board event. Its id is the report's whole content (the epoch, the time, the
    step, waiting): a retry of the same report is the same event, and two reports in one second are two."""
    at = datetime.fromtimestamp(task.progress_at, UTC)
    return Message(event_id=change_event_id(at, task.task_id, 'progress', str(task.lease_epoch), str(task.progress_at),
                                            task.step, str(task.waiting)),
                   ws=current_ws(), run_id=run_id, thread_id=task.task_id, task_id=task.task_id, attempt=task.attempt,
                   sender=Party('system', 'board'), to=Party('run', run_id), type='task.progress',
                   summary=_progress_summary(task), at=at.strftime('%Y-%m-%dT%H:%M:%S.%fZ'))


def repost_task(store: BoardStore, publisher: EventBridgePublisher, ws: str, run_id: str, task_id: str,
                reason: str, attempt: int | None = None) -> Task:
    """The supervisor's re-post of the task at the ``attempt`` it judged: written, then published as ``task.posted``
    by the supervisor (``publisher`` carries its own source, ``voc.engineering/supervisor``, which may send
    ``task.posted``: bus/senders.py), so each service role publishes as one source.

    Published when this call wrote the re-post, or when the store finds it landed already and the task's last change
    is still the supervisor's own re-post at that attempt (``updated_by`` supervisor, ``updated_op`` repost): a retry
    after a lost event, which publishes the same event again (its id comes from the change: a redelivery). A task
    open at the next attempt by another's change (a person's release, which published its own ``task.posted`` as
    that person) publishes nothing, so the supervisor never sends another sender's change as its own. A task that
    moved on (a newer claim) is refused: ``BoardError``.

    The coordinate task is re-posted with no ``task.posted``: no role's agents read one for it (only the coordinator
    recorded on it claims it, ``BoardStore.launch_coordinator``), and the bus has no queue role ``coordinator``."""
    reposted = store.repost_change(ws, run_id, task_id, reason=reason, attempt=attempt)
    task = reposted.task
    if reposted.own and task.task_id != COORDINATE_TASK:
        publisher.publish(replace(_event(task, run_id), sender=Party('supervisor', 'supervisor')))
    return task


MAX_PATHS = MAX_TASK_PATHS
#: The runtime's refusals of a launch (each a ``RuntimeRefused``; a Lambda error names the class itself): a bad
#: request, a run not active, stopped or already there, a session busy, or the agent's session there for another
#: task or attempt (``StaleSession``: agents are numbered once per attempt, so never this launch's; the runtime
#: answers a repeat of the same launch with its session). The coordinator reads the message: 409.
REFUSALS = frozenset({'RuntimeRefused', 'RunNotActive', 'RunExists', 'RunStopped', 'SessionBusy', 'StaleSession'})
#: The refusals after which no session of this launch exists (the runtime answers a repeat with its session before
#: any check: runtime/handler.py ``_repeated``): a bad request (no image for the language, no skill for the role,
#: another attempt) or the agent's session there for another task. The recorded launch is cleared. A busy session
#: is the first launch still booting, and a run not active or stopped launches nothing again: those keep it.
CLEARS_LAUNCH = frozenset({'RuntimeRefused', 'StaleSession'})
#: A run whose start recorded no repository connection or commit: only a new run's start can, so never a retry.
NO_START_RECORD = ('this run was started without a repository connection or commit: start a new run with both to '
                   'launch agents or read knowledge')
#: How long the board waits for the runtime's launch (its session's start and the session row), below the board
#: function's own limit (engineering-bus.ts: 120 s), and never retried by the client: a retry is the coordinator's,
#: which the runtime answers with the session it has or refuses while the first launch is still under way.
LAUNCH_READ_TIMEOUT_SECONDS = 100


class Publisher(Protocol):
    """The bus (``EventBridgePublisher``, with its caller's own source)."""

    def publish(self, message: Message) -> object: ...


class Launcher(Protocol):
    """The runtime's launch (``LambdaLauncher`` invokes voc-engineering-runtime ``{action: launch, ...}``)."""

    def launch(self, request: Mapping[str, Any]) -> Mapping[str, Any]: ...


class Knowledge(Protocol):
    """The approved pack of a package (engineering/knowledge/store.py ``PackStore.for_agent``)."""

    def for_agent(self, ws: str, connection: str, package: str) -> Any:
        raise NotImplementedError


class MemoryRecall(Protocol):
    """The approved memories of a task (engineering/agent_memory/store.py ``AgentMemoryStore.recall_for_task``), and
    (8.00.00) the memories a flow's memory or learning step recorded, read again by id (``memories_by_id``)."""

    def recall_for_task(self, ws: str, run: RunContext, *, max_memories: int = ...,
                        max_chars: int = ..., kinds: frozenset[str] = ...) -> Recall: ...

    def memories_by_id(self, ws: str, scope: Scope, memory_ids: Sequence[str]) -> dict[str, AgentMemory]: ...


class _NoSkillRows:
    """No skills store: every store label is refused (only a template's label is served)."""

    def version(self, ws: str, connection: str, role: str, version: int) -> Any:
        del ws, connection, role, version
        raise BoardError('unavailable', 'the skills store is not configured here')


_NO_ROWS: Final = _NoSkillRows()


@dataclass(frozen=True)
class LambdaLauncher:
    """The runtime's ``launch`` action, and only it, invoked and waited for."""

    #: boto3's Lambda client (or a test's), and the runtime function's name.
    client: Any
    function_name: str

    def launch(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        try:
            answer = self.client.invoke(FunctionName=self.function_name, InvocationType='RequestResponse',
                                        Payload=json.dumps({**request, 'action': 'launch'}).encode())
        except (ClientError, BotoCoreError) as exc:
            # Lambda's refusal or a read timeout (the launch may still be under way): the runtime's, not the table's.
            raise LaunchFailed from exc
        read = json.loads(answer['Payload'].read() or b'{}')
        payload: dict[str, Any] = read if isinstance(read, dict) else {}
        if answer.get('FunctionError'):
            error = payload.get('errorType')
            if error in REFUSALS:
                logger.warning('board: the runtime refused a launch', extra={'error_type': error})
                raise LaunchRefused(str(error), str(payload.get('errorMessage', 'the runtime refused it'))[:MAX_TITLE])
            raise LaunchFailed
        return payload


class LaunchFailed(RuntimeError):
    """The runtime could not be asked, or failed: the coordinator retries (the task keeps its launched agent)."""


class LaunchRefused(BoardError):
    """The runtime refused the launch (one of ``REFUSALS``, named by ``error_type``): a 409 with its message."""

    def __init__(self, error_type: str, message: str) -> None:
        super().__init__('conflict', message)
        self.error_type = error_type


def _paths(body: Mapping[str, Any]) -> list[str]:
    """The checkout's own path rule (``checkout.check_sparse_path``), so a path the runtime would refuse is refused
    before a task records it, or a launch numbers an agent on it."""
    paths = body.get('paths', [])
    if not (isinstance(paths, list) and len(paths) <= MAX_PATHS and all(isinstance(path, str) for path in paths)):
        raise BoardError('invalid', f'"paths" is a list of at most {MAX_PATHS} repository paths')
    try:
        return [check_sparse_path(path) for path in paths]
    except RuntimeRefused as exc:
        raise BoardError('invalid', str(exc)[:MAX_TITLE]) from exc


@dataclass(frozen=True)
class Outcome:
    """The task after an operation; whether its last change is published; whether a post found it already there."""

    task: Task
    publish: bool = True
    duplicate: bool = False
    #: The event that tells of it, when it is not the task's last change (a progress report).
    event: Message | None = None
    #: (7.71.02) The run's facts a claim answers beside its task (``_run_facts``): none for any other operation.
    run: Mapping[str, Any] | None = None


class BoardApi:
    def __init__(self, store: BoardStore, publisher: EventBridgePublisher, inbox: Inbox, *,
                 launcher: Launcher | None = None, knowledge: Knowledge | None = None,
                 skill: Callable[[str], object | None] | None = None,
                 images: frozenset[str] = frozenset(REGISTRY_HOSTS),
                 gate_records: ReadRecord | None = None, skills: SkillVersions | None = None,
                 templates: Templates | None = None, memory: MemoryRecall | None = None,
                 outputs: Callable[[str, int], bytes | None] | None = None, steps: StepRunner | None = None) -> None:
        """``launcher`` and ``knowledge``: the coordinator's launch and the knowledge reads (None: refused);
        ``skill``: whether a role has a skill to launch it on (its bundled template: skills/templates.py; every
        version the skills store holds is a version of a role that has one); ``images``: the languages this
        deployment has an agent runtime for (``ENGINEERING_IMAGE_LANGUAGES``); ``gate_records``: a gate record by its
        key, the GO ledger's read of a quality gate step's verdict (None: no gate is taken for a GO); ``skills`` and
        ``templates``: the skills store and the bundled templates the ``skill`` op serves a session's recorded label
        from (no store: only a template's label is served); ``memory``: the agent memory the ``memory`` op recalls
        from (None: refused); ``outputs``: a task's recorded output by its key, which a done step's assertions read
        (7.51.00: flow/assertion_record.py; None: no assertion is recorded); ``steps`` (8.00.00): the runtime's run of a
        ready memory or learning loop step as the coordinator reads the flow (``platform_steps.py``; None: the
        supervisor's tick runs it)."""
        self.store = store
        self.publisher = publisher
        self.inbox = inbox
        self.launcher = launcher
        self.knowledge = knowledge
        self.templates = templates or bundled()
        self.skill = skill or self.templates.skill
        self.images = images
        self.flows = FlowGuard(store, gate_records, outputs, packaged=self._packaged if knowledge is not None else None,
                               steps=steps)
        self.skills = skills
        self.memories = memory

    def _packaged(self, run_id: str) -> tuple[str, ...]:
        """(the fan-out fix) The packages the run's connection already has a pack for: a map step by packages always
        covers them (``FlowGuard.step``). None known without a connection (a conflict elsewhere, never here)."""
        # (``PackStore.packages``; a knowledge reader without it lists none)
        listing = getattr(self.knowledge, 'packages', None)
        connection = self._meta(run_id).get('connection', {}).get('S', '')
        if not connection or not callable(listing):
            return ()
        listed: Any = listing(current_ws(), connection)
        if not isinstance(listed, (list, tuple)):
            return ()
        return tuple(path for path in listed if isinstance(path, str))

    def _meta(self, run_id: str) -> Mapping[str, Any]:
        meta = self.store.meta(current_ws(), run_id)
        if meta is None:
            raise BoardError('not_found', 'no such run')
        return meta

    def _tasks(self, caller: Caller) -> dict[str, Any]:
        if caller.role != COORDINATOR:
            raise BoardError('forbidden', 'only the run\'s coordinator lists its tasks')
        return {'tasks': [{'task_id': t.task_id, 'role': t.role, 'title': t.title, 'state': t.state,
                           'attempt': t.attempt, 'priority': t.priority, 'parent_task': t.parent_task or None,
                           'flow_step': t.flow_step or None, 'shard': t.shard or None,
                           # (a finished task's outputs: a fixer's or builder's submitted patch, which the
                           # coordinator names on the gate's and the committer's tasks)
                           'result_keys': list(t.result_keys), 'agent': _worker(t)}
                          for t in self.store.tasks(current_ws(), caller.run_id)]}

    def _flow(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        """``flow``: the conductor's plan for the run, as the run coordinator reads it (``FlowGuard.view``)."""
        del body
        if caller.role != COORDINATOR:
            raise BoardError('forbidden', 'only the run\'s coordinator reads its flow\'s plan')
        return self.flows.view(caller.run_id, agent_id(caller))

    def _step(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        """``step``: the run coordinator records a step it did itself, or a map's shards (``FlowGuard.step``)."""
        if caller.role != COORDINATOR:
            raise BoardError('forbidden', 'only the run\'s coordinator records a step of its flow')
        return self.flows.step(caller.run_id, body, agent_id(caller))

    def _launch(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        if caller.role != COORDINATOR:
            raise BoardError('forbidden', 'only the run\'s coordinator launches agents')
        if self.launcher is None:
            raise LaunchFailed
        role, (language, paths, recorded) = _text(body, 'role'), self._launch_settings(caller, body)
        if role not in ROLES or language not in REGISTRY_HOSTS:
            # The runtime's own image languages: one it would refuse is refused before an agent is numbered on it,
            # since a retry at the attempt keeps the language it was launched with.
            raise BoardError('invalid', f'"role" is a role that claims tasks, "language" one of {sorted(REGISTRY_HOSTS)}')
        absent: tuple[str, ...] = ()
        if not recorded:   # (a retry is never refused for a skill or an image a redeploy changed meanwhile)
            self._check_launchable(role, language)
            # In a run that follows a flow: only a task of a live step (or a person's own task), before an agent is
            # numbered, and the step still not closed in the launch record's own write; a retry of a launch that got
            # through is never refused for a step that moved on since.
            absent = self.flows.launch_check(caller.run_id,
                                             self.store.task(current_ws(), caller.run_id, _text(body, 'task_id')))
        meta = self._meta(caller.run_id)
        commit, connection = meta.get('commit', {}).get('S', ''), meta.get('connection', {}).get('S', '')
        if not (commit and connection):
            # The run's start records them (RunStore.start), so a run without them never gets them: a conflict, not
            # a retry. Checked before an agent is numbered, so a launch the runtime must refuse records nothing.
            raise BoardError('conflict', NO_START_RECORD)
        task = self.store.launch(current_ws(), caller.run_id, _text(body, 'task_id'), role=role,
                                 actor=agent_id(caller), paths=paths, language=language, absent=absent)
        # A retry (the same agent at the same attempt) gets what the first launch's session answers.
        try:
            answer = self.launcher.launch({
                'run_id': caller.run_id, 'agent_id': task.launched_agent, 'role': role, 'task_id': task.task_id,
                'attempt': task.attempt, 'language': task.launched_language or language,
                'paths': list(task.launched_paths), 'commit': commit, 'connection': connection,
                # (the step it was posted for: an agent step's skill pin, which the runtime resolves; 8.00.00: its
                # shard, a page's reader's skill needing that page's tool: runtime/outputs.py missing_page_tool)
                'step': task.flow_step, 'shard': task.shard})
        except LaunchRefused as refused:
            # The runtime answers a repeat with its session, and one while the first still starts as busy, before any
            # other check: these refusals so mean no session and no launch of the agent exist, even on a retry.
            if refused.error_type in CLEARS_LAUNCH:
                self._clear_launch(caller, task, refused)
            raise
        return {'agent_id': task.launched_agent, 'status': str(answer.get('status', ''))}

    def _check_launchable(self, role: str, language: str) -> None:
        """What the runtime would refuse, refused before an agent is numbered, so a coordinator that keeps asking uses
        up none of the run's agent numbers: a role with no skill (the runtime launches a role only with its skill), a
        language this deployment has no agent runtime for."""
        if self.skill(role) is None:
            raise BoardError('conflict', f'no {role} agent can be launched yet: the role has no skill')
        if language not in self.images:
            raise BoardError('conflict', f'no {language} image in this deployment: launch in one of '
                                         f'{sorted(self.images) or "none yet"}')

    def _launch_settings(self, caller: Caller, body: Mapping[str, Any]) -> tuple[str, list[str], bool]:
        """The language and paths the launch will send, which its checks test, and whether it is a retry of a launch
        recorded at the task's attempt (which sends the recorded ones, whatever this request names, so a launch that
        got through is never refused on a retry); else the request's."""
        current = self.store.task(current_ws(), caller.run_id, _text(body, 'task_id'))
        if current.launched_agent and current.launched_attempt == current.attempt:
            return current.launched_language or _text(body, 'language'), list(current.launched_paths), True
        return _text(body, 'language'), _paths(body), False

    def _clear_launch(self, caller: Caller, task: Task, refused: LaunchRefused) -> None:
        """Forget a launch the runtime refused, so the coordinator's next one, with other settings, can get through.
        A failure here is logged, never answered: the coordinator reads the runtime's refusal, which says what to
        change."""
        try:
            self.store.clear_launch(current_ws(), caller.run_id, task, actor=agent_id(caller), reason=str(refused))
        except (BoardError, ClientError, BotoCoreError):
            logger.exception('board: a refused launch could not be cleared', extra={'task_id': task.task_id})

    def _callers_task(self, caller: Caller, task_id: str) -> Task:
        """The task the caller names (one read of its row), when the caller holds its live lease: a task that has
        not ended, its lease the caller's and not run out (or held over an open wait)."""
        task = self.store.task(current_ws(), caller.run_id, task_id)
        now = int(self.store.now().timestamp())
        if task.lease_agent != agent_id(caller) or task.state in FINAL or not (task.lease_expires >= now
                                                                               or task.waiting):
            raise BoardError('forbidden', 'knowledge is read for the task whose lease one holds')
        return task

    def _drafts_tenets(self, run_id: str, task: Task) -> bool:
        """(item 4) ``task`` is a step's of the run's flow that asserts ``tenets.recorded``: the Tenets flow's draft,
        whose understander writes the repository's tenets from its packs. Any other task, or a run with no flow (or
        a copy that cannot be read: never widened on a guess), is not."""
        if not task.flow_step:
            return False
        try:
            flow = self.flows.record.flow(current_ws(), run_id)
        except FlowError:
            return False
        step = flow.steps.get(task.flow_step) if flow is not None else None
        checks = step.params.get('assert') if step is not None else None
        return isinstance(checks, list) and any(isinstance(check, Mapping) and check.get('check') == TENETS_RECORDED
                                                for check in checks)

    def _tenets_packages(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        """``knowledge_packages`` (``{task_id}``, item 4): the packages of the run's connection with a pack, for a
        Tenets draft task only (its lease held, as for ``knowledge``), at most ``MAX_TENETS_PACKAGES``; any other
        task is refused."""
        if self.knowledge is None:
            raise BoardError('unavailable', 'the knowledge store is not configured here')
        task = self._callers_task(caller, _text(body, 'task_id'))
        if not self._drafts_tenets(caller.run_id, task):
            raise BoardError('forbidden', 'only the Tenets flow\'s draft task lists the repository\'s packages')
        listed = self._packaged(caller.run_id)
        return {'packages': list(listed[:MAX_TENETS_PACKAGES]), 'more': max(0, len(listed) - MAX_TENETS_PACKAGES)}

    def _knowledge(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        if self.knowledge is None:
            raise BoardError('unavailable', 'the knowledge store is not configured here')
        package = body.get('package', '')
        if not isinstance(package, str):
            raise BoardError('invalid', '"package" is a repository path, or \'\' for the root')
        task = self._callers_task(caller, _text(body, 'task_id'))
        # (item 4: a Tenets draft task also reads any package its run's connection has a pack of; every other task,
        # its own paths or the root, as before)
        widened = package not in task.paths()
        if widened and not (self._drafts_tenets(caller.run_id, task)
                            and package in self._packaged(caller.run_id)[:MAX_TENETS_PACKAGES]):
            raise BoardError('forbidden', 'knowledge is read only for the paths of one\'s own task, or the root')
        connection = self._meta(caller.run_id).get('connection', {}).get('S', '')
        try:   # the root's pack is the knowledge store's ROOT package ('.')
            if not connection:
                # The run's start records its connection (RunStore.start), so a run without one never gets one: a
                # conflict, never "none approved" nor a retry.
                raise BoardError('conflict', NO_START_RECORD)
            pack = self.knowledge.for_agent(current_ws(), connection, package or ROOT)
        except PackError as exc:
            if exc.kind != 'invalid':
                # An approved version whose object is missing, denied or unreadable, or whose row changed
                # (PackNotFound, PackUnavailable, PackConflict): the store's fault, so 503 (try again), never "none
                # approved" nor the caller's.
                raise BoardError('unavailable', 'the knowledge pack cannot be read right now') from exc
            raise BoardError('invalid', f'"package" is not a package with a knowledge pack: {exc}'[:MAX_TITLE]) from exc
        except LayoutError as exc:
            raise BoardError('invalid', f'"package" is not a package with a knowledge pack: {exc}'[:MAX_TITLE]) from exc
        if pack is None:
            return {'version': None}
        if widened and len(pack.text.encode()) > MAX_TENETS_PACK_BYTES:
            # (item 4: a widened read is bounded; refused whole, never cut, so the store's fences stay closed)
            raise BoardError('invalid', f'the pack of {package!r} is over the {MAX_TENETS_PACK_BYTES} bytes a Tenets '
                                        'read takes: read another package'[:MAX_TITLE])
        return {'version': pack.version, 'text': pack.text}

    def _skill(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        """``skill`` (7.50.00): the skill the caller's session runs, by the label its launch recorded on its session
        row (``skill_version``: skills/resolve.py), never one the caller names: ``{label, record}``. A label the board
        cannot serve (no session row, no label, a template this deployment no longer ships, a version not accepted)
        is refused, which the harness takes as a crash."""
        del body
        row = self.store.agent_row(current_ws(), caller.run_id, agent_id(caller))
        label = row.get('skill_version', {}).get('S', '') if row else ''
        if not label:
            raise BoardError('not_found', 'no skill is recorded for this agent\'s session')
        connection = self._meta(caller.run_id).get('connection', {}).get('S', '')
        if parse_template_label(label) is None and self.skills is None:
            raise BoardError('unavailable', 'the skills store is not configured here')
        try:
            resolved = record_for_label(label, role=caller.role, connection=connection,
                                        rows=self.skills or _NO_ROWS, templates=self.templates)
        except SkillError as exc:
            kind = skill_error_kind(exc)
            raise BoardError(kind if kind in STATUS else 'conflict', str(exc)[:MAX_TITLE]) from exc
        # (the platform's rules the harness puts around the skill: the bundle's, never a skill version's)
        return {**resolved.answer(), 'platform_rules': self.templates.platform_rules()}

    def _memory(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        """``memory`` (``{task_id}``, 7.50.00): the approved lessons the caller's task takes, from its run's
        connection's repository memories and its role's lessons there (``AgentMemoryStore.recall_for_task``, no
        person's memory), as the run's flow sets it (``memory``: flow/settings.py), fenced as data: ``{memories:
        [text]}`` (none when nothing applies or the flow turns recall off). The caller must hold the task's live
        lease, as for ``knowledge``. (8.00.00) Beside it, what the flow's memory and learning steps before the task's
        step recalled or learned for its role (``flow/step_memory.py`` ``brief``), whether or not the flow's own
        recall is on."""
        if self.memories is None:
            raise BoardError('unavailable', 'agent memory is not configured here')
        task = self._callers_task(caller, _text(body, 'task_id'))
        connection = self._meta(caller.run_id).get('connection', {}).get('S', '')
        if not connection:
            raise BoardError('conflict', NO_START_RECORD)
        try:
            settings = memory_settings(self.flows.record.definition(current_ws(), caller.run_id))
        except FlowError as exc:
            raise BoardError('conflict', f'the run\'s copy of its flow cannot be read: {exc}') from exc
        texts: list[str] = []
        if settings.recall:
            try:
                recalled = self.memories.recall_for_task(
                    current_ws(), RunContext(agent=Actor(agent_id(caller), 'agent', connection=connection),
                                          run_id=caller.run_id, role=caller.role),
                    max_memories=settings.limit, kinds=frozenset(settings.scopes))
            except AgentMemoryError as exc:
                raise BoardError('invalid', str(exc)[:MAX_TITLE]) from exc
            texts += [recalled.text] if recalled.text else []
        stepped = self._step_memory(caller, task)
        return {'memories': [*texts, *([stepped] if stepped else [])]}

    def _step_memory(self, caller: Caller, task: Task) -> str:
        """(8.00.00) What the memory and learning steps before ``task``'s step recorded for the caller's role, read
        again from the store (``step_memory.brief``); '' for a task of no step, a run with no flow, or none."""
        memories = self.memories
        if memories is None or not task.flow_step:
            return ''
        try:
            flow = self.flows.record.flow(current_ws(), caller.run_id)
        except FlowError as exc:
            raise BoardError('conflict', f'the run\'s copy of its flow cannot be read: {exc}') from exc
        if flow is None:
            return ''
        rows = self.flows.record.rows(current_ws(), caller.run_id)
        return step_brief(flow, rows, task.flow_step, caller.role,
                          lambda scope, ids: memories.memories_by_id(current_ws(), scope, ids))

    def _direction(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        """``direction`` (7.51.00): the run's current direction, for any agent of the run (``{version, text}``;
        version 0 for none). Its harness reads it when an inbox page names a newer version, and at each start."""
        del body
        found = directions.read(self.store.client, self.store.table, current_ws(), caller.run_id)
        return {'version': found.version, 'text': found.text}

    def _set_direction(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        """``set_direction`` (``{text}``, 7.51.00): the run coordinator's new version of the run's direction
        (``board/directions.py``: a create-only ``DIRECTION#v<n>`` row, META's version moved in the same write)."""
        if caller.role != COORDINATOR:
            raise BoardError('forbidden', 'only the run\'s coordinator sets its direction')
        self._meta(caller.run_id)
        found = directions.write(self.store.client, self.store.table, current_ws(), caller.run_id, _text(body, 'text'),
                                 by=agent_id(caller), at=self.store.now().isoformat())
        return {'version': found.version}

    def _steer(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        """``steer`` (``{to: {kind: agent | role, id}, text}``, 7.51.00): the run coordinator relays a person's steering
        to one agent of the run or every agent of a role, published as ``msg.steer`` from the board's source as the
        conductor (bus/senders.py ``RELAYED``: the board has checked the caller is the run's coordinator now). The
        router records it in the conversation (D4) and the delivery function wakes its addressees. ``{event_id}``."""
        if caller.role != COORDINATOR:
            raise BoardError('forbidden', 'only the run\'s coordinator relays steering')
        to = body.get('to')
        kind, target = (to.get('kind'), to.get('id')) if isinstance(to, Mapping) else (None, None)
        if kind == 'role':
            if target not in ROLES:
                raise BoardError('invalid', '"to" names a role that claims tasks')
        elif kind == 'agent':
            if not isinstance(target, str) or not ID.fullmatch(target) or target.startswith(f'{COORDINATOR}-') \
                    or self.store.agent_row(current_ws(), caller.run_id, target) is None:
                raise BoardError('invalid', '"to" names an agent of this run (not its coordinator)')
        else:
            raise BoardError('invalid', '"to" is {kind: agent | role, id}')
        try:
            text = summary_text(_text(body, 'text'))
        except MessageError as exc:
            raise BoardError('invalid', f'"text" is the instruction, at most 1 KB, nothing secret in it: {exc}') from exc
        at = self.store.now().astimezone(UTC)
        message = Message(event_id=new_event_id(), ws=current_ws(), run_id=caller.run_id, thread_id='steering',
                          attempt=0, sender=Party('conductor', agent_id(caller)), to=Party(str(kind), str(target)),
                          type='msg.steer', summary=text, at=at.strftime('%Y-%m-%dT%H:%M:%S.%fZ'))
        try:
            self.publisher.publish(message)
        except MessageError as exc:
            raise BoardError('invalid', 'the steering could not be relayed: shorten the text') from exc
        except PublishError as exc:
            raise BoardError('unavailable', 'the steering was not relayed: retry') from exc
        return {'event_id': message.event_id, 'to': {'kind': kind, 'id': target}}

    def _direct(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any] | None:
        """The ops answered directly, with no board event (None: not one of them): the reads, and the launch, whose
        record is the task's history row and whose agent speaks for itself once it runs; the steering relay, which
        publishes its own message, and the run's direction."""
        readers = {'inbox': self._inbox, 'knowledge': self._knowledge, 'knowledge_packages': self._tenets_packages,
                   'launch': self._launch, 'flow': self._flow,
                   'step': self._step, 'skill': self._skill, 'memory': self._memory, 'direction': self._direction,
                   'set_direction': self._set_direction, 'steer': self._steer}
        op = body.get('op')
        if op == 'tasks':
            return self._tasks(caller)
        return readers[op](caller, body) if isinstance(op, str) and op in readers else None

    def _inbox(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
        after, limit = _int(body, 'after', 0), _int(body, 'limit', MAX_LIMIT)
        if after < 0 or not 1 <= limit <= MAX_LIMIT:
            raise BoardError('invalid', f'"after" is a seq (0 or more) and "limit" 1 to {MAX_LIMIT}')
        page = self.inbox.read(current_ws(), caller.run_id, role=caller.role, agent=agent_id(caller), after=after,
                               limit=limit)
        # (the run's direction version, 7.51.00: the harness reads the direction again only when it moved)
        return {**page, 'direction': directions.current_version(self.store.meta(current_ws(), caller.run_id))}

    def _post(self, caller: Caller, body: Mapping[str, Any]) -> Outcome:
        role = _post_role(body)
        if role not in POSTERS.get(caller.role, frozenset()):
            raise BoardError('forbidden', f'a {caller.role} does not post {role} tasks')
        actor = agent_id(caller)
        posted = _post(self.store, self.flows, caller.run_id, body, role=role, actor=actor, poster=caller.role)
        # An equivalent task still open may be a retry whose first event was lost: publish it again (same id), while
        # the post is still its last change (after a person's priority, say, it would be a new event, not a retry)
        # and it was this caller's (another's post, a person's above all, is never published as this agent's).
        return Outcome(posted.task,
                       publish=posted.created or (posted.task.posted_by == actor and _post_is_last(posted.task)),
                       duplicate=not posted.created)

    def operate(self, caller: Caller, body: Mapping[str, Any]) -> Outcome:
        op = body.get('op')
        if op == 'post':
            return self._post(caller, body)
        task_id = _text(body, 'task_id')
        agent = agent_id(caller)
        if op == 'claim':
            return Outcome(self.store.claim(current_ws(), caller.run_id, task_id, role=caller.role, agent=agent),
                           run=_run_facts(self.store.meta(current_ws(), caller.run_id)))
        epoch = _int(body, 'epoch', 0)
        if op == 'renew':
            return Outcome(self.store.renew(current_ws(), caller.run_id, task_id, agent=agent, epoch=epoch),
                           publish=False)
        if op == 'progress':
            waiting = body.get('waiting', False)
            if not isinstance(waiting, bool):
                raise BoardError('invalid', '"waiting" is true or false')
            task = self.store.progress(current_ws(), caller.run_id, task_id, agent=agent, epoch=epoch,
                                       step=_text(body, 'step'), waiting=waiting)
            return Outcome(task, event=_progress_event(task, caller.run_id))
        if op == 'move':
            keys = body.get('result_keys', [])
            if not isinstance(keys, list):
                raise BoardError('invalid', '"result_keys" is a list')
            return Outcome(self.store.move(current_ws(), caller.run_id, task_id, agent=agent, epoch=epoch,
                                           to_state=_text(body, 'to'), result_keys=keys))
        raise BoardError('invalid', 'op is post, claim, renew, progress, move, inbox, knowledge, skill, memory, tasks, '
                                    'launch, flow, step, direction, set_direction or steer')

    def _current_coordinator(self, caller: Caller) -> None:
        """A coordinator acts only while it is the run's: the coordinate task's recorded coordinator at the task's
        attempt. Once the task is re-posted (and a new coordinator recorded on it, ``BoardStore.launch_coordinator``),
        the replaced one's session is refused every op, its claim included. A run whose start wrote no coordinate
        task (the runtime before its merge) has only its start's coordinator, so the role is all there is to check."""
        try:
            task = self.store.task(current_ws(), caller.run_id, COORDINATE_TASK)
        except BoardError as exc:
            if exc.kind != 'not_found':
                raise
            return
        # (A read before the op: an op racing a re-post can still go through once; the coordinate task's claim, the
        # one that would give it the run again, repeats the check in its own write, BoardStore.claim.)
        if (task.launched_agent, task.launched_attempt) != (agent_id(caller), task.attempt):
            raise BoardError('forbidden', 'the run has another coordinator now: this one stops')

    def handle_request(self, caller: Caller, raw_body: Any) -> dict[str, Any]:
        try:
            if caller.role == COORDINATOR:
                self._current_coordinator(caller)
            body = _object(raw_body)
            op = body.get('op')
            if not (isinstance(op, str) and op in READ_OPS) and (refused := write_refusal()) is not None:
                return refused   # M3's freeze, or the move before the scope is default's (engineering/freeze.py)
            direct = self._direct(caller, body)
            if direct is not None:
                return _answer(200, direct)
            outcome = self.operate(caller, body)
        except BoardError as exc:
            return _answer(STATUS[exc.kind], {'error': str(exc)})
        except LaunchFailed:
            logger.exception('board: the runtime could not be reached')
            return _answer(503, {'error': 'the runtime could not be reached: retry'})
        except (ClientError, BotoCoreError):
            logger.exception('board: the table refused a call')
            return _answer(503, {'error': 'the board could not be reached: retry'})
        task = outcome.task
        if outcome.publish:
            try:
                self.publisher.publish(outcome.event or _event(task, caller.run_id))
            except MessageError:
                logger.exception('board: an event did not pass the schema', extra={'task_id': task.task_id})
                return _answer(400, {'error': 'the board changed but its event could not be built: shorten the text'})
            except PublishError:   # (refused, or the bus's call failed: EventBridgePublisher.publish)
                logger.exception('board: the bus refused an event', extra={'task_id': task.task_id})
                return _answer(503, {'error': 'the board changed but its event was not published: retry'})
        return _answer(200, {'task': task.view(), 'agent': agent_id(caller), 'duplicate': outcome.duplicate,
                             **({'run': dict(outcome.run)} if outcome.run is not None else {})})


@dataclass(frozen=True)
class PersonBoard:
    """A person's board actions (plan v3 4.3): post, re-prioritise, block or take a task, and move a task they took or
    give it back (release).

    The board's side of them, for a direct invoke of an administrator acting for themselves (``person_request``).
    Each change is the board store's own conditional write, with a history row naming ``human:<subject>`` (D1, D4),
    then the board's ``task.*`` event, to be published from the API's own source (``voc.engineering/api``) with
    ``from.kind`` human. Since 7.51.02 the bus takes only a person's steering and answers from that source
    (bus/senders.py ``API_TYPES``, and the API role's grant), so the Agents API never asks for them: its two routes,
    which answered 503 on every deployment, are gone (7.58.00), and only its ``go`` reaches the board. A failed publish
    raises after the row is written; a retry is the same change, so the same event (a redelivery). Never the
    coordinate task (signal the run instead)."""

    store: BoardStore
    publisher: Publisher
    #: The run's flow as the board reads it (its gate records too, where the board's role reads them).
    flows: FlowGuard | None = None

    def post(self, run_id: str, body: Mapping[str, Any], subject: str) -> dict[str, Any]:
        """``{role, title, spec, priority?, parent_task?}``: any role that claims tasks, within the run's caps (the
        same dedupe as an agent's post: an equal task still under way is answered, ``duplicate``). Published to its
        role like any post: when it is new, or their own post retried while it is still its last change (the same event again);
        never someone else's equal task, whose event is theirs."""
        actor = PERSON_PREFIX + subject
        posted = _post(self.store, self.flows or FlowGuard(self.store), run_id, body, role=_post_role(body),
                       actor=actor, poster=COORDINATOR, person=True)
        task = posted.task
        if posted.created or (task.posted_by == actor and _post_is_last(task)):
            self.publisher.publish(replace(_event(task, run_id), sender=Party('human', subject)))
        return {'task': task.view(), 'duplicate': not posted.created}

    def act(self, run_id: str, task_id: str, action: str, body: Mapping[str, Any], subject: str) -> dict[str, Any]:
        """``priority {priority}``, ``block {reason, over?}``, ``take {over?}`` (``over``: end another person's hold) or
        ``move {to}`` (only a task they took, at its attempt) or ``release`` (a task they took, open again at its
        next attempt: published to its role, as a re-post) on a task that has not ended. Published to the run
        (``_person_event``) when the task's last change is theirs and this action (``updated_op``): this one, or
        their own earlier try of it (the same event again); a change already there by someone else, or a no-op
        after another change of theirs (a priority it already has after their take), is answered and publishes
        nothing."""
        actor = PERSON_PREFIX + subject
        if action == 'priority':
            if 'priority' not in body:
                raise BoardError('invalid', '"priority" is a whole number')
            task = self.store.reprioritise(current_ws(), run_id, task_id, priority=_int(body, 'priority', 0), actor=actor)
        elif action == 'block':
            task = self.store.block(current_ws(), run_id, task_id, reason=_text(body, 'reason'), actor=actor,
                                    over=_over(body))
        elif action == 'take':
            task = self.store.take(current_ws(), run_id, task_id, actor=actor, over=_over(body))
        elif action == 'move':
            to_state = _text(body, 'to')
            if to_state == NEEDS_HUMAN:   # (a person's "needs a person" always says why: D4)
                raise BoardError('invalid', 'a task needs a person by block, with a reason: not by a move')
            held = self.store.task(current_ws(), run_id, task_id)
            if held.lease_agent != actor:
                raise BoardError('forbidden', 'only a task you took is moved by you: take it first')
            task = self.store.move(current_ws(), run_id, task_id, agent=actor, epoch=held.attempt,
                                   to_state=to_state, result_keys=())
        elif action == 'release':
            task = self.store.release(current_ws(), run_id, task_id, actor=actor)
        else:
            raise BoardError('invalid', 'the action is one of block, move, priority, release, take')
        # Only a change of theirs is published: this one, or their earlier try of it (the same op and time, so the
        # same event id). A no-op answered as it is (a priority it already has, say) writes nothing and says nothing.
        if (task.updated_by, task.updated_op) == (actor, action):
            # A release is open for its role again, as a re-post: the role is told (task.posted), as the person.
            event = (replace(_event(task, run_id), sender=Party('human', subject)) if action == 'release'
                     else _person_event(task, run_id, subject, action))
            self.publisher.publish(event)
        return {'task': task.view()}


_api: BoardApi | None = None


def launch_client_config() -> Any:
    """The board's Lambda client for the runtime's launch: it waits up to ``LAUNCH_READ_TIMEOUT_SECONDS`` and never
    retries by itself (botocore retries a read timeout, which would start the launch a second time)."""
    from botocore.config import Config
    return Config(read_timeout=LAUNCH_READ_TIMEOUT_SECONDS, connect_timeout=5, retries={'total_max_attempts': 1})


def _from_environment() -> BoardApi:
    import boto3

    from engineering.agent_memory.store import AgentMemoryStore
    from engineering.knowledge.store import PackStore
    from engineering.skills.store import SkillStore
    from engineering.workspace.store import WorkspaceStore
    from shared.aws import get_dynamodb_client, get_eventbridge_client, get_s3_client

    client, table = get_dynamodb_client(), os.environ['ENGINEERING_TABLE']
    runtime, bucket = os.environ.get('ENGINEERING_RUNTIME_FUNCTION', ''), os.environ.get('ENGINEERING_WORKSPACE_BUCKET', '')
    # No ListBucket on its role: a pack object or a gate record never written reads as denied, so as missing.
    workspace = WorkspaceStore(get_s3_client(), bucket, denied_is_missing=True) if bucket else None
    knowledge = PackStore(client, table, workspace) if workspace is not None else None
    lambdas = boto3.client('lambda', config=launch_client_config()) if runtime else None
    return BoardApi(BoardStore(client, table, new_id=new_event_id),
                    EventBridgePublisher(get_eventbridge_client(), os.environ['ENGINEERING_BUS_NAME'], BOARD_SOURCE),
                    Inbox(client, table),
                    launcher=LambdaLauncher(lambdas, runtime) if lambdas is not None else None,
                    knowledge=knowledge,
                    images=frozenset(filter(None, os.environ.get('ENGINEERING_IMAGE_LANGUAGES', '').split(','))),
                    gate_records=(lambda key: read_gate_record(workspace, key)) if workspace is not None else None,
                    # The skills a session's recorded label names, and the approved lessons its task recalls (read
                    # only: its role's statements deny it any write of their partitions, engineering-bus.ts).
                    skills=SkillStore(client, table),
                    # (a role's lessons and the repository's only: no person is looked up here)
                    memory=AgentMemoryStore(client, table, is_user=lambda _user: False),
                    # (a done step's recorded outputs, for its assertions: never a transcript or a checkpoint)
                    outputs=workspace.read_bytes if workspace is not None else None,
                    # (8.00.00: a ready memory or learning loop step, run by the runtime on the launches' own grant)
                    steps=LambdaStepRunner(lambdas, runtime) if lambdas is not None else None)


class _Kept:
    """A person's events, kept to hand back: the Agents API publishes them as the person, from its own source (the
    bus takes a person's ``task.*`` only from there)."""

    def __init__(self) -> None:
        self.messages: list[Message] = []

    def publish(self, message: Message) -> object:
        self.messages.append(message)
        return None


def person_request(store: BoardStore, request: Mapping[str, Any], flows: FlowGuard | None = None) -> dict[str, Any]:
    """A person's board action (``{op: post|act|go, run_id, subject, body, task_id?, action?}``; ``go`` is a person's
    go on the run, ``BoardStore.person_go``, the one the Agents API asks since 7.58.00: ``PersonBoard``; since 8.00.00
    a body naming a ``step`` is that committing step's go, ``step_go.py``)
    through a direct invoke of this function, never its URL: the agent roles may invoke it only through the URL, so a
    direct invoke is the API's role, which has checked the person is an administrator acting for themselves and the
    run is open. The board's own role writes the change (the API's role writes no board row), and the events it
    makes are handed back for the API to publish: ``{status: ok, answer, events}``, or ``{status: refused, kind,
    message}``."""
    op, run_id, subject, body = (request.get(key) for key in ('op', 'run_id', 'subject', 'body'))
    # (the subject by the bus's own id rule: one its event could not carry is refused before anything is written)
    if not (isinstance(run_id, str) and ULID.fullmatch(run_id) and isinstance(subject, str) and ID.fullmatch(subject)
            and isinstance(body, Mapping)):
        return {'status': 'refused', 'kind': 'invalid', 'message': 'a person request names a run, a subject and a body'}
    kept = _Kept()
    people = PersonBoard(store, kept, flows)
    try:
        if op == 'post':
            answer = people.post(run_id, body, subject)
        elif op == 'act' and isinstance(task_id := request.get('task_id'), str) \
                and isinstance(action := request.get('action'), str):
            answer = people.act(run_id, task_id, action, body, subject)
        elif op == 'go':
            # A person's go on the run (the row is the record: no board event, nothing for the API to publish), or
            # (8.00.00, G173) on one committing step of an AI-assisted run, which writes the run's too (step_go.py).
            reason, step = _text(body, 'reason', required=False), _text(body, 'step', required=False)
            given = (step_go(store, flows, current_ws(), run_id, step, actor=PERSON_PREFIX + subject, reason=reason)
                     if step else store.person_go(current_ws(), run_id, actor=PERSON_PREFIX + subject, reason=reason))
            answer = {'go': given.view()}
        else:
            return {'status': 'refused', 'kind': 'invalid',
                    'message': 'op is post, go, or act with a task_id and an action'}
    except Refused as refused:
        return {'status': 'refused', 'kind': refused.kind, 'message': str(refused)}
    except (ClientError, BotoCoreError):
        logger.exception('board: the table refused a person\'s action')
        return {'status': 'refused', 'kind': 'unavailable', 'message': 'the board could not be reached: retry'}
    return {'status': 'ok', 'answer': answer, 'events': [message.to_dict() for message in kept.messages]}


def _built() -> BoardApi:
    """The warm container's clients, built once."""
    global _api
    if _api is None:
        _api = _from_environment()
    return _api


def _run_scope(run_id: str) -> str:
    """The run's own engineering scope (8.00.00: its routing row, shared/engineering_run_scopes.py; a run with none is
    the deployment's): the board acts on a run's rows only in the workspace the run was started in."""
    return scope_of_run_here(run_id)


def _person_in_run_scope(built: BoardApi, person: Mapping[str, Any], named: object) -> dict[str, Any]:
    """A person's request, in its run's own scope; refused when the Agents API's request names another scope (its
    ``engineering_scope``: the workspace it resolved), so no workspace's person acts on another's run. A request that
    names none is the deployment's own (``scope_of_event``, as every receiver reads it), so it reaches only the
    deployment's runs, never a workspace's (the PR #606 review: D8 held here too, not only by the Agents API)."""
    run_id = person.get('run_id')
    if not (isinstance(run_id, str) and ULID.fullmatch(run_id)):
        return person_request(built.store, person, built.flows)   # (refused there, before anything is read)
    try:
        scope = _run_scope(run_id)
    except (ClientError, BotoCoreError, RunScopeError):
        logger.exception('board: the run\'s workspace could not be read')
        return {'status': 'refused', 'kind': 'unavailable', 'message': 'the board could not be reached: retry'}
    try:
        asked = scope_of_event({SCOPE_FIELD: named})
    except ValueError:
        asked = None   # a malformed scope: no run is in it
    if asked != scope:
        return {'status': 'refused', 'kind': 'not_found', 'message': 'no such run'}
    with use_scope(scope):
        return person_request(built.store, person, built.flows)


@metrics.log_metrics   # (the workspace store's count of denied reads taken as missing, from `knowledge`)
def handler(event: Mapping[str, Any], context: Any) -> dict[str, Any]:
    if 'requestContext' not in event and isinstance(person := event.get('person'), Mapping):
        # A direct invoke (no function URL's request context): only the Agents API's role may make one.
        return _person_in_run_scope(_built(), person, event.get(SCOPE_FIELD))
    try:
        caller = caller_from_event(event, os.environ['AGENT_ROLE_NAME_PATTERN'],
                                   own_account(getattr(context, 'invoked_function_arn', '')))
    except UnknownCaller:
        return _answer(403, {'error': 'only an agent of a run may use the board'})
    api = _built()
    try:
        scope = _run_scope(caller.run_id)
    except (ClientError, BotoCoreError, RunScopeError):
        logger.exception('board: the run\'s workspace could not be read')
        return _answer(503, {'error': 'the board could not be reached: retry'})
    with use_scope(scope):   # (the agent's run, from its session name: its rows and events in its own workspace)
        return api.handle_request(caller, _raw_body(event))


def _raw_body(event: Mapping[str, Any]) -> Any:
    """The request's body as text: a function URL base64-encodes a body it does not take for text."""
    body = event.get('body')
    if event.get('isBase64Encoded') and isinstance(body, str):
        try:
            return base64.b64decode(body, validate=True).decode()
        except (ValueError, UnicodeDecodeError):
            return None
    return body

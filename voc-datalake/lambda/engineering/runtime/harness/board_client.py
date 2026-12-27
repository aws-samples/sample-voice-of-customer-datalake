"""The harness's board and inbox: its ``ports.Board`` and ``ports.Inbox`` on the board API's function URL.

Inside the session, as the agent's own session (the launcher's role session, ``credential_process``): every call is
an IAM-signed POST (SigV4, service ``lambda``) to the board's function URL, whose host the runtime adds to the
agent's egress by name (``VOC_BOARD_URL``). The board takes the caller's run, role and agent from that session, so
nothing the session sends can name another's. The brief is the task as the board answers its holder's claim (a
fresh start's; a continuation's is in its checkpoint); the lease's epoch, the task's attempt, goes with every
heartbeat, progress report and move. The inbox is read after a cursor (the run's
write-order numbers, ``board/inbox.py``) and each notice kept once by its event id: two deliveries may commit their
numbers out of order, so the board re-reads a window below the cursor on every page.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Final, Protocol
from urllib.parse import urlsplit

from engineering.runtime.checkout import check_sparse_path
from engineering.runtime.harness.ports import (
    PAUSE,
    SAVE,
    Direction,
    InboxMessage,
    SkillAnswer,
    TaskBrief,
    TaskSummary,
)
from engineering.runtime.interface import FUNCTION_URL_RE, RuntimeRefused
from engineering.runtime.outputs import PULL_REQUEST_DRAFT, PULL_REQUEST_READY

#: How a run's pull request may open, as a brief takes it (META's ``pull_request``).
PULL_REQUEST_MODES: Final = frozenset({PULL_REQUEST_READY, PULL_REQUEST_DRAFT})
#: The board API's own limit on a page of the inbox.
PAGE: Final = 50
#: Pages read per ``take`` at most: the rest waits for the next one (a tool call, a turn).
MAX_PAGES: Final = 4
TIMEOUT_SECONDS: Final = 30
#: A launch's wait: above the board function's own limit (120 s, engineering-bus.ts; it waits up to 100 s for the
#: runtime), so the board's answer always arrives first. A retry after a lost answer is safe: the runtime answers the
#: session it has, or refuses (409) while the first launch still starts the session.
LAUNCH_TIMEOUT_SECONDS: Final = 125
MAX_ANSWER_BYTES: Final = 1024 * 1024
#: The platform rules' text the skill's answer carries at most (the bundle's ``platform_rules``).
MAX_RULES: Final = 20_000
#: The run's direction's text the harness takes at most (the board's own bound: board/directions.py).
MAX_DIRECTION: Final = 2_000
#: The inbox types the harness acts on itself; any other is shown to the model as data (its type is its kind).
ACTED_ON: Final = {'signal.save': SAVE, 'signal.pause': PAUSE}
#: The waits before each retry of a 503 or a lost connection (seconds).
RETRY_WAITS: Final = (1.0, 3.0)
#: The board's re-read window below the cursor, on every page (rows.TAIL_WINDOW): the done ids a checkpoint keeps
#: reach back that far.
TAIL_WINDOW: Final = 20
#: The done ids a checkpoint keeps at most (those its continuation can meet again): far more than a run's notices
#: between two saves of an agent's notes, within the checkpoint's size.
KEPT_SEEN: Final = 2000


class BoardRefused(RuntimeError):
    """The board answered with an error (its status and its message): a refusal, never retried here."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(f'the board answered {status}: {message}')
        self.status = status


class Transport(Protocol):
    def post(self, body: dict[str, Any]) -> dict[str, Any]:
        """One call of the board API: its answer, or ``BoardRefused``."""
        ...


@dataclass(frozen=True)
class SignedTransport:
    """POSTs to the board's function URL, signed with the agent's own credentials (botocore's chain)."""

    url: str
    region: str
    credentials: Any
    sleep: Callable[[float], None] = time.sleep

    def post(self, body: dict[str, Any]) -> dict[str, Any]:
        """One call, retried on the board's 503 ("retry") or a lost connection, twice, backing off: every op is
        idempotent (a renew, a progress report, a move or a claim done twice is done once)."""
        for wait in (*RETRY_WAITS, None):
            try:
                return self._post(body)
            except BoardRefused as refused:
                if refused.status != 503 or wait is None:
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if wait is None:
                    raise
            self.sleep(wait)
        raise AssertionError('unreachable')  # pragma: no cover

    def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        prepared = signed_post(self.url, self.region, self.credentials, body)
        timeout = LAUNCH_TIMEOUT_SECONDS if body.get('op') == 'launch' else TIMEOUT_SECONDS
        try:
            with _OPENER.open(prepared, timeout=timeout) as answer:
                return _json(answer.read(MAX_ANSWER_BYTES + 1))
        except urllib.error.HTTPError as error:
            answer = _json(error.read(MAX_ANSWER_BYTES + 1))
            raise BoardRefused(error.code, str(answer.get('error', 'refused'))[:300]) from error


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is refused, never followed: the signed request (its Authorization) never follows one to another
    host. Each client names its own refusal (``refused``)."""

    @staticmethod
    def refused(code: int) -> Exception:
        return BoardRefused(code, 'the board answered with a redirect')

    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> None:
        del req, fp, msg, headers, newurl
        raise self.refused(code)


_NoRedirect: Final = NoRedirect


_OPENER: Final = urllib.request.build_opener(_NoRedirect)


def json_object(raw: bytes, limit: int, refused: Callable[[str], Exception]) -> dict[str, Any]:
    """``raw`` as a JSON object; ``refused(reason)`` is raised for an answer over ``limit`` bytes, not JSON, or not
    an object (the board's answers and the broker's)."""
    if len(raw) > limit:
        raise refused('the answer is over its limit')
    try:
        answer = json.loads(raw or b'{}')
    except ValueError as error:
        raise refused('the answer is not JSON') from error
    if not isinstance(answer, dict):
        raise refused('the answer is not an object')
    return answer


def _json(raw: bytes) -> dict[str, Any]:
    return json_object(raw, MAX_ANSWER_BYTES, lambda reason: BoardRefused(502, reason))


def signed_post(url: str, region: str, credentials: Any, body: dict[str, Any]) -> urllib.request.Request:
    """A POST of ``body`` (compact JSON) to the function URL ``url``, signed with ``credentials`` (SigV4, service
    ``lambda``: the session's token and the date go with it, signed): the board's calls and the broker's
    (``broker_client.py``)."""
    from botocore.auth import SigV4Auth
    from botocore.awsrequest import AWSRequest

    url = board_url(url)  # https and the function URL's host only: never file: or another scheme
    data = json.dumps(body, separators=(',', ':')).encode()
    request = AWSRequest(method='POST', url=url, data=data, headers={'Content-Type': 'application/json'})
    SigV4Auth(credentials.get_frozen_credentials(), 'lambda', region).add_auth(request)
    return urllib.request.Request(url, data=data, method='POST',  # noqa: S310 - https, checked above
                                  headers=dict(request.headers.items()))


def run_facts(raw: object) -> dict[str, Any]:
    """The run's facts a brief takes (7.71.02, ``TaskBrief.issue`` and ``pull_request``; 8.00.00 ``review``), from the
    board's claim answer or a checkpoint's saved brief: an issue's or a reviewed pull request's number from 1, a pull
    request mode the broker knows; anything else is left out (none: the opening names nothing)."""
    facts = raw if isinstance(raw, dict) else {}
    issue, mode, review = facts.get('issue'), facts.get('pull_request'), facts.get('review')
    return {**({'issue': issue} if type(issue) is int and issue > 0 else {}),
            **({'pull_request': mode} if mode in PULL_REQUEST_MODES else {}),
            **({'review': review} if type(review) is int and review > 0 else {})}


def task_shard(raw: object) -> str:
    """(7.216.00) A brief's map shard (``TaskBrief.shard``), from the board's claim, a checkpoint's saved brief or the
    tool server's environment: a plain repository path (``.`` for the root); anything else is none ('')."""
    if not isinstance(raw, str) or not raw:
        return ''
    try:
        return check_sparse_path(raw)
    except RuntimeRefused:
        return ''


def board_url(url: str) -> str:
    """A platform function URL (the board's, the broker's), as the runtime hands it: https, a function URL's own host,
    nothing else."""
    parts = urlsplit(url)
    if (parts.scheme != 'https' or not FUNCTION_URL_RE.match(parts.hostname or '') or parts.port is not None
            or parts.username or parts.query or parts.fragment or parts.path not in ('', '/')):
        raise ValueError(f'{url!r} is not a function URL')
    return f'https://{parts.hostname}/'


@dataclass
class BoardHttp:
    """``ports.Board`` on the board API: the brief from the holder's claim, the epoch kept for the lease's calls."""

    transport: Transport
    run_id: str
    task_id: str
    #: The lease's epoch: the task's attempt (the board's claim sets it so).
    epoch: int

    def _own(self, run_id: str, task_id: str) -> None:
        if (run_id, task_id) != (self.run_id, self.task_id):
            raise ValueError('the harness reaches its own task only')

    def _claim(self) -> tuple[dict[str, Any], dict[str, Any]]:
        """The holder's claim: the task (the lease's epoch kept for the lease's calls) and the run's facts the board
        read with it (7.71.02: ``run``, its issue and how its pull request opens; ``{}`` when it sent none)."""
        answer = self.transport.post({'op': 'claim', 'task_id': self.task_id})
        task = answer.get('task')
        lease = task.get('lease') if isinstance(task, dict) else None
        if not isinstance(task, dict) or not isinstance(lease, dict) or not isinstance(lease.get('epoch'), int):
            raise BoardRefused(502, 'the claim answered no lease')
        self.epoch = int(lease['epoch'])
        run = answer.get('run')
        return task, run if isinstance(run, dict) else {}

    def brief(self, *, run_id: str, task_id: str) -> TaskBrief:
        self._own(run_id, task_id)
        task, run = self._claim()
        if task.get('state') == 'claimed':
            # Briefed: the work starts (a continuation reads its brief in its checkpoint, and claims nothing).
            self.move(run_id, task_id, to_state='in_progress')
        spec = task.get('spec')
        instructions = spec.get('instructions') if isinstance(spec, dict) else None
        # The submitted patch the task is about (a gate's: the harness applies it before the session starts).
        patch = spec.get('patch') if isinstance(spec, dict) else None
        # (a child run's task starts from its seed: harness/seed.py, checked again where it is read)
        seeded = spec.get('seed_key') if isinstance(spec, dict) else None
        return TaskBrief(task_id=task_id, title=str(task.get('title', '')),
                         instructions=instructions if isinstance(instructions, str) else json.dumps(spec,
                                                                                                    sort_keys=True),
                         patch=patch if isinstance(patch, str) else '',
                         seed_key=seeded if isinstance(seeded, str) else '', shard=task_shard(task.get('shard')),
                         **run_facts(run))

    def heartbeat(self, *, run_id: str, task_id: str, agent_id: str) -> None:
        del agent_id  # the board takes the agent from the caller's session
        self._own(run_id, task_id)
        self.transport.post({'op': 'renew', 'task_id': task_id, 'epoch': self.epoch})

    def progress(self, run_id: str, task_id: str, agent_id: str, step: str, *, waiting: bool = False) -> None:
        """Report progress on the task; ``waiting`` opens a wait on the lease (7.54.00: the coordinator's
        ``wait_for_agents``, the supervisor's wait clocks), and a report without it closes the wait."""
        del agent_id
        self._own(run_id, task_id)
        self.transport.post({'op': 'progress', 'task_id': task_id, 'epoch': self.epoch, 'step': step,
                             'waiting': waiting})

    def move(self, run_id: str, task_id: str, *, to_state: str, result_keys: tuple[str, ...] = ()) -> None:
        """Move the task on; ``result_keys``: the agent's own outputs of this attempt, recorded on the task (the board
        takes only the caller's own workspace keys of the lease's attempt)."""
        self._own(run_id, task_id)
        self.transport.post({'op': 'move', 'task_id': task_id, 'epoch': self.epoch, 'to': to_state,
                             'result_keys': list(result_keys)})

    def skill(self, *, run_id: str, role: str) -> SkillAnswer:
        """The skill this session runs, by the label its launch recorded (the board's ``skill``: the session names
        none). An answer off its shape, or the skill of another role than ``role``, is ``BoardRefused`` (502): a
        crash, never a fallback."""
        if run_id != self.run_id:
            raise ValueError('the harness reaches its own run only')
        answer = self.transport.post({'op': 'skill'})
        label, record = answer.get('label'), answer.get('record')
        if not isinstance(label, str) or not label or not isinstance(record, dict) or record.get('name') != role:
            raise BoardRefused(502, f'the board answered no skill of the {role} role')
        rules = answer.get('platform_rules')
        return SkillAnswer(label=label, record=record,
                           platform_rules=rules if isinstance(rules, str) and len(rules) <= MAX_RULES else '')

    def memory(self, *, run_id: str, task_id: str) -> tuple[str, ...]:
        """The approved lessons of the task (the board's ``memory``), each as data; none when nothing applies."""
        self._own(run_id, task_id)
        memories = self.transport.post({'op': 'memory', 'task_id': task_id}).get('memories')
        if not isinstance(memories, list) or not all(isinstance(text, str) for text in memories):
            raise BoardRefused(502, 'the board answered no memories')
        return tuple(text for text in memories if text)

    def direction(self, *, run_id: str) -> Direction:
        """The run's direction (the board's ``direction``): its version (0: none) and its text."""
        if run_id != self.run_id:
            raise ValueError('the harness reaches its own run only')
        answer = self.transport.post({'op': 'direction'})
        version, text = answer.get('version'), answer.get('text')
        if not isinstance(version, int) or isinstance(version, bool) or version < 0 or not isinstance(text, str):
            raise BoardRefused(502, 'the board answered no direction')
        return Direction(version=version, text=text[:MAX_DIRECTION])


@dataclass
class InboxHttp:
    """``ports.Inbox`` on the board API's ``inbox`` op: read after a cursor, each notice taken once in a session;
    the cursor a checkpoint saves stops before the oldest notice taken and not yet done, so what never reached the
    model is read again from the board by a continuation (which skips the ids saved as done)."""

    transport: Transport
    run_id: str
    agent_id: str
    #: Where the next read starts.
    after: int = 0
    #: Every event id taken in this session (and those a checkpoint said were done).
    seen: dict[str, None] = field(default_factory=dict)
    #: Taken and not yet done: event id -> its number.
    open: dict[str, int] = field(default_factory=dict)
    #: Done: event id -> its number.
    finished: dict[str, int] = field(default_factory=dict)
    #: The run's direction version the last page named (7.51.00; 0 for none).
    version: int = 0

    def direction(self) -> int:
        return self.version

    def done(self, event_ids: list[str]) -> None:
        for event_id in event_ids:
            seq = self.open.pop(event_id, None)
            if seq is not None:
                self.finished[event_id] = seq

    def cursor(self) -> dict[str, Any]:
        """Up to just before the oldest notice not yet done (or the read cursor), and every id done the
        continuation's read can meet again (those after it, and the board's window below the cursor): it reads from
        there and skips those, a pause or a save never acted on twice."""
        # Never past the read cursor: the board answers a window below it on every page, which a late delivery can
        # commit into.
        after = max(0, min(self.after, min(self.open.values()) - 1) if self.open else self.after)
        done = [event_id for event_id, seq in self.finished.items() if seq > after - TAIL_WINDOW]
        return {'after': after, 'done': [{'id': event_id, 'seq': self.finished[event_id]}
                                         for event_id in done[-KEPT_SEEN:]]}

    def resume(self, cursor: object) -> None:
        """Start from a checkpoint's cursor; one that is not a cursor is ignored (read from the start)."""
        if not isinstance(cursor, dict):
            return
        after, finished = cursor.get('after'), cursor.get('done')
        if (isinstance(after, int) and after >= 0 and isinstance(finished, list)
                and all(isinstance(item, dict) and isinstance(item.get('id'), str) and isinstance(item.get('seq'), int)
                        for item in finished)):
            self.after = after
            self.finished = {item['id']: item['seq'] for item in finished[-KEPT_SEEN:]}
            self.seen = dict.fromkeys(self.finished)

    def take(self, *, run_id: str, agent_id: str) -> list[InboxMessage]:
        if (run_id, agent_id) != (self.run_id, self.agent_id):
            raise ValueError('the harness reads its own inbox only')
        taken: list[InboxMessage] = []
        for _ in range(MAX_PAGES):
            page = self.transport.post({'op': 'inbox', 'after': self.after, 'limit': PAGE})
            messages, after = page.get('messages'), page.get('next')
            if not isinstance(messages, list) or not isinstance(after, int) or after < 0:
                raise BoardRefused(502, 'the inbox answered no page')
            version = page.get('direction', 0)
            if isinstance(version, int) and not isinstance(version, bool) and version > self.version:
                self.version = version
            for notice in messages:
                taken.extend(self._new(notice))
            moved, self.after = after != self.after, after
            if not moved or len(messages) < PAGE:
                break
        return taken

    def _new(self, notice: Any) -> list[InboxMessage]:
        if (not isinstance(notice, dict) or not isinstance(notice.get('event_id'), str)
                or not isinstance(notice.get('seq'), int) or notice['event_id'] in self.seen):
            return []
        event_id = notice['event_id']
        self.seen[event_id] = None
        self.open[event_id] = notice['seq']
        kind = str(notice.get('type', ''))
        sender = notice.get('from')
        said_by = str(sender.get('id', ''))[:128] if isinstance(sender, dict) else ''
        return [InboxMessage(kind=ACTED_ON.get(kind, kind), summary=str(notice.get('summary', '')), event_id=event_id,
                             sender=said_by)]


@dataclass
class BoardPlanner:
    """``ports.Planner`` on the board API (the coordinator's ops: the board refuses anyone else): the run's tasks,
    posting one, launching its agent on the run's connection and commit (the board's, never the session's)."""

    transport: Transport
    run_id: str

    def _own(self, run_id: str) -> None:
        if run_id != self.run_id:
            raise ValueError('the harness plans its own run only')

    def tasks(self, *, run_id: str) -> list[TaskSummary]:
        self._own(run_id)
        listed = self.transport.post({'op': 'tasks'}).get('tasks')
        if not isinstance(listed, list):
            raise BoardRefused(502, 'the board answered no task list')
        summaries: list[TaskSummary] = []
        for task in listed:
            if not isinstance(task, dict):
                continue
            # A finished task's recorded outputs (a fixer's or builder's: its submitted patch).
            outputs = task.get('result_keys')
            summaries.append(TaskSummary(
                task_id=str(task.get('task_id', '')), role=str(task.get('role', '')), title=str(task.get('title', '')),
                state=str(task.get('state', '')), attempt=int(task.get('attempt', 1)),
                step=str(task.get('flow_step') or ''),
                result_keys=tuple(key for key in outputs if isinstance(key, str)) if isinstance(outputs, list) else (),
                agent=str(task.get('agent') or '')[:128]))
        return summaries

    def post(self, *, run_id: str, role: str, title: str, instructions: str, paths: tuple[str, ...],
             step: str = '', shard: str = '', patch: str = '') -> str:
        self._own(run_id)
        spec: dict[str, Any] = {'instructions': instructions, 'paths': list(paths)}
        if patch:
            spec['patch'] = patch
        body: dict[str, Any] = {'op': 'post', 'role': role, 'title': title, 'spec': spec}
        body.update({name: value for name, value in (('flow_step', step), ('shard', shard)) if value})
        task = self.transport.post(body).get('task')
        if not isinstance(task, dict) or not isinstance(task.get('task_id'), str):
            raise BoardRefused(502, 'the board answered no task')
        return task['task_id']

    def flow(self, *, run_id: str) -> dict[str, Any] | None:
        """The conductor's plan of the run's flow (the board's ``flow`` op), None for a run without a flow."""
        self._own(run_id)
        answer = self.transport.post({'op': 'flow'})
        if 'flow' not in answer or not (answer['flow'] is None or isinstance(answer['flow'], dict)):
            raise BoardRefused(502, 'the board answered no flow')
        return answer['flow']

    def record_step(self, *, run_id: str, step: str, action: str, shards: tuple[str, ...] = ()) -> dict[str, Any]:
        """A step the coordinator did itself (``complete``) or a map's shards (``fan_out``): the board's ``step`` op."""
        self._own(run_id)
        body: dict[str, Any] = {'op': 'step', 'step': step, 'action': action}
        if action == 'fan_out':
            body['shards'] = list(shards)
        answer = self.transport.post(body)
        if not isinstance(answer.get('step'), str):
            raise BoardRefused(502, 'the board answered no step')
        return answer

    def launch(self, *, run_id: str, task_id: str, role: str, language: str, paths: tuple[str, ...]) -> str:
        self._own(run_id)
        answer = self.transport.post({'op': 'launch', 'task_id': task_id, 'role': role, 'language': language,
                                      'paths': list(paths)})
        if not isinstance(answer.get('agent_id'), str):
            raise BoardRefused(502, 'the board answered no agent')
        return answer['agent_id']

    def steer(self, *, run_id: str, to_kind: str, to_id: str, text: str) -> str:
        """The board's ``steer`` (7.51.00): a person's steering relayed to an agent or a role; its event id."""
        self._own(run_id)
        answer = self.transport.post({'op': 'steer', 'to': {'kind': to_kind, 'id': to_id}, 'text': text})
        if not isinstance(answer.get('event_id'), str):
            raise BoardRefused(502, 'the board answered no relay')
        return answer['event_id']

    def set_direction(self, *, run_id: str, text: str) -> int:
        """The board's ``set_direction`` (7.51.00): the run's direction's new version."""
        self._own(run_id)
        version = self.transport.post({'op': 'set_direction', 'text': text}).get('version')
        if not isinstance(version, int) or isinstance(version, bool) or version < 1:
            raise BoardRefused(502, 'the board answered no direction')
        return version


@dataclass
class BoardKnowledge:
    """``ports.KnowledgeReader`` on the board API's ``knowledge`` op: a package's latest approved pack, fenced as data
    by the store (none when no version is approved). It names the agent's own task, whose lease the board checks it
    holds (one read of that task's row)."""

    transport: Transport
    run_id: str
    task_id: str

    def read(self, *, run_id: str, task_id: str, package: str) -> list[str]:
        if (run_id, task_id) != (self.run_id, self.task_id):
            raise ValueError('the harness reads the knowledge of its own task only')
        answer = self.transport.post({'op': 'knowledge', 'task_id': task_id, 'package': package})
        text = answer.get('text')
        return [text] if answer.get('version') is not None and isinstance(text, str) else []

    def packages(self, *, run_id: str, task_id: str) -> list[str]:
        """(item 4) The board's ``knowledge_packages``: the packages of the run's connection with a pack, for the
        Tenets flow's draft task (any other task is refused: ``BoardRefused``)."""
        if (run_id, task_id) != (self.run_id, self.task_id):
            raise ValueError('the harness reads the knowledge of its own task only')
        answer = self.transport.post({'op': 'knowledge_packages', 'task_id': task_id})
        listed = answer.get('packages')
        return [path for path in listed if isinstance(path, str)] if isinstance(listed, list) else []

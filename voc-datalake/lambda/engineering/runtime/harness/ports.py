"""What the harness needs from the parts of the system it does not own, as small interfaces.

The board (the task brief, the lease's heartbeat and progress; for the run coordinator, the run's tasks, posting
one and launching its agent), the agent's inbox (the run monitor's and the supervisor's messages: ``save``,
``pause``, a question), the knowledge pack (its agent reader: the latest approved version, read as data) and the
broker (every write to the repository host) are built apart from the runtime (engineering/board, its inbox op
included, engineering/knowledge, engineering/connectors;
docs/autonomous-engineering.md → How the agents work together, Repository connectors). The harness reaches them
only through these interfaces: ``main.py`` wires them on the board's and the broker's function URLs
(``board_client.py``, ``broker_client.py``), the tests use fakes of them, and a port with no URL to reach refuses
(``PendingHarnessPorts``), like the supervisor's own ports.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final, Protocol

#: The inbox messages the harness acts on itself; any other kind is shown to the model as data.
SAVE: Final = 'save'
PAUSE: Final = 'pause'


@dataclass(frozen=True)
class TaskBrief:
    """What the agent is asked to do, and the only context it gets: its task and its slices."""

    task_id: str
    title: str
    instructions: str
    #: Knowledge-pack slices for this task (the connector's pack: conventions, build and test commands).
    knowledge: tuple[str, ...] = ()
    #: Memory slices (what earlier runs learnt that this task needs).
    memory: tuple[str, ...] = ()
    #: The submitted patch the task is about (its spec's ``patch``: a fixer's or builder's ``_patches/`` key), which
    #: the harness applies before a gate's session starts (``role_tools.judge_submitted_patch``); '' for none.
    patch: str = ''
    #: The child run's seed the task starts from (7.51.00, its spec's ``seed_key``: ``harness/seed.py``); '' for none.
    seed_key: str = ''
    #: (7.71.02) The run's own facts, as the board's claim read them from its META: the number of the issue it starts
    #: from (0 for none) and how its pull request opens (``outputs.PULL_REQUEST_READY`` or ``_DRAFT``; '' when not
    #: known). The opening names them, so no tool's argument is a model's guess.
    issue: int = 0
    pull_request: str = ''
    #: (8.00.00) The number of the pull request the run reviews (META's ``review``; 0 for none): the PR reviewer's
    #: ``post_comment`` names it, never the model, and the broker holds it to the run's record too.
    review: int = 0
    #: (7.216.00) The map's shard the task works on, as the board's claim has it (``Task.shard``: a mapper's is its
    #: package's path, ``.`` for the root); '' for a task after no map. ``write_notes`` writes under it, never under a
    #: package the model types.
    shard: str = ''


@dataclass(frozen=True)
class InboxMessage:
    kind: str
    summary: str = ''
    #: The notice's event id: what ``Inbox.done`` names.
    event_id: str = ''
    #: Who sent it (its ``from.id``: a steering relay's coordinator, a person), '' when not said.
    sender: str = ''


@dataclass(frozen=True)
class Direction:
    """The run's direction (7.51.00): the coordinator's latest ``set_direction``, its version (0: none) and text."""

    version: int = 0
    text: str = ''


class Board(Protocol):
    """``brief``: the task's brief (refused when the agent does not hold the task's lease). ``heartbeat``: renew the
    lease (once a minute, the supervisor's crash clock). ``progress``: record progress on the task (the lease's last
    progress, the supervisor's activity clock); ``waiting`` (7.54.00, the coordinator's ``wait_for_agents``) opens a
    wait on the lease, which the supervisor holds outside its clocks (its session suspended), and a report without it
    closes the wait. ``move``: move the agent's own task on (``done`` when it finishes, with the keys of the outputs it
    wrote under its own keys, which the board records on the task for the steps after it)."""

    def brief(self, *, run_id: str, task_id: str) -> TaskBrief: ...

    def heartbeat(self, *, run_id: str, task_id: str, agent_id: str) -> None: ...

    def progress(self, run_id: str, task_id: str, agent_id: str, step: str, *, waiting: bool = False) -> None: ...

    def move(self, run_id: str, task_id: str, *, to_state: str, result_keys: tuple[str, ...] = ()) -> None: ...

    def skill(self, *, run_id: str, role: str) -> SkillAnswer:
        """The skill this session runs (7.50.00): the record of the label the launch recorded on the agent's session
        row, as the board reads it (the agent never names one). Anything but an answer raises: a crash, never a
        silent fallback to another skill."""
        ...

    def memory(self, *, run_id: str, task_id: str) -> tuple[str, ...]:
        """The approved lessons the agent's task takes from memory (7.50.00): its connection's repository memories
        and its role's lessons there, as data (``AgentMemoryStore.recall_for_task``); none when nothing applies."""
        ...

    def direction(self, *, run_id: str) -> Direction:
        """The run's direction (7.51.00, the board's ``direction``): read when an inbox page names a newer version
        than the session holds, and at each session's start."""
        ...


@dataclass(frozen=True)
class SkillAnswer:
    """The board's ``skill`` answer: the label the session row records (``<role>@<version>``,
    ``<role>@<connection>/<version>``, ``<role>@template-<version>``) and its ``voc-skill/1`` record."""

    label: str
    record: dict[str, Any]
    #: The platform's rules the harness puts around the skill (the bundle's; '' for the harness's own).
    platform_rules: str = ''


@dataclass(frozen=True)
class TaskSummary:
    """One task of the run, as the coordinator reads the board."""

    task_id: str
    role: str
    title: str
    state: str
    attempt: int = 1
    #: The step of the run's flow it was posted for ('' for none).
    step: str = ''
    #: The outputs recorded on it when it finished (a fixer's or builder's: its submitted patch).
    result_keys: tuple[str, ...] = ()
    #: Who works on it (7.54.00): its lease's holder, else the agent launched for it at its attempt; '' for none (a
    #: posted task no agent was launched for yet, or a re-posted one).
    agent: str = ''


class Planner(Protocol):
    """The run coordinator's view of its run: ``tasks`` on the board, ``post`` a task (its id; for a step of the
    run's flow, and a map's shard; for a gate's or the committer's, the submitted patch it is about), ``launch`` one agent for a task (its id), ``flow`` (the conductor's plan of the
    run's flow, None for a run without one) and ``record_step`` (a step it did itself, or a map's shards). The run's
    connection and commit are the board's to take from the verified caller's run, never anything the session sends."""

    def tasks(self, *, run_id: str) -> list[TaskSummary]: ...

    def post(self, *, run_id: str, role: str, title: str, instructions: str, paths: tuple[str, ...],
             step: str = '', shard: str = '', patch: str = '') -> str: ...

    def launch(self, *, run_id: str, task_id: str, role: str, language: str, paths: tuple[str, ...]) -> str: ...

    def flow(self, *, run_id: str) -> dict[str, Any] | None: ...

    def record_step(self, *, run_id: str, step: str, action: str, shards: tuple[str, ...] = ()) -> dict[str, Any]: ...

    def steer(self, *, run_id: str, to_kind: str, to_id: str, text: str) -> str:
        """Relay a person's steering to one agent (``agent``) or every agent of a role (``role``) of the run (7.51.00,
        the board's ``steer``): its event id."""
        ...

    def set_direction(self, *, run_id: str, text: str) -> int:
        """Set the run's direction (7.51.00, the board's ``set_direction``: a new create-only version): its version."""
        ...


class KnowledgeReader(Protocol):
    """The knowledge pack's agent reader: the caller's run's connection's latest approved pack of ``package`` (one of
    its own task's paths, or '' for the repository's root; the board takes the connection from the verified caller and
    checks it holds ``task_id``'s live lease), as text fenced as data (none when no version is approved)."""

    def read(self, *, run_id: str, task_id: str, package: str) -> list[str]: ...


class Inbox(Protocol):
    """``take``: the messages waiting for the agent, each taken once in a session. ``done``: these reached the model,
    or were acted on. ``cursor``: what a checkpoint saves, up to the oldest message taken and not yet done;
    ``resume``: start there (a continuation takes again only what never reached the model). ``direction``: the run's
    direction version the last page named (7.51.00; 0 for none), so the session re-reads the direction only when it
    moved, never once per turn."""

    def take(self, *, run_id: str, agent_id: str) -> list[InboxMessage]: ...

    def direction(self) -> int: ...

    def done(self, event_ids: list[str]) -> None: ...

    def cursor(self) -> dict[str, Any]: ...

    def resume(self, cursor: object) -> None: ...


class BrokerRefused(RuntimeError):
    """The broker did not do what was asked: its status (0: its answer never came) and its plain reason, which the
    tools hand the model as a refusal it reads (the skills: a refusal is the answer, never something to work
    around)."""

    def __init__(self, status: int, reason: str) -> None:
        super().__init__(f'the broker refused ({status}): {reason}' if status else reason)
        self.status = status


#: What the model is told of a write whose outcome is not known: it may have been made. Nothing reads the host back
#: yet, so the outcome stays unknown until a person checks the host (the claim row and the task's progress say so).
OUTCOME_UNKNOWN: Final = 'outcome unknown: do not repeat it; it stays unknown until a person checks the host'


class WriteOutcomeUnknown(RuntimeError):
    """A write (push, draft pull request, comment) the broker may or may not have made: its answer never came, came
    unreadable, or said the host's outcome is not known. Never a refusal, never a crash: the model reads
    ``OUTCOME_UNKNOWN``, and the broker makes that write at most once for the agent's attempt (a repeat answers the
    first outcome)."""

    def __init__(self) -> None:
        super().__init__(OUTCOME_UNKNOWN)


class Broker(Protocol):
    """The connector's broker, which alone writes to the repository host (connectors/broker.py: it checks the caller's
    role, the run, the dial, the CI attestation, the board's GO and the write rules before the host). Each write is the
    one its role may make: ``push`` the committer's, ``open_draft_pr`` the PR author's, ``comment`` the PR
    reviewer's; the answer is the broker's ``result``, a refusal ``BrokerRefused``."""

    def submit(self, run_id: str, agent_id: str, task_id: str, patch_key: str, summary: str) -> str:
        """Hand the agent's work (a patch under its own keys) on: the broker reads it at the committer's push, after
        the quality gate's GO, and alone writes it to the host."""
        ...

    def push(self, run_id: str, agent_id: str, *, branch: str, patch_key: str, tree_hash: str,
             message: str) -> dict[str, Any]:
        """The broker's ``push_bundle``: the agent's own patch as one commit on one of the run's branches."""
        ...

    def open_draft_pr(self, run_id: str, agent_id: str, *, branch: str, title: str, body: str) -> dict[str, Any]:
        """The broker's ``open_or_update_draft_pr``: the run's draft pull request from ``branch``."""
        ...

    def comment(self, run_id: str, agent_id: str, *, number: int, body: str,
                on: str = 'pull_request') -> dict[str, Any]:
        """The broker's ``post_comment`` on the run's own pull request (``on='issue'``: its issue) ``number``."""
        ...

    def read(self, *, kind: str, target: str, cursor: str | None = None) -> dict[str, Any]:
        """One page of a file, a history, an issue or a pull request (every role's read): ``{content,
        next_cursor}``."""
        ...

    def label_issue(self, run_id: str, agent_id: str, *, number: int, labels: tuple[str, ...]) -> dict[str, Any]:
        """The broker's ``label_issue`` (7.50.00, the understander's): ``labels`` (``outputs.TRIAGE_LABELS`` only) on
        the run's own issue ``number``, once per run (7.71.02: a later caller gets the first labels back)."""
        ...


class Store(Protocol):
    def put(self, key: str, body: bytes) -> None:
        """Put one object under the agent's own keys (its role may write nowhere else)."""
        ...

    def get(self, key: str, limit: int) -> bytes:
        """The object at ``key``, up to ``limit`` + 1 bytes (one more than a caller allows: too large is seen)."""
        ...


class HarnessPortNotWired(RuntimeError):
    """A port the harness is not wired to yet: it refuses rather than guess."""


class PendingHarnessPorts:
    """The ports a harness has no wiring for: the board, the inbox, the planner and the knowledge reader without a
    board URL (``VOC_BOARD_URL``), the broker without a broker URL (``VOC_BROKER_URL``). Every call refuses."""

    @staticmethod
    def _refuse(name: str) -> HarnessPortNotWired:
        return HarnessPortNotWired(f'{name} is not wired (the session was handed no board URL for the board, the '
                                   'inbox, the planner and the knowledge reader, or no broker URL for the broker)')

    def brief(self, *, run_id: str, task_id: str) -> TaskBrief:
        raise self._refuse(f'board.brief({run_id}, {task_id})')

    def heartbeat(self, *, run_id: str, task_id: str, agent_id: str) -> None:
        raise self._refuse(f'board.heartbeat({run_id}, {task_id}, {agent_id})')

    def move(self, run_id: str, task_id: str, *, to_state: str, result_keys: tuple[str, ...] = ()) -> None:
        raise self._refuse(f'board.move({run_id}, {task_id}, {to_state}, {len(result_keys)} results)')

    def done(self, event_ids: list[str]) -> None:
        if event_ids:
            raise self._refuse(f'inbox.done({len(event_ids)})')

    def cursor(self) -> dict[str, Any]:
        return {}

    def resume(self, cursor: object) -> None:
        raise self._refuse(f'inbox.resume({str(cursor)[:40]})')

    def progress(self, run_id: str, task_id: str, agent_id: str, step: str, *, waiting: bool = False) -> None:
        raise self._refuse(f'board.progress({run_id}, {task_id}, {agent_id}{", waiting" if waiting else ""}): '
                           f'{step[:40]}')

    def tasks(self, *, run_id: str) -> list[TaskSummary]:
        raise self._refuse(f'board.tasks({run_id})')

    def post(self, *, run_id: str, role: str, title: str, instructions: str, paths: tuple[str, ...],
             step: str = '', shard: str = '', patch: str = '') -> str:
        raise self._refuse(f'board.post({run_id}, {role}, {len(paths)} paths, {len(instructions)} characters, step '
                           f'{step[:40]} {shard[:40]}, {"a" if patch else "no"} patch): {title[:40]}')

    def flow(self, *, run_id: str) -> dict[str, Any] | None:
        raise self._refuse(f'board.flow({run_id})')

    def record_step(self, *, run_id: str, step: str, action: str, shards: tuple[str, ...] = ()) -> dict[str, Any]:
        raise self._refuse(f'board.step({run_id}, {step[:40]}, {action[:20]}, {len(shards)} shards)')

    def launch(self, *, run_id: str, task_id: str, role: str, language: str, paths: tuple[str, ...]) -> str:
        raise self._refuse(f'launch({run_id}, {task_id}, {role}, {language}, {len(paths)} paths)')

    def steer(self, *, run_id: str, to_kind: str, to_id: str, text: str) -> str:
        raise self._refuse(f'board.steer({run_id}, {to_kind} {to_id}, {len(text)} characters)')

    def set_direction(self, *, run_id: str, text: str) -> int:
        raise self._refuse(f'board.set_direction({run_id}, {len(text)} characters)')

    def read(self, **arguments: Any) -> Any:
        """The knowledge reader's ``read`` (``run_id``, ``task_id``, ``package``) and the broker's (``kind``,
        ``target``, ``cursor``): both refused."""
        if 'package' in arguments:
            raise self._refuse(f'knowledge.read({arguments.get("run_id")}, {arguments.get("task_id")}): '
                               f'{str(arguments["package"])[:40]}')
        raise self._refuse(f'broker.read({arguments.get("kind")}, {str(arguments.get("target", ""))[:80]})')

    def packages(self, *, run_id: str, task_id: str) -> list[str]:
        raise self._refuse(f'knowledge.packages({run_id}, {task_id})')

    def take(self, *, run_id: str, agent_id: str) -> list[InboxMessage]:
        raise self._refuse(f'inbox.take({run_id}, {agent_id})')

    def submit(self, run_id: str, agent_id: str, task_id: str, patch_key: str, summary: str) -> str:
        raise self._refuse(f'broker.submit({run_id}, {agent_id}, {task_id}, {patch_key}): {summary[:40]}')

    def push(self, run_id: str, agent_id: str, *, branch: str, patch_key: str, tree_hash: str,
             message: str) -> dict[str, Any]:
        raise self._refuse(f'broker.push({run_id}, {agent_id}, {branch[:80]}, {patch_key}, {tree_hash}): '
                           f'{message[:40]}')

    def open_draft_pr(self, run_id: str, agent_id: str, *, branch: str, title: str, body: str) -> dict[str, Any]:
        raise self._refuse(f'broker.open_draft_pr({run_id}, {agent_id}, {branch[:80]}, {len(body)} characters): '
                           f'{title[:40]}')

    def comment(self, run_id: str, agent_id: str, *, number: int, body: str,
                on: str = 'pull_request') -> dict[str, Any]:
        raise self._refuse(f'broker.comment({run_id}, {agent_id}, {on} #{number}): {body[:40]}')

    def label_issue(self, run_id: str, agent_id: str, *, number: int, labels: tuple[str, ...]) -> dict[str, Any]:
        raise self._refuse(f'broker.label_issue({run_id}, {agent_id}, #{number}, {len(labels)} labels)')

    def skill(self, *, run_id: str, role: str) -> SkillAnswer:
        raise self._refuse(f'board.skill({run_id}, {role})')

    def direction(self, **arguments: Any) -> Any:
        """The board's ``direction`` (``run_id``) and the inbox's (none, its last page's version: 0)."""
        if 'run_id' in arguments:
            raise self._refuse(f'board.direction({arguments["run_id"]})')
        return 0

    def memory(self, *, run_id: str, task_id: str) -> tuple[str, ...]:
        raise self._refuse(f'board.memory({run_id}, {task_id})')

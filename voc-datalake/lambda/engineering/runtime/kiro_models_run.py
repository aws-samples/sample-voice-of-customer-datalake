"""A Kiro key's models listing, the runtime's half (7.615.00, slice D2b-2; voc-lead's 09:47 yes and its six conditions).

The agents API takes the listing's lock and asks the start function, whose ``list_kiro_models`` hands it on here
(``kiro_models``, asynchronously: a session's start does not fit behind API Gateway's 29 s). ``step`` then:

1. Starts a VM of its own for a role the deployment runs on Kiro, outside any run, and hands it that role's session as
   a **Kiro session** (launcher.py ``session_for(kiro=True)``, under slice C's per-launch policy): the only session that
   can read the key. The key never reaches this function, the start function or the API: the harness reads it in the
   VM (``harness.py kiro-models``, harness/kiro_listing.py) and prints ``{models, unread}``.
2. Polls the listing's exec (``poll_exec``) for at most ``STEP_SECONDS`` (inside the function's 5 minutes), then hands
   itself on with the listing's state alone (``id``, ``started_at``, ``role``, the VM's and the exec's ids: never the
   key), until the listing ends or its 15-minute cap (``CAP_SECONDS``, the API's lock's) passes.
3. Writes the result once, create-only: ``{models, listed_at, cli_version, unread}`` (``KIRO_LISTING#engineering`` /
   ``<id>``, a workspace's in ``KIRO_LISTING#<ws>``: the event's scope's, shared/engineering_kiro_listing.py
   ``listing_partition``), the names re-read in Kiro's shape (harness/kiro_printed.py ``printed_listing``), never more of the CLI's
   output; a listing that could not run says so in ``unread``.
4. **Always ends the VM**, in a ``finally`` on every way out: listed, unread, capped, an exception, a failed poll, a
   failed write, a failed hand-on. Only a hand-on that went through leaves it running, for the next step. The VM's
   own one-hour idle timeout is the backstop only, should every terminate fail.

(8.00.00) 5. **Tells whoever asked** (the listing's ``started_by``, the agents API's verified caller) once it ended,
listed, unread, capped or failed (never on a hand-on): ``Ports.ended``, the inbox router's notice on their ``runs``
channel (engineering/bus/notices.py; this function holds no Event API host, its environment's 4 KB are spent). Best
effort: a notice that cannot be handed over is logged, the listing's outcome stands.

Nothing is scheduled and nothing stays on: one short VM per store or refresh. ``step`` never raises once a VM may exist
(an async invoke's retry would start a second one): it answers its outcome. The runtime, the sessions, the writer, the
hand-on and the clock are passed in (``Ports``), so each way out has its test (test/test_kiro_models_run.py).
"""
from __future__ import annotations

import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any, Final

from engineering.runtime.harness.kiro_pin import KIRO_CLI_VERSION
from engineering.runtime.harness.kiro_printed import Listing, printed_listing
from engineering.runtime.interface import (
    AgentRuntime,
    AgentSpec,
    Command,
    HandedSession,
    RuntimeRefused,
    RuntimeSession,
    check_id,
    check_run_id,
)

# (the listing's cap and its results' partition: the API's lock's own, one home, 15 minutes and KIRO_LISTING#)
from shared.engineering_kiro_listing import CAP_SECONDS, listing_partition
from shared.engineering_parameters import credentials_workspace_id
from shared.logging import logger

__all__ = ['ACTION', 'Ports', 'State', 'step']

#: The runtime's action, as the start function hands it on.
ACTION: Final = 'kiro_models'
#: How long one invocation polls before it hands itself on (the function's timeout is 5 minutes).
STEP_SECONDS: Final = 240
POLL_SECONDS: Final = 5
#: The polls one invocation makes at most, whatever its clock says.
MAX_POLLS: Final = STEP_SECONDS // POLL_SECONDS + 1
#: The longest one runtime call can take (the listing's own client: 20 s reads, 5 s connects, two attempts:
#: handler.py ``_listing_runtime``), and what a step keeps of its function's time after its last poll: one more call
#: (the poll), then the terminate or the hand-on, then the row's write (voc-eval2's 10:52: a step never outlives its
#: function, so its ``finally`` always runs).
CALL_WORST_SECONDS: Final = 50
RESERVE_SECONDS: Final = 2 * CALL_WORST_SECONDS + 10
#: The exec's own limit (kiro-cli's version and its listing: 60 s and 120 s, harness/kiro_listing.py).
EXEC_SECONDS: Final = 300
#: The agent id the listing's VM runs as: index 0 of its role, outside any run.
TASK_ID: Final = 'kiro-models'
CONNECTION: Final = 'kiro-listing'
CAPPED: Final = 'the listing took longer than 15 minutes'
#: (8.00.00) Who asked for the listing, as its event names them: a Cognito sub's characters (anything else names no
#: one, so no one is told).
_STARTER: Final = re.compile(r'[A-Za-z0-9-]{1,128}\Z')
NOT_RUN: Final = 'the listing could not run'


@dataclass(frozen=True)
class State:
    """What one step hands the next: the listing's id and start, its role, its VM and exec once started, and (8.00.00)
    who asked for it (``started_by``; '' for no one)."""

    id: str
    started_at: int
    role: str
    vm_id: str = ''
    endpoint: str = ''
    exec_id: str = ''
    started_by: str = ''

    @classmethod
    def from_event(cls, event: Mapping[str, Any], kiro_roles: frozenset[str]) -> State:
        """The state an event carries, or ``RuntimeRefused``: a ULID id, a whole start, a role on Kiro (a native one
        is refused: its session could never read the key), the VM's fields as ids."""
        listing = event.get('listing')
        if not isinstance(listing, Mapping):
            raise RuntimeRefused('a listing is {id, started_at}')
        started = listing.get('started_at')
        if isinstance(started, bool) or not isinstance(started, int):
            raise RuntimeRefused('a listing\'s started_at is whole seconds')
        role = str(listing.get('role') or (min(kiro_roles) if kiro_roles else ''))
        if role not in kiro_roles:
            raise RuntimeRefused('no role runs on Kiro in this deployment: the models can be listed only in a Kiro '
                                 'session (set -c engineeringHarness)' if not kiro_roles
                                 else f'the {role} does not run on Kiro: its session cannot list the models')
        fields = {name: str(listing.get(name) or '') for name in ('vm_id', 'endpoint', 'exec_id')}
        if fields['vm_id']:
            check_id('vm_id', fields['vm_id'])
        starter = listing.get('started_by')   # (text of a sub's shape only: a number names no one)
        return cls(id=check_run_id(str(listing.get('id', ''))), started_at=started, role=role, **fields,
                   started_by=starter if isinstance(starter, str) and _STARTER.fullmatch(starter) else '')

    def to_event(self) -> dict[str, Any]:
        listing: dict[str, Any] = {'id': self.id, 'started_at': self.started_at, 'role': self.role,
                                   'vm_id': self.vm_id, 'endpoint': self.endpoint, 'exec_id': self.exec_id}
        if self.started_by:
            listing['started_by'] = self.started_by
        return {'action': ACTION, 'listing': listing}

    @property
    def agent_id(self) -> str:
        return f'{self.role}-0'


@dataclass(frozen=True)
class Ports:
    """What a step reaches: the runtime, the role's Kiro session, the spec its VM starts with, the result's writer,
    the hand-on to the next step, the clock and the wait between polls."""

    runtime: AgentRuntime
    kiro_session: Callable[[State], HandedSession]
    spec: Callable[[State], AgentSpec]
    write: Callable[[dict[str, Any]], None]
    hand_on: Callable[[dict[str, Any]], None]
    argv: tuple[str, ...]
    clock: Callable[[], float] = time.time
    sleep: Callable[[float], None] = time.sleep
    #: The seconds left in the function (Lambda's context), None where nothing bounds it (a local run).
    time_left: Callable[[], float] | None = None
    #: (8.00.00) Tells the listing's starter its outcome once it ended (step 5); None tells no one.
    ended: Callable[[State, str], None] | None = None

    def deadline(self) -> float:
        """When this step stops polling: ``STEP_SECONDS`` from now, or sooner, so its last call, the VM's end or the
        hand-on, and the row still fit in the function's time (``RESERVE_SECONDS``)."""
        now = self.clock()
        bound = now + STEP_SECONDS
        return bound if self.time_left is None else min(bound, now + self.time_left() - RESERVE_SECONDS)


def _result(state: State, listing: Listing, now: float) -> dict[str, Any]:
    """The one row a listing writes, in the running scope's results' partition: its names, when, the pinned CLI and
    why nothing was read, if so; nothing else."""
    return {'pk': listing_partition(credentials_workspace_id()), 'sk': state.id, 'models': list(listing.models),
            'listed_at': datetime.fromtimestamp(now, UTC).isoformat(), 'cli_version': KIRO_CLI_VERSION,
            'unread': listing.unread}


def _started(state: State, ports: Ports) -> tuple[State, RuntimeSession]:
    vm = ports.runtime.run(ports.spec(state))
    state = replace(state, vm_id=vm.vm_id, endpoint=vm.endpoint)
    return state, vm


def _poll(state: State, vm: RuntimeSession, ports: Ports, deadline: float) -> Listing | None:
    """The listing once its exec ended, None when this step's time is spent (or the cap passed: ``CAPPED``)."""
    for _ in range(MAX_POLLS):
        if ports.clock() >= deadline:   # (checked before each poll: a slow start or slow polls never pass it)
            return None
        done = ports.runtime.poll_exec(vm, state.exec_id)
        if done is not None:
            return printed_listing(done.exit_code, done.stdout_tail, timed_out=done.timed_out)
        if ports.clock() - state.started_at >= CAP_SECONDS:
            return Listing(models=(), unread=CAPPED)
        ports.sleep(POLL_SECONDS)
    return None


@dataclass
class _Held:
    """A step's listing as it goes: its state, its VM once there is one, and whether it was handed on or written."""

    state: State
    vm: RuntimeSession | None
    handed: bool = False
    written: bool = False


def _advance(held: _Held, ports: Ports) -> str:
    """The step's work, each change kept in ``held`` as it happens (so ``step`` ends the VM it started): its outcome."""
    listing: Listing | None
    deadline = ports.deadline()   # (from the step's start: the VM's start and hand-over count against it)
    if ports.clock() - held.state.started_at >= CAP_SECONDS:
        listing = Listing(models=(), unread=CAPPED)
    else:
        if held.vm is None:
            held.state, held.vm = _started(held.state, ports)
            ports.runtime.hand_session(held.vm, ports.kiro_session(held.state), None)
            exec_id = ports.runtime.start_exec(held.vm, Command(argv=ports.argv, timeout_seconds=EXEC_SECONDS,
                                                                repository_code=False, network=True))
            held.state = replace(held.state, exec_id=exec_id)
        listing = _poll(held.state, held.vm, ports, deadline)
    if listing is None:
        ports.hand_on(held.state.to_event())
        held.handed = True
        return 'handed_on'
    held.written = True
    ports.write(_result(held.state, listing, ports.clock()))
    outcome = 'listed' if listing.models else 'capped' if listing.unread == CAPPED else 'unread'
    logger.info('engineering: a Kiro models listing ended',
                extra={'listing': held.state.id, 'outcome': outcome, 'models': len(listing.models)})
    return outcome


def step(state: State, ports: Ports) -> dict[str, str]:
    """One step of the listing (the module docstring): ``{outcome}``, one of ``listed``, ``unread``, ``capped``,
    ``failed`` or ``handed_on``."""
    vm = RuntimeSession(vm_id=state.vm_id, agent_id=state.agent_id, endpoint=state.endpoint) if state.vm_id else None
    held = _Held(state=state, vm=vm)
    try:
        outcome = _advance(held, ports)
    except Exception as error:  # noqa: BLE001 - never raised: a retried invoke would start a second VM
        logger.warning('engineering: a Kiro models listing failed',
                       extra={'listing': state.id, 'error_type': type(error).__name__})
        if not held.written:
            _write_failed(held.state, ports)
        outcome = 'failed'
    finally:
        if held.vm is not None and not held.handed:
            _terminate(ports.runtime, held.vm, state.id)
    if not held.handed:   # (a failure after a hand-on went through: the next step goes on with the listing)
        _tell_ended(held.state, outcome, ports)
    return {'outcome': outcome}


def _tell_ended(state: State, outcome: str, ports: Ports) -> None:
    """Step 5: the listing's starter told it ended (``Ports.ended``); never raised."""
    if ports.ended is None or not state.started_by:
        return
    try:
        ports.ended(state, outcome)
    except Exception as error:  # noqa: BLE001 - the listing's outcome stands; the card's poll sees it
        logger.info('engineering: a Kiro models listing\'s end could not be told',
                    extra={'listing': state.id, 'error_type': type(error).__name__})


def _write_failed(state: State, ports: Ports) -> None:
    try:
        ports.write(_result(state, Listing(models=(), unread=NOT_RUN), ports.clock()))
    except Exception as error:  # noqa: BLE001 - the lock's cap ends the listing in the API's eyes
        logger.warning('engineering: a failed Kiro models listing could not be recorded',
                       extra={'listing': state.id, 'error_type': type(error).__name__})


def _terminate(runtime: AgentRuntime, vm: RuntimeSession, listing_id: str) -> None:
    try:
        runtime.terminate(vm)
    except Exception as error:  # noqa: BLE001 - the VM's one-hour idle timeout is the backstop
        logger.warning('engineering: a Kiro models listing\'s VM could not be ended; its idle timeout ends it',
                       extra={'listing': listing_id, 'error_type': type(error).__name__})

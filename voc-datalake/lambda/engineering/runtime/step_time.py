"""What the runtime's self-handing one-VM steps share (the benchmark's and the Kiro models listing's runs): when a step
stops polling, the ports every such step reaches, the VM an earlier step started, and a step's guard, which ends its
VM unless it was handed on."""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from engineering.runtime.interface import AgentRuntime, AgentSpec, RuntimeSession


def step_deadline(clock: Callable[[], float], time_left: Callable[[], float] | None, *, step: float,
                  reserve: float) -> float:
    """``step`` seconds from now, or sooner, so the step's last call, the VM's end or the hand-on, and its row still fit
    in the function's time (``time_left`` less ``reserve``; no bound without ``time_left``)."""
    now = clock()
    bound = now + step
    return bound if time_left is None else min(bound, now + time_left() - reserve)


@dataclass(frozen=True, kw_only=True)
class StepPorts[S]:
    """What every one-VM step reaches beside its own ports: the runtime, the spec its VM starts with, the hand-on to
    the next step, the harness's argv, the clock, the wait between polls and the function's time left."""

    runtime: AgentRuntime
    spec: Callable[[S], AgentSpec]
    hand_on: Callable[[dict[str, Any]], None]
    argv: tuple[str, ...]
    clock: Callable[[], float] = time.time
    sleep: Callable[[float], None] = time.sleep
    #: The seconds left in the function (Lambda's context), None where nothing bounds it (a local run).
    time_left: Callable[[], float] | None = None


class StepState(Protocol):
    """A step's state as far as its VM goes: the session id an earlier step started ('' before one did), the agent it
    serves and the runtime it runs on."""

    @property
    def vm_id(self) -> str: ...

    @property
    def agent_id(self) -> str: ...

    @property
    def endpoint(self) -> str: ...


class HeldStep(Protocol):
    """A step as it goes: its VM once there is one, and whether it was handed on (the next step then owns the VM)."""

    vm: RuntimeSession | None
    handed: bool


def resumed_vm(state: StepState) -> RuntimeSession | None:
    """The VM an earlier step of ``state`` started, None before one did."""
    return RuntimeSession(vm_id=state.vm_id, agent_id=state.agent_id, endpoint=state.endpoint) if state.vm_id else None


def guarded_step[H: HeldStep, P](held: H, ports: P, advance: Callable[[H, P], str],
                                 failed: Callable[[H, P, Exception], str],
                                 terminate: Callable[[H, P, RuntimeSession], None]) -> str:
    """``advance``'s outcome, or ``failed``'s for the error it raised (never raised: a retried invoke would start a
    second VM); either way the held VM is ended through ``terminate`` unless the step was handed on."""
    try:
        return advance(held, ports)
    except Exception as error:  # noqa: BLE001 - never raised: a retried invoke would start a second VM
        return failed(held, ports, error)
    finally:
        if held.vm is not None and not held.handed:
            terminate(held, ports, held.vm)

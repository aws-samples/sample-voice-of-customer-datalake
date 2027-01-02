"""(8.00.00, G173) The way of working in a run's flow: what the dial makes of the steps that commit. Pure (no AWS).

TENETS.md tenet 3: engineering flows follow the dial of the person who started the run. Until 8.00.00 only the broker
read it, at push time (``connectors/broker.py``), so a Human-driven run went on to its commit and failed there, and
an AI-assisted run took one go for the whole run. Now the conductor reads it too, for every step that commits (an
agent step of a committing role, or a board one of them claims: ``shared/workflow_engineering.py`` ``PUSHING_ROLES``,
the committer and the PR author):

- **Human-driven**: the run stops before the step (``STOP``): its agents found and proposed, and the change is the
  person's to make. A person's decision at the step goes on without it, as at any step the flow cannot go on without.
- **AI-assisted**: the step waits for a person's go on it (``GO``): ``POST /agents/engineering/<run_id>/go`` with
  ``{step}``, one go per committing step, recorded as ``STEP#<step>#go`` (who and when, D4). A Resume alone never
  passes it: only its go lets it run.
- **AI-driven**: unchanged.

The mode is the one the run started with: its ``META``'s ``dial``, which the start reads with ``connectors/dial.py``
(failing closed: no stored mode, a mode it does not know or a starter who is not a person reads Human-driven). A run
started before 8.00.00 has no ``dial`` and runs as it did (``LEGACY``). The broker still reads the starter's mode
again, live, before every push and pull request: defence in depth, so a mode lowered during a run holds at once.
"""
from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any, Final

from shared.ai_mode import MODE_AI_ASSISTED, MODE_AI_DRIVEN, MODE_HUMAN_DRIVEN, MODES
from shared.workflow_engineering import PUSHING_ROLES

#: A run started before 8.00.00: no ``dial`` on its ``META``, so the conductor holds no step for it.
LEGACY: Final = ''
#: What the dial makes of a committing step whose turn has come: a stop before it, or a wait for its go.
STOP, GO = 'stop', 'go'

HUMAN_DRIVEN_STOP: Final = ('this run works Human-driven: its agents find and propose, and push nothing. Step {step} '
                            'commits, so the run stops before it: make the change yourself from what the run '
                            'proposed (a person deciding here goes on without the step)')
AI_ASSISTED_GO: Final = ("this run works AI-assisted: step {step} commits to the run's branch, so it waits for a "
                         "person's go on it (Give the go, or POST /agents/engineering/<run_id>/go with {{\"step\": "
                         '"{step}"}})')
#: Where a flow's ``stop_at_pr`` ends it, as the run's pull request opens (``BoardState.draft_pr``).
PR_END: Final = {False: 'the flow ends at the pull request, ready for review',
                 True: 'the flow ends at the draft pull request'}
#: Where it ends a Human-driven run: a person went on without each committing step, so no pull request was opened.
HUMAN_DRIVEN_PR_END: Final = ('the flow ends without a pull request: this run works Human-driven, so it pushed nothing '
                              'and opened none; make the change yourself from what the run proposed')


def commits(kind: str, params: Mapping[str, Any]) -> bool:
    """Whether a step of the flow commits: an agent step of a committing role, or a board a committing role claims
    (the rule ``workflow_engineering`` holds a flow to: such a flow ends at a stop at PR)."""
    if kind == 'agent':
        return params.get('role') in PUSHING_ROLES
    claimers = params.get('claimers') or ()
    return kind == 'board' and isinstance(claimers, list | tuple) and bool(PUSHING_ROLES & set(claimers))


def hold(kind: str, params: Mapping[str, Any], step: str, dial: str, gos: Collection[str]) -> tuple[str, str] | None:
    """What the run's ``dial`` makes of ``step`` (``STOP`` or ``GO``, with why), or None: it runs as the flow says (a
    step that does not commit, a run started before 8.00.00, AI-driven, or AI-assisted once its go is recorded:
    ``gos``). A dial the conductor does not know reads Human-driven (fail closed, as ``connectors/dial.py``)."""
    if dial in (LEGACY, MODE_AI_DRIVEN) or not commits(kind, params):
        return None
    if dial == MODE_AI_ASSISTED:
        return None if step in gos else (GO, AI_ASSISTED_GO.format(step=step))
    return STOP, HUMAN_DRIVEN_STOP.format(step=step)


GATE_COMMIT_REFUSED: Final = ("this run works {mode}: a committer's task at quality gate {step} would commit to the "
                               "run's branch with no person's go on it, which the dial holds every committing step "
                               'for. Post the fix as a fixer\'s patch instead (role fixer): the flow\'s committing '
                               'step commits it once {when}')
_GATE_COMMIT_WHEN: Final = {STOP: 'a person makes the change (this run pushes nothing)',
                            GO: 'a person gives their go on that step'}


def gate_commit_refusal(role: str, step: str, dial: str, gos: Collection[str]) -> str | None:
    """(8.00.00, review engineering-09; the owner's decision #12) Why a task for ``role`` may not be posted at the
    quality gate ``step``, or None. A gate's revisers include the committer (``conductor.GATE_ROLES``), and a gate is
    never a committing step the dial holds, so a committing role's task there is refused while the dial would hold a
    committing step of its role that has no go yet: always Human-driven (or a dial it does not know), AI-assisted
    until a go on ``step`` (never given at a gate, ``board/step_go.py``: so, in effect, always). The broker still
    reads the starter's mode before every push (defence in depth)."""
    held = hold('agent', {'role': role}, step, dial, gos)
    if held is None:
        return None
    mode = 'Human-driven' if held[0] == STOP else 'AI-assisted'
    return GATE_COMMIT_REFUSED.format(mode=mode, step=step, when=_GATE_COMMIT_WHEN[held[0]])


def pr_end(dial: str, draft_pr: bool) -> str:
    """What a flow's stop at PR says as it ends the run: how its pull request opens (``draft_pr``), or, Human-driven
    (and a dial the conductor does not know, failing closed as ``hold``), that the run opened none."""
    if dial in (LEGACY, MODE_AI_DRIVEN, MODE_AI_ASSISTED):
        return PR_END[draft_pr]
    return HUMAN_DRIVEN_PR_END


def run_dial(meta: Mapping[str, Any] | None) -> str:
    """The way of working a run started with, from its ``META`` as a low-level item (``{'dial': {'S': ...}}``):
    ``LEGACY`` for a run started before 8.00.00 (no ``dial``), and Human-driven for a value it does not know (fail
    closed)."""
    raw = (meta or {}).get('dial')
    if raw is None:
        return LEGACY
    value = raw.get('S') if isinstance(raw, Mapping) else None
    return value if isinstance(value, str) and value in MODES else MODE_HUMAN_DRIVEN

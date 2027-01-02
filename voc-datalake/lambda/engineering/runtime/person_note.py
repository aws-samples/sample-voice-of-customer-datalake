"""(8.00.00, the owner's decision of 2026-12-26) A flow's memory write of scope ``person``: a short note of what the run
did, saved to its starter's own personal memory in the VoC memory store (docs/memory.md), the one their AI assistant
recalls.

Written through the memory API's ``POST /memory`` (api/memory_handler.py, ``shared/memory_run_notes.py``) with the
transport and the principal of the runtime's company recall (``company_memory.py``): the run's
``agent:engineering-run-<run>`` acting for the person who started it (``META``'s ``started_by``), in the run's scope
(``X-Workspace-Id`` for a workspace's run). The API holds the rules: an engineering run writes only the acting person's
own memory, never another person's; the note lands live for a person working AI-driven and ``proposed`` for anyone
else, waiting in their Needs review until they keep or forget it (shared/ai_writing.py ``autonomous_write_is_live``,
TENETS.md tenet 3); one note a run and step (a second run of the step answers the first note).

The note is built here from the run's own record only (``note_statement``): the run, its repository, its goal cut
short, how many of its flow's steps were done, and its pull request's link when it has one. Never repository content,
never a review or any other customer text; the API's hygiene redacts personal data and refuses an instruction-shaped
statement. No starter (an automation's run, a token's) is a pass that says so. What the API answered (the note's id and
whether it is live or proposed, or why it was not saved) is the step's record.
"""
from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from typing import Final

from engineering.flow.conductor import COMPLETE, Plan
from engineering.flow.step_memory import Saved
from engineering.runtime.company_memory import MEMORY_FUNCTION_ENV, Call, principal_claims, refusal_of
from engineering.runtime.flow_steps import RunFacts, Written
from shared import mcp_delegate
from shared.mcp_delegate import DelegationUnavailable, DomainCall
from shared.workspace_ids import is_workspace_id

MEMORY_PATH: Final = '/memory'
#: The goal as the note quotes it, at most; the note itself stays within the memory layer's 500 characters.
MAX_GOAL: Final = 160
MAX_STATEMENT: Final = 500
NO_STARTER: Final = ("the run names no person who started it (an automation's run), so there is no one's own memory to "
                     'write')
NOT_WIRED: Final = 'no memory API is wired to this runtime'
#: The flow's own steps a note counts (its start and its ends are not work).
_NOT_WORK: Final = frozenset({'start', 'end'})


def _goal(text: str) -> str:
    flat = ' '.join(text.split())
    return flat if len(flat) <= MAX_GOAL else f'{flat[:MAX_GOAL - 1].rstrip()}…'


def note_statement(run_id: str, facts: RunFacts, plan: Plan, pull_request: str) -> str:
    """What the note says: the run's own record only (the module's doc)."""
    work = [state for state in plan.steps.values() if state.type not in _NOT_WORK]
    done = sum(state.status in COMPLETE for state in work)
    where = f' on {facts.repo}' if facts.repo else ''
    goal = _goal(facts.goal)
    said = f'Engineering run {run_id}{where}' + (f', goal "{goal}"' if goal else '')
    said += f': {done} of its {len(work)} flow steps done'
    said += f'; its pull request: {pull_request}.' if pull_request else '; no pull request yet.'
    return said[:MAX_STATEMENT]


def _outcome(payload: object) -> tuple[str, str]:
    """The saved note's id and status from the API's answer (``('', '')`` off its shape)."""
    memory = payload.get('memory') if isinstance(payload, Mapping) else None
    if not isinstance(memory, Mapping):
        return '', ''
    memory_id, status = memory.get('memory_id'), memory.get('status')
    return (memory_id if isinstance(memory_id, str) else '', status if isinstance(status, str) else '')


def save_person_note(ws: str, run_id: str, step: str, facts: RunFacts, plan: Plan, *, function_name: str,
                     pull_request: Callable[[], str], call: Call | None = None) -> Written:
    """The note saved in the starter's own memory, and what the API answered; nothing, with why, when it cannot be.
    ``call``: the delegation (``mcp_delegate.call_domain``, read when called)."""
    if not facts.person:
        return Written(notes=(NO_STARTER,))
    if not function_name:
        return Written(notes=(NOT_WIRED,))
    body = {'scope': 'personal', 'kind': 'agents', 'step': step,
            'statement': note_statement(run_id, facts, plan, pull_request())}
    request = DomainCall(function_name=function_name, method='POST', path=MEMORY_PATH, body=body)
    try:
        result = (call or mcp_delegate.call_domain)(request, claims=principal_claims(run_id, facts.started_by),
                      workspace=ws if is_workspace_id(ws) else None)
    except DelegationUnavailable as exc:
        return Written(notes=(f'the memory API could not be asked ({str(exc)[:160]})',))
    memory_id, status = _outcome(result.payload)
    if not result.ok or not memory_id:
        return Written(notes=(refusal_of(result),))
    return Written(saved=(Saved('person', memory_id, 0, '', status),))


def person_note_at_step(ws: str, run_id: str, step: str, facts: RunFacts, plan: Plan) -> Written:
    """``save_person_note`` on this function's wiring (the memory API by name, ``MEMORY_FUNCTION``; the run's pull
    request as ``run_links`` reads it): the ``person`` writer of ``flow_steps.PlatformSteps``."""
    from engineering.run_links import run_pull_request
    from shared.aws import get_dynamodb_client

    def pull_request() -> str:
        if not facts.repo:
            return ''
        linked = run_pull_request(get_dynamodb_client(), os.environ['ENGINEERING_TABLE'], ws, run_id, facts.repo)
        return linked.url if linked is not None else ''

    return save_person_note(ws, run_id, step, facts, plan, function_name=os.environ.get(MEMORY_FUNCTION_ENV, ''),
                            pull_request=pull_request)

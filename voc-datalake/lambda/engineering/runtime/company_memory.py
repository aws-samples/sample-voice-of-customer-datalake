"""(8.00.00) A flow's memory step's company recall: ``POST /memory/retrieve`` on the memory API, as the other agents
recall (``agents/context_blocks.py`` ``memories``: the voc-agent-nodes' steps), through the same delegated transport
(``shared.mcp_delegate.call_domain``) and the same principal shape (``agents/principal.py`` ``agent_claims``):

- the subject ``agent:engineering-run-<run>``: never an administrator, and the memory API serves an ``agent:``
  principal company memory only (never anyone's personal memory, ``api/memory_handler.py`` ``retrieve_memories``);
- acting for the person who started the run (its ``META``'s ``started_by``): the API applies their category access,
  and inside a workspace their membership there; a run that names no person reads none (said in the step's record);
- in the run's own scope: a workspace's run names its workspace (``X-Workspace-Id``), so the API reads that
  workspace's own company memory and never the deployment's (D8; the 2026-12-02 decision keeps the deployment's
  memories out of a workspace's work, which this path cannot reach); the deployment's run names none.

The query is the run's goal; ``k`` the step's ``limit`` (the API caps it, ``memory_policy.MAX_TOP_K``). What the API
cannot answer is a note in the step's record, never an error of the run: the recall is context.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Final

from engineering.connectors.dial import PERSON_NAME
from shared import mcp_delegate
from shared.mcp_delegate import DelegationUnavailable, DomainCall, DomainResult
from shared.project_access import ACTING_SUBJECT_CLAIM, AGENT_SUBJECT_PREFIX
from shared.workspace_ids import is_workspace_id

#: The memory API's function (its name, by ``lib/utils/function-names.ts`` MEMORY_API_FUNCTION_BASE_NAME).
MEMORY_FUNCTION_ENV: Final = 'MEMORY_FUNCTION'
RETRIEVE_PATH: Final = '/memory/retrieve'
MAX_QUERY: Final = 2_000
MAX_STATEMENT: Final = 400
#: A person's subject (a Cognito ``sub``), as the broker's dial reads ``started_by`` (connectors/dial.py).
_PERSON: Final = PERSON_NAME

Call = Callable[..., DomainResult]


def person_of(started_by: str) -> str:
    """The person a run's ``started_by`` names ('' for none: an agent, a token, nobody)."""
    return started_by if _PERSON.fullmatch(started_by) else ''


@dataclass(frozen=True)
class CompanyAnswer:
    """What the recall found (``(memory_id, kind, statement)``), and why there is nothing when there is nothing."""

    items: tuple[tuple[str, str, str], ...] = ()
    note: str = ''


def principal_claims(run_id: str, started_by: str) -> dict[str, str]:
    """The run's principal for the memory API: an ``agent:`` subject named for the run, acting for its starter."""
    subject = f'{AGENT_SUBJECT_PREFIX}engineering-run-{run_id}'
    return {'sub': subject, 'cognito:groups': '', 'email': subject, ACTING_SUBJECT_CLAIM: started_by}


def _items(payload: Any) -> tuple[tuple[str, str, str], ...]:
    items = payload.get('items') if isinstance(payload, Mapping) else None
    found = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, Mapping):
            continue
        memory_id, kind, statement = (item.get(key) for key in ('memory_id', 'kind', 'statement'))
        if isinstance(memory_id, str) and memory_id and isinstance(statement, str) and statement.strip():
            found.append((memory_id, kind if isinstance(kind, str) else '', statement.strip()[:MAX_STATEMENT]))
    return tuple(found)


def refusal_of(result: DomainResult) -> str:
    """What the memory API answered when it did not do what it was asked: its status and its message (shared with the
    person note's write, ``person_note.py``)."""
    payload = result.payload if isinstance(result.payload, Mapping) else {}
    said = next((text for key in ('message', 'error') if isinstance(text := payload.get(key), str)), '')
    return f'the memory API answered {result.status_code}' + (f': {said[:200]}' if said else '')


def recall_company(*, run_id: str, ws: str, started_by: str, goal: str, k: int, function_name: str,
                   call: Call | None = None) -> CompanyAnswer:
    """The company memories relevant to the run's goal, in the run's scope, as its principal; nothing, with why, when
    the recall cannot be made or answered. ``call``: the delegation (``mcp_delegate.call_domain``, read when called)."""
    if not function_name:
        return CompanyAnswer(note='company memory not recalled: no memory API is wired to this runtime')
    if not goal.strip():
        return CompanyAnswer(note='company memory not recalled: the run has no goal to recall by')
    if not person_of(started_by):
        return CompanyAnswer(note='company memory not recalled: the run names no person who started it, and a recall '
                                  'acts for that person')
    workspace = ws if is_workspace_id(ws) else None
    request = DomainCall(function_name=function_name, method='POST', path=RETRIEVE_PATH,
                         body={'query': goal.strip()[:MAX_QUERY], 'k': k})
    try:
        result = (call or mcp_delegate.call_domain)(request, claims=principal_claims(run_id, started_by),
                                                    workspace=workspace)
    except DelegationUnavailable as exc:
        return CompanyAnswer(note=f'company memory not recalled: the memory API could not be asked ({str(exc)[:160]})')
    if not result.ok:
        return CompanyAnswer(note=f'company memory not recalled: {refusal_of(result)}')
    where = "this workspace's own company memory" if workspace else "the deployment's company memory"
    found = _items(result.payload)
    return CompanyAnswer(items=found, note='' if found else f'no company memory relevant to the goal in {where}')

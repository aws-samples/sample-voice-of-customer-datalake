"""The agent principal and its calls into the EXISTING domain routes.

A run never touches project data directly. It invokes the projects, metrics
and memory Lambdas with a synthetic API Gateway event — the same transport the
MCP adapter uses (``shared.mcp_delegate``) — so every route's validation,
per-project gate and category scope apply to the agent exactly as they would to
its owner:

- ``sub = agent:{agent_id}``, ``cognito:groups`` empty (never admin; only ``e2e`` for a run an e2e
  test user started, shared/model_profile.py);
- ``voc:acting_subject`` = the agent's owner (``project_access`` caps it at editor);
- ``voc:agent_owner_sub`` / ``voc:agent_editor_subs`` only on project creation;
- ``voc:workspace`` = the run's workspace, when it belongs to one (since 7.29.00; the claim plans already carry,
  agents/plan_identity.py ``WORKSPACE_CLAIM``). ``call`` names it to the route as the ``X-Workspace-Id`` header
  whenever its claims carry one, as the MCP adapter and the plan step do, so the route resolves the owner's
  membership there (shared/workspace.py ``resolve_workspace``) and, with the projects' switch on, such a call is
  never the 409 ``workspace_required`` of a call naming none. A claim that is not a well-formed workspace id refuses
  the call (``DelegationUnavailable``, nothing sent): a run meant for a workspace never acts as the deployment. No
  claim, no header: the call as before. Not every caller passes the run's workspace yet: agents/runtime.py does, the
  conductor's pin resolve and verify (agents/conductor/handler.py ``agent_claims(agent)``) do not, which is 3g3-r's
  work. No run belongs to one yet: the agent rows stay the deployment's, and the run's Lambdas refuse a state that
  names a workspace (agents/runtime.py, agents/conductor/handler.py) until 3g3-r moves the runs into workspaces.

Claims derive ONLY from the stored agent row and the run's own scope (the state machine's ``run_scope``, read by
shared/ws_repo.py ``event_scope``) — nothing a model produced can reach them.
"""
from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

# The claim a plan step carries its workspace in: one name for both kinds of run.
from agents.plan_identity import WORKSPACE_CLAIM
from shared import project_access
from shared.mcp_delegate import DelegationUnavailable, DomainCall, DomainResult, call_domain
from shared.model_profile import E2E_GROUP, E2E_PROFILE
from shared.workspace_ids import is_workspace_id

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope


class RouteError(Exception):
    """A route answered with a non-2xx status (message is safe to record)."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code


def agent_claims(agent: dict, *, owner_sub: str = '', editor_subs: tuple[str, ...] = (),
                 model_profile: str | None = None, workspace: WorkspaceScope | None = None) -> dict[str, str]:
    agent_id = agent.get('agent_id')
    if not isinstance(agent_id, str) or not agent_id:
        raise DelegationUnavailable('agent record has no agent_id')
    sub = f'{project_access.AGENT_SUBJECT_PREFIX}{agent_id}'
    # Never admin. Only the e2e group (the run row's model profile, shared/model_profile.py) may ride
    # along, so the domain routes the run calls run their own model calls on the profile's model too.
    groups = E2E_GROUP if model_profile == E2E_PROFILE else ''
    claims = {'sub': sub, 'cognito:groups': groups, 'email': sub}
    acting = agent.get('owner_sub') if isinstance(agent.get('owner_sub'), str) else ''
    if acting and not project_access.is_synthetic_subject(acting):
        claims[project_access.ACTING_SUBJECT_CLAIM] = acting
    if owner_sub and not project_access.is_synthetic_subject(owner_sub):
        claims[project_access.AGENT_OWNER_CLAIM] = owner_sub
    editors = [s for s in editor_subs if s and ',' not in s and not project_access.is_synthetic_subject(s)]
    if editors:
        claims[project_access.AGENT_EDITORS_CLAIM] = ','.join(editors[:project_access.MAX_AGENT_EDITORS])
    if workspace is not None:
        claims[WORKSPACE_CLAIM] = workspace.ws
    return claims


def _message(result: DomainResult) -> str:
    payload = result.payload
    if isinstance(payload, dict):
        for key in ('message', 'error'):
            if isinstance(payload.get(key), str):
                return payload[key][:300]
    return f'HTTP {result.status_code}'


def _named_workspace(claims: dict[str, str]) -> dict[str, str]:
    """``call_domain``'s ``workspace`` argument for the run's claims: the workspace ``WORKSPACE_CLAIM`` names, or
    nothing when the claims carry none (the call exactly as before). A claim that is not a well-formed workspace id
    (blank, another type, any other text) refuses: dropped, the call would act as the deployment; sent, a blank one
    would too (shared/request_workspace.py reads a blank header as none)."""
    if WORKSPACE_CLAIM not in claims:
        return {}
    workspace = claims[WORKSPACE_CLAIM]
    if not is_workspace_id(workspace):
        raise DelegationUnavailable('the run names no workspace it may call in')
    return {'workspace': workspace}


def call(function_env: str, method: str, path: str, claims: dict[str, str], *,
         body: dict | None = None, query: dict[str, Any] | None = None,
         path_parameters: dict[str, str] | None = None) -> Any:
    """Invoke one route, in the run's workspace when its claims name one; its JSON body on 2xx, else RouteError."""
    result = call_domain(DomainCall(
        function_name=os.environ.get(function_env, ''),
        method=method, path=path, body=body, query=query or {},
        path_parameters=path_parameters or {},
    ), claims=claims, **_named_workspace(claims))
    if not result.ok:
        raise RouteError(result.status_code, _message(result))
    return result.payload


def projects(method: str, path: str, claims: dict[str, str], **kwargs: Any) -> Any:
    return call('PROJECTS_FUNCTION', method, path, claims, **kwargs)


def metrics(method: str, path: str, claims: dict[str, str], **kwargs: Any) -> Any:
    return call('METRICS_FUNCTION', method, path, claims, **kwargs)


def memory(method: str, path: str, claims: dict[str, str], **kwargs: Any) -> Any:
    return call('MEMORY_FUNCTION', method, path, claims, **kwargs)


def get_project(project_id: str, claims: dict[str, str]) -> dict:
    payload = projects('GET', f'/projects/{project_id}', claims,
                       path_parameters={'project_id': project_id})
    if not isinstance(payload, dict) or not isinstance(payload.get('project'), dict):
        raise RouteError(502, 'project response was malformed')
    return payload


def get_job(project_id: str, job_id: str, claims: dict[str, str]) -> dict:
    payload = projects('GET', f'/projects/{project_id}/jobs/{job_id}', claims,
                       path_parameters={'project_id': project_id, 'job_id': job_id})
    if not isinstance(payload, dict):
        raise RouteError(502, 'job response was malformed')
    return payload


def chat_context(project_id: str, claims: dict[str, str], document_ids: list[str]) -> dict:
    """Personas + document summaries (+ content of the selected non-prototype docs)."""
    payload = projects('POST', f'/projects/{project_id}/chat-context', claims,
                       body={'selected_document_ids': document_ids[:20]},
                       path_parameters={'project_id': project_id})
    if not isinstance(payload, dict):
        raise RouteError(502, 'chat-context response was malformed')
    return payload

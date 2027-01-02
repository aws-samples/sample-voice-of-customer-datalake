"""Plan ``wait`` steps: poll a background job's status row until it ends (docs/assistant-plan-mode.md).

| ``wait.for``  | Row (read directly, status only)                                  | Done when                               |
|---------------|-------------------------------------------------------------------|-----------------------------------------|
| `source_run`  | aggregates ``SOURCE_RUN#{source}`` / ``{execution_id}``           | ``completed``                           |
| `scraper_run` | aggregates ``SCRAPER_RUN#{scraper_id}`` / ``{execution_id}``      | ``completed`` / ``completed_with_errors`` |
| `project_job` | jobs ``PROJECT#{project_id}`` / ``JOB#{job_id}`` (+ ``result.document_id``) | ``completed``                 |
| `agent_run`   | voc-agents ``AGENT#{agent_id}`` / ``RUN#{run_id}``                | ``completed``                           |

Rows are written by ``POST /sources/{source}/run`` + the ingestor, ``POST /scrapers/{id}/run`` + the web
scraper, ``shared/jobs.py``, and ``POST /agents/{id}/run`` + the run interpreter (shared/agents_store.py). An agent run
that stops for a person's answer (``needs_human``) keeps its wait pending until the timeout, and a timed-out
agent-run wait names the run (:func:`timeout_error`). An agent-run wait reads only a run the plan's own run_agent
step started (its run_id is that step's output, the agents API's answer to the approver's own request:
plan/wait-rules.ts), so the approver's access to the agent is not re-checked at each poll. A wait learns a status and a
count, never row content, so a reference to a job the approver cannot see leaks nothing but "it ended". The one id it
records is a project job's document (``document_id``, 8.00.00), and only for a job a step of the plan started as the
approver (its ``job_id`` a ``{{sN.job_id}}`` reference): a later PRD step reads the plan's PR/FAQ by it, and a
prototype step its PRD and PR/FAQ. An id may be a literal or a
``{{sN.output}}`` reference to an earlier step's recorded output.

In a workspace (``poll``'s keyword-only ``workspace``, since 7.29.00) a source run's and a scraper run's row are that
workspace's, ``WS#{ws}#SOURCE_RUN#{source}`` and ``WS#{ws}#SCRAPER_RUN#{scraper_id}`` (shared/run_rows.py), read
through shared/workspace_config.py ``get_scoped_item``: the conductor passes a plan's own workspace (its META's) for
these two kinds, where a workspace's run writes them, after it has re-checked that the plan's approver is still a
member there (agents/plan_identity.py; the approval required it too, api/agents_handler.py). A project job's row is
``WS#{ws}#PROJECT#{id}`` / ``JOB#{job_id}`` when its route ran in a workspace (3h-S8), which the projects seam decides:
the conductor passes the plan's workspace for it only while the seam resolves one (``SEAM_KINDS``), the deployment's
before the flip, as the job's row is then. An agent's run is the workspace's too (``WS#{ws}#AGENT#{agent_id}`` /
``RUN#{run_id}``, 8.00.00): a workspace's agents run in its own keys, so a plan approved there waits on its agent's run
there. Without a workspace the request is the one sent before.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import agents_store
from shared.logging import logger
from shared.plan_schema import CONTRACT
from shared.project_keys import project_pk
from shared.run_rows import scraper_run_partition, source_run_partition
from shared.tables import get_aggregates_table, get_jobs_table
from shared.workspace_config import get_scoped_item
from shared.ws_repo import WorkspaceScope

WAIT_PENDING: Final = 'pending'
WAIT_DONE: Final = 'done'
WAIT_FAILED: Final = 'failed'
DEFAULT_TIMEOUT_MINUTES: Final = 60

_REFERENCE_RE: Final = re.compile(CONTRACT['patterns']['reference'], re.ASCII)


def _project_job_partition(workspace: WorkspaceScope | None, project_id: str) -> str:
    """A project job's partition in voc-jobs: the workspace's when given (3h-S8: a project route started in a workspace
    keeps its job row there, api/projects_handler.py ``_job_event``), else the deployment's."""
    return project_pk(project_id, workspace=workspace)


def _agent_partition(workspace: WorkspaceScope | None, agent_id: str) -> str:
    """An agent's partition in voc-agents, where its runs' rows live (``AGENT#{agent_id}``, or
    ``WS#{ws}#AGENT#{agent_id}`` for a plan approved in a workspace: its agents run there, W1)."""
    return agents_store.agent_key(agent_id, workspace=workspace)['pk']


@dataclass(frozen=True)
class _Target:
    """Where one ``wait.for`` kind's status row lives and which statuses end it. Every partition builder takes
    ``(workspace, id)``."""

    table: str
    pk: tuple[Callable[[WorkspaceScope | None, str], str], str]    # (partition builder, wait field)
    sk: tuple[str, str]
    done: frozenset[str]
    failed: frozenset[str]
    failure: str


_TARGETS: Final[dict[str, _Target]] = {
    'source_run': _Target('aggregates', (source_run_partition, 'source'), ('', 'execution_id'),
                          frozenset({'completed'}), frozenset({'error'}), 'The import failed.'),
    'scraper_run': _Target('aggregates', (scraper_run_partition, 'scraper_id'), ('', 'execution_id'),
                           frozenset({'completed', 'completed_with_errors'}), frozenset({'error'}),
                           'The scraper run failed.'),
    'project_job': _Target('jobs', (_project_job_partition, 'project_id'), ('JOB#', 'job_id'),
                           frozenset({'completed'}), frozenset({'failed'}), 'The project job failed.'),
    'agent_run': _Target('agents', (_agent_partition, 'agent_id'), ('RUN#', 'run_id'),
                         frozenset({'completed'}), frozenset({'failed', 'cancelled'}),
                         'The agent run failed or was cancelled.'),
}
#: The kinds whose rows a workspace's run writes in that workspace (``WS#{ws}#SOURCE_RUN#…``, ``…#SCRAPER_RUN#…``, and
#: an agent's run ``WS#{ws}#AGENT#{agent_id}`` / ``RUN#…``: since W1 a workspace's agents run in its own keys,
#: shared/agent_runs_scope.py ``run_scope``): a plan approved in a workspace waits on them there, never on the
#: deployment's row of the same ids (agents/conductor/plan_decide.py).
WORKSPACE_KINDS: Final = frozenset({'source_run', 'scraper_run', 'agent_run'})
#: The kinds whose rows follow the projects seam (shared/project_request_scope.py ``RESOLVE``, 3h-S8): a project job
#: started in a workspace plan's workspace has its row there once the seam resolves the workspace, and the
#: deployment's until then (agents/conductor/plan_decide.py ``_wait_workspace``).
SEAM_KINDS: Final = frozenset({'project_job'})


@dataclass(frozen=True)
class WaitResult:
    status: str
    outputs: dict[str, str] = field(default_factory=dict)
    error: str | None = None


class UnresolvedReference(Exception):
    """A ``{{sN.output}}`` names an output no earlier step recorded."""


def resolve_value(value: object, resolved: Mapping[str, str]) -> object:
    """A literal unchanged; a whole-string ``{{sN.output}}`` → the recorded output."""
    if not isinstance(value, str):
        return value
    match = _REFERENCE_RE.fullmatch(value)
    if match is None:
        return value
    key = f'{match.group(1)}.{match.group(2)}'
    if key not in resolved:
        raise UnresolvedReference(key)
    return resolved[key]


def _key(target: _Target, wait: Mapping[str, Any], resolved: Mapping[str, str], *,
         workspace: WorkspaceScope | None) -> dict[str, str]:
    (partition, pk_field), (sk_prefix, sk_field) = target.pk, target.sk
    ident = f'{resolve_value(wait.get(pk_field), resolved)}'
    return {'pk': partition(workspace, ident),
            'sk': f'{sk_prefix}{resolve_value(wait.get(sk_field), resolved)}'}


def _read(target: _Target, key: dict[str, str], *, workspace: WorkspaceScope | None) -> Mapping[str, Any]:
    getters = {'aggregates': get_aggregates_table, 'jobs': get_jobs_table, 'agents': agents_store.get_agents_table}
    table = getters[target.table]()
    if table is None:
        raise RuntimeError(f'{target.table} table is not configured')
    return get_scoped_item(table, key, workspace, ConsistentRead=True)


def _stopped(row: Mapping[str, Any]) -> bool:
    """A paused agent run a person answered with "stop": it closes as completed with no further work
    (shared/agent_run_resume.py ``close_run``), which a plan must not take for the agent's work done."""
    decision = row.get('decision')
    return isinstance(decision, Mapping) and decision.get('decision') == 'stop'


#: The output a project job's wait records from its job's row (step-outputs.ts ``WAIT_DOCUMENT_OUTPUT``).
DOCUMENT_OUTPUT: Final = CONTRACT['wait_document_output']
_MAX_ID_CHARS: Final = 500


def _document_output(target: _Target, wait: Mapping[str, Any], row: Mapping[str, Any]) -> dict[str, str]:
    """A done project job's document (``result.document_id``, which a document job writes as it ends: shared/jobs.py
    ``update_job_status``), when the wait's ``job_id`` is a reference: the job one of the plan's own steps started as
    the approver (the validators allow ``produces: [document_id]`` only for a document job step's job). A literal job
    id could be anyone's job, so its wait still learns only that it ended."""
    if target is not _TARGETS['project_job'] or _REFERENCE_RE.fullmatch(str(wait.get('job_id'))) is None:
        return {}
    result = row.get('result')
    document = result.get('document_id') if isinstance(result, Mapping) else None
    return {DOCUMENT_OUTPUT: document[:_MAX_ID_CHARS]} if isinstance(document, str) and document else {}


def poll(wait: Mapping[str, Any], resolved: Mapping[str, str], *,
         workspace: WorkspaceScope | None) -> WaitResult:
    """One look at the job's status row (the workspace's when given: only for ``WORKSPACE_KINDS``; a project job's
    wait refuses one, ``NotPerWorkspaceError``). A missing row is still pending (the timeout ends it)."""
    target = _TARGETS.get(str(wait.get('for')))
    if target is None:
        return WaitResult(WAIT_FAILED, error='The step waits for an unknown kind of job.')
    try:
        key = _key(target, wait, resolved, workspace=workspace)
    except UnresolvedReference as exc:
        return WaitResult(WAIT_FAILED, error=f'The output {exc} was not recorded.')
    except ValueError:
        # Only in a workspace: an empty id makes no key there (shared/ws_repo.py WorkspaceScope.key).
        return WaitResult(WAIT_FAILED, error='The step waits for a job it does not name.')
    try:
        row = _read(target, key, workspace=workspace)
    except (ClientError, BotoCoreError):
        logger.warning('Plan wait poll failed; trying again next time', extra={'wait_for': wait.get('for')})
        return WaitResult(WAIT_PENDING)
    status = str(row.get('status'))
    if target is _TARGETS['agent_run'] and _stopped(row):
        return WaitResult(WAIT_FAILED, error='A person stopped the agent run.')
    if status in target.done:
        outputs = {'status': status}
        if row.get('items_found') is not None:
            outputs['items_found'] = str(row['items_found'])
        return WaitResult(WAIT_DONE, {**outputs, **_document_output(target, wait, row)})
    if status in target.failed:
        return WaitResult(WAIT_FAILED, error=target.failure)
    return WaitResult(WAIT_PENDING)


def timeout_error(wait: Mapping[str, Any], resolved: Mapping[str, str]) -> str:
    """Why a wait past its timeout fails: an agent-run wait names the run and its minutes."""
    if wait.get('for') != 'agent_run':
        return 'The wait timed out.'
    try:
        run = resolve_value(wait.get('run_id'), resolved)
    except UnresolvedReference:
        run = None
    named = f' {run}' if isinstance(run, str) and run else ''
    return f'The agent run{named} did not finish within {timeout_minutes(wait)} minutes.'


def timeout_minutes(wait: Mapping[str, Any]) -> int:
    value = wait.get('timeout_minutes')
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else DEFAULT_TIMEOUT_MINUTES

"""The agents every deployment starts with (docs/autonomous-agents.md → "Default agents").

``GET /agents`` called by an admin runs :func:`ensure_default_agent` (and, with the engineering module on,
:func:`ensure_engineering_agents`) before it lists. Each seeded agent is an automation of the orchestration templates
(voc-datalake/templates/orchestration/automations/, 7.50.00), compiled into the bundle this module reads
(``shared/engineering_templates.bundle``): its marker, its agent body and the flow it gets. Each has its own marker row
in ``voc-agents`` (``AGENTSEED`` / ``META`` for "Autonomous Product"; ``AGENTSEED#<slug>`` / ``META`` for each
engineering agent: Issue triage, Bug fixer and Feature builder), which decides it ONCE per deployment. Since 8.00.00 a
workspace's admin listing its Agents seeds them once in that workspace too, in its own keys (each marker a row of its
agents registry, ``marker_key``): "Autonomous Product" always, the engineering agents where the agents API lists them
(the engineering agents on and the workspace the request's engineering scope, W4):

- the marker is claimed with a conditional put (``state: seeding``); a lost race does nothing;
- "Autonomous Product": a deployment that already has any agent (archived included) is marked ``skipped``; an
  engineering agent: a deployment that already has an active agent of its name is marked ``skipped``, and any other,
  a deployment that has run for a while included, gets it once (its marker is its own, so an upgrade seeds it);
- otherwise the agent is created with its own editable copy of its workflow (the built-in template for "Autonomous
  Product", exactly what ``POST /agents`` does without a ``workflow_id``; for an engineering agent, its flow template,
  named for it and with its monthly budget), and the marker becomes ``done``.

Every seeded agent is created DISABLED: nothing runs, nothing is spent, until an admin turns it on (an engineering agent
needs its repository connection and its language first, "Set up" in the web app; its flow is seeded with its
automation's monthly budget, the owner's $50 for each, which an admin may change there or in the flow).
A failure after the claim releases the marker (``state: failed``, which a later admin GET claims again) and never
fails the listing. Deleting or archiving a seeded agent later never brings it back: the marker stays. An agent seeded
before 7.50.00 keeps the flow it was given (no stored row is rewritten); only a new deployment's Bug fixer gets the
plain Bug hunt and fix flow, Issue triage being its own agent now.
Each seeded agent names its automation (``seed``: ``issue-triage``, ``bug-fixer``, ``feature-builder``,
``autonomous-product``; 8.00.00), which ``GET /agents`` answers, so the setup guide finds a seeded automation an
administrator renamed. An agent seeded before carries none: the first listing that reads its settled marker writes the
marker's automation onto it (``_stamp_seed``, the one attribute, only where none is set).
Once a marker is known to be settled, this warm container never reads it again.
"""
from __future__ import annotations

import copy
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import timedelta
from functools import partial
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import agents_store as store
from shared import deployment_freeze, engineering_templates, workflow_schema
from shared.aws import is_conditional_check_failure
from shared.engineering_agents import engineering_agents_on
from shared.engineering_runs_scope import engineering_runs_in_scope
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.project_access import Caller
from shared.ws_repo import WorkspaceScope, agent_registry_pk

STATE_SEEDING: Final = 'seeding'
STATE_SKIPPED: Final = 'skipped'
STATE_DONE: Final = 'done'
# A released claim. The agents API role has no DeleteItem (DELETE /agents archives), so a failed
# seed overwrites its marker with this state instead of deleting it; it is claimable again.
STATE_FAILED: Final = 'failed'
# A ``seeding`` claim older than this belongs to a request that died mid-seed (the API Lambda
# answers within API Gateway's 29 s); a later admin GET takes it over.
STALE_CLAIM: Final = timedelta(minutes=15)

#: "Autonomous Product"'s automation, and the engineering agents' in the order they are seeded. Each engineering
#: automation's ``budget.monthly_usd`` (the owner's $50, 2026-11-16) is what its seeded flow's runs may spend in a
#: calendar month, the hard cap forced on every run of it; the Set up dialog shows it and an admin changes it in the flow
#: (its Workflow tab). The agent still needs its connection and language before it can be enabled.
DEFAULT_AUTOMATION: Final = 'autonomous-product'
ENGINEERING_AUTOMATIONS: Final = ('issue-triage', 'bug-fixer', 'feature-builder')

# (table name, marker pk/sk) pairs whose marker is known to be settled in this warm container.
_settled: set[tuple[str, str]] = set()


def automation(automation_id: str) -> Mapping[str, Any]:
    """One seeded automation of the bundle: ``seed_marker``, ``body``, ``flow``, ``monthly_budget_usd``."""
    for item in engineering_templates.bundle()['automations']:
        if item['id'] == automation_id:
            return item
    raise LookupError(f'no automation {automation_id} in the orchestration bundle')


def engineering_flow_allowed(definition: Mapping[str, Any], workspace: WorkspaceScope | None) -> bool:
    """Whether ``definition`` may be written in ``workspace``'s library: an agents workflow anywhere; an engineering
    flow (``voc-workflow/2``) in the deployment's, as before, and (8.00.00, W4: every workspace's engineering agents
    are its own) in a workspace only while the engineering agents are on and the workspace is the request's current
    engineering scope (shared/engineering_runs_scope.py ``engineering_runs_in_scope``: the agents API's middleware
    entered it), where the agents API lists and runs them."""
    if workspace is None or definition.get('schema') != workflow_schema.SCHEMA_V2:
        return True
    return engineering_agents_on() and engineering_runs_in_scope(workspace.ws)


def _require_flow_allowed(definition: Mapping[str, Any], workspace: WorkspaceScope | None) -> None:
    """ValueError (nothing written) for an engineering flow where ``engineering_flow_allowed`` refuses it."""
    if not engineering_flow_allowed(definition, workspace):
        raise ValueError('an engineering flow is written only where the engineering agents run')


def default_workflow_copy(table: Any, name: str, caller: Caller, *, workspace: WorkspaceScope | None) -> str:
    """A fresh, editable copy of the built-in template for a new agent (in ``workspace``'s library, the
    deployment's without one); its workflow id: ``POST /agents``' copy, and the default agent's (8.00.00, in a
    workspace too). The template is an agents workflow; an engineering flow is copied into a workspace only where
    ``engineering_flow_allowed`` lets it (ValueError otherwise, nothing written)."""
    definition = workflow_schema.default_template()
    _require_flow_allowed(definition, workspace)
    definition['name'] = f'{name} workflow'[:workflow_schema.MAX_NAME_CHARS]
    created = store.create_workflow(
        table, definition, created_by=caller.subject, username=caller.username,
        now=store.utc_now(), derived_from=workflow_schema.DEFAULT_WORKFLOW_ID, workspace=workspace,
    )
    return created['workflow_id']


def _template(template_id: str) -> dict[str, Any]:
    """An engineering flow template's definition (a copy)."""
    for template in engineering_templates.list_templates():
        if template['template_id'] == template_id:
            return copy.deepcopy(template['definition'])
    raise LookupError(f'no engineering flow template {template_id}')


def seeded_flow(automation_id: str) -> dict[str, Any]:
    """An engineering automation's flow: its template, named for the agent, with the automation's monthly budget.
    Bug fixer's is *Bug hunt and fix* as the template has it (the hunt, its board, the quality gate, the commit and the
    pull request, which the broker opens with ``Fixes #N``): Issue triage is its own agent since 7.50.00, and a Bug
    fixer seeded before keeps the triage steps 7.47.00 joined in front."""
    seeded = automation(automation_id)
    return {**_template(str(seeded['flow'])), 'name': f'{seeded["name"]} workflow'[:workflow_schema.MAX_NAME_CHARS],
            'budget': {'monthly_usd': seeded['monthly_budget_usd']}}


@dataclass(frozen=True)
class Seed:
    """One seeded agent: its automation's id (the agent's ``seed``), its deployment marker, its body and its
    workflow's definition (None: the built-in template's copy)."""

    automation_id: str
    key: Mapping[str, str]
    body: Mapping[str, Any]
    flow: Callable[[], dict[str, Any]] | None = None


def _seed_of(automation_id: str, *, engineering: bool) -> Seed:
    seeded = automation(automation_id)
    return Seed(automation_id, dict(seeded['seed_marker']), copy.deepcopy(seeded['body']),
                partial(seeded_flow, automation_id) if engineering else None)


DEFAULT_SEED: Final = _seed_of(DEFAULT_AUTOMATION, engineering=False)
ENGINEERING_SEEDS: Final = tuple(_seed_of(name, engineering=True) for name in ENGINEERING_AUTOMATIONS)
#: The seeded engineering automations' names, folded, in the loop's order (Issue triage, Bug fixer, Feature builder).
_LOOP_NAMES: Final = tuple(str(seed.body['name']).strip().lower() for seed in ENGINEERING_SEEDS)


def list_order(agent: Mapping[str, Any]) -> tuple[int, str, str]:
    """``GET /agents``' order (7.50.01): the agents that are not engineering agents by name, then the engineering ones,
    the seeded automations first in the loop's order (Issue triage, Bug fixer, Feature builder: the setup guide's and
    the docs'), each found as the guide finds it (by its ``seed``, then by its seeded name), then any other by name."""
    name = str(agent.get('name') or '')
    rank = 0
    if store.is_engineering_agent(agent):
        rank = 1 + _loop_rank(agent.get('seed'), name.strip().lower())
    return rank, name.lower(), str(agent.get('agent_id'))


def _loop_rank(seed: object, folded_name: str) -> int:
    """Where an engineering agent stands in the loop: its seed's place, else its seeded name's, else after them."""
    if seed in ENGINEERING_AUTOMATIONS:
        return ENGINEERING_AUTOMATIONS.index(str(seed))
    return _LOOP_NAMES.index(folded_name) if folded_name in _LOOP_NAMES else len(_LOOP_NAMES)


#: (8.00.00) A workspace's marker of a seeded agent: a row of its own agents registry (``WS#{ws}#AGENT_REGISTRY`` /
#: ``SEED#<automation id>``, shared/ws_repo.py ``agent_registry_pk``), so it needs no partition of its own and leaves
#: with the registry when the workspace is deleted; never the deployment's ``AGENTSEED…`` row. The workspace export
#: reads every ``SEED#`` row as bookkeeping (jobs/workspace_export/agents.py ``SEED_SK_PREFIX``).
WORKSPACE_SEED_SK_PREFIX: Final = 'SEED#'
#: The default agent's ("Autonomous Product"); LOCKSTEP with scripts/workspaces/migration_agents.py, which copies the
#: deployment's ``AGENTSEED`` marker there.
WORKSPACE_SEED_SK: Final = f'{WORKSPACE_SEED_SK_PREFIX}{DEFAULT_AUTOMATION}'


def marker_key(seed: Seed, workspace: WorkspaceScope | None) -> dict[str, str]:
    """Where ``seed``'s marker is: the deployment's ``seed.key``, or the workspace's registry row
    ``SEED#<automation id>`` (``WORKSPACE_SEED_SK`` for "Autonomous Product"; Issue triage, Bug fixer and Feature
    builder each their own)."""
    if workspace is None:
        return dict(seed.key)
    return {'pk': agent_registry_pk(workspace), 'sk': f'{WORKSPACE_SEED_SK_PREFIX}{seed.automation_id}'}


@dataclass(frozen=True)
class _Place:
    """Where one seed is decided: the table seen in its scope (``table_view``), the marker's key and the scope."""

    view: Any
    key: Mapping[str, str]
    workspace: WorkspaceScope | None


def _settled_marker(place: _Place) -> dict[str, Any] | None:
    """The marker when it says the seed is decided (``done`` / ``skipped``), else None."""
    item = place.view.get_item(place.key, ConsistentRead=True).get('Item')
    return item if isinstance(item, dict) and item.get('state') in (STATE_DONE, STATE_SKIPPED) else None


def _stamp_seed(place: _Place, seed: Seed, marker: Mapping[str, Any]) -> None:
    """(8.00.00) An agent seeded before agents named their seed gets it from its settled ``done`` marker: the one
    attribute, only on the agent the marker names, only where none is set (a conditional update; the agent gone, or
    stamped already, changes nothing). Never under M3's freeze (a read making a write, ``read_may_write``). Best
    effort: a failed write is logged, and the listing goes on (a later container tries again)."""
    agent_id = marker.get('agent_id')
    if marker.get('state') != STATE_DONE or not isinstance(agent_id, str) or not store.is_agent_id(agent_id):
        return
    if not deployment_freeze.read_may_write(None if place.workspace is None else place.workspace.ws):
        return
    try:
        place.view.update_item(
            store.agent_key(agent_id, workspace=place.workspace), UpdateExpression='SET #seed = :seed',
            ConditionExpression='attribute_exists(pk) AND attribute_not_exists(#seed)',
            ExpressionAttributeNames={'#seed': 'seed'}, ExpressionAttributeValues={':seed': seed.automation_id})
    except ClientError as exc:
        if not is_conditional_check_failure(exc):
            logger.exception('A seeded agent could not be given its seed', extra={'agent_id': agent_id})
    except BotoCoreError:
        logger.exception('A seeded agent could not be given its seed', extra={'agent_id': agent_id})


def _claim(place: _Place, caller: Caller) -> bool:
    """Write the ``seeding`` marker; False when another live request (or an earlier seed) holds it.

    Claimable: no marker, a released (``failed``) one, or a ``seeding`` claim older than STALE_CLAIM.
    """
    now = store.utc_now()
    try:
        place.view.put_item(
            {**place.key, 'state': STATE_SEEDING, 'claimed_by': caller.subject, 'claimed_at': store.iso(now)},
            ConditionExpression=('attribute_not_exists(pk) OR #state = :failed '
                                 'OR (#state = :seeding AND claimed_at < :stale)'),
            ExpressionAttributeNames={'#state': 'state'},
            ExpressionAttributeValues={':failed': STATE_FAILED, ':seeding': STATE_SEEDING,
                                       ':stale': store.iso(now - STALE_CLAIM)},
        )
    except ClientError as exc:
        if is_conditional_check_failure(exc):
            return False
        raise
    return True


def _settle(place: _Place, state: str, agent_id: str | None = None) -> None:
    item: dict[str, Any] = {**place.key, 'state': state, 'settled_at': store.iso(store.utc_now())}
    if agent_id:
        item['agent_id'] = agent_id
    place.view.put_item(item)


def _workflow_for(table: Any, seed: Seed, name: str, caller: Caller, workspace: WorkspaceScope | None) -> str:
    if seed.flow is None:
        return default_workflow_copy(table, name, caller, workspace=workspace)
    definition = seed.flow()
    _require_flow_allowed(definition, workspace)
    created = store.create_workflow(table, definition, created_by=caller.subject, username=caller.username,
                                    now=store.utc_now(), workspace=workspace)
    return created['workflow_id']


def _already_has(seed: Seed, agents: list[dict]) -> bool:
    """Whether the scope has what the seed would add: any agent at all for "Autonomous Product"; an active agent
    of its name for an engineering agent (one an administrator made by hand is kept, never doubled)."""
    if seed.flow is None:
        return bool(agents)
    return any(agent.get('name') == seed.body['name'] and agent.get('status') != store.AGENT_STATUS_ARCHIVED
               for agent in agents)


def _seed(table: Any, caller: Caller, categories_config: Callable[[], list[dict]], seed: Seed,
          workspace: WorkspaceScope | None) -> tuple[str, str | None]:
    """Create the seeded agent unless the scope has it; the marker state and the agent id."""
    if _already_has(seed, store.list_agents(table, workspace=workspace)):
        return STATE_SKIPPED, None
    fields = store.normalize_agent(dict(seed.body), categories_config())
    workflow_id = _workflow_for(table, seed, fields['name'], caller, workspace)
    fields['workflow_id'] = workflow_id
    # Which automation it is (8.00.00): an agent's name is editable, its seed is not (never an editable field).
    fields['seed'] = seed.automation_id
    try:
        agent = store.create_agent(table, fields, created_by=caller.subject, now=store.utc_now(), workspace=workspace)
    except Exception:
        _archive_orphan(table, workflow_id, caller, workspace)
        raise
    return STATE_DONE, agent['agent_id']


def _archive_orphan(table: Any, workflow_id: str, caller: Caller, workspace: WorkspaceScope | None) -> None:
    """The workflow copy of an agent that was never created leaves the library (best effort)."""
    try:
        store.archive_workflow(table, workflow_id, archived_by=caller.subject, username=caller.username,
                               now=store.utc_now(), workspace=workspace)
    except Exception:
        logger.exception('Default agent seeding could not archive its orphan workflow',
                         extra={'workflow_id': workflow_id})


def _release(place: _Place) -> None:
    """Release the claim so a later admin GET retries (best effort: it is already a failure path)."""
    try:
        _settle(place, STATE_FAILED)
    except (ClientError, BotoCoreError):
        logger.exception('Default agent seeding could not release its marker')


def _ensure(table: Any, caller: Caller, categories_config: Callable[[], list[dict]], seed: Seed, *,
            workspace: WorkspaceScope | None) -> str | None:
    """Seed ``seed`` once per scope (the deployment's, or ``workspace``'s: 8.00.00); the new agent's id, or None. Never
    raises. A read makes this write (an admin's GET /agents), so under M3's freeze, which holds the deployment's rows,
    nothing is seeded and nothing is memoised: the listing answers as before, and a listing after the freeze seeds
    (shared/deployment_freeze.py ``read_may_write``)."""
    place = _Place(table_view(workspace, table), marker_key(seed, workspace), workspace)
    memo = (str(getattr(table, 'name', '')), f'{place.key["pk"]}/{place.key["sk"]}')
    if memo in _settled:
        return None
    claimed = False
    try:
        marker = _settled_marker(place)
        if marker is not None:
            _stamp_seed(place, seed, marker)
            _settled.add(memo)
            return None
        if not deployment_freeze.read_may_write(None if workspace is None else workspace.ws):
            return None
        if not _claim(place, caller):
            return None  # another request is seeding right now; not memoised, it may still fail
        claimed = True
        state, agent_id = _seed(table, caller, categories_config, seed, workspace)
        _settle(place, state, agent_id)
    except Exception:
        logger.exception('Default agent seeding failed; a later admin listing retries', extra={'seed': seed.key['pk']})
        if claimed:
            _release(place)
        return None
    _settled.add(memo)
    if agent_id:
        logger.info('Default agent created', extra={'agent_id': agent_id, 'seed': seed.key['pk'],
                                                    'in_workspace': workspace is not None})
    return agent_id


def ensure_default_agent(table: Any, caller: Caller, categories_config: Callable[[], list[dict]], *,
                         workspace: WorkspaceScope | None) -> str | None:
    """Seed "Autonomous Product" once per deployment, and (8.00.00) once per workspace in ``workspace``'s own keys
    (its marker ``marker_key``, its agent and workflow copy the workspace's, never another's); the new agent's id, or
    None. Never raises.

    ``categories_config`` is read only when the agent is actually created.
    """
    return _ensure(table, caller, categories_config, DEFAULT_SEED, workspace=workspace)


def ensure_engineering_agents(table: Any, caller: Caller, categories_config: Callable[[], list[dict]], *,
                              workspace: WorkspaceScope | None) -> list[str]:
    """Seed "Issue triage", "Bug fixer" and "Feature builder" once each per scope: the deployment's, or (8.00.00)
    ``workspace``'s own keys (each marker ``marker_key``, its agent and flow the workspace's, never another's). The
    caller runs it only where the engineering agents are on and the scope is the request's engineering scope (agents
    API ``_seed_defaults``); a flow is never written elsewhere (``engineering_flow_allowed``: the seed fails, its marker
    released). The new agents' ids. Never raises."""
    return [agent_id for seed in ENGINEERING_SEEDS
            if (agent_id := _ensure(table, caller, categories_config, seed, workspace=workspace)) is not None]

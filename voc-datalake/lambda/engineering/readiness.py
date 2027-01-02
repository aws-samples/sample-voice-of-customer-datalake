"""Readiness (7.50.00): whether an engineering agent (an automation) or a flow template can run here, check by check.

Pure: every read is a port (``ReadinessPorts``) the caller wires (``readiness_aws.py`` for the Agents API's
``GET /agents/engineering/readiness``), and a port that cannot answer raises ``ReadFailed``, which the check answers
``unknown`` (never a pass). Each check answers ``{id, status, detail, fix, docs, required}``: ``status`` one of
``pass``, ``fail``, ``warn`` or ``unknown``; ``fix`` what a person does about it; ``docs`` where the doc explains it
(``docs/autonomous-engineering.md#readiness-75000`` and the sections it links). A check the subject does not need
(an Issues source for a flow no issue starts) passes, saying so.

The owner's list, in order: the connection and the App installation covering its repository; the CI attestation and
the host's branch rules (``ci_protection``: the broker reads them with the connection's own token at each push, so
this answers ``unknown`` unless a reader is wired); an image for the language; the knowledge pack and the tenets
where the flow's ``requires`` asks for them; the Issues source (deployment-wide) and the trigger's label; the enabling
administrator's STORED way of working (``connectors/dial.py``: no row is Human-driven, which pushes nothing); the
budget and the hard cap; Bedrock access for every model the flow's roles run on (their cards' models,
``skills/templates.py``, and any step's own ``model``); the AgentCore sessions quota and the build memory setting;
the sessions' network; the sessions' sandbox (7.50.03: the walls the language's last session said it ran behind,
``runtime/sandbox.py``; unknown until a session of the image has started); the Kiro harness (7.53.00, ``kiro``: for a
deployment that runs a role of the flow on Kiro, its API key stored as a SecureString and the image's kiro-cli the pinned
one, as the language's last session said); the workspace bucket's create-only probe.

``REQUIRED`` (the owner's decision, 2026-11-16) are the checks a run truly needs: the connection, the CI attestation,
the image, the models, the budget and the dial. Engineering Enable is refused (409) while one of them fails; the rest
are advice, and the setup guide says so.

``preview`` (7.50.01) answers for a subject as if it were set up with another connection or language, read-only: the
Set up dialog asks it of what it has selected before it saves anything. Enable always evaluates what is stored.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Final, Literal, Protocol

from engineering.connectors.hosts import FINE_GRAINED
from engineering.runtime.caps import (
    DEFAULT_TOKEN_PRICES,
    PRICE_READ_OK,
    PriceRead,
    TokenPrice,
    model_prices,
    price_read,
)
from engineering.runtime.harness.kiro_pin import kiro_model
from engineering.runtime.harness.model_choice import (
    BEDROCK_MODELS,
    FABLE_NOT_OFFERED,
    RETENTION_MODE,
    RETENTION_REREAD,
    bedrock_model,
    listed_fable,
    native_only,
    needs_retention,
    no_listed_fable,
    not_enabled,
    put_refused,
    recorded_mode,
    retention_set,
    unreadable_code,
)
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.outputs import PLAN_REVIEWER
from shared.ai_mode import MODE_AI_ASSISTED, MODE_AI_DRIVEN, MODE_HUMAN_DRIVEN, MODES
from shared.dynamo_values import string_list as _texts
from shared.model_config import ALLOWED_MODEL_IDS
from shared.workflow_engineering import (
    agent_role,
    declared_requires,
    flow_pushes,
    start_params,
    step_nodes,
    step_roles,
    typed_steps,
)

Status = Literal['pass', 'fail', 'warn', 'unknown']
DOCS: Final = 'docs/autonomous-engineering.md'
READINESS_DOCS: Final = f'{DOCS}#readiness-75000'
#: The checks, in the order they are answered (7.57.00: a fork connection's ``fork`` and ``upstream_pr``, neither of
#: them required; 7.60.00: a fine-grained connection's ``write_token``, not required either: an expired or unset token
#: fails the ``connection`` check of a flow that pushes, which is).
CHECK_IDS: Final = ('connection', 'app_installation', 'write_token', 'fork', 'upstream_pr', 'ci_attestation',
                    'ci_protection', 'image', 'pack', 'tenets', 'issues_source', 'issue_label', 'dial', 'budget',
                    'hard_cap', 'bedrock_models', 'fable_retention', 'fable_price', 'agentcore_quota', 'memory_setting',
                    'network', 'sandbox', 'kiro',
                    'session_storage')
#: What a run truly needs (owner decision): Enable is refused while one of these fails.
REQUIRED: Final = frozenset({'connection', 'ci_attestation', 'image', 'bedrock_models', 'budget', 'dial'})
#: The ways of working that let a run push and open a pull request (connectors/dial.py PUSHING_MODES; the modes are
#: shared/ai_mode.py's ``MODES``, and the roles whose work leaves as code shared/workflow_engineering.py's).
PUSHING_MODES: Final = frozenset({MODE_AI_ASSISTED, MODE_AI_DRIVEN})
#: Where an administrator sets a person's way of working (Administration → Privacy & access → Users, 7.59.00).
USERS_PATH: Final = '/admin/access/users'
#: The deployment's GitHub Issues card (Administration → Sources → Source settings in its Deployment scope, opened at it:
#: frontend adminPaths.ts, 7.59.00; 7.54.00's /admin/sources/github_issues is redirected there).
ISSUES_CARD_PATH: Final = '/admin/sources/plugins/github_issues?scope=deployment'
#: The label the connections create on each repository (connectors/connections.py ISSUE_LABEL): the only one whose
#: presence readiness knows.
CREATED_LABEL: Final = 'voc-agent'
#: Each way of working by the name Administration → Privacy & access → Users shows it under.
MODE_NAMES: Final = {MODE_HUMAN_DRIVEN: 'Human-driven', MODE_AI_ASSISTED: 'AI-assisted', MODE_AI_DRIVEN: 'AI-driven'}
#: Learn's model, as ``flow_models`` names its caller (the run-end step, plan §5; the coach's card has no model).
LEARN: Final = 'learn'
#: The model access statuses (shared/image_model_status.py): only ``available`` runs.
MODEL_AVAILABLE: Final = 'available'
#: The build runtimes' resource configuration (engineering-agentcore.ts BUILD_MEMORY_MIB) and the regions whose
#: CloudFormation schema lacked ``ResourceConfigurations`` on 2026-11-15 (the stack's comment; plan §13.8).
BUILD_MEMORY_MIB: Final = 8192
REGIONS_WITHOUT_BUILD_SIZES: Final = frozenset({'us-east-1', 'us-west-2', 'eu-west-1', 'eu-central-1',
                                                'ap-northeast-1'})
#: The roles every run has, whatever its flow names: its coordinator.
ALWAYS: Final = frozenset({'coordinator'})
#: The roles a quality gate step runs (its runner and its final go).
GATE_ROLES: Final = ('gate-runner', 'final-go')


class ReadFailed(Exception):
    """A port that could not read what it was asked (a refused or failed call): the check answers ``unknown``."""


class PreviewRefused(ValueError):
    """A preview's connection or language that readiness does not take (the API's 400)."""


@dataclass(frozen=True)
class Check:
    id: str
    status: Status
    detail: str
    fix: str = ''
    docs: str = READINESS_DOCS

    @property
    def required(self) -> bool:
        return self.id in REQUIRED

    @property
    def blocking(self) -> bool:
        """A required check that does not pass: a run cannot go (an ``unknown`` one included: never assumed)."""
        return self.required and self.status != 'pass'

    def view(self) -> dict[str, Any]:
        return {'id': self.id, 'status': self.status, 'detail': self.detail, 'fix': self.fix, 'docs': self.docs,
                'required': self.required}


@dataclass(frozen=True)
class Subject:
    """What readiness is asked of: an automation (an engineering agent, ``kind`` automation) or a flow template.

    ``definition``: the flow (``voc-workflow/2``); ``workflow_id``: the stored flow whose month spend the hard cap
    reads ('' for a template); ``connection``/``language``: the agent's settings ('' for none named); ``trigger``:
    its ``github_issue`` trigger, if any; ``person``: whose stored way of working its runs follow (the enabling
    administrator, or the asker for an agent not enabled yet), and ``person_name`` their username, as the checks name
    them ('' when not known)."""

    kind: Literal['automation', 'flow']
    id: str
    name: str
    definition: Mapping[str, Any]
    person: str
    person_name: str = ''
    #: What a run of the flow needs (``flow_requires``: its template's ``requires``, plan §2).
    requires: Mapping[str, Any] = field(default_factory=dict)
    workflow_id: str = ''
    connection: str = ''
    language: str = ''
    budget_usd: Decimal | None = None
    trigger: Mapping[str, Any] | None = None

    def view(self) -> dict[str, Any]:
        return {'kind': self.kind, 'id': self.id, 'name': self.name, 'connection': self.connection or None,
                'language': self.language or None}


@dataclass(frozen=True)
class Settings:
    """The deployment's own settings the checks read (the Agents API's environment)."""

    #: The languages with an agent runtime (``-c engineeringImages`` with a network).
    image_languages: frozenset[str] = frozenset()
    #: Whether the sessions have a network (``-c engineeringAgentNetwork``).
    network: bool = False
    build_memory_mib: int = 0
    region: str = ''
    #: The agent sessions this deployment runs at once (``-c engineeringMaxSessions``).
    max_sessions: int = 0
    #: The model each role's card names (``skills/templates.py`` ``card_models``).
    card_models: Mapping[str, str] = field(default_factory=dict)
    #: The roles this deployment runs on Kiro (7.53.00, ``-c engineeringHarness``: runtime/harness_switch.py), its key's
    #: parameter, and the kiro-cli version its images must hold (harness/kiro.py ``KIRO_CLI_VERSION``).
    kiro_roles: frozenset[str] = frozenset()
    kiro_key_parameter: str = ''
    kiro_version: str = ''
    #: (7.58.00) Each role's model choice (the Registry's: runtime/harness/model_choice.py), only the
    #: roles that have one, and the Bedrock models the native harness may run here (granted and priced:
    #: runtime/harness_switch.py ``native_models``; empty when not known).
    model_choices: Mapping[str, str] = field(default_factory=dict)
    native_models: frozenset[str] = frozenset()
    #: (7.617.00) What "Use Fable for the judgement seats" makes each native seat run while it is on
    #: (``judgement_fable.applied``'s choices: ``fable``), beneath the roles' own choices as at a start
    #: (runtime/handler.py ``_start_models``); never a person's choice, so ``Chosen:`` does not list it.
    judgement_choices: Mapping[str, str] = field(default_factory=dict)
    #: (7.617.00) The Kiro model the setting makes each judgement seat on Kiro run: the stored key's listed Fable
    #: (``judgement_fable.applied``'s Kiro choices, without their mark), beneath the role's own choice, as at a start.
    judgement_kiro: Mapping[str, str] = field(default_factory=dict)
    #: (8.00.00) The stored Kiro key's listed models (none, or not read), whose Fable model a role on Kiro with a Fable
    #: choice runs (``model_choice.listed_fable``, as its start and launch read it).
    kiro_listed: tuple[str, ...] = ()
    #: (7.614.00) The retention record as the deployment's retention resource wrote it (``ENGINEERING_FABLE_RETENTION``:
    #: the mode, with a refused put's mark; '' when none is recorded; since 7.616.00 its SSM parameter read for the
    #: request, ``model_choices.request_env``, ``unreadable;code=<code>`` when it cannot be read: ``_fable_retention``
    #: and ``bedrock_models`` name the cause): Fable runs only where it is exactly
    #: ``aws_review`` (``model_choice.retention_set``); ``recorded_mode`` and ``put_refused`` read it for display.
    fable_retention: str = ''
    #: (7.616.00) The record's SSM parameter, as the Agents API is told it (``ENGINEERING_FABLE_RETENTION_PARAMETER``;
    #: '' where it is not), which an unreadable record's fix names.
    fable_retention_parameter: str = ''
    #: (7.614.00) Whether the deployment runs with ``-c engineeringFableRetention=false``
    #: (``ENGINEERING_FABLE_RETENTION_SWITCH`` ``off``): the resource only reads, so readiness does not warn of the mode.
    fable_retention_off: bool = False
    #: (7.614.00) The granted-and-priced models held back only by the retention (``harness_switch.retention_held``):
    #: only they get the retention's line and fix; a typed Fable id not among them is not enabled, as any other model.
    #: None: not known here (every Fable id is taken as held).
    retention_held: frozenset[str] | None = None
    #: (7.614.00) The deployment's inference scope (``BEDROCK_INFERENCE_SCOPE``): under ``eu`` Fable is not offered at
    #: all, so its retention is never the reason.
    inference_scope: str = 'global'
    #: (7.617.00) The Fable price record (``ENGINEERING_MODEL_PRICE_READ``: the deploy's Price List read, its SSM
    #: parameter read for the request, ``model_choices.readiness_env``; ``unreadable;code=<code>`` when it cannot be
    #: read; '' where the deployment has no price resource), its parameter's name
    #: (``ENGINEERING_FABLE_PRICE_PARAMETER``), and ``-c engineeringModelPrices`` as the Agents API has it
    #: (``ENGINEERING_MODEL_PRICES``): ``_fable_price``.
    fable_price: str = ''
    fable_price_parameter: str = ''
    model_prices: str = ''
    #: (7.60.00) Today (UTC), which a fine-grained token's expiry is read against; None: the clock's.
    today: date | None = None

    def day(self) -> date:
        return self.today if self.today is not None else datetime.now(UTC).date()

    def run_models(self) -> dict[str, str]:
        """The model each role's session asks Bedrock for: its card's, or on the native harness its model choice's
        (``auto``: the card's), else what the judgement setting makes it run (7.617.00); a role on Kiro keeps its
        card's, as before 7.58.00."""
        return {role: bedrock_model(self.model_choices.get(role) or self.judgement_choices.get(role, ''), card)
                if role not in self.kiro_roles else card for role, card in self.card_models.items()}


class ReadinessPorts(Protocol):
    """What the checks read; each raises ``ReadFailed`` when it cannot answer."""

    def connection(self, connection_id: str) -> Mapping[str, Any] | None:
        """The stored connection's row (``repository``, ``host``, ``repository_private``, ``credential_kind``,
        ``app_id``, ``installation_id``), None for none."""
        ...

    def installation_repositories(self, connection: Mapping[str, Any]) -> tuple[frozenset[str], bool] | None:
        """The repositories the connection's GitHub App installation covers, and whether the list was cut; None when
        this deployment cannot read it from here (a connection with its own App key, which only the broker reads)."""
        ...

    def attested(self, connection_id: str, repository: str) -> bool:
        """Whether an administrator's CI attestation holds for the connection's repository."""
        ...

    def ci_protection(self, connection: Mapping[str, Any]) -> bool | None:
        """Whether the host's branch rules pass (``hosts.ci_refusal`` is None), None when not readable from here."""
        ...

    def knowledge_approved(self, connection_id: str) -> int:
        """The approved knowledge pack version of the connection's repository root (0: none)."""
        ...

    def knowledge_rendering(self, connection_id: str) -> int:
        """The number of the connection's approved docs rendering (7.52.00, ``knowledge/docs.py`` ``KDOCS``; 0:
        none)."""
        ...

    def tenets_accepted(self, connection_id: str) -> int:
        """The connection's accepted tenets version (7.52.00, ``knowledge/tenets.py``; 0: none)."""
        ...

    def issues_source_reads(self, repository: str) -> bool:
        """Whether the deployment-wide GitHub Issues source has read ``repository`` (its watermark exists)."""
        ...

    def issues_source_lists(self, repository: str) -> bool | None:
        """Whether the deployment-wide GitHub Issues source's settings name ``repository`` with a way to sign in (an
        App or a token: connectors/issues_sync.py, 7.50.02, which its connection's switch adds it with); None where
        the source is not deployed here."""
        ...

    def label_state(self, connection_id: str) -> str:
        """The ``voc-agent`` label's state on the connection's repository as its connection last recorded it
        (issues_sync.py: ``created`` | ``present`` | ``failed``; '' for none recorded)."""
        ...

    def mode(self, person: str) -> str:
        """The person's STORED way of working: one of ``MODES``, or ``NOT_SET`` ('') when none is saved
        (``connectors/dial.py`` ``stored``: a run pushes nothing either way until AI-assisted or AI-driven is saved)."""
        ...

    def hard_cap_on(self) -> bool:
        ...

    def month_spend_usd(self, workflow_id: str) -> Decimal:
        """What the flow spent this month (the spend ledger's ``FLOW#`` total)."""
        ...

    def month_held_usd(self, workflow_id: str) -> Decimal:
        """(8.00.00 review) What the flow's live hard-capped runs hold this month (the same row's ``held_usd``,
        engineering/budget_holds.py): a start gets only the budget less what was spent and this."""
        ...

    def models_access(self, model_ids: list[str]) -> Mapping[str, str]:
        """Each model's access in this account and region: ``available`` | ``no_access`` | ``not_subscribed`` |
        ``not_in_region`` | ``unknown`` (a model left out of the answer reads ``unknown``)."""
        ...

    def model_agreement(self, model: str) -> str:
        """(7.616.00) ``model``'s agreement status (``agreementAvailability.status``: ``AVAILABLE``, ``PENDING``,
        ``NOT_AVAILABLE``, ``ERROR``) as the last ``models_access`` read it, never another read; '' when it did not
        read it (late, failed, or not asked)."""
        ...

    def session_quota(self) -> float:
        """AgentCore's active sessions quota for the account and region."""
        ...

    def probe_storage(self) -> bool:
        """The workspace bucket's create-only probe: True when it answered as a create-only bucket does."""
        ...

    def sandbox_walls(self, language: str) -> SandboxSeen | None:
        """The walls the language's last session said it runs behind (the runtime's record), None for none yet."""
        ...

    def kiro_key(self, parameter: str) -> str | None:
        """The Kiro key parameter's type as SSM describes it (``SecureString``, ``String``, …), None when it is not
        stored: its metadata only, never its value."""
        ...

    def fork_parent(self, connection: Mapping[str, Any]) -> str | None:
        """What a fork connection's repository is a fork of on GitHub now (7.57.00: its ``parent``, read through the
        token function with a read-only token), '' when it is no fork, None when GitHub has no such repository."""
        ...


@dataclass(frozen=True)
class SandboxSeen:
    """A language's last recorded walls (``runtime/sandbox.py`` ``Recorded``, as readiness reads it): the agent's
    egress wall and repository code's (``iptables``, ``namespaces`` or ``none``), the hard-link guards, and when."""

    egress: str
    code: str
    hardlink_guard: tuple[str, ...]
    at: str
    #: The image's kiro-cli version as that session's runner said it (7.53.00; '' for none).
    kiro_cli: str = ''


@dataclass(frozen=True)
class Report:
    subject: Subject
    checks: tuple[Check, ...]

    @property
    def ready(self) -> bool:
        return not self.failing

    @property
    def failing(self) -> tuple[Check, ...]:
        """The required checks that do not pass (what Enable's 409 names)."""
        return tuple(check for check in self.checks if check.blocking)

    def view(self) -> dict[str, Any]:
        return {'subject': self.subject.view(), 'ready': self.ready,
                'checks': [check.view() for check in self.checks]}


# ── the flow's roles and models ─────────────────────────────────────────────────────────────────────────────────


def flow_roles(definition: Mapping[str, Any]) -> frozenset[str]:
    """Every role a run of the flow launches: its agent steps', its boards' posters and claimers
    (``workflow_engineering.step_roles``), a quality gate's runner and final go, (7.608.00) a plan check's reviewer
    and planner, and its coordinator."""
    nodes = list(step_nodes(definition))
    gate = any(node.get('type') == 'quality_gate' for node in nodes)
    checks = [node for node in nodes if node.get('type') == 'plan_check']
    planners = {str(((node.get('data') or {}).get('params') or {}).get('planner') or 'coordinator') for node in checks}
    return frozenset({*ALWAYS, *step_roles(definition), *(GATE_ROLES if gate else ()),
                      *(({PLAN_REVIEWER} | planners) if checks else ())})


def flow_requires(definition: Mapping[str, Any], declared: object = None) -> dict[str, Any]:
    """What a run of the flow needs (plan §2 ``requires``: ``dial``, the modes it runs in; ``ci_attestation``,
    ``image``, ``issues_source``, ``knowledge_pack``): ``declared`` (its template's), else what its start step or
    its definition says (``workflow_engineering.declared_requires``), else what its roles need: a flow that pushes (a
    committer or a PR author: ``workflow_engineering.flow_pushes``, which a run's start reads too) needs a pushing way
    of working and the CI attestation; any flow, an image."""
    found = declared_requires(definition, declared)
    if found is not None:
        return found
    pushes = flow_pushes(definition)
    return {'dial': sorted(PUSHING_MODES) if pushes else list(MODES), 'ci_attestation': pushes, 'image': True}


def flow_models(definition: Mapping[str, Any], card_models: Mapping[str, str]) -> dict[str, tuple[str, ...]]:
    """Every model the flow's runs call, each with the roles that call it: each role's card model (its agent steps,
    its boards' posters and claimers, a quality gate's runner and final go, the run's coordinator; since 7.58.00 the
    caller's ``Settings.run_models``, its model choice's on the native harness), or a step's own ``model`` (an
    agent's, a gate's ``final_go_model``), and Learn's (``learn.model`` while Learn is on). A role with no card model
    is left out (none is launched)."""
    by_model: dict[str, set[str]] = {}

    def add(role: str, model: object = None) -> None:
        chosen = model if isinstance(model, str) and model else card_models.get(role, '')
        if chosen:
            by_model.setdefault(chosen, set()).add(role)

    for role in ALWAYS:
        add(role)
    for kind, params in typed_steps(definition):
        role = agent_role(kind, params)
        if role is not None:
            add(role, params.get('model'))
        elif kind == 'board':
            for role in (*_texts(params.get('posters')), *_texts(params.get('claimers'))):
                add(role)
        elif kind == 'quality_gate':
            add(GATE_ROLES[0])
            add(GATE_ROLES[1], params.get('final_go_model'))
    learn = start_params(definition).get('learn')
    if isinstance(learn, Mapping) and learn.get('enabled') is not False:
        add(LEARN, learn.get('model'))
    return {model: tuple(sorted(roles)) for model, roles in sorted(by_model.items())}


def requires(subject: Subject, name: str) -> bool:
    """Whether the subject's flow needs ``name`` (``knowledge_pack``, also spelled ``pack``; ``tenets``,
    ``issues_source``, ``ci_attestation``)."""
    names = ('knowledge_pack', 'pack') if name == 'knowledge_pack' else (name,)
    return any(subject.requires.get(each) is True for each in names)


def allowed_modes(subject: Subject) -> frozenset[str]:
    """The ways of working a run of the flow works in (``requires.dial``; the pushing ones when it names none)."""
    modes = subject.requires.get('dial')
    named = frozenset(mode for mode in modes if mode in MODES) if isinstance(modes, list) else frozenset()
    return named or PUSHING_MODES


# ── the checks ─────────────────────────────────────────────────────────────────────────────────────────────────


def _unknown(check_id: str, what: str, error: ReadFailed, fix: str = 'Ask again in a minute.',
             docs: str = READINESS_DOCS) -> Check:
    return Check(check_id, 'unknown', f'{what} could not be read ({str(error)[:200] or type(error).__name__}).', fix,
                 docs)


def _not_needed(check_id: str, why: str, docs: str = READINESS_DOCS) -> Check:
    return Check(check_id, 'pass', f'Not needed: {why}.', '', docs)


CONNECTORS_DOCS: Final = f'{DOCS}#repository-connectors'
APP_DOCS: Final = f'{DOCS}#a-github-app-in-two-clicks-74500'
PUBLIC_DOCS: Final = f'{DOCS}#any-public-repository-75700'
KNOWLEDGE_DOCS: Final = f'{DOCS}#the-knowledge-pack'
TENETS_DOCS: Final = f'{DOCS}#the-repositorys-tenets'
RUNTIME_DOCS: Final = f'{DOCS}#runtime-one-agentcore-session-per-agent'
MODELS_DOCS: Final = f'{DOCS}#models'
COST_DOCS: Final = f'{DOCS}#cost'
TRUST_DOCS: Final = f'{DOCS}#trust-and-safety'
ADD_CONNECTION: Final = 'Add the repository under Agents → Connections, then name it in the agent\'s Set up.'
TOKEN_DOCS: Final = f'{DOCS}#a-fine-grained-token-76000'
#: (7.60.00) A fine-grained token's warning window (connectors/fine_grained.py WARN_DAYS).
TOKEN_WARN_DAYS: Final = 14
REPLACE_FIX: Final = ('Its owner replaces the token under Agents → Connections → the repository → Replace token (a '
                        'fine-grained token, this repository only, 90 days or less).')
#: (8.00.00, G256) Rotating a GitLab connection's project access token: a new one saved over the old.
GITLAB_REPLACE_FIX: Final = ('An administrator makes a new project access token in the project\'s settings (role '
                             'Developer; scopes api, read_repository, write_repository; an expiry) and saves it under '
                             'Agents → Connections → the repository → Edit, then revokes the old one on GitLab.')


@dataclass
class _Context:
    subject: Subject
    ports: ReadinessPorts
    settings: Settings
    row: Mapping[str, Any] | None = None
    row_error: ReadFailed | None = None


def _connection(ctx: _Context) -> Check:
    if not ctx.subject.connection:
        return Check('connection', 'fail', 'No repository connection is named.', ADD_CONNECTION, CONNECTORS_DOCS)
    if ctx.row_error is not None:
        return _unknown('connection', 'The connection', ctx.row_error, docs=CONNECTORS_DOCS)
    if ctx.row is None:
        return Check('connection', 'fail', f'The connection {ctx.subject.connection} is not stored (or was removed).',
                     ADD_CONNECTION, CONNECTORS_DOCS)
    where = f'{ctx.row.get("host") or "github"}: {ctx.row.get("repository", "")}'
    if ctx.row.get('connection_kind') == 'public_read':
        # (7.57.00: a public repository read only takes no write; a flow that pushes needs a fork)
        if requires(ctx.subject, 'ci_attestation'):
            return Check('connection', 'fail', f'{where} is a public repository connected read only: this flow '
                         'pushes and opens a pull request, which the broker refuses on it.',
                         'Agents → Connections → the repository → its Contribute card\'s steps, then set the agent up '
                         'on the fork.', PUBLIC_DOCS)
        return Check('connection', 'pass', f'{where}, read only: what the run finds stays in VoC (no comment, label '
                     'or pull request on GitHub).', '', PUBLIC_DOCS)
    return _writing_connection(ctx, where)


def _writing_connection(ctx: _Context, where: str) -> Check:
    """A stored connection that writes: a fork's, a fine-grained token's, a GitLab project's, or an App's."""
    row = ctx.row or {}
    if row.get('connection_kind') == 'fork':
        return Check('connection', 'pass', f'{where}, a fork of {row.get("upstream", "")}: the run\'s outcome is '
                     'a pull request on the upstream.', '', PUBLIC_DOCS)
    if row.get('connection_kind') == FINE_GRAINED:
        return _token_connection(ctx, where)
    if str(row.get('host') or 'github') == 'gitlab':
        return _gitlab_connection(ctx, where)
    return Check('connection', 'pass', where, '', CONNECTORS_DOCS)


def _gitlab_connection(ctx: _Context, where: str) -> Check:
    """(8.00.00 review) A GitLab connection fails once its project access token expired: GitLab stops it, so the broker
    and the checkout cache can neither read nor write the project, and every flow's run would fail (``_gitlab_token``
    says the rest: the reminder, and a token with no expiry stored)."""
    left = _token_days(ctx)
    if left is not None and left <= 0:
        return Check('connection', 'fail', f'{where}: its GitLab project access token expired on '
                     f'{(ctx.row or {}).get("token_expires_at")}, so no run can read or write the project.',
                     GITLAB_REPLACE_FIX, CONNECTORS_DOCS)
    return Check('connection', 'pass', where, '', CONNECTORS_DOCS)


def _token_days(ctx: _Context) -> int | None:
    """A token connection's token's days left (0 or fewer: expired), a fine-grained one's or (8.00.00) a GitLab
    project access token's; None when the row says no usable one."""
    row = ctx.row or {}
    expires = row.get('token_expires_at')
    if row.get('credential_set') is not True or not isinstance(expires, str):
        return None
    try:
        return (date.fromisoformat(expires) - ctx.settings.day()).days
    except ValueError:
        return None


def _login(ctx: _Context) -> str:
    return str((ctx.row or {}).get('token_login') or 'its owner')


def _token_connection(ctx: _Context, where: str) -> Check:
    """A fine-grained connection (7.60.00): pushed with its owner's token after their go; a flow that pushes fails on an
    expired or unset token (the start refuses its run)."""
    left = _token_days(ctx)
    if requires(ctx.subject, 'ci_attestation') and (left is None or left <= 0):
        return Check('connection', 'fail', f'{where}: its fine-grained token has expired or is not set, so a run is '
                     'refused at its start.', REPLACE_FIX, TOKEN_DOCS)
    return Check('connection', 'pass', f"{where}, pushed with {_login(ctx)}'s fine-grained token: a branch and a pull "
                 'request after your go.', '', TOKEN_DOCS)


def _write_token(ctx: _Context) -> Check:
    """A fine-grained connection's token (7.60.00): its days left (a warning at ``TOKEN_WARN_DAYS`` or fewer), and that
    its first push confirms it can write (no write probe: it would be a write, and could start CI). Since 8.00.00
    (G256) a GitLab connection's project access token too (``_gitlab_token``): the rotation reminder."""
    if ctx.row is not None and str(ctx.row.get('host') or 'github') == 'gitlab':
        return _gitlab_token(ctx)
    if ctx.row is None or ctx.row.get('connection_kind') != FINE_GRAINED:
        return _not_needed('write_token', 'the connection pushes with no token of a person\'s', TOKEN_DOCS)
    left = _token_days(ctx)
    if left is None:
        return Check('write_token', 'fail', 'The connection\'s fine-grained token is not set.', REPLACE_FIX,
                     TOKEN_DOCS)
    if left <= 0:
        return Check('write_token', 'fail', f'The fine-grained token expired on {ctx.row.get("token_expires_at")}.',
                     REPLACE_FIX, TOKEN_DOCS)
    when = f'{_login(ctx)}\'s token expires in {left} day{"s" if left != 1 else ""}'
    confirm = 'Its first push confirms it can write (it is never probed with a write).'
    if left <= TOKEN_WARN_DAYS:
        return Check('write_token', 'warn', f'{when}. {confirm}', REPLACE_FIX, TOKEN_DOCS)
    return Check('write_token', 'pass', f'{when}. {confirm}', '', TOKEN_DOCS)


def _gitlab_token(ctx: _Context) -> Check:
    """(8.00.00, G256) A GitLab connection's project access token, the rotation reminder: its days left from the expiry
    GitLab reported at its save (``gitlab_api.check_token``, the token's own ``expires_at``, stored on the row: this
    role never reads the token, so nothing asks GitLab again here), a warning at ``TOKEN_WARN_DAYS`` or fewer, a
    failure once expired (GitLab stops it on that day: the broker can then neither read nor write the project) or when
    no expiry is stored. No email: Agents → Connections and Administration's Needs attention say it too."""
    left = _token_days(ctx)
    expires = (ctx.row or {}).get('token_expires_at')
    if left is None:
        return Check('write_token', 'fail', 'The connection\'s GitLab project access token is not set, or has no '
                     'expiry stored.', GITLAB_REPLACE_FIX, CONNECTORS_DOCS)
    if left <= 0:
        return Check('write_token', 'fail', f'The GitLab project access token expired on {expires}: the agents can '
                     'neither read nor write the project.', GITLAB_REPLACE_FIX, CONNECTORS_DOCS)
    when = f'The GitLab project access token expires in {left} day{"s" if left != 1 else ""} (on {expires}).'
    if left <= TOKEN_WARN_DAYS:
        return Check('write_token', 'warn', f'{when} Rotate it before then.', GITLAB_REPLACE_FIX, CONNECTORS_DOCS)
    return Check('write_token', 'pass', when, '', CONNECTORS_DOCS)


def _repository(ctx: _Context) -> str:
    return str((ctx.row or {}).get('repository') or '')


def _app_installation(ctx: _Context) -> Check:
    if ctx.row is None:
        return Check('app_installation', 'unknown', 'No stored connection to read its installation of.',
                     ADD_CONNECTION, APP_DOCS)
    if str(ctx.row.get('host') or 'github') != 'github':
        return _not_needed('app_installation', 'a GitLab connection signs in with its project access token', APP_DOCS)
    if ctx.row.get('connection_kind') in ('public_read', FINE_GRAINED):
        return _read_only_installation(ctx)
    try:
        covered = ctx.ports.installation_repositories(ctx.row)
    except ReadFailed as error:
        return _unknown('app_installation', 'The GitHub App installation', error,
                        'Check the App under Agents → Connections → GitHub Apps, then ask again.', APP_DOCS)
    if covered is None:
        return Check('app_installation', 'unknown', 'This connection signs in with its own GitHub App key, which only '
                     'the broker reads: its installation is not read from here.',
                     'Make sure the App is installed on the repository (GitHub → Settings → GitHub Apps), or connect '
                     'it through one of this deployment\'s GitHub Apps.', APP_DOCS)
    repositories, truncated = covered
    repository = _repository(ctx)
    if repository.lower() in {name.lower() for name in repositories}:
        return Check('app_installation', 'pass', f'The installation covers {repository}.', '', APP_DOCS)
    if truncated:
        return Check('app_installation', 'unknown', f'The installation lists more repositories than are read here; '
                     f'{repository} is not among those read.', 'Check the installation on GitHub.', APP_DOCS)
    return Check('app_installation', 'fail', f'The GitHub App installation does not cover {repository}.',
                 'On GitHub, add the repository to the App\'s installation (Configure → Repository access).', APP_DOCS)


def _read_only_installation(ctx: _Context) -> Check:
    """A public repository read only, or a fine-grained connection's reads (7.60.00): with the read-only token of the
    deployment's App installation its row names, which a token connection's check finds still there (no installation
    on the repository itself is needed)."""
    row = ctx.row or {}
    if row.get('connection_kind') == 'public_read':
        # (7.58.00) Read with an installation token of the deployment's App that holds metadata: read alone and names no
        # repository (github.py ``_token``): no installation on the public repository is needed, nor asked for.
        return _not_needed('app_installation', 'a public repository connected read only is read with this '
                           "deployment's GitHub App, which needs no installation on it", PUBLIC_DOCS)
    try:
        covered = ctx.ports.installation_repositories({**row, 'credential_kind': 'app_reference'})
    except ReadFailed as error:
        return _unknown('app_installation', 'The GitHub App installation', error, docs=TOKEN_DOCS)
    if covered is not None and not covered[0] and not covered[1]:
        return Check('app_installation', 'fail', 'This deployment\'s GitHub App installation that reads the repository '
                     'is gone or suspended.', 'Connect GitHub again (Agents → Connections), then replace the token.',
                     TOKEN_DOCS)
    return Check('app_installation', 'pass', "Not needed: read with this deployment's GitHub App's read-only token.",
                 '', TOKEN_DOCS)


def _is_fork(ctx: _Context) -> bool:
    return (ctx.row or {}).get('connection_kind') == 'fork'


def _fork(ctx: _Context) -> Check:
    """A fork connection's fork (7.57.00): its repository is still a fork of its upstream on GitHub."""
    if not _is_fork(ctx) or ctx.row is None:
        return _not_needed('fork', 'the connection is not a fork', PUBLIC_DOCS)
    upstream = str(ctx.row.get('upstream') or '')
    fix = f'Fork {upstream} again on GitHub, install the App on the fork, and connect it (the Contribute card).'
    try:
        parent = ctx.ports.fork_parent(ctx.row)
    except ReadFailed as error:
        return _unknown('fork', 'The fork', error, docs=PUBLIC_DOCS)
    if parent is None:
        return Check('fork', 'fail', f'GitHub has no repository {_repository(ctx)} any more.', fix, PUBLIC_DOCS)
    if parent.lower() != upstream.lower():
        return Check('fork', 'fail', f'{_repository(ctx)} is not a fork of {upstream} on GitHub now.', fix,
                     PUBLIC_DOCS)
    return Check('fork', 'pass', f'{_repository(ctx)} is a fork of {upstream}.', '', PUBLIC_DOCS)


def _upstream_pr(ctx: _Context) -> Check:
    """The runs' upstream pull request on a fork (7.57.00): one click away once the gate passes, the person creating it
    on GitHub (the app never opens it itself, 7.58.00), with the licence acknowledged. GitHub's own state (archived,
    opted out, a changed licence) is read by the broker at each upstream pull request."""
    if not _is_fork(ctx) or ctx.row is None:
        return _not_needed('upstream_pr', 'the connection is not a fork', PUBLIC_DOCS)
    if not requires(ctx.subject, 'ci_attestation'):
        return _not_needed('upstream_pr', 'the flow pushes nothing, so it opens no pull request', PUBLIC_DOCS)
    licence = str(ctx.row.get('licence') or '')
    return Check('upstream_pr', 'pass', f'A run ends with its pull request on {ctx.row.get("upstream", "")} one click '
                 f'away once the gate passes (licence {licence} acknowledged): you create it on GitHub.', '',
                 PUBLIC_DOCS)


def _ci_attestation(ctx: _Context) -> Check:
    if not requires(ctx.subject, 'ci_attestation'):
        return _not_needed('ci_attestation', 'the flow pushes nothing', CONNECTORS_DOCS)
    if ctx.row is None:
        return Check('ci_attestation', 'fail', 'No stored connection to attest.', ADD_CONNECTION, CONNECTORS_DOCS)
    try:
        attested = ctx.ports.attested(ctx.subject.connection, _repository(ctx))
    except ReadFailed as error:
        return _unknown('ci_attestation', 'The CI attestation', error, docs=CONNECTORS_DOCS)
    if attested:
        return Check('ci_attestation', 'pass', f'An administrator attested the CI of {_repository(ctx)}.', '',
                     CONNECTORS_DOCS)
    return Check('ci_attestation', 'fail', 'No CI attestation holds for the repository: the broker refuses every push '
                 'and pull request.', 'Agents → Connections → the connection → CI attestation: confirm every point '
                 'of the setup guide.', CONNECTORS_DOCS)


def _ci_protection(ctx: _Context) -> Check:
    fix = ('Protect the default branch with the checks the repository requires, and leave voc-agent/* without any '
           'branch rule or ruleset (on GitHub, exclude refs/heads/voc-agent/*: a run\'s branch, voc-agent/<run id>-fix, '
           'is one level under it, the only level that pattern matches).')
    if ctx.row is None:
        return Check('ci_protection', 'unknown', 'No stored connection to read the branch rules of.', fix,
                     CONNECTORS_DOCS)
    try:
        passes = ctx.ports.ci_protection(ctx.row)
    except ReadFailed as error:
        return _unknown('ci_protection', 'The branch rules', error, fix, CONNECTORS_DOCS)
    if passes is None:
        return Check('ci_protection', 'unknown', 'The host\'s branch rules are read by the broker, with the '
                     'connection\'s own read-only token, at each push and pull request; this API holds no host token.',
                     fix, CONNECTORS_DOCS)
    if passes:
        return Check('ci_protection', 'pass', 'The default branch is protected and voc-agent/* is not.', '',
                     CONNECTORS_DOCS)
    return Check('ci_protection', 'fail', 'The host\'s branch rules do not pass.', fix, CONNECTORS_DOCS)


def _image(ctx: _Context) -> Check:
    language = ctx.subject.language
    images = sorted(ctx.settings.image_languages)
    fix = ('Build and push the language\'s image, then deploy with -c engineeringImages naming its digest '
           '(docs/deployment.md).')
    if ctx.subject.requires.get('image') is False:
        return _not_needed('image', 'the flow runs no agent', RUNTIME_DOCS)
    if not language:
        return Check('image', 'fail', 'No language is named.', 'Pick the repository\'s language in the agent\'s Set up.',
                     RUNTIME_DOCS)
    if language in ctx.settings.image_languages:
        return Check('image', 'pass', f'This deployment runs {language} agents.', '', RUNTIME_DOCS)
    return Check('image', 'fail', f'No {language} image in this deployment (it has: {", ".join(images) or "none"}).',
                 fix, RUNTIME_DOCS)


def _pack(ctx: _Context) -> Check:
    if not requires(ctx.subject, 'knowledge_pack'):
        return _not_needed('pack', 'the flow does not require an approved knowledge pack', KNOWLEDGE_DOCS)
    if ctx.row is None:
        return Check('pack', 'fail', 'No stored connection to read the knowledge pack of.', ADD_CONNECTION,
                     KNOWLEDGE_DOCS)
    try:
        version = ctx.ports.knowledge_approved(ctx.subject.connection)
        rendering = ctx.ports.knowledge_rendering(ctx.subject.connection) if version else 0
    except ReadFailed as error:
        return _unknown('pack', 'The knowledge pack', error, docs=KNOWLEDGE_DOCS)
    if version:
        docs = f' Its docs are rendering {rendering}.' if rendering else ''
        return Check('pack', 'pass', f'Knowledge pack version {version} is approved.{docs}', '', KNOWLEDGE_DOCS)
    return Check('pack', 'fail', 'No knowledge pack version is approved for the repository.',
                 'Run the Understand flow, then approve its pack under Agent orchestration → Knowledge.',
                 KNOWLEDGE_DOCS)


def _tenets(ctx: _Context) -> Check:
    """The accepted tenets (7.52.00, the tenets store): a warning, never a failure, when none is accepted, since a
    triage then cites none (an empty list) and runs as before."""
    if not requires(ctx.subject, 'tenets'):
        return _not_needed('tenets', 'the flow does not cite accepted tenets', TENETS_DOCS)
    fix = 'Run the Tenets flow, then accept its draft under Agent orchestration → Tenets.'
    if ctx.row is None:
        return Check('tenets', 'warn', 'No stored connection to read the accepted tenets of.', ADD_CONNECTION,
                     TENETS_DOCS)
    try:
        version = ctx.ports.tenets_accepted(ctx.subject.connection)
    except ReadFailed as error:
        return _unknown('tenets', 'The accepted tenets', error, docs=TENETS_DOCS)
    if version:
        return Check('tenets', 'pass', f'Tenets version {version} is accepted: a triage cites its ids.', '',
                     TENETS_DOCS)
    return Check('tenets', 'warn', 'No tenets version is accepted for the repository: a triage cites none (an empty '
                 'list).', fix, TENETS_DOCS)


def _starts_from_issues(ctx: _Context) -> bool:
    return ctx.subject.trigger is not None or requires(ctx.subject, 'issues_source')


def _issues_source(ctx: _Context) -> Check:
    if not _starts_from_issues(ctx):
        return _not_needed('issues_source', 'nothing here starts a run from a GitHub issue')
    fix = (f'Agents → Connections: turn on "Read this repository\'s issues" on its connection (7.50.02: connecting it '
           f'through the deployment\'s GitHub App does it), or add it under Administration → Sources → Source settings → GitHub '
           f'Issues (Deployment) ({ISSUES_CARD_PATH}).')
    if ctx.row is None:
        return Check('issues_source', 'unknown', 'No stored connection to look the repository up for.', fix)
    try:
        lists = ctx.ports.issues_source_lists(_repository(ctx))
        reads = lists is not True and ctx.ports.issues_source_reads(_repository(ctx))
    except ReadFailed as error:
        return _unknown('issues_source', 'The Issues source', error, fix)
    if lists:
        return Check('issues_source', 'pass', f'Issues: read automatically from {_repository(ctx)} by the '
                     'deployment\'s GitHub Issues source.')
    if reads:
        return Check('issues_source', 'pass', f'The deployment\'s GitHub Issues source reads {_repository(ctx)}.')
    return Check('issues_source', 'fail', f'The deployment\'s GitHub Issues source does not read {_repository(ctx)} '
                 'yet.', fix)


def _issue_label(ctx: _Context) -> Check:
    trigger = ctx.subject.trigger
    if trigger is None:
        return _not_needed('issue_label', 'the agent has no github_issue trigger')
    label = str(trigger.get('label') or '')
    private = (ctx.row or {}).get('repository_private') is True
    if not label:
        if private:
            return Check('issue_label', 'warn', 'No label: any issue of the private repository may start a run.',
                         'Set the trigger\'s label (voc-agent) to choose which issues start one.')
        return Check('issue_label', 'fail', 'A public repository\'s issue starts a run only with the trigger\'s label, '
                     'and the trigger names none.', 'Set the trigger\'s label (voc-agent).')
    fix = f'Create the {label} label on the repository, and let only its maintainers put it on an issue.'
    if label == CREATED_LABEL and ctx.row is not None:
        try:
            state = ctx.ports.label_state(ctx.subject.connection)
        except ReadFailed as error:
            return _unknown('issue_label', 'The label', error, fix)
        if state in ('created', 'present'):
            done = 'created' if state == 'created' else 'on the repository'
            return Check('issue_label', 'pass', f'Label {label}: {done} (issues labelled {label} start a run).')
        if state == 'failed':
            return Check('issue_label', 'unknown', f'The {label} label could not be created on the repository: Agents → '
                         'Connections → Check installation tries again.', fix)
    return Check('issue_label', 'unknown', f'Issues labelled {label} start a run; whether the label exists on the '
                 'repository is not read from here.', fix)


def mode_names(modes: Collection[str]) -> str:
    """The ways of working by their names, in ``MODES``' order: "AI-assisted or AI-driven"."""
    names = [MODE_NAMES[mode] for mode in MODES if mode in modes]
    return ' or '.join(names) if len(names) < 3 else f'{", ".join(names[:-1])} or {names[-1]}'


def _dial(ctx: _Context) -> Check:
    allowed = allowed_modes(ctx.subject)
    who = ctx.subject.person_name or 'the administrator who enables the agent'
    fix = (f'An administrator sets the way of working of {who} to {mode_names(allowed)} in Administration → Privacy & access → Users '
           f'({USERS_PATH})' + ('; with AI-assisted, each push waits for a person\'s go on the run.'
                                if MODE_AI_ASSISTED in allowed else '.'))
    if not ctx.subject.person:
        return Check('dial', 'fail', 'No person to run as: the agent runs as the administrator who enables it.', fix,
                     TRUST_DOCS)
    try:
        mode = ctx.ports.mode(ctx.subject.person)
    except ReadFailed as error:
        return _unknown('dial', 'The way of working', error, docs=TRUST_DOCS)
    if mode not in MODES:
        # (nothing saved: documents default to AI-driven, a run pushes nothing: connectors/dial.py, 7.50.02)
        if MODE_HUMAN_DRIVEN in allowed:
            return Check('dial', 'pass', f'The runs follow {who}, whose way of working is not set yet (a run pushes '
                         'nothing), which this flow runs in.', '', TRUST_DOCS)
        return Check('dial', 'fail', f'Not set yet: choose {mode_names(allowed)} for {who}. With nothing saved, a run '
                     'pushes nothing (documents default to AI-driven).', fix, TRUST_DOCS)
    found = f'The runs follow {who}, whose way of working is {MODE_NAMES.get(mode, mode)}'
    if mode in allowed:
        token = ''
        if (ctx.row or {}).get('connection_kind') == FINE_GRAINED and mode in PUSHING_MODES:
            # (7.60.00: a person's token acts as that person, so every push waits for their own go, AI-driven too)
            token = (f" On this connection every push waits for {_login(ctx)}'s go (the token owner's), in any way of "
                     'working.')
        return Check('dial', 'pass', f'{found}, which this flow runs in.{token}', '', TRUST_DOCS)
    pushes_nothing = ', so a run would push nothing' if mode not in PUSHING_MODES else ''
    return Check('dial', 'fail', f'{found}{pushes_nothing}. This flow needs {mode_names(allowed)}.', fix, TRUST_DOCS)


def _budget(ctx: _Context) -> Check:
    budget = ctx.subject.budget_usd
    if budget is None or budget <= 0:
        return Check('budget', 'fail', 'The flow has no monthly budget.', 'Set the flow\'s monthly budget in its '
                     'Workflow tab.', COST_DOCS)
    return Check('budget', 'pass', f'The flow\'s monthly budget is {budget} USD.', '', COST_DOCS)


def _hard_cap(ctx: _Context) -> Check:
    try:
        on = ctx.ports.hard_cap_on()
    except ReadFailed as error:
        return _unknown('hard_cap', 'The hard cap', error, docs=COST_DOCS)
    budget = ctx.subject.budget_usd
    if not on:
        return Check('hard_cap', 'warn', 'The hard cap is off: a flow\'s budget raises alerts, and no run is refused '
                     'for it.', 'Turn the hard cap on under Agents → Spend to bound every run by its flow\'s budget.',
                     COST_DOCS)
    if not ctx.subject.workflow_id or budget is None:
        return Check('hard_cap', 'pass', 'The hard cap is on: a run starts only within its flow\'s budget.', '',
                     COST_DOCS)
    try:
        spent = ctx.ports.month_spend_usd(ctx.subject.workflow_id)
        held = ctx.ports.month_held_usd(ctx.subject.workflow_id)
    except ReadFailed as error:
        return _unknown('hard_cap', 'This month\'s spend', error, docs=COST_DOCS)
    # (8.00.00 review: a start gets the budget less what was spent and what the flow's live runs hold)
    committed = f'spent {spent}' + (f' and its live runs hold {held}' if held > 0 else '')
    if spent + held >= budget:
        return Check('hard_cap', 'fail', f'The hard cap is on and the flow {committed} of its {budget} USD this '
                     'month: a run is refused until a live run ends or the next month.', 'Raise the flow\'s monthly '
                     'budget, or wait for its live runs to end or the next month (UTC).', COST_DOCS)
    return Check('hard_cap', 'pass', f'The hard cap is on; the flow {committed} of its {budget} USD this month.', '',
                 COST_DOCS)


def _chosen_native(ctx: _Context) -> list[tuple[str, str, bool]]:
    """(7.58.00) Each of the flow's roles on the native harness with a model choice: (role, its Bedrock model, whether
    the deployment grants and prices it); a model this deployment's settings do not say counts as enabled."""
    settings = ctx.settings
    roles = sorted((flow_roles(ctx.subject.definition) & set(settings.model_choices)) - settings.kiro_roles)
    models = settings.run_models()
    return [(role, models[role], not settings.native_models or models[role] in settings.native_models)
            for role in roles if models.get(role)]


#: (7.614.00) What a person does when a flow's role runs Fable and the account's data retention is not aws_review.
_RETENTION_SET: Final = ('Deploy with -c engineeringFableRetention=true (the default), which sets this account\'s '
                         'Bedrock data retention in the region to aws_review from inherit or default, or set it to '
                         'aws_review yourself (none, provider_data_share and any other mode it leaves as found)')
RETENTION_FIX: Final = (f'{_RETENTION_SET}; or choose another model for the role (Agent orchestration → Registry). '
                        f'{RETENTION_REREAD}')
#: (7.614.00) The advice check's (``fable_retention``, whatever the flow picks: no role to choose another model for).
RETENTION_ADVICE_FIX: Final = f'{_RETENTION_SET}. {RETENTION_REREAD}'
#: What a person does about a chosen model this deployment does not enable.
REFUSED_FIX: Final = 'Choose another model for the role (Agent orchestration → Registry), or have an admin price it.'
#: (7.614.00) Under the eu scope with Fable alone refused (not offered: no price to set).
CHOOSE_FIX: Final = 'Choose another model for the role (Agent orchestration → Registry).'
#: (7.614.00) The advice check's fix after a refused put: the deploy notice's words (the retention resource's
#: ``PUT_REFUSED_NOTICE``), then how to read the mode again.
PUT_REFUSED_FIX: Final = ('Not set: the put was refused ({code}): {cause}; left as found: {mode}. Fable stays refused: '
                          'set it yourself, then re-read; or deploy with -c engineeringFableRetention=false to stop the '
                          'attempt.')
#: (7.614.00) Why a put was refused, by its code (the retention resource's ``PUT_REFUSED_CAUSES``, word for word).
PUT_REFUSED_CAUSES: Final = {'AccessDeniedException': "the role's policy, an SCP or a permissions boundary denies it",
                             'ValidationException': 'the region or account refused aws_review'}
#: (7.614.00) Both in one check: the retention's fix and the refused models', one "choose another model" between them.
BOTH_FIX: Final = f'{_RETENTION_SET}. {REFUSED_FIX} {RETENTION_REREAD}'
#: (7.614.00) The modes readiness does not warn of (an owner's choice of no retention, or of sharing with the provider).
OWNERS_MODES: Final = frozenset({'none', 'provider_data_share'})
#: (7.616.00) What a person checks when the Agents API could not read the record (``model_choice.unreadable``): no
#: mode to set, but the parameter (gone with every role on Kiro or under the eu scope, until VocApiStack deploys and
#: stops reading it), the API's grant, or a throttle, a timeout or a malformed answer (read again within a minute).
UNREADABLE_FIX: Final = ('Check that the parameter {parameter} exists (VocProcessingStack writes it; with every role '
                         'moved to Kiro, or under -c inferenceScope=eu, it is gone: deploy VocApiStack, which then stops '
                         "reading it), that the Agents API's role has AgentsApiEngineeringPolicy (VocCoreStack), or, "
                         'after a throttle, a timeout or a malformed answer, wait a minute: it reads again within a '
                         'minute.')
#: (7.616.00) The record's name where the Agents API is not told it.
RECORD_TEMPLATE: Final = '/[<prefix>-]voc/engineering-fable/retention-mode'


def _unreadable_fix(settings: Settings) -> str:
    """(7.616.00) ``UNREADABLE_FIX``, naming this deployment's own parameter when known, else its template."""
    return UNREADABLE_FIX.format(parameter=settings.fable_retention_parameter or RECORD_TEMPLATE)


def _unreadable_said(code: str) -> str:
    """(7.616.00) What an unreadable record means, with the failed read's ``code``: the Agents API refuses Fable
    choices until it can read it; flows already enabled run on the runtime's own record (its last deploy's)."""
    return (f'the Agents API could not read the data retention record ({code}), so it refuses Fable choices on the '
            "native harness (a role's model, a run's model, Enable of a flow whose role picks Fable) until it can; "
            'flows already enabled run on the record the runtime got at its last deploy. It reads the record again '
            'within a minute.')


def _retention(ctx: _Context, models: Mapping[str, tuple[str, ...]]) -> str | None:
    """(7.614.00) Where the deployment offers Fable (not under the eu scope), the flow's roles on it
    (``model_choice.needs_retention``) while the recorded mode is not ``aws_review`` (``unknown`` when none is
    recorded): the line naming the mode; None when no such role, or the mode is set."""
    record = ctx.settings.fable_retention
    roles = sorted({role for model in models if _held(ctx.settings, model) for role in models[model]})
    if not roles or retention_set(record) or ctx.settings.inference_scope == 'eu':
        return None
    if code := unreadable_code(record):
        return f'Fable 5.2 (for {", ".join(roles)}): {_unreadable_said(code)}'
    mode = recorded_mode(record) or 'unknown'
    return f'Fable 5.2: data retention is {mode}, needs {RETENTION_MODE} (for {", ".join(roles)}).{_why(record)}'


def _held(settings: Settings, model: str) -> bool:
    """(7.614.00) Whether ``model`` waits on the retention here: a Fable id this deployment grants and prices
    (``Settings.retention_held``; every Fable id where that is not known)."""
    return needs_retention(model) and (settings.retention_held is None or model in settings.retention_held)


#: (7.614.00) Where a person reads why the record is ``unknown``.
WHY_UNKNOWN: Final = "Why: VocProcessingStack's FableRetentionNotice output from the last deploy."


def _why(record: str) -> str:
    """(7.614.00) The pointer to why, after a detail whose record is ``unknown`` (else nothing)."""
    return f' {WHY_UNKNOWN}' if record == 'unknown' else ''


def _put_refused_fix(record: str) -> str:
    """(7.614.00) After a refused put, the deploy notice's words (``PUT_REFUSED_FIX``, its code's cause)."""
    code = put_refused(record)
    return PUT_REFUSED_FIX.format(code=code, cause=PUT_REFUSED_CAUSES.get(code, 'refused'), mode=recorded_mode(record))


def _refused(ctx: _Context, models: Mapping[str, tuple[str, ...]]) -> Check | None:
    """The flow's roles on a model this deployment does not run, in one failing check: (7.614.00) the retention's line
    first (``_retention``), then each other refused choice in its own words; None when nothing is refused."""
    held = _retention(ctx, models)
    granted = ctx.settings.inference_scope != 'eu'
    record = ctx.settings.fable_retention
    mode = recorded_mode(record)
    chosen = [(role, model) for role, model, ok in _chosen_native(ctx)
              if not ok and not (held is not None and _held(ctx.settings, model))]
    refused = [f'The {role}: {not_enabled(model, granted=granted, mode=mode, held=_held(ctx.settings, model))}'
               for role, model in chosen]
    if held is None and not refused:
        return None
    detail = ' '.join([*([held] if held is not None else []), *refused])
    # (under eu, Fable alone refused: not offered, so no price an admin could set)
    not_offered = not granted and all(needs_retention(model) for _, model in chosen)
    if held is not None and unreadable_code(record):
        # (7.616.00: an unreadable record: what to check, then another model; no mode to set, no redeploy)
        fix = f'{_unreadable_fix(ctx.settings)} {REFUSED_FIX if refused else CHOOSE_FIX}'
    elif held is not None and put_refused(record):
        # (after a refused put: the deploy notice's words, then always another model (the switch off never makes
        # Fable run), with the other models' price when there are some)
        fix = ' '.join([_put_refused_fix(record), REFUSED_FIX if refused else CHOOSE_FIX, RETENTION_REREAD])
    else:
        fix = (BOTH_FIX if held is not None and refused else RETENTION_FIX if held is not None
               else CHOOSE_FIX if not_offered else REFUSED_FIX)
    return Check('bedrock_models', 'fail', detail, fix, MODELS_DOCS)


#: (7.614.00) What the check says where the deployment has no retention resource (no native role runs Fable).
NO_FABLE_ROLE: Final = ('No role here runs Fable 5.2 on the native harness, so this deployment reads no data '
                        'retention mode.')
#: (8.00.00, the owner's 2026-12-26 "allow it") What the check adds where a role of the flow runs Fable on Kiro (a
#: person's choice, or the judgement seats' listed Fable): the mode and ``-c engineeringFableRetention`` hold native
#: Bedrock Fable only, never Fable on Kiro (``model_choices.check``, ``harness_switch.with_model``).
KIRO_FABLE_NOT_HELD: Final = ("Fable on Kiro (for {roles}) does not depend on this mode or on -c "
                              "engineeringFableRetention: it runs the Fable model the Kiro key's listing names, under "
                              "Kiro's terms (the kiro check names it).")


def _kiro_fable_said(ctx: _Context) -> str:
    """(8.00.00) ``KIRO_FABLE_NOT_HELD`` after a detail, for the flow's roles on Kiro whose own choice, else the
    judgement seats' listed Fable (``Settings.judgement_kiro``), names Fable (``native_only``); '' for none."""
    settings = ctx.settings
    roles = [role for role in sorted(flow_roles(ctx.subject.definition) & settings.kiro_roles)
             if native_only(settings.model_choices.get(role, '') or settings.judgement_kiro.get(role, ''))]
    return f' {KIRO_FABLE_NOT_HELD.format(roles=", ".join(roles))}' if roles else ''


def _fable_retention(ctx: _Context) -> Check:
    """(7.614.00) The account's data retention mode as the deployment recorded it, whatever the flow picks: advice,
    never required (Enable is never held by it; ``bedrock_models`` fails a flow that picks Fable). A warning while it is
    ``inherit``, ``default``, ``unknown`` or a mode the resource does not know (left as found); it passes, saying
    Fable on the native harness is refused and how to change that, at an owner's mode (``OWNERS_MODES``) or with the
    deployment switched off; under the eu scope, or with no mode recorded (no native role runs Fable), it passes saying
    so. (7.616.00) A record the Agents API could not read (``model_choice.unreadable``) warns with the cause and what
    to check (``_unreadable_fix``), switched on or off. (8.00.00) Each detail ends saying that Fable on Kiro, where the
    flow has it, does not depend on the mode (``_kiro_fable_said``)."""
    found = _fable_retention_found(ctx)
    return replace(found, detail=f'{found.detail}{_kiro_fable_said(ctx)}')


def _fable_retention_found(ctx: _Context) -> Check:
    """``_fable_retention``'s check of the recorded mode alone (native Bedrock Fable's)."""
    record = ctx.settings.fable_retention
    mode = recorded_mode(record)
    if ctx.settings.inference_scope == 'eu':
        return Check('fable_retention', 'pass', FABLE_NOT_OFFERED, '', MODELS_DOCS)
    if code := unreadable_code(record):
        # (7.616.00: the Agents API could not read the record: never "no role runs Fable", nor a mode to set)
        return Check('fable_retention', 'warn', f'Fable 5.2: {_unreadable_said(code)}', _unreadable_fix(ctx.settings),
                     MODELS_DOCS)
    if not record:
        return Check('fable_retention', 'pass', NO_FABLE_ROLE, '', MODELS_DOCS)
    # (a pass's how-to is in its detail: the page shows a fix only on a check that does not pass)
    if retention_set(record):
        return Check('fable_retention', 'pass', f'Fable 5.2: data retention recorded as {mode} at the last deploy. '
                     f'{RETENTION_REREAD}', '', MODELS_DOCS)
    if record in OWNERS_MODES or ctx.settings.fable_retention_off:
        return Check('fable_retention', 'pass', f'Fable 5.2 on the native harness (Amazon Bedrock) is refused here '
                     f'while the data retention is {mode}; nothing to do unless a native role should run Fable.'
                     f'{_why(record)} {RETENTION_ADVICE_FIX}', '', MODELS_DOCS)
    fix = f'{_put_refused_fix(record)} {RETENTION_REREAD}' if put_refused(record) else RETENTION_ADVICE_FIX
    return Check('fable_retention', 'warn', f'Fable 5.2: data retention is {mode}, needs {RETENTION_MODE}.'
                 f'{_why(record)}', fix, MODELS_DOCS)


#: (7.617.00) Where the deployment has no Fable price resource (no native role runs Fable).
NO_FABLE_PRICE: Final = ('No role here runs Fable 5.2 on the native harness, so this deployment reads no Price List '
                         'price for it.')
#: (7.616.00) How a person runs the retention resource again (and, 7.617.00, the price read): one instruction, shared
#: by the agreement fixes and the price's re-read.
RERUN: Final = ('run your usual full deploy (npm run deploy:infra with the same -c flags) '
                'with a new -c modelAgreementRetry=<value> (letters, digits, . _ -; e.g. 20261218)')
#: (7.617.00) After a failure a new read can change: first that nothing has to be done, then how to read it sooner and
#: everything else that value does (the retention resource, switched on, sets the mode and accepts Fable's agreement
#: offer; its switch is one of its properties, so it holds only while every later deploy keeps it).
PRICE_REREAD: Final = ('Nothing has to be done: the runtime keeps that price (a rise in the Price List since, which a '
                       'failed read cannot see, is not counted), and the next release reads the price again. To '
                       f'read it sooner, {RERUN}. That value also retries '
                       'the Bedrock model agreements and runs the Fable retention resource again: with -c '
                       "engineeringFableRetention on (the default) it sets the whole account's data retention in this "
                       'region to aws_review where the mode reads inherit or default, which lets AWS review prompts '
                       "and responses for abuse and keep Claude Fable 5.2's request data within AWS for up to 30 "
                       'days, and under which Bedrock there invokes only models that support aws_review '
                       '(docs/deployment.md, engineeringFableRetention), and then, where the mode reads aws_review, '
                       "accepts Fable 5.2's agreement offer if it is not yet AVAILABLE. To have the retention "
                       'resource only read the mode and the agreement, add -c engineeringFableRetention=false to that '
                       'deploy and every later one; Fable 5.2 then runs only where the mode already reads aws_review '
                       'and its agreement is AVAILABLE.')
#: (7.617.00) After a failure a new read cannot change (``lasting``).
PRICE_LASTING: Final = ('Nothing has to be done: a new read gives the same answer until the Price List or this '
                        'release changes, and each new release reads it again. Meanwhile the runtime keeps that price; '
                        "where this region lists a price (Amazon Bedrock's pricing page shows it: the global "
                        'cross-region standard price, not the in-region one), it may be above it, '
                        "so to count the region's list price, set it with -c engineeringModelPrices. That row then "
                        'wins over every later read: remove it once the read works.')
#: (7.617.00) Every lasting failure but no rows in the region and a partition the read does not know (``_asks_report``):
#: the Price List answered what this release cannot read, which only its makers can look into and only the operator
#: can see (voc-lead, ruling 3). The two exclusions are the handler's own words (fable_price.py ``parse_rows`` and
#: ``_read``).
PRICE_REPORT: Final = ("A lasting failure like this one means the Price List answered what this release cannot read, "
                       "so one thing is asked: report it in the repository's issues (if one is already open for it, "
                       "add to it) with VocProcessingStack's FablePriceRead output, which says why the read failed.")
#: (7.617.00) The lasting fix where a report is asked: the report first, the one thing to do, then PRICE_LASTING's
#: "nothing has to be done" as what is left beyond it (after "Nothing is refused for it.", the ask comes before
#: any "nothing has to be done").
PRICE_LASTING_REPORTED: Final = f'{PRICE_REPORT} Beyond that report, {PRICE_LASTING[0].lower()}{PRICE_LASTING[1:]}'
#: (7.617.00) How the handler's why opens for a region with no Fable rows (fable_price.py ``parse_rows``), and how it
#: ends for a partition the read does not know (``_read``): the two lasting failures that ask for no report. A test in
#: test_fable_price.py holds both to the handler's own words.
PRICE_NO_ROWS_WHY: Final = 'no Price List rows for '
PRICE_PARTITION_WHY: Final = ' partition, where the read is not known'


def _asks_report(read: PriceRead) -> bool:
    """(7.617.00) Whether a failed read (each caller's precondition) asks the operator to report it
    (``PRICE_REPORT``): a lasting failure but no rows in the region and a partition the read does not know (voc-lead,
    ruling 3), wherever that failure is said."""
    return read.lasting and not read.why.startswith(PRICE_NO_ROWS_WHY) and not read.why.endswith(PRICE_PARTITION_WHY)


def _report_said(read: PriceRead) -> str:
    """(7.617.00) ``PRICE_REPORT`` as a sentence to append, or nothing: for a failed read only (the callers'
    branches)."""
    return f' {PRICE_REPORT}' if _asks_report(read) else ''


#: (7.617.00) A denied call: a re-read clears one made while the role's policy propagates, not one denied for good.
PRICE_DENIED_WHY: Final = 'GetProducts: AccessDeniedException'
PRICE_DENIED: Final = ('If that read is denied too, something denies pricing:GetProducts in us-east-1 to the price '
                       "resource's role (VocProcessingStack): its policy, a service control policy or a permissions "
                       'boundary. Allow it there, then read it again the same way.')
#: (7.617.00) A record off its shape: edited by hand, written by an older release, or a defect of this one.
PRICE_RECORD_OFF: Final = ('Nothing is refused for it. The record readiness reads does not have the shape this '
                           "release reads. If the parameter was edited by hand, put VocProcessingStack's "
                           'FablePriceRead output back as its value; if VocProcessingStack and VocApiStack run '
                           'different releases, deploy both on the same release, the newer one. Otherwise it is a '
                           "defect of this release: report it in the repository's issues with the FablePriceRead "
                           'output.')
#: (7.617.00) Where the deploy says what it read, and how to set a price of one's own.
PRICE_NOTICE_SAID: Final = "VocProcessingStack's FablePriceNotice output from the last deploy says what it read."
OWN_PRICE: Final = ('If the account pays a price of its own (a private or discounted one), deploy with '
                    '-c engineeringModelPrices: the cost caps then count that row as given, even below the list price.')
#: (7.617.00) What a pass says when the operator's row is below the Price List's read (ruling 1: the row wins; ruling
#: 5 warns only of a failed read or a raised price, so this is said in a pass, never a warning a private price could
#: not clear).
ROW_BELOW_SAID: Final = ('That is right for a price the account pays (a private or discounted one); if it pays the '
                         'list price, raise the row to it or remove it.')
#: (7.617.00) A raise of a cache part alone: the cost caps count input and output tokens alone, so a warning would
#: change nothing, and the pass says so (voc-lead's ruling 2 puts it in the pass).
CACHE_ALONE_SAID: Final = ('The cost caps count input and output tokens alone, so they are unchanged, and nothing has '
                           'to be done.')
#: (7.617.00) A raised price's warning stays while a read finds it above the default; a row would freeze the price.
RAISED_STAYS: Final = ("This warning stays until a read no longer finds input or output above the release's "
                       'default (each new release reads it again); do not set a -c engineeringModelPrices row only to '
                       'clear it: the row wins over every later read.')
#: (7.617.00) What a pass says after a good read where the row is not below it: when the row can go (PRICE_LASTING
#: offers a row to count the list price while the read fails).
ROW_KEEP_SAID: Final = ('If the row was set only to count the list price while the read failed, the read works now: '
                        "remove it, and the runtime counts the higher of the read and the release's default.")
#: (7.617.00) What a person checks when the Agents API could not read the price record.
PRICE_UNREADABLE_FIX: Final = ('Check that the parameter {parameter} exists (VocProcessingStack writes it where a '
                               "native role runs Fable 5.2), that the Agents API's role has AgentsApiEngineeringPolicy "
                               '(VocCoreStack), or, after a throttle, a timeout or a malformed answer, wait a minute: '
                               'it reads again within a minute.')
#: (7.617.00) The price record's name where the Agents API is not told it.
PRICE_RECORD_TEMPLATE: Final = '/[<prefix>-]voc/engineering-fable/price-read'
#: How a price's parts read (the price resource's ``PART_SAID``, by caps.py's ``TokenPrice`` fields: a test holds the
#: two equal).
_PART_SAID: Final = (('input', 'input'), ('output', 'output'), ('cache_read', 'cache read'),
                     ('cache_write', 'cache write'))
#: The parts the cost caps count (caps.py ``token_usd``).
_COUNTED_PARTS: Final = ('input', 'output')


def _usd(price: Decimal) -> str:
    """A price as the record and the notice say it: plain, no trailing zeros."""
    return format(price.normalize(), 'f')


def _price_said(price: TokenPrice) -> str:
    """``input 8, output 40, cache read 0.2, cache write 10 USD per million tokens``."""
    parts = ', '.join(f'{said} {_usd(getattr(price, name))}' for name, said in _PART_SAID)
    return f'{parts} USD per million tokens'


def _fable_price(ctx: _Context) -> Check:
    """(7.617.00) What the runtime prices Fable 5.2 at, from the deploy's Price List read (the price record): advice,
    never required and never a refusal (voc-lead, 12-18: a deploy and a run are never blocked by a price read). A
    warning, where no ``-c engineeringModelPrices`` row sets Fable, when the read failed (the runtime then keeps the
    higher of the last good read and the release's default; the fix reads it again only where a new read can change
    it, and asks for a report on a lasting failure: ``_asks_report``) or raised input or output above the release's
    default (a cache part raised alone passes, saying so); a warning, row or not, when the Agents API could not read the
    record or it is off its shape, or when ``-c engineeringModelPrices`` is off its shape; it passes at the default,
    where ``-c engineeringModelPrices`` sets Fable's price (that wins; the pass says a failed read and how the row
    compares with the read: ``_fable_price_row``), under the eu scope (Fable not offered) and where no native role runs
    Fable (no record)."""
    settings, model = ctx.settings, BEDROCK_MODELS['fable']
    record = settings.fable_price
    if settings.inference_scope == 'eu':
        return Check('fable_price', 'pass', f'{FABLE_NOT_OFFERED} No price is read for it.', '', MODELS_DOCS)
    if code := unreadable_code(record):
        return Check('fable_price', 'warn', f'The Agents API could not read the Fable 5.2 price record ({code}). The '
                     'runtime prices Fable 5.2 from its own copy, taken at its last deploy (or at the '
                     '-c engineeringModelPrices row where one sets Fable); nothing is refused for it.',
                     PRICE_UNREADABLE_FIX.format(parameter=settings.fable_price_parameter or PRICE_RECORD_TEMPLATE),
                     MODELS_DOCS)
    try:
        read, off = price_read(record), None
    except ValueError as error:
        read, off = None, error
    if read is None and off is None:
        return Check('fable_price', 'pass', NO_FABLE_PRICE, '', MODELS_DOCS)
    try:
        given = model_prices(settings.model_prices)
    except RuntimeRefused as error:
        return Check('fable_price', 'warn', f'-c engineeringModelPrices is off its shape ({error}), so the runtime '
                     'cannot price runs by it.', 'Correct -c engineeringModelPrices and deploy again.', MODELS_DOCS)
    set_here = model in json.loads(settings.model_prices) if settings.model_prices.strip() else False
    if read is None:
        # (the runtime reads its own copy of the record, ENGINEERING_MODEL_PRICE_READ, taken at its last deploy)
        counted = (f'at that row ({_price_said(given.of(model))})' if set_here
                   else "from its own copy of the record, taken at its last deploy (at the release's default if that "
                        'copy is off its shape too)')
        return Check('fable_price', 'warn', f'The Fable 5.2 price record readiness reads is off its shape ({off}); the '
                     f'runtime prices Fable 5.2 {counted}.', PRICE_RECORD_OFF, MODELS_DOCS)
    return _fable_price_read(read, model_prices(settings.model_prices, record).of(model), set_here=set_here)


def _fable_price_row(read: PriceRead, priced: TokenPrice) -> Check:
    """(7.617.00) ``_fable_price`` where ``-c engineeringModelPrices`` sets Fable (``priced``, voc-lead's ruling 1: it
    wins): a pass, which says a failed read (and whether a good one is kept to compare the row with, with
    ``PRICE_REPORT`` where ``_asks_report``), a read that holds no Fable price, and how the row compares with the Price
    List's read (the last good one for a failed read) on the parts the cost caps count: below it, with the list price,
    or not below it, and after a good read when the row can go."""
    said = (f"-c engineeringModelPrices sets Fable 5.2's price here: the runtime prices it at that "
            f"({_price_said(priced)}), not at the Price List's.")
    listed = read.prices.get(BEDROCK_MODELS['fable'], {})
    # (the counted parts, input and output, have one name in the record and in TokenPrice)
    below = [f'{part} {_usd(listed[part])}' for part in _COUNTED_PARTS
             if part in listed and getattr(priced, part) < listed[part]]
    failed = read.status != PRICE_READ_OK
    if not listed and failed:
        return Check('fable_price', 'pass', f'{said} The last Price List read failed ({read.why}); no good read is '
                     f'kept to compare the row with.{_report_said(read)}', '', MODELS_DOCS)
    if not listed:
        return Check('fable_price', 'pass', f'{said} The Price List read (published {read.published}) holds no Fable '
                     '5.2 price to compare the row with.', '', MODELS_DOCS)
    if failed:
        said += (f' The last Price List read failed ({read.why}); the row is compared with the last good read.'
                 f'{_report_said(read)}')
    if below:
        said += (f" The row is below the Price List's {', '.join(below)} USD per million tokens (published "
                 f"{read.published}), so a run's cost cap, its flow's budget and, where it is on, the hard cap count "
                 f'less than the list price. {ROW_BELOW_SAID}')
    else:
        said += (f" The row is not below the Price List's read (published {read.published}) on input or output."
                 + ('' if failed else f' {ROW_KEEP_SAID}'))
    return Check('fable_price', 'pass', said, '', MODELS_DOCS)


def _fable_price_read(read: PriceRead, priced: TokenPrice, *, set_here: bool) -> Check:
    """(7.617.00) ``_fable_price`` for a record read well: the operator's row (``set_here``), a failed read (a lasting
    one asking for a report: ``_asks_report``), a good read that holds no Fable price, a raised price (a cache part
    alone said in a pass) or the default; ``priced`` is what the runtime counts for Fable."""
    model = BEDROCK_MODELS['fable']
    if set_here:
        return _fable_price_row(read, priced)
    if read.status != PRICE_READ_OK:
        kept = (f"the higher of the last good read (published {read.published}) and the release's default"
                if read.prices.get(model) else "the release's default")
        denied = f' {PRICE_DENIED}' if read.why == PRICE_DENIED_WHY else ''
        lasting_fix = PRICE_LASTING_REPORTED if _asks_report(read) else PRICE_LASTING
        again = lasting_fix if read.lasting else f'{PRICE_REREAD}{denied} {PRICE_NOTICE_SAID} {OWN_PRICE}'
        return Check('fable_price', 'warn', f"Fable 5.2's Price List read in {read.region} failed at the price "
                     f"resource's last run, a new release's deploy or a new retry value's ({read.why}), so the "
                     f'runtime prices Fable 5.2 at {kept}: {_price_said(priced)}.',
                     f'Nothing is refused for it. {again}', MODELS_DOCS)
    if not read.prices.get(model):
        # (a good read that holds no Fable price: only a hand edit that keeps the shape; as the row's pass says it)
        return Check('fable_price', 'pass', f"Fable 5.2 is priced at the release's default ({_price_said(priced)}): "
                     f'the Price List read in {read.region} (published {read.published}) holds no Fable 5.2 price.',
                     '', MODELS_DOCS)
    default = DEFAULT_TOKEN_PRICES[model]
    above = [name for name, _ in _PART_SAID if getattr(priced, name) > getattr(default, name)]
    if above:
        raised = ', '.join(f'{part_said} {_usd(getattr(priced, name))} (default {_usd(getattr(default, name))})'
                           for name, part_said in _PART_SAID if name in above)
        said = (f"Fable 5.2's Price List price in {read.region} (published {read.published}) is above the release's "
                f'default, so the runtime prices Fable 5.2 at it: {raised} USD per million tokens.')
        if not any(name in above for name in _COUNTED_PARTS):
            # (a cache part alone: the caps are unchanged, so it is said in the pass, never a warning: ruling 2)
            return Check('fable_price', 'pass', f'{said} {CACHE_ALONE_SAID}', '', MODELS_DOCS)
        return Check('fable_price', 'warn', f"{said} Runs on Fable 5.2 reach their cost cap, their flow's budget "
                     "and, where it is on, the hard cap sooner.", "Nothing has to be done: a run's cost cap, its "
                     "flow's budget and, where it is on, the hard cap count the higher price, as they are meant to. "
                     f'{RAISED_STAYS} {OWN_PRICE}', MODELS_DOCS)
    return Check('fable_price', 'pass', f"Fable 5.2 is priced at the release's default ({_price_said(priced)}): its "
                 f'Price List price in {read.region} (published {read.published}) is not above it.', '', MODELS_DOCS)


#: What a person does about a model's access: the console, and the Settings page that shows each model's access,
#: named only where a model the fix names is one of ``ALLOWED_MODELS`` ((7.616.00) the models Administration → AI
#: models' access notice and "Test all models" show: shared/model_capacity.py ``capacity_overview``; Fable 5.2, the
#: agents' own model, is in ``AGENT_ONLY_MODELS``).
ACCESS_FIX: Final = 'In the Bedrock console (Model access), enable each model for this account and region'
ACCESS_PAGE: Final = "; Administration → AI models shows each one's access."
#: (7.616.00) Bedrock's agreement statuses (``GetFoundationModelAvailability``'s ``agreementAvailability.status``,
#: botocore 1.44.13's ``AgreementStatus`` enum: ``AVAILABLE``, ``PENDING``, ``NOT_AVAILABLE``, ``ERROR``): an
#: accepted one, and one Bedrock has not finished (the retention resource says of it after its create "accepted
#: (PENDING: it may take a few minutes)").
AGREEMENT_AVAILABLE: Final = 'AVAILABLE'
AGREEMENT_PENDING: Final = 'PENDING'
#: (7.616.00) What a person does when Fable 5.2 is ``not_subscribed`` because its agreement is not ``AVAILABLE`` (the
#: record reading aws_review: ``_agreement``): ``PENDING``, wait, then the console; any other status, switched on, the
#: console or a re-run of the retention resource, which accepts it while the mode reads aws_review (fable_retention.py
#: ``agreement_step``), in ``RERUN``'s words, ``model_choice.REREAD_HOW``'s own (a value off its shape,
#: ``ModelAgreementRetrySchema``, is ignored: engineering-fable-retention.ts ``agreementRetry``; bin/voc-datalake.ts
#: warns of it); switched off the console alone (the
#: resource then only reads it).
AGREEMENT_PENDING_FIX: Final = ("Bedrock has not finished Fable 5.2's model agreement, which may take a few minutes; "
                                'open this check again (still PENDING later: Model access in the Bedrock console).')
AGREEMENT_FIX: Final = (f"Accept Fable 5.2's model agreement in the Bedrock console (Model access), or {RERUN}: the "
                        "retention resource accepts it while the mode reads aws_review (VocProcessingStack's "
                        'FableRetentionNotice says what it did).')
AGREEMENT_OFF_FIX: Final = ("Accept Fable 5.2's model agreement in the Bedrock console (Model access): with "
                            '-c engineeringFableRetention=false the deployment only reads it.')


def _access_fix(named: Iterable[str]) -> str:
    """The console fix for the ``named`` models, with the Settings page's pointer only where one of them is in
    ``ALLOWED_MODEL_IDS`` (by its exact id)."""
    return f'{ACCESS_FIX}{ACCESS_PAGE if any(model in ALLOWED_MODEL_IDS for model in named) else "."}'


def _agreement(ctx: _Context, model: str, status: str) -> str:
    """(7.616.00) Fable's agreement status when it is why ``model`` is ``not_subscribed`` (the status the models' read
    gave: neither '' nor ``AVAILABLE``) and the record reads aws_review (``retention_set``: where the retention
    resource accepts it, as ``AGREEMENT_FIX`` says); '' for any other model, status, agreement (an entitlement, say) or
    record."""
    if status != 'not_subscribed' or not needs_retention(model) or not retention_set(ctx.settings.fable_retention):
        return ''
    agreement = ctx.ports.model_agreement(model)
    return '' if agreement == AGREEMENT_AVAILABLE else agreement


def _agreement_fixes(ctx: _Context, agreements: Collection[str]) -> list[str]:
    """(7.616.00) The fixes for Fable's agreement ``agreements`` (each status once): wait for a ``PENDING`` one; accept
    any other (``AGREEMENT_FIX``, switched off ``AGREEMENT_OFF_FIX``)."""
    fixes = [AGREEMENT_PENDING_FIX] if AGREEMENT_PENDING in agreements else []
    if set(agreements) - {AGREEMENT_PENDING}:
        fixes.append(AGREEMENT_OFF_FIX if ctx.settings.fable_retention_off else AGREEMENT_FIX)
    return fixes


def _bedrock_models(ctx: _Context) -> Check:
    models = flow_models(ctx.subject.definition, ctx.settings.run_models())
    if not models:
        return Check('bedrock_models', 'fail', 'The flow names no role with a model.', 'Add the flow\'s steps.',
                     MODELS_DOCS)
    refused = _refused(ctx, models)
    if refused is not None:
        return refused
    chosen = _chosen_native(ctx)
    try:
        answered = ctx.ports.models_access(list(models))
    except ReadFailed:
        answered = {}
    statuses = {model: str(answered.get(model) or 'unknown') for model in models}
    missing = [model for model, status in statuses.items() if status not in (MODEL_AVAILABLE, 'unknown')]
    unread = [model for model, status in statuses.items() if status == 'unknown']
    if missing:
        agreements = {model: _agreement(ctx, model, statuses[model]) for model in missing}
        said = [f'{model} ({statuses[model]}, for {", ".join(models[model])}'
                + (f": Fable 5.2's model agreement is {agreements[model]})" if agreements[model] else ')')
                for model in missing]
        others = [model for model in missing if not agreements[model]]
        fixes = [*([_access_fix(others)] if others else []), *_agreement_fixes(ctx, set(agreements.values()) - {''})]
        return Check('bedrock_models', 'fail', f'Not available: {"; ".join(said)}.', ' '.join(fixes), MODELS_DOCS)
    if unread:
        return Check('bedrock_models', 'unknown', f'Not read: {", ".join(unread)}.', _access_fix(unread), MODELS_DOCS)
    picked = f' Chosen: {", ".join(f"{role} {model} (enabled)" for role, model, _ok in chosen)}.' if chosen else ''
    return Check('bedrock_models', 'pass', f'Available: {", ".join(models)}.{picked}', '', MODELS_DOCS)


def _agentcore_quota(ctx: _Context) -> Check:
    fix = ('Ask for a higher "Active Session Workloads per Account" quota (Service Quotas → Amazon Bedrock AgentCore), '
           'or deploy with a lower -c engineeringMaxSessions.')
    try:
        quota = ctx.ports.session_quota()
    except ReadFailed as error:
        return _unknown('agentcore_quota', 'The AgentCore sessions quota', error, fix, RUNTIME_DOCS)
    wanted = ctx.settings.max_sessions
    if quota >= wanted:
        return Check('agentcore_quota', 'pass', f'The account runs {int(quota)} sessions at once; this deployment uses '
                     f'up to {wanted}.', '', RUNTIME_DOCS)
    return Check('agentcore_quota', 'fail', f'The account runs {int(quota)} sessions at once, below this '
                 f'deployment\'s {wanted}.', fix, RUNTIME_DOCS)


def _memory_setting(ctx: _Context) -> Check:
    mib, region = ctx.settings.build_memory_mib, ctx.settings.region
    if mib == 0:
        return Check('memory_setting', 'pass', 'Every role runs at the standard size (2 vCPU, 8 GB).', '',
                     RUNTIME_DOCS)
    if mib == BUILD_MEMORY_MIB and region in REGIONS_WITHOUT_BUILD_SIZES:
        return Check('memory_setting', 'fail', f'-c engineeringBuildMemoryMiB={mib} in {region}, where CloudFormation '
                     'does not take a runtime\'s resource configuration: the deploy fails.',
                     'Deploy with -c engineeringBuildMemoryMiB=0.', RUNTIME_DOCS)
    return Check('memory_setting', 'warn', f'The build roles run with {mib} MiB committed; check that CloudFormation in '
                 f'{region or "this region"} takes it (aws cloudformation describe-type --type RESOURCE --type-name '
                 'AWS::BedrockAgentCore::Runtime).', '', RUNTIME_DOCS)


def _network(ctx: _Context) -> Check:
    if ctx.settings.network:
        return Check('network', 'pass', 'The sessions run in the deployment\'s VPC, TCP 443 out only.', '',
                     RUNTIME_DOCS)
    return Check('network', 'fail', 'The sessions have no network: no agent runtime is made.',
                 'Deploy with -c engineeringAgentNetwork naming private subnets whose way out reaches the hosts the '
                 'agents need (docs/deployment.md).', RUNTIME_DOCS)


#: The walls a session may run behind (unit_runner.EGRESS_WALLS) and what the probe of the live runtime found.
SANDBOX_WALLS: Final = frozenset({'iptables', 'namespaces'})
SANDBOX_PROBED: Final = ('A live probe of AgentCore Runtime (2026-11-17) found the container refuses iptables (no '
                         'CAP_NET_ADMIN) and allows each user its own user and network namespace, which the images '
                         'from 7.50.03 use.')
SANDBOX_FIX: Final = ('Rebuild all four engineering images (python, node, java, rust) from this release and deploy '
                      'their digests with -c engineeringImages together with the stacks (docs/deployment.md, '
                      'engineeringImages); the next session records its walls.')
WALL_NAMES: Final = {'iptables': 'the egress firewall (iptables)', 'namespaces': 'user and network namespaces'}


def _sandbox(ctx: _Context) -> Check:
    """The walls the language's last session said it runs behind: a pass only from a record (never assumed), unknown
    until a session of the language's image has started, a fail when the record names a missing wall."""
    language = ctx.subject.language
    if ctx.subject.requires.get('image') is False:
        return _not_needed('sandbox', 'the flow runs no agent', RUNTIME_DOCS)
    if not language or language not in ctx.settings.image_languages:
        return Check('sandbox', 'unknown', 'No image of this language in this deployment: no session has said its '
                     'walls.', SANDBOX_FIX, RUNTIME_DOCS)
    try:
        seen = ctx.ports.sandbox_walls(language)
    except ReadFailed as error:
        return _unknown('sandbox', 'The sessions\' walls', error, docs=RUNTIME_DOCS)
    if seen is None:
        return Check('sandbox', 'unknown', f'Unknown until the first session: no {language} session has said which '
                     f'walls it runs behind yet. {SANDBOX_PROBED}', SANDBOX_FIX, RUNTIME_DOCS)
    when = seen.at[:10]
    missing = [what for what, held in (('egress wall for the agent', seen.egress in SANDBOX_WALLS),
                                       ('wall for repository code', seen.code in SANDBOX_WALLS),
                                       ('hard-link guard', bool(seen.hardlink_guard))) if not held]
    if missing:
        return Check('sandbox', 'fail', f'The last {language} session ({when}) had no {" and no ".join(missing)}: '
                     'its runner refuses the work that needs it.', SANDBOX_FIX, RUNTIME_DOCS)
    walls = WALL_NAMES[seen.egress] if seen.egress == seen.code else (
        f'{WALL_NAMES[seen.egress]} for the agent, {WALL_NAMES[seen.code]} for repository code')
    return Check('sandbox', 'pass', f'Verified on the live runtime ({when}): {walls}; hard-link guard '
                 f'{", ".join(seen.hardlink_guard)}.', '', RUNTIME_DOCS)


KIRO_DOCS: Final = f'{DOCS}#the-kiro-harness-75300'


def _kiro(ctx: _Context) -> Check:
    """The Kiro harness (7.53.00), for a deployment that runs a role of the flow on it: its API key stored as a
    SecureString (its metadata read, never its value), and the image's kiro-cli the pinned version, as the language's
    last session said (unknown until one has started; never assumed). Advice, as ``sandbox``: Enable is not refused (a
    first session is what records the image), and an agent whose key cannot be read crashes at its start, saying so."""
    on_kiro = sorted(flow_roles(ctx.subject.definition) & ctx.settings.kiro_roles)
    if not on_kiro or ctx.subject.requires.get('image') is False:
        return _not_needed('kiro', 'this deployment runs the flow\'s agents on the native harness', KIRO_DOCS)
    roles = ', '.join(on_kiro)
    found = _kiro_key(ctx, roles) or _kiro_image(ctx, roles)
    return replace(found, detail=f'{found.detail} {_kiro_models(ctx, on_kiro)}')


def _kiro_models(ctx: _Context, on_kiro: list[str]) -> str:
    """(7.58.00) The model each of the flow's roles on Kiro asks for (its choice's, else Kiro's name for its card's), and
    when it is checked: Kiro answers which models an account offers only to a session, so readiness cannot see them;
    each session sets its model before its first prompt, and a model Kiro cannot use stops that step for a person."""
    named = ', '.join(_kiro_named(ctx.settings, role) for role in on_kiro)
    return (f'Models on Kiro: {named}. Kiro checks each when the step\'s session starts: a model it cannot use on this '
            'account stops that step for a person.')


def _kiro_named(settings: Settings, role: str) -> str:
    choice, card = settings.model_choices.get(role, ''), settings.card_models.get(role, '')
    if choice and native_only(choice):
        # (8.00.00) a Fable choice on Kiro runs the key's listed Fable name; with none listed its start is refused
        name = listed_fable(settings.kiro_listed, choice)
        return f'{role} {name}' if name else f'{role} none ({no_listed_fable(choice)})'
    # (7.617.00) a role's own choice, else the listed Fable the judgement setting makes a seat run, else the card's
    seat = settings.judgement_kiro.get(role, '')
    model = kiro_model(choice, chosen=True) if choice else seat or kiro_model(card)
    return f'{role} {model}' if model else f'{role} none ({card or "no model"} has no Kiro name: choose a Kiro model)'


def _kiro_key(ctx: _Context, roles: str) -> Check | None:
    """A failing ``kiro`` check when the key is not stored as a SecureString (or cannot be read); None when it is."""
    parameter = ctx.settings.kiro_key_parameter
    store = (f'aws ssm put-parameter --name {parameter} --type SecureString --key-id <the deployment\'s '
             'voc-datalake-key alias> --value file://<a file holding the key> (docs/deployment.md, engineeringHarness)')
    try:
        kind = ctx.ports.kiro_key(parameter)
    except ReadFailed as error:
        return _unknown('kiro', 'The Kiro API key', error, store, KIRO_DOCS)
    if kind is None:
        return Check('kiro', 'fail', f'{roles} run on Kiro, but no Kiro API key is stored at {parameter}: their '
                     'sessions crash at the start.', store, KIRO_DOCS)
    if kind != 'SecureString':
        return Check('kiro', 'fail', f'The Kiro API key at {parameter} is a {kind}, not a SecureString.',
                     f'Delete it and store it again as a SecureString: {store}', KIRO_DOCS)
    return None


def _kiro_image(ctx: _Context, roles: str) -> Check:
    """The image's kiro-cli, as the language's last session said it (the key is stored)."""
    language, pinned = ctx.subject.language, ctx.settings.kiro_version
    if not language or language not in ctx.settings.image_languages:
        return Check('kiro', 'unknown', 'The key is stored; no image of this language in this deployment has said '
                     'which kiro-cli it holds.', SANDBOX_FIX, KIRO_DOCS)
    try:
        seen = ctx.ports.sandbox_walls(language)
    except ReadFailed as error:
        return _unknown('kiro', 'The image\'s kiro-cli', error, docs=KIRO_DOCS)
    if seen is None:
        return Check('kiro', 'unknown', f'The key is stored; the {language} image\'s kiro-cli is unknown until its '
                     f'first session (it must be {pinned}).', SANDBOX_FIX, KIRO_DOCS)
    if seen.kiro_cli != pinned:
        held = f'kiro-cli {seen.kiro_cli}' if seen.kiro_cli else 'no kiro-cli'
        return Check('kiro', 'fail', f'The last {language} session ({seen.at[:10]}) had {held}, not the pinned '
                     f'{pinned}: a session on Kiro refuses it.', SANDBOX_FIX, KIRO_DOCS)
    return Check('kiro', 'pass', f'{roles} run on Kiro: the key is stored as a SecureString, and the {language} image '
                 f'holds kiro-cli {seen.kiro_cli} ({seen.at[:10]}).', '', KIRO_DOCS)


def _session_storage(ctx: _Context) -> Check:
    try:
        held = ctx.ports.probe_storage()
    except ReadFailed as error:
        return _unknown('session_storage', 'The workspace bucket', error,
                        'Check that VocCoreStack deployed the voc-eng-workspace bucket.', RUNTIME_DOCS)
    if held:
        return Check('session_storage', 'pass', 'The workspace bucket takes create-only puts.', '', RUNTIME_DOCS)
    return Check('session_storage', 'fail', 'The workspace bucket took a put without the create-only rule.',
                 'Redeploy VocCoreStack: its bucket policy refuses every put without If-None-Match.', RUNTIME_DOCS)


_CHECKS: Final[Mapping[str, Callable[[_Context], Check]]] = {
    'connection': _connection, 'app_installation': _app_installation, 'write_token': _write_token, 'fork': _fork,
    'upstream_pr': _upstream_pr, 'ci_attestation': _ci_attestation,
    'ci_protection': _ci_protection, 'image': _image, 'pack': _pack, 'tenets': _tenets,
    'issues_source': _issues_source, 'issue_label': _issue_label, 'dial': _dial, 'budget': _budget,
    'hard_cap': _hard_cap, 'bedrock_models': _bedrock_models, 'fable_retention': _fable_retention,
    'fable_price': _fable_price, 'agentcore_quota': _agentcore_quota,
    'memory_setting': _memory_setting, 'network': _network, 'sandbox': _sandbox, 'kiro': _kiro,
    'session_storage': _session_storage,
}


def preview(subject: Subject, ports: ReadinessPorts, languages: Collection[str], *, connection: str = '',
            language: str = '') -> Subject:
    """``subject`` as if it were set up with ``connection`` and ``language`` ('' keeps the subject's own), read-only:
    nothing is written, and Enable still evaluates what is stored. The connection must be stored and not removed
    (``ports.connection``), the language one the engineering images run (``languages``); else ``PreviewRefused``. A
    connection that cannot be read raises ``ReadFailed``."""
    if language and language not in languages:
        raise PreviewRefused(f'language is one of {", ".join(sorted(languages))}')
    if connection and ports.connection(connection) is None:
        raise PreviewRefused('connection names no stored repository connection (Agents → Connections)')
    return replace(subject, connection=connection or subject.connection, language=language or subject.language)


def evaluate(subject: Subject, ports: ReadinessPorts, settings: Settings,
             only: Iterable[str] | None = None) -> Report:
    """Every check of ``subject`` (``only``: just those ids, in ``CHECK_IDS``' order: Enable asks the required ones)."""
    wanted = set(CHECK_IDS if only is None else only)
    ctx = _Context(subject, ports, settings)
    if subject.connection:
        try:
            ctx.row = ports.connection(subject.connection)
        except ReadFailed as error:
            ctx.row_error = error
    return Report(subject, tuple(_CHECKS[check_id](ctx) for check_id in CHECK_IDS if check_id in wanted))

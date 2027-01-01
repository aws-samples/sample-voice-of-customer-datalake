"""Every mutating API route is either admin-gated or open by a recorded decision (#242).

#242's acceptance asks for "a test per privileged route". This module is that test
as an inventory: it parses every `lambda/api/*_handler.py` with `ast`, lists every
`@app.post/put/patch/delete("<path>")` route, and holds each one against two
explicit tables kept below:

* ``ADMIN_ONLY``: the route must be gated STRUCTURALLY, which means one of these:
  - the handler body has an unconditional top-level statement calling a shared
    gate primitive: ``require_admin`` (``shared.api``, from the event) or
    ``require_admin_caller`` (``shared.project_gate``, an admin not acting through a
    delegated credential) or ``require_settings_admin`` (``shared.request_workspace``,
    an admin of the workspace the request names, else the deployment's ``admins``; both branches refuse,
    shared/test/test_request_workspace.py);
  - that statement calls a module helper that does so itself (to any depth); a
    helper also counts when it is a check, i.e. a top-level ``if`` that tests
    ``.is_admin`` and raises ``AuthorizationError``, like `project_gate.require_admin_caller`;
  - the module installs such a function, defined in the module itself, as an
    ``app.use(middlewares=[...])`` middleware: a module-wide gate. A middleware
    imported by name is not trusted (no shared one gates today: the two-path
    modules gate each route with ``require_request_admin`` behind
    ``ResolvedRoutes.middleware``, checked below).

  A gate that only runs inside an ``if``/``try``/loop or a nested function does NOT
  count. Drop the gate and the route fails here.
* ``OPEN_BY_DECISION``: the route is deliberately open to every signed-in caller
  (or to the public). Each group carries a one-line reason, and a route listed
  here must NOT carry an admin gate. If it gains one, move it to ``ADMIN_ONLY`` so
  the tables stay true.

A new mutating route that is in neither table fails with a message telling its
author to classify it. A table entry naming a route that no longer exists fails
too, so the tables cannot rot.
"""
import ast
from collections import Counter
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pytest

API_DIR = Path(__file__).resolve().parent.parent
GATE_PRIMITIVE = 'require_admin'
# Shared gates by name. Each one outside this file is itself checked structurally below
# (test_every_shared_gate_primitive_is_an_admin_check), so a name here cannot hide a non-gate.
# `require_request_admin` (``shared.workspace_request``): a two-path route's gate, `require_admin` without
# X-Workspace-Id and `require_workspace_admin` with it (both branches pinned below). `require_settings_admin`
# (``shared.request_workspace``): the same two branches for a settings kind that moved into its workspace.
TWO_PATH_GATE = 'require_request_admin'
# `require_erasure_admin` (``shared.erasure_scope``): the erasure routes' gate on both paths, `require_admin` without
# X-Workspace-Id and `require_workspace_admin` with it (both branches pinned below, WORKSPACE_PARTIAL).
ERASURE_GATE = 'require_erasure_admin'
# `require_agents_admin` (``shared.agents_gate``, 7.80.00): the agents and workflows routes' gate on both paths,
# `require_admin_caller` without X-Workspace-Id and the workspace's admin acting for themselves with it (pinned below).
AGENTS_GATE = 'require_agents_admin'
# `_require_board_admin` (api/projects_handler.py, 3h-S3c; not the feedback boards' `require_board_scope_admin`): the prioritization board's gate, `require_admin` on the
# deployment's board and the request's workspace's admin role on a workspace's (pinned below).
BOARD_GATE = '_require_board_admin'
# `require_participants_reader` (``shared.participants_access``, the privacy fix, 12-02): the participants' reads, a
# deployment administrator only (an `if not api.is_admin(...): raise AuthorizationError`, pinned below).
PARTICIPANTS_GATE = 'require_participants_reader'
# `require_library_admin` (``shared.company_personas_routes``, 3h-S3c part 4): the company persona library's writes,
# `require_admin_caller` on the deployment's library and the workspace's admin acting for themselves on a workspace's
# (pinned below).
LIBRARY_GATE = 'require_library_admin'
# `require_engineering_admin` (``shared.engineering_gate``, 3g3-c slice 3a): the engineering routes' gate, the MCP tool's
# one operation, then `require_admin_caller` while the engineering scope is `default` and default's admin acting for
# themselves (`require_agents_admin` in default's resolved context) once it is default's id (pinned below).
ENGINEERING_GATE = 'require_engineering_admin'
# `require_engineering_admin_name` (``shared.engineering_gate``, 7.616.00): the Kiro key's and the judgement seats'
# routes' one gate, 404 while the engineering agents are off, then `require_engineering_admin` (pinned below).
ENGINEERING_NAME_GATE = 'require_engineering_admin_name'
# `require_engineering_on_admin` (``shared.engineering_gate``, 8.00.00): the curation and agent memory routes' one gate,
# 404 while the engineering agents are off, then `require_engineering_admin` (pinned below).
ENGINEERING_ON_GATE = 'require_engineering_on_admin'
# `require_board_scope_admin` (``shared.feature_boards_access``): the feedback boards' admin writes, the request's
# board scope resolved first (``request_board_scope``), then an `if not scope.viewer.is_admin: raise
# AuthorizationError` (pinned below).
BOARD_SCOPE_GATE = 'require_board_scope_admin'
GATE_PRIMITIVES = frozenset({GATE_PRIMITIVE, 'require_admin_caller', 'require_settings_admin',
                             TWO_PATH_GATE, ERASURE_GATE, AGENTS_GATE, BOARD_GATE, PARTICIPANTS_GATE, LIBRARY_GATE,
                             ENGINEERING_GATE, ENGINEERING_NAME_GATE, ENGINEERING_ON_GATE, BOARD_SCOPE_GATE})
SHARED_DIR = API_DIR.parent / 'shared'
MUTATING_METHODS = frozenset({'post', 'put', 'patch', 'delete'})
# Top-level statements whose `.value` call runs unconditionally: `f()`, `x = f()`, `x: T = f()`, `return f()`.
_VALUE_STATEMENTS = (ast.Expr, ast.Assign, ast.AnnAssign, ast.Return)

# Handlers that are not Powertools resolvers, so they have no `@app.<method>` routes to inventory.
NON_RESOLVER_HANDLERS = {
    # POST /mcp/global is a raw JSON-RPC entry point authenticated by a global MCP token. Its tools
    # invoke the domain Lambdas AS the minting user (never admin), so those Lambdas' own gates apply.
    'mcp_global_handler.py': 'token-authenticated JSON-RPC; tools act as the minter through the gated domain APIs',
}

ADMIN_ONLY: dict[str, frozenset[str]] = {
    'agents_handler.py': frozenset({
        # An engineering agent's settings and its enable (7.47.00) ride on these: admins acting for themselves.
        'POST /agents', 'PUT /agents/<agent_id>', 'DELETE /agents/<agent_id>',
        'POST /agents/<agent_id>/enable', 'POST /agents/<agent_id>/disable',
        # Run and cancel also admit a global-MCP write token whose admin minter still backs it; an engineering agent's
        # Run now does not (7.47.00: require_admin_caller again, test_agents_engineering_agents.py), and its cancel is
        # refused (stopped from its run monitor).
        'POST /agents/<agent_id>/run', 'POST /agents/<agent_id>/runs/<run_id>/cancel',
        # A human's decision on a needs_human run: admins only, never a delegated credential.
        'POST /agents/<agent_id>/runs/<run_id>/decision',
        # An engineering run's signals and a person's answers in it: the same, an admin acting for themselves.
        'POST /agents/engineering/<run_id>/signals', 'POST /agents/engineering/<run_id>/messages',
        # A person's go on an engineering run (what an AI-assisted run's push waits for): the same gate.
        'POST /agents/engineering/<run_id>/go',
        # An administrator's hand trigger of an ended run's reactions read (7.10.00): the same gate.
        'POST /agents/engineering/<run_id>/reactions',
        # A person's Stop of a whole run (7.50.03, the start function's stop_run): the same gate.
        'POST /agents/engineering/<run_id>/stop',
        # The run requests (7.53.00, engineering/run_requests.py): the MCP tool engineering_run_request asks (the one
        # delegated path here, for that operation alone: _engineering_caller, and a person signed in is refused it),
        # an administrator acting for themselves confirms (the Run now above, as them) or declines.
        'POST /agents/engineering/requests', 'POST /agents/engineering/requests/<request_id>/confirm',
        'POST /agents/engineering/requests/<request_id>/decline',
        # The administrators' hard cap on engineering runs (engineering/settings.py): an admin acting for themselves.
        'PUT /agents/engineering/settings',
        # The repository connections and their credentials (engineering/connectors/connections.py): the same gate.
        'PUT /agents/engineering/connections/<connection_id>', 'DELETE /agents/engineering/connections/<connection_id>',
        # A connection's CI attestation (engineering/connectors/attestations.py): the same gate.
        'POST /agents/engineering/connections/<connection_id>/ci-attestation',
        'DELETE /agents/engineering/connections/<connection_id>/ci-attestation',
        # A connection's "Read this repository's issues" switch (7.50.02, engineering/connectors/issues_sync.py): the
        # same gate; it writes the deployment's GitHub Issues source.
        'PUT /agents/engineering/connections/<connection_id>/issues',
        # The deployment's GitHub Apps made in two clicks (7.45.00, engineering/connectors/github_apps.py): the same
        # gate (the connections' store, ``_github_apps``), every step of the flow and the App's removal.
        'POST /agents/engineering/github-apps/manifest', 'POST /agents/engineering/github-apps/conversions',
        'POST /agents/engineering/github-apps/installations', 'POST /agents/engineering/github-apps/<app_id>/install',
        'POST /agents/engineering/github-apps/<app_id>/check', 'DELETE /agents/engineering/github-apps/<app_id>',
        # Any public repository (7.57.00): a read-only connection (public_repos.py), the fork workflow and (7.58.00) its
        # owner's acknowledgement of a changed licence (forks.py): the same gate.
        'POST /agents/engineering/public-connections',
        'POST /agents/engineering/connections/<connection_id>/fork',
        'PUT /agents/engineering/connections/<connection_id>/upstream',
        # A run's start from a saved engineering flow (the start function): an admin acting for themselves.
        'POST /agents/engineering/runs',
        # A skill version's acceptance, rejection, rollback and benchmark (engineering/skills/actions.py): the same gate.
        # A person's own skill version, proposed (7.52.00, engineering/skills/actions.py ``propose``): the same gate.
        'POST /agents/engineering/skills/<role>/versions',
        'POST /agents/engineering/skills/<role>/versions/<version>/accept',
        'POST /agents/engineering/skills/<role>/versions/<version>/reject',
        'POST /agents/engineering/skills/<role>/versions/<version>/rollback',
        'POST /agents/engineering/skills/<role>/versions/<version>/benchmark',
        # A role's bundled template adopted as a person's proposal (7.50.00, engineering/skills/actions.py): the same
        # gate.
        'POST /agents/engineering/skills/<role>/template/adopt',
        'POST /workflows', 'PUT /workflows/<workflow_id>',
        'POST /workflows/<workflow_id>/duplicate', 'POST /workflows/<workflow_id>/rename',
        'DELETE /workflows/<workflow_id>',
    }),
    # The engineering setup guide's progress (7.50.00, included by agents_handler.py): an admin acting for themselves.
    'agents_engineering_setup_routes.py': frozenset({'PUT /agents/engineering/setup'}),
    # A repository connected with a fine-grained token (7.60.00, engineering/connectors/token_connections.py): the
    # connections' gate, an admin acting for themselves (a token is saved only as oneself; never a delegated credential).
    'agents_engineering_token_routes.py': frozenset({
        'POST /agents/engineering/token-connections',
        'PUT /agents/engineering/connections/<connection_id>/token',
    }),
    # The run workspace's actions (7.51.00, included by agents_handler.py): a person's steering to a run's orchestrator
    # and an ended run's restart as a child run; an admin acting for themselves, like the run's signals. The steering
    # also admits the MCP tool engineering_run_steer, for that operation alone (7.53.00, _engineering_caller).
    'agents_engineering_run_routes.py': frozenset({
        'POST /agents/engineering/<run_id>/steer', 'POST /agents/engineering/<run_id>/restart',
    }),
    # The knowledge flows (7.52.00, included by agents_handler.py): a knowledge pack version's approval with the docs it
    # renders, a tenets version's acceptance or rejection, and the approved docs' pull request: an admin acting for
    # themselves.
    'agents_engineering_knowledge_routes.py': frozenset({
        'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/approve',
        'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/reject',
        'POST /agents/engineering/tenets/<connection_id>/versions/<version>/accept',
        'POST /agents/engineering/tenets/<connection_id>/versions/<version>/reject',
        'POST /agents/engineering/docs/<connection_id>/publish',
    }),
    # A Registry card made from a skill, and an automation's pause and resume (7.52.00, included by agents_handler.py),
    # and a role's model in this deployment (7.58.00): an admin acting for themselves.
    'agents_engineering_registry_routes.py': frozenset({
        'POST /agents/engineering/registry/cards', 'POST /agents/<agent_id>/pause', 'POST /agents/<agent_id>/resume',
        'PUT /agents/engineering/registry/<role>/model',
    }),
    # The engineering agents' Kiro API key (7.615.00, shared/engineering_kiro_key.py): stored and removed by an admin
    # acting for themselves, through the engineering gate as the roles' models.
    'agents_engineering_kiro_routes.py': frozenset({
        'PUT /agents/engineering/kiro-key', 'DELETE /agents/engineering/kiro-key',
        'POST /agents/engineering/kiro/refresh',   # (its models listed again, slice D2b-2)
    }),
    # "Use Fable for the judgement seats" (7.616.00): an admin's, through the engineering gate.
    'agents_engineering_judgement_routes.py': frozenset({'PUT /agents/engineering/judgement-fable'}),
    # A person's curation (8.00.00, G204), each through the engineering gate (``require_engineering_admin``): the agents'
    # memory and its retention pass, a skill promoted to the shared skill, a knowledge pack edited, a run's caps raised
    # and the cross-run Learn pass started by hand.
    'agents_engineering_memory_routes.py': frozenset({
        'POST /agents/engineering/memory/<connection_id>',
        'POST /agents/engineering/memory/<connection_id>/<memory_id>/approve',
        'POST /agents/engineering/memory/<connection_id>/<memory_id>/edit',
        'POST /agents/engineering/memory/<connection_id>/<memory_id>/forget',
        'POST /agents/engineering/memory/<connection_id>/<memory_id>/restore',
        'POST /agents/engineering/memory/<connection_id>/retention',
    }),
    'agents_engineering_curation_routes.py': frozenset({
        'POST /agents/engineering/skills/<role>/versions/<version>/promote',
        'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/edit',
    }),
    'agents_engineering_caps_routes.py': frozenset({'POST /agents/engineering/<run_id>/caps'}),
    'agents_engineering_learn_routes.py': frozenset({'POST /agents/engineering/learn'}),
    # A connection's own benchmark cases (8.00.00, G251): a new version or a retirement, through the engineering gate.
    'agents_engineering_bench_routes.py': frozenset({
        'PUT /agents/engineering/connections/<connection_id>/benchmark-cases/<case_id>'}),
    # The deployment's start theme (Administration → General): every person sees it until they pick their own.
    'appearance_routes.py': frozenset({'PUT /settings/appearance'}),
    # The platform's retention windows (7.133.00, included by settings_handler.py): the deployment's `admins` acting
    # as themselves (a delegated caller is refused), never with a workspace header; they set what voc-retention
    # deletes in every workspace, so (8.00.00) once any workspace exists a live platform admin too
    # (ONCE_WORKSPACES_PLATFORM_ADMIN below).
    'retention_windows_routes.py': frozenset({'PUT /settings/retention-windows'}),
    # In-app micro-feedback's form and actions (7.66.00): the workspace's admins (require_settings_admin), acting as
    # themselves (a delegated caller is refused); without a workspace the deployment's `admins`.
    'app_feedback_routes.py': frozenset({'PUT /settings/app-feedback'}),
    # The leadership view's time-saved baselines (7.70.00): the scope's admins (require_settings_admin), acting as
    # themselves (a delegated caller is refused); without a workspace the deployment's `admins`.
    'adoption_routes.py': frozenset({'PUT /settings/adoption'}),
    # Replay limits (8.00.00, G135): the rebuild of a scope's counters, its admins acting through
    # require_settings_admin (without a workspace the deployment's `admins`), as the reprocess it shares a lock with.
    'aggregates_rebuild_routes.py': frozenset({'POST /settings/aggregates/rebuild'}),
    # The Data Explorer (raw objects cannot be filtered by category access): each route's first statement is the
    # two-path gate (since it learned workspaces: in one, the caller's admin role there; without the header the
    # deployment's admins, as before). Its reads are in TWO_PATH_ADMIN_READS.
    'data_explorer_handler.py': frozenset({'PUT /data-explorer/s3', 'PUT /data-explorer/feedback'}),
    # A form's test link (7.55.00): issuing or rotating its token. A token opens the form while it is Off, so only an
    # admin of the workspace (acting as themselves), else of the deployment (`_require_test_link_admin` ->
    # require_settings_admin), after the workspace write check. (Its test responses' delete is OPEN_BY_DECISION below:
    # an admin or the form's creator.)
    # An imported form's rows (7.67.00, the import wizard, #242: importing writes customer data): an admin acting as
    # themselves (`_require_import_admin` -> `_require_test_link_admin`, and no delegated caller).
    # A form's daily response cap (8.00.00): each response past it is a model call, so an admin acting as themselves
    # (`_require_admin_acting_as_themselves` -> `_require_test_link_admin`, and no delegated caller).
    'feedback_form_handler.py': frozenset({'POST /feedback-forms/<form_id>/test-link',
                                           'POST /feedback-forms/<form_id>/import',
                                           'POST /feedback-forms/<form_id>/daily-limit'}),
    # Company personas (since 5.60.00): only admins write the shared library; promote copies into it.
    'company_personas_routes.py': frozenset({
        'POST /company-personas/generate', 'POST /company-personas/import',
        'PUT /company-personas/<persona_id>', 'DELETE /company-personas/<persona_id>',
        'POST /company-personas/<persona_id>/notes', 'POST /company-personas/<persona_id>/regenerate-avatar',
    }),
    'persona_copy_routes.py': frozenset({'POST /projects/<project_id>/personas/<persona_id>/promote'}),
    # Feature-request board (docs/feature-requests.md): board admin = an app-pool admin, never a board-pool user.
    'feature_requests_routes.py': frozenset({
        'PUT /feature-requests/<request_id>/status', 'DELETE /feature-requests/<request_id>',
        'POST /feature-requests/<request_id>/promote',
    }),
    # Board insights (docs/feature-requests.md -> Enrichment): only admins start the enrichment backfill (Bedrock spend).
    'feature_requests_insights_routes.py': frozenset({'POST /feature-requests/insights/enrich'}),
    # Feedback boards (docs/feature-requests.md): only admins create, configure and delete.
    'feature_boards_routes.py': frozenset({
        'POST /feature-requests/boards', 'PUT /feature-requests/boards/<board_ref>',
        'DELETE /feature-requests/boards/<board_ref>',
    }),
    'integrations_handler.py': frozenset({
        'PUT /integrations/<source>/credentials', 'POST /integrations/<source>/apps',
        'DELETE /integrations/<source>/apps/<app_id>', 'POST /sources/<source>/run',
        # "Re-check methods" (7.44.00): clears one review site's learned-methods record of the request's workspace
        # only (its admins; the deployment's admins without the header), audited in AUDIT#WS#{ws} first.
        'DELETE /integrations/<source>/methods/<domain>',
        'PUT /sources/<source>/enable', 'PUT /sources/<source>/disable', 'POST /sources/<source>/reset',
    }),
    'logs_handler.py': frozenset({
        'DELETE /logs/validation/<source>',
        # Alerting (Settings → Logs → Alerts): creates/deletes billed CloudWatch alarms and SNS recipients.
        'PUT /logs/alerts', 'POST /logs/alerts/recipients', 'POST /logs/alerts/recipients/remove',
    }),
    # #242: importing data is admin-only: each route's first statement is the two-path gate (since 7.67.00, when the
    # module learned workspaces: in one, the caller's admin role there). The import wizard's detect reads a sample of
    # the file the admin is about to import.
    'manual_import_handler.py': frozenset({
        'POST /scrapers/manual/parse', 'POST /scrapers/manual/confirm',
        'POST /scrapers/manual/csv-upload', 'POST /scrapers/manual/json-upload', 'POST /scrapers/manual/detect',
    }),
    # Participants (docs/participants.md): engagement settings, deleting a list, erasing a person; and (the email
    # probes) a member's removal and a person's edit by id.
    'participants_routes.py': frozenset({
        'PUT /participants/settings', 'DELETE /participants/lists/<list_id>', 'DELETE /participants/people/<person_id>',
        'DELETE /participants/lists/<list_id>/members/<person_id>', 'PUT /participants/people/<person_id>',
    }),
    'projects_handler.py': frozenset({
        'DELETE /projects/prioritization/rows/<row_id>',
        # The workspace-wide scoring setup (docs/prioritization.md): every reviewer scores with it.
        'PUT /projects/prioritization/config',
    }),
    # Radar (docs/radar.md): the release-scan cost guards and "Scan now" (web search + Bedrock spend).
    'radar_handler.py': frozenset({'PUT /radar/settings', 'POST /radar/scan', 'PUT /radar/brands'}),
    # Radar's Exa key (docs/radar.md): a paid third-party search account's credential.
    'radar_exa_routes.py': frozenset({'PUT /radar/settings/exa-key', 'DELETE /radar/settings/exa-key'}),
    # #242: each route's first statement is the two-path gate (since the S3 import learned workspaces: in one, the
    # caller's admin role there; without the header the deployment's admins, as before).
    's3_import_handler.py': frozenset({
        'POST /s3-import/sources', 'POST /s3-import/upload-url', 'DELETE /s3-import/file/<key>',
        'POST /s3-import/reprocess',  # re-runs a file through the ingestor (issue #144)
    }),
    'scrapers_handler.py': frozenset({
        'POST /scrapers', 'DELETE /scrapers/<scraper_id>', 'POST /scrapers/<scraper_id>/run',
        'POST /scrapers/analyze-url',
    }),
    'settings_handler.py': frozenset({
        'PUT /settings/model', 'POST /settings/model/test', 'POST /settings/model/check',
        'PUT /settings/brand',  # #242: the workspace's brand (its admins; without a workspace, the deployment's)
        'PUT /settings/categories',
        'POST /settings/categories/generate',  # #242 (Bedrock spend)
        'POST /settings/categories/reprocess', 'POST /settings/categories/reprocess/<job_id>/cancel',
        'PUT /settings/company-context', 'PUT /settings/design-system/integrations',
        'POST /settings/design-system/logo', 'PUT /settings/design-system',
        'POST /settings/design-system/references', 'POST /settings/design-system/references/<ref_id>/refresh',
        # Wave 12: build an unsaved draft from a reference, and download its logo candidate (outbound fetch).
        'POST /settings/design-system/references/<ref_id>/apply', 'POST /settings/design-system/references/<ref_id>/logo',
        'DELETE /settings/design-system/references/<ref_id>', 'PUT /settings/dimensions',
        'PUT /settings/sources', 'POST /settings/erasure',
        # 8.00.00: an admin's resolution of an erasure's unfinished participants part (shared/erasure_resolution.py).
        'POST /settings/erasure/<job_id>/resolve-participants',
        # 8.00.00: an admin's lift of a person's refusal to the agents' memory (shared/erasure_lift.py).
        'POST /settings/erasure/agent-memory-lift',
        'PUT /settings/email-inbox', 'POST /settings/email-inbox/feedback-type-dimension',
    }),
    'users_handler.py': frozenset({
        'POST /users', 'PUT /users/<username>', 'PUT /users/<username>/group',
        'POST /users/<username>/reset-password', 'PUT /users/<username>/enable',
        'PUT /users/<username>/disable', 'DELETE /users/<username>',
        'PUT /users/<username>/category-access', 'PUT /users/<username>/flags',
        # An administrator's own way of working (7.50.02, the caller's subject only).
        'PUT /users/me/ai-mode',
        # Platform-admin membership: an admin gate, then the platform-admin one (PLATFORM_ADMIN_ONLY below).
        'PUT /users/<username>/platform-admin',
    }),
    # The platform console (docs/multi-workspace.md → Control plane): an admin gate, then the platform-admin one.
    # A workspace's hard delete, cancelled during its fence or resumed when it stopped ("Export and delete").
    'workspaces_handler.py': frozenset({
        'POST /platform/workspaces', 'POST /platform/workspaces/<ws>/delete/cancel',
        'POST /platform/workspaces/<ws>/delete/resume',
        # A trial workspace's extension and conversion (7.71.00, docs/multi-workspace.md "Trial workspaces").
        'POST /platform/workspaces/<ws>/trial/extend', 'POST /platform/workspaces/<ws>/trial/convert',
    }),
}

# Routes for platform admins only (docs/multi-workspace.md → Control plane): each is also in ADMIN_ONLY (a write)
# or ADMIN_ONLY_READS (a read), and its handler body also calls `require_platform_admin` (shared/platform_admin.py)
# as an unconditional top-level statement, so a plain administrator gets 403 too; the live check follows it.
PLATFORM_GATE = 'require_platform_admin'
PLATFORM_ADMIN_ONLY: dict[str, frozenset[str]] = {
    'users_handler.py': frozenset({'PUT /users/<username>/platform-admin'}),
    'workspaces_handler.py': frozenset({
        'POST /platform/workspaces', 'GET /platform/workspaces', 'POST /platform/workspaces/<ws>/delete/cancel',
        'POST /platform/workspaces/<ws>/delete/resume', 'GET /platform/costs',
        # (8.00.00, G110) a workspace's delete job, read by a platform admin once the workspace answers its one 404.
        'GET /platform/workspaces/<ws>/delete',
        'POST /platform/workspaces/<ws>/trial/extend', 'POST /platform/workspaces/<ws>/trial/convert',
    }),
    # What every workspace of the deployment shares (docs/multi-workspace.md, "Per-workspace configuration"): the
    # start theme (decision 7) and the alarms on the deployment's own Lambdas.
    'appearance_routes.py': frozenset({'PUT /settings/appearance'}),
    'logs_handler.py': frozenset({
        'PUT /logs/alerts', 'POST /logs/alerts/recipients', 'POST /logs/alerts/recipients/remove',
    }),
}
#: The methods whose routes the platform-gate checks read: the writes and the reads.
PLATFORM_GATED_METHODS = MUTATING_METHODS | {'get'}

# Routes for a workspace's admins (docs/multi-workspace.md → Roles and Request flow, the workspace dimension): the
# caller's role in the workspace X-Workspace-Id names, a member admin or an entered platform admin, never the
# deployment's `admins` group. Their handler body calls `require_workspace_admin` (shared/workspace.py) as an
# unconditional top-level statement, after resolving the workspace.
WORKSPACE_GATE = 'require_workspace_admin'
WORKSPACE_ADMIN_ONLY: dict[str, frozenset[str]] = {
    'workspaces_handler.py': frozenset({
        'POST /me/workspaces/current/members', 'PUT /me/workspaces/current/members/<sub>',
        # The workspace's plugins, within the deployment's ceiling (shared/workspace_plugin_settings.py).
        'PUT /me/workspaces/current/plugins/<plugin_id>',
        # The workspace's export (docs/multi-workspace.md, "Export and delete"): start it, and sign a 15-minute
        # download link of a completed one (an audited read of the whole workspace's data).
        'POST /me/workspaces/current/export', 'POST /me/workspaces/current/export/link',
        # Its hard delete (decision 17): the slug typed, a basis, audited.
        'POST /me/workspaces/current/delete',
        # Its rename (7.40.00, shared/workspace_rename.py): the name only, the slug stays; audited.
        'PUT /me/workspaces/current',
    }),
}
# Reads for a workspace's admins only, gated like the writes above: the status of the export of the whole
# workspace's data.
WORKSPACE_ADMIN_ONLY_READS: dict[str, frozenset[str]] = {
    'workspaces_handler.py': frozenset({'GET /me/workspaces/current/export'}),
}


@dataclass(frozen=True)
class OpenGroup:
    """Routes of one handler that are open for one recorded reason."""

    reason: str
    handler: str
    routes: frozenset[str]


def _open(reason: str, handler: str, *routes: str) -> OpenGroup:
    return OpenGroup(reason, handler, frozenset(routes))


OPEN_BY_DECISION: tuple[OpenGroup, ...] = (
    _open('stateless: validates a posted workflow definition, reads and writes nothing',
          'agents_handler.py', 'POST /workflows/validate'),
    _open("plans (docs/assistant-plan-mode.md): the caller's own plan — any signed-in user approves one; "
          'cancel and removing a finished one from the list are the approver or an admin, '
          'resolving a paused step the approver only (owner checks in the handler)',
          'agents_handler.py', 'POST /agents/plans', 'POST /agents/plans/<plan_id>/cancel',
          'DELETE /agents/plans/<plan_id>',
          'POST /agents/plans/<plan_id>/steps/<step_id>/approve',
          'POST /agents/plans/<plan_id>/steps/<step_id>/decline'),
    _open('voting sessions: any signed-in facilitator opens/closes one; submit is the public anonymous ballot',
          'ballots_handler.py', 'POST /voting-sessions', 'POST /voting-sessions/<session_id>/close',
          'POST /voting-sessions/<session_id>/submit'),
    _open("caller's own data: conversations live in the caller's USER#{sub} partition",
          'chat_handler.py', 'POST /chat/conversations/<conversation_id>',
          'PUT /chat/conversations/<conversation_id>/title',
          'DELETE /chat/conversations/<conversation_id>',
          'POST /chat/conversations/<conversation_id>/cancel'),
    _open("feedback edit: limited to the caller's category scope (shared/category_access.py); with X-Workspace-Id "
          "to the workspace's editors and admins (WORKSPACE_SCOPED below)",
          'feedback_edit_handler.py', 'PUT /feedback/<feedback_id>/category',
          'PUT /feedback/<feedback_id>/dimensions'),
    _open('participants: every signed-in app user manages lists and people (engagement brief, 5.33)',
          'participants_routes.py', 'POST /participants/lists', 'PUT /participants/lists/<list_id>',
          'POST /participants/lists/<list_id>/members', 'POST /participants/people'),
    _open('participant project links and project asks: edit on the project (shared/project_access.py)',
          'participants_ask_routes.py', 'POST /participants/projects/<project_id>',
          'DELETE /participants/projects/<project_id>/lists/<list_id>',
          'DELETE /participants/projects/<project_id>/people/<person_id>', 'POST /participants/asks'),
    _open('public one-click unsubscribe (RFC 8058): a token from the email, always 200 (throttled)',
          'participants_ask_routes.py', 'POST /unsubscribe'),
    _open("an ask's cancel and delete: its sender or an administrator (participants_ask_routes.py `_own_ask`); "
          'anyone else is answered as for an unknown ask',
          'participants_ask_routes.py', 'POST /participants/asks/<ask_id>/cancel', 'DELETE /participants/asks/<ask_id>'),
    _open('feedback boards: any user of a board files requests and +1s (no moderation by design); '
          'edits are the owner or an admin',
          'feature_requests_routes.py', 'POST /feature-requests', 'PUT /feature-requests/<request_id>',
          'POST /feature-requests/<request_id>/supports',
          'PUT /feature-requests/<request_id>/supports/<support_id>',
          'DELETE /feature-requests/<request_id>/supports/<support_id>'),
    _open("feedback forms (8.00.00, W7e, the owner's decision): any signed-in user creates a form and is its creator; "
          "only the deployment's admins (acting as themselves) or the form's creator change or delete it (checked in "
          "the handler: _may_edit_form, _admin_or_creator, each a 403 'form_admin_or_creator'); with X-Workspace-Id "
          "the workspace's editors and admins create and change, its admins or the form's creator delete "
          '(WORKSPACE_SCOPED below; test_feedback_form_access.py)',
          'feedback_form_handler.py', 'POST /feedback-forms', 'PUT /feedback-forms/<form_id>',
          'DELETE /feedback-forms/<form_id>'),
    _open("public widget route: the embeddable form posts from the customer site (throttled); a workspace's form by "
          'its lookup row (PUBLIC_BY_LOOKUP below)',
          'feedback_form_handler.py', 'POST /feedback-forms/<form_id>/submit'),
    _open("public widget route (7.55.00's AI review, round 2): the embeddable form's funnel beacons, on their own "
          'throttle so they never spend the submit limit; counts only, the same form checks and lookup as submit',
          'feedback_form_handler.py', 'POST /feedback-forms/<form_id>/events'),
    _open('AI form drafts (7.55.00, owner decision D12: not gated by the way of working; owner decision 2026-11-18: '
          'any signed-in workspace editor may draft): whoever manages forms (with '
          "X-Workspace-Id the workspace's editors and admins), 20 per person per hour; nothing is saved (served by the "
          'settings API, beside its assist twin, since the AI review\'s round 1)',
          'forms_v2_draft_routes.py', 'POST /settings/form-drafts'),
    _open("a form report's AI summary (7.63.00, owner decision: AI help on what the person already read): gated as "
          "Results, whoever manages forms (with X-Workspace-Id the workspace's editors and admins) and only a form of "
          'that scope, 20 per person per hour; it summarizes the answers the browser sends and stores labels and '
          'ids only (served by the settings API, beside its assist twin, as the drafts are)',
          'forms_report_routes.py', 'POST /settings/form-reports'),
    _open("a form's test responses (7.55.00, owner decision 2026-11-18): kept until an admin (of the workspace, else of "
          "the deployment) or the form's creator deletes them, anyone else a 403 (checked in the handler: "
          '_admin_or_creator, after the workspace write check)',
          'feedback_form_handler.py', 'DELETE /feedback-forms/<form_id>/responses'),
    _open("caller's own data: a user mints and revokes only their own global MCP tokens",
          'mcp_tokens_handler.py', 'POST /connect/tokens', 'DELETE /connect/tokens/<token_id>'),
    _open("caller's own data: a person approves an MCP OAuth sign-in for themselves (grant keyed by their own "
          'Cognito sub, never admin, pin checked for view) and revokes only their own grants',
          'mcp_oauth_consent_routes.py', 'POST /connect/oauth/consent', 'DELETE /connect/oauth/grants/<grant_id>'),
    _open('public OAuth facade (docs/mcp.md "OAuth sign-in"): an MCP client has no credential yet; register stores '
          'nothing, token/revoke forward to Cognito and only record chains of consented grants (throttled)',
          'mcp_oauth_routes.py', 'POST /oauth/register', 'POST /oauth/token', 'POST /oauth/revoke'),
    _open('memory: personal = own, company = admin or memory reviewer, enforced by memory_policy',
          'memory_handler.py', 'POST /memory', 'PUT /memory/<memory_id>', 'POST /memory/<memory_id>/confirm',
          'POST /memory/<memory_id>/forget', 'POST /memory/<memory_id>/restore', 'POST /memory/merge',
          'POST /memory/review/<memory_id>/resolve', 'POST /memory/imports', 'POST /memory/retrieve'),
    _open('projects: per-project view/edit/manage access in shared/project_access.py (middleware); AI writing '
          "of PR/FAQs / PRDs also follows the person's way of working (shared/ai_writing.py)",
          'projects_handler.py',
          'POST /projects', 'PUT /projects/<project_id>', 'DELETE /projects/<project_id>',
          'POST /projects/<project_id>/chat-context', 'PUT /projects/<project_id>/visibility',
          'POST /projects/<project_id>/documents/<document_id>/quote-check',
          'POST /projects/<project_id>/documents/quote-check',
          'POST /projects/<project_id>/members', 'PUT /projects/<project_id>/members/<member_sub>',
          'DELETE /projects/<project_id>/members/<member_sub>', 'POST /projects/<project_id>/owner',
          'POST /projects/<project_id>/personas/import',
          'PUT /projects/<project_id>/personas/<persona_id>', 'DELETE /projects/<project_id>/personas/<persona_id>',
          'PUT /projects/<project_id>/personas/<persona_id>/protection',
          'POST /projects/<project_id>/personas/<persona_id>/notes',
          'POST /projects/<project_id>/personas/<persona_id>/regenerate-avatar',
          'POST /projects/<project_id>/personas/generate', 'POST /projects/<project_id>/research',
          'POST /projects/<project_id>/feedback-preview',
          'POST /projects/<project_id>/document', 'POST /projects/<project_id>/documents',
          'POST /projects/<project_id>/documents/merge', 'PUT /projects/<project_id>/documents/<document_id>',
          'POST /projects/<project_id>/documents/<document_id>/versions/<version_id>/restore',
          'DELETE /projects/<project_id>/documents/<document_id>',
          'POST /projects/<project_id>/documents/<document_id>/duplicate',
          'DELETE /projects/<project_id>/jobs/<job_id>', 'PUT /projects/<project_id>/product-context',
          'POST /projects/<project_id>/product-docs/upload-url', 'DELETE /projects/<project_id>/product-docs/<doc_id>',
          'POST /projects/<project_id>/prfaq-autofill', 'POST /projects/<project_id>/research/suggest-questions',
          'POST /projects/<project_id>/documents/suggest-brief',
          'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/replies',
          'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/resolve',
          'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/reopen',
          'POST /projects/<project_id>/prototypes/<document_id>/pins/addressed',
          'POST /projects/<project_id>/prototypes/<document_id>/pins/resolve',
          'POST /projects/<project_id>/prototypes/<document_id>/drafts',
          'POST /projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>/apply',
          'DELETE /projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>',
          'PUT /projects/<project_id>/prototypes/<document_id>/walkthrough',
          'POST /projects/<project_id>/prototypes/<document_id>/walkthrough/draft',
          'POST /projects/<project_id>/build-prototype', 'POST /projects/<project_id>/product-report',
          'POST /projects/<project_id>/decisions', 'PUT /projects/<project_id>/decisions/<document_id>',
          'POST /projects/<project_id>/decisions/<document_id>/pursue',
          'POST /projects/<project_id>/documents/<document_id>/persona-review',
          'POST /projects/<project_id>/documents/<document_id>/revise-from-comments'),
    _open('document comments and review links: per-project access (view comments, edit links), docs/document-review.md',
          'document_review_routes.py',
          'POST /projects/<project_id>/documents/<document_id>/comments',
          'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/replies',
          'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/resolve',
          'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/reopen',
          'POST /projects/<project_id>/documents/<document_id>/comments/addressed',
          'DELETE /projects/<project_id>/documents/<document_id>/comments/<comment_id>',
          'POST /projects/<project_id>/documents/<document_id>/share',
          'DELETE /projects/<project_id>/documents/<document_id>/share'),
    _open("a persona's evidence (7.64.00 focus groups, shared/persona_grounding_routes.py): per-project access, the "
          'pack a read at view (a POST for its body), the refresh an edit; every review read as the caller, by their '
          'category and source access',
          'persona_grounding_routes.py', 'POST /projects/<project_id>/personas/evidence-pack',
          'POST /projects/<project_id>/personas/<persona_id>/evidence/refresh'),
    _open('the Validate step (7.68.00, shared/project_validation_routes.py): per-project access, edit for every route '
          '(its results quote testers); real answers read as the caller, by their category and source access',
          'project_validation_routes.py', 'POST /projects/<project_id>/validation/criteria',
          'PUT /projects/<project_id>/validation/criteria', 'POST /projects/<project_id>/validation/plan',
          'POST /projects/<project_id>/validation/synthetic', 'PUT /projects/<project_id>/validation/form',
          'POST /projects/<project_id>/validation/report'),
    _open('a voice session with a project persona (7.69.00, owner decision; on by default in the voice Regions, '
          '-c voicePersonas=false leaves it out; '
          'shared/voice_session_routes.py): edit on the project, a person acting for themselves (never an MCP '
          "credential or an agent), consent, the month's minutes, 3 starts a minute and 5 sessions a day per person; "
          'End by its starter or an admin; the month\'s usage is require_admin_caller',
          'voice_session_routes.py', 'POST /projects/<project_id>/personas/<persona_id>/voice-sessions',
          'POST /projects/<project_id>/personas/<persona_id>/voice-sessions/<session_id>/end'),
    _open('the Product tab\'s sources (7.104.00, shared/product_source_routes.py): per-project access, edit for every '
          'route (a viewer reads them only); a link is public https only, at most 20 sources (10 links) a project and '
          '30 link reads a day; typed answers redacted before they are saved',
          'product_source_routes.py', 'POST /projects/<project_id>/product-docs/<doc_id>/uploaded',
          'POST /projects/<project_id>/product-docs/urls', 'POST /projects/<project_id>/product-docs/<doc_id>/refresh',
          'POST /projects/<project_id>/product-docs/answers'),
    _open("the Product tab's extract and proposals (7.104.00, shared/product_proposal_routes.py): edit on the project "
          'for each; an extract is limited (one at a time, 1 a minute and 10 a day per project, 20 a day per person); '
          'an autonomous caller never replaces a value a person typed',
          'product_proposal_routes.py', 'POST /projects/<project_id>/product-extract',
          'POST /projects/<project_id>/product-proposals/<proposal_id>/accept',
          'POST /projects/<project_id>/product-proposals/<proposal_id>/dismiss'),
    _open('a voice interview about the project\'s product (7.104.00, the same flag and checks as a persona\'s, '
          'shared/voice_session_routes.py): edit on the project, a person acting for themselves, consent, the same '
          'minutes, starts a minute and sessions a day; End by its starter or an admin; its transcript becomes a '
          'product source',
          'voice_session_routes.py', 'POST /projects/<project_id>/product-interview/voice-sessions',
          'POST /projects/<project_id>/product-interview/voice-sessions/<session_id>/end'),
    _open('copy personas into a project: edit on the target project, and the source is the library or a '
          'project the caller owns or is a member of (since 5.60.00)',
          'persona_copy_routes.py', 'POST /projects/<project_id>/personas/copy'),
    _open("review link reviewers: the link's audience and the verified email decide, rate-limited per day",
          'document_review_routes.py', 'POST /review/<share_id>/comments',
          'POST /review/<share_id>/comments/<comment_id>/replies'),
    _open("prioritization: rows are shared team state over viewable projects; a ballot is the caller's own",
          'projects_handler.py', 'POST /projects/prioritization/rows', 'POST /projects/prioritization/rows/compose',
          'PATCH /projects/prioritization/rows/<row_id>',
          'PUT /projects/prioritization/rows/<row_id>/lineage-ack', 'PUT /projects/prioritization',
          'PATCH /projects/prioritization'),
    _open('the Documents Library (7.62.00, owner decision: workspace scope; docs/documents-library.md): with '
          "X-Workspace-Id the workspace's editors and admins upload, edit and retry, without it every signed-in user "
          "(the deployment's library); a delete is an admin's or the uploader's (_may_delete, never a delegated "
          'credential); the context POST only reads, for every member',
          'library_routes.py', 'POST /projects/library', 'PUT /projects/library/<item_id>',
          'DELETE /projects/library/<item_id>', 'POST /projects/library/<item_id>/uploaded',
          'POST /projects/library/<item_id>/retry', 'POST /projects/library/context'),
    _open("resolved problems: the workspace's shared state, every editor or admin of it marks a problem resolved "
          "(without a workspace, the deployment's, every signed-in user, as before)",
          'settings_handler.py', 'PUT /settings/resolved-problems'),
    _open("caller's own data: personal context and onboarding preference, self only",
          'settings_handler.py', 'PUT /settings/my-context', 'PUT /settings/my-onboarding'),
    _open("caller's own morning brief: preferences, refresh (deliberately uncapped) and card states, self only",
          'settings_handler.py', 'PUT /settings/my-briefing', 'POST /settings/my-briefing/refresh',
          'PUT /settings/my-briefing/cards'),
    _open("caller's own agent decision email opt-in (G258), self only, never a delegated caller; who is mailed is "
          "decided at each send by the decision card's rule (the scope's admins, else the agent's owner)",
          'agent_decision_mail_routes.py', 'PUT /settings/my-decision-email'),
    _open('leaving a workspace (docs/multi-workspace.md → Invites): any member removes themselves; removing anyone '
          'else calls require_workspace_admin first, and the last admin is refused either way',
          'workspaces_handler.py', 'DELETE /me/workspaces/current/members/<sub>'),
)


# ── The structural classifier ────────────────────────────────────────────────

def _called_name(node: ast.AST | None) -> str | None:
    """`f` for `f(...)` or `x.f(...)`, else None."""
    if not isinstance(node, ast.Call):
        return None
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def _top_level_calls(fn: ast.FunctionDef) -> set[str]:
    """Names called by an unconditional top-level statement of *fn* (`f(...)`, `x = f(...)`, `return f(...)`)."""
    names = set()
    for stmt in fn.body:
        name = _called_name(stmt.value) if isinstance(stmt, _VALUE_STATEMENTS) else None
        if name:
            names.add(name)
    return names


def _tests_is_admin(test: ast.expr) -> bool:
    return any(isinstance(n, ast.Attribute) and n.attr == 'is_admin' for n in ast.walk(test))


def _raises_authorization_error(body: list[ast.stmt]) -> bool:
    return any(isinstance(s, ast.Raise) and _called_name(s.exc) == 'AuthorizationError' for s in body)


def _is_admin_check(fn: ast.FunctionDef) -> bool:
    """A top-level `if <...is_admin...>: raise AuthorizationError(...)` in *fn*."""
    return any(isinstance(s, ast.If) and _tests_is_admin(s.test) and _raises_authorization_error(s.body)
               for s in fn.body)


def _module_functions(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    return {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}


def gate_functions(tree: ast.Module) -> set[str]:
    """`require_admin` plus every module function that unconditionally reaches it or is an admin check."""
    functions = _module_functions(tree)
    gates = set(GATE_PRIMITIVES) | {name for name, fn in functions.items() if _is_admin_check(fn)}
    changed = True
    while changed:
        changed = False
        for name, fn in functions.items():
            if name not in gates and _top_level_calls(fn) & gates:
                gates.add(name)
                changed = True
    return gates


def _middlewares(tree: ast.Module) -> set[str]:
    """Names passed to a module-level `app.use(middlewares=[...])`."""
    names = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and _called_name(stmt.value) == 'use':
            for keyword in stmt.value.keywords:
                if keyword.arg == 'middlewares' and isinstance(keyword.value, ast.List | ast.Tuple):
                    names |= {e.id for e in keyword.value.elts if isinstance(e, ast.Name)}
    return names


def _route_keys(fn: ast.FunctionDef, methods: frozenset[str]) -> list[str]:
    """`"METHOD /path"` for every `@app.<method in *methods*>("<path>")` decorator on *fn*."""
    keys = []
    for decorator in fn.decorator_list:
        if not (isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)):
            continue
        receiver, method = decorator.func.value, decorator.func.attr
        if not (isinstance(receiver, ast.Name) and receiver.id == 'app' and method in methods):
            continue
        if decorator.args and isinstance(decorator.args[0], ast.Constant) and isinstance(decorator.args[0].value, str):
            keys.append(f'{method.upper()} {decorator.args[0].value}')
    return keys


def routes_with_gates(source: str, methods: frozenset[str]) -> dict[str, bool]:
    """Every `@app.<method in *methods*>` route in *source* -> whether it is structurally admin-gated."""
    tree = ast.parse(source)
    gates = gate_functions(tree)
    module_gated = bool(_middlewares(tree) & gates)
    routes: dict[str, bool] = {}
    for fn in _module_functions(tree).values():
        gated = module_gated or bool(_top_level_calls(fn) & gates)
        for key in _route_keys(fn, methods):
            routes[key] = gated
    return routes


def mutating_routes(source: str) -> dict[str, bool]:
    """Every mutating route in *source* -> whether it is structurally admin-gated."""
    return routes_with_gates(source, MUTATING_METHODS)


def _handler_files() -> list[Path]:
    return sorted(API_DIR.glob('*_handler.py'))


def _router_files() -> list[Path]:
    """Powertools routers a handler includes (``app = Router()``), kept in ``shared/`` because an
    API bundle ships ``api/<handler>.py`` + ``shared/`` only (test_api_bundle_imports.py)."""
    return sorted(SHARED_DIR.glob('*_routes.py'))


@cache
def _inventory() -> dict[tuple[str, str], bool]:
    """(handler or router file, "METHOD /path") -> gated, over every handler and router in the repo."""
    return {
        (path.name, key): gated
        for path in [*_handler_files(), *_router_files()]
        for key, gated in mutating_routes(path.read_text(encoding='utf-8')).items()
    }


def _admin_keys() -> set[tuple[str, str]]:
    return {(handler, route) for handler, routes in ADMIN_ONLY.items() for route in routes}


def _open_keys() -> Counter[tuple[str, str]]:
    return Counter((group.handler, route) for group in OPEN_BY_DECISION for route in group.routes)


def _workspace_admin_keys() -> set[tuple[str, str]]:
    return {(handler, route) for handler, routes in WORKSPACE_ADMIN_ONLY.items() for route in routes}


# ── The inventory ────────────────────────────────────────────────────────────

def test_the_inventory_finds_the_routes_it_is_about():
    inventory = _inventory()
    assert ('settings_handler.py', 'PUT /settings/brand') in inventory
    assert ('settings_handler.py', 'POST /settings/categories/generate') in inventory
    # Routers included by a handler are read too (shared/*_routes.py).
    assert ('participants_routes.py', 'PUT /participants/settings') in inventory
    assert ('feature_requests_routes.py', 'POST /feature-requests/<request_id>/promote') in inventory
    assert len(inventory) > 100


def test_every_mutating_route_is_classified():
    classified = _admin_keys() | set(_open_keys()) | _workspace_admin_keys()
    unclassified = sorted(key for key in _inventory() if key not in classified)
    assert not unclassified, (
        'Unclassified mutating route(s): '
        + ', '.join(f'{handler} {route}' for handler, route in unclassified)
        + '. Classify each one in lambda/api/test/test_route_admin_gates.py: add it to ADMIN_ONLY and call '
        '`require_admin(app.current_event.raw_event)` first in its handler, or to WORKSPACE_ADMIN_ONLY with '
        '`require_workspace_admin(context)`, or add it to OPEN_BY_DECISION '
        'with a one-line reason recording who decided it may stay open.'
    )


def test_no_route_is_in_both_tables_or_listed_twice():
    open_keys = _open_keys()
    assert sorted(_admin_keys() & set(open_keys)) == []
    assert sorted(_workspace_admin_keys() & (_admin_keys() | set(open_keys))) == []
    assert sorted(key for key, count in open_keys.items() if count > 1) == []


def test_every_admin_only_route_carries_its_gate():
    inventory = _inventory()
    ungated = sorted(key for key in _admin_keys() if inventory.get(key) is False)
    assert not ungated, f'ADMIN_ONLY route(s) lost their admin gate: {ungated}'


def test_no_open_by_decision_route_carries_an_admin_gate():
    inventory = _inventory()
    gated = sorted(key for key in _open_keys() if inventory.get(key) is True)
    assert not gated, f'Gated route(s) listed as OPEN_BY_DECISION; move them to ADMIN_ONLY: {gated}'


def _platform_gated(source: str) -> dict[str, bool]:
    """Every mutating or read route in *source* -> whether its body calls `require_platform_admin` unconditionally."""
    functions = _module_functions(ast.parse(source))
    return {key: PLATFORM_GATE in _top_level_calls(fn)
            for fn in functions.values() for key in _route_keys(fn, PLATFORM_GATED_METHODS)}


def _route_file(name: str) -> Path:
    """A handler (lambda/api/) or a router it includes (lambda/shared/*_routes.py)."""
    return API_DIR / name if (API_DIR / name).exists() else SHARED_DIR / name


@pytest.mark.parametrize(('handler', 'route'), sorted(
    (handler, route) for handler, routes in PLATFORM_ADMIN_ONLY.items() for route in routes))
def test_every_platform_admin_route_is_admin_only_and_carries_the_platform_gate(handler, route):
    assert route in ADMIN_ONLY.get(handler, frozenset()) | ADMIN_ONLY_READS.get(handler, frozenset())
    assert _platform_gated(_route_file(handler).read_text(encoding='utf-8')).get(route) is True, (
        f'{handler} {route} is missing or lost its require_platform_admin gate')


def test_only_the_listed_routes_carry_the_platform_gate():
    gated = {(path.name, key) for path in [*_handler_files(), *_router_files()]
             for key, has in _platform_gated(path.read_text(encoding='utf-8')).items() if has}
    assert gated == {(handler, route) for handler, routes in PLATFORM_ADMIN_ONLY.items() for route in routes}


def test_the_platform_gate_raises_authorization_error():
    functions = _module_functions(ast.parse((SHARED_DIR / 'platform_admin.py').read_text(encoding='utf-8')))
    assert any(isinstance(stmt, ast.If) and _raises_authorization_error(stmt.body)
               for stmt in functions[PLATFORM_GATE].body)


@pytest.mark.parametrize(('handler', 'route'), [
    ('users_handler.py', 'PUT /users/<username>/platform-admin'),
    ('workspaces_handler.py', 'POST /platform/workspaces'),
    ('workspaces_handler.py', 'GET /platform/workspaces'),
    ('workspaces_handler.py', 'POST /platform/workspaces/<ws>/delete/cancel'),
    ('workspaces_handler.py', 'POST /platform/workspaces/<ws>/delete/resume'),
    ('workspaces_handler.py', 'GET /platform/workspaces/<ws>/delete'),
    ('workspaces_handler.py', 'GET /platform/costs'),
    ('workspaces_handler.py', 'POST /platform/workspaces/<ws>/trial/extend'),
    ('workspaces_handler.py', 'POST /platform/workspaces/<ws>/trial/convert'),
])
def test_removing_the_platform_gate_is_detected(handler, route):
    tree = ast.parse((API_DIR / handler).read_text(encoding='utf-8'))
    for fn in _module_functions(tree).values():
        fn.body = [s for s in fn.body if not (isinstance(s, ast.Expr) and _called_name(s.value) == PLATFORM_GATE)]
    assert _platform_gated(ast.unparse(tree))[route] is False


# The live check follows the token gate on every platform route of the workspaces API (shared/platform_admin_gate.py,
# since 6.18.00 the same one the deployment-wide writes run): the token alone would let a revoked or disabled
# platform admin through until it expires.
LIVE_PLATFORM_GATE = 'require_live_platform_admin'


@pytest.mark.parametrize('route', sorted(PLATFORM_ADMIN_ONLY['workspaces_handler.py']))
def test_every_workspaces_platform_route_runs_the_live_check(route):
    functions = _module_functions(ast.parse((API_DIR / 'workspaces_handler.py').read_text(encoding='utf-8')))
    [fn] = [fn for fn in functions.values() if route in _route_keys(fn, PLATFORM_GATED_METHODS)]
    assert LIVE_PLATFORM_GATE in _top_level_calls(fn)


# (8.00.00, review retention-06 #1) A deployment-wide write that becomes a platform admin's once the deployment has
# any workspace: its route calls the module's writer gate unconditionally, and that gate, under the listing's answer,
# calls the token gate and then the live check (before any workspace the deployment's `admins`, as before).
ONCE_WORKSPACES_PLATFORM_ADMIN = {
    'retention_windows_routes.py': ('PUT /settings/retention-windows', 'require_window_writer', 'any_workspace'),
}


@pytest.mark.parametrize(('handler', 'route', 'gate', 'condition'), sorted(
    (handler, *entry) for handler, entry in ONCE_WORKSPACES_PLATFORM_ADMIN.items()))
def test_a_once_workspaces_platform_write_calls_both_platform_checks_under_the_listing(handler, route, gate,
                                                                                       condition):
    functions = _module_functions(ast.parse(_route_file(handler).read_text(encoding='utf-8')))
    [fn] = [fn for fn in functions.values() if route in _route_keys(fn, PLATFORM_GATED_METHODS)]
    assert gate in _top_level_calls(fn)
    assert route in ADMIN_ONLY[handler]
    [guarded] = [stmt for stmt in functions[gate].body if isinstance(stmt, ast.If)]
    assert _called_name(guarded.test) == condition
    assert [_called_name(getattr(stmt, 'value', None)) for stmt in guarded.body] == [
        PLATFORM_GATE, LIVE_PLATFORM_GATE]


# The deployment-wide writes run the shared live check (shared/platform_admin_gate.py) after the token gate.
SHARED_LIVE_PLATFORM_GATE = 'require_live_platform_admin'
DEPLOYMENT_WIDE_WRITES = ('appearance_routes.py', 'logs_handler.py')


@pytest.mark.parametrize(('handler', 'route'), sorted(
    (handler, route) for handler in DEPLOYMENT_WIDE_WRITES for route in PLATFORM_ADMIN_ONLY[handler]))
def test_every_deployment_wide_write_runs_the_live_check(handler, route):
    functions = _module_functions(ast.parse(_route_file(handler).read_text(encoding='utf-8')))
    [fn] = [fn for fn in functions.values() if route in _route_keys(fn, PLATFORM_GATED_METHODS)]
    assert SHARED_LIVE_PLATFORM_GATE in _top_level_calls(fn)
# (What the shared live check refuses is pinned by lambda/shared/test/test_platform_admin_gate.py.)


def _workspace_gated(source: str) -> dict[str, bool]:
    """Every mutating or read route in *source* -> whether its body calls `require_workspace_admin` unconditionally."""
    functions = _module_functions(ast.parse(source))
    return {key: WORKSPACE_GATE in _top_level_calls(fn)
            for fn in functions.values() for key in _route_keys(fn, PLATFORM_GATED_METHODS)}


def _workspace_admin_read_keys() -> set[tuple[str, str]]:
    return {(handler, route) for handler, routes in WORKSPACE_ADMIN_ONLY_READS.items() for route in routes}


@pytest.mark.parametrize(('handler', 'route'), sorted(_workspace_admin_keys() | _workspace_admin_read_keys()))
def test_every_workspace_admin_route_carries_the_workspace_gate(handler, route):
    assert _workspace_gated((API_DIR / handler).read_text(encoding='utf-8')).get(route) is True, (
        f'{handler} {route} is missing or lost its require_workspace_admin gate')


def test_only_the_listed_routes_carry_the_workspace_gate_unconditionally():
    gated = {(path.name, key) for path in _handler_files()
             for key, has in _workspace_gated(path.read_text(encoding='utf-8')).items() if has}
    assert gated == _workspace_admin_keys() | _workspace_admin_read_keys()


def test_every_workspace_admin_read_is_a_read():
    assert all(route.startswith('GET ') for _handler, route in _workspace_admin_read_keys())


def test_the_workspace_gate_raises_authorization_error():
    functions = _module_functions(ast.parse((SHARED_DIR / 'workspace.py').read_text(encoding='utf-8')))
    assert any(isinstance(stmt, ast.If) and _raises_authorization_error(stmt.body)
               for stmt in functions[WORKSPACE_GATE].body)


@pytest.mark.parametrize('route', sorted(WORKSPACE_ADMIN_ONLY['workspaces_handler.py']
                                         | WORKSPACE_ADMIN_ONLY_READS['workspaces_handler.py']))
def test_removing_the_workspace_gate_is_detected(route):
    tree = ast.parse((API_DIR / 'workspaces_handler.py').read_text(encoding='utf-8'))
    for fn in _module_functions(tree).values():
        fn.body = [s for s in fn.body if not (isinstance(s, ast.Expr) and _called_name(s.value) == WORKSPACE_GATE)]
    assert _workspace_gated(ast.unparse(tree))[route] is False


# ── The data path's workspace dimension (docs/multi-workspace.md → Request flow, phase 2) ─────────────────────
# Routes that serve both paths: with X-Workspace-Id they act in that workspace (shared/workspace_request.py
# `RequestWorkspace`: the one 404 for a non-member, a platform admin's entry live-checked and audited) and read and
# write only its partitions; without it, deployment-wide as before. Every route of a module that resolves a request's
# workspace is listed (so a new route there is classified), and each resolves it before it reads: the metrics API in
# a resolver middleware that runs before every route, the feedback edits as an unconditional top-level call.
WORKSPACE_RESOLVER = 'RequestWorkspace'
WORKSPACE_SCOPED: dict[str, frozenset[str]] = {
    # Reads: any member (Roles: a viewer reads the workspace's feedback and dashboards).
    'metrics_handler.py': frozenset({
        'GET /feedback', 'GET /feedback/urgent', 'GET /feedback/entities', 'GET /feedback/search',
        'GET /feedback/problems', 'GET /feedback/access', 'GET /feedback/catalogue', 'GET /feedback/<feedback_id>',
        'GET /feedback/<feedback_id>/similar', 'GET /metrics/summary', 'GET /metrics/sentiment',
        'GET /metrics/categories', 'GET /metrics/sources', 'GET /metrics/personas', 'GET /metrics/dimensions',
        'GET /metrics/data-quality', 'GET /metrics/github', 'GET /metrics/release-watch',
    }),
    # Writes: the workspace's editors and admins (a viewer 403), the category scope as before.
    'feedback_edit_handler.py': frozenset({
        'PUT /feedback/<feedback_id>/category', 'PUT /feedback/<feedback_id>/dimensions',
    }),
    # The operator routes that start and watch ingestion: in a workspace the ADMIN_ONLY ones need the caller's admin
    # role there (`require_request_admin`, test below), the reads any member; credentials and app connectors in the
    # workspace's own secret, Run now with the resolved workspace on the payload, run rows and breaker rows its own.
    'integrations_handler.py': frozenset({
        'GET /integrations/status', 'GET /integrations/<source>/credentials', 'PUT /integrations/<source>/credentials',
        'GET /integrations/<source>/apps', 'POST /integrations/<source>/apps',
        'DELETE /integrations/<source>/apps/<app_id>', 'POST /sources/<source>/run', 'GET /sources/status',
        'POST /sources/<source>/reset',
        # The web_reviews plugin's learned methods (7.44.00): its own WS#{ws}#WEB_REVIEWS#METHODS records, listed for
        # any member and one site's cleared by its admins.
        'GET /integrations/<source>/methods', 'DELETE /integrations/<source>/methods/<domain>',
        # Refused in a workspace (WORKSPACE_REFUSED): the schedule rule serves every workspace.
        'PUT /sources/<source>/enable', 'PUT /sources/<source>/disable',
    }),
    'scrapers_handler.py': frozenset({
        'GET /scrapers', 'POST /scrapers', 'DELETE /scrapers/<scraper_id>', 'GET /scrapers/connectors',
        'GET /scrapers/templates', 'POST /scrapers/<scraper_id>/run', 'GET /scrapers/<scraper_id>/status',
        'POST /scrapers/analyze-url', 'GET /scrapers/jobs/<job_id>',
        # The workspace's learned review-site methods (7.44.00), any member: the AI assistant's read of them.
        'GET /scrapers/review-methods',
    }),
    # The signed-in form routes: any member reads; create, update and delete are for the workspace's editors and
    # admins (`_request_scope(write=True)`, a viewer 403). The module's public routes are in PUBLIC_BY_LOOKUP.
    'feedback_form_handler.py': frozenset({
        'GET /feedback-forms', 'GET /feedback-forms/<form_id>', 'POST /feedback-forms', 'PUT /feedback-forms/<form_id>',
        'DELETE /feedback-forms/<form_id>', 'GET /feedback-forms/<form_id>/submissions',
        'GET /feedback-forms/<form_id>/stats',
        # Schema version 2 (7.55.00): the results and responses (editors and admins: `_request_scope(write=True)`
        # though they read), the test link (admins too) and the test responses' delete (admins or the form's creator
        # too). The AI draft and its poll are the settings API's (shared/forms_v2_draft_routes.py).
        'GET /feedback-forms/<form_id>/results', 'GET /feedback-forms/<form_id>/responses',
        'DELETE /feedback-forms/<form_id>/responses', 'POST /feedback-forms/<form_id>/test-link',
        # 7.63.00: the report and the comparison, gated as the results (and the report's AI summary, on the settings
        # API: shared/forms_report_routes.py).
        'GET /feedback-forms/<form_id>/report', 'GET /feedback-forms/<form_id>/compare',
        # 7.67.00: an imported form's rows, its admins (ADMIN_ONLY).
        'POST /feedback-forms/<form_id>/import',
        # 8.00.00: a form's daily response cap, its admins (ADMIN_ONLY).
        'POST /feedback-forms/<form_id>/daily-limit',
    }),
    # The manual import (7.67.00): every route imports into the request's workspace, its admins only (ADMIN_ONLY and
    # ADMIN_ONLY_READS, the two-path gate first), raw copies under the workspace's bronze root, each queued message
    # stamped with its workspace, its runs in the workspace's import-run partitions.
    'manual_import_handler.py': frozenset({
        'POST /scrapers/manual/parse', 'GET /scrapers/manual/parse/<job_id>', 'POST /scrapers/manual/confirm',
        'POST /scrapers/manual/csv-upload', 'POST /scrapers/manual/json-upload', 'POST /scrapers/manual/detect',
        'GET /scrapers/manual/history', 'GET /scrapers/manual/history/<run_id>',
    }),
    # The S3 import: every route acts in the request's workspace (its files the bucket's ws/{ws}/<source>/<file>,
    # named <source>/<file> on the wire; its reprocess runs WS#{ws}#SOURCE_RUN#s3_import), its admins only (ADMIN_ONLY
    # and TWO_PATH_ADMIN_READS, the two-path gate first); without the header the deployment's, as before.
    's3_import_handler.py': frozenset({
        'GET /s3-import/sources', 'POST /s3-import/sources', 'GET /s3-import/files', 'POST /s3-import/upload-url',
        'DELETE /s3-import/file/<key>', 'POST /s3-import/reprocess', 'GET /s3-import/reprocess/<run_id>',
    }),
    # The Data Explorer: every route acts in the request's workspace (its objects the bucket's ws/{ws}/…, named
    # relative to that root on the wire; its feedback edits in its partitions), its admins only (ADMIN_ONLY and
    # TWO_PATH_ADMIN_READS, the two-path gate first); without the header the deployment's, never a workspace's.
    'data_explorer_handler.py': frozenset({
        'GET /data-explorer/buckets', 'GET /data-explorer/s3', 'GET /data-explorer/s3/preview',
        'PUT /data-explorer/s3', 'PUT /data-explorer/feedback',
    }),
}
#: How each module resolves the workspace before a route reads: a middleware (module-wide: its name and the call
#: its first statement makes, afresh for each request) or a per-route call.
WORKSPACE_FIRST_MIDDLEWARE = {'metrics_handler.py': ('_workspace_first', '_request_context')}
WORKSPACE_FIRST_CALL = {'feedback_edit_handler.py': '_edit_scope', 'feedback_form_handler.py': '_request_scope'}
#: The public routes (no signed-in caller) of a two-path module (docs/multi-workspace.md, "Public and non-user entry
#: points"): each takes its workspace from a stored lookup row through the module's lookup call (an unconditional
#: top-level statement), never from the request: it never resolves X-Workspace-Id (the module's per-route resolver
#: is not called), and the lookup itself never reads a header.
PUBLIC_BY_LOOKUP: dict[str, tuple[str, frozenset[str]]] = {
    'feedback_form_handler.py': ('_public_form', frozenset({
        'GET /feedback-forms/<form_id>/config', 'GET /feedback-forms/<form_id>/iframe',
        'POST /feedback-forms/<form_id>/submit',
        'POST /feedback-forms/<form_id>/events',
    })),
}
#: The writes of a per-route module, which resolve the role from the table and need an editor or admin there.
WORKSPACE_WRITE_CALL = {'feedback_form_handler.py': "_request_scope(write=True)"}
#: The operator modules: one shared implementation (shared/workspace_request.py `ResolvedRoutes`), installed as
#: `_request = ResolvedRoutes(app)` and `app.use(middlewares=[_request.middleware])`; its admin gate is
#: `_request.require_request_admin()`.
SHARED_RESOLVER = 'ResolvedRoutes'
TWO_PATH_MODULES = frozenset({'integrations_handler.py', 'scrapers_handler.py', 'manual_import_handler.py',
                              's3_import_handler.py', 'data_explorer_handler.py'})
#: Routes of a two-path module that a request in a workspace may not use: each calls the module's refusal as an
#: unconditional top-level statement, right after its admin gate.
WORKSPACE_REFUSAL = 'refuse_in_workspace'
WORKSPACE_REFUSED: dict[str, frozenset[str]] = {
    'integrations_handler.py': frozenset({'PUT /sources/<source>/enable', 'PUT /sources/<source>/disable'}),
}
ALL_METHODS = PLATFORM_GATED_METHODS


def _source(handler: str) -> str:
    return (API_DIR / handler).read_text(encoding='utf-8')


def _resolves(source: str) -> bool:
    return f'{WORKSPACE_RESOLVER}(' in source or f'{SHARED_RESOLVER}(' in source


#: Modules that resolve X-Workspace-Id on some routes only (every other route of the module stays deployment-wide and
#: reads no header): the resolver instance, its gate (resolve, then the admin role on the request's path) and the
#: routes. Each listed route's first statement is `context = <gate>(<resolver>, <event>)`, and no other route of the
#: module names the resolver. The erasure routes (shared/erasure_scope.py): in a workspace its admins erase that
#: workspace's items only and see its jobs only.
WORKSPACE_PARTIAL: dict[str, tuple[str, str, frozenset[str]]] = {
    'settings_handler.py': ('_erasure_workspace', ERASURE_GATE, frozenset({
        'POST /settings/erasure', 'GET /settings/erasure', 'POST /settings/erasure/<job_id>/resolve-participants',
        'POST /settings/erasure/agent-memory-lift',
    })),
}


def test_only_the_listed_modules_resolve_a_requests_workspace_for_the_data_path():
    resolving = {path.name for path in _handler_files() if _resolves(path.read_text(encoding='utf-8'))}
    assert resolving == set(WORKSPACE_SCOPED) | set(WORKSPACE_PARTIAL)
    assert not set(WORKSPACE_SCOPED) & set(WORKSPACE_PARTIAL)
    assert set(WORKSPACE_FIRST_MIDDLEWARE) | set(WORKSPACE_FIRST_CALL) | TWO_PATH_MODULES == set(WORKSPACE_SCOPED)


def _first_statement(fn: ast.FunctionDef) -> ast.stmt:
    """The route's first statement past its docstring and its `event = app.current_event.raw_event`."""
    return next(stmt for stmt in fn.body if not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant))
                and not (isinstance(stmt, ast.Assign) and ast.unparse(stmt.value) == 'app.current_event.raw_event'))


@pytest.mark.parametrize(('handler', 'route'), sorted(
    (handler, route) for handler, (_resolver, _gate, routes) in WORKSPACE_PARTIAL.items() for route in routes))
def test_every_partial_route_resolves_and_gates_first(handler, route):
    """The route's first statement resolves the workspace and gates it (before the body is read, so a non-member's
    malformed body still gets the one 404), and the route calls no other admin gate."""
    resolver, gate, _routes = WORKSPACE_PARTIAL[handler]
    fn = _route_function(handler, route)
    first = _first_statement(fn)
    assert isinstance(first, ast.Assign)
    assert isinstance(first.value, ast.Call)
    assert _called_name(first.value) == gate
    assert isinstance(first.value.args[0], ast.Name)
    assert first.value.args[0].id == resolver
    assert [ast.unparse(target) for target in first.targets] == ['context']
    assert not {GATE_PRIMITIVE, WORKSPACE_GATE} & {_called_name(node) for node in ast.walk(fn)}
    assert route in ADMIN_ONLY.get(handler, frozenset()) | ADMIN_ONLY_READS.get(handler, frozenset())


@pytest.mark.parametrize('handler', sorted(WORKSPACE_PARTIAL))
def test_only_the_partial_routes_name_the_resolver(handler):
    resolver, _gate, routes = WORKSPACE_PARTIAL[handler]
    tree = ast.parse(_source(handler))
    naming = {key for fn in _module_functions(tree).values()
              if any(isinstance(node, ast.Name) and node.id == resolver for node in ast.walk(fn))
              for key in _route_keys(fn, ALL_METHODS)}
    assert naming == routes
    # Bound once, at module level, to the shared resolver, members only: a platform admin is never elevated there, so
    # the module writes no entry audit row (its role holds no put in voc-workspaces, shared/erasure_scope.py).
    assigned = [ast.unparse(stmt) for stmt in tree.body if isinstance(stmt, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == resolver for target in stmt.targets)]
    assert assigned == [f'{resolver} = {WORKSPACE_RESOLVER}(confirm_platform_admin=no_platform_admin_entry)']


def test_the_erasure_gate_resolves_afresh_then_checks_each_path():
    """`require_erasure_admin`: the workspace resolved from the table (`fresh=True`) first, then `require_admin` when
    none was named and `require_workspace_admin` otherwise (the classifier above trusts the name; this pins it)."""
    functions = _module_functions(ast.parse((SHARED_DIR / 'erasure_scope.py').read_text(encoding='utf-8')))
    body = [stmt for stmt in functions[ERASURE_GATE].body
            if not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant))]
    resolve, branch = body[0], body[1]
    assert isinstance(resolve, ast.Assign)
    assert ast.unparse(resolve.value) == 'workspace.context(event, fresh=True)'
    assert isinstance(branch, ast.If)
    _assert_gates_each_path(branch)
    # Its live platform-admin check never confirms: a platform admin is never elevated on these routes.
    entry = functions['no_platform_admin_entry'].body[-1]
    assert isinstance(entry, ast.Return)
    assert isinstance(entry.value, ast.Constant)
    assert entry.value.value is False


def _assert_gates_each_path(branch: ast.If) -> None:
    """`if <context> is None: require_admin(…)` `else: require_workspace_admin(…)`: a two-path gate's one branch."""
    assert isinstance(branch.test, ast.Compare)
    assert isinstance(branch.test.ops[0], ast.Is)
    assert [_called_name(s.value) for s in branch.body if isinstance(s, ast.Expr)] == [GATE_PRIMITIVE]
    assert [_called_name(s.value) for s in branch.orelse if isinstance(s, ast.Expr)] == [WORKSPACE_GATE]


@pytest.mark.parametrize('handler', sorted(WORKSPACE_SCOPED))
def test_every_route_of_a_two_path_module_is_workspace_scoped(handler):
    routes = {key for fn in _module_functions(ast.parse(_source(handler))).values()
              for key in _route_keys(fn, ALL_METHODS)}
    public = PUBLIC_BY_LOOKUP.get(handler, ('', frozenset()))[1]
    assert not WORKSPACE_SCOPED[handler] & public
    assert routes == WORKSPACE_SCOPED[handler] | public, 'classify the new route in WORKSPACE_SCOPED or PUBLIC_BY_LOOKUP'


def _route_function(handler: str, route: str) -> ast.FunctionDef:
    [fn] = [fn for fn in _module_functions(ast.parse(_source(handler))).values() if route in _route_keys(fn, ALL_METHODS)]
    return fn


@pytest.mark.parametrize(('handler', 'route'), sorted(
    (handler, route) for handler, (_lookup, routes) in PUBLIC_BY_LOOKUP.items() for route in routes))
def test_every_public_route_takes_its_workspace_from_a_lookup_row(handler, route):
    """A public route looks its id up (an unconditional top-level call) and never resolves the request's header."""
    lookup = PUBLIC_BY_LOOKUP[handler][0]
    fn = _route_function(handler, route)
    assert lookup in _top_level_calls(fn)
    called = {_called_name(node) for node in ast.walk(fn)}
    assert WORKSPACE_FIRST_CALL[handler] not in called
    assert WORKSPACE_RESOLVER not in called


@pytest.mark.parametrize('handler', sorted(PUBLIC_BY_LOOKUP))
def test_the_public_lookup_never_reads_the_request(handler):
    """The lookup reads the id it is given and the stored rows only: no header, body or resolver (to any depth of
    the module's own functions)."""
    functions = _module_functions(ast.parse(_source(handler)))
    reached, frontier = set(), [PUBLIC_BY_LOOKUP[handler][0]]
    while frontier:
        name = frontier.pop()
        if name in reached or name not in functions:
            continue
        reached.add(name)
        frontier.extend(n for node in ast.walk(functions[name]) if (n := _called_name(node)))
    called = {n for name in reached for node in ast.walk(functions[name]) if (n := _called_name(node))}
    attributes = {node.attr for name in reached for node in ast.walk(functions[name]) if isinstance(node, ast.Attribute)}
    assert not called & {WORKSPACE_FIRST_CALL[handler], 'context', 'request_header', 'json_body_value',
                         'json_object_body'}
    assert not attributes & {'current_event', 'raw_event', 'headers'}


@pytest.mark.parametrize(('handler', 'route'), sorted(
    (handler, route) for handler in WORKSPACE_WRITE_CALL for route in WORKSPACE_SCOPED[handler]
    if route.split(' ')[0] in {'POST', 'PUT', 'PATCH', 'DELETE'}))
def test_every_workspace_write_resolves_the_role_from_the_table(handler, route):
    first = next(stmt for stmt in _route_function(handler, route).body
                 if not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)))
    assert isinstance(first, ast.Assign)
    assert ast.unparse(first.value) == WORKSPACE_WRITE_CALL[handler]


def test_a_workspace_form_write_needs_the_editor_role():
    functions = _module_functions(ast.parse(_source('feedback_form_handler.py')))
    assert any(isinstance(stmt, ast.If) and _raises_authorization_error(stmt.body)
               for stmt in functions[WORKSPACE_FIRST_CALL['feedback_form_handler.py']].body)


@pytest.mark.parametrize(('handler', 'middleware', 'resolver'), sorted(
    (handler, middleware, resolver) for handler, (middleware, resolver) in WORKSPACE_FIRST_MIDDLEWARE.items()))
def test_the_workspace_is_resolved_before_every_route(handler, middleware, resolver):
    tree = ast.parse(_source(handler))
    assert middleware in _middlewares(tree)
    body = [s for s in _module_functions(tree)[middleware].body if not (isinstance(s, ast.Expr)
                                                                       and isinstance(s.value, ast.Constant))]
    first = body[0]
    assert isinstance(first, ast.Expr | ast.Return), 'the middleware must resolve the workspace first'
    calls = {_called_name(node) for node in ast.walk(first)}
    assert resolver in calls, 'the middleware must resolve the workspace first, afresh for each request'


def _shared_routes_class() -> ast.ClassDef:
    tree = ast.parse((SHARED_DIR / 'workspace_request.py').read_text(encoding='utf-8'))
    return next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == SHARED_RESOLVER)


def _method(name: str) -> ast.FunctionDef:
    return next(node for node in _shared_routes_class().body if isinstance(node, ast.FunctionDef) and node.name == name)


@pytest.mark.parametrize('handler', sorted(TWO_PATH_MODULES))
def test_an_operator_module_installs_the_shared_resolver_before_every_route(handler):
    tree = ast.parse(_source(handler))
    assigned = [stmt for stmt in tree.body if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Call)
                and _called_name(stmt.value) == SHARED_RESOLVER]
    assert [ast.unparse(stmt) for stmt in assigned] == [f'_request = {SHARED_RESOLVER}(app)']
    uses = [stmt.value for stmt in tree.body if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
            and _called_name(stmt.value) == 'use']
    # The resolver first; then (8.00.00, G139) the write audit, innermost, which reads the scope the resolver set
    # (shared/write_audit.py, api/test/test_write_audit_contract.py).
    assert [ast.unparse(use) for use in uses] == ['app.use(middlewares=[_request.middleware])',
                                                  'app.use(middlewares=[audit_writes])']


def test_the_shared_middleware_resolves_before_it_hands_on():
    """`ResolvedRoutes.middleware` resolves and keeps the membership before it hands on to `next_middleware`."""
    names = [_called_name(node) for stmt in _method('middleware').body for node in ast.walk(stmt)
             if isinstance(node, ast.Call)]
    assert names.index('context') < names.index('append_context') < names.index('next_middleware')


#: The admin-only reads of the two-path operator modules (also in ADMIN_ONLY_READS below).
TWO_PATH_ADMIN_READS: dict[str, frozenset[str]] = {
    'integrations_handler.py': frozenset({'GET /integrations/status', 'GET /integrations/<source>/credentials'}),
    # #242: the import bucket's folders, files and reprocess runs.
    's3_import_handler.py': frozenset({
        'GET /s3-import/sources', 'GET /s3-import/files', 'GET /s3-import/reprocess/<run_id>',
    }),
    # The raw bucket's listing, an object's preview and the bucket catalogue (raw objects cannot be filtered by
    # category access).
    'data_explorer_handler.py': frozenset({
        'GET /data-explorer/buckets', 'GET /data-explorer/s3', 'GET /data-explorer/s3/preview',
    }),
}


def _two_path_admin_keys() -> set[tuple[str, str]]:
    """The admin-only routes of the two-path operator modules."""
    return {(handler, route) for table in (ADMIN_ONLY, TWO_PATH_ADMIN_READS) for handler, routes in table.items()
            if handler in TWO_PATH_MODULES for route in routes}


@pytest.mark.parametrize(('handler', 'route'), sorted(_two_path_admin_keys()))
def test_every_admin_route_of_a_two_path_module_gates_on_the_workspace_role(handler, route):
    """In a workspace the caller's role there decides (a workspace admin or an entered platform admin), never the
    deployment's `admins`: the route calls `_request.require_request_admin()` first, never `require_admin`."""
    [fn] = [fn for fn in _module_functions(ast.parse(_source(handler))).values()
            if route in _route_keys(fn, ALL_METHODS)]
    first = next(stmt for stmt in fn.body if not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant))
                 and not isinstance(stmt, ast.Import | ast.ImportFrom))
    assert ast.unparse(first) == f'_request.{TWO_PATH_GATE}()'
    assert GATE_PRIMITIVE not in {_called_name(node) for node in ast.walk(fn)}


def test_the_two_path_gate_checks_each_path():
    """`ResolvedRoutes.require_request_admin`: `require_admin` when no workspace was resolved,
    `require_workspace_admin` otherwise (the classifier above trusts the name; this pins what it does)."""
    [branch] = [stmt for stmt in _method(TWO_PATH_GATE).body if isinstance(stmt, ast.If)]
    _assert_gates_each_path(branch)


@pytest.mark.parametrize(('handler', 'route'), sorted(
    (handler, route) for handler, routes in WORKSPACE_REFUSED.items() for route in routes))
def test_every_refused_route_refuses_a_workspace_after_its_gate(handler, route):
    assert route in WORKSPACE_SCOPED[handler]
    [fn] = [fn for fn in _module_functions(ast.parse(_source(handler))).values() if route in _route_keys(fn, ALL_METHODS)]
    order = [name for stmt in fn.body if isinstance(stmt, ast.Expr) and (name := _called_name(stmt.value))]
    assert order[:2] == [TWO_PATH_GATE, WORKSPACE_REFUSAL], order


def test_only_the_listed_routes_refuse_a_workspace():
    refusing = {(handler, key) for handler in WORKSPACE_SCOPED
                for fn in _module_functions(ast.parse(_source(handler))).values()
                if WORKSPACE_REFUSAL in _top_level_calls(fn) for key in _route_keys(fn, ALL_METHODS)}
    assert refusing == {(handler, route) for handler, routes in WORKSPACE_REFUSED.items() for route in routes}


@pytest.mark.parametrize(('handler', 'route'), sorted(
    (handler, route) for handler in WORKSPACE_FIRST_CALL for route in WORKSPACE_SCOPED[handler]))
def test_every_edit_resolves_its_workspace_unconditionally(handler, route):
    [fn] = [fn for fn in _module_functions(ast.parse(_source(handler))).values() if route in _route_keys(fn, ALL_METHODS)]
    assert WORKSPACE_FIRST_CALL[handler] in _top_level_calls(fn)
    # Before the body is read, so a non-member's malformed body still gets the one 404.
    order = [name for stmt in fn.body if isinstance(stmt, _VALUE_STATEMENTS)
             for name in [_called_name(stmt.value)] if name in (WORKSPACE_FIRST_CALL[handler], 'json_body_value',
                                                                 'json_object_body', '_dimensions_body')]
    assert order[0] == WORKSPACE_FIRST_CALL[handler], order


def test_a_workspace_edit_needs_the_editor_role():
    functions = _module_functions(ast.parse(_source('feedback_edit_handler.py')))
    assert any(isinstance(stmt, ast.If) and _raises_authorization_error(stmt.body)
               for stmt in functions[WORKSPACE_FIRST_CALL['feedback_edit_handler.py']].body)


def test_removing_the_workspace_middleware_is_detected():
    tree = ast.parse(_source('metrics_handler.py'))
    tree.body = [s for s in tree.body if not (isinstance(s, ast.Expr) and _called_name(s.value) == 'use')]
    assert WORKSPACE_FIRST_MIDDLEWARE['metrics_handler.py'][0] in _middlewares(ast.parse(_source('metrics_handler.py')))
    assert WORKSPACE_FIRST_MIDDLEWARE['metrics_handler.py'][0] not in _middlewares(tree)


def test_every_table_entry_names_a_route_that_exists():
    inventory = _inventory()
    stale = sorted(key for key in _admin_keys() | set(_open_keys()) | _workspace_admin_keys() if key not in inventory)
    assert not stale, f'Table entries for routes that no longer exist: {stale}'


def test_every_open_reason_is_one_non_empty_line():
    assert [g.reason for g in OPEN_BY_DECISION if not g.reason.strip() or '\n' in g.reason] == []


def test_only_the_recorded_handlers_are_not_resolvers():
    no_routes = {path.name for path in _handler_files() if 'create_api_resolver(' not in path.read_text(encoding='utf-8')}
    assert no_routes == set(NON_RESOLVER_HANDLERS)


# ── Reads gated by decision ──────────────────────────────────────────────────
# The inventory above covers writes only. These reads are deliberately admin-only and are
# pinned so they cannot silently reopen. The reads in OPEN_BY_DESIGN_READS are pinned the other
# way: open to every signed-in user, each with its reason, so gating one is a visible decision.
ADMIN_ONLY_READS: dict[str, frozenset[str]] = {
    # The privacy fix (12-02): the deployment's participants (people and emails, the lists, the asks) are an
    # administrator's to read, not lifted at the flip (shared/participants_access.py). Settings stay open (below).
    'participants_routes.py': frozenset({
        'GET /participants/lists', 'GET /participants/lists/<list_id>', 'GET /participants/people',
        'GET /participants/people/<person_id>',
    }),
    'participants_ask_routes.py': frozenset({
        'GET /participants/projects/<project_id>', 'GET /participants/asks', 'GET /participants/asks/<ask_id>',
    }),
    # #242: the import bucket and parse jobs are admin-only (the S3 import's reads: TWO_PATH_ADMIN_READS).
    'manual_import_handler.py': frozenset({
        'GET /scrapers/manual/parse/<job_id>',
        # Import history (#237): who imported what, from which file — admin data like the imports themselves.
        'GET /scrapers/manual/history', 'GET /scrapers/manual/history/<run_id>',
    }),
    # Every workspace of the deployment (the platform console, docs/multi-workspace.md): platform admins only.
    # Every workspace's cost estimate too (docs/multi-workspace.md, "Cost per workspace").
    # (8.00.00, G110) a workspace's delete job (its phase, times, counts, error): platform admins only.
    'workspaces_handler.py': frozenset({'GET /platform/workspaces', 'GET /platform/costs',
                                        'GET /platform/workspaces/<ws>/delete'}),
    # Which credentials are set, and their non-secret values: administrators (in a workspace, its admins).
    **TWO_PATH_ADMIN_READS,
    # The erasure jobs (field, value hash, counts, who started them): administrators (in a workspace, its admins).
    'settings_handler.py': frozenset({'GET /settings/erasure'}),
    # The platform's retention windows and their legal bases (7.133.00): the deployment's `admins`.
    'retention_windows_routes.py': frozenset({'GET /settings/retention-windows'}),
    # (8.00.00, G135) what a reprocess rewrote (review ids, labels before and after) and the rebuilds with the daily
    # check's result: the scope's admins, as the reprocess job itself.
    'aggregates_rebuild_routes.py': frozenset({
        'GET /settings/categories/reprocess/<job_id>/changes', 'GET /settings/aggregates/rebuild',
    }),
    # The run workspace's reads (7.51.00, included by agents_handler.py): the runs list, an agent's thread and its
    # inspector's tabs (its transcripts, patches and gate records), a run's assertions; administrators acting for
    # themselves, like every engineering run read.
    # (7.53.00: and a run's retrospective; the runs list and the retrospective also admit their MCP tools, each for its
    # one operation, never as an admin)
    'agents_engineering_run_routes.py': frozenset({
        'GET /agents/engineering/<run_id>/retrospective',
        'GET /agents/engineering/runs', 'GET /agents/engineering/<run_id>/agents/<agent_id>/thread',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/thread/<ref>',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/changes',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/changes/file',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/files',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/gate',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/memory', 'GET /agents/engineering/<run_id>/assertions',
    }),
    # The scheduled cross-run Learn pass's weekly record (7.53.00, included by agents_handler.py): a flow's runs read
    # together and the model's text on them; administrators acting for themselves, like every engineering run read.
    'agents_engineering_learn_routes.py': frozenset({'GET /agents/engineering/learn'}),
    # A connection's own benchmark cases (8.00.00, G251): their list, an administrator's, like the skills they measure.
    'agents_engineering_bench_routes.py': frozenset({
        'GET /agents/engineering/connections/<connection_id>/benchmark-cases'}),
    # The run requests (7.53.00): their list, an administrator's; the automations a request may name, theirs and the MCP
    # tool engineering_run_request's. A run's overview also admits the MCP tool engineering_run_get.
    'agents_handler.py': frozenset({
        'GET /agents/engineering/requests', 'GET /agents/engineering/requests/automations',
        'GET /agents/engineering/<run_id>',
    }),
}


@pytest.mark.parametrize(('handler', 'route'), sorted(
    (handler, route) for handler, routes in ADMIN_ONLY_READS.items() for route in routes))
def test_every_admin_only_read_exists_and_carries_its_gate(handler, route):
    # (a handler in lambda/api/, or a router it includes in lambda/shared/)
    reads = routes_with_gates(_route_file(handler).read_text(encoding='utf-8'), frozenset({'get'}))
    assert reads.get(route) is True, f'{handler} {route} is missing or lost its admin gate'


OPEN_BY_DESIGN_READS: dict[tuple[str, str], str] = {
    ('participants_routes.py', 'GET /participants/settings'): (
        "The participants' settings (company domains, external people, the daily send cap, the sender name, flags): "
        'no people. Three non-admin screens read them (the ask composer, the company domains card, a board\'s '
        "audience fields); the participants' people, lists and asks are an administrator's (the privacy fix, 12-02)."
    ),
    ('settings_handler.py', 'GET /settings/model'): (
        'The agent detail page\'s Models tab (every signed-in user, read-only for non-admins) reads '
        'the allowlist here; the answer is the per-surface model ids, the allowlist and the image '
        'model\'s status: no secret, no user data. Writes and the model test stay admin-only.'
    ),
    ('workspaces_handler.py', 'GET /me/workspaces'): (
        "Every signed-in person's own workspace list (docs/multi-workspace.md): one Query of the caller's "
        'USER#{sub} partition, so it names only workspaces the caller is a member of.'
    ),
    ('workspaces_handler.py', 'GET /me/workspaces/current'): (
        'The workspace the X-Workspace-Id header names, for its members (any role) and audited platform-admin '
        'entries; everyone else gets the same 404 (shared/workspace.py), so it confirms no other workspace.'
    ),
    ('workspaces_handler.py', 'GET /me/workspaces/current/members'): (
        "The members of the workspace X-Workspace-Id names, for any of its members (Roles: a viewer reads the "
        "workspace); a non-member gets the workspace's one 404 (shared/workspace.py)."
    ),
    ('workspaces_handler.py', 'GET /me/workspaces/current/plugins'): (
        "The plugins the deployment offers and which of them the workspace X-Workspace-Id names enabled, for any of "
        "its members (the menu shows what runs); a non-member gets the workspace's one 404 (shared/workspace.py)."
    ),
}


@pytest.mark.parametrize(('handler', 'route'), sorted(OPEN_BY_DESIGN_READS))
def test_every_open_by_design_read_exists_without_an_admin_gate(handler, route):
    assert OPEN_BY_DESIGN_READS[(handler, route)].strip(), 'an open read needs its reason'
    # (a handler in lambda/api/, or a router it includes in lambda/shared/, as the admin-only reads)
    reads = routes_with_gates(_route_file(handler).read_text(encoding='utf-8'), frozenset({'get'}))
    assert reads.get(route) is False, (
        f'{handler} {route} is missing or now admin-gated: update OPEN_BY_DESIGN_READS deliberately')


# ── The classifier itself ────────────────────────────────────────────────────

_PRELUDE = 'from shared.api import require_admin\n\n'


@pytest.mark.parametrize(('body', 'gated'), [
    ('    require_admin(app.current_event.raw_event)\n    return {}\n', True),
    ('    caller = _caller()\n    _check(caller)\n    return {}\n', True),
    ('    return _check(_caller())\n', True),
    ('    if flag:\n        require_admin(event)\n    return {}\n', False),
    ('    try:\n        require_admin(event)\n    except Exception:\n        pass\n', False),
    ('    def inner():\n        require_admin(event)\n    return {}\n', False),
    ('    log(require_admin)\n    return {}\n', False),
    ('    return {}\n', False),
], ids=['direct', 'via-helper', 'returned-helper', 'conditional', 'in-try', 'nested-function', 'not-a-call', 'none'])
def test_a_gate_counts_only_as_an_unconditional_top_level_call(body, gated):
    source = (_PRELUDE + 'def _check(caller):\n    require_admin(caller)\n\n\n'
              + '@app.put("/x")\ndef route():\n' + body)
    assert mutating_routes(source) == {'PUT /x': gated}


def test_a_local_is_admin_check_is_a_gate():
    source = ('def _require_admin(caller):\n    if not caller.is_admin or caller.delegated:\n'
              "        raise AuthorizationError('Admin access required')\n\n\n"
              '@app.post("/x")\ndef route():\n    caller = _caller()\n    _require_admin(caller)\n')
    assert mutating_routes(source) == {'POST /x': True}


def test_a_check_that_does_not_raise_is_not_a_gate():
    source = ('def _maybe(caller):\n    if not caller.is_admin:\n        return False\n    return True\n\n\n'
              '@app.post("/x")\ndef route():\n    _maybe(_caller())\n')
    assert mutating_routes(source) == {'POST /x': False}


def test_an_admin_middleware_gates_every_route_of_its_module():
    source = (_PRELUDE + 'def _admins_only(app, next_middleware):\n    require_admin(app.current_event.raw_event)\n'
              '    return next_middleware(app)\n\n\napp.use(middlewares=[_admins_only])\n\n\n'
              '@app.put("/a")\ndef a():\n    return {}\n\n\n@app.delete("/b")\ndef b():\n    return {}\n')
    assert mutating_routes(source) == {'PUT /a': True, 'DELETE /b': True}


def test_a_middleware_that_is_not_an_admin_gate_gates_nothing():
    source = ('def _access(app, next_middleware):\n    return next_middleware(app)\n\n\n'
              'app.use(middlewares=[_access])\n\n\n@app.put("/a")\ndef a():\n    return {}\n')
    assert mutating_routes(source) == {'PUT /a': False}


def test_reads_and_non_app_decorators_are_not_inventoried():
    source = ('@app.get("/r")\ndef r():\n    return {}\n\n\n'
              '@router.post("/other")\n@tracer.capture_method\ndef other():\n    return {}\n')
    assert mutating_routes(source) == {}


class _DropAdminGate(ast.NodeTransformer):
    """Delete the top-level `require_admin(...)` statement from one function."""

    def __init__(self, function: str):
        self.function = function

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        if node.name == self.function:
            node.body = [s for s in node.body
                         if not (isinstance(s, ast.Expr) and _called_name(s.value) in GATE_PRIMITIVES)]
        return node


@pytest.mark.parametrize(('handler', 'function', 'route'), [
    ('settings_handler.py', 'save_brand_settings', 'PUT /settings/brand'),
    ('settings_handler.py', 'generate_categories', 'POST /settings/categories/generate'),
    # The shared caller gate (project_gate.require_admin_caller).
    ('agents_handler.py', 'create_agent', 'POST /agents'),
])
def test_removing_a_real_gate_is_detected(handler, function, route):
    tree = ast.parse((API_DIR / handler).read_text(encoding='utf-8'))
    assert mutating_routes(ast.unparse(tree))[route] is True
    stripped = ast.unparse(_DropAdminGate(function).visit(tree))
    assert mutating_routes(stripped)[route] is False


def test_every_shared_gate_primitive_is_an_admin_check():
    functions = _module_functions(ast.parse((SHARED_DIR / 'project_gate.py').read_text(encoding='utf-8')))
    assert _is_admin_check(functions['require_admin_caller'])
    boards = _module_functions(ast.parse((SHARED_DIR / 'feature_boards_access.py').read_text(encoding='utf-8')))
    assert _is_admin_check(boards[BOARD_SCOPE_GATE])
    participants = _module_functions(ast.parse((SHARED_DIR / 'participants_access.py').read_text(encoding='utf-8')))
    assert _is_admin_check(participants[PARTICIPANTS_GATE])
    api_functions = _module_functions(ast.parse((SHARED_DIR / 'api.py').read_text(encoding='utf-8')))
    require_admin = api_functions[GATE_PRIMITIVE]
    assert any(isinstance(stmt, ast.If) and _raises_authorization_error(stmt.body) for stmt in require_admin.body)
    # require_settings_admin (shared/request_workspace.py): its whole body is one `if` that calls require_admin on one
    # branch and, on the other, the workspace branch: require_workspace_admin (itself an `if ...: raise
    # AuthorizationError`) as its first statement, then an `if` that raises for a delegated caller (7.08.00).
    _assert_two_branch_gate('request_workspace.py', 'require_settings_admin', GATE_PRIMITIVE,
                            '_require_workspace_settings_admin')
    workspace = _module_functions(ast.parse((SHARED_DIR / 'workspace.py').read_text(encoding='utf-8')))
    assert any(isinstance(stmt, ast.If) and _raises_authorization_error(stmt.body)
               for stmt in workspace['require_workspace_admin'].body)
    # require_agents_admin (shared/agents_gate.py, 7.80.00): the same shape, require_admin_caller (itself an admin
    # check) on the deployment's branch.
    _assert_two_branch_gate('agents_gate.py', AGENTS_GATE, 'require_admin_caller', '_require_workspace_agents_admin')


def _assert_two_branch_gate(module: str, gate: str, deployment_gate: str, workspace_branch: str) -> None:
    """A two-path gate's shape: its whole body is one `if` that calls ``deployment_gate`` on one branch and, on the
    other, ``workspace_branch``: require_workspace_admin (itself an `if ...: raise AuthorizationError`) as its first
    statement, then an `if` that raises for a delegated caller."""
    functions = _module_functions(ast.parse((SHARED_DIR / module).read_text(encoding='utf-8')))
    body = functions[gate].body[1:]   # after its docstring
    assert len(body) == 1
    assert isinstance(body[0], ast.If)
    # Each branch is exactly one bare call: a return or a nested `if` before the gate would leave it dead.
    parts = (body[0].body, body[0].orelse)
    assert [[type(stmt) for stmt in part] for part in parts] == [[ast.Expr], [ast.Expr]]
    calls = [part[0].value for part in parts if isinstance(part[0], ast.Expr)]
    assert [_called_name(call) for call in calls] == [deployment_gate, workspace_branch]
    branch = functions[workspace_branch].body[1:]   # after its docstring
    assert isinstance(branch[0], ast.Expr)
    assert _called_name(branch[0].value) == 'require_workspace_admin'
    assert any(isinstance(stmt, ast.If) and _raises_authorization_error(stmt.body) for stmt in branch[1:])


def test_the_engineering_gate_checks_each_path():
    """`require_engineering_admin` (8.00.00, every workspace's own engineering agents): the MCP tool's pass returns only
    after `delegated_op_allowed`; a request in a workspace (`context is not None`) calls `require_agents_admin`, which
    refuses a delegated caller and anyone but that workspace's admin, then returns; the deployment's request is refused
    once its agents moved into default, and the last call, on every other path, is `require_admin_caller`."""
    functions = _module_functions(ast.parse((SHARED_DIR / 'engineering_gate.py').read_text(encoding='utf-8')))
    body = functions[ENGINEERING_GATE].body[1:]   # after its docstring
    branches = [stmt for stmt in body if isinstance(stmt, ast.If)]
    assert 'delegated_op_allowed' in ast.unparse(branches[0].test)
    assert isinstance(branches[0].body[-1], ast.Return)
    assert ast.unparse(branches[1].test) == 'context is not None'
    assert [_called_name(stmt.value) for stmt in branches[1].body if isinstance(stmt, ast.Expr)] == [AGENTS_GATE]
    assert isinstance(branches[1].body[-1], ast.Return)
    assert 'engineering_workspace()' in ast.unparse(branches[2].test)
    assert isinstance(branches[2].body[0], ast.Raise)
    last_call = [stmt for stmt in body if isinstance(stmt, ast.Expr)][-1]
    assert _called_name(last_call.value) == 'require_admin_caller'
    assert isinstance(body[-1], ast.Return)


def test_the_engineering_name_gate_is_the_engineering_gate_after_the_agents_seam():
    """`require_engineering_admin_name`: three unconditional statements, the engineering agents' 404 seam
    (`require_engineering_on`), then `require_engineering_admin` on the event, then the caller's name: a route
    calling it is gated as one calling the engineering gate itself."""
    functions = _module_functions(ast.parse((SHARED_DIR / 'engineering_gate.py').read_text(encoding='utf-8')))
    body = functions[ENGINEERING_NAME_GATE].body[1:]   # after its docstring
    assert [type(stmt) for stmt in body] == [ast.Expr, ast.Assign, ast.Return]
    seam, gate, name = body
    assert isinstance(seam, ast.Expr)
    assert isinstance(gate, ast.Assign)
    assert isinstance(name, ast.Return)
    assert [_called_name(seam.value), _called_name(gate.value)] == ['require_engineering_on', ENGINEERING_GATE]
    assert name.value is not None
    assert ast.unparse(name.value) == 'caller.username or caller.subject'


def test_the_engineering_on_gate_is_the_engineering_gate_after_the_agents_seam():
    """`require_engineering_on_admin`: two unconditional statements, the engineering agents' 404 seam
    (`require_engineering_on`), then the answer of `require_engineering_admin` on the event: a route calling it is gated
    as one calling the engineering gate itself."""
    functions = _module_functions(ast.parse((SHARED_DIR / 'engineering_gate.py').read_text(encoding='utf-8')))
    body = functions[ENGINEERING_ON_GATE].body[1:]   # after its docstring
    assert [type(stmt) for stmt in body] == [ast.Expr, ast.Return]
    seam, gate = body
    assert isinstance(seam, ast.Expr)
    assert isinstance(gate, ast.Return)
    assert gate.value is not None
    assert [_called_name(seam.value), _called_name(gate.value)] == ['require_engineering_on', ENGINEERING_GATE]
    assert ast.unparse(gate.value) == f'{ENGINEERING_GATE}(event)'


def test_the_boards_two_path_gate_checks_each_path():
    """`_require_board_admin`: its whole body is one `if` on the request's scope, `require_admin` on the deployment's
    board and `_require_workspace_board_admin` on a workspace's, which raises unless the caller passes the projects'
    admin bypass in that workspace (`admin_bypass`, its admin role, never the deployment's group)."""
    functions = _module_functions(ast.parse((API_DIR / 'projects_handler.py').read_text(encoding='utf-8')))
    body = functions[BOARD_GATE].body[1:]   # after its docstring
    assert len(body) == 1
    assert isinstance(body[0], ast.If)
    assert ast.unparse(body[0].test) == '_request_scope().workspace is None'
    parts = (body[0].body, body[0].orelse)
    assert [[type(stmt) for stmt in part] for part in parts] == [[ast.Expr], [ast.Expr]]
    calls = [part[0].value for part in parts if isinstance(part[0], ast.Expr)]
    assert [_called_name(call) for call in calls] == [GATE_PRIMITIVE, '_require_workspace_board_admin']
    [check] = functions['_require_workspace_board_admin'].body[1:]
    assert isinstance(check, ast.If)
    assert ast.unparse(check.test) == 'not project_access.admin_bypass(_request_caller(), _request_scope().membership)'
    assert _raises_authorization_error(check.body)


def test_the_company_persona_librarys_two_path_gate_checks_each_path():
    """`require_library_admin`: one `if` on the request's scope, `require_admin_caller` on the deployment's library and
    `_require_workspace_library_admin` on a workspace's, which raises unless the caller acts for themselves and passes
    the projects' admin bypass there (`admin_bypass`, the workspace's admin role, never the deployment's group)."""
    functions = _module_functions(ast.parse((SHARED_DIR / 'company_personas_routes.py').read_text(encoding='utf-8')))
    body = functions[LIBRARY_GATE].body[1:]   # after its docstring
    assert len(body) == 1
    assert isinstance(body[0], ast.If)
    assert ast.unparse(body[0].test) == 'request_scope().workspace is None'
    parts = (body[0].body, body[0].orelse)
    assert [[type(stmt) for stmt in part] for part in parts] == [[ast.Expr], [ast.Expr]]
    calls = [part[0].value for part in parts if isinstance(part[0], ast.Expr)]
    assert [_called_name(call) for call in calls] == ['require_admin_caller', '_require_workspace_library_admin']
    [check] = functions['_require_workspace_library_admin'].body[1:]
    assert isinstance(check, ast.If)
    assert ast.unparse(check.test) == ('request_caller().delegated or not project_access.admin_bypass(request_caller(), '
                                       'request_scope().membership)')
    assert _raises_authorization_error(check.body)


def test_a_middleware_the_module_does_not_define_gates_nothing():
    # Only a middleware whose body the detector can read gates a module: an imported name (the shared `admins_only`
    # was one, until its last user moved to ResolvedRoutes) is not taken on trust, whatever it is called.
    source = (_PRELUDE + 'app.use(middlewares=[admins_only])\n\n\n@app.put("/a")\ndef a():\n    return {}\n')
    assert mutating_routes(source) == {'PUT /a': False}

"""The routes behind the projects switch, each by name (docs/multi-workspace.md, "Turning it on"; the suite:
test_cross_workspace_routes.py).

Every route here resolves the workspace through the projects seam (shared/project_request_scope.py
``project_scope``), whose ``RESOLVE`` is off unless the deployment was born with ``-c workspacesNative=true``
(cross_workspace_closure.py ``SEAMS_OFF``). With it off, the route acts on the deployment's rows, as before
workspaces; with it on, in the workspace ``X-Workspace-Id`` names, and its two-workspace case is proven in
test_cross_workspace_switch_on.py (``SWITCHED_CASES``, and engineering_cross_workspace.py ``ENGINEERING_CASES`` for the
engineering agents'), which holds every route here to one table of cross_workspace_switch_on_tables.py. The switch is
the only reason a route is listed here.

Every route is listed by name, so a new route in any of these files fails the suite until someone classifies it, and
the list only shrinks: a route that resolves the workspace with the switch off leaves it for its two-workspace case
in cross_workspace_worlds.py ``CASES`` in the same change, or the suite fails. Routes outside any workspace by design
(the users API's accounts, the public form, ballot, review and unsubscribe routes) are in test_cross_workspace_routes.py
``BY_DESIGN``.

POST /mcp/global (mcp_global_handler.py) is no route resolver (test_route_admin_gates.py NON_RESOLVER_HANDLERS), so the
inventory cannot list it: its token row pins the workspace the token was minted in.
"""
from __future__ import annotations

BEHIND_THE_SWITCH: dict[str, frozenset[str]] = {
    # The room votes' facilitator routes (7.301.00) take the projects API's seam; their cases with it on:
    # test_cross_workspace_switch_on.py (ballots_seam_world) and test_ballots_routes_workspace.py.
    'ballots_handler.py': frozenset({
        'GET /voting-sessions',
        'GET /voting-sessions/<session_id>',
        'POST /voting-sessions',
        'POST /voting-sessions/<session_id>/close',
    }),
    # The engineering agents' routes and flow templates (shared/engineering_workspace.py ``engineering_scope``, on the
    # projects seam): every workspace's own engineering agents with the switch on (8.00.00, W4; their cases:
    # engineering_cross_workspace.py ``ENGINEERING_CASES``). The general agents', workflows' and plans' routes resolve
    # X-Workspace-Id without the switch (cross_workspace_worlds.py CASES).
    'agents_handler.py': frozenset({
        'DELETE /agents/engineering/connections/<connection_id>',
        'DELETE /agents/engineering/connections/<connection_id>/ci-attestation',
        'DELETE /agents/engineering/github-apps/<app_id>',
        'GET /agents/engineering/github-apps',
        'POST /agents/engineering/github-apps/<app_id>/check',
        'POST /agents/engineering/github-apps/<app_id>/install',
        'POST /agents/engineering/github-apps/conversions',
        'POST /agents/engineering/github-apps/installations',
        'POST /agents/engineering/github-apps/manifest',
        'GET /agents/engineering/public-repositories',
        'POST /agents/engineering/public-connections',
        'POST /agents/engineering/connections/<connection_id>/fork',
        'PUT /agents/engineering/connections/<connection_id>/upstream',
        'GET /agents/engineering/<run_id>',
        'GET /agents/engineering/<run_id>/board',
        'GET /agents/engineering/<run_id>/conversation',
        'GET /agents/engineering/<run_id>/reports',
        'GET /agents/engineering/<run_id>/reports/<level>/<subject>',
        'GET /agents/engineering/connections',
        'GET /agents/engineering/requests',
        'GET /agents/engineering/requests/automations',
        'POST /agents/engineering/requests',
        'POST /agents/engineering/requests/<request_id>/confirm',
        'POST /agents/engineering/requests/<request_id>/decline',
        'GET /agents/engineering/issues-source',
        'GET /agents/engineering/readiness',
        'GET /agents/engineering/scorecards/<role>',
        'GET /agents/engineering/settings',
        'GET /agents/engineering/skills',
        'GET /agents/engineering/skills/<role>/template',
        'GET /agents/engineering/skills/<role>/versions',
        'GET /agents/engineering/skills/<role>/versions/<version>',
        'GET /agents/engineering/spend',
        'POST /agents/engineering/<run_id>/go',
        'POST /agents/engineering/<run_id>/messages',
        'POST /agents/engineering/<run_id>/reactions',
        'POST /agents/engineering/<run_id>/signals',
        'POST /agents/engineering/<run_id>/stop',
        'POST /agents/engineering/connections/<connection_id>/ci-attestation',
        'POST /agents/engineering/runs',
        'POST /agents/engineering/skills/<role>/template/adopt',
        'POST /agents/engineering/skills/<role>/versions',
        'POST /agents/engineering/skills/<role>/versions/<version>/accept',
        'POST /agents/engineering/skills/<role>/versions/<version>/benchmark',
        'POST /agents/engineering/skills/<role>/versions/<version>/reject',
        'POST /agents/engineering/skills/<role>/versions/<version>/rollback',
        'PUT /agents/engineering/connections/<connection_id>',
        'PUT /agents/engineering/connections/<connection_id>/issues',
        'PUT /agents/engineering/settings',
        'GET /workflows/templates',
    }),
    # The routers the agents API includes for the engineering agents (shared/agents_engineering_*_routes.py: the setup
    # guide, the run workspace, the knowledge flows, the Registry and gates, the Learn record, the Kiro key, Fable for
    # the judgement seats, a token-connected repository): the same engineering scope as the routes above, so the same
    # switch, and their cases are ENGINEERING_CASES too.
    'agents_engineering_setup_routes.py': frozenset({
        'GET /agents/engineering/setup',
        'PUT /agents/engineering/setup',
    }),
    'agents_engineering_run_routes.py': frozenset({
        'GET /agents/engineering/<run_id>/agents/<agent_id>/changes',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/changes/file',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/files',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/gate',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/memory',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/thread',
        'GET /agents/engineering/<run_id>/agents/<agent_id>/thread/<ref>',
        'GET /agents/engineering/<run_id>/assertions',
        'GET /agents/engineering/<run_id>/retrospective',
        'GET /agents/engineering/runs',
        'POST /agents/engineering/<run_id>/restart',
        'POST /agents/engineering/<run_id>/steer',
    }),
    'agents_engineering_knowledge_routes.py': frozenset({
        'GET /agents/engineering/knowledge/<connection_id>',
        'GET /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>',
        'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/approve',
        'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/reject',
        'GET /agents/engineering/tenets/<connection_id>',
        'GET /agents/engineering/tenets/<connection_id>/versions/<version>',
        'POST /agents/engineering/tenets/<connection_id>/versions/<version>/accept',
        'POST /agents/engineering/tenets/<connection_id>/versions/<version>/reject',
        'GET /agents/engineering/docs/<connection_id>/preview',
        'POST /agents/engineering/docs/<connection_id>/publish',
    }),
    # (An automation's pause and resume resolve the workspace without the switch: cross_workspace_worlds.py CASES.)
    'agents_engineering_registry_routes.py': frozenset({
        'GET /agents/engineering/assertions',
        'GET /agents/engineering/gates',
        'GET /agents/engineering/gates/briefs/<brief_id>',
        'GET /agents/engineering/registry',
        'GET /agents/engineering/registry/<card>',
        'GET /agents/engineering/skill-library',
        'GET /agents/engineering/skill-library/<name>',
        'GET /agents/engineering/templates/<kind>/<template_id>/source',
        'GET /workflows/<workflow_id>/expanded',
        'POST /agents/engineering/registry/cards',
        'PUT /agents/engineering/registry/<role>/model',
    }),
    'agents_engineering_learn_routes.py': frozenset({'GET /agents/engineering/learn', 'POST /agents/engineering/learn'}),
    # A person's curation (8.00.00, G204): the agents' memory and its retention pass, a skill promoted, a knowledge
    # pack edited, a run's caps raised (their cases: engineering_curation_cases.py, in ``ENGINEERING_CASES``).
    'agents_engineering_memory_routes.py': frozenset({
        'GET /agents/engineering/memory/<connection_id>',
        'GET /agents/engineering/memory/<connection_id>/<memory_id>',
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
    # A connection's own benchmark cases (8.00.00, G251, included by agents_handler.py): the connection's, in the
    # engineering scope of the request, like its skills; their two-workspace cases: engineering_bench_cases.py.
    'agents_engineering_bench_routes.py': frozenset({
        'GET /agents/engineering/connections/<connection_id>/benchmark-cases',
        'PUT /agents/engineering/connections/<connection_id>/benchmark-cases/<case_id>',
    }),
    'agents_engineering_kiro_routes.py': frozenset({
        'DELETE /agents/engineering/kiro-key',
        'GET /agents/engineering/kiro',
        'POST /agents/engineering/kiro/refresh',
        'PUT /agents/engineering/kiro-key',
    }),
    'agents_engineering_judgement_routes.py': frozenset({
        'GET /agents/engineering/judgement-fable',
        'PUT /agents/engineering/judgement-fable',
    }),
    'agents_engineering_token_routes.py': frozenset({
        'POST /agents/engineering/token-connections',
        'PUT /agents/engineering/connections/<connection_id>/token',
    }),
    # The projects API and the routers it includes (shared/*_routes.py), threaded through the seam by its
    # middleware: the company persona library, a document's comments and review link (the reviewer routes are
    # BY_DESIGN), the persona copy, grounding and voice sessions, the Product tab, the Validate step, and the
    # projects' own routes. Their cases: test_cross_workspace_switch_on.py ``SWITCHED_CASES`` (S1 and S2).
    'company_personas_routes.py': frozenset({
        'DELETE /company-personas/<persona_id>',
        'GET /company-personas',
        'GET /company-personas/jobs',
        'GET /company-personas/jobs/<job_id>',
        'POST /company-personas/<persona_id>/notes',
        'POST /company-personas/<persona_id>/regenerate-avatar',
        'POST /company-personas/generate',
        'POST /company-personas/import',
        'PUT /company-personas/<persona_id>',
    }),
    'document_review_routes.py': frozenset({
        'DELETE /projects/<project_id>/documents/<document_id>/comments/<comment_id>',
        'DELETE /projects/<project_id>/documents/<document_id>/share',
        'GET /projects/<project_id>/documents/<document_id>/comments',
        'GET /projects/<project_id>/documents/<document_id>/share',
        'POST /projects/<project_id>/documents/<document_id>/comments',
        'POST /projects/<project_id>/documents/<document_id>/comments/addressed',
        'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/reopen',
        'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/replies',
        'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/resolve',
        'POST /projects/<project_id>/documents/<document_id>/share',
    }),
    # 8.00.00 (G138): a document's lineage, the project's (its reviews the scope's feedback); threaded behind the
    # projects seam (test_document_lineage_workspace.py), so pending here until the flip, as every project route.
    'document_lineage_routes.py': frozenset({
        'GET /projects/<project_id>/documents/<document_id>/lineage',
    }),
    'persona_copy_routes.py': frozenset({
        'GET /projects/<project_id>/personas/copy-sources',
        'POST /projects/<project_id>/personas/<persona_id>/promote',
        'POST /projects/<project_id>/personas/copy',
    }),
    'persona_grounding_routes.py': frozenset({
        'GET /projects/<project_id>/personas/<persona_id>/evidence-freshness',
        'POST /projects/<project_id>/personas/<persona_id>/evidence/refresh',
        'POST /projects/<project_id>/personas/evidence-pack',
    }),
    'product_source_routes.py': frozenset({
        'POST /projects/<project_id>/product-docs/<doc_id>/refresh',
        'POST /projects/<project_id>/product-docs/<doc_id>/uploaded',
        'POST /projects/<project_id>/product-docs/answers',
        'POST /projects/<project_id>/product-docs/urls',
    }),
    'project_validation_routes.py': frozenset({
        'GET /projects/<project_id>/validation',
        'POST /projects/<project_id>/validation/criteria',
        'POST /projects/<project_id>/validation/plan',
        'POST /projects/<project_id>/validation/report',
        'POST /projects/<project_id>/validation/synthetic',
        'PUT /projects/<project_id>/validation/criteria',
        'PUT /projects/<project_id>/validation/form',
    }),
    'product_proposal_routes.py': frozenset({
        'GET /projects/<project_id>/product-proposals/latest',
        'POST /projects/<project_id>/product-extract',
        'POST /projects/<project_id>/product-proposals/<proposal_id>/accept',
        'POST /projects/<project_id>/product-proposals/<proposal_id>/dismiss',
    }),
    # (The month's usage, GET /projects/voice/usage, is the deployment's admins' in any workspace: one runtime, one
    # bill; its case says so.)
    'voice_session_routes.py': frozenset({
        'GET /projects/<project_id>/personas/<persona_id>/voice-sessions',
        'GET /projects/<project_id>/personas/<persona_id>/voice-sessions/<session_id>',
        'GET /projects/voice/usage',
        'POST /projects/<project_id>/personas/<persona_id>/voice-sessions',
        'POST /projects/<project_id>/personas/<persona_id>/voice-sessions/<session_id>/end',
        'GET /projects/<project_id>/product-interview/voice-sessions',
        'GET /projects/<project_id>/product-interview/voice-sessions/<session_id>',
        'POST /projects/<project_id>/product-interview/voice-sessions',
        'POST /projects/<project_id>/product-interview/voice-sessions/<session_id>/end',
    }),
    'projects_handler.py': frozenset({
        'DELETE /projects/<project_id>',
        'DELETE /projects/<project_id>/documents/<document_id>',
        'DELETE /projects/<project_id>/jobs/<job_id>',
        'DELETE /projects/<project_id>/members/<member_sub>',
        'DELETE /projects/<project_id>/personas/<persona_id>',
        'DELETE /projects/<project_id>/product-docs/<doc_id>',
        'DELETE /projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>',
        'DELETE /projects/prioritization/rows/<row_id>',
        'GET /projects',
        'GET /projects/<project_id>',
        'GET /projects/<project_id>/documents/<document_id>/versions',
        'GET /projects/<project_id>/jobs',
        'GET /projects/<project_id>/jobs/<job_id>',
        'GET /projects/<project_id>/members',
        'GET /projects/<project_id>/members/candidates',
        'GET /projects/<project_id>/product-context',
        'GET /projects/<project_id>/product-docs',
        'GET /projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>',
        'GET /projects/<project_id>/prototypes/<document_id>/feedback',
        'GET /projects/<project_id>/prototypes/<document_id>/outline',
        'GET /projects/<project_id>/prototypes/<document_id>/pins',
        'GET /projects/<project_id>/prototypes/<document_id>/walkthrough',
        'GET /projects/prioritization',
        'GET /projects/prioritization/config',
        'PATCH /projects/prioritization',
        'PATCH /projects/prioritization/rows/<row_id>',
        'POST /projects',
        'POST /projects/<project_id>/build-prototype',
        'POST /projects/<project_id>/chat-context',
        'POST /projects/<project_id>/decisions',
        'POST /projects/<project_id>/decisions/<document_id>/pursue',
        'POST /projects/<project_id>/document',
        'POST /projects/<project_id>/documents',
        'POST /projects/<project_id>/documents/<document_id>/duplicate',
        'POST /projects/<project_id>/documents/<document_id>/quote-check',
        'POST /projects/<project_id>/documents/quote-check',
        'POST /projects/<project_id>/documents/<document_id>/persona-review',
        'POST /projects/<project_id>/documents/<document_id>/revise-from-comments',
        'POST /projects/<project_id>/documents/<document_id>/versions/<version_id>/restore',
        'POST /projects/<project_id>/documents/merge',
        'POST /projects/<project_id>/documents/suggest-brief',
        'POST /projects/<project_id>/feedback-preview',
        'POST /projects/<project_id>/members',
        'POST /projects/<project_id>/owner',
        'POST /projects/<project_id>/personas/<persona_id>/notes',
        'POST /projects/<project_id>/personas/<persona_id>/regenerate-avatar',
        'POST /projects/<project_id>/personas/generate',
        'POST /projects/<project_id>/personas/import',
        'POST /projects/<project_id>/prfaq-autofill',
        'POST /projects/<project_id>/product-docs/upload-url',
        'POST /projects/<project_id>/product-report',
        'POST /projects/<project_id>/prototypes/<document_id>/drafts',
        'POST /projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>/apply',
        'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/reopen',
        'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/replies',
        'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/resolve',
        'POST /projects/<project_id>/prototypes/<document_id>/pins/addressed',
        'POST /projects/<project_id>/prototypes/<document_id>/pins/resolve',
        'POST /projects/<project_id>/prototypes/<document_id>/walkthrough/draft',
        'POST /projects/<project_id>/research',
        'POST /projects/<project_id>/research/suggest-questions',
        'POST /projects/prioritization/rows',
        'POST /projects/prioritization/rows/compose',
        'PUT /projects/<project_id>',
        'PUT /projects/<project_id>/decisions/<document_id>',
        'PUT /projects/<project_id>/documents/<document_id>',
        'PUT /projects/<project_id>/members/<member_sub>',
        'PUT /projects/<project_id>/personas/<persona_id>',
        'PUT /projects/<project_id>/personas/<persona_id>/protection',
        'PUT /projects/<project_id>/product-context',
        'PUT /projects/<project_id>/prototypes/<document_id>/walkthrough',
        'PUT /projects/<project_id>/visibility',
        'PUT /projects/prioritization',
        'PUT /projects/prioritization/config',
        'PUT /projects/prioritization/rows/<row_id>/lineage-ack',
    }),
    # The settings API's routes on the seam (``CONTEXT_ROUTES``: the company context, a person's objectives, the design
    # system; ``INBOX_ROUTES``: the email inbox). Their cases: test_cross_workspace_switch_on.py (S3),
    # test_company_context_workspace.py and test_email_inbox_workspace.py.
    'settings_handler.py': frozenset({
        'DELETE /settings/design-system/references/<ref_id>',
        'GET /settings/company-context',
        'GET /settings/design-system',
        'GET /settings/email-inbox',
        'GET /settings/my-context',
        'POST /settings/design-system/logo',
        'POST /settings/design-system/references',
        'POST /settings/design-system/references/<ref_id>/apply',
        'POST /settings/design-system/references/<ref_id>/logo',
        'POST /settings/design-system/references/<ref_id>/refresh',
        'POST /settings/email-inbox/feedback-type-dimension',
        'PUT /settings/company-context',
        'PUT /settings/design-system',
        'PUT /settings/design-system/integrations',
        'PUT /settings/email-inbox',
        'PUT /settings/my-context',
    }),
}

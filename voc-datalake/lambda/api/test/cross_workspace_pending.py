"""The routes not yet keyed by workspace, each by name, with the phase that moves it (docs/multi-workspace.md,
"Phases"; the suite: test_cross_workspace_routes.py).

Every route is listed by name, so a new route in any of these files fails the suite until someone classifies it,
and the lists only shrink: the change that makes a route resolve the workspace deletes it here and gives it its
two-workspace case (cross_workspace_worlds.py ``CASES``) in the same change, or the suite fails. ``PHASE_2`` is the
data path (feedback, its imports, sources and read APIs, the public forms and ballots); ``PHASE_3`` everything else
(configuration, projects, the assistant, memory, agents, MCP, logs). A comment above a file says what else its move
involves.
"""
from __future__ import annotations

PHASE_2: dict[str, frozenset[str]] = {
    # The room votes (7.301.00): the facilitator routes take the projects API's seam (shared/project_request_scope.py),
    # off until the flip like every project route, and the public ballot finds the workspace from its VOTE#{id} routing
    # row. Their two-workspace cases, with the seam on: test_ballots_routes_workspace.py; the flip moves the facilitator routes into CASES.
    'ballots_handler.py': frozenset({
        'GET /voting-sessions',
        'GET /voting-sessions/<session_id>',
        'GET /voting-sessions/<session_id>/config',
        'POST /voting-sessions',
        'POST /voting-sessions/<session_id>/close',
        'POST /voting-sessions/<session_id>/submit',
    }),
    # The public form routes find the workspace from FORM#{id}.
    # (The signed-in routes resolve X-Workspace-Id, `_request_scope`, and have their cases since 7.72.02.)
    'feedback_form_handler.py': frozenset({
        'GET /feedback-forms/<form_id>/config',
        'GET /feedback-forms/<form_id>/iframe',
        'POST /feedback-forms/<form_id>/submit',
        'POST /feedback-forms/<form_id>/events',
    }),
}

PHASE_3: dict[str, frozenset[str]] = {
    # Also POST /mcp/global (mcp_global_handler.py, not a route resolver: test_route_admin_gates.py
    # NON_RESOLVER_HANDLERS), which the inventory cannot list: its token row pins the workspace it was minted in.
    # Since 7.80.00 (3g3-a) the agents and workflows routes resolve X-Workspace-Id (cross_workspace_worlds.py CASES).
    # What stays here: the engineering agents' routes (Bug fixer, Feature builder: the deployment's agents with
    # engineering settings, their ISSUE_RUN# claims in voc-agents, 3g3-c; until then their runs take only the
    # deployment's feedback, D8), the engineering flow templates, and the plans' reads and actions (the assistant's
    # plan mode: each plan is its approver's, its workspace on its META since 7.29.00).
    # 3g3-c (shared/engineering_workspace.py): behind the projects seam, as the projects routes; with it on, the
    # hard cap's GET/PUT /agents/engineering/settings act on the workspace the header names
    # (test_engineering_settings_workspace.py) and every other engineering route answers 409 not_per_workspace_yet in
    # one; they leave this list at the flip, when the seam leaves cross_workspace_closure.py SEAMS_OFF.
    'agents_handler.py': frozenset({
        'DELETE /agents/plans/<plan_id>',
        # The engineering agents' routes (voc-autonomous, merged in 7.35.00): administrators only, the deployment's
        # engineering runs, flows' runs, connections, skills and spend; with the other agents routes, phase 3.
        'DELETE /agents/engineering/connections/<connection_id>',
        'DELETE /agents/engineering/connections/<connection_id>/ci-attestation',
        # The deployment's GitHub Apps (7.45.00, engineering/connectors/github_apps.py): its connections' Apps, their
        # setup states and their parameters, the deployment's until 3g3 (docs/multi-workspace.md).
        'DELETE /agents/engineering/github-apps/<app_id>',
        'GET /agents/engineering/github-apps',
        'POST /agents/engineering/github-apps/<app_id>/check',
        'POST /agents/engineering/github-apps/<app_id>/install',
        'POST /agents/engineering/github-apps/conversions',
        'POST /agents/engineering/github-apps/installations',
        'POST /agents/engineering/github-apps/manifest',
        # Any public repository (7.57.00): its read-only connections, the forks and (7.58.00) their owners' licence
        # acknowledgements: the deployment's until 3g3.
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
        # The run requests (7.53.00, engineering/run_requests.py: WS#default#RUNREQ#queue), the deployment's like the
        # runs they ask for.
        'GET /agents/engineering/requests',
        'GET /agents/engineering/requests/automations',
        'POST /agents/engineering/requests',
        'POST /agents/engineering/requests/<request_id>/confirm',
        'POST /agents/engineering/requests/<request_id>/decline',
        # The deployment's GitHub Issues source as its connections configure it (7.50.02, engineering/connectors/
        # issues_sync.py): the deployment's source (D8), with the connections until 3g3.
        'GET /agents/engineering/issues-source',
        # Readiness (7.50.00, engineering/readiness.py): the deployment's connections, images, quotas and agents.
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
        # The engineering flow templates (the bundle's, administrators only where the engineering agents are on).
        'GET /workflows/templates',
        'GET /agents/plans',
        'GET /agents/plans/<plan_id>',
        # POST /agents/plans resolves its workspace since 7.29.00 (cross_workspace_worlds.py CASES).
        'POST /agents/plans/<plan_id>/cancel',
        'POST /agents/plans/<plan_id>/steps/<step_id>/approve',
        'POST /agents/plans/<plan_id>/steps/<step_id>/decline',
    }),
    # The engineering setup guide's progress (7.50.00, included by agents_handler.py): behind the projects seam since
    # 3g3-c, the workspace's own with it on (test_engineering_settings_workspace.py), the deployment's until the flip.
    'agents_engineering_setup_routes.py': frozenset({
        'GET /agents/engineering/setup',
        'PUT /agents/engineering/setup',
    }),
    # The run workspace (7.51.00, included by agents_handler.py): the deployment's engineering runs (their RUNLIST#
    # rows, transcripts, patches and gate records), so it moves with the engineering agents in 3g3.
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
    # The knowledge flows (7.52.00, included by agents_handler.py): a repository connection's knowledge pack, its
    # tenets and their docs' pull request, in the engineering agents' own partitions of the deployment, so they move
    # with the agents in 3g3.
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
    # The Registry, the gates, the assertions and a flow's expansion (7.52.00, included by agents_handler.py): the
    # engineering agents' and their flows', the deployment's until 3g3-c. (An automation's pause and resume resolve the
    # workspace since 7.80.00, 3g3-a: cross_workspace_worlds.py CASES.)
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
        # (7.58.00) A role's model in this deployment: one SETTINGS#engineering ROLE_MODELS row beside the hard cap's,
        # an administrator's, deployment-wide like the agents it sets.
        'PUT /agents/engineering/registry/<role>/model',
    }),
    # The scheduled cross-run Learn pass's weekly record (7.53.00, included by agents_handler.py): the deployment's
    # flows' records (ws/default/learn/), so it moves with the engineering agents in 3g3.
    'agents_engineering_learn_routes.py': frozenset({'GET /agents/engineering/learn'}),
    # A repository connected with a fine-grained token (7.60.00): a connection, the deployment's like every one (D8),
    # until the connections move in 3g3 (docs/multi-workspace.md).
    'agents_engineering_token_routes.py': frozenset({
        'POST /agents/engineering/token-connections',
        'PUT /agents/engineering/connections/<connection_id>/token',
    }),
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
    # A review link finds its workspace from its share id.
    'document_review_routes.py': frozenset({
        'DELETE /projects/<project_id>/documents/<document_id>/comments/<comment_id>',
        'DELETE /projects/<project_id>/documents/<document_id>/share',
        'GET /projects/<project_id>/documents/<document_id>/comments',
        'GET /projects/<project_id>/documents/<document_id>/share',
        'GET /review/<share_id>',
        'POST /projects/<project_id>/documents/<document_id>/comments',
        'POST /projects/<project_id>/documents/<document_id>/comments/addressed',
        'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/reopen',
        'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/replies',
        'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/resolve',
        'POST /projects/<project_id>/documents/<document_id>/share',
        'POST /review/<share_id>/comments',
        'POST /review/<share_id>/comments/<comment_id>/replies',
    }),
    'feature_boards_routes.py': frozenset({
        'DELETE /feature-requests/boards/<board_ref>',
        'GET /feature-requests/boards',
        'GET /feature-requests/boards/<board_ref>',
        'POST /feature-requests/boards',
        'PUT /feature-requests/boards/<board_ref>',
    }),
    'feature_requests_insights_routes.py': frozenset({
        'GET /feature-requests/insights',
        'POST /feature-requests/insights/enrich',
    }),
    'feature_requests_routes.py': frozenset({
        'DELETE /feature-requests/<request_id>',
        'DELETE /feature-requests/<request_id>/supports/<support_id>',
        'GET /feature-requests',
        'GET /feature-requests/<request_id>',
        'POST /feature-requests',
        'POST /feature-requests/<request_id>/promote',
        'POST /feature-requests/<request_id>/supports',
        'PUT /feature-requests/<request_id>',
        'PUT /feature-requests/<request_id>/status',
        'PUT /feature-requests/<request_id>/supports/<support_id>',
    }),
    'feature_requests_search_routes.py': frozenset({
        'GET /feature-requests/search',
    }),
    # A token is minted inside a workspace and pins it.
    # The public unsubscribe finds the workspace from its token.
    'participants_ask_routes.py': frozenset({
        'DELETE /participants/asks/<ask_id>',
        'DELETE /participants/projects/<project_id>/lists/<list_id>',
        'DELETE /participants/projects/<project_id>/people/<person_id>',
        'GET /participants/asks',
        'GET /participants/asks/<ask_id>',
        'GET /participants/projects/<project_id>',
        'POST /participants/asks',
        'POST /participants/asks/<ask_id>/cancel',
        'POST /participants/projects/<project_id>',
        'POST /unsubscribe',
    }),
    'participants_routes.py': frozenset({
        'DELETE /participants/lists/<list_id>',
        'DELETE /participants/lists/<list_id>/members/<person_id>',
        'DELETE /participants/people/<person_id>',
        'GET /participants/lists',
        'GET /participants/lists/<list_id>',
        'GET /participants/people',
        'GET /participants/people/<person_id>',
        'GET /participants/settings',
        'POST /participants/lists',
        'POST /participants/lists/<list_id>/members',
        'POST /participants/people',
        'PUT /participants/lists/<list_id>',
        'PUT /participants/people/<person_id>',
        'PUT /participants/settings',
    }),
    'persona_copy_routes.py': frozenset({
        'GET /projects/<project_id>/personas/copy-sources',
        'POST /projects/<project_id>/personas/<persona_id>/promote',
        'POST /projects/<project_id>/personas/copy',
    }),
    # 7.64.00: a persona's evidence pack, freshness and refresh, the project's (and its feedback the deployment's).
    'persona_grounding_routes.py': frozenset({
        'GET /projects/<project_id>/personas/<persona_id>/evidence-freshness',
        'POST /projects/<project_id>/personas/<persona_id>/evidence/refresh',
        'POST /projects/<project_id>/personas/evidence-pack',
    }),
    # 7.104.00: the Product tab's sources, the project's. Threaded behind the projects seam since 7.106.00 (3h-S3b):
    # they act deployment-wide in production until the flip (3h-S12), so they stay pending here.
    'product_source_routes.py': frozenset({
        'POST /projects/<project_id>/product-docs/<doc_id>/refresh',
        'POST /projects/<project_id>/product-docs/<doc_id>/uploaded',
        'POST /projects/<project_id>/product-docs/answers',
        'POST /projects/<project_id>/product-docs/urls',
    }),
    # 7.68.00: the Validate step, the project's (its pin form and its answers the deployment's, as every prototype's);
    # threaded behind the projects seam since 7.296.00 but its card (3h-S7), so pending here until the flip.
    'project_validation_routes.py': frozenset({
        'GET /projects/<project_id>/validation',
        'POST /projects/<project_id>/validation/criteria',
        'POST /projects/<project_id>/validation/plan',
        'POST /projects/<project_id>/validation/report',
        'POST /projects/<project_id>/validation/synthetic',
        'PUT /projects/<project_id>/validation/criteria',
        'PUT /projects/<project_id>/validation/form',
    }),
    # The Product tab's extract and proposals (7.104.00): a project's rows, which move with projects (3h).
    'product_proposal_routes.py': frozenset({
        'GET /projects/<project_id>/product-proposals/latest',
        'POST /projects/<project_id>/product-extract',
        'POST /projects/<project_id>/product-proposals/<proposal_id>/accept',
        'POST /projects/<project_id>/product-proposals/<proposal_id>/dismiss',
    }),
    # The voice sessions (7.69.00): a project persona's sessions move with projects (threaded behind the projects seam
    # since 7.295.00, so pending here until the flip); the month's usage stays the deployment's (one runtime, one bill).
    'voice_session_routes.py': frozenset({
        'GET /projects/<project_id>/personas/<persona_id>/voice-sessions',
        'GET /projects/<project_id>/personas/<persona_id>/voice-sessions/<session_id>',
        'GET /projects/voice/usage',
        'POST /projects/<project_id>/personas/<persona_id>/voice-sessions',
        'POST /projects/<project_id>/personas/<persona_id>/voice-sessions/<session_id>/end',
        # The product interview (7.104.00): its sessions move with projects too.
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
    # Settings and models (the brand, the resolved problems, and since 7.08.00 the categories, dimensions and
    # sources, and since 7.13.00 the category reprocess, are workspace-scoped). The categories' generate stays the
    # deployment's for now. The company context, a person's objectives and the design system (``CONTEXT_ROUTES``; a
    # website reference refused by name in a workspace) take their scope from the projects seam, so they stay
    # here until the flip (3h-S12) turns it on; their two-workspace cases, with the seam on, are
    # test_company_context_workspace.py's. So do the email inbox's (``INBOX_ROUTES``, E1): their cases are
    # test_email_inbox_workspace.py's.
    'settings_handler.py': frozenset({
        'DELETE /settings/design-system/references/<ref_id>',
        'GET /settings/company-context',
        'GET /settings/design-system',
        'GET /settings/email-inbox',
        'GET /settings/erasure',
        'GET /settings/jobs/<job_id>',
        'GET /settings/model',
        'GET /settings/model/capacity',
        'GET /settings/my-briefing',
        'GET /settings/my-briefing/brief',
        'GET /settings/my-context',
        'POST /settings/categories/generate',
        'POST /settings/design-system/logo',
        'POST /settings/design-system/references',
        'POST /settings/design-system/references/<ref_id>/apply',
        'POST /settings/design-system/references/<ref_id>/logo',
        'POST /settings/design-system/references/<ref_id>/refresh',
        'POST /settings/email-inbox/feedback-type-dimension',
        'POST /settings/erasure',
        'POST /settings/model/test',
        'POST /settings/my-briefing/refresh',
        'PUT /settings/company-context',
        'PUT /settings/design-system',
        'PUT /settings/design-system/integrations',
        'PUT /settings/email-inbox',
        'PUT /settings/model',
        'PUT /settings/my-briefing',
        'PUT /settings/my-briefing/cards',
        'PUT /settings/my-context',
    }),
    # The deployment's accounts stay the users API's, a person's category access and flags become per workspace.
    'users_handler.py': frozenset({
        'DELETE /users/<username>',
        'GET /users',
        'GET /users/<username>/category-access',
        'GET /users/me/ai-mode',
        'POST /users',
        'POST /users/<username>/reset-password',
        'PUT /users/<username>',
        'PUT /users/<username>/category-access',
        'PUT /users/<username>/disable',
        'PUT /users/<username>/enable',
        'PUT /users/<username>/flags',
        'PUT /users/<username>/group',
        # An administrator's own way of working (7.50.02: the engineering Set up dialog's "Set mine to AI-driven").
        'PUT /users/me/ai-mode',
    }),
}

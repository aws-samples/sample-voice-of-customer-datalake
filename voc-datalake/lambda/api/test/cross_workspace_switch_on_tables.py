"""The switch-on tables: every route cross_workspace_pending.py lists, classified as a deployment born with
``-c workspacesNative=true`` (the projects seam on: shared/project_request_scope.py ``RESOLVE``) serves it, in exactly
one table (the owner's workspace-bounds proof). test_cross_workspace_switch_on.py holds each route to its table: a
route that resolves the workspace with the seam on has its two-workspace case (``SWITCHED_CASES``, written slice by
slice: ``CASES_TO_WRITE`` names the slice of each one not written yet, and only shrinks), and every other one is named
here with its reason. Generated once from cross_workspace_pending.py by explicit
rules and kept by hand from then on: a new pending route fails the suite until it is placed here.
"""
from __future__ import annotations

#: The routes that act in the workspace with the seam on whose case is not written yet, by slice
#: (S1 projects_handler.py, S2 the routers under its middleware, S3 settings, ballots and
#: engineering settings; W4 the engineering agents, every workspace's own since 8.00.00: their isolation is
#: test_engineering_settings_workspace.py's and test_engineering_workspace_scope.py's until their cases land here).
#: Each leaves this table in the change that adds its case.
CASES_TO_WRITE: dict[tuple[str, str], str] = {
    ('agents_engineering_knowledge_routes.py', 'GET /agents/engineering/docs/<connection_id>/preview'): 'W4',
    ('agents_engineering_knowledge_routes.py', 'GET /agents/engineering/knowledge/<connection_id>'): 'W4',
    ('agents_engineering_knowledge_routes.py', 'GET /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>'): 'W4',
    ('agents_engineering_knowledge_routes.py', 'GET /agents/engineering/tenets/<connection_id>'): 'W4',
    ('agents_engineering_knowledge_routes.py', 'GET /agents/engineering/tenets/<connection_id>/versions/<version>'): 'W4',
    ('agents_engineering_knowledge_routes.py', 'POST /agents/engineering/docs/<connection_id>/publish'): 'W4',
    ('agents_engineering_knowledge_routes.py', 'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/approve'): 'W4',
    ('agents_engineering_knowledge_routes.py', 'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/reject'): 'W4',
    ('agents_engineering_knowledge_routes.py', 'POST /agents/engineering/tenets/<connection_id>/versions/<version>/accept'): 'W4',
    ('agents_engineering_knowledge_routes.py', 'POST /agents/engineering/tenets/<connection_id>/versions/<version>/reject'): 'W4',
    ('agents_engineering_learn_routes.py', 'GET /agents/engineering/learn'): 'W4',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/assertions'): 'W4',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/gates'): 'W4',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/gates/briefs/<brief_id>'): 'W4',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/registry'): 'W4',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/registry/<card>'): 'W4',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/skill-library'): 'W4',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/skill-library/<name>'): 'W4',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/templates/<kind>/<template_id>/source'): 'W4',
    ('agents_engineering_registry_routes.py', 'GET /workflows/<workflow_id>/expanded'): 'W4',
    ('agents_engineering_registry_routes.py', 'POST /agents/engineering/registry/cards'): 'W4',
    ('agents_engineering_registry_routes.py', 'PUT /agents/engineering/registry/<role>/model'): 'W4',
    ('agents_engineering_kiro_routes.py', 'DELETE /agents/engineering/kiro-key'): 'W4',
    ('agents_engineering_kiro_routes.py', 'GET /agents/engineering/kiro'): 'W4',
    ('agents_engineering_judgement_routes.py', 'GET /agents/engineering/judgement-fable'): 'W4',
    ('agents_engineering_judgement_routes.py', 'PUT /agents/engineering/judgement-fable'): 'W4',
    ('agents_engineering_kiro_routes.py', 'POST /agents/engineering/kiro/refresh'): 'W4',
    ('agents_engineering_kiro_routes.py', 'PUT /agents/engineering/kiro-key'): 'W4',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/changes'): 'W4',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/changes/file'): 'W4',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/files'): 'W4',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/gate'): 'W4',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/memory'): 'W4',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/thread'): 'W4',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/thread/<ref>'): 'W4',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/assertions'): 'W4',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/retrospective'): 'W4',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/runs'): 'W4',
    ('agents_engineering_run_routes.py', 'POST /agents/engineering/<run_id>/restart'): 'W4',
    ('agents_engineering_run_routes.py', 'POST /agents/engineering/<run_id>/steer'): 'W4',
    ('agents_engineering_token_routes.py', 'POST /agents/engineering/token-connections'): 'W4',
    ('agents_engineering_token_routes.py', 'PUT /agents/engineering/connections/<connection_id>/token'): 'W4',
    ('agents_handler.py', 'DELETE /agents/engineering/connections/<connection_id>'): 'W4',
    ('agents_handler.py', 'DELETE /agents/engineering/connections/<connection_id>/ci-attestation'): 'W4',
    ('agents_handler.py', 'DELETE /agents/engineering/github-apps/<app_id>'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/<run_id>'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/<run_id>/board'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/<run_id>/conversation'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/<run_id>/reports'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/<run_id>/reports/<level>/<subject>'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/connections'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/github-apps'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/issues-source'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/public-repositories'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/readiness'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/requests'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/requests/automations'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/scorecards/<role>'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/skills'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/skills/<role>/template'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/skills/<role>/versions'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/skills/<role>/versions/<version>'): 'W4',
    ('agents_handler.py', 'GET /agents/engineering/spend'): 'W4',
    ('agents_handler.py', 'GET /workflows/templates'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/<run_id>/go'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/<run_id>/messages'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/<run_id>/reactions'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/<run_id>/signals'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/<run_id>/stop'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/connections/<connection_id>/ci-attestation'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/connections/<connection_id>/fork'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/github-apps/<app_id>/check'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/github-apps/<app_id>/install'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/github-apps/conversions'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/github-apps/installations'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/github-apps/manifest'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/public-connections'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/requests'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/requests/<request_id>/confirm'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/requests/<request_id>/decline'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/runs'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/template/adopt'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/versions'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/versions/<version>/accept'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/versions/<version>/benchmark'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/versions/<version>/reject'): 'W4',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/versions/<version>/rollback'): 'W4',
    ('agents_handler.py', 'PUT /agents/engineering/connections/<connection_id>'): 'W4',
    ('agents_handler.py', 'PUT /agents/engineering/connections/<connection_id>/issues'): 'W4',
    ('agents_handler.py', 'PUT /agents/engineering/connections/<connection_id>/upstream'): 'W4',
}

#: Still the deployment's with the seam on: outside a workspace they act on the deployment's own rows, and inside one
#: they are refused by name (409 not_per_workspace_yet; Promote's 400 shared_in_every_workspace), by their own
#: handlers, after resolving the workspace only to refuse (the scan does not count them as resolving:
#: cross_workspace_closure.py REFUSALS_ONLY). Held by test_cross_workspace_switch_on_reasons.py: naming B answers the
#: one 404, as a made-up workspace, inside A the refusal with its code, nothing changes.
NOT_YET_SWITCHED: dict[tuple[str, str], str] = {
    ('feature_requests_routes.py', 'POST /feature-requests/<request_id>/promote'): 'Promote writes the shared participants (B2b): 400 shared_in_every_workspace in a workspace',
}

#: Deployment-wide on purpose, or routed by a row rather than the header, with the seam on: they act on the store
#: every place shares. test_cross_workspace_switch_on_reasons.py checks that each answers nothing of B's and changes
#: no row of B's when a request names B, and inside A; a check that looks for B's marks cannot see B's rows in a
#: shared store: it proves the header is not followed, not that the store is bounded.
BY_DESIGN_SWITCHED: dict[tuple[str, str], str] = {
    ('ballots_handler.py', 'GET /voting-sessions/<session_id>/config'): 'a public ballot route: the workspace comes from the VOTE# routing row, never a header',
    ('ballots_handler.py', 'POST /voting-sessions/<session_id>/submit'): 'a public ballot route: the workspace comes from the VOTE# routing row, never a header',
    ('document_review_routes.py', 'GET /review/<share_id>'): "a reviewer route: the workspace comes from the share's routing row (a reviewer is outside it)",
    ('document_review_routes.py', 'POST /review/<share_id>/comments'): "a reviewer route: the workspace comes from the share's routing row (a reviewer is outside it)",
    ('document_review_routes.py', 'POST /review/<share_id>/comments/<comment_id>/replies'): "a reviewer route: the workspace comes from the share's routing row (a reviewer is outside it)",
    ('feedback_form_handler.py', 'GET /feedback-forms/<form_id>/config'): 'a public form route: the workspace comes from the FORM# routing row, never a header',
    ('feedback_form_handler.py', 'GET /feedback-forms/<form_id>/iframe'): 'a public form route: the workspace comes from the FORM# routing row, never a header',
    ('feedback_form_handler.py', 'POST /feedback-forms/<form_id>/events'): 'a public form route: the workspace comes from the FORM# routing row, never a header',
    ('feedback_form_handler.py', 'POST /feedback-forms/<form_id>/submit'): 'a public form route: the workspace comes from the FORM# routing row, never a header',
    ('users_handler.py', 'DELETE /users/<username>'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
    ('users_handler.py', 'GET /users'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
    ('users_handler.py', 'GET /users/me/ai-mode'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
    ('users_handler.py', 'POST /users'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
    ('users_handler.py', 'POST /users/<username>/reset-password'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
    ('users_handler.py', 'PUT /users/<username>'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
    ('users_handler.py', 'PUT /users/<username>/disable'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
    ('users_handler.py', 'PUT /users/<username>/enable'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
    ('users_handler.py', 'PUT /users/<username>/flags'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
    ('users_handler.py', 'PUT /users/<username>/group'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
    ('users_handler.py', 'PUT /users/me/ai-mode'): "the deployment's accounts (the users API): one pool of accounts for every workspace",
}

#: Still the deployment's with the seam on, not by design: not built for a workspace yet, so a member of any
#: workspace acts on the deployment's shared rows through them. Each names the slice that moves it (in
#: parentheses). test_cross_workspace_switch_on_reasons.py's check (nothing of B's answered or changed, naming B and
#: inside A) cannot see B's rows in a shared store either.
#: On the owner's list of what's left, beside the route split.
NOT_BUILT: dict[tuple[str, str], str] = {
    ('agents_handler.py', 'DELETE /agents/plans/<plan_id>'): "the assistant's plans, per workspace (3g3): each plan is its approver's, the deployment's today",
    ('agents_handler.py', 'GET /agents/plans'): "the assistant's plans, per workspace (3g3): each plan is its approver's, the deployment's today",
    ('agents_handler.py', 'GET /agents/plans/<plan_id>'): "the assistant's plans, per workspace (3g3): each plan is its approver's, the deployment's today",
    ('agents_handler.py', 'POST /agents/plans/<plan_id>/cancel'): "the assistant's plans, per workspace (3g3): each plan is its approver's, the deployment's today",
    ('agents_handler.py', 'POST /agents/plans/<plan_id>/steps/<step_id>/approve'): "the assistant's plans, per workspace (3g3): each plan is its approver's, the deployment's today",
    ('agents_handler.py', 'POST /agents/plans/<plan_id>/steps/<step_id>/decline'): "the assistant's plans, per workspace (3g3): each plan is its approver's, the deployment's today",
    ('participants_ask_routes.py', 'DELETE /participants/asks/<ask_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_ask_routes.py', 'DELETE /participants/projects/<project_id>/lists/<list_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_ask_routes.py', 'DELETE /participants/projects/<project_id>/people/<person_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_ask_routes.py', 'GET /participants/asks'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_ask_routes.py', 'GET /participants/asks/<ask_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_ask_routes.py', 'GET /participants/projects/<project_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_ask_routes.py', 'POST /participants/asks'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_ask_routes.py', 'POST /participants/asks/<ask_id>/cancel'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_ask_routes.py', 'POST /participants/projects/<project_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_ask_routes.py', 'POST /unsubscribe'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'DELETE /participants/lists/<list_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'DELETE /participants/lists/<list_id>/members/<person_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'DELETE /participants/people/<person_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'GET /participants/lists'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'GET /participants/lists/<list_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'GET /participants/people'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'GET /participants/people/<person_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'GET /participants/settings'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'POST /participants/lists'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'POST /participants/lists/<list_id>/members'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'POST /participants/people'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'PUT /participants/lists/<list_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'PUT /participants/people/<person_id>'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('participants_routes.py', 'PUT /participants/settings'): "the participants stores, per workspace (B2b: SHARED_STORES_SPLIT, the deployment's today)",
    ('settings_handler.py', 'GET /settings/erasure'): "the erasure job's request, per workspace (3g's erasure slice)",
    ('settings_handler.py', 'GET /settings/jobs/<job_id>'): "the settings jobs' status, per workspace (phase 3's settings slice)",
    ('settings_handler.py', 'GET /settings/model'): "the model settings, per workspace (phase 3's settings slice)",
    ('settings_handler.py', 'GET /settings/model/capacity'): "the model settings, per workspace (phase 3's settings slice)",
    ('settings_handler.py', 'GET /settings/my-briefing'): "a person's briefing, per workspace (phase 3's settings slice)",
    ('settings_handler.py', 'GET /settings/my-briefing/brief'): "a person's briefing, per workspace (phase 3's settings slice)",
    ('settings_handler.py', 'POST /settings/categories/generate'): "the categories' generate, per workspace (phase 3's settings slice)",
    ('settings_handler.py', 'POST /settings/erasure'): "the erasure job's request, per workspace (3g's erasure slice)",
    ('settings_handler.py', 'POST /settings/model/test'): "the model settings, per workspace (phase 3's settings slice)",
    ('settings_handler.py', 'POST /settings/my-briefing/refresh'): "a person's briefing, per workspace (phase 3's settings slice)",
    ('settings_handler.py', 'PUT /settings/model'): "the model settings, per workspace (phase 3's settings slice)",
    ('settings_handler.py', 'PUT /settings/my-briefing'): "a person's briefing, per workspace (phase 3's settings slice)",
    ('settings_handler.py', 'PUT /settings/my-briefing/cards'): "a person's briefing, per workspace (phase 3's settings slice)",
}

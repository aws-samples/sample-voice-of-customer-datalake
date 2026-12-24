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
#: engineering settings). Each leaves this table in the change that adds its case: empty since S3.
CASES_TO_WRITE: dict[tuple[str, str], str] = {
}

#: Still the deployment's with the seam on: outside a workspace they act on the deployment's own rows, and inside one
#: they are refused by name (409 not_per_workspace_yet; Promote's 400 shared_in_every_workspace), by their own
#: handlers, after resolving the workspace only to refuse (the scan does not count them as resolving:
#: cross_workspace_closure.py REFUSALS_ONLY). Held by test_cross_workspace_switch_on_reasons.py: naming B answers the
#: one 404, as a made-up workspace, inside A the refusal with its code, nothing changes.
NOT_YET_SWITCHED: dict[tuple[str, str], str] = {
    ('agents_engineering_knowledge_routes.py', 'GET /agents/engineering/docs/<connection_id>/preview'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_knowledge_routes.py', 'GET /agents/engineering/knowledge/<connection_id>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_knowledge_routes.py', 'GET /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_knowledge_routes.py', 'GET /agents/engineering/tenets/<connection_id>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_knowledge_routes.py', 'GET /agents/engineering/tenets/<connection_id>/versions/<version>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_knowledge_routes.py', 'POST /agents/engineering/docs/<connection_id>/publish'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_knowledge_routes.py', 'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/approve'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_knowledge_routes.py', 'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/reject'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_knowledge_routes.py', 'POST /agents/engineering/tenets/<connection_id>/versions/<version>/accept'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_knowledge_routes.py', 'POST /agents/engineering/tenets/<connection_id>/versions/<version>/reject'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_learn_routes.py', 'GET /agents/engineering/learn'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/assertions'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/gates'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/gates/briefs/<brief_id>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/registry'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/registry/<card>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/skill-library'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/skill-library/<name>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'GET /agents/engineering/templates/<kind>/<template_id>/source'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'GET /workflows/<workflow_id>/expanded'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'POST /agents/engineering/registry/cards'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_registry_routes.py', 'PUT /agents/engineering/registry/<role>/model'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_kiro_routes.py', 'DELETE /agents/engineering/kiro-key'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_kiro_routes.py', 'GET /agents/engineering/kiro'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_judgement_routes.py', 'GET /agents/engineering/judgement-fable'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_judgement_routes.py', 'PUT /agents/engineering/judgement-fable'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_kiro_routes.py', 'POST /agents/engineering/kiro/refresh'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_kiro_routes.py', 'PUT /agents/engineering/kiro-key'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/changes'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/changes/file'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/files'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/gate'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/memory'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/thread'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/agents/<agent_id>/thread/<ref>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/assertions'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/<run_id>/retrospective'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'GET /agents/engineering/runs'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'POST /agents/engineering/<run_id>/restart'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_run_routes.py', 'POST /agents/engineering/<run_id>/steer'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_token_routes.py', 'POST /agents/engineering/token-connections'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_engineering_token_routes.py', 'PUT /agents/engineering/connections/<connection_id>/token'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'DELETE /agents/engineering/connections/<connection_id>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'DELETE /agents/engineering/connections/<connection_id>/ci-attestation'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'DELETE /agents/engineering/github-apps/<app_id>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/<run_id>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/<run_id>/board'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/<run_id>/conversation'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/<run_id>/reports'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/<run_id>/reports/<level>/<subject>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/connections'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/github-apps'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/issues-source'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/public-repositories'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/readiness'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/requests'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/requests/automations'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/scorecards/<role>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/skills'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/skills/<role>/template'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/skills/<role>/versions'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/skills/<role>/versions/<version>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /agents/engineering/spend'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'GET /workflows/templates'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/<run_id>/go'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/<run_id>/messages'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/<run_id>/reactions'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/<run_id>/signals'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/<run_id>/stop'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/connections/<connection_id>/ci-attestation'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/connections/<connection_id>/fork'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/github-apps/<app_id>/check'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/github-apps/<app_id>/install'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/github-apps/conversions'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/github-apps/installations'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/github-apps/manifest'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/public-connections'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/requests'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/requests/<request_id>/confirm'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/requests/<request_id>/decline'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/runs'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/template/adopt'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/versions'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/versions/<version>/accept'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/versions/<version>/benchmark'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/versions/<version>/reject'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'POST /agents/engineering/skills/<role>/versions/<version>/rollback'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'PUT /agents/engineering/connections/<connection_id>'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'PUT /agents/engineering/connections/<connection_id>/issues'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
    ('agents_handler.py', 'PUT /agents/engineering/connections/<connection_id>/upstream'): 'the engineering agents (3g3-c): 409 not_per_workspace_yet in a workspace',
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

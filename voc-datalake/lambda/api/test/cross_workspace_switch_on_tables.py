"""The switch-on tables: every route cross_workspace_pending.py lists (behind the projects switch), classified as a
deployment born with ``-c workspacesNative=true`` (the projects seam on: shared/project_request_scope.py ``RESOLVE``)
serves it, in exactly one table (the owner's workspace-bounds proof). test_cross_workspace_switch_on.py holds each route
to its table: a route that resolves the workspace with the seam on has its two-workspace case (``SWITCHED_CASES``,
written slice by slice: ``CASES_TO_WRITE`` names the slice of each one not written yet, and only shrinks), and every
other one is named here with its reason. A new route behind the switch fails the suite until it is placed here.
``BY_DESIGN_SWITCHED`` is the one table of by-design routes (test_cross_workspace_routes.py ``BY_DESIGN``), not of
routes behind the switch: their no-leak check with the seam on.
"""
from __future__ import annotations

from test_cross_workspace_routes import BY_DESIGN  # the dict alone: its tests are not collected twice

#: The routes that act in the workspace with the seam on whose case is not written yet, by slice
#: (S1 projects_handler.py, S2 the routers under its middleware, S3 settings, ballots and
#: engineering settings; W4 the engineering agents, every workspace's own since 8.00.00: their cases are
#: engineering_cross_workspace.py's ``ENGINEERING_CASES``, run by test_cross_workspace_case_tables.py; since W7c the
#: routes that call GitHub too, against its fake GitHub, and the MCP tool's run request, sent as that server sends it).
#: Each leaves this table in the change that adds its case.
CASES_TO_WRITE: dict[tuple[str, str], str] = {
}

#: Still the deployment's with the seam on: outside a workspace they act on the deployment's own rows, and inside one
#: they are refused by name (409 not_per_workspace_yet), by their own
#: handlers, after resolving the workspace only to refuse (the scan does not count them as resolving:
#: cross_workspace_closure.py REFUSALS_ONLY). Held by test_cross_workspace_switch_on_reasons.py: naming B answers the
#: one 404, as a made-up workspace, inside A the refusal with its code, nothing changes.
NOT_YET_SWITCHED: dict[tuple[str, str], str] = {
}

#: By-design routes (test_cross_workspace_routes.py ``BY_DESIGN``) whose no-leak check also runs with the seam on:
#: routed by a row rather than the header, or the users API's accounts, the store every place shares.
#: test_cross_workspace_switch_on_reasons.py checks that each answers nothing of B's and changes no row of B's when a
#: request names B, and inside A; a check that looks for B's marks cannot see B's rows in a shared store: it proves
#: the header is not followed, not that the store is bounded. Each carries its reason from ``BY_DESIGN``.
BY_DESIGN_SWITCHED: dict[tuple[str, str], str] = {key: BY_DESIGN[key] for key in (
    ('ballots_handler.py', 'GET /voting-sessions/<session_id>/config'),
    ('ballots_handler.py', 'POST /voting-sessions/<session_id>/submit'),
    ('document_review_routes.py', 'GET /review/<share_id>'),
    ('document_review_routes.py', 'POST /review/<share_id>/comments'),
    ('document_review_routes.py', 'POST /review/<share_id>/comments/<comment_id>/replies'),
    ('feedback_form_handler.py', 'GET /feedback-forms/<form_id>/config'),
    ('feedback_form_handler.py', 'GET /feedback-forms/<form_id>/iframe'),
    ('feedback_form_handler.py', 'POST /feedback-forms/<form_id>/events'),
    ('feedback_form_handler.py', 'POST /feedback-forms/<form_id>/submit'),
    ('participants_ask_routes.py', 'POST /unsubscribe'),
    ('users_handler.py', 'DELETE /users/<username>'),
    ('users_handler.py', 'GET /users'),
    ('users_handler.py', 'GET /users/me/ai-mode'),
    ('users_handler.py', 'POST /users'),
    ('users_handler.py', 'POST /users/<username>/reset-password'),
    ('users_handler.py', 'PUT /users/<username>'),
    ('users_handler.py', 'PUT /users/<username>/disable'),
    ('users_handler.py', 'PUT /users/<username>/enable'),
    ('users_handler.py', 'PUT /users/<username>/flags'),
    ('users_handler.py', 'PUT /users/<username>/group'),
    ('users_handler.py', 'PUT /users/me/ai-mode'),
)}

#: Still the deployment's with the seam on, not by design: not built for a workspace yet, so a member of any
#: workspace acts on the deployment's shared rows through them. Each names the slice that moves it (in
#: parentheses). test_cross_workspace_switch_on_reasons.py's check (nothing of B's answered or changed, naming B and
#: inside A) cannot see B's rows in a shared store either. Empty since 8.00.00: the erasure routes, the last two, act
#: in their workspace with the seam off too (cross_workspace_worlds.py CASES).
NOT_BUILT: dict[tuple[str, str], str] = {
}

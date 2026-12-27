"""Every write route under M3's freeze (M3-2, 7.551.00; docs/multi-workspace.md, "The cut-over mark", step 1).

Built on test_route_admin_gates.py's ``ast`` inventory of every ``@app.post/put/patch/delete`` route of every API
handler (lambda/api/*_handler.py) and every router they include (lambda/shared/*_routes.py). Each write route is in
exactly one class:

* exempt (shared/deployment_freeze_routes.py ``EXEMPT``, with its kind and reason): a POST that writes nothing, the
  control plane, or a row-routed public path, which checks its stored route itself (held below);
* refused whatever the header says (``DEPLOYMENT_EVEN_WITH_A_HEADER``): the route writes the deployment's rows;
* refused without a header and let through with one (``HONOURS_THE_HEADER`` here): the route acts in the workspace
  the header names, or takes the projects seam, which refuses a write that lands in the deployment's rows
  (shared/deployment_freeze.py ``pending_deployment_write``).

A new write route in none of them fails here, and so does a table entry for a route that is gone. Every route file
is behind the resolver whose middleware refuses (shared/api.py ``create_api_resolver``).
"""
from __future__ import annotations

import ast
import re
from collections import Counter
from pathlib import Path

import pytest
from test_route_admin_gates import (
    API_DIR,
    NON_RESOLVER_HANDLERS,
    SHARED_DIR,
    _called_name,
    _handler_files,
    _inventory,
    _middlewares,
    _module_functions,
    _route_keys,
)
from test_route_admin_gates import (
    _method as _shared_method,
)

from shared import deployment_freeze_routes as routes_table
from shared.deployment_freeze_routes import (
    CONTROL_PLANE,
    DEPLOYMENT_EVEN_WITH_A_HEADER,
    EXEMPT,
    POSTED_READ,
    ROW_ROUTED,
)

WRITES = frozenset({'post', 'put', 'patch', 'delete'})
_SEAM = ("the projects seam (shared/project_request_scope.py project_scope): the deployment's rows while RESOLVE is "
         'off, refused there under the freeze; the workspace\'s with it on')

#: Routes let through when they name a workspace, each file's listed route by route (no file is listed whole,
#: so a new write route anywhere fails ``test_every_write_route_is_classified`` until it is placed).
HONOURS_THE_HEADER: dict[str, tuple[str, frozenset[str]]] = {
    'projects_handler.py': (_SEAM, frozenset({
        'POST /projects', 'PUT /projects/<project_id>', 'DELETE /projects/<project_id>',
        'PUT /projects/<project_id>/visibility', 'POST /projects/<project_id>/owner',
        'POST /projects/<project_id>/members', 'PUT /projects/<project_id>/members/<member_sub>',
        'DELETE /projects/<project_id>/members/<member_sub>', 'PUT /projects/<project_id>/product-context',
        'POST /projects/<project_id>/document', 'POST /projects/<project_id>/documents',
        'PUT /projects/<project_id>/documents/<document_id>', 'DELETE /projects/<project_id>/documents/<document_id>',
        'POST /projects/<project_id>/documents/<document_id>/duplicate',
        'POST /projects/<project_id>/documents/<document_id>/persona-review',
        'POST /projects/<project_id>/documents/<document_id>/revise-from-comments',
        'POST /projects/<project_id>/documents/<document_id>/versions/<version_id>/restore',
        'POST /projects/<project_id>/documents/merge', 'POST /projects/<project_id>/documents/suggest-brief',
        'POST /projects/<project_id>/decisions', 'PUT /projects/<project_id>/decisions/<document_id>',
        'POST /projects/<project_id>/decisions/<document_id>/pursue', 'DELETE /projects/<project_id>/jobs/<job_id>',
        'POST /projects/<project_id>/personas/generate', 'POST /projects/<project_id>/personas/import',
        'PUT /projects/<project_id>/personas/<persona_id>', 'DELETE /projects/<project_id>/personas/<persona_id>',
        'PUT /projects/<project_id>/personas/<persona_id>/protection',
        'POST /projects/<project_id>/personas/<persona_id>/notes',
        'POST /projects/<project_id>/personas/<persona_id>/regenerate-avatar',
        'POST /projects/<project_id>/prfaq-autofill', 'POST /projects/<project_id>/product-docs/upload-url',
        'DELETE /projects/<project_id>/product-docs/<doc_id>', 'POST /projects/<project_id>/product-report',
        'POST /projects/<project_id>/research', 'POST /projects/<project_id>/research/suggest-questions',
        'POST /projects/<project_id>/build-prototype', 'POST /projects/<project_id>/prototypes/<document_id>/drafts',
        'POST /projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>/apply',
        'DELETE /projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>',
        'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/replies',
        'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/resolve',
        'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/reopen',
        'POST /projects/<project_id>/prototypes/<document_id>/pins/addressed',
        'POST /projects/<project_id>/prototypes/<document_id>/pins/resolve',
        'PUT /projects/<project_id>/prototypes/<document_id>/walkthrough',
        'POST /projects/<project_id>/prototypes/<document_id>/walkthrough/draft',
        'PUT /projects/prioritization', 'PATCH /projects/prioritization', 'PUT /projects/prioritization/config',
        'POST /projects/prioritization/rows', 'POST /projects/prioritization/rows/compose',
        'PATCH /projects/prioritization/rows/<row_id>', 'DELETE /projects/prioritization/rows/<row_id>',
        'PUT /projects/prioritization/rows/<row_id>/lineage-ack',
    })),
    'company_personas_routes.py': (_SEAM, frozenset({
        'POST /company-personas/generate', 'POST /company-personas/import', 'PUT /company-personas/<persona_id>',
        'DELETE /company-personas/<persona_id>', 'POST /company-personas/<persona_id>/notes',
        'POST /company-personas/<persona_id>/regenerate-avatar',
    })),
    'persona_copy_routes.py': (_SEAM, frozenset({
        'POST /projects/<project_id>/personas/copy', 'POST /projects/<project_id>/personas/<persona_id>/promote',
    })),
    'persona_grounding_routes.py': (_SEAM, frozenset({
        'POST /projects/<project_id>/personas/<persona_id>/evidence/refresh',
    })),
    'project_validation_routes.py': (_SEAM, frozenset({
        'POST /projects/<project_id>/validation/criteria', 'PUT /projects/<project_id>/validation/criteria',
        'POST /projects/<project_id>/validation/plan', 'POST /projects/<project_id>/validation/report',
        'POST /projects/<project_id>/validation/synthetic', 'PUT /projects/<project_id>/validation/form',
    })),
    'voice_session_routes.py': (_SEAM, frozenset({
        'POST /projects/<project_id>/personas/<persona_id>/voice-sessions',
        'POST /projects/<project_id>/personas/<persona_id>/voice-sessions/<session_id>/end',
        'POST /projects/<project_id>/product-interview/voice-sessions',
        'POST /projects/<project_id>/product-interview/voice-sessions/<session_id>/end',
    })),
    'product_source_routes.py': (_SEAM, frozenset({
        'POST /projects/<project_id>/product-docs/urls', 'POST /projects/<project_id>/product-docs/answers',
        'POST /projects/<project_id>/product-docs/<doc_id>/uploaded',
        'POST /projects/<project_id>/product-docs/<doc_id>/refresh',
    })),
    'product_proposal_routes.py': (_SEAM, frozenset({
        'POST /projects/<project_id>/product-extract', 'POST /projects/<project_id>/product-proposals/<proposal_id>/accept',
        'POST /projects/<project_id>/product-proposals/<proposal_id>/dismiss',
    })),
    'document_review_routes.py': (_SEAM, frozenset({
        'POST /projects/<project_id>/documents/<document_id>/comments',
        'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/replies',
        'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/resolve',
        'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/reopen',
        'DELETE /projects/<project_id>/documents/<document_id>/comments/<comment_id>',
        'POST /projects/<project_id>/documents/<document_id>/comments/addressed',
        'POST /projects/<project_id>/documents/<document_id>/share',
        'DELETE /projects/<project_id>/documents/<document_id>/share',
    })),
    'library_routes.py': (("the Documents Library resolves the header itself (request_workspace): the workspace's "
                           'library'), frozenset({
                              'POST /projects/library', 'PUT /projects/library/<item_id>',
                              'DELETE /projects/library/<item_id>', 'POST /projects/library/<item_id>/uploaded',
                              'POST /projects/library/<item_id>/retry',
                          })),
    'chat_handler.py': ("every write resolves the header (request_workspace): the workspace's conversations",
                        frozenset({
                            'POST /chat/conversations/<conversation_id>',
                            'POST /chat/conversations/<conversation_id>/cancel',
                            'PUT /chat/conversations/<conversation_id>/title',
                            'DELETE /chat/conversations/<conversation_id>',
                        })),
    'memory_handler.py': ("its middleware resolves the header for every route: the workspace's memories", frozenset({
        'POST /memory', 'PUT /memory/<memory_id>', 'POST /memory/<memory_id>/confirm', 'POST /memory/<memory_id>/forget',
        'POST /memory/<memory_id>/restore', 'POST /memory/imports', 'POST /memory/merge',
        'POST /memory/review/<memory_id>/resolve',
    })),
    'radar_handler.py': ("its middleware resolves the header: the workspace's Radar (ws_table)", frozenset({
        'POST /radar/scan', 'PUT /radar/brands', 'PUT /radar/settings',
    })),
    'radar_exa_routes.py': (("request_workspace: the workspace's own Exa key (7.488.00), the deployment's without a "
                             'header'), frozenset({'PUT /radar/settings/exa-key', 'DELETE /radar/settings/exa-key'})),
    'users_handler.py': (("the category access resolves the header (_access_workspace, request_workspace, 7.456.00):"
                          " the workspace's own rows"), frozenset({'PUT /users/<username>/category-access'})),
    'feature_boards_routes.py': ("request_workspace (request_board_scope, 7.455.00): the workspace's boards",
                                 frozenset({
        'POST /feature-requests/boards', 'PUT /feature-requests/boards/<board_ref>',
        'DELETE /feature-requests/boards/<board_ref>',
    })),
    'feature_requests_routes.py': (("request_workspace (request_board_scope, 7.455.00): the workspace's requests and "
                                    "supports, a new request and a +1 too since 7.557.00 (the owner's F3 (a)), Promote "
                                    "since 8.00.00 (require_board_scope_admin: its list and project the workspace's)"),
                                   frozenset({
                                       'POST /feature-requests/<request_id>/promote',
                                       'POST /feature-requests', 'POST /feature-requests/<request_id>/supports',
                                       'PUT /feature-requests/<request_id>', 'DELETE /feature-requests/<request_id>',
                                       'PUT /feature-requests/<request_id>/status',
                                       'PUT /feature-requests/<request_id>/supports/<support_id>',
                                       'DELETE /feature-requests/<request_id>/supports/<support_id>',
                                   })),
    'participants_routes.py': (("participants_scope / require_participants_reader (8.00.00): the workspace's people, "
                                "lists and settings, for its admins"), frozenset({
        'PUT /participants/settings', 'POST /participants/lists', 'PUT /participants/lists/<list_id>',
        'DELETE /participants/lists/<list_id>', 'POST /participants/lists/<list_id>/members',
        'DELETE /participants/lists/<list_id>/members/<person_id>', 'POST /participants/people',
        'PUT /participants/people/<person_id>', 'DELETE /participants/people/<person_id>',
    })),
    'participants_ask_routes.py': ("participants_scope (8.00.00): the workspace's project links and asks", frozenset({
        'POST /participants/projects/<project_id>', 'DELETE /participants/projects/<project_id>/lists/<list_id>',
        'DELETE /participants/projects/<project_id>/people/<person_id>', 'POST /participants/asks',
        'POST /participants/asks/<ask_id>/cancel', 'DELETE /participants/asks/<ask_id>',
    })),
    'feature_requests_insights_routes.py': (("request_workspace (require_board_scope_admin, 7.493.00, B2b-2): the "
                                             "workspace's own requests queued for enrichment"),
                                            frozenset({'POST /feature-requests/insights/enrich'})),
    'feedback_edit_handler.py': ("every edit resolves the header (_edit_scope): the workspace's items", frozenset({
        'PUT /feedback/<feedback_id>/category', 'PUT /feedback/<feedback_id>/dimensions',
    })),
    'feedback_form_handler.py': ("the signed-in form routes resolve the header (_request_scope): the workspace's forms",
                                 frozenset({
                                     'POST /feedback-forms', 'PUT /feedback-forms/<form_id>',
                                     'DELETE /feedback-forms/<form_id>', 'DELETE /feedback-forms/<form_id>/responses',
                                     'POST /feedback-forms/<form_id>/import', 'POST /feedback-forms/<form_id>/test-link',
                                     # (8.00.00: a form's own daily response cap, an admin's of the header's scope)
                                     'POST /feedback-forms/<form_id>/daily-limit',
                                 })),
    'integrations_handler.py': ("ResolvedRoutes' middleware: the workspace's credentials, runs and breakers", frozenset({
        'PUT /integrations/<source>/credentials', 'POST /integrations/<source>/apps',
        'DELETE /integrations/<source>/apps/<app_id>', 'DELETE /integrations/<source>/methods/<domain>',
        'POST /sources/<source>/run', 'POST /sources/<source>/reset', 'PUT /sources/<source>/enable',
        'PUT /sources/<source>/disable',
    })),
    'scrapers_handler.py': ("ResolvedRoutes' middleware: the workspace's scrapers and runs", frozenset({
        'POST /scrapers', 'DELETE /scrapers/<scraper_id>', 'POST /scrapers/<scraper_id>/run',
    })),
    'manual_import_handler.py': ("ResolvedRoutes' middleware: the workspace's imports", frozenset({
        'POST /scrapers/manual/parse', 'POST /scrapers/manual/confirm', 'POST /scrapers/manual/csv-upload',
        'POST /scrapers/manual/json-upload',
    })),
    's3_import_handler.py': ("ResolvedRoutes' middleware: the workspace's files and reprocess runs", frozenset({
        'POST /s3-import/upload-url', 'POST /s3-import/sources', 'POST /s3-import/reprocess',
        'DELETE /s3-import/file/<key>',
    })),
    'data_explorer_handler.py': ("ResolvedRoutes' middleware: the workspace's objects and items", frozenset({
        'PUT /data-explorer/feedback', 'PUT /data-explorer/s3',
    })),
    'adoption_routes.py': ("request_workspace(fresh=True): the workspace's baselines",
                           frozenset({'PUT /settings/adoption'})),
    'aggregates_rebuild_routes.py': ("request_workspace(fresh=True): the workspace's counters' rebuild",
                                     frozenset({'POST /settings/aggregates/rebuild'})),
    'app_feedback_routes.py': ("request_workspace(fresh=True): the workspace's in-app feedback form",
                               frozenset({'PUT /settings/app-feedback'})),
    'agent_decision_mail_routes.py': (("request_workspace(fresh=True): the person's own agent decision email opt-in "
                                       'in the workspace (WS#{ws}#AGENTMAIL)'),
                                      frozenset({'PUT /settings/my-decision-email'})),
    'forms_v2_draft_routes.py': ("request_workspace: the workspace's draft jobs and charges",
                                 frozenset({'POST /settings/form-drafts'})),
    'forms_report_routes.py': ("request_workspace: the workspace's report jobs and charges",
                               frozenset({'POST /settings/form-reports'})),
    'agents_engineering_setup_routes.py': ('the engineering setup takes the projects seam (engineering_scope)',
                                           frozenset({'PUT /agents/engineering/setup'})),
    'agents_handler.py': (("the agents and workflows resolve the header (_agents_workspace); the engineering "
                           'settings take the projects seam'), frozenset({
                              'POST /agents', 'PUT /agents/<agent_id>', 'DELETE /agents/<agent_id>',
                              'POST /agents/<agent_id>/enable', 'POST /agents/<agent_id>/disable',
                              'POST /agents/<agent_id>/run', 'POST /agents/<agent_id>/runs/<run_id>/cancel',
                              'POST /agents/<agent_id>/runs/<run_id>/decision', 'POST /workflows',
                              'PUT /workflows/<workflow_id>', 'DELETE /workflows/<workflow_id>',
                              'POST /workflows/<workflow_id>/duplicate', 'POST /workflows/<workflow_id>/rename',
                              'PUT /agents/engineering/settings',
                          })),
    'agents_engineering_registry_routes.py': (("an automation's pause and resume resolve the header; a role's model is "
                                               "the request's scope's own (engineering_scope, 8.00.00)"), frozenset({
        'POST /agents/<agent_id>/pause', 'POST /agents/<agent_id>/resume',
        'PUT /agents/engineering/registry/<role>/model',
    })),
    'agents_engineering_judgement_routes.py': (("the judgement seats' Fable switch is the request's scope's own "
                                                '(engineering_scope, 8.00.00)'),
                                               frozenset({'PUT /agents/engineering/judgement-fable'})),
    'settings_handler.py': (("each resolves the header (request_workspace, RequestWorkspace) or takes the projects "
                             'seam (CONTEXT_ROUTES, INBOX_ROUTES)'), frozenset({
                                'PUT /settings/model',
                                'PUT /settings/resolved-problems', 'PUT /settings/brand', 'PUT /settings/categories',
                                'PUT /settings/dimensions', 'PUT /settings/sources',
                                'POST /settings/categories/reprocess',
                                'POST /settings/categories/reprocess/<job_id>/cancel', 'POST /settings/erasure',
                                'POST /settings/erasure/<job_id>/resolve-participants',
                                'POST /settings/erasure/agent-memory-lift',
                                'PUT /settings/company-context', 'PUT /settings/my-context',
                                'PUT /settings/design-system', 'PUT /settings/design-system/integrations',
                                'POST /settings/design-system/logo', 'POST /settings/design-system/references',
                                'POST /settings/design-system/references/<ref_id>/refresh',
                                'POST /settings/design-system/references/<ref_id>/apply',
                                'POST /settings/design-system/references/<ref_id>/logo',
                                'DELETE /settings/design-system/references/<ref_id>',
                                'PUT /settings/email-inbox', 'POST /settings/email-inbox/feedback-type-dimension',
                            })),
    'logs_handler.py': ("a source's validation log resolves the header (_logs_workspace)",
                        frozenset({'DELETE /logs/validation/<source>'})),
    # A credential made inside a workspace acts there (shared/mcp_workspace_pin.py pinned_context); one made outside any
    # is the deployment's, so it is refused without the header.
    'mcp_tokens_handler.py': ("a token minted in a workspace is pinned to it (pinned_context)",
                              frozenset({'POST /connect/tokens'})),
    'mcp_oauth_consent_routes.py': ("a sign-in approved in a workspace acts there (pinned_context)",
                                    frozenset({'POST /connect/oauth/consent'})),
    'ballots_handler.py': ("a facilitator's session takes the projects seam (_facilitator_scope)", frozenset({
        'POST /voting-sessions', 'POST /voting-sessions/<session_id>/close',
    })),
}

#: The call a row-routed route makes to refuse when its stored route is the deployment's (the freeze's 503, and after
#: the move the 409 ``moved_into_default``: shared/deployment_freeze.py ``refuse_row_routed``).
ROW_CHECK = 'refuse_row_routed'
#: The freeze's own check, which the control-plane routes below call themselves.
FREEZE_CHECK = 'refuse_while_frozen'
#: The exempt control-plane routes that refuse part of their writes with the same call: the member add when it would
#: create an account, the platform-admin route when it grants.
REFUSED_IN_PART_BY_THE_HANDLER = frozenset({
    ('workspaces_handler.py', 'POST /me/workspaces/current/members'),
    ('users_handler.py', 'PUT /users/<username>/platform-admin'),
})
#: The consent, which the middleware lets through in another workspace, refuses in its handler to replace a grant
#: naming the marked workspace or the deployment (shared/mcp_oauth_consent_routes.py ``_refuse_replacing_a_frozen_grant``).
REFUSED_FOR_THE_GRANT_IT_REPLACES = frozenset({('mcp_oauth_consent_routes.py', 'POST /connect/oauth/consent')})
#: The control-plane routes whose handler refuses them in the marked workspace itself: those that name
#: the workspace by their path, which the middleware does not see, and the member add, the role change and the delete,
#: for a caller outside it (api/workspaces_handler.py ``_refuse_in_the_marked_workspace``).
REFUSED_IN_THE_MARKED_WORKSPACE_BY_THE_HANDLER = frozenset({
    ('workspaces_handler.py', 'POST /me/workspaces/current/members'),
    ('workspaces_handler.py', 'PUT /me/workspaces/current/members/<sub>'),
    ('workspaces_handler.py', 'POST /me/workspaces/current/delete'),
    ('workspaces_handler.py', 'POST /platform/workspaces/<ws>/delete/cancel'),
    ('workspaces_handler.py', 'POST /platform/workspaces/<ws>/delete/resume'),
    ('workspaces_handler.py', 'POST /platform/workspaces/<ws>/trial/extend'),
    ('workspaces_handler.py', 'POST /platform/workspaces/<ws>/trial/convert'),
})


def _exempt_keys() -> set[tuple[str, str]]:
    return {(file, route) for file, table in EXEMPT.items() for route in table}


def _always_keys() -> set[tuple[str, str]]:
    return {(file, route) for file, (_reason, keys) in DEPLOYMENT_EVEN_WITH_A_HEADER.items() for route in keys}


def _honouring_keys() -> set[tuple[str, str]]:
    return {(file, route) for file, (_reason, listed) in HONOURS_THE_HEADER.items() for route in listed}


def unclassified(inventory: set[tuple[str, str]]) -> list[tuple[str, str]]:
    """The write routes in no class, each named by its file and route."""
    classified = _exempt_keys() | _always_keys() | _honouring_keys()
    return sorted(key for key in inventory if key not in classified)


def _write_inventory() -> set[tuple[str, str]]:
    return set(_inventory())


def test_the_inventory_reads_every_write_route():
    inventory = _write_inventory()
    assert ('feedback_form_handler.py', 'POST /feedback-forms/<form_id>/submit') in inventory
    assert ('participants_ask_routes.py', 'POST /unsubscribe') in inventory
    assert len(inventory) > 300


def test_every_write_route_is_classified():
    missing = unclassified(_write_inventory())
    assert not missing, (
        'Write route(s) the freeze does not classify: ' + ', '.join(f'{file} {route}' for file, route in missing)
        + '. Add each to shared/deployment_freeze_routes.py (EXEMPT with its kind and reason, or '
        'DEPLOYMENT_EVEN_WITH_A_HEADER) or, when the route acts in the workspace its header names, to '
        'HONOURS_THE_HEADER here.')


def test_a_new_write_route_in_no_class_is_named():
    """The check itself: a route the tables have never seen is unclassified, in any file (the projects API and every
    other file that honours the header are listed route by route, none whole)."""
    new = {('agents_handler.py', 'POST /agents/new-thing'), ('projects_handler.py', 'POST /projects/new-thing'),
           ('chat_handler.py', 'DELETE /chat/new-thing')}
    assert unclassified(_write_inventory() | new) == sorted(new)


def test_no_route_is_in_two_classes():
    exempt, always, honours = _exempt_keys(), _always_keys(), _honouring_keys()
    assert sorted(exempt & always) == []
    assert sorted(honours & (exempt | always)) == []


def test_every_table_entry_names_a_route_that_exists():
    inventory = _write_inventory()
    stale = sorted(key for key in _exempt_keys() | _always_keys() | _honouring_keys() if key not in inventory)
    assert not stale, f'Freeze table entries for routes that do not exist: {stale}'
    files = {file for file, _route in inventory}
    assert sorted(set(HONOURS_THE_HEADER) - files) == []


#: The APIs whose role has no freeze, mark or guard grant of its own (lib/stacks/api-stack-freeze-read.test.ts
#: ``NO_GRANT_OF_ITS_OWN``). The metrics API and the MCP server serve no write the middleware reads the freeze for
#: (the MCP server's tools reach the domain APIs). The workspaces API does read the freeze, the mark and the guard (its
#: middleware, for a control-plane write naming a workspace; its member add before it creates an account; its handler,
#: for the routes that name the marked workspace by their path), but its role reads the whole table anyway, so it needs
#: no grant; every write route it serves is exempt, so the middleware reads nothing there for a write naming none.
NO_FREEZE_GRANT = frozenset({'workspaces_handler.py', 'metrics_handler.py', 'mcp_global_handler.py'})


def _files_served_by(handler: str) -> set[str]:
    return {handler} | {f'{module}.py' for module in _includes().get(handler, set())}


def _governed_without_a_grant(inventory: set[tuple[str, str]]) -> list[tuple[str, str]]:
    """The write routes an API without a freeze grant serves (its routers included) that the middleware would read
    the freeze for: any that is not exempt."""
    served = {file for handler in NO_FREEZE_GRANT for file in _files_served_by(handler)}
    return sorted((file, route) for file, route in inventory if file in served and not routes_table.exempt(route))


def test_the_apis_without_a_freeze_grant_have_no_write_it_governs():
    """Every write route the workspaces API serves is exempt, and the metrics API and the MCP server
    serve none (their routers included), so a new one fails here before it fails closed in production."""
    inventory = _write_inventory()
    assert _governed_without_a_grant(inventory) == []
    served = {file for handler in NO_FREEZE_GRANT - {'workspaces_handler.py'} for file in _files_served_by(handler)}
    assert sorted(key for key in inventory if key[0] in served) == []
    assert len([key for key in inventory if key[0] == 'workspaces_handler.py']) == 13   # it has writes to check


def test_the_no_grant_check_names_a_governed_write():
    new = {('metrics_handler.py', 'POST /metrics/new-thing'), ('adoption_metrics_routes.py', 'PUT /metrics/adoption'),
           ('workspaces_handler.py', 'POST /me/workspaces/current/new-thing')}
    assert _governed_without_a_grant(_write_inventory() | new) == sorted(new)


_ROUTE_DECORATORS = frozenset({'get', 'post', 'put', 'patch', 'delete', 'head', 'route'})


def _route_shapes_the_inventory_misses(source: str) -> list[str]:
    """What the literal inventory cannot see in ``source``: an ``app.route(...)`` (any method), a route whose path is
    not a string literal, and an ``include_router`` with a ``prefix`` (its routes' keys would differ from the file's)."""
    misses = []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        attr, receiver = node.func.attr, node.func.value
        if isinstance(receiver, ast.Name) and receiver.id == 'app' and attr in _ROUTE_DECORATORS:
            path = node.args[0] if node.args else next((kw.value for kw in node.keywords if kw.arg == 'rule'), None)
            if attr == 'route':
                misses.append(f'app.route at line {node.lineno}')
            elif not (isinstance(path, ast.Constant) and isinstance(path.value, str)):
                misses.append(f'app.{attr} with a non-literal path at line {node.lineno}')
        if attr == 'include_router' and any(kw.arg == 'prefix' for kw in node.keywords):
            misses.append(f'include_router with a prefix at line {node.lineno}')
    return misses


def test_every_route_is_one_the_inventory_can_read():
    """The inventory reads ``@app.<method>("<literal>")`` only, so a route declared any other way would
    pass the freeze's classes unseen."""
    misses = {path.name: found for path in [*_handler_files(), *sorted(SHARED_DIR.glob('*_routes.py'))]
              if (found := _route_shapes_the_inventory_misses(path.read_text(encoding='utf-8')))}
    assert misses == {}


@pytest.mark.parametrize(('source', 'found'), [
    ('@app.post("/x")\ndef f():\n    pass\n', []),
    ('@app.route("/x", method="POST")\ndef f():\n    pass\n', ['app.route at line 1']),
    ('@app.post(PATH)\ndef f():\n    pass\n', ['app.post with a non-literal path at line 1']),
    ('@app.put(f"{P}/x")\ndef f():\n    pass\n', ['app.put with a non-literal path at line 1']),
    ('app.include_router(other.app, prefix="/v2")\n', ['include_router with a prefix at line 1']),
    ('app.include_router(other.app)\n', []),
], ids=['literal', 'route', 'name', 'f-string', 'prefix', 'no-prefix'])
def test_the_route_shape_guard_names_each_shape(source, found):
    assert _route_shapes_the_inventory_misses(source) == found


def test_every_get_that_writes_names_a_get_its_file_declares():
    for file, (reason, keys) in routes_table.WRITING_READS.items():
        functions = _module_functions(ast.parse(_route_file(file).read_text(encoding='utf-8')))
        declared = {key for fn in functions.values() for key in _route_keys(fn, frozenset({'get'}))}
        assert reason.strip(), file
        assert sorted(keys - declared) == [], file


def test_a_route_is_one_key_across_the_api():
    """The middleware matches a route by its key alone (API Gateway sends one method and path to one function)."""
    counts = Counter(route for _file, route in _write_inventory())
    assert sorted(route for route, count in counts.items() if count > 1) == []


def test_every_exemption_has_a_kind_and_a_one_line_reason():
    for file, table in EXEMPT.items():
        for route, exemption in table.items():
            assert exemption.kind in {POSTED_READ, CONTROL_PLANE, ROW_ROUTED}, (file, route)
            assert exemption.reason.strip(), (file, route)
            assert '\n' not in exemption.reason, (file, route)
    for file, (reason, keys) in [*DEPLOYMENT_EVEN_WITH_A_HEADER.items(), *HONOURS_THE_HEADER.items()]:
        assert reason.strip(), file
        assert '\n' not in reason, file
        assert keys, file


def test_the_middlewares_lookups_are_the_tables():
    for _file, route in _exempt_keys():
        assert routes_table.exempt(route), route
        assert not routes_table.always_refused(route), route
    for _file, route in _always_keys():
        assert routes_table.always_refused(route), route
        assert not routes_table.exempt(route), route
    assert not routes_table.exempt('POST /projects')
    assert not routes_table.always_refused('POST /projects')


def test_the_exempt_reads_include_the_handlers_own_posted_reads():
    # By their bundle names, as every API suite imports them: a second copy as `api.…` would include the routers into
    # a second resolver and take their context from it.
    import memory_handler
    import projects_handler
    reads = {route for table in EXEMPT.values() for route, e in table.items() if e.kind == POSTED_READ}
    assert {f'{method} {template}' for method, template in projects_handler._POSTED_READS} <= reads
    assert {f'POST {path}' for path in memory_handler.READ_ONLY_POSTS} <= reads


def _includes() -> dict[str, set[str]]:
    """Each handler -> the router modules it includes (``app.include_router(<module>.app)``)."""
    return {path.name: set(re.findall(r'include_router\((\w+)\.app', path.read_text(encoding='utf-8')))
            for path in _handler_files()}


def test_every_write_route_file_is_behind_the_refusing_resolver():
    resolver_handlers = {path.name for path in _handler_files()
                         if 'create_api_resolver(' in path.read_text(encoding='utf-8')}
    included = {f'{module}.py' for handler, modules in _includes().items() if handler in resolver_handlers
                for module in modules}
    for file in {file for file, _route in _write_inventory()}:
        assert file in resolver_handlers or file in included, (
            f'{file} declares write routes outside shared/api.py create_api_resolver: the freeze would not see them')
    # The one handler outside the resolver has no write route of its own: its tools reach the domain APIs.
    assert {file for file, _route in _write_inventory()} & set(NON_RESOLVER_HANDLERS) == set()


def test_the_middleware_is_installed_by_every_resolver():
    tree = ast.parse((SHARED_DIR / 'api.py').read_text(encoding='utf-8'))
    create = _module_functions(tree)['create_api_resolver']
    uses = [node for node in ast.walk(create) if isinstance(node, ast.Call) and _called_name(node) == 'use']
    names = [elt.id for use in uses for kw in use.keywords if kw.arg == 'middlewares'
             for elt in getattr(kw.value, 'elts', []) if isinstance(elt, ast.Name)]
    assert '_refuse_deployment_writes_while_frozen' in names


def _route_file(file: str) -> Path:
    return API_DIR / file if (API_DIR / file).exists() else SHARED_DIR / file


def _reaches(functions: dict[str, ast.FunctionDef], start: ast.FunctionDef, name: str) -> bool:
    """Whether ``start`` calls ``name``, itself or through the module's own functions (to any depth)."""
    seen, frontier = set(), [start]
    while frontier:
        fn = frontier.pop()
        called = {n for node in ast.walk(fn) if (n := _called_name(node))}
        if name in called:
            return True
        frontier.extend(functions[c] for c in called if c in functions and c not in seen)
        seen |= called
    return False


@pytest.mark.parametrize(('file', 'route'), sorted(
    (file, route) for file, table in EXEMPT.items() for route, e in table.items() if e.kind == ROW_ROUTED))
def test_every_row_routed_route_checks_its_stored_route(file, route):
    functions = _module_functions(ast.parse(_route_file(file).read_text(encoding='utf-8')))
    [fn] = [fn for fn in functions.values() if route in _route_keys(fn, WRITES)]
    assert _reaches(functions, fn, ROW_CHECK), f'{file} {route} must refuse a deployment route while frozen'


def _reached(functions: dict[str, ast.FunctionDef], start: ast.FunctionDef) -> list[ast.FunctionDef]:
    """``start`` and every module function it calls, to any depth."""
    seen, found, frontier = {start.name}, [start], [start]
    while frontier:
        called = {n for node in ast.walk(frontier.pop()) if (n := _called_name(node))}
        for name in sorted(called - seen):
            if name in functions:
                seen.add(name)
                found.append(functions[name])
                frontier.append(functions[name])
    return found


@pytest.mark.parametrize(('file', 'route'), sorted(
    (file, route) for file, table in EXEMPT.items() for route, e in table.items() if e.kind == ROW_ROUTED))
def test_every_row_routed_route_checks_the_marked_workspace_too(file, route):
    """Each row check names the stored route's workspace (``refuse_row_routed(<ws or None>)``), so a route to the
    workspace the cut-over's mark names is refused as the deployment's is (docs/multi-workspace.md, "The cut-over
    mark", step 4); a check without it would let that workspace's public writes through."""
    functions = _module_functions(ast.parse(_route_file(file).read_text(encoding='utf-8')))
    [fn] = [fn for fn in functions.values() if route in _route_keys(fn, WRITES)]
    checks = [node for reached in _reached(functions, fn) for node in ast.walk(reached)
              if isinstance(node, ast.Call) and _called_name(node) == ROW_CHECK]
    assert checks
    assert [ast.unparse(node) for node in checks if len(node.args) != 1] == [], f'{file} {route}'


#: The calls that decide a request's scope from its header: a route of ``HONOURS_THE_HEADER`` reaches one, itself or
#: through its module's functions, or a middleware its module installs reaches one (then it runs before every route).
#: A call that only checks the header is there is not one.
HEADER_RESOLVERS = frozenset({'request_workspace', 'route_scope', 'route_workspace', '_request_scope', 'held_scope',
                              'request_scope', 'project_scope', 'pinned_context', 'engineering_scope',
                              'require_erasure_admin', 'request_board_scope', 'require_board_scope_admin',
                              'participants_scope', 'require_participants_reader'})
#: The resolver classes (shared/workspace_request.py) and the methods of one that resolve the request's workspace.
RESOLVER_CLASSES = frozenset({'RequestWorkspace', 'ResolvedRoutes'})
RESOLVER_METHODS = frozenset({'context', 'scope'})
#: How an operator module installs the shared resolver (test_route_admin_gates.py
#: ``test_an_operator_module_installs_the_shared_resolver_before_every_route`` pins the line).
SHARED_MIDDLEWARE = 'app.use(middlewares=[_request.middleware])'


def _resolver_instances(tree: ast.Module) -> set[str]:
    """The names a module binds at its top to its own ``RequestWorkspace(...)`` or ``ResolvedRoutes(...)``."""
    return {target.id for stmt in tree.body if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Call)
            and _called_name(stmt.value) in RESOLVER_CLASSES
            for target in stmt.targets if isinstance(target, ast.Name)}


def _resolves(node: ast.AST, instances: set[str]) -> bool:
    """A call that decides the scope: a named resolver, or ``context``/``scope`` on the module's own instance."""
    if not isinstance(node, ast.Call):
        return False
    if _called_name(node) in HEADER_RESOLVERS:
        return True
    func = node.func
    return (isinstance(func, ast.Attribute) and func.attr in RESOLVER_METHODS and isinstance(func.value, ast.Name)
            and func.value.id in instances)


def _reaches_a_resolver(functions: dict[str, ast.FunctionDef], start: ast.FunctionDef, instances: set[str]) -> bool:
    """Whether ``start`` makes such a call, itself or through the module's own functions (to any depth)."""
    seen, frontier = set(), [start]
    while frontier:
        fn = frontier.pop()
        if any(_resolves(node, instances) for node in ast.walk(fn)):
            return True
        called = {n for node in ast.walk(fn) if (n := _called_name(node))}
        frontier.extend(functions[c] for c in called if c in functions and c not in seen)
        seen |= called
    return False


def _shared_middleware_resolves() -> bool:
    """``ResolvedRoutes.middleware`` resolves the request's workspace (its own ``context``) before it hands on."""
    return 'context' in {_called_name(node) for stmt in _shared_method('middleware').body for node in ast.walk(stmt)}


def _projects_middleware_resolves(route: str) -> bool:
    """projects_handler.py's middleware resolves the scope for every route but the ones it skips
    (``_resolves_its_own_scope``: the Documents Library and the reviewer routes), so it counts for the others only."""
    import projects_handler  # by its bundle name (test_the_exempt_reads_include_the_handlers_own_posted_reads)
    return not projects_handler._resolves_its_own_scope(route.split(' ', 1)[1])


def _resolves_the_header(file: str, route: str) -> bool:
    middleware_counts = file != 'projects_handler.py' or _projects_middleware_resolves(route)
    return _source_resolves(_route_file(file).read_text(encoding='utf-8'), route, middleware_counts=middleware_counts)


def _source_resolves(source: str, route: str, *, middleware_counts: bool = True) -> bool:
    tree = ast.parse(source)
    functions = _module_functions(tree)
    instances = _resolver_instances(tree)
    [fn] = [fn for fn in functions.values() if route in _route_keys(fn, WRITES)]
    if _reaches_a_resolver(functions, fn, instances):
        return True
    if not middleware_counts:
        return False
    # A middleware runs before every route of its module: it counts only when it resolves the workspace itself.
    if any(_reaches_a_resolver(functions, functions[name], instances) for name in _middlewares(tree) if name in functions):
        return True
    return SHARED_MIDDLEWARE in source and '_request' in instances and _shared_middleware_resolves()


@pytest.mark.parametrize(('file', 'route'), sorted(_honouring_keys()))
def test_every_route_that_honours_the_header_reaches_a_resolver(file, route):
    """A backstop to the hand-made classes, not a proof: a route classed as honouring the header must reach a call
    that decides its scope from the header (``HEADER_RESOLVERS``, its module's own resolver instance, or a middleware
    that does), so prose alone lets nothing through. What the resolver then writes is the classes' (and each route's
    own suite's) to judge."""
    assert _resolves_the_header(file, route), (
        f'{file} {route} reaches no header resolver: list it in DEPLOYMENT_EVEN_WITH_A_HEADER, or resolve the header')


@pytest.mark.parametrize(('source', 'resolves'), [
    ('def route():\n    return {}\n', False),
    # Only checks the header is there: decides nothing.
    ('def route(event):\n    return names_a_workspace(event)\n', False),
    # `context` on something that is not the module's own resolver.
    ('def route(event):\n    return other.context(event)\n', False),
    ('_workspace = RequestWorkspace()\n\n\ndef route(event):\n    return _workspace.context(event)\n', True),
    ('def _scope(event):\n    return request_workspace(event, "x")\n\n\ndef route(event):\n    return _scope(event)\n',
     True),
], ids=['nothing', 'presence-only', 'foreign-context', 'own-instance', 'through-a-helper'])
def test_the_reach_check_counts_only_a_call_that_decides_the_scope(source, resolves):
    tree = ast.parse(source)
    functions = _module_functions(tree)
    assert _reaches_a_resolver(functions, functions['route'], _resolver_instances(tree)) is resolves


def test_the_shared_middleware_is_counted_because_it_resolves():
    assert _shared_middleware_resolves()


_ROUTE = '@app.post("/x")\ndef route():\n    return {}\n'


@pytest.mark.parametrize(('prelude', 'resolves'), [
    # A middleware that does not resolve passes no route.
    ('def _gate(app, nxt):\n    return nxt(app)\n\n\napp.use(middlewares=[_gate])\n\n\n', False),
    ('def _gate(app, nxt):\n    request_workspace(app, "x")\n    return nxt(app)\n\n\napp.use(middlewares=[_gate])\n\n\n',
     True),
    # The shared middleware's line counts only with the module's own ResolvedRoutes instance bound to `_request`.
    ('app.use(middlewares=[_request.middleware])\n\n\n', False),
    ('_request = ResolvedRoutes(app)\napp.use(middlewares=[_request.middleware])\n\n\n', True),
], ids=['idle-middleware', 'resolving-middleware', 'shared-line-alone', 'shared-resolver'])
def test_a_middleware_counts_only_when_it_resolves(prelude, resolves):
    assert _source_resolves(prelude + _ROUTE, 'POST /x') is resolves


def test_the_projects_middleware_counts_only_for_the_routes_it_resolves():
    """projects_handler.py's middleware skips the Library and the reviewer routes, so a write route of
    the handler there must resolve the header itself."""
    resolving = 'def _gate(app, nxt):\n    project_scope(app)\n    return nxt(app)\n\n\napp.use(middlewares=[_gate])\n\n\n'
    assert _source_resolves(resolving + _ROUTE, 'POST /x', middleware_counts=False) is False
    assert [_projects_middleware_resolves(route) for route in (
        'POST /projects', 'POST /projects/library/x', 'PUT /review/<token>/x')] == [True, False, False]


def test_only_the_row_routed_routes_and_the_freezes_own_callers_check_a_stored_route():
    """A route that calls the row check is listed ROW_ROUTED (else the middleware would refuse it first, or the check
    would be dead); one that calls the freeze's own check is a control-plane route refusing part of its writes, one
    refusing in the marked workspace by its handler, or the consent refusing for the grant it replaces."""
    row_routed = {(file, route) for file, table in EXEMPT.items() for route, e in table.items() if e.kind == ROW_ROUTED}
    by_the_handler = (REFUSED_IN_PART_BY_THE_HANDLER | REFUSED_IN_THE_MARKED_WORKSPACE_BY_THE_HANDLER
                      | REFUSED_FOR_THE_GRANT_IT_REPLACES)
    checking: dict[str, set[tuple[str, str]]] = {ROW_CHECK: set(), FREEZE_CHECK: set()}
    for path in [*_handler_files(), *sorted(SHARED_DIR.glob('*_routes.py'))]:
        functions = _module_functions(ast.parse(path.read_text(encoding='utf-8')))
        for fn in functions.values():
            for check, found in checking.items():
                if _reaches(functions, fn, check):
                    found |= {(path.name, key) for key in _route_keys(fn, WRITES)}
    assert checking[ROW_CHECK] == row_routed
    assert checking[FREEZE_CHECK] == by_the_handler

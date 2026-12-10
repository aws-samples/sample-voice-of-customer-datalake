"""Which write routes the freeze's resolver middleware lets through, and which it refuses whatever the request's
header says (shared/deployment_freeze.py; docs/multi-workspace.md, "The cut-over mark", step 1).

The rule (shared/api.py ``_refuse_deployment_writes_while_frozen``): while the freeze stands, a POST, PUT, PATCH or
DELETE that names no workspace (no ``X-Workspace-Id``, or a blank one) is refused; one that names a workspace goes
on, its route resolving the workspace as before, unless it names the workspace the cut-over's mark or the ``default``
slug's guard names (below). Two tables here bend it, each entry with its reason, keyed by the file that declares the
route (an API handler in lambda/api/ or a router it includes in lambda/shared/) and the route as Powertools matched
it (``"METHOD /path/<param>"``, unique across the API: API Gateway sends one method and path to one function):

* ``EXEMPT``: never refused by the middleware. ``POSTED_READ``: a POST that writes nothing (its body is the question);
  ``CONTROL_PLANE``: the workspaces and the platform admins' settings (no data the migration copies), and of the
  users and the MCP credentials (families it does copy) only what removes access and a password reset, all of them
  what the operator may need while frozen (two of them refuse part of their writes in the handler: the member add's
  new account and the platform-admin grant); ``ROW_ROUTED``: a public path
  whose scope is the stored row its id names, never a header, which refuses by its own check when that row is the
  deployment's or the marked workspace's (each such route calls ``deployment_freeze.refuse_while_frozen`` with its
  stored route's workspace, None for the deployment's; the inventory test holds it).
* ``DEPLOYMENT_EVEN_WITH_A_HEADER``: refused whether or not the request names a workspace, because the route writes
  the deployment's rows either way (it reads no header, or only to refuse some workspaces).
* ``WRITING_READS``: the GETs that write (the voice offers and a session's state), which the middleware treats as
  writes: refused without a header, and through the projects seam with one.

**The marked workspace** (docs/multi-workspace.md, "The cut-over mark", step 4): while the freeze stands, a write
that names the workspace the cut-over's mark names, or the one the ``default`` slug's guard names (both default's),
is refused as the deployment's is, whatever its route (shared/deployment_freeze.py ``write_refused``). ``EXEMPT``
does not wholly hold there: the posted reads still go on (they write nothing), and the row-routed paths check their
stored route against the mark and the guard themselves; but of the control plane only what removes access goes on
(``REMOVES_ACCESS``: a member's removal, a user's disable or delete, a token's or a grant's revoke, the OAuth revoke,
one-click unsubscribe, the platform-admin route, whose grant the handler refuses while frozen), since a removal must
take effect at once, and M3's step 5 never brings one back (scripts/workspaces/migration_routes.py sets a token's or
a grant's ``workspace`` only on a row still there and naming none, and rewrites no member row; that M3 keeps a late
opt-out, a person's status, is a precondition of its own, docs/multi-workspace.md, at the participants' split).
Every other control-plane write with a header naming the marked workspace is refused
(``refused_in_the_marked_workspace``): a member add, a role change (a promotion and a demotion alike), the
workspace's rename, a plugin, an export and its link, the workspace's delete, a password reset, the platform admins'
theme and alarms. The routes that name the workspace by their path (a platform admin's delete cancel and resume,
trial extend and convert) refuse it in the handler (api/workspaces_handler.py ``_refuse_in_the_marked_workspace``),
as do the member add, the role change and the delete, for a caller outside the middleware.

A route that names a workspace but takes the projects seam (shared/project_request_scope.py ``project_scope``)
writes the deployment's rows while the projects' switch is off: it is refused there, not here
(``deployment_freeze.pending_deployment_write``). lambda/api/test/test_freeze_route_inventory.py classifies every
write route against these tables, so a new one is placed on purpose.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Final

#: What the resolver's middleware imports; the tables and their kinds are read by
#: lambda/api/test/test_freeze_route_inventory.py.
__all__ = ['always_refused', 'exempt', 'refused_in_the_marked_workspace', 'writes_on_read']

POSTED_READ: Final = 'read'
CONTROL_PLANE: Final = 'control_plane'
ROW_ROUTED: Final = 'row_routed'


@dataclass(frozen=True)
class Exemption:
    """Why the middleware lets a write route through: its ``kind`` and a one-line ``reason``."""

    kind: str
    reason: str


def _all(kind: str, reason: str, *routes: str) -> dict[str, Exemption]:
    return dict.fromkeys(routes, Exemption(kind, reason))


_REVOKES: Final = ("removes access: an MCP credential's revoke, the caller's own (the copied token or grant only "
                   'stops working)')

EXEMPT: Final[dict[str, dict[str, Exemption]]] = {
    # ── POSTs that write nothing ────────────────────────────────────────────────────────────────────────────────
    'projects_handler.py': {
        **_all(POSTED_READ, "the project's chat context, a POST for its body (projects_handler.py _POSTED_READS)",
               'POST /projects/<project_id>/chat-context'),
        **_all(POSTED_READ, 'the persona feedback preview reads the matching reviews and stores nothing',
               'POST /projects/<project_id>/feedback-preview'),
    },
    'persona_grounding_routes.py': _all(
        POSTED_READ, "a persona's evidence pack, read at view (a POST for its body); only its refresh writes",
        'POST /projects/<project_id>/personas/evidence-pack'),
    'library_routes.py': _all(
        POSTED_READ, "the Documents Library's context for a chat or a job: reads and one embedding, nothing stored",
        'POST /projects/library/context'),
    'agents_handler.py': _all(
        POSTED_READ, 'validates a posted workflow definition, reads and writes nothing', 'POST /workflows/validate'),
    'manual_import_handler.py': _all(
        POSTED_READ, "the import wizard's detect reads a sample of the file; nothing is stored or queued",
        'POST /scrapers/manual/detect'),
    'settings_handler.py': _all(
        POSTED_READ, "the model test calls the chosen model once and stores nothing", 'POST /settings/model/test'),
    'memory_handler.py': _all(
        POSTED_READ, "the assistant's recall (memory_handler.py READ_ONLY_POSTS); while frozen it does not mark the "
              "deployment's memories used, nor default's (the marked workspace's: memory_store.retrieve touch)",
        'POST /memory/retrieve'),
    # ── The control plane ──────────────────────────────────────────────────────────────────────────────────────
    'workspaces_handler.py': {
        **_all(CONTROL_PLANE,
               'the workspaces, their members, invites, plugins, export and delete, and the platform console',
               'POST /platform/workspaces', 'POST /platform/workspaces/<ws>/delete/cancel',
               'POST /platform/workspaces/<ws>/delete/resume', 'POST /platform/workspaces/<ws>/trial/extend',
               'POST /platform/workspaces/<ws>/trial/convert', 'PUT /me/workspaces/current/members/<sub>',
               'DELETE /me/workspaces/current/members/<sub>', 'PUT /me/workspaces/current/plugins/<plugin_id>',
               'POST /me/workspaces/current/export', 'POST /me/workspaces/current/export/link',
               'POST /me/workspaces/current/delete', 'PUT /me/workspaces/current'),
        **_all(CONTROL_PLANE, "adds an existing account to the workspace's own MEMBER# rows; a new account (a "
                              "Cognito user, which the migration's member pass copies) is refused by the handler "
                              'while frozen', 'POST /me/workspaces/current/members'),
    },
    # The members are a migrated family (Cognito's groups and accounts become default's MEMBER# rows): only what
    # removes access goes on (a disable or a delete takes effect at the next sign-in), and a password reset, which
    # changes no copied row. The platform-admin route is exempt for its revoke only: its grant raises access, and
    # the handler refuses it while frozen (users_handler.py put_user_platform_admin).
    'users_handler.py': {
        **_all(CONTROL_PLANE, 'removes access (a disable or a delete takes effect at the next sign-in): what the '
                              'member pass copied only loses a person', 'PUT /users/<username>/disable',
               'DELETE /users/<username>'),
        **_all(CONTROL_PLANE, "a password reset: Cognito's alone, no row the member pass copies",
               'POST /users/<username>/reset-password'),
        **_all(CONTROL_PLANE, 'removes access, or changes no row the migration copies (a grant is refused by the '
                              'handler while frozen)', 'PUT /users/<username>/platform-admin'),
    },
    'appearance_routes.py': _all(
        CONTROL_PLANE, "the platform admins' start theme, which every workspace shares", 'PUT /settings/appearance'),
    'logs_handler.py': _all(
        CONTROL_PLANE, "the platform admins' alarms on the deployment's own functions and their recipients",
        'PUT /logs/alerts', 'POST /logs/alerts/recipients', 'POST /logs/alerts/recipients/remove'),
    # The MCP tokens and grants are a migrated family (rewritten at M3 with default's `workspace`): only what removes
    # access goes on. (The call stamps a token's use writes, last_used_at and rate_count, are the MCP server's, not a
    # route here.)
    'mcp_tokens_handler.py': _all(CONTROL_PLANE, _REVOKES, 'DELETE /connect/tokens/<token_id>'),
    'mcp_oauth_consent_routes.py': _all(CONTROL_PLANE, _REVOKES, 'DELETE /connect/oauth/grants/<grant_id>'),
    'mcp_oauth_routes.py': _all(CONTROL_PLANE, _REVOKES, 'POST /oauth/revoke'),
    # ── Row-routed public paths: their own check, on the stored route ───────────────────────────────────────────
    'feedback_form_handler.py': _all(
        ROW_ROUTED, "the public widget's submit (pins included) and beacons: the form's lookup row names its "
                    "workspace (_public_form); refused when it is the deployment's, or default's (the workspace the "
                    "mark or the guard names)",
        'POST /feedback-forms/<form_id>/submit', 'POST /feedback-forms/<form_id>/events'),
    'document_review_routes.py': _all(
        ROW_ROUTED, "a review link's reviewer comments and replies: the link's routing row names its workspace "
                    "(_reviewer); refused when it is the deployment's, or default's (the workspace the mark or the "
                    'guard names)',
        'POST /review/<share_id>/comments', 'POST /review/<share_id>/comments/<comment_id>/replies'),
    'ballots_handler.py': _all(
        ROW_ROUTED, "the room's public ballot: the session's routing row names its board (_routed_workspace); "
                    "refused when it is the deployment's, or default's (the workspace the mark or the guard names)",
        'POST /voting-sessions/<session_id>/submit'),
    # An opt-out removes access (the owner, 2026-12-09): a mail provider's one-click request is sent once and never
    # retried, so it goes through, in the marked workspace too (REMOVES_ACCESS).
    'participants_ask_routes.py': _all(
        CONTROL_PLANE, "removes access: one-click unsubscribe (a provider's one request, never retried); the person's "
                       'status only, the same 200 for a known token and an unknown one', 'POST /unsubscribe'),
}

_ENGINEERING: Final = ('the engineering agents read no header outside settings and setup: their rows, runs, '
                       'connections and GitHub Apps are the deployment\'s')
_SHARED_STORES: Final = ('the participants and their asks are the deployment\'s until their own slices '
                         '(refuse_deployment_write_in_workspace lets default through)')
#: The feedback boards act in the request's workspace since 7.455.00 (B2a), and the insights' enrichment since
#: 7.493.00 (B2b-2; lambda/api/test/test_freeze_route_inventory.py lists those routes as honouring the header); these
#: are still the deployment's alone.
_DEPLOYMENTS_REQUESTS: Final = ("a new request and a +1 are refused in a workspace (B4: refuse_filing_in_workspace), and "
                                "Promote reads the deployment's requests only (B2b-4: refuse_in_workspace, a public "
                                "board page's header too): the deployment's alone")

DEPLOYMENT_EVEN_WITH_A_HEADER: Final[dict[str, tuple[str, frozenset[str]]]] = {
    'agents_handler.py': (
        f"{_ENGINEERING}; and a plan's rows are the deployment's PLAN# partition, a workspace only tagged on them",
        frozenset({
            'POST /agents/plans', 'POST /agents/plans/<plan_id>/cancel', 'DELETE /agents/plans/<plan_id>',
            'POST /agents/plans/<plan_id>/steps/<step_id>/approve', 'POST /agents/plans/<plan_id>/steps/<step_id>/decline',
            'POST /agents/engineering/<run_id>/go', 'POST /agents/engineering/<run_id>/messages',
            'POST /agents/engineering/<run_id>/reactions', 'POST /agents/engineering/<run_id>/signals',
            'POST /agents/engineering/<run_id>/stop',
            'PUT /agents/engineering/connections/<connection_id>', 'DELETE /agents/engineering/connections/<connection_id>',
            'POST /agents/engineering/connections/<connection_id>/ci-attestation',
            'DELETE /agents/engineering/connections/<connection_id>/ci-attestation',
            'PUT /agents/engineering/connections/<connection_id>/issues',
            'POST /agents/engineering/connections/<connection_id>/fork',
            'PUT /agents/engineering/connections/<connection_id>/upstream',
            'POST /agents/engineering/github-apps/manifest', 'POST /agents/engineering/github-apps/conversions',
            'POST /agents/engineering/github-apps/installations', 'POST /agents/engineering/github-apps/<app_id>/install',
            'POST /agents/engineering/github-apps/<app_id>/check', 'DELETE /agents/engineering/github-apps/<app_id>',
            'POST /agents/engineering/public-connections', 'POST /agents/engineering/requests',
            'POST /agents/engineering/requests/<request_id>/confirm',
            'POST /agents/engineering/requests/<request_id>/decline', 'POST /agents/engineering/runs',
            'POST /agents/engineering/skills/<role>/versions', 'POST /agents/engineering/skills/<role>/template/adopt',
            'POST /agents/engineering/skills/<role>/versions/<version>/accept',
            'POST /agents/engineering/skills/<role>/versions/<version>/reject',
            'POST /agents/engineering/skills/<role>/versions/<version>/rollback',
            'POST /agents/engineering/skills/<role>/versions/<version>/benchmark',
        })),
    'agents_engineering_knowledge_routes.py': (_ENGINEERING, frozenset({
        'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/approve',
        'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/reject',
        'POST /agents/engineering/tenets/<connection_id>/versions/<version>/accept',
        'POST /agents/engineering/tenets/<connection_id>/versions/<version>/reject',
        'POST /agents/engineering/docs/<connection_id>/publish',
    })),
    'agents_engineering_registry_routes.py': (_ENGINEERING, frozenset({
        'POST /agents/engineering/registry/cards', 'PUT /agents/engineering/registry/<role>/model',
    })),
    'agents_engineering_run_routes.py': (_ENGINEERING, frozenset({
        'POST /agents/engineering/<run_id>/steer', 'POST /agents/engineering/<run_id>/restart',
    })),
    'agents_engineering_token_routes.py': (_ENGINEERING, frozenset({
        'POST /agents/engineering/token-connections', 'PUT /agents/engineering/connections/<connection_id>/token',
    })),
    'settings_handler.py': (
        ("the deployment's model choice and category generation, and a person's own brief and onboarding rows: no "
         'workspace scope'), frozenset({
            'PUT /settings/model', 'POST /settings/categories/generate', 'PUT /settings/my-briefing',
            'POST /settings/my-briefing/refresh', 'PUT /settings/my-briefing/cards', 'PUT /settings/my-onboarding',
        })),
    'scrapers_handler.py': (
        "the URL analysis is an assist job of the deployment's (its workspace is None)",
        frozenset({'POST /scrapers/analyze-url'})),
    'participants_routes.py': (_SHARED_STORES, frozenset({
        'PUT /participants/settings', 'POST /participants/lists', 'PUT /participants/lists/<list_id>',
        'DELETE /participants/lists/<list_id>', 'POST /participants/lists/<list_id>/members',
        'DELETE /participants/lists/<list_id>/members/<person_id>', 'POST /participants/people',
        'PUT /participants/people/<person_id>', 'DELETE /participants/people/<person_id>',
    })),
    'participants_ask_routes.py': (_SHARED_STORES, frozenset({
        'POST /participants/projects/<project_id>', 'DELETE /participants/projects/<project_id>/lists/<list_id>',
        'DELETE /participants/projects/<project_id>/people/<person_id>', 'POST /participants/asks',
        'POST /participants/asks/<ask_id>/cancel', 'DELETE /participants/asks/<ask_id>',
    })),
    'feature_requests_routes.py': (_DEPLOYMENTS_REQUESTS, frozenset({
        'POST /feature-requests', 'POST /feature-requests/<request_id>/promote',
        'POST /feature-requests/<request_id>/supports',
    })),
    'users_handler.py': (
        ("the deployment's people (the member pass copies their groups, accounts and attributes): a new user, an "
         'edit, a group change (a promotion and a demotion alike: the verify counts people per role, so a swap would '
         'pass unseen), an enable, the flags and way of working; these routes read no header (the category access '
         "acts in the workspace its header names since 7.456.00, and without one is the deployment's)"),
        frozenset({
            'POST /users', 'PUT /users/<username>', 'PUT /users/<username>/group', 'PUT /users/<username>/enable',
            'PUT /users/<username>/flags', 'PUT /users/me/ai-mode',
        })),
    'retention_windows_routes.py': (
        ("the platform's retention windows, the deployment's admins' alone: a header that names a workspace is refused "
         '(400), and any other is no workspace'), frozenset({'PUT /settings/retention-windows'})),
    'mcp_oauth_routes.py': (
        ("the OAuth facade's client registration and token exchange record the deployment's grant chains, whatever "
         'the header (an MCP client sends none)'),
        frozenset({'POST /oauth/register', 'POST /oauth/token'})),
}

#: The GETs that write, which the middleware treats as writes: the voice offers save the caller's
#: sessions left without End, and a session's state ends a URL never used and saves an ended one (shared/
#: voice_sessions.py ``offer`` and ``status``; projects_handler.py ``_FRESH_READS``), in the deployment's ``VOICE#``
#: rows while the projects' switch is off.
WRITING_READS: Final[dict[str, tuple[str, frozenset[str]]]] = {
    'voice_session_routes.py': (
        "a voice offer or a session's state saves the caller's sessions (VOICE# rows) in the request's scope",
        frozenset({
            'GET /projects/<project_id>/personas/<persona_id>/voice-sessions',
            'GET /projects/<project_id>/personas/<persona_id>/voice-sessions/<session_id>',
            'GET /projects/<project_id>/product-interview/voice-sessions',
            'GET /projects/<project_id>/product-interview/voice-sessions/<session_id>',
        })),
}

#: Of the control plane, what removes access (a member's removal, a user's disable or delete, a token's or a grant's
#: revoke, the OAuth revoke, one-click unsubscribe, and the platform-admin route, whose grant its handler refuses
#: whenever the freeze stands): the only control-plane writes open in the marked workspace.
REMOVES_ACCESS: Final = frozenset({
    'DELETE /me/workspaces/current/members/<sub>', 'PUT /users/<username>/disable', 'DELETE /users/<username>',
    # Here only because its handler refuses a grant whenever the freeze stands (users_handler.py
    # put_user_platform_admin), so only its revoke goes on: that check must stay.
    'PUT /users/<username>/platform-admin',
    'DELETE /connect/tokens/<token_id>',
    'DELETE /connect/oauth/grants/<grant_id>', 'POST /oauth/revoke',
    # One-click unsubscribe (the owner, 2026-12-09): an opt-out, never refused.
    'POST /unsubscribe',
})

_EXEMPT_KEYS: Final = frozenset(route for routes in EXEMPT.values() for route in routes)
_CONTROL_PLANE_KEYS: Final = frozenset(route for routes in EXEMPT.values() for route, exemption in routes.items()
                                       if exemption.kind == CONTROL_PLANE)
_WRITING_READ_KEYS: Final = frozenset(route for _reason, routes in WRITING_READS.values() for route in routes)
_ALWAYS_REFUSED_KEYS: Final = frozenset(route for _reason, routes in DEPLOYMENT_EVEN_WITH_A_HEADER.values()
                                        for route in routes)


def exempt(route: str) -> bool:
    """Whether the middleware lets ``route`` (``"METHOD /path"``) through (``EXEMPT``)."""
    return route in _EXEMPT_KEYS


def refused_in_the_marked_workspace(route: str) -> bool:
    """Whether the middleware refuses the exempt ``route`` when its header names the marked workspace (while the
    freeze stands): a control-plane write that does not remove access (``REMOVES_ACCESS``). The posted reads write
    nothing and the row-routed paths check their stored route themselves, so neither is. The deployment-wide
    control-plane routes (``PUT /settings/appearance``, the log alerts, a password reset, ``POST /platform/workspaces``)
    are refused only when the client sends the marked workspace's header, by design: they write no data the
    migration copies."""
    return route in _CONTROL_PLANE_KEYS and route not in REMOVES_ACCESS


def always_refused(route: str) -> bool:
    """Whether the middleware refuses ``route`` while frozen even when it names a workspace."""
    return route in _ALWAYS_REFUSED_KEYS


def writes_on_read(route: str) -> bool:
    """Whether ``route`` is a GET the middleware treats as a write (``WRITING_READS``)."""
    return route in _WRITING_READ_KEYS

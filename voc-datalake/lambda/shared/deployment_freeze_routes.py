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
  deployment's or the marked workspace's (each such route calls ``deployment_freeze.refuse_row_routed`` with its
  stored route's workspace, None for the deployment's: the freeze's 503, and after the move the 409 on a
  deployment's route; the inventory test holds it).
* ``DEPLOYMENT_EVEN_WITH_A_HEADER``: refused whether or not the request names a workspace, because the route writes
  the deployment's rows either way (it reads no header, or only to refuse some workspaces).
* ``WRITING_READS``: the GETs that write (the voice offers and a session's state), which the middleware treats as
  writes: refused without a header, and through the projects seam with one.

**The marked workspace** (docs/multi-workspace.md, "The cut-over mark", step 4): while the freeze stands, a write
that names the workspace the cut-over's mark names, or the one the ``default`` slug's guard names (both default's),
is refused as the deployment's is, whatever its route (shared/deployment_freeze.py ``refusal``). ``EXEMPT``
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

**After the move** (a mark row and no freeze; slice A of the route split, (e4), 7.566.00): every governed write route
(not ``EXEMPT``) is in one class (``class_of``), and the middleware asks ``deployment_freeze.refuse_after_the_move``
with it for a write naming no workspace and for every ``DEPLOYMENT_EVEN_WITH_A_HEADER`` route:

* ``SHARED_AFTER_THE_MOVE``: the deployment keeps it (its rows are kept, expire, are rebuilt, are split per
  workspace since 8.00.00 so a request naming none keeps the deployment's own, or are no rows at all): it goes on;
* ``MOVED_EVEN_WITH_A_HEADER``: its rows moved into default, and the route ignores the header, so it is refused
  whatever the header says (409 ``moved_into_default``); a subset of ``DEPLOYMENT_EVEN_WITH_A_HEADER``;
* moved, everything else (the fail-safe default): refused naming no workspace (409 ``workspace_required``), and
  goes on with a header as before.

Each placement is one line (``_place``), with its reason, the table its write lands in and the family
scripts/workspaces/migration_families.py ``FORMS`` gives that write; the inventory test holds each family to its
kind there (shared: kept, ttl or rebuilt, or a store split per workspace; moved-even: moves or blocker). A write
``FORMS`` cannot place, because it is no DynamoDB row, names a family of ``OUTSIDE_THE_ROWS`` instead.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from shared.deployment_freeze import ROUTE_MOVED, ROUTE_MOVED_EVEN, ROUTE_SHARED
from shared.model_pick import AGGREGATES_TABLE_BASE_NAME

#: What the resolver's middleware imports; the tables and their kinds are read by
#: lambda/api/test/test_freeze_route_inventory.py.
__all__ = ['always_refused', 'class_of', 'exempt', 'moved_message', 'refused_in_the_marked_workspace', 'writes_on_read']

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
        **_all(POSTED_READ, "a document's text checked for the assistant's card, a POST for its body; it stores nothing",
               'POST /projects/<project_id>/documents/<document_id>/quote-check',
               'POST /projects/<project_id>/documents/quote-check'),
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

_ENGINEERING: Final = ('the engineering agents\' rows, runs, connections and GitHub Apps are the deployment\'s while '
                       'their scope is default, and their routes read no header outside settings and setup; from M3\'s '
                       'step 7 deploy they are the default workspace\'s (3g3-c slice 3: opened_in)')
#: The feedback boards act in the request's workspace since 7.455.00 (B2a), the insights' enrichment since 7.493.00
#: (B2b-2), a new request and a +1 since 7.557.00 (the owner's F3 (a)), and Promote since 8.00.00 (its list and its
#: project the board's own workspace's); the participants and their asks are split per workspace since 8.00.00 too
#: (shared/participants_access.py ``participants_scope``): lambda/api/test/test_freeze_route_inventory.py lists all
#: of them as honouring the header.

#: (8.00.00, G204) A person's curation's write routes, by file (each in the freeze's two tables below).
CURATION_MEMORY_WRITES: Final = (
    'POST /agents/engineering/memory/<connection_id>',
    'POST /agents/engineering/memory/<connection_id>/<memory_id>/approve',
    'POST /agents/engineering/memory/<connection_id>/<memory_id>/edit',
    'POST /agents/engineering/memory/<connection_id>/<memory_id>/forget',
    'POST /agents/engineering/memory/<connection_id>/<memory_id>/restore',
    'POST /agents/engineering/memory/<connection_id>/retention',
)
CURATION_WRITES: Final = (
    'POST /agents/engineering/skills/<role>/versions/<version>/promote',
    'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/edit',
)

DEPLOYMENT_EVEN_WITH_A_HEADER: Final[dict[str, tuple[str, frozenset[str]]]] = {
    'agents_handler.py': (
        (f"{_ENGINEERING}; and a plan's rows: the deployment's at PLAN# (routed to default by their META, kept where "
         "they are), a workspace only tagged on them before 8.00.00 (a workspace's since then in its layer)"),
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
    'agents_engineering_registry_routes.py': (_ENGINEERING, frozenset({'POST /agents/engineering/registry/cards'})),
    # (8.00.00, G204) A person's curation: the agents' memory and its retention pass, a skill promoted, a pack edited, a
    # run's caps raised, a Learn pass started: voc-engineering's rows of the request's engineering scope, as the
    # skills' and the knowledge packs' decisions above.
    'agents_engineering_memory_routes.py': (_ENGINEERING, frozenset(CURATION_MEMORY_WRITES)),
    'agents_engineering_curation_routes.py': (_ENGINEERING, frozenset(CURATION_WRITES)),
    'agents_engineering_caps_routes.py': (_ENGINEERING, frozenset({'POST /agents/engineering/<run_id>/caps'})),
    'agents_engineering_learn_routes.py': (_ENGINEERING, frozenset({'POST /agents/engineering/learn'})),
    # (8.00.00, G251) A connection's own benchmark cases: the deployment's, as its skills.
    'agents_engineering_bench_routes.py': (_ENGINEERING, frozenset({
        'PUT /agents/engineering/connections/<connection_id>/benchmark-cases/<case_id>'})),
    'agents_engineering_run_routes.py': (_ENGINEERING, frozenset({
        'POST /agents/engineering/<run_id>/steer', 'POST /agents/engineering/<run_id>/restart',
    })),
    # (7.615.00) The engineering agents' Kiro API key, stored and removed, and its models listed again (slice D2b-2):
    # the deployment's, as the roles' models.
    'agents_engineering_kiro_routes.py': (_ENGINEERING, frozenset({
        'PUT /agents/engineering/kiro-key', 'DELETE /agents/engineering/kiro-key', 'POST /agents/engineering/kiro/refresh',
    })),
    # (8.00.00) "Use Fable for the judgement seats" and the roles' models honour the header since 8.00.00, as the hard
    # cap does (the request's scope's own rows: lambda/api/test/test_freeze_route_inventory.py HONOURS_THE_HEADER).
    'agents_engineering_token_routes.py': (_ENGINEERING, frozenset({
        'POST /agents/engineering/token-connections', 'PUT /agents/engineering/connections/<connection_id>/token',
    })),
    'settings_handler.py': (
        ("the deployment's model check and category generation, and a person's own brief and onboarding rows: no "
         "workspace scope (the model picks honour the header since 8.00.00: a workspace's own)"), frozenset({
            'POST /settings/model/check', 'POST /settings/categories/generate', 'PUT /settings/my-briefing',
            'POST /settings/my-briefing/refresh', 'PUT /settings/my-briefing/cards', 'PUT /settings/my-onboarding',
        })),
    'scrapers_handler.py': (
        "the URL analysis is an assist job of the deployment's (its workspace is None)",
        frozenset({'POST /scrapers/analyze-url'})),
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

@dataclass(frozen=True)
class Placement:
    """Where a governed write route stands after the move: why (``reason``), and the ``table`` and ``family`` its
    write lands in (migration_families.py ``FORMS``; ``OUTSIDE`` and a family of ``OUTSIDE_THE_ROWS`` for a write that
    is no DynamoDB row). ``flow``: a family whose flow the route starts or serves, when its own write's family is not
    the one that decides its class (a GitHub App's setup state, which expires, starts the engineering agents' moved
    flow; a new plan's rows are kept, but its steps run the deployment's agents, which moved); the inventory test then
    holds ``flow`` to the class. ``removal``: the route stops or cancels a run, which is never refused (an erasure may
    wait on the run), whatever its family. ``message``: the 409's sentence for its group (moved even with a header
    only), saying what is true for it and what to do."""

    reason: str
    table: str
    family: str
    flow: str = ''
    removal: bool = False
    message: str = ''


#: The table of a write that is no DynamoDB row (``OUTSIDE_THE_ROWS``).
OUTSIDE: Final = ''

#: The writes ``FORMS`` cannot place, being no DynamoDB rows: each family's kind (migration_families.py's words) and
#: why. None is a ``FORMS`` family (the inventory test holds it).
OUTSIDE_THE_ROWS: Final[dict[str, tuple[str, str]]] = {
    'cognito_accounts': ('kept', ("a person's Cognito account (name, address, enabled): the deployment's identity "
                                  'in every workspace')),
    'members': ('moves', ("a new account or a group: the member pass (migration_people.py) turned the groups into "
                          "default's MEMBER# rows; after the move a workspace's members are its own")),
    'schedule_rules': ('kept', ("a source's EventBridge schedule rule, one per deployment (the deployment's breaker "
                                'row is not cleared after the move: integrations_handler.py enable_source)')),
    'nothing_stored': ('kept', 'the route stores nothing'),
}


def _place(reason: str, table: str, family: str, *routes: str, flow: str = '', removal: bool = False,
           message: str = '') -> dict[str, Placement]:
    return dict.fromkeys(routes, Placement(reason, table, family, flow, removal, message))


_AGG: Final = AGGREGATES_TABLE_BASE_NAME
_PARTICIPANTS: Final = 'voc-participants'
_SPLIT_PER_WORKSPACE: Final = ("the participants and their asks are split per workspace since 8.00.00: a request "
                                "naming a workspace acts on that workspace's rows, one naming none on the deployment's "
                                'own, which the deployment keeps at the move')
#: Owners of the routes this slice leaves moved even with a header (decided 2026-12-10 22:29).
_ENGINEERING_OWNER: Final = '3g3-c'

#: The governed write routes the deployment keeps after the move: they go on with or without a header.
SHARED_AFTER_THE_MOVE: Final[dict[str, dict[str, Placement]]] = {
    'settings_handler.py': {
        **_place("the deployment's model choice (named no workspace; a workspace's own picks honour its header)", _AGG,
                 'model_picks', 'PUT /settings/model'),
        **_place("which models the deployment's account can call (its check, and an admin's ask audited)", _AGG,
                 'deployment_settings', 'POST /settings/model/check'),
        **_place('an assist job of the deployment (it expires)', 'voc-jobs', 'jobs',
                 'POST /settings/categories/generate'),
        **_place("a person's onboarding checklist, theirs in every scope", _AGG, 'person_preferences',
                 'PUT /settings/my-onboarding'),
        **_place("the deployment's erasure by email, kept as its job record, which reaches default's copies too; by "
                 'any other field the route refuses it after the move (settings_handler.py '
                 '_refuse_a_deployment_erasure_past_the_move)', _AGG, 'jobs_records', 'POST /settings/erasure'),
        **_place("an admin's resolution of a deployment erasure job's participants part (8.00.00), kept on the job's "
                 'record and its own audit row', _AGG, 'jobs_records', 'POST /settings/erasure/<job_id>/resolve-participants'),
        **_place("an admin's lift of a person's refusal to the agents' memory (8.00.00, shared/erasure_lift.py): the "
                 "deployment's tombstone's lift and its audit row, kept for good; with a header the workspace's own",
                 'voc-engineering', 'audit', 'POST /settings/erasure/agent-memory-lift'),
    },
    'retention_windows_routes.py': _place("the platform's retention windows", _AGG, 'platform',
                                          'PUT /settings/retention-windows'),
    'scrapers_handler.py': _place("the URL analysis, an assist job of the deployment's (it expires)", 'voc-jobs',
                                  'jobs', 'POST /scrapers/analyze-url'),
    'agents_handler.py': {
        **_place("a plan's rows, the deployment's at PLAN# kept where they are (a workspace's, since 8.00.00, in its "
                 "layer)", 'voc-agents', 'plans',
                 'POST /agents/plans/<plan_id>/cancel', 'DELETE /agents/plans/<plan_id>',
                 'POST /agents/plans/<plan_id>/steps/<step_id>/approve',
                 'POST /agents/plans/<plan_id>/steps/<step_id>/decline'),
        **_place("an agent's run cancel: a removal, never refused (an erasure may wait on the run)", 'voc-agents',
                 'agent_runs', 'POST /agents/<agent_id>/runs/<run_id>/cancel', removal=True),
        **_place("an engineering run's stop: a removal, never refused (an erasure may wait on the run)",
                 'voc-engineering', 'engineering', 'POST /agents/engineering/<run_id>/stop', removal=True),
    },
    'agents_engineering_kiro_routes.py': _place(
        "the engineering agents' Kiro API key (its SSM parameter, SETTINGS#engineering / KIRO_KEY and KIRO_MODELS, "
        "and its listings' KIRO_LISTING# rows), the deployment's, scope-free", 'voc-agents', 'deployment_settings',
        'PUT /agents/engineering/kiro-key', 'DELETE /agents/engineering/kiro-key', 'POST /agents/engineering/kiro/refresh'),
    'mcp_oauth_routes.py': {
        **_place('the client registration answers a pre-registered client', OUTSIDE, 'nothing_stored',
                 'POST /oauth/register'),
        # The owner accepted question 13 (2026-12-10 23:23, "1. accept"): MCP's own token rows are MCP's slice.
        **_place("a refresh writes nothing; a code exchange deletes its single-use code binding (voc-jobs "
                 "MCPOAUTH#, expiring) and records its chain on the consent's grant row, which names its workspace (a "
                 "consent after the move is a workspace's, and M3's routes step stamped default's id on every grant "
                 "naming none: MOVED_IN_PLACE), so no chain is the deployment's (2026-12-11 03:54: D2 narrowed)",
                 'voc-projects', 'mcp_tokens', 'POST /oauth/token'),
    },
    'participants_routes.py': {
        **_place(_SPLIT_PER_WORKSPACE, _PARTICIPANTS, 'participant_settings', 'PUT /participants/settings'),
        **_place(_SPLIT_PER_WORKSPACE, _PARTICIPANTS, 'participants',
                 'POST /participants/lists', 'PUT /participants/lists/<list_id>', 'DELETE /participants/lists/<list_id>',
                 'POST /participants/lists/<list_id>/members',
                 'DELETE /participants/lists/<list_id>/members/<person_id>', 'POST /participants/people',
                 'PUT /participants/people/<person_id>', 'DELETE /participants/people/<person_id>'),
    },
    'participants_ask_routes.py': {
        **_place(_SPLIT_PER_WORKSPACE, _PARTICIPANTS, 'projects', 'POST /participants/projects/<project_id>',
                 'DELETE /participants/projects/<project_id>/lists/<list_id>',
                 'DELETE /participants/projects/<project_id>/people/<person_id>'),
        **_place(_SPLIT_PER_WORKSPACE, _PARTICIPANTS, 'participant_asks', 'POST /participants/asks',
                 'POST /participants/asks/<ask_id>/cancel', 'DELETE /participants/asks/<ask_id>'),
    },
    'integrations_handler.py': _place(
        "a source's EventBridge schedule rule, the deployment's; before the move the enable also clears the "
        "deployment's CIRCUIT# breaker row (circuits, which moves), after it leaves it and says so, and while the move "
        'cannot be told answers the retryable 503 (integrations_handler.py enable_source)', OUTSIDE, 'schedule_rules',
        'PUT /sources/<source>/enable', 'PUT /sources/<source>/disable'),
    'users_handler.py': {
        **_place("a person's account, the deployment's identity", OUTSIDE, 'cognito_accounts',
                 'PUT /users/<username>', 'PUT /users/<username>/enable'),
        **_place("a person's flags and way of working, theirs in every scope", _AGG, 'person_flags',
                 'PUT /users/<username>/flags', 'PUT /users/me/ai-mode'),
    },
}

_ENGINEERING_MOVED: Final = ("the engineering agents' rows under their literal scope, which M2 copies into default; "
                             f'refused with any header while the scope is default, and acting in default with its own '
                             f'from the step 7 deploy ({_ENGINEERING_OWNER} slice 3: opened_in)')
_ENGINEERING_SETUP: Final = ("a GitHub App's single-use setup state (CONNECTIONS#default#SETUP, it expires), the first "
                             "step of the engineering agents' moved connect flow, refused with it")
#: The sentences of ``moved_into_default`` (shared/deployment_freeze.py), by group: what is true and what to do.
MEMBERS_MOVED_MESSAGE: Final = ('This deployment has moved into its default workspace: add people and change their '
                                "roles in the workspace's Members settings.")
ENGINEERING_MOVED_MESSAGE: Final = ('This deployment has moved into its default workspace, and the engineering agents '
                                    'open in the default workspace once the move finishes.')
#: Once the engineering scope is default's id (3g3-c slice 3a): the engineering agents are default's, so a request
#: naming no workspace, or another one, is pointed there.
ENGINEERING_IN_DEFAULT_MESSAGE: Final = ('This deployment has moved into its default workspace, and the engineering '
                                         'agents are there now: open them in the default workspace.')

#: The governed write routes refused after the move whatever the header says (409 ``moved_into_default``): their
#: rows moved into default and the route ignores the header. A subset of ``DEPLOYMENT_EVEN_WITH_A_HEADER``.
MOVED_EVEN_WITH_A_HEADER: Final[dict[str, dict[str, Placement]]] = {
    'users_handler.py': _place("a new user or a group change: default's members are its own now (its members page)",
                               OUTSIDE, 'members', 'POST /users', 'PUT /users/<username>/group',
                               message=MEMBERS_MOVED_MESSAGE),
    'agents_handler.py': {
        **_place(_ENGINEERING_MOVED, 'voc-agents', 'engineering',
                 'PUT /agents/engineering/connections/<connection_id>',
                 'DELETE /agents/engineering/connections/<connection_id>',
                 'POST /agents/engineering/connections/<connection_id>/ci-attestation',
                 'DELETE /agents/engineering/connections/<connection_id>/ci-attestation',
                 'PUT /agents/engineering/connections/<connection_id>/issues',
                 'POST /agents/engineering/connections/<connection_id>/fork',
                 'PUT /agents/engineering/connections/<connection_id>/upstream',
                 'POST /agents/engineering/github-apps/conversions',
                 'POST /agents/engineering/github-apps/installations',
                 'POST /agents/engineering/github-apps/<app_id>/check',
                 'DELETE /agents/engineering/github-apps/<app_id>', 'POST /agents/engineering/public-connections',
                 'POST /agents/engineering/requests', 'POST /agents/engineering/requests/<request_id>/confirm',
                 'POST /agents/engineering/requests/<request_id>/decline', message=ENGINEERING_MOVED_MESSAGE),
        **_place(_ENGINEERING_SETUP, 'voc-agents', 'engineering_setup_states',
                 'POST /agents/engineering/github-apps/manifest', 'POST /agents/engineering/github-apps/<app_id>/install',
                 flow='engineering', message=ENGINEERING_MOVED_MESSAGE),
        **_place(_ENGINEERING_MOVED, 'voc-engineering', 'engineering',
                 'POST /agents/engineering/<run_id>/go', 'POST /agents/engineering/<run_id>/messages',
                 'POST /agents/engineering/<run_id>/reactions', 'POST /agents/engineering/<run_id>/signals',
                 'POST /agents/engineering/runs',
                 'POST /agents/engineering/skills/<role>/versions',
                 'POST /agents/engineering/skills/<role>/template/adopt',
                 'POST /agents/engineering/skills/<role>/versions/<version>/accept',
                 'POST /agents/engineering/skills/<role>/versions/<version>/reject',
                 'POST /agents/engineering/skills/<role>/versions/<version>/rollback',
                 'POST /agents/engineering/skills/<role>/versions/<version>/benchmark',
                 message=ENGINEERING_MOVED_MESSAGE),
    },
    'agents_engineering_knowledge_routes.py': _place(
        _ENGINEERING_MOVED, 'voc-engineering', 'engineering',
        'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/approve',
        'POST /agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/reject',
        'POST /agents/engineering/tenets/<connection_id>/versions/<version>/accept',
        'POST /agents/engineering/tenets/<connection_id>/versions/<version>/reject',
        'POST /agents/engineering/docs/<connection_id>/publish', message=ENGINEERING_MOVED_MESSAGE),
    'agents_engineering_bench_routes.py': _place(
        _ENGINEERING_MOVED, 'voc-engineering', 'engineering',
        'PUT /agents/engineering/connections/<connection_id>/benchmark-cases/<case_id>',
        message=ENGINEERING_MOVED_MESSAGE),
    'agents_engineering_registry_routes.py': _place(_ENGINEERING_MOVED, 'voc-engineering', 'engineering',
                                                    'POST /agents/engineering/registry/cards',
                                                    message=ENGINEERING_MOVED_MESSAGE),
    # (8.00.00, G204) A person's curation, as the skills' and the knowledge packs' decisions.
    'agents_engineering_memory_routes.py': _place(_ENGINEERING_MOVED, 'voc-engineering', 'engineering',
                                                  *CURATION_MEMORY_WRITES, message=ENGINEERING_MOVED_MESSAGE),
    'agents_engineering_curation_routes.py': _place(_ENGINEERING_MOVED, 'voc-engineering', 'engineering',
                                                    *CURATION_WRITES, message=ENGINEERING_MOVED_MESSAGE),
    'agents_engineering_caps_routes.py': _place(_ENGINEERING_MOVED, 'voc-engineering', 'engineering',
                                                'POST /agents/engineering/<run_id>/caps',
                                                message=ENGINEERING_MOVED_MESSAGE),
    'agents_engineering_learn_routes.py': _place(_ENGINEERING_MOVED, 'voc-engineering', 'engineering',
                                                 'POST /agents/engineering/learn', message=ENGINEERING_MOVED_MESSAGE),
    'agents_engineering_run_routes.py': _place(_ENGINEERING_MOVED, 'voc-engineering', 'engineering',
                                               'POST /agents/engineering/<run_id>/steer',
                                               'POST /agents/engineering/<run_id>/restart',
                                               message=ENGINEERING_MOVED_MESSAGE),
    'agents_engineering_token_routes.py': _place(_ENGINEERING_MOVED, 'voc-agents', 'engineering',
                                                 'POST /agents/engineering/token-connections',
                                                 'PUT /agents/engineering/connections/<connection_id>/token',
                                                 message=ENGINEERING_MOVED_MESSAGE),
}

#: The routes the freeze refuses whatever the header says (``DEPLOYMENT_EVEN_WITH_A_HEADER``) that after the move are
#: moved with the header honoured: refused naming no workspace (409 ``workspace_required``), going on with one.
MOVED_HONOURING_THE_HEADER: Final[dict[str, dict[str, Placement]]] = {
    'settings_handler.py': _place("a person's brief rows, the request's workspace's own (WS#{ws}#BRIEF, 8.00.00, 3h-S10; "
                                  "question 12: the deployment's are copied into default by the move's briefs step)",
                                  _AGG, 'briefs', 'PUT /settings/my-briefing',
                                  'POST /settings/my-briefing/refresh', 'PUT /settings/my-briefing/cards'),
    'agents_handler.py': _place(
        "a new plan reads the header (_approval_workspace); its rows are kept, and its agents steps run "
        "default's agents: once moved the plan-step Lambda sends the plan's own workspace as the header "
        "(internal-api.ts, every call names the run's workspace since 8.00.00), so a plan made with a header "
        'runs its agents steps in default', 'voc-agents', 'plans', 'POST /agents/plans', flow='agents'),
}

_SHARED_KEYS: Final = frozenset(route for routes in SHARED_AFTER_THE_MOVE.values() for route in routes)
_MOVED_EVEN: Final = {route: placement for routes in MOVED_EVEN_WITH_A_HEADER.values()
                      for route, placement in routes.items()}


#: The engineering agents' routes moved even with a header (``ENGINEERING_MOVED_MESSAGE``'s group).
_ENGINEERING_KEYS: Final = frozenset(route for route, placement in _MOVED_EVEN.items()
                                     if placement.message == ENGINEERING_MOVED_MESSAGE)


def engineering_workspace() -> str | None:
    """The engineering scope when it is a workspace's id (default's, from M3's step 7 deploy: -c
    engineeringWorkspace), else None while it is the literal ``default``: the id of shared/agent_runs_scope.py
    ``runs_workspace``, the one reader (read at each call: a test patches agent_runs_scope's)."""
    from shared.agent_runs_scope import runs_workspace  # (imported here: that module imports the stores' keys)

    own = runs_workspace()
    return own.ws if own is not None else None


def opened_in(route: str, workspace: str | None) -> bool:
    """Whether an engineering route moved even with a header acts in ``workspace`` after the move (3g3-c slice 3a):
    only once the engineering scope is a workspace's id, and only that workspace's own header. Every other request of
    the route keeps its 409 (``moved_message``)."""
    own = engineering_workspace()
    return own is not None and workspace == own and route in _ENGINEERING_KEYS


def class_of(route: str) -> str:
    """``route``'s class after the move: ``ROUTE_SHARED``, ``ROUTE_MOVED_EVEN``, or ``ROUTE_MOVED`` for every other
    (the fail-safe default; ``MOVED_HONOURING_THE_HEADER`` names the ones the freeze refuses with a header)."""
    if route in _SHARED_KEYS:
        return ROUTE_SHARED
    return ROUTE_MOVED_EVEN if route in _MOVED_EVEN else ROUTE_MOVED


def moved_message(route: str) -> str | None:
    """The 409's sentence for a route moved even with a header (its group's; the engineering agents' points to
    default once the scope is its id), else None (the class's own)."""
    if route in _ENGINEERING_KEYS and engineering_workspace() is not None:
        return ENGINEERING_IN_DEFAULT_MESSAGE
    placement = _MOVED_EVEN.get(route)
    return (placement.message or None) if placement is not None else None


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

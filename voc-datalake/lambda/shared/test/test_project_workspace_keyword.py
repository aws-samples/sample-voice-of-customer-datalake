"""Guard of the project stores' scope (docs/multi-workspace.md, "3h, the switch": ``workspace`` is a required keyword).

A project store that drops its caller's workspace reads or writes the deployment's rows while the request is in a
workspace, and nothing at run time tells the two apart: ``workspace=None`` IS the deployment. So since 7.99.00 (3h-S1)
the gate and the stores of ``GUARDED`` take ``workspace`` with no default, and every call spells its scope out:
``workspace=scope`` inside a workspace, ``workspace=None`` for the deployment. Four rules:

* **No default.** Every function (and method) of a ``GUARDED`` module that has a ``workspace`` parameter takes it
  keyword-only with no default; by position only in a private (``_``-named) helper or ``require_deployment``, the
  refusal itself, which no call can leave out.
* **Every call names its scope.** Every call of a keyword one from production code (every module under ``lambda/``
  and ``plugins/``, tests, conftests and the bundled layers left out, and the operator scripts under ``scripts/``)
  passes ``workspace=`` by name. A ``**kwargs`` spread does not count (what it holds cannot be read here), nor does
  handing the function on as a value (``partial(project_pk)``, a callback; a type annotation is not one), nor a
  relative or ``*`` import of a guarded module: each fails.
* **A held scope is passed on.** Inside a function (or a lambda within one) that binds ``workspace``, ``scope`` or
  ``ws`` (a parameter or a local), a guarded call may not pass a literal ``workspace=None`` unless one of its lines
  says why: ``# deployment: <reason>``.
* **The ratchet.** ``LITERAL_NONE`` pins, per module, the guarded calls that name the deployment by a literal None;
  each later 3h slice lowers it.
* **The membership** (since 7.101.00, 3h-S2). The access policy's calls (``MEMBERSHIP_CALLS``) also pass
  ``membership=`` by name (``None`` beside ``workspace=None``; the ratchet does not count it), and a
  ``WorkspaceMembership`` is built only in shared/project_access.py and shared/workspace.py ``membership_of``
  (``MEMBERSHIP_BUILDERS``), so a route hands the gate only the membership it resolved.

The Cognito triggers (``lambda/auth/board_triggers.py``) and the retention worker (``lambda/jobs/retention/``) read
projects outside the API; ``NON_API_READERS`` names them so the scan is proved to reach them.

How a call is resolved: by the imports of its module (``from shared.project_keys import project_pk [as k]``,
``from shared import project_keys [as k]``, ``import shared.document_versions [as v]``, an API module by its bare name
from beside it, ``import projects``), wherever in the module the import is; a guarded module's own calls of its own
functions by their bare names; and a name one guarded module imports from another, called through it
(``document_comments.comments_pk``). A class whose ``__init__`` takes ``workspace`` is called like a function. The
bundle scripts reach the stores through lazy imports (``remap.py`` ``project_keys()``, ``_shared_helpers()``), so there
an attribute call whose receiver no import resolves is matched by the function's name alone (``BY_NAME``), except the
``(module, name)`` pairs of ``BY_NAME_EXCLUDED`` (``assist_jobs.get`` is not every ``dict.get``); any other guarded
name a builtin container's method also has fails a test, so the exclusions never grow unseen.

Since 7.102.00 (3h-S1b) ``GUARDED`` holds every project-adjacent store, not only the gate and the project stores: the
jobs and their notices, the personas' stores, the voice sessions, the human documents, the decisions, the deleted
sources' marks, the participants' project gate, the ballots' and the plan waits' wrappers and the product docs'
extractor; since 7.104.00 the Product tab's stores too (its sources, its context and proposals, its extract and the
sources' reading), and since 7.106.00 the product documents' routes (api/product_context.py). Since 7.219.00 (S1c-a,
a prerequisite of the migration into default) the participants' stores and the Documents Library's keys too.

Since 8.00.00 the shapes the call rule alone could not see are seen too, each by its own test: a guarded class's
method called on an instance (``labels.label(…)``, by the method's name wherever the class is bound); a guarded name
re-exported by a module outside ``GUARDED`` (followed through every re-exporter, ``reexports``), and
``import shared`` with ``shared.project_keys.project_pk``; ``getattr`` on a guarded module or store and an
``importlib`` import of one are refused, and a module named at run time is refused unless it starts with a package no
store is in (``f'agents.nodes.{x}'`` only when no store sits there) or its line says why it is no store
(``# imports no store: <why>``); a guarded module handed on as a value (``m = project_keys``) and an alias an import
binds to two guarded modules; a scope held on an object (``store.workspace``, ``self.scope``) holds a scope for the
literal-None rule; a guarded store's scope under another name with a default (``scope=None``); and a function anywhere
whose scope parameter has a default and reaches a guarded store, directly or through other functions
(``defaulting_wrappers``). Still not seen: a dataclass's ``workspace`` field (its ``__init__`` is generated, so there
is none to read: the memory family's carriers, ``memory_store.Candidate`` and the extractor's ``ExtractionSource``,
hold the rule in the field itself, required and keyword-only since S1c-b). In the bundle scripts (``BY_NAME``) a lazy
helper hands its modules on by design: there every call and every value is matched by the store's name.
"""
from __future__ import annotations

import ast
import functools
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from pathlib import Path
from typing import Final

import pytest

from shared.test.source_trees import FileScan

#: One worker runs this module's tests, so its scans share one parse or scan of each file (shared/test/source_trees.py).
pytestmark = pytest.mark.xdist_group(__name__)
REPO: Final = Path(__file__).resolve().parents[3]
LAMBDA: Final = REPO / 'lambda'
#: The Lambdas, the plugins and the operator scripts (the project bundle's, the registries' backfill, …).
SCANNED: Final = ('lambda', 'plugins', 'scripts')
BUNDLE_SCRIPTS: Final = 'scripts/project_bundle'
#: The project stores and the gate, by module (dotted from lambda/): every function of each that takes ``workspace``.
GUARDED: Final = (
    # The keys, the writes, the partition reads, the gate and the access resolver.
    'shared.project_keys', 'shared.project_writes', 'shared.project_tables', 'shared.project_gate',
    'shared.project_access',
    # The document stores.
    'shared.document_versions', 'shared.document_history', 'shared.document_series', 'shared.document_comments',
    'shared.document_share', 'shared.document_review', 'shared.document_revision',
    # The objects and the pins.
    'shared.prototypes', 'shared.avatar', 'shared.prototype_pins', 'shared.prototype_versions',
    'shared.prototype_feedback', 'shared.prototype_drafts', 'shared.prototype_incorporation',
    # The API's own: a project's create and its object prefixes.
    'api.projects',
    # Since 7.102.00 (3h-S1b): the other project-adjacent stores. The jobs and their notices.
    'shared.jobs', 'shared.job_notices', 'shared.assist_jobs',
    # The personas: the company's, the save, the copy (and its routes), the replace, the overlap and the grounding.
    'shared.company_personas', 'shared.persona_save', 'shared.persona_copy', 'shared.persona_copy_routes',
    'shared.persona_replace', 'shared.persona_overlap', 'shared.persona_grounding',
    # The voice sessions, the human documents, the decisions and the deleted sources' marks.
    'shared.voice_sessions', 'shared.human_documents', 'shared.decision_records', 'shared.deleted_sources',
    # The participants' project gate wrappers, the ballots' and the plan waits'.
    'shared.engagement_identity', 'api.ballots_handler', 'agents.plan_waits',
    # The feedback window's readers (3h-S8, part 2): a call that names no workspace would read the deployment's
    # partitions with no error, so the keyword is required as the project stores' is. The prompt labels likewise: a
    # call naming none would put the deployment's category and source names into a workspace's prompt.
    'shared.feedback', 'shared.prompt_labels_store',
    # The product docs' extractor (its scope a workspace id: a stdlib-only Lambda, its keys a copy held in lockstep).
    'product_doc_extractor.handler',
    # Since 7.104.00: the Product tab's stores, a project's product documents among them (their keys moved from
    # api/product_context.py, which takes no workspace of its own and calls them with the deployment's): the sources,
    # the product context and its proposals, the extract and the sources' reading on the twin.
    'shared.product_sources', 'shared.product_proposals', 'shared.product_extract', 'shared.product_source_worker',
    # Since 7.106.00 (3h-S3b): a project's product documents' routes (the context, the listing and its stall check,
    # the upload and the delete), which take the request's scope; its job-side blocks take none yet (3h-S8).
    'api.product_context',
    # Since 7.219.00 (S1c-a): the participants' stores (their keys, people, lists, asks, intake and erasure) and the
    # Documents Library's keys. The migration (M2) copies every family, so each family's store names its scope: a call
    # that names none would read or write the deployment's rows with no error.
    'shared.participants_keys', 'shared.participants_store', 'shared.participants_lists', 'shared.participants_asks',
    'shared.participants_intake', 'shared.participants_erasure', 'shared.library_keys',
    # Since 7.224.00 (S1c-b): the participants' workspace layer (shared/participants_tables.py) and the memory and
    # agents families: the agents' memory (shared/memory_store.py), the agents store (shared/agents_store.py), the
    # memory extractor (memory/extractor/handler.py) and a person's own objectives (shared/company_context.py), which
    # the migration copies with them.
    'shared.participants_tables', 'shared.memory_store', 'shared.agents_store', 'memory.extractor.handler',
    'shared.company_context',
    # Since 7.267.00 (S1c-c, the guard part): Radar's stores, its scan job (the handler and a brand's scan) and the
    # category gate's configuration reads. Radar's rows and a workspace's categories and restricted sources are
    # families M2 copies, so a call that named no scope would read or write the deployment's with no error. Who may
    # see what is unchanged (the caller's access row and the admin shortcut stay the deployment's: the maintainers'
    # decision, docs/multi-workspace.md).
    'shared.radar_store', 'shared.radar_releases', 'shared.radar_reviews', 'shared.radar_views', 'shared.radar_counts',
    'jobs.radar_scan.handler', 'jobs.radar_scan.scan', 'shared.category_gate',
    # Since 7.305.00 (S1c-c, the rest of its guard; precondition 2 of the migration into default): Radar's and the
    # categories' readers whose scope was a defaulted ``scope`` (Radar's keys, its settings and brand list, the
    # brand labels, the categories' raw and named config) and the wrappers that defaulted ``workspace`` and passed
    # it on (the All view, the scan settings view, the hidden names, the categories config). The processor's Radar
    # write path takes its workspace with Radar's brand claims in a workspace (voc-mp-k's R1).
    'shared.radar_keys', 'shared.radar_settings', 'shared.radar_brands', 'shared.radar_routing', 'shared.api',
    'shared.radar_all', 'shared.radar_exa_routes', 'shared.scope_names', 'shared.feedback_category',
    # Since 7.454.01 (the commit review's finding on 7.448.00): the participants' settings builders and their read
    # (shared/participants_settings.py), whose ``workspace`` had defaulted to the deployment's: a caller that forgot the
    # scope read the deployment's rules for a workspace's people with no error.
    'shared.participants_settings',
)
#: The modules that read projects outside the API (docs/multi-workspace.md, 3h): each must be in the scan.
NON_API_READERS: Final = ('lambda/auth/board_triggers.py', 'lambda/jobs/retention')
#: Where an unresolved attribute call is matched by the function's name alone (the lazy imports above).
BY_NAME: Final = (BUNDLE_SCRIPTS,)
#: The guarded ``(module, name)`` pairs the name-only match leaves out, each one by name (since 7.102.00): by its name
#: alone a ``dict.get`` would read as ``assist_jobs.get``, and the bundle's lazy helpers never reach the assists. Any
#: other guarded name a builtin container's method also has fails ``test_no_other_guarded_name_is_a_builtin_methods``.
BY_NAME_EXCLUDED: Final = frozenset({('shared.assist_jobs', 'get')})
#: The method names of the builtin containers a script's values are (the clash the exclusions above answer).
BUILTIN_METHODS: Final = frozenset(name for kind in (dict, list, set, str, bytes, tuple) for name in dir(kind))
# The ratchet: per module, the guarded calls that name the deployment by a literal ``workspace=None``. Must match
# exactly and may only go down: each later 3h slice that resolves a route's or a job's scope lowers its module's count
# (or removes the entry) in the same change, and a raise is refused in review. Separate from test_ws_raw_access.py's
# `project accessor(workspace=None)` kind, which counts its own accessor list; this one counts every GUARDED call.
#
# 7.102.00 (3h-S1b) raised it once, from 191 in 27 modules to 265 in 35, as the other project-adjacent stores joined
# GUARDED: 78 production calls took the default before and now spell `workspace=None` out, every one the deployment's
# (no route or job resolves a workspace for them yet), net +74 because projects_handler.py's four `version_html` calls
# pass `store.workspace` instead. Per module, the "+n (3h-S1b)" notes below say which calls.
#
# 7.104.00 raised it once more, from 230 in 35 modules (after 3h-S3a lowered it) to 252 in 38, as the Product tab's
# stores (written beside 3h-S1 and S1b, rebased onto them) joined GUARDED: their routes, the product interviewer and
# its transcript name the deployment in 24 calls, `api/product_context.py` in 2 fewer (its rows moved to those
# stores), every one the deployment's (their routes wait in api/projects_handler.py ``NOT_YET``, 3h-S3b and 3h-S3c,
# refused in a workspace before any read). The "(7.104.00)" notes below say which calls.
#
# 7.106.00 (3h-S3b) lowered it from 252 in 38 modules to 223 in 36: the Product tab's source and proposal routes
# (shared/product_source_routes.py, 10, and shared/product_proposal_routes.py, 11, both gone from the list) and
# api/product_context.py's routes (-8; it joined GUARDED) take the request's scope.
#
# 7.116.00 (3h-S3c, the decisions) lowered it by 2: api/projects_handler.py's decision create and edit.
#
# 7.121.00 (3h-S3c, the personas' evidence) lowered it by 4: shared/persona_grounding_routes.py's three (gone from
# the list) and shared/persona_grounding.py's two project keys, which take the workspace; one new literal there names
# the deployment for a focus group's lineage check (`visible_ids`, whose save is refused in a workspace).
#
# 3h-S3c part 3 (the board) lowered it by 1: api/projects_handler.py's `_project_documents`.
#
# 3h-S4 part 1 (the document and persona deletes) lowered it by 7: api/projects.py.
#
# 3h-S4 part 2 (the project's delete) lowered it by 10: api/projects.py's 7, shared/comment_series_delete.py's 1
# and shared/document_comments.py's 2 (both gone from the list).
#
# 7.219.00 (S1c-a) raised it once, by 53 in 6 modules, as the participants' stores and the Documents Library's keys
# joined GUARDED: every call that took the default before spells `workspace=None` out, the deployment as before. The
# participants' routes (shared/participants_routes.py, shared/participants_ask_routes.py) and the ask's send serve the
# deployment's people only (the engagement API has no workspace seam: no route passes one since the stores' plumbing,
# 7.31.00), the board's promote is the deployment's (its project gate names it, shared/feature_requests_routes.py),
# the tokens' mints take their scope since 7.480.00 (their rows deployment-wide by design, naming a workspace's) and the
# erasure's deployment path takes no workspace (reached only by `erase_person`'s `workspace is None`). The calls that
# hold a scope pass it on instead (none raised): the asks' person partition, `remember_token`'s key, a list delete's
# deployment batch, the keys' own index row. Who lowers them: the participants' route threading (a later phase, not
# S1c-a). Per module, the "+n (S1c-a)" notes below say which calls.
#
# 7.224.00 (S1c-b) raised it once more, by 50 in 14 modules, as the participants' workspace layer and the memory and
# agents families joined GUARDED: again every call that took the default before spells `workspace=None` out, the
# deployment as before (the callers that spread a `{'workspace': …}` dict, `**_in(context)`, `**_in_workspace()`,
# `**workspace_kwargs(…)`, name the same value instead, and are not counted: none is a literal). Four of the 50 stand
# where a name the guard reads as a scope is held but is not a workspace (briefing/todos.py's and grounding.py's
# `scope`, the memory or category scope) or where the deployment's row is read as before (onboarding.py's
# objectives signal, a follow-up), each marked on its line. Who lowers them: the memory and agents routes' and jobs'
# threading (their phases). Per module, the notes below say which calls (settings_handler.py's "+6 (S1c-b)", the
# rest under the "S1c-b:" line at the end).
# 7.267.00 (S1c-c, the guard part) raised it once, by 12 in 8 modules, as Radar's stores, its scan job and the
# category gate's reads joined GUARDED: every call that took the default before spells `workspace=None` out, the
# deployment as before. They were the deployment's then: the daily brief and its Radar cards, the agents' project pick
# and seed, a category grant's check and three routes' category scopes; the calls that hold a scope pass it on (none
# raised: the Radar API's and the scan's own pass the request's or the run's workspace). Since lowered by the brief's
# (3h-S10), the agents' (3g3, 8.00.00) and the users API's own workspace slices; S1c-c's access part, who may see what
# in a workspace, is built too (a workspace's own category access, 7.456.00: users_handler.py `_access_workspace`).
# Per module, the "+n (S1c-c)" notes below say which calls.
# 3h-S9 (7.268.00, a credential's pin) moved 2 and lowered nothing: the mint's and the consent's marked Nones are now
# shared/mcp_workspace_pin.py's, the by-design deployment checks of its one pin decision.
# The room votes in a workspace (7.301.00, area 5 V1) lowered api/ballots_handler.py from 10 to 0: its checks take the
# facilitator request's scope or the public route's routed workspace.
# 3h-S3c part 4 (the company persona library) lowered it by 6: shared/company_personas_routes.py's two (gone from the
# list: the library's read and its container's META take the request's scope) and api/projects_handler.py's four
# persona ops the library binds (the edit, the note, the persona check, the avatars' signing).
# 3h-S3c part 5 (the persona copy and promote) lowered it by 7: shared/persona_copy_routes.py's seven (gone from the
# list: the promote's, the copy-sources' library and project list, a persona count, the source's META and the two
# copies take the request's scope).
LITERAL_NONE: Final[dict[str, int]] = {
    # +1 (3h-S1c-b): company_context_block joins the guard; an agent run's company context is the deployment's until
    # agent runs take a workspace (3g3-r).
    # +1 (company context per workspace): the design system's read (`design_system_block`) joins the keyword; an
    # agent run's design system is the deployment's for the same reason.
    # +1 (3h-S8, part 2): the review aggregation's prompt labels name the deployment (the agents' runs are 3g3).
    # +2 (S1c-c): the project pick's categories config (a category's owners, its label); the agents' runs are 3g3.
    # (3h-S7: feedback_form_handler.py's 1, the public submit's pin row, left with the submit part: it is the form's
    # scope's, from its lookup row.)
    # +1 (3h-S1b): a deleted product doc's citing documents (`mark_citing_documents`).
    # -2 (7.104.00): the Product tab's rows are read and written by their own stores (shared/product_sources.py,
    # shared/product_proposals.py), so the context's read and write, the source rows' listing and the upload's
    # record name the deployment once each; the delete also names it to `forget_source`.
    # -8 (3h-S3b, 7.106.00): the routes' context read and write, the listing and its stall check, the upload's keys,
    # record and put, and the delete's keys, citing documents and proposals take the request's scope. What stays is
    # the jobs' and assists' (3h-S8): the product report (its context, sources, document keys and counted create) and
    # the PRD / PR-FAQ and visual-brief blocks' reads.
    # -1 (3h-S8, part 2): the product-context block reads its caller's scope (its context and ready sources); the
    # report's own call names the deployment.
    # -5 (3h-S8, part 4): the product report takes its job's scope (its context, sources, block, document keys and
    # counted create); what stays is the visual brief block's read (the prototype build's, 3h-S7).
    # -1 (3h-S7's build, 7.397.00): the visual brief block reads its caller's scope; none left there.
    # lambda/api/projects.py: none since 3h-S7 part 2c (7.351.00): every literal workspace=None call there now takes its scope.
    # +6 -4 (3h-S1b): the job row (`create_job` in `_started_job`), the project assist (`assist_jobs.start`) and the
    # four decision routes name the deployment; the four `version_html` calls pass their PrototypeStore's
    # `store.workspace` (the S1 follow-up).
    # -5 +4 (3h-S3a): the gate (`_gate_meta`, `_project_access_for`), the create and the board's viewable filter
    # (`_gate_meta_batch_chunk`, `_viewable_project_ids`) pass the request's scope; the company library's four persona
    # ops, handed on as values before, now call `update_persona`, `add_persona_note`, `require_persona` and
    # `with_signed_avatars` naming the deployment (the library is refused in a workspace by the middleware).
    # -2 (3h-S3c, 7.116.00): a decision's create and edit pass the request's scope; Pursue's two (the decision's read
    # and the seeded job's note) stay the deployment's with its job (3h-S8).
    # -1 (3h-S3c, the board): a row's project documents are read in the request's scope (`_project_documents`).
    # -3 (3h-S8, part 1): a job's row is the request's scope's (`_started_job`'s create, the job list's and a job's
    # status' reads); the prototype drafts' job reads name the deployment through the new keyword (3h-S7).
    # -2 (3h-S8, part 2): the project assist's start takes the request's scope (the job's key, `project_pk`, and
    # `assist_jobs.start`'s workspace).
    # -9 (3h-S8, part 3): a document's persona review and "Revise from comments" read and write in the request's and
    # the job's scope (the starts' document, reviewers and threads, the works' document, reviewers, evidence and pass).
    # -3 (3h-S8, part 4): Pursue's decision read and its seeded job's note, and the methodology forecast's project
    # read (`_methodology_items`), take the request's scope.
    # -1 (3h-S8, part 5): a job's delete removes the request's scope's row (`_delete_job_row`'s key).
    # -3 (3h-S7, part 1): the pin routes read the prototype's row (`_pin_prototype_row`), the pins and the series'
    # feedback in the request's scope.
    # +9 (3h-S7, part 2): `prototype_document` and `prototype_store` take a required workspace, so the routes still
    # refused in a workspace name the deployment, each marked: the drafts' start, read, Apply (its store and signed
    # row) and discard, the walkthrough draft's start and its job's work (the outline and the walkthrough read and
    # save pass the request's scope).
    # -6 (3h-S7's drafts part 1, 7.357.00): a draft's read, Apply and discard take the request's scope (the start
    # stays the deployment's, marked, until its job runs in a workspace).
    # -5 (3h-S7's walkthrough draft, 7.358.00): its start, its work and its sources take their scope.
    # -2 (3h-S7's drafts part 2, 7.359.00): a draft's start reads its prototype and store in the request's scope.
    # lambda/api/projects_handler.py: none since 3h-S7's build (7.397.00): the build's id checks take the request's scope.
    # (lambda/api/scrapers_handler.py: none since 8.00.00: the URL analysis's assist, its start and its poll, takes the
    # request's scope, a workspace's own job.)
    # +6 (S1c-b): the company context's and a person's own objectives' routes (their reads and writes), the
    # deployment's (no route passes a workspace to them yet: shared/company_context.py).
    # +1 (S1c-c): the problems' hidden category names (`_hidden_category_names`), judged against the deployment's.
    # -7 +6 (company context per workspace): the company context's, a person's objectives' and the hidden names'
    # calls take the request's scope through the projects seam (`_context_scope`); the design references' reads (the
    # 404 check, the duplicate check, "Apply" and the worker's read) and the two deployment key builders
    # (`_design_system_key`, the logo's row; `_reference_key`) name the deployment, as their routes are refused in a
    # workspace until the design objects move (`DESIGN_OBJECT_ROUTES`).
    # -6 (company context per workspace, part 2a): the design references' reads and their two key builders take the
    # request's scope (the logo, the references' create, refresh, archive, apply and "Use this logo", the worker's
    # read). 8.00.00: the categories' generate assist and its job's read take the request's scope too: none left.
    # lambda/api/users_handler.py: -1, to none (category access per workspace, 7.456.00): a grant is checked against
    # the categories of the workspace it is set in (`_access_workspace`), so none names the deployment by a literal.
    'lambda/api/verification_fixture_provider.py': 7,
    # -1 each, to none (company context per workspace, part 2b): the capture worker's and the logo render's reference
    # read take the event's workspace (`event_scope`), so neither names the deployment by a literal any more.
    # lambda/briefing/build.py, providers.py, signals.py and radar_cards.py: to none (8.00.00, 3h-S10): the brief is
    # its workspace's, every read in the build's scope (the message's `workspace_id`, None for the deployment's).
    # +5 (3h-S1b): the chain's job progress and outcome (`JobContext`, `update_job_status`): its steps are the
    # deployment's (the error step alone passes the run's scope).
    # +2 (3h-S8, part 2): the product-context block's and the feedback window's keywords name the deployment for the
    # PRD / PR-FAQ chain (its job is 3h-S8's later part); +1 the prompt labels'.
    # -15 (3h-S8, part 4): the PRD / PR-FAQ chain and the product report run in their job's scope, on the direct path
    # and every Step Functions step: the project's partition, the feedback window and labels, the product context, the
    # allocation, the listing and the save, and each step's job progress and outcome. What stays is the prototype
    # build's and its drafts' (3h-S7).
    # +1 (3h-S1c-b): company_context_block joins the guard, so `_company_knowledge`'s no-grounding fallback is counted
    # here too (marked `# deployment:` on the line; no production path reaches it, and the prototype is refused in a
    # workspace, 3h-S7).
    # +1 (3h-S7, part 1): the pins' store takes the keyword, so a feedback draft's pin reads (`_incorporation_input`'s
    # `get_pin`) name the deployment (marked on the line; the draft job is refused in a workspace until 3h-S7's drafts).
    # +1 (3h-S7, part 2): the build's pin form (`_with_pin_widget`'s `ensure_pin_form`, marked: the build is NOT_YET).
    # +1 (company context per workspace): the prototype build's design-system read (`design_system_block`) joins the
    # keyword, the deployment's with the prototype build (3h-S7).
    # -8 (3h-S7's drafts part 2, 7.359.00): the draft job reads and writes in its job's scope; `_document_by_id` and
    # `_project_name` take a required keyword, so the build's source reads and its name name the deployment (marked:
    # the build is NOT_YET).
    # -7 (3h-S7's build, 7.397.00): the build's sources, name, grounding, design system, logo, object and version take
    # its job's scope; what stayed was `_company_knowledge`'s fallback without a grounding, which takes its caller's
    # scope since 8.00.00 (lambda/jobs/document_generator/handler.py: none left).
    # (3h-S8, part 5: the merger's 7 and the persona importer's 2 left: both run in their job's scope.)
    'lambda/jobs/retention/registries.py': 2,
    # +1 (3h-S1b): the deployment's upload (`projects/…`), handed to `_extract_document`; a workspace's upload passes
    # the workspace id its key and claim named. The deployment's by design (its key names no workspace), marked on the
    # line (8.00.00).
    'lambda/product_doc_extractor/handler.py': 1,
    # (3h-S8, the second half of part 5: research_step_handler.py's 20 left: every step runs in its run's scope.)
    # (3h-S3c part 4: company_personas_routes.py's 2 left: the library's META and read take the request's scope.)
    # +1 (7.148.00): a deployment project's delete removes its review links (`delete_deployment_link`, the link row's
    # key); since 3h-S4 part 2 a workspace's project delete removes its own with the scope (`delete_workspace_link`).
    'lambda/shared/document_share.py': 1,
    # (3h-S4, part 2: its 1 left, the deployment's series delete and a workspace project's share one `_delete_series`,
    # which takes the scope.)
    # +1 (S1c-c's readers, 7.294.00): the deployment's Radar version key (`RADAR_VERSION_KEY`, a module constant).
    'lambda/shared/data_version.py': 1,
    # (3h-S4, part 2: its 2 left, 7.200.00's: a workspace's thread is put in the same transaction as the deployment's,
    # its project's META checked in the scope.)
    # (lambda/shared/feature_requests_routes.py and feature_requests_promote.py: none since 8.00.00, the promote acts in
    # the board's workspace: its project gate, settings, requesters list, upserts, membership and link take its scope.)
    # (shared/participants_lists.py: +3 in 7.558.00, the deployment's link puts and take-backs; none since 8.00.00, they
    # take the scope, ``link_while_project_stands``, and the board promote's wrapper is gone. shared/
    # engagement_identity.py: none since 8.00.00, ``project_stands`` takes the scope and its deployment wrapper is gone.)
    # 3h-S9 (7.268.00): a credential's pin. The mint's and the consent's marked Nones moved here (each -1 in
    # api/mcp_tokens_handler.py and shared/mcp_oauth_consent_routes.py, now 0). By design: a credential made outside
    # any workspace pins a deployment project, and a refused pin's project that lives in the deployment is checked
    # there (both marked on the line).
    'lambda/shared/mcp_workspace_pin.py': 2,
    # +4 (S1c-a): the erasure's deployment path (`_erase_deployment`'s person read and list removals, `_delete_rows`'
    # project links and META), which takes no workspace: `erase_person` reaches it only when its workspace is None.
    'lambda/shared/participants_erasure.py': 4,
    # +1 +1 (8.00.00, a workspace's daily email cap): the scope's settings (`scope_settings`) and a workspace's
    # settings save (`put_settings`) read the deployment's row for its `workspace_daily_max`, the most a workspace's
    # daily cap may be (a limit its administrators set, no data; both marked on the line).
    'lambda/shared/participants_intake.py': 1,
    'lambda/shared/participants_routes.py': 1,
    # (3h-S3c part 5: persona_copy_routes.py's 7 left: the promote, the sources, the counts and the copies take the
    # request's scope.)
    # (3h-S8, part 5: the live count's 2 left: it reads the request's scope's feedback window.)
    # (3h-S3c, 7.121.00: the persona's and the META's keys take the workspace; 8.00.00: the focus group's lineage
    # check, `visible_ids`, takes the save's scope too, so persona_grounding.py's last literal left.)
    # (3h-S3c, the Validate step: project_validation.py 2, project_validation_routes.py 9 and validation_documents.py
    # 2 left: every call takes the request's or the job's scope.)
    # (shared/project_writes.py: none since 8.00.00, ``deployment_project_live`` is gone: ``project_live`` takes its
    # caller's scope.)
    # (3h-S7, part 1: prototype_feedback.py's 2 and prototype_pins.py's 6 left: the series' versions and pins, a pin's
    # row, reply, status and mark take their caller's scope.)
    # (3h-S3c, the voice: voice_session_routes.py 5, voice_sessions.py 5, voice_subjects.py 1 and voice_transcripts.py
    # 4 left: every call takes the request's or the job's scope.)
    # The bundle scripts and the backfill are the deployment's by design (they refuse a workspace).
    'scripts/project_bundle/exporter.py': 1,
    'scripts/project_bundle/remap.py': 1,
    'scripts/projects/backfill_review_registries.py': 1,
    # +5 (7.200.00): the one-off sweep of what deleted deployment projects left (their META, a link's row, a series'
    # partition): the deployment's registries name only the deployment's projects.
    'scripts/projects/sweep_deleted_project_reviews.py': 5,
    # +1: the one-off audit backfill reads a finished deployment project's META (the deployment's registry names only
    # the deployment's projects).
    'scripts/projects/backfill_project_delete_audit.py': 1,
    # +3 (7.558.00): the one-off removal of finished deployment deletes' participant links reads their META and their
    # links' partition, and removes them (the deployment's registry names only the deployment's projects).
    'scripts/projects/backfill_deleted_project_links.py': 3,
    # +2 (3h-M1b-3): the migration's dry run asks whether an account owns deployment rows (its objectives' key, its
    # personal memories' partition): the deployment's rows are what it counts, by design. +1 (7.419.00): its count
    # of a deleted project's leftover links reads the deployment project's META.
    'scripts/workspaces/migration_people.py': 3,
    # +4 (7.409.00, the projects' objects): the copy reads a deployment project's objects at the deployment's keys
    # (a product document's raw, source and extracted keys; a prototype's page), each copied under default's prefix.
    'scripts/workspaces/migration_row_objects.py': 4,
    # +1 (7.410.00, the review links): the copy reads a linked project's META at the deployment's key, whether the
    # deployment deleted the project (its links are then refused, never copied into default); +1 (7.531.00, the
    # company personas' delta): LIBRARY_PROJECT_PK names the deployment's persona library container, the source the
    # delta reads; +1 (7.541.00, the review links' delta): a gone link's project META at the deployment's key, the source
    # the delta judges a link by.
    'scripts/workspaces/migrate_copy.py': 3,
    # +4 (7.411.00, the documents library): the copy reads an item's row, its original and its text at the
    # deployment's keys, each copied under default's prefix, and checks an item's stored key is its own original's.
    'scripts/workspaces/migration_library.py': 4,
    # +1 (7.443.00, M3-4's deleted-projects route): the route reads a deleted project's META at the deployment's key,
    # the row whose deletion it records in default's registry.
    'scripts/workspaces/migration_routes.py': 1,
    # S1c-b: the memory and agents families' calls that took the default, the deployment's as before.
    # (lambda/agents/heartbeat/engineering.py: 0 since 7.590.00, 3g3-c slice 3: its reads and writes are the
    # engineering agents' scope's, runs_workspace.)
    # +3: the heartbeat's run, workflow and agents reads.
    # +1 (S1c-c's readers, 7.294.00): an agent's prompt labels the deployment's categories (`get_raw_categories_config`).
    # (0 since 7.590.00, 3g3-c slice 3: the engineering agents' skips are their pass's scope's.)
    # +8: the conductor store's run keys.
    # +3: the agents API's helpers that take no request context (an agent, a run, the agents list).
    # (lambda/api/agents_handler.py: 0 since 8.00.00, the default agent's seed reads its own scope's categories;
    # -3, 7.590.00: the run requests' agents and Run now's run read are the engineering scope's.)
    # lambda/briefing/todos.py: to none (8.00.00, 3h-S10): the to-dos' agents, memories and hidden names are the
    # brief's workspace's (`ctx.workspace`).
    # +5: a run's resume (its agent and run keys, the run read); -1 at the landing: the last-run-status write's agent
    # key moved into shared/agents_store.py's write_last_run_status (a jscpd/clones_struct dedupe).
    # (lambda/shared/agent_seed.py: 0 since 8.00.00, the default agent seeded per scope, its scope passed on.)
    # (lambda/shared/agents_engineering_registry_routes.py: 0 since 7.590.00, the engineering agents' scope.)
    # (lambda/shared/agents_store.py: 0 since 7.590.00, mark_engineering_running taking the scope.)
    # (lambda/shared/engineering_agent_runs.py: 0 since 7.590.00, 3g3-c slice 3: the engineering agents' runs are
    # their scope's, runs_workspace.)
    # (lambda/shared/grounding.py: none since 8.00.00: prompt recall, `_recall`, passes on the scope it is handed.)
    # (company context per workspace: onboarding's objectives signal reads the row the my-context route writes, the
    # workspace's once the projects seam resolves it, so its 1 left.)
}


@dataclass(frozen=True)
class Guarded:
    module: str
    name: str


def _module_path(dotted: str) -> Path:
    return LAMBDA.joinpath(*dotted.split('.')).with_suffix('.py')


def _is_test(rel: Path) -> bool:
    parts, name = rel.parts, rel.name
    return ('test' in parts or 'tests' in parts or 'layers' in parts or 'node_modules' in parts
            or '__pycache__' in parts or name.startswith('test_') or name.endswith('_test.py') or name == 'conftest.py')


def production_files() -> list[Path]:
    found = []
    for top in SCANNED:
        found.extend(path for path in sorted((REPO / top).rglob('*.py')) if not _is_test(path.relative_to(REPO)))
    return found


KEYWORD: Final = 'keyword'
POSITIONAL: Final = 'positional'
#: The one public function that takes its scope by position: the refusal itself, whose first argument is the scope.
POSITIONAL_PUBLIC: Final = frozenset({'require_deployment'})
PUBLIC_POSITIONAL: Final = 'by position (a public store takes it keyword-only)'


def _workspace_parameter(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str | None:
    """None when ``node`` takes no ``workspace``; else ``KEYWORD`` (keyword-only, no default), ``POSITIONAL`` (by
    position, no default, in a private helper, ``_``-named, or ``require_deployment``: no call can leave it out) or
    what is wrong (a default, or a public function's by position)."""
    args = node.args
    keywords = [arg.arg for arg in args.kwonlyargs]
    if 'workspace' in keywords:
        default = args.kw_defaults[keywords.index('workspace')]
        return KEYWORD if default is None else f'a default ({ast.unparse(default)})'
    positional = [arg.arg for arg in (*args.posonlyargs, *args.args)]
    if 'workspace' not in positional:
        return None
    first_default = len(positional) - len(args.defaults)
    index = positional.index('workspace')
    if index >= first_default:
        return f'a default ({ast.unparse(args.defaults[index - first_default])})'
    return POSITIONAL if node.name.startswith('_') or node.name in POSITIONAL_PUBLIC else PUBLIC_POSITIONAL


def _scoped_functions(tree: ast.Module) -> Iterator[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    """Every function and method of a module, by its qualified name."""
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            yield node.name, node
        elif isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, ast.FunctionDef | ast.AsyncFunctionDef):
                    yield f'{node.name}.{member.name}', member


def guarded_names(dotted: str) -> dict[str, str]:
    """The callable names of ``dotted`` that take ``workspace`` → what is wrong with it ('' when nothing is)."""
    found = {}
    for qualified, node in _scoped_functions(ast.parse(_module_path(dotted).read_text(encoding='utf-8'))):
        state = _workspace_parameter(node)
        if state is None:
            continue
        cls, _, member = qualified.rpartition('.')
        if not cls:
            found[qualified] = state
        elif member == '__init__':
            found[cls] = state
        else:
            found[qualified] = state
    return found


@functools.cache
def _guarded_table() -> dict[str, frozenset[str]]:
    """The names a call is checked for: a function or class of each module whose ``workspace`` is a keyword (one
    taken by position cannot be left out, and a default fails the first rule whatever its kind)."""
    own = {dotted: frozenset(name for name, state in guarded_names(dotted).items()
                             if '.' not in name and state != POSITIONAL) for dotted in GUARDED}
    return {dotted: names | _reexports(dotted, own) for dotted, names in own.items()}


def _reexports(dotted: str, own: dict[str, frozenset[str]]) -> frozenset[str]:
    """The guarded names ``dotted`` imports from another guarded module, so a call through it is one of theirs
    (``document_comments.comments_pk``, ``projects.version_partition_key``)."""
    path = _module_path(dotted)
    found = set()
    for node in ast.parse(path.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            base = _resolve_module(node.module, path)
            found.update(alias.asname or alias.name for alias in node.names
                         if base is not None and alias.name in own[base])
    return frozenset(found)


def _resolve_module(dotted: str, importer: Path) -> str | None:
    """The guarded module an import names from ``importer`` (an API module by its bare name from beside it)."""
    beside = importer.parent.joinpath(*dotted.split('.')).with_suffix('.py')
    if beside.is_file() and beside.is_relative_to(LAMBDA):
        dotted = '.'.join(beside.relative_to(LAMBDA).with_suffix('').parts)
    return dotted if dotted in GUARDED else None


@dataclass
class Bindings:
    functions: dict[str, Guarded]
    modules: dict[str, str]
    #: Imports of a guarded module the resolver cannot follow (relative, or ``*``): ``(line, module)``.
    unresolvable: list[tuple[int, str]]
    #: Modules outside ``GUARDED`` that re-export guarded names, by the local name bound to them.
    reexporters: dict[str, dict[str, Guarded]] = dataclass_field(default_factory=dict)
    #: Top-level packages bound by ``import shared`` (so ``shared.project_keys.project_pk`` is seen).
    roots: set[str] = dataclass_field(default_factory=set)
    #: A local name an import binds to a guarded module or name after binding it to another: ``(line, name)``.
    rebound: list[tuple[int, str]] = dataclass_field(default_factory=list)
    #: The local names an import bound (a guarded module's own names are bound without one).
    imported: set[str] = dataclass_field(default_factory=set)
    #: Every name imported from a guarded module, by local name → ``module.name`` (its classes among them).
    from_guarded: dict[str, str] = dataclass_field(default_factory=dict)
    #: The guarded module this file is (its own classes' methods are called on ``self``), or None.
    own: str | None = None

    def bind_function(self, local: str, target: Guarded, line: int) -> None:
        if local in self.imported and (self.functions.get(local) != target or local in self.modules):
            self.rebound.append((line, local))
        self.functions[local] = target
        self.imported.add(local)

    def bind_module(self, local: str, module: str, line: int) -> None:
        if local in self.imported and (self.modules.get(local) != module or local in self.functions):
            self.rebound.append((line, local))
        self.modules[local] = module
        self.imported.add(local)


def _relative_module(node: ast.ImportFrom, path: Path) -> str | None:
    """The dotted module (from lambda/) a relative import names, None outside lambda/."""
    if not path.is_relative_to(LAMBDA):
        return None
    package = path.parent.relative_to(LAMBDA).parts
    base = package[:len(package) - (node.level - 1)] if node.level > 1 else package
    return '.'.join((*base, *(node.module.split('.') if node.module else ())))


def _module_file(dotted: str, importer: Path) -> Path | None:
    """The production file an import of ``dotted`` from ``importer`` reaches: beside the importer (an API module or a
    script's sibling by its bare name), else under lambda/; None for anything else (a library)."""
    for base in (importer.parent, LAMBDA):
        found = base.joinpath(*dotted.split('.')).with_suffix('.py')
        if found.is_file():
            return found
    return None


def _module_level(tree: ast.Module) -> Iterator[ast.stmt]:
    """The module's statements outside any function or class (inside ``if`` / ``try`` blocks too): what it exports."""
    pending = list(tree.body)
    while pending:
        node = pending.pop(0)
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            continue
        yield node
        pending.extend(child for child in ast.iter_child_nodes(node) if isinstance(child, ast.stmt))


@functools.cache
def reexports() -> dict[Path, dict[str, Guarded]]:
    """Per production file outside ``GUARDED``, the guarded names it imports at module level (and so re-exports),
    followed through other re-exporters until nothing changes: a call through it is the guarded store's."""
    table = _guarded_table()
    guarded_files = {_module_path(dotted): dotted for dotted in GUARDED}
    imports: dict[Path, list[tuple[Path, str, str]]] = {}
    for path in production_files():
        if path in guarded_files:
            continue
        for node in _module_level(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                source = _module_file(node.module, path)
                if source is not None:
                    imports.setdefault(path, []).extend((source, alias.name, alias.asname or alias.name)
                                                         for alias in node.names)
    found: dict[Path, dict[str, Guarded]] = {}
    changed = True
    while changed:
        changed = False
        for path, names in imports.items():
            for source, name, local in names:
                dotted = guarded_files.get(source)
                target = (Guarded(dotted, name) if dotted is not None and name in table[dotted]
                          else found.get(source, {}).get(name))
                if target is not None and found.setdefault(path, {}).get(local) != target:
                    found[path][local] = target
                    changed = True
    return found


def _bindings(tree: ast.Module, path: Path, table: dict[str, frozenset[str]]) -> Bindings:
    bindings = Bindings({}, {}, [])
    own = '.'.join(path.relative_to(LAMBDA).with_suffix('').parts) if path.is_relative_to(LAMBDA) else None
    if own in table:
        bindings.own = own
        bindings.functions.update({name: Guarded(own, name) for name in table[own]})
    reexported = reexports()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module = _resolve_module(alias.name, path)
                source = _module_file(alias.name, path)
                if module is not None and alias.asname is None and '.' in alias.name:
                    bindings.roots.add(alias.name.split('.')[0])
                    bindings.modules[alias.name] = module
                elif module is not None:
                    bindings.bind_module(alias.asname or alias.name, module, node.lineno)
                elif source in reexported:
                    bindings.reexporters[alias.asname or alias.name] = reexported[source]
                elif alias.asname is None and alias.name in {dotted.split('.')[0] for dotted in GUARDED}:
                    bindings.roots.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.level > 0:
            relative = _relative_module(node, path)
            names = {relative, *(f'{relative}.{alias.name}' for alias in node.names)} if relative else set()
            bindings.unresolvable.extend((node.lineno, name) for name in sorted(names & set(GUARDED)))
        elif isinstance(node, ast.ImportFrom) and node.module:
            _bind_from(bindings, node, path, table, reexported)
    return bindings


def _bind_from(bindings: Bindings, node: ast.ImportFrom, path: Path, table: dict[str, frozenset[str]],
               reexported: dict[Path, dict[str, Guarded]]) -> None:
    """One ``from X import …``: a guarded name, a guarded submodule, a name a re-exporter holds, or a re-exporter."""
    assert node.module is not None
    base = _resolve_module(node.module, path)
    source = _module_file(node.module, path)
    for alias in node.names:
        local = alias.asname or alias.name
        if base is not None and alias.name == '*':
            bindings.unresolvable.append((node.lineno, base))
        elif base is not None and alias.name in table[base]:
            bindings.bind_function(local, Guarded(base, alias.name), node.lineno)
            bindings.from_guarded[local] = f'{base}.{alias.name}'
        elif (submodule := _resolve_module(f'{node.module}.{alias.name}', path)) is not None:
            bindings.bind_module(local, submodule, node.lineno)
        elif base is not None:
            bindings.from_guarded[local] = f'{base}.{alias.name}'  # (a class whose methods take the scope)
        elif source in reexported and alias.name in reexported[source]:
            bindings.bind_function(local, reexported[source][alias.name], node.lineno)
        elif (inner := _module_file(f'{node.module}.{alias.name}', path)) in reexported:
            bindings.reexporters[local] = reexported[inner]


def _dotted(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        inner = _dotted(node.value)
        return None if inner is None else f'{inner}.{node.attr}'
    return None


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    target: str
    problem: str

    def __str__(self) -> str:
        return f'{self.path}:{self.line}: {self.target} {self.problem}'


def _receiver_module(receiver: str, bindings: Bindings) -> str | None:
    """The guarded module an attribute's receiver names: a bound alias, or a dotted path under ``import shared``."""
    module = bindings.modules.get(receiver)
    if module is None and receiver in GUARDED and receiver.split('.', maxsplit=1)[0] in bindings.roots:
        return receiver
    return module


def _target(node: ast.AST, bindings: Bindings, table: dict[str, frozenset[str]], by_name: frozenset[str],
            name_match: bool) -> Guarded | None:
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
        return bindings.functions.get(node.id)
    if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load):
        receiver = _dotted(node.value)
        module = _receiver_module(receiver, bindings) if receiver else None
        if module is not None:
            return Guarded(module, node.attr) if node.attr in table[module] else None
        reexporter = bindings.reexporters.get(receiver) if receiver else None
        if reexporter is not None:
            return reexporter.get(node.attr)
        if name_match and node.attr in by_name:
            return Guarded('?', node.attr)
    return None


def _annotations(node: ast.AST) -> Iterator[ast.expr]:
    """The type annotations ``node`` holds (a class named there is a type, not a call handed on)."""
    if isinstance(node, ast.arg | ast.AnnAssign) and node.annotation is not None:
        yield node.annotation
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.returns is not None:
        yield node.returns


#: Names that hold a scope: a guarded call inside a function binding one must pass it on, not a literal None.
SCOPE_NAMES: Final = frozenset({'workspace', 'scope', 'ws'})
#: The marker that lets a literal None stand where a scope is held: ``# deployment: <why>`` on one of the call's lines.
DEPLOYMENT_MARKER: Final = re.compile(r'#\s*deployment:\s*\S')
LITERAL_NONE_HELD: Final = ('passes a literal workspace=None where a scope is held: pass it on, or say why on the '
                            'line (`# deployment: <reason>`)')


@dataclass
class Scanned:
    findings: list[Finding]
    #: The guarded calls the module makes, and how many of them name the deployment by a literal ``workspace=None``.
    calls: int
    literal_none: int


FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda


def _parameters(node: FunctionNode) -> frozenset[str]:
    args = node.args
    return frozenset(arg.arg for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs))


def _assigned(node: FunctionNode) -> frozenset[str]:
    return frozenset(inner.id for inner in ast.walk(node) if isinstance(inner, ast.Name)
                     and isinstance(inner.ctx, ast.Store))


def _per_function(tree: ast.Module,
                  extend: Callable[[FunctionNode, frozenset[str]], frozenset[str]]) -> dict[int, frozenset[str]]:
    """For every node, the names ``extend`` gave the functions (and lambdas) around it, each from the one around
    it."""
    found: dict[int, frozenset[str]] = {}

    def visit(node: ast.AST, outer: frozenset[str]) -> None:
        names = extend(node, outer) if isinstance(node, FunctionNode) else outer
        found[id(node)] = names
        for child in ast.iter_child_nodes(node):
            visit(child, names)

    visit(tree, frozenset())
    return found


def _held_scope_names(node: FunctionNode, outer: frozenset[str]) -> frozenset[str]:
    bound = _parameters(node) if isinstance(node, ast.Lambda) else _parameters(node) | _assigned(node)
    names = outer | (bound & SCOPE_NAMES)
    if any(isinstance(inner, ast.Attribute) and inner.attr in SCOPE_NAMES and isinstance(inner.ctx, ast.Load)
           for inner in ast.walk(node)):
        # A scope held on an object (``store.workspace``, ``self.scope``) is held too.
        names = names | {'workspace'}
    return names


def _held_scopes(tree: ast.Module) -> dict[int, frozenset[str]]:
    """For every node inside a function (or lambda), the scope names that function or one around it binds (its
    parameters and the names it assigns)."""
    return _per_function(tree, _held_scope_names)


#: The access policy's calls (3h-S2): each decides on the caller's membership of the project's workspace, so it takes
#: ``membership`` as it takes ``workspace``, a required keyword spelled out at every call (``membership=None`` beside
#: ``workspace=None`` for the deployment). The ratchet counts the ``workspace=None`` only: a ``membership=None``
#: always stands beside one (``project_access.require_membership`` refuses any other pairing at run time), so counting
#: it too would count each deployment call twice.
MEMBERSHIP_CALLS: Final = frozenset({
    'shared.project_access.resolve_access', 'shared.project_access.sharing_summary',
    'shared.project_gate.require_project_level', 'shared.project_gate.require_viewable_pin'})
MEMBERSHIP_MISSING: Final = 'is called without membership= (None for the deployment, membership_of(context) in one)'


def by_name_names(table: dict[str, frozenset[str]]) -> frozenset[str]:
    """The names an unresolved attribute call is matched by in ``BY_NAME``: every guarded name but the excluded pairs'
    (a name another guarded module also has stays)."""
    return frozenset(name for module, names in table.items() for name in names
                     if (module, name) not in BY_NAME_EXCLUDED)


def _is_literal_none(node: ast.Call) -> bool:
    return any(keyword.arg == 'workspace' and isinstance(keyword.value, ast.Constant) and keyword.value.value is None
               for keyword in node.keywords)


# ── The shapes the call rule alone could not see (8.00.00) ─────────────────────────────────────────────────────────

@functools.cache
def guarded_methods() -> dict[str, frozenset[str]]:
    """Per guarded class (``module.Class``), its methods whose ``workspace`` is a keyword: a call on an instance
    (``labels.label(…)``) is checked by the method's name in every module that binds the class."""
    found: dict[str, set[str]] = {}
    for dotted in GUARDED:
        for name, state in guarded_names(dotted).items():
            cls, _, member = name.partition('.')
            if member and state == KEYWORD:
                found.setdefault(f'{dotted}.{cls}', set()).add(member)
    return {cls: frozenset(members) for cls, members in found.items()}


def _instance_methods(bindings: Bindings) -> dict[str, str]:
    """The guarded methods a module may call on an instance (its classes bound by import, or its own): name → class."""
    bound = set(bindings.from_guarded.values())
    owners = {f'{module}.' for module in bindings.modules.values()} | (
        {f'{bindings.own}.'} if bindings.own is not None else set())
    return {member: cls for cls, members in guarded_methods().items()
            if cls in bound or any(cls.startswith(owner) for owner in owners)
            for member in members}


def _instance_target(node: ast.AST, bindings: Bindings, methods: dict[str, str]) -> Guarded | None:
    """A call of a guarded class's method on an instance (any receiver that is no module), by the method's name."""
    if not (isinstance(node, ast.Attribute) and node.attr in methods):
        return None
    receiver = _dotted(node.value)
    if receiver is not None and (_receiver_module(receiver, bindings) or receiver in bindings.reexporters):
        return None
    return Guarded(methods[node.attr], node.attr)


#: The calls that reach a module or an attribute by a name computed at run time.
DYNAMIC_IMPORTS: Final = frozenset({'importlib.import_module', 'import_module', '__import__'})
#: The reason a computed import names no store: ``# imports no store: <why>`` on one of its lines.
NO_STORE_MARKER: Final = re.compile(r'#\s*imports no store:\s*\S')
REACHED_BY_GETATTR: Final = 'is reached through getattr: call it by name, passing workspace='
IMPORTED_DYNAMICALLY: Final = 'is imported through importlib: import it by name'
COMPUTED_IMPORT: Final = ('imports a module named at run time: name it, or say on the line why it is no store '
                          '(`# imports no store: <why>`)')
MODULE_AS_VALUE: Final = 'is handed on as a value: call its stores through it by name, passing workspace='
REBOUND: Final = 'is bound again: a name of a guarded store or module keeps one binding'
SCOPE_NAMED_OTHERWISE: Final = ('takes its scope under another name with a default: name it workspace (`*, workspace`, '
                                 'no default)')
DEFAULTING_WRAPPER: Final = ('defaults its workspace and passes it on to a guarded store: make it a required keyword '
                             '(`*, workspace`, no default)')


def _string_constants(tree: ast.Module) -> dict[str, str]:
    """The module-level names bound once to a string literal (``BROWSER_MODULE = 'design_capture.browser'``)."""
    found: dict[str, str] = {}
    for node in _module_level(tree):
        value = node.value if isinstance(node, ast.Assign | ast.AnnAssign) else None
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            found.update({target.id: value.value for target in targets if isinstance(target, ast.Name)})
    return found


def _names_a_guarded_module(dotted: str, path: Path) -> bool:
    source = _module_file(dotted, path)
    return _resolve_module(dotted, path) is not None or (source is not None and source in reexports())


def _dynamic_findings(node: ast.Call, path: Path, rel: str, lines: list[str], bindings: Bindings,
                      constants: dict[str, str]) -> list[Finding]:
    """A ``getattr`` on a guarded module or store, an ``importlib`` import of one, or of a module named at run time
    without the reason it is no store."""
    called = _dotted(node.func)
    first = node.args[0] if node.args else None
    if called == 'getattr' and first is not None:
        receiver = _dotted(first)
        reached = receiver is not None and (_receiver_module(receiver, bindings) or receiver in bindings.reexporters
                                            or receiver in bindings.functions)
        return [Finding(rel, node.lineno, receiver or '?', REACHED_BY_GETATTR)] if reached else []
    if called not in DYNAMIC_IMPORTS or first is None:
        return []
    named = first.value if isinstance(first, ast.Constant) and isinstance(first.value, str) else (
        constants.get(first.id) if isinstance(first, ast.Name) else None)
    if named is not None:
        return [Finding(rel, node.lineno, named, IMPORTED_DYNAMICALLY)] if _names_a_guarded_module(named, path) else []
    prefix = _static_prefix(first)
    if '.' in prefix and not any(dotted.startswith(prefix) for dotted in _store_modules()):
        return []  # (a package of no store: ``f'agents.nodes.{node_type}'``)
    # (the reason on the call's lines or the line just above it)
    marked = any(NO_STORE_MARKER.search(line) for line in lines[max(node.lineno - 2, 0):node.end_lineno])
    return [] if marked else [Finding(rel, node.lineno, ast.unparse(first), COMPUTED_IMPORT)]


def _static_prefix(node: ast.expr) -> str:
    """The literal start of an f-string (``f'agents.nodes.{x}'`` → ``agents.nodes.``); '' for anything else."""
    if isinstance(node, ast.JoinedStr) and node.values and isinstance(node.values[0], ast.Constant):
        return str(node.values[0].value)
    return ''


@functools.cache
def _store_modules() -> frozenset[str]:
    """Every module a dynamic import could reach a store through: the guarded ones and the re-exporters (dotted from
    lambda/)."""
    return frozenset(GUARDED) | frozenset('.'.join(path.relative_to(LAMBDA).with_suffix('').parts)
                                          for path in reexports() if path.is_relative_to(LAMBDA))


def _parents(tree: ast.Module) -> dict[int, ast.AST]:
    return {id(child): node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}


def _locals(tree: ast.Module) -> dict[int, frozenset[str]]:
    """For every node inside a function (or lambda), the names that function or one around it binds (its parameters
    and the names it assigns): a load of one of them is that local, not a module-level import of the same name."""
    return _per_function(tree, lambda node, outer: outer | _parameters(node) | _assigned(node))


def _rebinding_findings(tree: ast.Module, rel: str, bindings: Bindings) -> list[Finding]:
    """A guarded module used as a value (``m = project_keys``, ``f(project_keys)``: what holds it then reaches its
    stores unseen), and a local name an import binds to a guarded module or name after binding it to another (the
    resolver would read every call through the last one). A function's own name of the same spelling (a parameter, a
    local) is that local. In the bundle scripts (``BY_NAME``) a lazy helper hands its modules on by design: there every
    call is matched by the store's name, whatever holds the module."""
    findings = [Finding(rel, line, name, REBOUND) for line, name in bindings.rebound]
    if rel.startswith(BY_NAME):
        return findings
    parents = _parents(tree)
    shadowed = _locals(tree)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
                and (node.id in bindings.modules or node.id in bindings.reexporters)
                and node.id not in shadowed.get(id(node), frozenset())):
            continue
        parent = parents.get(id(node))
        is_receiver = isinstance(parent, ast.Attribute) and parent.value is node
        is_getattr = isinstance(parent, ast.Call) and _dotted(parent.func) == 'getattr'
        if not (is_receiver or is_getattr):
            findings.append(Finding(rel, node.lineno, node.id, MODULE_AS_VALUE))
    return findings


def _passes_on(call: ast.Call, name: str) -> bool:
    """Whether ``call``'s ``workspace=`` is computed from the local ``name``."""
    return any(keyword.arg == 'workspace' and any(isinstance(inner, ast.Name) and inner.id == name
                                                  for inner in ast.walk(keyword.value)) for keyword in call.keywords)


def _holds_scope(arg: ast.arg, *, typed_only: bool = False) -> bool:
    """Whether a parameter holds a workspace's scope: typed as a ``WorkspaceScope`` (optional or not), or, unless
    ``typed_only``, named ``workspace``, ``scope`` or ``ws`` with no type (a ``scope: CategoryScope`` is no
    workspace's)."""
    if arg.annotation is not None:
        return SCOPE_ANNOTATION.fullmatch(ast.unparse(arg.annotation).strip('\'"')) is not None
    return not typed_only and arg.arg in SCOPE_NAMES


def _defaulted_scopes(node: ast.FunctionDef | ast.AsyncFunctionDef, *, typed_only: bool = False) -> set[str]:
    """The function's parameters that hold a scope (``_holds_scope``) and have a default."""
    args = node.args
    positional = [*args.posonlyargs, *args.args]
    defaulted = positional[len(positional) - len(args.defaults):] + [
        arg for arg, default in zip(args.kwonlyargs, args.kw_defaults, strict=True) if default is not None]
    return {arg.arg for arg in defaulted if _holds_scope(arg, typed_only=typed_only)}


@dataclass(frozen=True)
class Flow:
    """What one function does with the scope it takes (a parameter named ``workspace``, ``scope`` or ``ws``, or typed
    as a ``WorkspaceScope``): whether it hands one to a guarded call's ``workspace=``, and the production functions it
    hands one to (``(file, name)``, resolved by the module's imports), so a wrapper of a wrapper is seen too."""

    rel: str
    name: str
    line: int
    defaulted: frozenset[str]
    #: The scope parameters handed to a guarded call's ``workspace=``.
    to_guarded: frozenset[str]
    #: ``(file, function, parameter)``: a scope parameter handed to that production function.
    to_functions: frozenset[tuple[Path, str, str]]


def _scope_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    args = node.args
    return {arg.arg for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs) if _holds_scope(arg)}


def _local_functions(tree: ast.Module, path: Path) -> tuple[dict[str, tuple[Path, str]], dict[str, Path]]:
    """The module's own top-level functions and the production functions it imports by name (local name → where),
    and the production modules it binds (local name → file)."""
    functions = {node.name: (path, node.name) for node in tree.body
                 if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)}
    modules: dict[str, Path] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if (found := _module_file(alias.name, path)) is not None:
                    modules[alias.asname or alias.name] = found
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            source = _module_file(node.module, path)
            for alias in node.names:
                inner = _module_file(f'{node.module}.{alias.name}', path)
                if inner is not None:
                    modules[alias.asname or alias.name] = inner
                elif source is not None:
                    functions[alias.asname or alias.name] = (source, alias.name)
    return functions, modules


def _carried(call: ast.Call, names: set[str]) -> set[str]:
    """The local ``names`` one of ``call``'s arguments is computed from."""
    values = [*call.args, *(keyword.value for keyword in call.keywords)]
    return {inner.id for value in values for inner in ast.walk(value)
            if isinstance(inner, ast.Name) and inner.id in names}


def flows_of(path: Path, source: str, table: dict[str, frozenset[str]]) -> list[Flow]:
    """The scope flows of every function of one file (outside ``GUARDED``: there the first rule holds already)."""
    if _is_guarded_file(path):
        return []
    tree = ast.parse(source)
    bindings = _bindings(tree, path, table)
    methods = _instance_methods(bindings)
    functions, modules = _local_functions(tree, path)
    rel = path.relative_to(REPO).as_posix()
    by_name = by_name_names(table) if rel.startswith(BY_NAME) else frozenset()
    flows = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) or not (names := _scope_names(node)):
            continue
        to_guarded: set[str] = set()
        to_functions: set[tuple[Path, str, str]] = set()
        for call in ast.walk(node):
            if not isinstance(call, ast.Call):
                continue
            guarded = (_target(call.func, bindings, table, by_name, bool(by_name))
                       or _instance_target(call.func, bindings, methods))
            if guarded is not None:
                to_guarded |= {name for name in names if _passes_on(call, name)}
            elif (target := _function_target(call.func, functions, modules)) is not None:
                to_functions |= {(*target, name) for name in _carried(call, names)}
        flows.append(Flow(rel, node.name, node.lineno, frozenset(_defaulted_scopes(node)), frozenset(to_guarded),
                          frozenset(to_functions)))
    return flows


def _function_target(func: ast.expr, functions: dict[str, tuple[Path, str]],
                     modules: dict[str, Path]) -> tuple[Path, str] | None:
    if isinstance(func, ast.Name):
        return functions.get(func.id)
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id in modules:
        return modules[func.value.id], func.attr
    return None


def defaulting_wrappers(flows: list[Flow]) -> list[Finding]:
    """The functions whose scope parameter has a default and which hand it on to a guarded store, directly or
    through other functions (followed to a fixpoint): their callers may leave the scope out."""
    by_key = {(REPO / flow.rel, flow.name): flow for flow in flows}
    forwarding = {key for key, flow in by_key.items() if flow.to_guarded}
    changed = True
    while changed:
        before = len(forwarding)
        forwarding |= {key for key, flow in by_key.items()
                       if any((file, function) in forwarding for file, function, _ in flow.to_functions)}
        changed = len(forwarding) != before

    def handed_on(flow: Flow) -> set[str]:
        return set(flow.to_guarded) | {name for file, function, name in flow.to_functions
                                       if (file, function) in forwarding}

    return sorted((Finding(flow.rel, flow.line, flow.name, DEFAULTING_WRAPPER) for flow in by_key.values()
                   if flow.defaulted & handed_on(flow)), key=str)


def scan(path: Path, table: dict[str, frozenset[str]], source: str | None = None) -> Scanned:
    """The calls of ``path`` (or of ``source``, read as if it were ``path``) that leave a guarded function's
    ``workspace`` out or drop a scope they hold, how many guarded calls it makes and how many name the deployment by
    a literal None."""
    text = path.read_text(encoding='utf-8') if source is None else source
    lines = text.splitlines()
    tree = ast.parse(text)
    bindings = _bindings(tree, path, table)
    rel = path.relative_to(REPO).as_posix()
    name_match = rel.startswith(BY_NAME)
    by_name = by_name_names(table)
    held = _held_scopes(tree)
    findings = [Finding(rel, line, module, 'is imported relatively or with *: import it by name')
                for line, module in bindings.unresolvable]
    methods = _instance_methods(bindings)
    constants = _string_constants(tree)

    def guarded_target(node: ast.Call) -> Guarded | None:
        return (_target(node.func, bindings, table, by_name, name_match)
                or _instance_target(node.func, bindings, methods))

    calls = literal_none = 0
    called: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        findings.extend(_dynamic_findings(node, path, rel, lines, bindings, constants))
        target = guarded_target(node)
        if target is None:
            continue
        called.add(id(node.func))
        calls += 1
        name = f'{target.module}.{target.name}'
        if _is_literal_none(node):
            literal_none += 1
            marked = any(DEPLOYMENT_MARKER.search(line) for line in lines[node.lineno - 1:node.end_lineno])
            if held.get(id(node)) and not marked:
                findings.append(Finding(rel, node.lineno, name, LITERAL_NONE_HELD))
        if not any(keyword.arg == 'workspace' for keyword in node.keywords):
            spread = any(keyword.arg is None for keyword in node.keywords)
            findings.append(Finding(rel, node.lineno, name,
                                    'gets its workspace through **kwargs: spell workspace= out' if spread
                                    else 'is called without workspace='))
        if name in MEMBERSHIP_CALLS and not any(keyword.arg == 'membership' for keyword in node.keywords):
            findings.append(Finding(rel, node.lineno, name, MEMBERSHIP_MISSING))
    skipped = called | {id(inner) for node in ast.walk(tree) for annotation in _annotations(node)
                        for inner in ast.walk(annotation)}
    for node in ast.walk(tree):
        if id(node) in skipped or not isinstance(node, ast.Name | ast.Attribute):
            continue
        # (in the bundle scripts a store's name alone marks it: one handed on uncalled is seen there too)
        target = _target(node, bindings, table, by_name, name_match)
        if target is not None:
            findings.append(Finding(rel, node.lineno, f'{target.module}.{target.name}',
                                    'is handed on as a value: call it, passing workspace='))
    findings.extend(_rebinding_findings(tree, rel, bindings))
    return Scanned(findings, calls, literal_none)


def _is_guarded_file(path: Path) -> bool:
    return path in _guarded_files()


@functools.cache
def _guarded_files() -> frozenset[Path]:
    return frozenset(_module_path(dotted) for dotted in GUARDED)


#: A parameter typed as a workspace's scope (``WorkspaceScope``, optional or not).
SCOPE_ANNOTATION: Final = re.compile(r'WorkspaceScope( \| None)?|None \| WorkspaceScope|Optional\[WorkspaceScope\]')


def scope_parameters(dotted: str) -> list[str]:
    """The functions of ``dotted`` that take a ``WorkspaceScope`` under another name than ``workspace`` with a default
    (``scope=None``: a call that leaves it out reads the deployment's rows, and the call rule does not see it). One
    without a default cannot be left out: it fails at the call."""
    found = []
    for qualified, node in _scoped_functions(ast.parse(_module_path(dotted).read_text(encoding='utf-8'))):
        found.extend(f'{qualified}({name}=…)'
                     for name in sorted(_defaulted_scopes(node, typed_only=True) - {'workspace'}))
    return found


def test_every_guarded_module_exists_and_takes_a_workspace():
    missing = [dotted for dotted in GUARDED if not _module_path(dotted).is_file() or not guarded_names(dotted)]
    assert not missing, f'GUARDED names a module that is gone or takes no workspace: {missing}'


@pytest.mark.parametrize('dotted', GUARDED)
def test_workspace_is_a_required_keyword(dotted):
    """No default: a store that is not told its scope fails at the call, never falls back to the deployment."""
    wrong = {name: state for name, state in guarded_names(dotted).items() if state not in (KEYWORD, POSITIONAL)}
    assert not wrong, f'{dotted}: `workspace` must have no default (`*, workspace: …`): {wrong}'


@pytest.mark.parametrize('dotted', GUARDED)
def test_a_guarded_scope_is_named_workspace(dotted):
    """8.00.00: a store's scope under another name (``scope=None``) escapes both rules; it is named ``workspace``."""
    assert not scope_parameters(dotted), f'{dotted}: {SCOPE_NAMED_OTHERWISE}: {scope_parameters(dotted)}'


#: Each production module's scan, once for the two tests that read every module.
_SCANS: Final = FileScan(lambda path, source: scan(path, _guarded_table(), source))


def test_every_call_passes_its_workspace():
    findings = [str(finding) for path in production_files() for finding in _SCANS(path).findings]
    assert not findings, ('a project store is called without its scope: pass `workspace=` (None for the '
                          f'deployment, the resolved scope in a workspace): {len(findings)} calls\n'
                          + '\n'.join(findings))


#: Every production function's scope flow, once (shared/test/source_trees.py: only each file's result is kept).
_FLOWS: Final = FileScan(lambda path, source: flows_of(path, source, _guarded_table()))


def test_no_wrapper_defaults_a_scope_it_passes_on():
    """8.00.00: a function outside ``GUARDED`` whose scope has a default and reaches a guarded store (directly, or
    through other functions) lets its callers leave the scope out, which the call rule would never see."""
    findings = [str(finding) for finding in defaulting_wrappers(
        [flow for path in production_files() for flow in _FLOWS(path)])]
    assert not findings, '\n'.join(findings)


def _literal_nones() -> dict[str, int]:
    counts = {path.relative_to(REPO).as_posix(): _SCANS(path).literal_none for path in production_files()}
    return {module: count for module, count in counts.items() if count}


def test_the_literal_nones_match_the_ratchet():
    """Each module names the deployment by a literal ``workspace=None`` exactly as often as ``LITERAL_NONE`` says: a
    new one fails until its count is raised in the same change (refused in review), one removed fails until the count
    is lowered, so every change to the list shows in the diff."""
    found = _literal_nones()
    differ = {module: {'allowed': LITERAL_NONE.get(module, 0), 'found': found.get(module, 0)}
              for module in sorted(set(found) | set(LITERAL_NONE)) if found.get(module) != LITERAL_NONE.get(module)}
    assert not differ, f'literal workspace=None calls differ from LITERAL_NONE (lower an entry when a call moves): {differ}'


def test_every_ratchet_entry_counts_something():
    assert all(count > 0 for count in LITERAL_NONE.values())


@pytest.mark.parametrize('reader', NON_API_READERS)
def test_the_non_api_readers_are_scanned(reader):
    scanned = {path.relative_to(REPO).as_posix() for path in production_files()}
    files = sorted(path for path in scanned if path == reader or path.startswith(f'{reader}/'))
    assert files, f'{reader} is not in the scan'
    sources = [(REPO / path).read_text(encoding='utf-8') for path in files]
    assert any('get_projects_table' in source or 'PROJECTS_TABLE' in source for source in sources), (
        f'{reader} no longer reads projects: take it out of NON_API_READERS')


def test_retention_is_resolved():
    """The retention worker's store calls are seen (an import style the resolver misses would pass them silently)."""
    table = _guarded_table()
    calls = sum(scan(path, table).calls for path in production_files()
                if path.relative_to(REPO).as_posix().startswith('lambda/jobs/retention/'))
    assert calls > 0


#: Where a probe is read as if it sat: the scan resolves an import from its module's own folder.
PROBE: Final = LAMBDA / 'shared' / '_workspace_guard_probe.py'
MISSING: Final = 'is called without workspace='


def _probe(source: str, path: Path = PROBE) -> list[str]:
    return [f'{finding.line}: {finding.target} {finding.problem}'
            for finding in scan(path, _guarded_table(), source).findings]


@pytest.mark.parametrize(('source', 'expected'), [
    ('from shared.project_keys import project_pk\nproject_pk("p")\n', [f'2: shared.project_keys.project_pk {MISSING}']),
    ('from shared.project_keys import project_pk as pk\npk("p")\n', [f'2: shared.project_keys.project_pk {MISSING}']),
    ('from shared import project_keys\nproject_keys.project_pk("p")\n',
     [f'2: shared.project_keys.project_pk {MISSING}']),
    ('import shared.document_versions\nshared.document_versions.series_head_version(1, "p")\n',
     [f'2: shared.document_versions.series_head_version {MISSING}']),
    ('import shared.document_versions as v\nv.series_head_version(1, "p")\n',
     [f'2: shared.document_versions.series_head_version {MISSING}']),
    ('def f():\n    from shared.project_gate import read_gate_meta\n    read_gate_meta(1, "p")\n',
     [f'3: shared.project_gate.read_gate_meta {MISSING}']),
    ('from shared.prototype_versions import PrototypeStore\nPrototypeStore(table=1)\n',
     [f'2: shared.prototype_versions.PrototypeStore {MISSING}']),
    ('from shared.project_keys import project_pk\nproject_pk("p", **options)\n',
     ['2: shared.project_keys.project_pk gets its workspace through **kwargs: spell workspace= out']),
    ('from functools import partial\nfrom shared.project_keys import project_pk\npartial(project_pk, "p")\n',
     ['3: shared.project_keys.project_pk is handed on as a value: call it, passing workspace=']),
    ('from shared.project_keys import project_pk\nproject_pk("p", workspace=None)\n', []),
    ('from shared.project_keys import project_pk\nproject_pk("p", workspace=scope)\n', []),
    ('from shared.project_keys import PROJECT_PREFIX\nlen(PROJECT_PREFIX)\n', []),
    ('from shared.ids import timestamped_id\ntimestamped_id("p")\n', []),
    (('from shared.prototype_versions import PrototypeStore\ndef f(s: PrototypeStore) -> PrototypeStore:\n'
      '    t: PrototypeStore = s\n    return t\n'), []),
])
def test_the_resolver_sees_every_import_style(source, expected):
    assert _probe(source) == expected


# ── 8.00.00: the shapes the call rule alone could not see, each failing on a seeded example ──────────────────────

def test_a_method_called_on_an_instance_is_seen():
    source = ('from shared.radar_routing import BrandLabels\nlabels = BrandLabels()\n'
              'labels.label(t, p, "k")\nlabels.label(t, p, "k", workspace=None)\n')
    assert 'label' in guarded_methods()['shared.radar_routing.BrandLabels']
    assert _probe(source) == [f'3: shared.radar_routing.BrandLabels.label {MISSING}']


def test_the_processors_instance_call_is_counted():
    found = scan(LAMBDA / 'processor' / 'handler.py', _guarded_table())
    source = (LAMBDA / 'processor' / 'handler.py').read_text(encoding='utf-8')
    assert 'radar_brand_labels.label(' in source
    assert found.calls >= source.count('radar_brand_labels.label(')


def test_a_name_reexported_by_a_module_outside_guarded_is_seen_through_it():
    path, names = next((path, names) for path, names in sorted(reexports().items())
                       if path.parent == LAMBDA / 'shared' and names)
    local, target = sorted(names.items())[0]
    module = path.stem
    assert _probe(f'from shared.{module} import {local}\n{local}("p")\n') == [
        f'2: {target.module}.{target.name} {MISSING}']
    assert _probe(f'from shared import {module}\n{module}.{local}("p")\n') == [
        f'2: {target.module}.{target.name} {MISSING}']


def test_a_dotted_call_under_import_shared_is_seen():
    assert _probe('import shared\nshared.project_keys.project_pk("p")\n') == [
        f'2: shared.project_keys.project_pk {MISSING}']


@pytest.mark.parametrize(('source', 'expected'), [
    ('from shared import project_keys\ngetattr(project_keys, name)("p")\n', [f'2: project_keys {REACHED_BY_GETATTR}']),
    ('from shared.project_keys import project_pk\ngetattr(project_pk, "__call__")("p")\n',
     [f'2: project_pk {REACHED_BY_GETATTR}',
      '2: shared.project_keys.project_pk is handed on as a value: call it, passing workspace=']),
    ('import importlib\nimportlib.import_module("shared.project_keys")\n',
     [f'2: shared.project_keys {IMPORTED_DYNAMICALLY}']),
    ('import importlib\nNAME = "shared.project_keys"\nimportlib.import_module(NAME)\n',
     [f'3: shared.project_keys {IMPORTED_DYNAMICALLY}']),
    ('import importlib\nimportlib.import_module(name)\n', [f'2: name {COMPUTED_IMPORT}']),
    ('import importlib\nimportlib.import_module(f"shared.{x}")\n', [f"2: f'shared.{{x}}' {COMPUTED_IMPORT}"]),
    ('import importlib\nimportlib.import_module(name)  # imports no store: a grammar package\n', []),
    ('import importlib\nimportlib.import_module(f"no_such_package.{x}")\n', []),
    ('import importlib\nimportlib.import_module("json")\ngetattr(obj, name)\n', []),
])
def test_getattr_and_importlib_on_a_store_are_refused(source, expected):
    assert _probe(source) == expected


@pytest.mark.parametrize(('source', 'expected'), [
    ('from shared import project_keys\nkeys = project_keys\nkeys.project_pk("p")\n',
     [f'2: project_keys {MODULE_AS_VALUE}']),
    ('from shared import project_keys\nhelper(project_keys)\n', [f'2: project_keys {MODULE_AS_VALUE}']),
    ('from shared.project_keys import project_pk\npk = project_pk\npk("p")\n',
     ['2: shared.project_keys.project_pk is handed on as a value: call it, passing workspace=']),
    ('import shared.project_keys as m\nimport shared.document_versions as m\nm.project_pk("p", workspace=None)\n',
     [f'2: m {REBOUND}']),
    ('from shared import project_keys\ndef f(project_keys):\n    return project_keys\n', []),
])
def test_a_rebound_store_or_module_is_seen(source, expected):
    assert _probe(source) == expected


@pytest.mark.parametrize(('source', 'expected'), [
    (('from shared.project_keys import project_pk\ndef f(store):\n    return project_pk("p", workspace=None)\n'
      '    store.workspace\n'), [f'3: shared.project_keys.project_pk {LITERAL_NONE_HELD}']),
    (('from shared.project_keys import project_pk\ndef f(self):\n    s = self.scope\n'
      '    return project_pk("p", workspace=None)\n'), [f'4: shared.project_keys.project_pk {LITERAL_NONE_HELD}']),
])
def test_a_scope_held_on_an_object_is_held(source, expected):
    assert _probe(source) == expected


def test_a_scope_under_another_name_with_a_default_is_named():
    tree = ast.parse('def a(t, scope: WorkspaceScope | None = None): ...\n'
                     'def b(t, scope: WorkspaceScope): ...\ndef c(t, scope: CategoryScope | None = None): ...\n'
                     'def d(t, *, source: "WorkspaceScope | None" = None): ...\n')
    found = {node.name: _defaulted_scopes(node, typed_only=True) for node in tree.body
             if isinstance(node, ast.FunctionDef)}
    assert found == {'a': {'scope'}, 'b': set(), 'c': set(), 'd': {'source'}}


def _wrappers(source: str) -> list[str]:
    return [f'{finding.line}: {finding.target}'
            for finding in defaulting_wrappers(flows_of(PROBE, source, _guarded_table()))]


@pytest.mark.parametrize(('source', 'expected'), [
    (('from shared.project_keys import project_pk\ndef f(*, workspace=None):\n'
      '    return project_pk("p", workspace=workspace)\n'), ['2: f']),
    (('from shared.project_keys import project_pk\ndef g(workspace):\n    return project_pk("p", workspace=workspace)\n'
      'def f(scope: WorkspaceScope | None = None):\n    return g(scope)\n'), ['4: f']),
    ('from shared.project_keys import project_pk\ndef f(*, workspace):\n    return project_pk("p", workspace=workspace)\n',
     []),
    (('from shared.project_keys import project_pk\n'
      'def f(scope: CategoryScope | None = None, *, workspace):\n    return project_pk(scope, workspace=workspace)\n'), []),
])
def test_a_wrapper_that_defaults_its_scope_and_passes_it_on_is_seen(source, expected):
    assert _wrappers(source) == expected


def test_a_name_reexported_by_a_guarded_module_is_seen_through_it():
    source = 'from shared import document_comments as dc\ndc.comments_pk("p", "s")\n'
    assert _probe(source) == [f'2: shared.document_comments.comments_pk {MISSING}']


def test_an_api_module_resolves_by_its_bare_name_beside_it():
    source = 'import projects\nprojects.create_project({}, caller)\n'
    assert _probe(source, LAMBDA / 'api' / '_probe.py') == [f'2: api.projects.create_project {MISSING}']
    assert _probe(source) == []


def test_a_bundle_script_is_matched_by_name():
    """remap.py's lazy helpers (``helpers.keys``) resolve to no import, so there the name alone decides."""
    source = 'helpers.keys.version_partition_key("p")\nhelpers.keys.version_partition_key("p", workspace=None)\n'
    assert _probe(source, REPO / BUNDLE_SCRIPTS / '_probe.py') == [f'1: ?.version_partition_key {MISSING}']
    assert _probe(source) == []


def test_an_excluded_pair_is_not_matched_by_name():
    """``assist_jobs.get`` is guarded, but a bundle script's ``row.get(…)`` is a dict's: by name alone it is left out,
    while the same call through an import is still seen."""
    assert 'get' in _guarded_table()['shared.assist_jobs']
    assert _probe('row.get("pk")\n', REPO / BUNDLE_SCRIPTS / '_probe.py') == []
    assert _probe('from shared import assist_jobs\nassist_jobs.get("pk", "job")\n') == [
        f'2: shared.assist_jobs.get {MISSING}']


def test_every_excluded_pair_is_a_guarded_name():
    """An exclusion whose store no longer has the name (renamed, unguarded) is stale: drop it."""
    table = _guarded_table()
    assert all(name in table.get(module, ()) for module, name in BY_NAME_EXCLUDED)


def test_no_other_guarded_name_is_a_builtin_methods():
    """The exclusions cannot grow unseen: a guarded name a builtin container's method also has (a store's ``keys``,
    ``update``, ``pop``…) fails here, to be renamed or excluded by its pair in review. Today only ``get``, excluded."""
    table = _guarded_table()
    clashes = {(module, name) for module, names in table.items() for name in names if name in BUILTIN_METHODS}
    assert clashes == {('shared.assist_jobs', 'get')} == BY_NAME_EXCLUDED
    assert not by_name_names(table) & BUILTIN_METHODS


def test_a_default_or_a_positional_workspace_is_named():
    tree = ast.parse('def a(*, workspace=None): ...\ndef _b(t, workspace, k=1): ...\ndef c(*, workspace): ...\n'
                     'def d(x): ...\ndef e(t, workspace=None): ...\ndef f(t, workspace): ...\n'
                     'def require_deployment(workspace, store): ...\n')
    states = [_workspace_parameter(node) for node in tree.body if isinstance(node, ast.FunctionDef)]
    assert states == ['a default (None)', POSITIONAL, KEYWORD, None, 'a default (None)', PUBLIC_POSITIONAL,
                      POSITIONAL]


@pytest.mark.parametrize(('source', 'expected'), [
    ('from shared.project_keys import project_pk\ndef f(workspace):\n    return project_pk("p", workspace=None)\n',
     [f'3: shared.project_keys.project_pk {LITERAL_NONE_HELD}']),
    ('from shared.project_keys import project_pk\ndef f(x):\n    scope = x\n    return project_pk("p", workspace=None)\n',
     [f'4: shared.project_keys.project_pk {LITERAL_NONE_HELD}']),
    ('from shared.project_keys import project_pk\ndef f(ws):\n    return lambda: project_pk("p", workspace=None)\n',
     [f'3: shared.project_keys.project_pk {LITERAL_NONE_HELD}']),
    (('from shared.project_keys import project_pk\ndef f(workspace):\n'
      '    return project_pk("p", workspace=None)  # deployment: the claim row is deployment-wide\n'), []),
    ('from shared.project_keys import project_pk\ndef f(workspace):\n    return project_pk("p", workspace=workspace)\n',
     []),
    ('from shared.project_keys import project_pk\ndef f(x):\n    return project_pk("p", workspace=None)\n', []),
])
def test_a_literal_none_where_a_scope_is_held_needs_a_reason(source, expected):
    assert _probe(source) == expected


@pytest.mark.parametrize('source', [
    'from .project_keys import project_pk\n',
    'from . import project_keys\n',
    'from shared.project_keys import *\n',
])
def test_a_relative_or_star_import_of_a_guarded_module_fails(source):
    assert _probe(source) == ['1: shared.project_keys is imported relatively or with *: import it by name']


def test_the_ratchet_counts_aliases_and_every_literal_none():
    source = ('from shared.avatar import generate_persona_avatar as _gen\nfrom shared import project_keys\n'
              '_gen({}, "b", "p", workspace=None)\nproject_keys.project_pk("p", workspace=None)\n'
              'project_keys.project_pk("p", workspace=held)\n')
    found = scan(PROBE, _guarded_table(), source)
    assert (found.calls, found.literal_none, found.findings) == (3, 2, [])


@pytest.mark.parametrize(('source', 'expected'), [
    ('from shared.project_access import resolve_access\nresolve_access(m, c, workspace=None)\n',
     [f'2: shared.project_access.resolve_access {MEMBERSHIP_MISSING}']),
    ('from shared import project_gate\nproject_gate.require_project_level(r, c, "view", workspace=s)\n',
     [f'2: shared.project_gate.require_project_level {MEMBERSHIP_MISSING}']),
    ('from shared.project_gate import require_viewable_pin\nrequire_viewable_pin(t, p, c)\n',
     [f'2: shared.project_gate.require_viewable_pin {MISSING}',
      f'2: shared.project_gate.require_viewable_pin {MEMBERSHIP_MISSING}']),
    ('from shared import project_access\nproject_access.sharing_summary(m, c, workspace=None, membership=None)\n', []),
    ('from shared.project_gate import read_gate_meta\nread_gate_meta(t, p, workspace=None)\n', []),
])
def test_the_policys_calls_spell_their_membership(source, expected):
    assert _probe(source) == expected


def test_a_membership_none_is_not_counted_by_the_ratchet():
    source = 'from shared import project_access\nproject_access.resolve_access(m, c, workspace=None, membership=None)\n'
    found = scan(PROBE, _guarded_table(), source)
    assert (found.calls, found.literal_none, found.findings) == (1, 1, [])


# ── The one builder of a route's membership ─────────────────────────────────

#: Where a ``WorkspaceMembership`` may be built: the policy's own module and shared/workspace.py ``membership_of``,
#: the one builder a route uses (from the membership it resolved), so no route hands the gate a role it made up.
MEMBERSHIP_BUILDERS: Final = frozenset({'lambda/shared/project_access.py', 'lambda/shared/workspace.py'})
MEMBERSHIP_CLASS: Final = 'WorkspaceMembership'


def membership_builds(source: str) -> list[int]:
    """The lines of ``source`` that build a ``WorkspaceMembership`` (by its name or an attribute of that name), or
    import it under another name (which the first rule could not see). Not seen: ``dataclasses.replace`` of one,
    ``getattr``, a name rebound by assignment."""
    lines = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            func = node.func
            if (isinstance(func, ast.Name) and func.id == MEMBERSHIP_CLASS) or (
                    isinstance(func, ast.Attribute) and func.attr == MEMBERSHIP_CLASS):
                lines.append(node.lineno)
        elif isinstance(node, ast.ImportFrom) and any(
                alias.name == MEMBERSHIP_CLASS and alias.asname not in (None, MEMBERSHIP_CLASS) for alias in node.names):
            lines.append(node.lineno)
    return sorted(lines)


def test_only_membership_of_builds_a_routes_membership():
    found = [f'{rel}:{line}' for path in production_files()
             if (rel := path.relative_to(REPO).as_posix()) not in MEMBERSHIP_BUILDERS
             for line in membership_builds(path.read_text(encoding='utf-8'))]
    assert not found, ('a WorkspaceMembership is built outside shared/workspace.py membership_of: build it from the '
                       f'resolved context with membership_of(context): {found}')


def test_the_builders_exist_and_build_one():
    assert all((REPO / rel).is_file() for rel in MEMBERSHIP_BUILDERS)
    assert membership_builds((REPO / 'lambda/shared/workspace.py').read_text(encoding='utf-8'))


@pytest.mark.parametrize(('source', 'expected'), [
    ('from shared.project_access import WorkspaceMembership\nWorkspaceMembership(scope=s, subject="x", role="admin")\n',
     [2]),
    ('from shared import project_access\nproject_access.WorkspaceMembership(s, "x", "admin")\n', [2]),
    ('from shared.project_access import WorkspaceMembership as M\nM(s, "x", "admin")\n', [1]),
    ('from shared.project_access import WorkspaceMembership\ndef f(m: WorkspaceMembership) -> None: ...\n', []),
    ('from shared.workspace import membership_of\nmembership_of(context)\n', []),
])
def test_a_membership_built_by_hand_is_seen(source, expected):
    assert membership_builds(source) == expected

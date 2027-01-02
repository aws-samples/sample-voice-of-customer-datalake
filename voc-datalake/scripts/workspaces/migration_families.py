"""The deployment's row families, by key (3h-M1b, docs/multi-workspace.md "What moves: the row families"): every
DynamoDB row of the deployment's scope sorted into the family the migration into ``default`` treats it as, so the dry
run can count each family, its rows that may hold a person's data (addition 1), and refuse on what it cannot place.
A report names an unplaced form by its head only when that head is a form's name (``FORM_NAME``), never a key.

A form is a key form of one table, matched against the row's partition key (``pk``; ``source`` in voc-watermarks,
``id`` in voc-idempotency) and, where the design splits a partition (an agent's runs in its partition, Radar's
settings, a form's sessions and drafts), its sort key. A form ending in ``#`` matches as a prefix, any other only
exactly; the longest partition form wins, then one naming its sort key. A row whose partition key is a well-formed
workspace id's (``WS#ws_`` and 26 characters) is a workspace's, never the deployment's, and is not counted; so is a
row whose form names an owner attribute (``Form.owner``: a review link's routing row, a workspace's MCP token, a
workspace's manual import) holding a workspace id. A row no form claims is unplaced: the design refuses it, so the dry
run names its form (``shown_form``) and refuses.

What each kind means for M2 (the design's words):

- ``moves``: copied into default;
- ``rebuilt``: not copied: built again in default from default's own rows (the counters, by
  scripts/retention/rebuild_aggregates.py during the hold; the adoption roll-up, by its job);
- ``ttl``: not copied, counted: it expires where it is;
- ``kept``: never moved and never cleaned up (the audit trails, the jobs' records, the platform's rows, the control
  rows);
- ``blocker``: no workspace form yet, or no M2 step for it (the design system's objects): M2 refuses while the
  deployment holds a row of it.

The forms come from the code's deployment-scope writes (table keys only: an index's partition value, which a Scan of
the table never meets, is not a form). A row is a workspace's, and not counted, by its partition key (``WS#{ws}``)
or its form's owner attribute only: a workspace's row stored under a deployment-looking key with the workspace in its
sort key (voc-workspaces' memberships and routes, ``AUDIT#WS#{ws}``, a tombstone ``{ws}#…``) counts with the kept
family it sits in (a known gap: kept, never moved, so no refusal changes). ``personal`` marks a form whose rows may
hold a person's data (a review's author, an address, a conversation, a personal memory, a member, a comment, a pin's
reply, a form response, a token's owner, an audit row's actor). A test holds the families to the workspace delete's
(jobs/workspace_delete/test/families.py) both ways.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Final

from shared.workspace_ids import WORKSPACE_ID_TEXT, is_workspace_id

MOVES: Final = 'moves'
REBUILT: Final = 'rebuilt'
TTL: Final = 'ttl'
KEPT: Final = 'kept'
BLOCKER: Final = 'blocker'
UNPLACED: Final = 'unplaced'

#: A workspace's row: never the deployment's (the engineering agents' literal ``WS#default#`` is not one).
WORKSPACE_KEY: Final = re.compile(rf'^WS#{WORKSPACE_ID_TEXT}(#|$)')
#: The engineering agents' rows in voc-agents name their scope after their own head, not as ``WS#``
#: (``CONNECTIONS#{ws}``, ``ISSUE_RUN#{ws}``, ``ISSUE_TRIAGE#{ws}``, built from engineering/connectors/identity.py
#: ``WORKSPACE``): a workspace's when that scope is a workspace id, as M2's ``engineering-agents`` copies are.
ENGINEERING_WORKSPACE_KEY: Final = re.compile(rf'^(CONNECTIONS|ISSUE_RUN|ISSUE_TRIAGE)#{WORKSPACE_ID_TEXT}(#|$)')

#: Each table's key attributes, partition then sort (``pk``, ``sk`` when not named; the CDK's, core-stack.ts).
KEY_ATTRIBUTES: Final[Mapping[str, tuple[str, ...]]] = {'voc-watermarks': ('source',), 'voc-idempotency': ('id',)}
DEFAULT_KEYS: Final = ('pk', 'sk')


def _matches(form: str, value: str) -> bool:
    """A form ending in ``#`` matches as a prefix, any other only exactly."""
    return value.startswith(form) if form.endswith('#') else value == form


@dataclass(frozen=True)
class Form:
    """One key form: its partition key's (``key``) and, where the design splits a partition, its sort key's (``sk``).
    ``owner`` names the attribute by which a row of this form in the deployment's partition belongs to a workspace
    instead (a review link's routing row, a workspace's MCP token, a workspace's manual import). ``names_sort_key``:
    M1's refusal names each row's sort key when it is a plain setting name (``PLAIN_SORT_KEY``), and counts any other:
    for a blocker whose rows no code writes, so an operator can find them (Radar's settings other than its own)."""

    table: str
    key: str
    family: str
    kind: str
    personal: bool = False
    sk: str | None = None
    owner: str | None = None
    names_sort_key: bool = False

    def matches(self, pk: str, sk: str = '') -> bool:
        return _matches(self.key, pk) and (self.sk is None or _matches(self.sk, sk))

    def specificity(self) -> tuple[int, bool]:
        """The longest partition form first, then one that names its sort key (two sort key forms of one partition
        form never overlap: a test holds every form's ``(table, key, sk)`` unique and no sort key a prefix of
        another's)."""
        return len(self.key), self.sk is not None


def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
           owner: str | None = None, names_sort_key: bool = False) -> tuple[Form, ...]:
    return tuple(Form(table, key, family, kind, personal, sk, owner, names_sort_key) for key in keys)


#: A sort key a report may show (``Form.names_sort_key``): shaped like a setting's name as the code writes one, lower
#: case, digits and ``_``, at most 32 characters. Any other shape may be content (an address, a name), so it is only
#: counted (a lower-case name could still pass: the shape is the line, for rows no code writes).
PLAIN_SORT_KEY: Final = re.compile(r'[a-z][a-z0-9_]{0,31}')
#: Where a sort key that is not plain is counted (``FamilyCount.sort_keys``).
NOT_PLAIN: Final = ''


_AGG, _PRJ = 'voc-aggregates', 'voc-projects'
_WORKSPACE_SETTINGS: Final = ('brand', 'categories', 'dimensions', 'sources', 'resolved_problems', 'company_context',
                              'app_feedback', 'adoption')
_DEPLOYMENT_SETTINGS: Final = ('model_default', 'model_quotas', 'image_model_quota', 'model_check', 'alerts',
                                'appearance')
#: (8.00.00) The engineering settings rows a workspace has of its own (engineering/settings.py ``SETTINGS_KEY``,
#: ``ROLE_MODELS_KEY``; engineering/judgement_fable.py ``SETTING_SK``): their sort keys in ``SETTINGS#engineering``.
ENGINEERING_SETTINGS_ROWS: Final = ('HARD_CAP', 'JUDGEMENT_FABLE', 'ROLE_MODELS')
#: (Stream A4) The setup guide's one row (shared/agents_engineering_setup_routes.py ``SETUP_KEY``): its sort key in
#: ``SETTINGS#engineering_setup``.
ENGINEERING_SETUP_ROW: Final = 'config'

#: The deployment-scope key forms the design places, per table (the code's writes, 7.286.00). A form the code writes
#: that the design does not place yet (the CHANGELOG's "Found" list; since stream A4 it names no form) is left out on
#: purpose: a deployment holding one refuses, named, until it is placed.
FORMS: Final[tuple[Form, ...]] = (
    *_forms('voc-feedback', MOVES, 'feedback', 'SOURCE#', personal=True),
    *_forms('voc-feedback', KEPT, 'audit', 'AUDIT#', personal=True),  # an audit row names its actor
    # voc-aggregates
    # the counters, rebuilt; their index partitions, the deployment's ``COUNTERS`` and a workspace's ``WS#{ws}#COUNTERS``
    # (gsi2-by-workspace-counter, shared/metric_keys.py, 8.00.00), are each row's ``ws_counter`` value, no row keyed so
    # (test_migration_families_sweep.py's INDEX_ONLY)
    *_forms(_AGG, REBUILT, 'counters', 'METRIC#'),
    *_forms(_AGG, MOVES, 'settings', *(f'SETTINGS#{kind}' for kind in _WORKSPACE_SETTINGS)),
    *_forms(_AGG, KEPT, 'deployment_settings', *(f'SETTINGS#{kind}' for kind in _DEPLOYMENT_SETTINGS)),
    *_forms(_AGG, KEPT, 'deployment_settings', 'SETTINGS#fallback_owner', personal=True),
    # the AI-model picks (8.00.00): a workspace reads its own ``WS#{ws}#SETTINGS#model`` (shared/model_config.py
    # ``picks_key``), never the deployment's per-surface picks, so M2's ``model-picks`` step copies the deployment's
    # row into default's; the deployment's row stays where it is as every workspace's floor, which the cleanup neither verifies nor deletes
    *_forms(_AGG, MOVES, 'model_picks', 'SETTINGS#model'),
    # the email inbox's caps and its daily counters: their workspace forms exist since E1 (7.319.00:
    # ``WS#{ws}#SETTINGS#email_intake``, ``WS#{ws}#EMAIL_INTAKE#stats``); M2's ``email-intake`` step copies them
    *_forms(_AGG, MOVES, 'email_intake', 'SETTINGS#email_intake', 'EMAIL_INTAKE#stats'),
    *_forms(_AGG, MOVES, 'source_runs', 'SOURCE_RUN#'),
    *_forms(_AGG, MOVES, 'scraper_runs', 'SCRAPER_RUN#'),
    *_forms(_AGG, MOVES, 'import_runs', 'IMPORT_RUN', 'IMPORT_RUN#'),
    *_forms(_AGG, MOVES, 'circuits', 'CIRCUIT#'),
    *_forms(_AGG, MOVES, 'web_review_methods', 'WEB_REVIEWS#METHODS'),
    *_forms(_AGG, TTL, 'failures', 'FAILURES#'),
    # A deployment-wide scheduled ingestor run's own row (plugins/_shared/base_ingestor.py, a day's ``ttl``): M1
    # reads it, the copy leaves it.
    *_forms(_AGG, TTL, 'scheduled_runs', 'SCHEDULED_RUN#'),
    *_forms(_AGG, TTL, 'logs', 'LOGS#'),
    *_forms(_AGG, TTL, 'product_counters', 'PRODUCTURL#', 'PRODUCTFILE#', 'PRODUCTX#'),
    *_forms(_AGG, TTL, 'voice_usage', 'VOICEUSE#', 'VOICERATE#', 'VOICEDAY#'),
    *_forms(_AGG, MOVES, 'feedback_forms', 'FEEDBACK_FORM', 'FEEDBACK_FORM_TEST', personal=True),
    # a visit's dedupe and a person's hourly counters (AI drafts, AI report summaries: shared/forms_v2_draft_routes.py,
    # shared/forms_report_routes.py, keyed by the person's sub): short-lived, left to their ttl (the design's "not
    # copied"; the forms copy, M2f, leaves them where they are)
    *_forms(_AGG, TTL, 'form_sessions', 'FEEDBACK_FORM', 'FEEDBACK_FORM_TEST', sk='FORMSESSION#'),
    *_forms(_AGG, TTL, 'form_sessions', 'FEEDBACK_FORM', 'FEEDBACK_FORM_TEST', sk='FORMDRAFT#', personal=True),
    *_forms(_AGG, TTL, 'form_sessions', 'FEEDBACK_FORM', 'FEEDBACK_FORM_TEST', sk='FORMREPORTRATE#', personal=True),
    *_forms(_AGG, MOVES, 'prototype_pins', 'PINS#', personal=True),
    # (8.00.00, G77) the deployment's pin form registry (shared/prototype_pins.py ``list_pin_form``): form ids alone,
    # moved with the pins as default's ``WS#{d}#PIN_FORM_IDS``.
    *_forms(_AGG, MOVES, 'prototype_pins', 'PIN_FORM_IDS'),
    # A person's own objectives move (``config``); the rest of their ``USERCTX#{sub}`` (the onboarding checklist, the
    # briefing preferences) stays theirs, deployment-wide (shared/company_context.py ``my_context_key``).
    *_forms(_AGG, MOVES, 'user_contexts', 'USERCTX#', personal=True, sk='config'),
    # (8.00.00) a person's brief preferences move with the brief (``USERCTX#{sub}`` / ``briefing`` to default's
    # ``WS#{d}#BRIEF`` / ``PREF#{sub}``, migration_briefs.py), the brief being per workspace since 3h-S10
    *_forms(_AGG, MOVES, 'brief_preferences', 'USERCTX#', personal=True, sk='briefing'),
    *_forms(_AGG, KEPT, 'person_preferences', 'USERCTX#', personal=True),
    # (8.00.00) the morning brief, per workspace since 3h-S10 (shared/briefing_store.py): a person's briefs and the
    # subscriber index move into default's one ``WS#{d}#BRIEF`` partition (M2's ``briefs`` step,
    # migration_briefs.py); a scope group's org layer is built again from default's own feedback the next day
    *_forms(_AGG, MOVES, 'briefs', 'BRIEF#', personal=True),
    *_forms(_AGG, MOVES, 'brief_subscribers', 'BRIEFSUB', personal=True),
    *_forms(_AGG, REBUILT, 'brief_org_layers', 'BRIEFORG#'),
    # (8.00.00) voc-retention's backfill row of the citation index (shared/briefing_store.py ``INDEX_PK`` /
    # ``CITATIONS``, jobs/retention/brief_backfill.py), and the registry rows a build before W7b wrote there: the
    # deployment's control rows, kept
    *_forms(_AGG, KEPT, 'brief_index', 'BRIEFINDEX', personal=True),
    # (8.00.00, W7b) the briefs' citation index (shared/briefing_citations.py, one ``BRIEFCITE`` partition): moved
    # with the briefs into default's ``WS#{d}#BRIEFCITE`` (M2's ``briefs`` step, migration_briefs.py)
    *_forms(_AGG, MOVES, 'brief_citations', 'BRIEFCITE', personal=True),
    # (8.00.00, W7b item 6) the conversations' and memories' citation index (shared/review_citations.py, one
    # ``CONVCITE`` / ``MEMCITE`` partition): not copied, built again in default by voc-retention's walk, which M2's
    # ``conversations`` and ``memory`` steps restart (scripts/workspaces/migrate_copy.py ``restart_review_walk``); its state row the
    # deployment's control row, kept
    *_forms(_AGG, REBUILT, 'review_citations', 'CONVCITE', 'MEMCITE', personal=True),
    *_forms(_AGG, KEPT, 'review_citations_state', 'CITEINDEX'),
    # (8.00.00, G258) a person's agent decision email opt-in (shared/agent_decision_mail.py ``AGENTMAIL`` /
    # ``USER#{sub}``): kept where it is, never copied: the deployment's agents move into default, where each person
    # opts in again (default's own ``WS#{d}#AGENTMAIL``); the send guards (``SENT#``, ``DAY#``) expire by their ttl
    *_forms(_AGG, KEPT, 'agent_decision_mail', 'AGENTMAIL', personal=True),
    *_forms(_AGG, TTL, 'agent_decision_mail_guards', 'AGENTMAIL', sk='SENT#'),
    *_forms(_AGG, TTL, 'agent_decision_mail_guards', 'AGENTMAIL', sk='DAY#'),
    # a person's flags (shared/user_flags.py, shared/ai_mode.py), keyed alike in every scope: the way of working is
    # read the same in a workspace, the fallback owner's truth is its pointer row (``deployment_settings``), and
    # ``memory_reviewer`` counts only outside any workspace (a workspace's curators are its admins): kept, theirs
    *_forms(_AGG, KEPT, 'person_flags', 'USERFLAGS#', personal=True),
    # (8.00.00, G164) and its ballots' own partition (shared/prioritization_ballots.py), moved as the board's is
    *_forms(_AGG, MOVES, 'board', 'PRIORITIZATION', 'PRIORITIZATION_BALLOTS', personal=True),
    # a room vote lives at most a day: every session and its row's pointer carries the session's ttl (V1, 7.301.00)
    *_forms(_AGG, TTL, 'voting_sessions', 'VOTING_SESSION', 'VOTING_SESSION_ROW', personal=True),
    # a workspace room vote's routing row (shared/workspace_routing.py claim_vote_route): only a workspace writes one,
    # naming itself, expiring with its session
    *_forms(_AGG, TTL, 'voting_sessions', 'VOTE#', owner='workspace_id'),
    # a workspace inbox's claim of its address (shared/workspace_routing.py claim_inbox, 7.319.00): only a workspace
    # writes one, naming itself; it stays as its slug guard does
    *_forms(_AGG, KEPT, 'email_inbox_claims', 'EMAIL_INBOX#', owner='workspace_id'),
    # the design system's config and REF# references hold object keys under company-context/design/ that M2 must
    # copy and rewrite (7.300.00, and company context's part 2a, the workspace's design objects): no step does yet
    *_forms(_AGG, BLOCKER, 'design_system', 'SETTINGS#design_system', personal=True),  # its editor's username
    # each person's category access: its workspace form since 7.456.00 (WS#{ws}#CATEGORY_ACCESS, set by the
    # workspace's admins, never read from the deployment's); M2's ``category-access`` step copies it into default
    # (7.457.00), which default's hard delete sweeps
    *_forms(_AGG, MOVES, 'category_access', 'CATEGORY_ACCESS', personal=True),
    # a manual import's job: short-lived (its ttl); a workspace's is in its own WS#{ws}#MANUAL_IMPORT since 8.00.00
    # (shared/manual_import_jobs.py), and one written before the upgrade names itself and expires within its hour
    *_forms(_AGG, TTL, 'manual_imports', 'MANUAL_IMPORT#', personal=True, owner='workspace_id'),
    # (8.00.00) a form's responses of a UTC day against its daily cap (shared/form_submission_cap.py): a count, kept
    # two days (ttl); a form's id is the deployment's, whichever workspace holds the form, so the row stays as it is
    *_forms(_AGG, TTL, 'form_submission_counts', 'FORMSUBMITS#'),
    *_forms(_AGG, REBUILT, 'adoption_rollup', 'ADOPTION#ROLLUP'),  # gold: its job rebuilds it (adoption.py)
    # (8.00.00, G134) the daily aggregates reconciliation's result rows (shared/aggregates_check.py): counts only, each
    # kept 90 days (ttl); default's own check writes its own after the move
    *_forms(_AGG, TTL, 'aggregates_check', 'AGGREGATES_CHECK'),
    # (8.00.00, G177) the registry of the deployment's reviews stored pending on a Bedrock outage, and the re-enrich
    # pass's lease (shared/enrichment_pending.py): no M2 step re-keys a row's item key into default, so M2 refuses
    # while a row is left; the hourly pass empties it once Bedrock answers (docs/processing-pipeline.md)
    *_forms(_AGG, BLOCKER, 'enrichment_pending', 'ENRICH_PENDING'),
    *_forms(_AGG, KEPT, 'jobs_records', 'JOB#'),
    *_forms(_AGG, KEPT, 'jobs_records', 'JOB#erasure', personal=True),
    *_forms(_AGG, KEPT, 'platform', 'PLATFORM#retention', 'DEPLOYMENT#COST', 'UNATTRIBUTED#COST'),
    # the review-date backfill's mark (shared/review_date_index.py, 8.00.00): the deployment's own, kept; default's
    # copies are keyed by M2 (migrate_copy.py ``_filled_indexes``) and default gets its own mark from the backfill
    *_forms(_AGG, KEPT, 'platform', 'REVIEW_INDEX'),
    # the feedback re-key's mark (shared/feedback_rekey.py, 8.00.00, G22/G23): the deployment's own, kept, like the
    # review-date mark; with ``all_scopes`` it holds for default too, else default is re-keyed and marked by its own run
    *_forms(_AGG, KEPT, 'platform', 'FEEDBACK_REKEY'),
    # (8.00.00, G92) the operator's one-off record of the source of each JSON upload of before 8.00.00
    # (scripts/retention/attribute_json_uploads.py, jobs/retention/orphan_uploads.py ``ledger_row``): the deployment's
    # own partition, keyed by a file's whole key (a workspace's under ``ws/{ws}/``) and holding a source id, no row's
    # content; kept, never moved: a record names one file, so it never stands for default's copy of it
    *_forms(_AGG, KEPT, 'json_upload_sources', 'UPLOAD_SOURCE'),
    # (8.00.00, G113) the layout backfills' progress, one row per step (jobs/retention/layout_backfills.py): the
    # deployment's own control rows (keys, times and counts, no person's data), never moved; the marks they lead to
    # are voc-agents' (shared/plans_store.py)
    *_forms(_AGG, KEPT, 'layout_backfills', 'LAYOUTBACKFILL'),
    # the migration lock (shared/migration_lock.py, 7.316.00): the migration's own control row, never moved
    *_forms(_AGG, KEPT, 'migration_lock', 'MIGRATION#lock'),
    # the leases around a check and its write (shared/leases.py, 8.00.00): the administrators' changes, the shared
    # secret's saves; control rows of the deployment (a random holder token and times, no person's data), never moved
    *_forms(_AGG, KEPT, 'leases', 'LEASE#'),
    # each applied M2 step's record (scripts/workspaces/migrate_copy.py ``record_run``, 7.334.00): who ran it, with which
    # release, and what it did; the deployment's, kept, outside every workspace's export
    *_forms(_AGG, KEPT, 'migration_runs', 'MIGRATION#runs'),
    # the scheduled jobs' run rows (shared/scheduled_runs.py, 7.405.00): the migration's reading of the runs under
    # way, a job and its times, no person's data; they expire (ttl). One partition per job since 8.00.00
    # (``MIGRATION#job_runs#<job>``), the shared one of before still read until its rows expire
    *_forms(_AGG, KEPT, 'migration_job_runs', 'MIGRATION#job_runs', 'MIGRATION#job_runs#'),
    *_forms(_AGG, KEPT, 'audit', 'AUDIT#', personal=True),
    # voc-projects
    *_forms(_PRJ, MOVES, 'projects', 'PROJECT#', 'DOCUMENT_VERSIONS#PROJECT#', 'DCOMMENTS#', personal=True),
    *_forms(_PRJ, MOVES, 'projects', 'PROJECT_IDS', 'COMMENT_SERIES_IDS'),
    # the company persona library (shared/company_personas.py): its META and its personas, copied with each avatar by
    # M2's ``company-personas`` step; personal: a copied persona's ``copied_from`` names who copied it (``copied_by``)
    *_forms(_PRJ, MOVES, 'company_personas', 'PROJECT#company_personas', personal=True),
    *_forms(_PRJ, MOVES, 'docshares', 'DOCSHARE#', personal=True, owner='workspace_id'),
    *_forms(_PRJ, MOVES, 'docshares', 'DOCSHARE_IDS'),
    # the review registries' backfill marker (scripts/projects/backfill_review_registries.py, in the link registry's
    # partition): the deployment's own record that its registries are complete, M1's S0 check reads it; never a link
    *_forms(_PRJ, KEPT, 'review_registries_marker', 'DOCSHARE_IDS', sk='MIGRATION#'),
    *_forms(_PRJ, TTL, 'reviewer_rates', 'DCRATE#'),
    # personal: an item row names who added and changed it (``created_by``, ``updated_by``: a sub and a name)
    *_forms(_PRJ, MOVES, 'library', 'LIBRARY', 'LIBRARY_CHUNKS#', personal=True),
    *_forms(_PRJ, MOVES, 'mcp_tokens', 'MCPGTOKEN', personal=True, owner='workspace'),
    # a person's own index of the tokens they made, and its backfill's marker: no workspace attribute, so never a
    # workspace's either way; kept where they are, as the tokens keep their rows (mcp_global_tokens.py)
    *_forms(_PRJ, KEPT, 'mcp_token_index', 'MCPGTOKEN', sk='CREATOR#', personal=True),
    *_forms(_PRJ, KEPT, 'mcp_token_index', 'MCPGTOKEN', sk='MIGRATION#'),
    # the per-project tokens 3.00.00 retired: never read, left in place until scripts/mcp_tokens/delete_retired_tokens.py
    # deletes them (8.00.00)
    *_forms(_PRJ, KEPT, 'retired_mcp_tokens', 'MCPTOKEN', 'MCPTOKEN#', personal=True),
    # a voice session's row (shared/voice_sessions.py ``session_key``, the relay's partition by IAM): kept where it is.
    # A row naming no workspace is decided by its project's pointer (``session_row``, 7.295.00), which the projects'
    # copy moves; M3 stamps default's id on each such row after the mark, so default's hard delete reaches it
    # (its sweep releases only rows naming the workspace, 7.325.00). docs/multi-workspace.md, "The voice sessions"
    *_forms(_PRJ, KEPT, 'voice_sessions', 'VOICE#', personal=True),
    *_forms(_PRJ, KEPT, 'control', 'PROJECTS_SWITCH', 'PROJECT_ID#'),
    *_forms(_PRJ, KEPT, 'audit', 'AUDIT#', personal=True),
    # voc-jobs: not copied, counted (none runs: quiescence)
    *_forms('voc-jobs', TTL, 'jobs', 'PROJECT#', 'ASSIST#', 'MCPOAUTH#', personal=True),
    *_forms('voc-jobs', KEPT, 'audit', 'MCPAUDIT#', personal=True),
    # the rest
    *_forms('voc-memory', MOVES, 'memory', 'MEM#', 'MEMCURSOR', 'MEMIMPORT', 'MEMEVT#', personal=True),
    *_forms('voc-conversations', MOVES, 'conversations', 'USER#', personal=True),
    # A stopped run's marker (api/chat_handler.py ``CANCEL_SK_PREFIX``, a day's ``ttl``): short-lived, never copied.
    *_forms('voc-conversations', TTL, 'conversation_markers', 'USER#', sk='RUNCANCEL#', personal=True),
    *_forms('voc-conversations', KEPT, 'audit', 'AUDIT#', personal=True),
    # ``PEOPLE`` and ``LISTS`` are the listing index's partitions (``gsi1pk``), placed because the code writes them as
    # key forms (test_migration_families_sweep.py holds every one); no row is keyed so, and the copy refuses one
    # (migrate_copy.py ``participants_item``: ``unlisted_partition``).
    *_forms('voc-participants', MOVES, 'participants', 'PERSON#', 'EMAIL#', 'LIST#', 'PEOPLE', 'LISTS', personal=True),
    # A project's links to its lists and people (``PROJECT#{id}``, each naming who added it): default's hard delete
    # reaches them only through voc-projects' ``WS#{d}#PROJECT_IDS`` registry (jobs/workspace_delete/sweeps.py), so
    # they move with the projects (migrate_copy.py ``project_links``, each link's project registered in default first),
    # never with the participants'.
    *_forms('voc-participants', MOVES, 'projects', 'PROJECT#', personal=True),
    # The asks (shared/participants_asks.py; their workspace form since 7.454.00, working): an ask's partition
    # (``ASK#{id}``: ``META``, ``RCPT#{person}``) and its mirror in its person's partition (the ask's, not the
    # person's); the asks' listing ``ASKS`` is the index's partition only (a ``gsi1pk`` value, no row keyed so, as
    # test_migration_families_sweep.py's INDEX_ONLY holds). M2's ``participant-asks`` step copies them into default,
    # each partition listed in ``WS#{d}#PARTICIPANTS`` first; an ask's sender address there is reached by the erasure
    # by email (7.481.00).
    *_forms('voc-participants', MOVES, 'participant_asks', 'PERSON#', sk='ASK#', personal=True),
    *_forms('voc-participants', MOVES, 'participant_asks', 'ASK#', personal=True),
    # A token's rows (``TOKEN#{sha}`` / ``RESPONSE``, ``UNSUB``): deployment-wide by design (the emailed link carries the
    # token alone), so never copied: moved in place by M3, which stamps each one ``workspace_id`` = default and lists
    # it in ``WS#{d}#PARTICIPANTS`` / ``TOKEN#{sha}`` first (shared/participants_keys.py ``token_index_key``, 7.480.00),
    # as the MCP tokens are stamped (``MOVED_IN_PLACE``); personal: a row names its person. A workspace's own token
    # (7.480.00) names its workspace in ``workspace_id`` under the same key: that owner attribute makes it the
    # workspace's, never counted, copied or stamped as the deployment's (M3 stamps a row naming no workspace only).
    *_forms('voc-participants', MOVES, 'participant_tokens', 'TOKEN#', personal=True, owner='workspace_id'),
    # The daily send counts (``SENDCOUNT#{day}``: ``COUNT`` and ``SENDER#{sub}``, a three-day ttl): the deployment's
    # whatever the ask's scope (one sending account, one quota: 7.454.00), never copied, expiring where they are.
    *_forms('voc-participants', TTL, 'participant_send_counts', 'SENDCOUNT#', personal=True),
    *_forms('voc-participants', KEPT, 'audit', 'AUDIT#', personal=True),
    # the engagement settings (shared/participants_settings.py): their workspace form since 7.448.00 (working),
    # ``WS#{ws}#SETTINGS`` / ``engagement``, swept by default's delete; M2's ``participant-settings`` step copies them.
    # Named by their sort key, as Radar's settings are: any other row of the partition stays a blocker, refused by name
    # until it is placed, never copied silently
    *_forms('voc-participants', MOVES, 'participant_settings', 'SETTINGS', sk='engagement', personal=True),
    *_forms('voc-participants', BLOCKER, 'participant_settings_other', 'SETTINGS', personal=True),
    # the boards' audience (``SETTINGS`` / ``board_audience``; it may list addresses): a row derived from the boards
    # (shared/feature_boards_audience.py ``write_derived_row``), so never copied: M2's ``feature-boards`` step (B5)
    # writes default's (``WS#{d}#SETTINGS`` / ``board_audience``, ``board_audience_key``) after its walk, from the
    # copies in default of the deployment's listed boards, each read by key (strongly consistent); from then on
    # default's own board saves rewrite it (D2, B3)
    *_forms('voc-participants', REBUILT, 'board_audience', 'SETTINGS', sk='board_audience', personal=True),
    *_forms('voc-agents', MOVES, 'agents', 'AGENT#', 'WORKFLOW#', personal=True),
    # (8.00.00) the seed markers move with the agents (M2's ``agents`` step, migration_agents.py ``seed_item``): the
    # default agent's ``AGENTSEED`` as default's ``WS#{d}#AGENT_REGISTRY`` / ``SEED#autonomous-product``, and each
    # engineering agent's ``AGENTSEED#<slug>`` (shared/agent_seed.py ``ENGINEERING_SEEDS``) as ``SEED#<slug>``, since a
    # workspace seeds its own agents once each: default, which holds the seeded agents copied (an archived one too),
    # seeds none of them again. A claim that never settled keeps its claimer's sub: personal
    *_forms('voc-agents', MOVES, 'agent_seed', 'AGENTSEED', 'AGENTSEED#', personal=True),
    # the deployment's plans' rows and every approver's cap (shared/plans_store.py) are at PLAN# / PLANCAP#, outside
    # every workspace's keys (a workspace's plan names its workspace on its META only; since 8.00.00 one approved in a
    # workspace is keyed in its layer, WS#{ws}#PLAN#, which the deployment holds none of), so every plan row is counted
    # here, kept where it is: an approver's run records (a workspace's plans, listed in its registry at approval, are
    # in its export and leave with its hard delete since 8.00.00)
    *_forms('voc-agents', KEPT, 'plans', 'PLAN#', 'PLANCAP#', personal=True),
    # an agent's runs (3g3-r): each run's journal (agents_store.py ``RUN#{run}`` / ``EVT#…``) and its own row, in its
    # agent's partition (``run_key``: ``AGENT#{id}`` / ``RUN#{run}``). Their workspace forms exist (ws_repo.py
    # ``agent_run_pk``, ``agent_pk``, the active listing ``agents_index_pk``), so they move; refused until their M2
    # step copies them (``awaiting_step``), as every family that moves with no step yet is
    *_forms('voc-agents', MOVES, 'agent_runs', 'RUN#', personal=True),
    *_forms('voc-agents', MOVES, 'agent_runs', 'AGENT#', sk='RUN#', personal=True),
    # the engineering agents' issue run and triage claims under any scope but the two the module writes (``default``,
    # below; default's id, a workspace's row): none is ever written, so none is a general run's, nor the engineering
    # family's that moves (3g3-c Option A); a blocker of its own, by design
    *_forms('voc-agents', BLOCKER, 'engineering_other', 'ISSUE_RUN#', 'ISSUE_TRIAGE#', personal=True),
    # the engineering agents' rows in voc-agents under their literal scope (3g3-c Option A; engineering/connectors/,
    # shared/agents_store.py): the connections, the deployment's Apps, the issue switches and their audit rows
    # (``CONNECTIONS#default``), the CI attestations (``CONNECTIONS#default#CI#{connection}``), and the issue run and
    # triage claims (``ISSUE_RUN#default``, ``ISSUE_TRIAGE#default``: create-only and kept, or an issue would run
    # again). M2's ``engineering-agents`` step copies them into default's id; they move since default's delete sweeps
    # them and its SSM credentials and the erasure reaches the copies (3g3-c part 3, 7.424.00; part 4, 7.509.00)
    *_forms('voc-agents', MOVES, 'engineering', 'CONNECTIONS#default', 'CONNECTIONS#default#CI#',
            'ISSUE_RUN#default', 'ISSUE_TRIAGE#default', personal=True),
    # (8.00.00) the deployment's engineering audit (``AUDIT#engineering``, shared/engineering_settings_view.py) and, since
    # stream A2, its repository connections' audit (``AUDIT#engineering#connections``, engineering/connectors/
    # connections.py ``audit_partition``) and, since stream A3, its engineering settings' history
    # (``AUDIT#engineering#settings#<which>``, shared/engineering_settings_rows.py ``history_partition``): create-only;
    # M2's ``engineering-audit`` step copies them into default's ``WS#{d}#AUDIT#engineering…`` (create-only), where
    # default's export reads the connections' audit and the settings' history, as the connections' audit rows written
    # before it move with ``CONNECTIONS#default``, above, and the engineering writes of default's scope go there after
    # the move; the originals stay where they are for good, as every audit trail (the cleanup neither verifies nor
    # deletes them: an audit row is never removed, lib/utils/audit-row-guard.ts)
    *_forms('voc-agents', MOVES, 'engineering_audit', 'AUDIT#engineering', 'AUDIT#engineering#', personal=True),
    # (8.00.00, stream A4) and the engineering settings' history written before 8.00.00, in the setting's own
    # partition (``SETTINGS#engineering`` / ``LOG#…``): the same step copies each row into default's history
    # partition, ``WS#{d}#AUDIT#engineering#settings#engineering`` (migration_copy.py ``REKEYED``), where new history
    # goes and default's export reads it; the originals stay where they are for good
    *_forms('voc-agents', MOVES, 'engineering_audit', 'SETTINGS#engineering', personal=True, sk='LOG#'),
    # and the setup guide's (``SETTINGS#engineering_setup`` / ``LOG#…``, the same way, into
    # ``WS#{d}#AUDIT#engineering#settings#engineering_setup``)
    *_forms('voc-agents', MOVES, 'engineering_audit', 'SETTINGS#engineering_setup', personal=True, sk='LOG#'),
    # (8.00.00, stream A4) the deployment's agents' pause and resume history written since (``AUDIT#agent#<id>``,
    # shared/agents_store.py ``agent_history_partition``: create-only, the person by their sub alone): the agents move
    # into default (``agents``, above, with their history written before, ``AGENT#<id>`` / ``LOG#…``), so M2's
    # ``engineering-audit`` step copies these too, create-only, as they are under default's prefix
    # (``WS#{d}#AUDIT#agent#<id>``, where default's export reads them); the originals stay where they are for good
    *_forms('voc-agents', MOVES, 'agent_audit', 'AUDIT#agent#', personal=True),
    # every other audit row of voc-agents: kept where it is for good, as every other table's (an audit row names its
    # actor)
    *_forms('voc-agents', KEPT, 'audit', 'AUDIT#', personal=True),
    # the connect flow's single-use setup states: claimable 30 minutes, expired by their ttl a day after (github_apps.py
    # ``STATE_SECONDS``, ``STATE_TTL_SECONDS``); never copied
    *_forms('voc-agents', TTL, 'engineering_setup_states', 'CONNECTIONS#default#SETUP', personal=True),
    # the engineering agents' hard cap and role models (engineering/settings.py): the deployment's, scope-free
    *_forms('voc-agents', KEPT, 'deployment_settings', 'SETTINGS#engineering', personal=True),
    # (8.00.00) the engineering settings a workspace has of its own (``WS#{ws}#SETTINGS#engineering``, engineering/
    # settings.py ``scope_settings``: a run in default reads default's, never the deployment's): the hard cap, the roles'
    # models and the judgement seats' Fable switch, which M2's ``engineering-settings`` step copies into default's
    # partition (its registry row ``ENGINEERING#engineering`` listed first, which default's delete and export read);
    # their ``LOG#`` history is copied by ``engineering-audit`` (above, stream A4), and every other row of the
    # partition (the Kiro key's state) stays the deployment's, above
    *(form for sk in ENGINEERING_SETTINGS_ROWS
      for form in _forms('voc-agents', MOVES, 'engineering_settings', 'SETTINGS#engineering', personal=True, sk=sk)),
    # (stream A4) and the setup guide's progress (shared/agents_engineering_setup_routes.py: ``SETTINGS#engineering_setup``
    # / ``config``, which a workspace has of its own, ``WS#{ws}#SETTINGS#engineering_setup``): the same step copies it
    # into default's partition, its registry row ``ENGINEERING#engineering_setup`` listed first, so default's export and
    # delete read it and its history (above); any other sort key there is no row the code writes, and refuses
    *_forms('voc-agents', MOVES, 'engineering_settings', 'SETTINGS#engineering_setup', personal=True,
            sk=ENGINEERING_SETUP_ROW),
    # (7.615.00) the Kiro key's models listings (engineering_kiro_listing.py ``LISTING_PK``): the deployment's key's,
    # scope-free as the key is; each row the listed names and when, no person in it
    *_forms('voc-agents', KEPT, 'deployment_settings', 'KIRO_LISTING#engineering'),
    # (W1, 7.617.00) the heartbeat's registry of the workspaces with an agent on (shared/agents_on.py ``AGENTS_ON`` /
    # ``WS#{ws}``, and its walk's ``CURSOR``): one partition for every workspace by design, each row naming its
    # workspace in its sort key and put when one of its agents is turned on; kept, never copied (a workspace's own row
    # goes with its hard delete); no person in it
    *_forms('voc-agents', KEPT, 'agents_on', 'AGENTS_ON'),
    # (personal: a scan's ``LAST`` names who asked for it, ``requested_by``; the settings rows their ``updated_by``)
    *_forms('voc-radar', MOVES, 'radar', 'RADARSCAN', 'RADARSCAN#', 'RELEASE#', personal=True),
    # Radar's settings partition: its config, brands and version rows move; any other sort key is a blocker by
    # design, one a workspace refuses (radar_keys.py) and no code writes, so M1's refusal names its sort key
    *(form for sk in ('config', 'brands', 'version') for form in _forms('voc-radar', MOVES, 'radar', 'SETTINGS#radar',
                                                                        sk=sk, personal=True)),
    *_forms('voc-radar', BLOCKER, 'radar_settings_other', 'SETTINGS#radar', names_sort_key=True),
    # a brand's reviews, markers and counters: their workspace form exists since R1 (radar_store.py names each
    # partition in the workspace's owner list) and voc-retention reaches a workspace's since R2; M2's radar-reviews
    # step moves them, naming each copied partition in default's owner list as it goes (migration_radar_reviews.py)
    *_forms('voc-radar', MOVES, 'radar_reviews', 'RADAR#', 'RADARID#', personal=True),
    # the email intake's dedupe rows (threads, messages, forwards, senders; each with its ttl): their workspace form
    # exists since E2 (7.331.00: ``WS#{ws}#email_intake#…``, listed in ``WS#{ws}#WATERMARK_KEYS``); M2's
    # ``email-intake-dedupe`` step copies them, each listed in default's directory before it
    *_forms('voc-watermarks', MOVES, 'email_intake', 'email_intake#', personal=True),
    # the control rows, the migration's freeze row among them (shared/migration_freeze.py, 7.373.00, M3's own: M3
    # checks the preconditions again under it, so it is placed, never unplaced)
    *_forms('voc-workspaces', KEPT, 'control', 'WORKSPACES', 'SLUG#', 'FORM#', 'PLUGIN#', 'WSDELETE'),
    *_forms('voc-workspaces', KEPT, 'control', 'MIGRATION#freeze', sk='freeze'),
    # and M3's mark (shared/migration_mark.py, 7.460.00: where the deployment moved; M3's own, never copied)
    *_forms('voc-workspaces', KEPT, 'control', 'MIGRATION#mark'),
    *_forms('voc-workspaces', KEPT, 'audit', 'AUDIT#', personal=True),
    *_forms('voc-workspaces', KEPT, 'control', 'USER#', personal=True),
    # the feedback boards (shared/feature_boards_store.py, feature_requests_store.py): each board, its slug's guard,
    # the seed marker and each request's partition (META, +1s, kept enrichments). Their workspace form exists, default's
    # hard delete sweeps them and the erasure by email walks a workspace's requests' listing, so M2's
    # ``feature-boards`` step copies them (B5, migration_feature_boards.py)
    *_forms('voc-feature-requests', MOVES, 'feedback_boards', 'BOARD#', 'SLUG#', 'BOARDS#SEEDED', 'FR#',
            personal=True),
    # the anyone boards' daily rate counters (shared/feature_boards_limits.py ``rate_key``: a hash of a poster's
    # address and a count, two days' ttl): short-lived, never copied, left to expire, as the forms' sessions are
    *_forms('voc-feature-requests', TTL, 'feedback_board_rates', 'RATE#', personal=True),
    # the engineering agents' rows under their literal scope (3g3-c Option A): M2's ``engineering`` step copies them
    # into default's id (migrate_copy.py); they move since default's delete sweeps voc-engineering and an erasure by
    # email reaches the copies (the agents' memory erasure walks default's id too: 3g3-c part 3, 7.424.00, D5)
    *_forms('voc-engineering', MOVES, 'engineering', 'WS#default#', personal=True),
    # the agents' memory erasure's tombstones and its delete records (engineering/agent_memory/erasure.py): the
    # deployment's audit, kept, as every table's
    *_forms('voc-engineering', KEPT, 'audit', 'AUDIT#', personal=True),
    # (8.00.00) a workspace's run's routing rows (shared/engineering_run_scopes.py: ``RUN_SCOPE#<run>`` names its scope,
    # ``RUN_SCOPES`` lists the runs the supervisor watches): written only for a workspace's run, never the deployment's
    # own, so there is nothing of the deployment's to copy; kept, and a workspace's delete removes its own, as
    # jobs/workspace_delete/engineering_routing.py says
    *_forms('voc-engineering', KEPT, 'engineering_routing', 'RUN_SCOPE#', 'RUN_SCOPES'),
)
#: The families an M2 step copies, each with the table its step walks (scripts/workspaces/migrate_copy.py
#: ``COPY_STEPS``): by table, since a family may move in two (``projects``: voc-projects and voc-participants' links),
#: and a step walks one. M1 cannot read that table (migrate_copy.py imports migrate_default.py), so a test on M2's
#: side (test_migrate_copy_script.py) holds the two equal. A step's own commit adds its pair here.
_AGG_STEPPED: Final = ('source_runs', 'scraper_runs', 'import_runs', 'circuits', 'web_review_methods', 'settings',
                       'feedback_forms', 'prototype_pins', 'user_contexts', 'board', 'email_intake',
                       'category_access', 'briefs', 'brief_subscribers', 'brief_preferences', 'brief_citations',
                       'model_picks')
STEPPED: Final = frozenset({
    *(('voc-aggregates', family) for family in _AGG_STEPPED), ('voc-participants', 'participants'),
    ('voc-memory', 'memory'), ('voc-conversations', 'conversations'), ('voc-watermarks', 'watermarks'),
    # the email intake's dedupe rows: their own step, listed in default's watermark directory as the plugins' are
    ('voc-watermarks', 'email_intake'),
    # the engagement settings (the boards' audience beside them is rebuilt, never copied): one fixed partition
    # default's delete sweeps by its keys
    ('voc-participants', 'participant_settings'),
    # the asks (each ask's partition and each mirror's person partition listed in default's index first)
    ('voc-participants', 'participant_asks'),
    ('voc-feedback', 'feedback'),
    # 3g3-c E1's and E3's steps (the family moves since parts 3 and 4: default's delete and the erasure reach it)
    ('voc-engineering', 'engineering'), ('voc-agents', 'engineering'),
    # (8.00.00) the engineering settings a workspace has of its own (each copy's registry row put in default first)
    ('voc-agents', 'engineering_settings'),
    # (8.00.00, stream A3) the deployment's engineering audit trails, copied into default's and kept where they are
    ('voc-agents', 'engineering_audit'),
    # (stream A4) and the agents' pause and resume history since, the same way (the same step)
    ('voc-agents', 'agent_audit'),
    # the projects' wave, P1: a project's rows in voc-projects and its links in voc-participants (each registered in
    # default before its page, so default's hard delete reaches them)
    ('voc-projects', 'projects'), ('voc-participants', 'projects'),
    # P3: the review links (each one's registry row put in default before it)
    ('voc-projects', 'docshares'),
    # P4: the documents library (each passage's item row, and the item's files, put in default before it)
    ('voc-projects', 'library'),
    # the company persona library (its META, its personas and their avatars): a fixed container of every workspace's,
    # which default's delete, export and retention walk by its id, so no registry row and no claim is put for it
    ('voc-projects', 'company_personas'),
    # the Radar (its scan, each brand's state and releases, its settings; each brand's partitions listed in default's
    # owner list before its rows, so default's hard delete reaches them)
    ('voc-radar', 'radar'),
    # the Radar's reviews, their daily counters and dedupe markers (each partition listed the same way first)
    ('voc-radar', 'radar_reviews'),
    # the agents and workflows (each partition registered in default's AGENT_REGISTRY before its rows, so default's
    # hard delete and export reach them)
    ('voc-agents', 'agents'), ('voc-agents', 'agent_seed'),
    # the agents' runs (3g3-r1): each run's row and journal, each journal registered in default's AGENT_REGISTRY
    # before its rows, so default's hard delete reaches it
    ('voc-agents', 'agent_runs'),
    # B5: the feedback boards (each board and request in default's own listing, which default's hard delete and the
    # erasure by email read; default's board audience rebuilt after the walk from the copies, each read by key)
    ('voc-feature-requests', 'feedback_boards')})
#: A family the design moves without an M2 copy: the MCP tokens keep their rows, M3 setting their ``workspace`` to
#: default's id at the mark (docs/multi-workspace.md, "MCP tokens and grants"; M1 counts them, ``tokens_and_grants``);
#: and (7.482.00) the participants' tokens, which M3 stamps ``workspace_id`` = default, each listed in default's index
#: first (``participant_tokens``, above).
MOVED_IN_PLACE: Final = frozenset({'mcp_tokens', 'participant_tokens'})


def awaiting_step(family: str, kind: str, tables: Iterable[str]) -> bool:
    """Whether a family placed ``moves`` holds rows in a table no M2 step copies it from yet (``STEPPED``;
    ``MOVED_IN_PLACE`` apart): precondition 2 refuses them as it does a blocker's, since ``blocker`` means no workspace
    form yet or no M2 step for it, and a copy run now would leave them behind."""
    return kind == MOVES and family not in MOVED_IN_PLACE and any((table, family) not in STEPPED for table in tables)


#: A table whose every row not claimed above is this family (any key form).
FALLBACK: Final[Mapping[str, Form]] = {
    'voc-watermarks': Form('voc-watermarks', '', 'watermarks', MOVES),
    'voc-idempotency': Form('voc-idempotency', '', 'idempotency_claims', TTL),
}
TABLES: Final = (*dict.fromkeys(form.table for form in FORMS), 'voc-idempotency')


@dataclass(frozen=True)
class Row:
    """One row as the dry run reads it: its table, its keys and the owner attributes its table's forms name."""

    table: str
    pk: str
    sk: str = ''
    owners: Mapping[str, object] = field(default_factory=dict)


#: Each table's owner attributes (``Form.owner``), which the Scan projects beside the keys.
OWNER_ATTRIBUTES: Final[Mapping[str, tuple[str, ...]]] = {
    table: tuple(sorted({form.owner for form in FORMS if form.table == table and form.owner}))
    for table in dict.fromkeys(form.table for form in FORMS)}


def projected(table: str) -> tuple[str, ...]:
    """The attributes the Scan of ``table`` reads: its keys and its owner attributes, nothing else."""
    return (*KEY_ATTRIBUTES.get(table, DEFAULT_KEYS), *OWNER_ATTRIBUTES.get(table, ()))


def classify(table: str, pk: str, sk: str = '', owners: Mapping[str, object] | None = None) -> Form | None:
    """The form a row of ``table`` is, the most specific match; None for a workspace's row (its key, or the owner
    attribute its form names holding a workspace id); an unplaced Form else (an owner attribute holding anything but
    a workspace id too: a row its readers refuse, never the deployment's)."""
    if WORKSPACE_KEY.match(pk) or (table == 'voc-agents' and ENGINEERING_WORKSPACE_KEY.match(pk)):
        return None
    matches = [form for form in FORMS if form.table == table and form.matches(pk, sk)]
    if not matches:
        return FALLBACK.get(table) or Form(table, shown_form(pk), UNPLACED, UNPLACED)
    form = max(matches, key=Form.specificity)
    owner = (owners or {}).get(form.owner or '')
    if owner is not None:  # absent or NULL: the deployment's, as its readers read it (mcp_global_tokens.py)
        if is_workspace_id(owner):
            return None
        return Form(table, f'{shown_form(pk)} {form.owner}', UNPLACED, UNPLACED)
    return form


#: A key's head a report may show: a form's name (capitals, digits, ``_``), never an id, a sub or an address.
FORM_NAME: Final = re.compile(r'[A-Z][A-Z0-9_]{0,39}')
HIDDEN_FORM: Final = '<not a form name>'


def shown_form(pk: str) -> str:
    """A key's form as a report may name it: its head up to the first ``#`` when that is a form's name, else
    ``HIDDEN_FORM`` (never the key itself, nor a head that may be one: a bare sub, an id, an address). A limit: a
    pattern, not a list, so a head in capitals is shown as written; no writer keys a row by a person's words in
    capitals, and an unplaced form's name is what the operator needs to place it."""
    head, sep, _rest = pk.partition('#')
    if not FORM_NAME.fullmatch(head):
        return HIDDEN_FORM
    return f'{head}#…' if sep else head


@dataclass
class FamilyCount:
    """One family's counts: its rows and those that may hold a person's data, per table; for a form that names its
    sort keys (``Form.names_sort_key``), its rows by sort key, any that is not plain under ``NOT_PLAIN``."""

    kind: str
    rows: int = 0
    personal: int = 0
    tables: dict[str, int] = field(default_factory=dict)
    sort_keys: dict[str, int] = field(default_factory=dict)

    def add(self, form: Form, sk: str = '') -> None:
        self.rows += 1
        self.personal += 1 if form.personal else 0
        self.tables[form.table] = self.tables.get(form.table, 0) + 1
        if form.names_sort_key:
            shown = sk if PLAIN_SORT_KEY.fullmatch(sk) else NOT_PLAIN
            self.sort_keys[shown] = self.sort_keys.get(shown, 0) + 1


def count(rows: Iterable[Row]) -> dict[str, FamilyCount]:
    """Each family's counts over ``rows``; an unplaced form is its own entry, ``unplaced:<table>:<form>``."""
    counts: dict[str, FamilyCount] = {}
    for row in rows:
        table = row.table
        form = classify(table, row.pk, row.sk, row.owners)
        if form is None:
            continue
        name = f'{UNPLACED}:{table}:{form.key}' if form.kind == UNPLACED else form.family
        counts.setdefault(name, FamilyCount(form.kind)).add(form, row.sk)
    return counts

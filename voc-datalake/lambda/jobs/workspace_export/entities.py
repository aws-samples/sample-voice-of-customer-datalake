"""What a workspace's export holds, read one page at a time, and its manifest (docs/multi-workspace.md, "Export and
delete", step 2).

Every read is a Query (``dynamodb:LeadingKeys`` cannot limit a Scan) of the workspace's own partitions, through the
workspace layer (shared/ws_repo.py):

* ``feedback``: voc-feedback's ``gsi1-by-date`` (every attribute projected), one partition per day,
  ``WS#{ws}#DATE#{yyyy-mm-dd}``, from the workspace's earliest date (``WS#{ws}#METRIC#meta`` / ``earliest_date``) to
  the day after the export started;
* from voc-aggregates (``ws_table``): ``plugin_configs`` (``WS#{ws}#PLUGIN_CONFIG``), ``plugin_config_history``
  (``#PLUGIN_CONFIG#HISTORY``: every list a save replaced, who saved it and who replaced it), ``feedback_forms``
  (``#FEEDBACK_FORM``), ``feedback_form_tests`` (``#FEEDBACK_FORM_TEST``, the forms' tagged test responses, written
  last), ``import_runs`` (each run's detail row ``#IMPORT_RUN#{run}``, found from its summary in
  ``#IMPORT_RUN``; the summary itself when the detail is gone) and ``erasure_jobs`` (``#JOB#erasure``, ``er_…`` rows,
  without ``value_hash``);
* from voc-workspaces (``control_query``): ``workspace`` (``WS#{ws}`` / ``META``), ``members`` (its ``MEMBER#``
  rows) and ``audit`` (``AUDIT#WS#{ws}``);
* from voc-memory (slice 4c, jobs/workspace_export/memory.py): the company memory only, ``memory_company``,
  ``memory_imports`` and ``memory_events``; personal memories and the extraction cursors are their owners' and are
  only counted;
* from voc-projects, voc-jobs and voc-participants (7.39.00, projects 3g-a, jobs/workspace_export/projects.py): the
  workspace's projects, found through its registry (a deleted project skipped and counted), each project's rows,
  personas, document versions, comment threads, jobs and list links, and the workspace's review links, found through
  its link registry; each entity only the fields or row kinds it lists;
* from voc-projects (7.62.00, jobs/workspace_export/library.py): the Documents Library's items, ``library``;
* from voc-agents (7.80.00, jobs/workspace_export/agents.py): the workspace's agents, their pause history and its
  workflows with every saved revision, ``agents_workflows``, found through its registry, each row kind with only the
  fields it lists;
* from voc-aggregates (3h-S7): ``prototype_pins``, the testers' pins (replies included) on each of the workspace's
  prototype pin forms, ``WS#{ws}#PINS#{form}``, the forms found through their ``FORM#pf_…`` rows in its forms
  partition (which ``feedback_forms`` exports), then (VBF-4) through its live projects' prototype rows, for a form
  the forms page deleted; the pins of the deployment's prototypes are not the workspace's;
* from voc-aggregates (7.614.00): ``settings``, the workspace's own settings rows, each kind's partition
  ``WS#{ws}#SETTINGS#{kind}`` (shared/workspace_settings.py ``WORKSPACE_SETTINGS_KINDS``, the kinds its delete
  sweeps), every row of it (the design system's references too), each row's own attributes and nested maps after
  the projects' secret-name check (``row_scrubbed``); never a row the workspace reads through a fallback (the deployment's ``SETTINGS#{kind}``, default's);
* from voc-radar (7.614.00): ``radar``, the workspace's own Radar rows, the partitions its
  delete sweeps (jobs/workspace_delete/sweeps.py ``_radar_partitions``): its settings (``WS#{ws}#SETTINGS#radar``),
  its scan state (``WS#{ws}#RADARSCAN``, the running scan's lock left out) and each partition its owner list names
  (``WS#{ws}#RADAR_OWNED``), one outside the workspace skipped and counted; each row's own attributes and nested
  maps after the secret-name check;
* from voc-engineering and voc-eng-workspace (3g3-c part 3, jobs/workspace_export/engineering.py), for every
  workspace since 8.00.00: ``engineering`` (its rows, the one Scan of the export: the layer's filter and row check
  keep it to that workspace's rows) and ``engineering_objects`` (its objects, copied whole by the handler as the raw
  bucket's are, 3g3-c part 4);
* from voc-participants (8.00.00, jobs/workspace_export/participants.py): ``participants``, its engagement settings and
  boards' audience, then the people, lists and asks its index names, each row kind with only the fields it lists
  (never an address guard or a token's hash);
* from voc-aggregates (8.00.00, jobs/workspace_export/prioritization.py): ``prioritization``, its board
  (``WS#{ws}#PRIORITIZATION``: the scoring setup, rows and ballots, a signed-in reviewer's by member id, a room vote's
  as ``anon``; since 8.00.00 the ballots' own partition too, ``WS#{ws}#PRIORITIZATION_BALLOTS``, each ballot once).

The members' conversations in voc-conversations are their own: not included; only how many people have any is
counted (7.24.00, jobs/workspace_export/conversations.py).

Each page's rows come with the cursor that resumes right after them, so an invocation that runs out of time stops
after any row and the next one carries on from it.
"""
from __future__ import annotations

import base64
import json
from collections.abc import Mapping
from datetime import date, timedelta
from typing import Any, Final

from jobs.workspace_export.agents import ENTITIES as AGENT_ENTITIES
from jobs.workspace_export.agents import RUN_LEFT_OUT as AGENT_RUN_LEFT_OUT
from jobs.workspace_export.agents import SKIPPED as AGENT_REGISTRY_SKIPPED
from jobs.workspace_export.agents import AgentsSource
from jobs.workspace_export.engineering import ENTITIES as ENGINEERING_ENTITIES
from jobs.workspace_export.engineering import NOT_DEPLOYED as ENGINEERING_NOT_DEPLOYED
from jobs.workspace_export.engineering import OBJECTS_ENTITY as ENGINEERING_OBJECTS
from jobs.workspace_export.engineering import EngineeringSource
from jobs.workspace_export.library import ENTITIES as LIBRARY_ENTITIES
from jobs.workspace_export.library import LibrarySource
from jobs.workspace_export.memory import ENTITIES as MEMORY_ENTITIES
from jobs.workspace_export.memory import MemorySource
from jobs.workspace_export.pages import TABLE_KEY, Page, Row, items, key, last_key, sort_key, start, table_page
from jobs.workspace_export.participants import ENTITIES as PARTICIPANT_ENTITIES
from jobs.workspace_export.participants import NOT_LISTED as PARTICIPANTS_NOT_LISTED
from jobs.workspace_export.participants import SKIPPED as PARTICIPANTS_SKIPPED
from jobs.workspace_export.participants import ParticipantsSource
from jobs.workspace_export.plans import ENTITIES as PLAN_ENTITIES
from jobs.workspace_export.plans import LEFT_OUT as PLANS_LEFT_OUT
from jobs.workspace_export.plans import NOT_THIS_WORKSPACES as PLANS_NOT_THIS
from jobs.workspace_export.plans import PlansSource
from jobs.workspace_export.prioritization import ENTITIES as PRIORITIZATION_ENTITIES
from jobs.workspace_export.prioritization import SKIPPED as PRIORITIZATION_SKIPPED
from jobs.workspace_export.prioritization import PrioritizationSource
from jobs.workspace_export.project_fields import REFUSED, is_secret_name, nested_scrubbed
from jobs.workspace_export.projects import DELETED_DURING, UNCLASSIFIED, ProjectSource
from jobs.workspace_export.projects import ENTITIES as PROJECT_ENTITIES
from jobs.workspace_export.projects import check_cursor as check_project_walk
from jobs.workspace_export.refusals import ExportRefused
from shared.dynamo_values import as_count, plain
from shared.earliest_date import EARLIEST_DATE_ATTRIBUTE, earliest_date_key, parse_iso_date
from shared.form_test_responses import TEST_RESPONSES_PK
from shared.import_runs import DETAIL_SK, LIST_PK
from shared.indexes import FEEDBACK_BY_DATE_INDEX, FEEDBACK_BY_DATE_POSITION
from shared.metric_keys import APP_FEEDBACK_SENTINEL_FIELD, DAILY_TOTAL_PK, metric_partition
from shared.onboarding import FEEDBACK_FORM_PK
from shared.project_walk import checked_ids
from shared.prototype_pins import (
    AI_REPLY_FIELDS,
    PIN_FORM_SK_PREFIX,
    PIN_SK_PREFIX,
    is_pin_form_id,
    pin_form_ids_key,
    pin_form_ids_pk,
    pin_forms_pk,
    pins_pk,
)
from shared.prototype_validation import form_key
from shared.radar_keys import radar_owned_pk, radar_settings_key, scan_key
from shared.retention import ERASURE_JOB_PREFIX, REKEY_KEY_FIELD
from shared.workspace_settings import WORKSPACE_SETTINGS_KINDS, settings_key
from shared.ws_repo import (
    WorkspaceScope,
    WorkspaceTable,
    control_query,
    date_pk,
    erasure_job_pk,
    plugin_config_history_pk,
    plugin_config_pk,
)

__all__ = ['ENTITIES', 'FILE_CAP', 'ExportRefused', 'Source', 'encode_row', 'manifest']

#: The entities in the order the export writes them, the first phases of a run (handler.py ``PHASES``: then the
#: objects, the memory counts, the conversations' count and the completion). A checkpoint names its phase, so an entity added in any position
#: never shifts a running export onto another: one that was past it across a deploy finishes without it (its count
#: reads 0), one that was before it writes it. A checkpoint from before phases were named is read by the 4b order.
#: The project entities (7.39.00) come after the memory's; the agents' (7.80.00) after the library's; the
#: prototypes' pins (7.353.00, 3h-S7), then the engineering scope's (3g3-c part 3); the settings and the Radar
#: (7.614.00) last, so a run resumed at any entity from an earlier release's checkpoint still writes them (handler.py
#: ``settings_exported``).
ENTITIES: Final = ('feedback', 'plugin_configs', 'feedback_forms', 'import_runs', 'erasure_jobs', 'workspace',
                   'members', 'audit', 'plugin_config_history', *MEMORY_ENTITIES, *PROJECT_ENTITIES,
                   'feedback_form_tests', *LIBRARY_ENTITIES, *AGENT_ENTITIES, *PLAN_ENTITIES, 'prototype_pins',
                   *ENGINEERING_ENTITIES,
                   'settings', 'radar',
                   # (8.00.00) Appended after every earlier entity: a checkpoint of an earlier release at any entity
                   # reaches them; one past the entities does not (handler.py ``engagement_exported``).
                   *PARTICIPANT_ENTITIES, *PRIORITIZATION_ENTITIES)
#: The kinds of settings the export reads, each its own partition, in this order (7.614.00): the ones the workspace's
#: delete sweeps (shared/workspace_settings.py).
SETTINGS_KINDS: Final = WORKSPACE_SETTINGS_KINDS
#: The keys of the settings and Radar rows the secret-name check refused, at a row's top or nested (``row_scrubbed``).
SETTINGS_REFUSED: Final = 'settings_secret_named_fields_refused'
#: The Radar's fixed partitions, in order (its settings, its scan state), then the ones its owner list names.
RADAR_STAGES: Final = ('settings', 'scan', 'owned')
#: The scan partition's row the export leaves out: the running scan's claim (operational, as an erasure's lock is).
RADAR_LOCK_SK: Final = 'LOCK'
#: How many owner-list entries one Query reads (keys only); the page's names are carried in the cursor (``pending``).
RADAR_OWNED_PAGE: Final = 100
#: The owner-list entries naming a partition outside the workspace: skipped, never read, counted.
RADAR_OUTSIDE: Final = 'radar_partitions_outside_skipped'
#: The most one JSONL file holds (before compression): a longer entity continues in its next file.
FILE_CAP: Final = 256 * 1024 * 1024
#: What an export never carries of a row: a hash of a person's value (it could confirm a guessed one): an erasure's
#: value hash and (7.550.00) its restart hash (api/settings_handler.py ``_restart_hash``), and an `account_created`
#: audit row's email hash (shared/workspace_members.py); and an erasure's own secret (shared/retention.py
#: ``REKEY_KEY_FIELD``: with it, anyone could tie the +1s that job re-keyed together).
_DROPPED: Final = {'erasure_jobs': ('value_hash', 'restart_hash', REKEY_KEY_FIELD), 'audit': ('email_sha256',)}
#: At most this many rows a feedback page (a day may hold many: the page then continues within the day).
PAGE_LIMIT: Final = 500

# (What a later phase keys by workspace was listed in the manifest's ``not_per_workspace``: the projects until 7.39.00,
# the agents until 7.80.00 and the settings until 7.614.00. Nothing is left, so the manifest names none there.)
#: Rows of the workspace an export leaves out, and why.
NOT_EXPORTED: Final = {
    # The company memory is exported since 7.22.00 (memory.py); personal memories (since 7.22.00) and the members'
    # conversations (since 7.24.00, conversations.py: how many people have any) are only counted (EXCLUDED).
    'metrics': 'Derived: the METRIC# counters are rebuilt from the feedback (scripts/retention/rebuild_aggregates.py).',
    'adoption': ("Derived: the leadership view's daily rollup items (ADOPTION#ROLLUP, counts only) are rebuilt from the "
                 'projects by voc-adoption-rollup; its time-saved baselines are a settings row (settings).'),
    'runs': 'Operational: the source, scraper and scheduled run records (SOURCE_RUN#, SCRAPER_RUN#, SCHEDULED_RUN#).',
    'enrichment_pending': ("Operational: the registry of the reviews stored while Bedrock was out (ENRICH_PENDING, "
                           "8.00.00: each row a review's key, its source and the outage's cause, no customer text), "
                           "which the hourly re-enrich pass reads; the reviews are in feedback, each marked "
                           "enrichment: pending."),
    'circuit_breaker': "Operational: the plugins' failure counts and breaker rows (FAILURES#, CIRCUIT#).",
    'logs': 'Operational: the validation and processing logs (LOGS#).',
    'watermarks': "Operational: each plugin's ingestion watermarks (voc-watermarks).",
    'web_review_methods': ('Operational: which method read each review site in this workspace (WEB_REVIEWS#METHODS, '
                           'no review content); its runs learn them again.'),
    'idempotency': 'Operational: the processing claims (voc-idempotency).',
    'form_lookups': "Routing: each form's FORM# lookup row (the forms themselves are in feedback_forms).",
    'user_rows': "Routing: each member's USER# row behind their workspace list (the members are in members).",
    'category_access': ("Configuration: each member's category access (CATEGORY_ACCESS, a sub and category and "
                        "source names), not exported: who may see what is the members' own access, set again with "
                        'the members where the data is imported.'),
    'morning_briefs': ("Personal and derived: each member's morning briefs, their scope groups' org layers, the "
                       "brief's subscriber rows, each member's brief preferences (BRIEF, 8.00.00) and their citation "
                       "index (BRIEFCITE) are the members' own, rebuilt from the exported data; each member "
                       'subscribes again where it is imported.'),
    'agent_decision_mail': ("Personal: each member's choice of an email when an agent run waits for their decision, "
                            'and the guards of the emails sent (AGENTMAIL, 8.00.00) are the members\' own; each '
                            'turns it on again where it is imported.'),
    'radar_bookkeeping': ("Routing: the Radar's owner list (RADAR_OWNED), which names the partitions its scans wrote; "
                          "those partitions are in radar. Operational: the running scan's lock (RADARSCAN LOCK)."),
    'participant_bookkeeping': ("Routing: the participants' index (PARTICIPANTS), which names the partitions of "
                                "the workspace's people, lists and asks; what it names is in participants, but an "
                                "address guard (EMAIL#) and a token's row (TOKEN#), see excluded.participant_hashes."),
    'room_votes': ("Operational: the prioritization board's room votes (VOTING_SESSION, each session's id the QR's "
                   "secret) and each row's open-vote pointer (VOTING_SESSION_ROW), each expiring with its session; the "
                   'ballots they took are in prioritization.'),
    'project_assists': ("Operational: a project's assist job rows (assist_*, request plumbing the Background jobs "
                        'panel does not show either); its other jobs are in project_jobs.'),
    'library_bookkeeping': ("Routing: the Documents Library's slug guards and item count (SLUG#, META in LIBRARY); "
                            'the items they name are in library.'),
    'agent_bookkeeping': ("Routing: the registry of the agents', workflows' and engineering settings' partitions "
                          '(AGENT_REGISTRY); what it lists is in agents_workflows.'),
    'engineering_setup_states': ("Operational: the one-time states of this workspace's GitHub App setup "
                                 '(CONNECTIONS#…#SETUP, each kept a day). Its repository connections, their audit and '
                                 'CI attestations, its GitHub Apps, issue claims and triage rows are in '
                                 'engineering_agents (8.00.00); the credentials they name are never exported.'),
    'engineering_routing': ("Routing: each engineering run's routing row (RUN_SCOPE#) and its row in the registry of "
                            'the scopes with active runs (RUN_SCOPES); the runs they route to are in engineering.'),
    'engineering_kiro_key': ("Credential: the workspace's own Kiro API key (8.00.00) is a parameter in the parameter "
                             'store, never exported; its state (whether one is set, its last four characters, who '
                             'stored it), its models listing\'s lock, its listings\' results (KIRO_LISTING#) and '
                             'its state and lock rows in the workspace\'s engineering settings (KIRO_KEY, KIRO_MODELS) '
                             'and the engineering audit (WS#{ws}#AUDIT#engineering; before 8.00.00 AUDIT# rows of '
                             'those settings) stay out with it: store the key again where the data is imported.'),
    'project_bookkeeping': ("Routing: the project and review link registries (PROJECT_IDS, DOCSHARE_IDS), each "
                            "project's list of its commented series (COMMENT_SERIES#), a series' pointer to its "
                            "current review link (SHARE) and each link's routing row; the projects and links they "
                            'list are exported.'),
}
#: What an export never holds, by design.
#: (8.00.00, the owner's decision) Why the members' conversations and personal memories are never in an export.
_BY_DESIGN: Final = ("By design (the owner's decision, 8.00.00): they belong to the people who made them (TENETS.md "
                     "D5), and no administrator reaches into people's own data (tenet 6).")
EXCLUDED: Final = {
    'credentials': ("A workspace's plugin credentials (SSM Parameter Store SecureStrings) are never exported: the "
                    'export job has no permission to read them. Save them again where the data is imported.'),
    'erasure_value_hash': "An erasure job's value hashes are left out of erasure_jobs.",
    'agent_runs': ("A run's row in agents_workflows leaves out " + ', '.join(sorted(AGENT_RUN_LEFT_OUT))
                   + ': its active listing\'s keys, its counters\' sequences, its execution, the starter\'s model '
                   'profile, the conductor\'s polling and resume bookkeeping, and the web search\'s running count.'),
    'plans': ("A plan's row in plans leaves out " + ', '.join(sorted(PLANS_LEFT_OUT['META']))
              + ": the approver's name, the assistant conversation it was approved from (a member's own), the listing "
              "index's keys and its hide, the slot flag and the journal's counter (the approver is exported by their "
              'member id).'),
    'settings': ("settings holds the workspace's own settings rows only (WS#{ws}#SETTINGS#<kind>, every kind its "
                 "delete removes), and radar its own Radar rows (its settings, its last scan, every partition its "
                 "scans wrote), never one it reads through a fallback (the deployment's or the default "
                 "workspace's): a kind the workspace never saved is not in it. No settings row holds a credential "
                 '(those are SSM parameters, see credentials); a key whose name looks like a secret, a row\'s own '
                 'attribute or a nested one, is left out and counted (settings.secret_named_fields_refused).'),
    'library_passages': ("A library item's passages (LIBRARY_CHUNKS#: each an embedding and a slice of its extracted "
                         'text) are left out: derived, they are recomputed when the item is extracted again; the '
                         'text itself and the original are among the objects.'),
    'email_hashes': "An audit row's email hash (a new account's) is left out of audit.",
    'memory_embeddings': ("A memory's embedding (a vector computed from its statement) is left out of memory_company: "
                          'it is derived, and is recomputed from the statement.'),
    'memory_derived': ("A memory's search_text (its statement in lower case, for search) and its status index keys "
                       '(gsi1pk, gsi1sk) are left out of memory_company: each is derived from the fields exported.'),
    'memory_people': ('Each memory entity exports only the fields it lists (any field added later stays out): a '
                      "company memory, the memory API's fields plus its key (pk, sk) and what a merge or an archive "
                      'writes (merged_from, archived_reason, archived_at); an import, the API\'s fields but '
                      'created_by_username, plus its key; an event, its key, action, at and detail, the detail with '
                      "only the keys its action lists (a code, a status or memory ids; none for an action that lists "
                      "none). So never a memory's supporter_set (hashes of its supporters' ids), an event's actor (a "
                      "supporter's hash) or another key of its detail, nor an import's created_by_hash or "
                      "created_by_username. A company memory's conflicts_with can hold a personal memory's id (an "
                      'id only, never its content).'),
    'personal_memory': ("Personal memories and the extraction cursors are their owners' only (docs/memory.md): "
                        'never in the workspace export, only counted (memory.not_exported); personal memories\' '
                        f'events are neither exported nor counted. {_BY_DESIGN}'),
    'agent_fields': ("agents_workflows exports only the fields each row kind lists: an agent as the agents API shows "
                     "it (never its index keys, its run lock, its counters, its trigger state or skip reason), its "
                     "pause history (who, when, what), a workflow's current row and each saved revision as the API "
                     "shows them (never who saved or archived it by id: saved_by, created_by, archived_by)."),
    'conversations': ("The members' assistant conversations in the workspace are not included, and a member gets no "
                      'copy of their own from this export; only how many people have any is given (conversations). '
                      f'{_BY_DESIGN}'),
    'project_secrets': ("A review link's id (the secret its URL carries) and its key are left out of review_links, "
                        "and a comment's link id of document_comments (from_review_link says whether it came from "
                        "a link); a reviewer's email digest, the reviewers' daily write counters (DCRATE#), a "
                        "version counter's migration lease, a job's ttl and status index keys, who marked a comment "
                        'addressed (by_sub), a credential-shaped attribute (token_hash, secret_hash), a stored '
                        'prototype URL (prototype_url), an unused stored prompt (kiro_export_prompt), index keys '
                        "(gsi1pk, gsi1sk), a legacy migration's lease, a delete's fence and a job config's category "
                        'scope are never exported.'),
    'project_fields': ('document_versions, document_comments, review_links, project_jobs and project_lists export only '
                       'the fields each lists (any field added later stays out). projects_documents and personas '
                       'read only the row kinds they list (META, PRODUCT_CONTEXT, PRD#, PRFAQ#, RESEARCH#, DOC#, '
                       'PRODUCT_REPORT#, PROTOTYPE#, PRODUCT_DOC#; PERSONA#), each the stored row through its '
                       'classification: top-level attributes classified, exported or excluded (one in neither is '
                       "left out and named in projects.unclassified_fields), and a META's members entries narrowed "
                       'to role, username, name, email, added_by and added_at. In every project entity, nested maps '
                       'are exported after a secret-name check: a key at any depth whose name looks like a secret '
                       "(a token, secret, hash, digest, signature, password, credential and the like) is left out "
                       'and counted in projects.secret_named_fields_refused. The check reads key names only, never '
                       'values: a secret written under an ordinary name (pasted into a document\'s text, say) is '
                       'exported as it was stored.'),
    'pin_fields': ("prototype_pins exports only the fields it lists (any field added later stays out): never a pin's "
                   'key (pk, sk), the ids of the replies and marks written once (reply_ids, mark_ids: idempotency '
                   "only), nor who last moved its status by id (status_by); each reply only its id, writer's id, "
                   "name, text and time, and for the AI's its kind, model metadata and who approved it."),
    'participant_hashes': ("participants never reads an address guard (EMAIL#: the hash of a person's address) or a "
                           "token's row (TOKEN#), and exports only the fields each row kind lists (any field added "
                           "later stays out): never a person's lower-cased address, token hashes or project ids, a "
                           "list's project ids, an ask's sender address (its Reply-To), link base, capped sender or "
                           "who cancelled it, a recipient's token hash, nor a listing index's keys (gsi1pk, gsi1sk). "
                           'A row of a kind it does not list is skipped and counted (participants.rows_skipped).'),
    'prioritization_fields': ("prioritization exports only the fields each row kind lists (any field added later "
                              "stays out): the scoring setup's editor by member id (updated_by_sub), never the label "
                              "every reader sees (updated_by); never a row's ballot write counter (ballot_writes); a "
                              "ballot without its key, a room vote's reviewer as anon (never its ballot id, the "
                              "phone's handle to correct it, nor its session id, the QR's secret), and only the "
                              "scores named by the board's metric ids. A row of a kind it does not list is skipped "
                              'and counted (prioritization.rows_skipped).'),
}
#: Why the conversations are not in the export, in every conversations note.
_CONVERSATIONS_OWN: Final = ("The members' assistant conversations in the workspace are their own and are not "
                             f'included, and a member gets no copy of their own from this export. {_BY_DESIGN}')
#: What a reader of the conversations' count should know.
CONVERSATIONS_NOTE: Final = (f'{_CONVERSATIONS_OWN} people is how many people (current or former members) have at '
                             'least one conversation in the workspace, read when the export reached each of them. No '
                             "conversation count, person's id or conversation is given. Two exports compared show how "
                             'many people started or stopped keeping conversations here in between, so whether a given '
                             'member started using the assistant can be seen that way.')
#: The conversations' note for an export started before 7.24.00 and resumed past the point where they are counted.
CONVERSATIONS_NOT_COUNTED: Final = (f'{_CONVERSATIONS_OWN} Not counted in this export: it was started by an earlier '
                                    'release and had already passed the point where the conversations are counted '
                                    'when it resumed. Export again to include how many people have any.')
#: What a reader of the memory entities should know.
MEMORY_NOTE: Final = ("The workspace's company memory: every company memory (memory_company), the events of each "
                      '(memory_events) and the import rows (memory_imports; the imported files are among the '
                      'objects, under memory-imports/). Personal memories are their owners\' only (docs/memory.md) '
                      'and are not in the workspace export, nor are the extraction cursors (each points at a '
                      "member's session): those two are counted in memory.not_exported, approximately (the status "
                      "index is eventually consistent); personal memories' events are neither exported nor counted. "
                      f'{_BY_DESIGN} What every memory row leaves out is in excluded.')
#: The manifest's memory note for an export started before 7.22.00 and resumed past the memory entities.
MEMORY_NOT_RUN: Final = ('Not in this export: it was started by an earlier release and had already passed the point '
                         'where the memory entities are written when it resumed, so memory_company, memory_events '
                         'and memory_imports are empty here. Export again to include the company memory.')
#: What a reader of the project entities should know (7.39.00).
PROJECTS_NOTE: Final = (
    "The workspace's projects, found through its registry of project ids: each live project's rows "
    '(projects_documents), personas, document versions and saved revisions (document_versions), comment threads '
    '(document_comments), jobs (project_jobs) and links to participant lists and people (project_lists), and the '
    "workspace's company persona library (its META in projects_documents, its personas in personas); then its review "
    'links (review_links), each exported only when its project is live. A project deleted in the workspace is skipped '
    'and counted (deleted_skipped): none of its rows is exported (its links\' rows are read to find their project), '
    "but an object its delete left under its projects/<project id>/ prefix (one its best-effort sweep could not "
    'remove) is still in objects; one deleted while the export ran is skipped by each entity that reaches it after '
    '(deleted_during_export). A registry row not shaped like a project id is skipped and counted (malformed_skipped). '
    "Email addresses are exported as the workspace's own collaboration data: a project META's owner_email and its "
    "members map (each member's id, role, name and email), a review link's audience and a reviewer's comments and replies; so are members' "
    "ids (an author, a link's creator, a job's starter), as the members entity carries the members. Each entity "
    'reads the registry again, so a project deleted while the export ran can be in some entities and not in others. '
    'What every project row leaves out is in excluded.')
#: What a reader of the agents entity should know (7.80.00).
AGENTS_NOTE: Final = (
    "The workspace's agents (each one's settings and its pause and resume history) and its workflows (each one's "
    'current row and every saved revision), found through its registry of their partitions, in agents_workflows, '
    "with the engineering agents' hard cap and setup guide progress, each with its history. "
    "A member's id (an agent's owner, who created, changed or paused it) is exported as the workspace's own "
    'collaboration data. Since 7.617.00 also each agent\'s runs (its RUN# rows, with their state, who started '
    'them and their decisions) and each run\'s journal and crew transcript (the RUN#<run> partitions its registry '
    'lists). A registry row of a kind this release does not list is skipped and counted (registry_rows_skipped); '
    'runs_not_exported stays 0, kept for the format\'s readers. What every agents row leaves out is in excluded.')
#: What a reader of the plans entity should know (W6b, 7.617.00).
PLANS_NOTE: Final = (
    "The plans approved in the workspace (the assistant's plan mode), found through its agents registry, in plans: "
    "each plan's row (the approved plan, its status and counts), its steps (with the writes the approver saw and "
    "accepted) and its journal. The approver is exported by their member id, not their name. A registry row naming a "
    'plan of another workspace, or of none, is counted and that plan not read (not_this_workspaces).')
#: What a reader of the prototypes' pins should know (7.353.00, 3h-S7).
PINS_NOTE: Final = (
    "The testers' pins on the workspace's prototypes, with their threads (prototype_pins), found through the "
    "workspace's pin forms (their rows are in feedback_forms) and its live projects' prototypes. A pin outlives its prototype's and its project's "
    "delete (the workspace's own delete removes it), so a deleted project's pins are exported too. A tester's comment, "
    "text snippet, console lines and route were cleared of email addresses when stored; a reply names its writer by "
    "their id and username (a reply written before 7.48.00 may name them by their address), exported as the "
    "workspace's own collaboration data. A pin form deleted from the forms page keeps its pins, which are found "
    "through the workspace's list of pin forms (every form that held a pin since 8.00.00, and the older ones once the "
    "deployment's backfill has run), else through its prototype while its prototype and project are live. A form "
    'deleted from the forms page while the export runs may have its pins in it twice. What every pin leaves out is '
    'in excluded.')
#: Where a project's product documents are (their records are in projects_documents).
PRODUCT_DOCUMENTS_NOTE: Final = (
    "A product document's record (PRODUCT_DOC#) is in projects_documents; its upload and its extracted text are "
    'objects under projects/<project id>/product_docs/ (raw/ and extracted/), in objects.')
#: The manifest's pins note for an export resumed past the entities from a checkpoint that cannot say whether it
#: wrote them (3h-S7): true either way, as the export cannot tell the two apart.
PINS_NOT_RUN: Final = ("prototype_pins is empty here: either the workspace had no prototype pins when this export "
                       'wrote them, or the export was started by a release before 7.353.00 and had already passed the '
                       'point where the pins are written when it resumed. Export again to be sure of the pins.')
#: What a reader of the settings should know (7.614.00).
SETTINGS_NOTE: Final = (
    "The workspace's own settings (settings): every row of each kind of settings it keeps, as stored (its categories, "
    'dimensions, source policies, brand, company context and design system with its references, resolved problems, '
    "email inbox, in-app feedback and the leadership view's baselines), its plugins being in plugin_configs. A kind it "
    "never saved is not here: it reads the deployment's or the default workspace's, which are not its own. Its "
    "plugins' credentials are not, nor anything the secret-name check refused (excluded.settings). Its Radar is in "
    'radar: its settings, its last scan and every partition its scans wrote, as its owner list names them (an entry '
    "naming another workspace's partition skipped and counted). Those partitions hold the reviews its scans found on "
    "the web, stored as found: an author's name and anything else of a person in a review's text are personal data, "
    "exported as the workspace holds them. A person's erasure in the workspace deletes the reviews it matches "
    '(jobs/retention: the Radar walk), as it does the feedback, so an export after it holds none of them; and it '
    "deletes the workspace's earlier exports, whose status then says erased.")
#: The manifest's settings note for an export started before 7.614.00 and resumed past the entities.
SETTINGS_NOT_RUN: Final = ('Not in this export: it was started by an earlier release and had already passed the point '
                           'where the settings and the Radar are written when it resumed, so settings and radar are '
                           "empty here. Export again to include the workspace's settings.")
#: The manifest's projects note for an export started before 7.39.00 and resumed past the project entities.
PROJECTS_NOT_RUN: Final = ('Not in this export: it was started by an earlier release and had already passed the point '
                           'where the project entities are written when it resumed, so they are empty here. Export '
                           'again to include the projects.')
#: What a reader of the participants should know (8.00.00).
PARTICIPANTS_NOTE: Final = (
    "The workspace's participants (participants): its engagement settings and its boards' sign-up audience, then "
    "each person, list and ask its index names, with a list's members, an ask's recipients and a person's mirrors of "
    "the lists and asks it is in. The people's addresses, names and notes are the workspace's own collaboration data, "
    "exported as stored; a person's erasure deletes their rows and the workspace's earlier exports, so an export "
    "after it holds none of them. A project's links to the lists and people are in project_lists. An index row "
    'naming no person, list or ask is skipped and counted (index_rows_skipped). What every row leaves out is in '
    'excluded.')
#: What a reader of the prioritization board should know (8.00.00).
PRIORITIZATION_NOTE: Final = (
    "The workspace's prioritization board (prioritization): its scoring setup, its rows and every ballot on them. A "
    "signed-in reviewer's ballot names them by member id (user:<id>, as members carries the members), a room vote "
    "is anon, and each holds its scores under the setup's metric ids. The room votes' sessions are not exported "
    '(not_exported.room_votes). What every row leaves out is in excluded.')
#: The manifest's note for an export started before 8.00.00 and resumed past the entities.
ENGAGEMENT_NOT_RUN: Final = ('Not in this export: it was started by an earlier release and had already passed the '
                             'point where the participants and the prioritization board are written when it resumed, '
                             "so participants and prioritization are empty here. Export again to include them.")


def _shown(entity: str, item: Mapping[str, Any]) -> dict[str, Any]:
    """``item`` as the export writes it: without what ``_DROPPED`` leaves out of ``entity``."""
    dropped = _DROPPED.get(entity, ())
    return {name: value for name, value in item.items() if name not in dropped}


#: The fields a pin is exported with (3h-S7): what the tester wrote and where (comment, anchor, user_agent, console,
#: screening), what it is about (form, project, document), its state and the version that addressed it, and its
#: thread; any field added later stays out until listed here.
PIN_FIELDS: Final = ('pin_id', 'form_id', 'project_id', 'document_id', 'status', 'flagged', 'created_at', 'updated_at',
                     'comment', 'anchor', 'user_agent', 'console', 'screening', 'addressed_by', 'replies')
#: The fields each reply of a pin's thread is exported with (a member's, an agent's or the AI's).
PIN_REPLY_FIELDS: Final = ('id', 'by', 'name', 'text', 'at', *AI_REPLY_FIELDS)


def pin_shown(item: Mapping[str, Any]) -> dict[str, Any]:
    """A stored pin as the export writes it: only ``PIN_FIELDS``, each reply only ``PIN_REPLY_FIELDS``."""
    shown = {name: item[name] for name in PIN_FIELDS if name in item}
    replies = shown.get('replies')
    if isinstance(replies, list):
        shown['replies'] = [{name: reply[name] for name in PIN_REPLY_FIELDS if name in reply}
                            for reply in replies if isinstance(reply, Mapping)]
    return shown


#: The prototype_pins cursor's last stage (VBF-4): the forms the projects' prototype rows name.
PINS_FROM_PROTOTYPES: Final = 'prototypes'
#: (8.00.00, G77) Its middle stage: the forms the workspace's pin form registry lists (shared/prototype_pins.py
#: ``list_pin_form``) that the forms partition no longer holds.
PINS_FROM_REGISTRY: Final = 'registry'


def check_pins_cursor(cursor: Mapping[str, Any]) -> None:
    """A carried prototype_pins cursor names a pin form id or none (between forms), a known stage, and in the
    prototypes' stage a page of pin form ids still to do (shared/project_walk.py ``checked_ids``) and a project
    walk's cursor, a map checked as the project entities' are (projects.py ``check_cursor``) or none once done;
    anything else is a run state no release wrote, refused (ValueError) before any of it reaches a key
    (``Source._pins_page``)."""
    form = cursor.get('form')
    if form is not None and not is_pin_form_id(form):
        raise ValueError('the pins cursor names no pin form')
    if cursor.get('stage') not in (None, PINS_FROM_REGISTRY, PINS_FROM_PROTOTYPES):
        raise ValueError('the pins cursor names no stage')
    if not isinstance(cursor.get('registry_done', False), bool):
        raise ValueError("the pins cursor's registry_done is not a flag")
    checked_ids(cursor.get('forms'), is_pin_form_id, 'the pins cursor\'s forms')
    walk = cursor.get('walk')
    if walk is not None:
        if not isinstance(walk, Mapping):
            raise ValueError('the pins cursor names no project walk')
        check_project_walk(walk)


def settings_partition(scope: WorkspaceScope, kind: str) -> str:
    """``WS#{ws}#SETTINGS#{kind}``: the partition of one of the workspace's settings kinds (``SETTINGS_KINDS``, the
    list its delete sweeps; the caller has checked ``kind`` against it)."""
    return settings_key(scope.ws, kind)['pk']


def row_scrubbed(item: Mapping[str, Any]) -> tuple[dict[str, Any], int]:
    """A settings or Radar row (7.614.00) after the secret-name check, its own attributes and its nested maps alike
    (the commit review, voc-lead's 12:10: these rows have no allowlist of their names, so the check is all that
    stands between a secret-named attribute and the archive), and how many keys it refused. The row's keys (``pk``,
    ``sk``) are never refused."""
    kept = {name: value for name, value in item.items() if name in TABLE_KEY or not is_secret_name(name)}
    row, nested = nested_scrubbed(kept)
    return row, len(item) - len(kept) + nested


def check_radar_cursor(cursor: Mapping[str, Any], scope: WorkspaceScope) -> tuple[str, str | None]:
    """The Radar stage a carried cursor names (the first when none) and, in the owner list's stage, the partition it
    reached (the workspace's own, or none); ValueError for any other value, before it reaches a key."""
    stage = cursor.get('stage', RADAR_STAGES[0])
    if stage not in RADAR_STAGES:
        raise ValueError('the radar cursor names no stage')
    partition = cursor.get('partition')
    if partition is not None and (stage != 'owned' or not isinstance(partition, str) or not scope.owns(partition)):
        raise ValueError("the radar cursor names no partition of the workspace's")
    # (the owner list's page still to take: names only, each checked against the workspace before it is read)
    pending = cursor.get('pending')
    if pending is not None and (not isinstance(pending, list) or len(pending) > RADAR_OWNED_PAGE
                                or not all(isinstance(name, str) for name in pending)):
        raise ValueError("the radar cursor's pending entries are not a page of names")
    if not isinstance(cursor.get('listed', False), bool):
        raise ValueError("the radar cursor's listed is not a flag")
    return str(stage), partition


def check_settings_cursor(cursor: Mapping[str, Any]) -> str:
    """The settings kind a carried cursor names (the first when it names none); ValueError for any other value, a run
    state no release wrote, before it reaches a key (``Source._settings_page``)."""
    kind = cursor.get('kind', SETTINGS_KINDS[0])
    if kind not in SETTINGS_KINDS:
        raise ValueError('the settings cursor names no settings kind')
    return str(kind)


FEEDBACK_START_UNKNOWN: Final = ('The workspace counts feedback but records no first day for it (no earliest date '
                                 'and no daily counter): rebuild its counters, then export again.')


class Source:
    """One workspace's entities, through its views of voc-feedback and voc-aggregates (``ws_table``) and voc-workspaces
    (read by ``control_query`` only), voc-memory (``memory``) and the project tables (``projects``)."""

    def __init__(self, scope: WorkspaceScope, feedback: WorkspaceTable, aggregates: WorkspaceTable,
                 workspaces: Any, memory: WorkspaceTable, projects: ProjectSource,
                 library: LibrarySource | None = None, agents: AgentsSource | None = None,
                 engineering: EngineeringSource | None = None, radar: WorkspaceTable | None = None,
                 plans: PlansSource | None = None, participants: ParticipantsSource | None = None) -> None:
        self.scope = scope
        self._feedback = feedback
        self._aggregates = aggregates
        self._workspaces = workspaces
        self.memory = MemorySource(scope, memory)
        self.projects = projects
        self.library = library
        self.agents = agents
        # (3g3-c part 3) none without its views, as for an older caller: then nothing engineering is read
        self.engineering = engineering or EngineeringSource(scope, None, None)
        # (7.614.00) voc-radar's view; none for an older caller, then the Radar exports nothing
        self._radar = radar
        # (W6b, 7.617.00) the workspace's plans; none for an older caller, then no plan is read
        self.plans = plans
        # (8.00.00) the workspace's participants (none for an older caller: then none is read) and its board
        self.participants = participants or ParticipantsSource(scope, None)
        self.prioritization = PrioritizationSource(scope, aggregates)

    # ── Where each entity starts ────────────────────────────────────────────────────────────────────────────

    def first_cursor(self, entity: str, started: date) -> dict[str, Any] | None:
        """The cursor of ``entity``'s first page, or None when it holds nothing to read (no feedback yet)."""
        if entity != 'feedback':
            return {'start': None}
        known = [day for day in (self._earliest_date(), self._first_counted_day()) if day is not None]
        if not known:
            # No feedback, or feedback with no first day on record: never an export that quietly holds none of it.
            if self.daily_total() > 0:
                raise ExportRefused(FEEDBACK_START_UNKNOWN)
            return None
        last = started + timedelta(days=1)
        return {'day': min(*known, last).isoformat(), 'last': last.isoformat(), 'start': None}

    def _earliest_date(self) -> date | None:
        item = self._aggregates.get_item(earliest_date_key(self.scope), ConsistentRead=True).get('Item')
        return parse_iso_date(item.get(EARLIEST_DATE_ATTRIBUTE)) if isinstance(item, Mapping) else None

    def _first_counted_day(self) -> date | None:
        """The first day of the workspace's ``daily_total`` counters (their ``sk``), a check on the watermark."""
        page = self._aggregates.query('pk', metric_partition(self.scope, DAILY_TOTAL_PK), Limit=1)
        first = items(page)
        return parse_iso_date(first[0].get('sk')) if first else None

    # ── One page ────────────────────────────────────────────────────────────────────────────────────────────

    def _plans_page(self, cursor: Mapping[str, Any]) -> Page:
        """(W6b) Already only the fields plans.py lists per row kind, each plan read once its META names the
        workspace; none without its source (an older caller's)."""
        return self.plans.page('plans', cursor) if self.plans is not None else Page([], None)

    def page(self, entity: str, cursor: Mapping[str, Any]) -> Page:
        # The entities whose pages this class walks itself (a partition per day, per run, per pin form).
        own = {'feedback': self._feedback_page, 'import_runs': self._import_runs_page,
               'prototype_pins': self._pins_page, 'settings': self._settings_page,
               'radar': self._radar_page, **dict.fromkeys(PLAN_ENTITIES, self._plans_page)}.get(entity)
        if own is not None:
            return own(cursor)
        viewed = self._view_page(entity, cursor)
        if viewed is not None:
            return viewed
        return self._partition_page(entity, cursor)

    def _view_page(self, entity: str, cursor: Mapping[str, Any]) -> Page | None:
        """A page of an entity a view of its own walks; None for an entity no view walks."""
        if entity in MEMORY_ENTITIES:
            # Already only the fields each memory entity lists (memory.py ``FIELDS``).
            return self.memory.page(entity, cursor)
        if entity in PROJECT_ENTITIES:
            # Already only the fields each project entity exports (projects.py ``_SHOWN``).
            return self.projects.page(entity, cursor)
        if entity in LIBRARY_ENTITIES:
            # Already only the fields library.py ``FIELDS`` lists; none without its view (an older caller's).
            return self.library.page(entity, dict(cursor)) if self.library is not None else Page([], None)
        if entity in AGENT_ENTITIES:
            # Already only the fields agents.py lists per row kind; none without its view (an older caller's).
            return self.agents.page(entity, cursor) if self.agents is not None else Page([], None)
        if entity in PARTICIPANT_ENTITIES:
            # (8.00.00) Already only the fields participants.py lists per row kind.
            return self.participants.page(entity, cursor)
        if entity in PRIORITIZATION_ENTITIES:
            # (8.00.00) Already only the fields prioritization.py lists per row kind.
            return self.prioritization.page(entity, cursor)
        if entity in ENGINEERING_ENTITIES:
            # The rows (``engineering``) only: the workspace's own, whole but their index keys
            # (engineering.py). Since 3g3-c part 4 the objects never come here: the handler copies them whole.
            return self.engineering.page(entity, cursor)
        return None

    def _partition_page(self, entity: str, cursor: Mapping[str, Any]) -> Page:
        """A page of an entity that is one partition of voc-aggregates or of the control plane."""
        if entity in _AGGREGATE_PARTITIONS:
            partition, condition, values = _AGGREGATE_PARTITIONS[entity](self.scope)
            page = self._aggregates.query('pk', partition, **sort_key(condition, values), **start(cursor.get('start')))
            return self._rows(entity, page)
        which, condition, values = _CONTROL_PARTITIONS[entity]
        page = control_query(self.scope, self._workspaces, which, **sort_key(condition, values),
                             **start(cursor.get('start')))
        return self._rows(entity, page)

    def _rows(self, entity: str, page: Mapping[str, Any]) -> Page:
        return table_page(page, lambda item: _shown(entity, item))

    def _feedback_page(self, cursor: Mapping[str, Any]) -> Page:
        day, last_day = str(cursor['day']), str(cursor['last'])
        page = self._feedback.query('gsi1pk', date_pk(self.scope, day), IndexName=FEEDBACK_BY_DATE_INDEX,
                                    Limit=PAGE_LIMIT, **start(cursor.get('start')))
        rows = [Row(item, {'day': day, 'last': last_day, 'start': key(item, FEEDBACK_BY_DATE_POSITION)})
                for item in items(page)]
        following = last_key(page)
        if following is not None:
            return Page(rows, {'day': day, 'last': last_day, 'start': following})
        next_day = date.fromisoformat(day) + timedelta(days=1)
        if next_day > date.fromisoformat(last_day):
            return Page(rows, None)
        return Page(rows, {'day': next_day.isoformat(), 'last': last_day, 'start': None})

    def _import_runs_page(self, cursor: Mapping[str, Any]) -> Page:
        """Each run's detail row (its summary's fields and its warnings and errors), the summary when it is gone."""
        page = self._aggregates.query('pk', self.scope.key(LIST_PK), **start(cursor.get('start')))
        rows = []
        for summary in items(page):
            run_id = summary.get('run_id')
            detail = None
            if isinstance(run_id, str) and run_id:
                found = self._aggregates.get_item({'pk': self.scope.key(LIST_PK, run_id), 'sk': DETAIL_SK})
                detail = found.get('Item')
            rows.append(Row(dict(detail) if isinstance(detail, Mapping) else summary,
                            {'start': key(summary, TABLE_KEY)}))
        last = last_key(page)
        return Page(rows, {'start': last} if last else None)

    def _settings_page(self, cursor: Mapping[str, Any]) -> Page:
        """One page of the workspace's settings (7.614.00): each kind's own partition in ``SETTINGS_KINDS``' order, a
        page of its rows at a time, each after the secret-name check (``row_scrubbed``: its refusals counted). The cursor names
        the kind reached (``kind``, the first when absent) and the row after the last (``start``)."""
        kind = check_settings_cursor(cursor)
        page = self._aggregates.query('pk', settings_partition(self.scope, kind), **start(cursor.get('start')))
        rows = []
        for item in items(page):
            row, refused = row_scrubbed(item)
            rows.append(Row(row, {'kind': kind, 'start': key(item, TABLE_KEY)},
                            {SETTINGS_REFUSED: refused} if refused else {}))
        last = last_key(page)
        if last:
            return Page(rows, {'kind': kind, 'start': last})
        following = SETTINGS_KINDS.index(kind) + 1
        return Page(rows, {'kind': SETTINGS_KINDS[following], 'start': None} if following < len(SETTINGS_KINDS) else None)

    def _radar_page(self, cursor: Mapping[str, Any]) -> Page:
        """One step of the workspace's Radar (7.614.00): its settings partition, then its scan partition (the lock left
        out), then each partition its owner list names (the reviews its scans found on the web, with the personal data
        they were found with: ``SETTINGS_NOTE``), one entry at a time (``owned_start``), a page of its rows at a
        time (``start``); an entry naming a partition outside the workspace, or one of the fixed ones, is skipped (the
        first counted). Each row after the secret-name check (``row_scrubbed``). Nothing without voc-radar's view."""
        radar = self._radar
        if radar is None:
            return Page([], None)
        stage, partition = check_radar_cursor(cursor, self.scope)
        if stage != 'owned':
            partition = (radar_settings_key('config', workspace=self.scope) if stage == 'settings'
                         else scan_key('LAST', workspace=self.scope))['pk']
            following = {'stage': RADAR_STAGES[RADAR_STAGES.index(stage) + 1], 'start': None}
            return self._radar_rows(radar, partition, {'stage': stage}, cursor.get('start'), following)
        here = {'stage': 'owned', 'owned_start': cursor.get('owned_start'), 'listed': bool(cursor.get('listed')),
                'pending': list(cursor.get('pending') or [])}
        if partition is None:
            return self._radar_owned_step(radar, here)
        return self._radar_rows(radar, partition, {**here, 'partition': partition}, cursor.get('start'),
                                {**here, 'partition': None, 'start': None})

    def _radar_owned_step(self, radar: WorkspaceTable, here: dict[str, Any]) -> Page:
        """The owner list's next entry: the partition it names (the next step reads it), skipped when it is not the
        workspace's (counted) or is a fixed one; None once the list is done. The list is read ``RADAR_OWNED_PAGE``
        entries a Query, keys only, the page's names kept in the cursor (``pending``) and taken one at a time; a cursor
        without them (an earlier release's, one entry a Query) reads its next page from where it stood."""
        pending = list(here['pending'])
        if not pending:
            if here['listed'] and here['owned_start'] is None:
                return Page([], None)
            page = radar.query('pk', radar_owned_pk(self.scope), Limit=RADAR_OWNED_PAGE, **start(here['owned_start']))
            names = [str(item.get('sk') or '') for item in items(page)]
            if not names:
                return Page([], None)
            return Page([], {'stage': 'owned', 'owned_start': last_key(page), 'listed': True, 'pending': names,
                             'partition': None, 'start': None})
        named = pending[0]
        after = {'stage': 'owned', 'owned_start': here['owned_start'], 'listed': True, 'pending': pending[1:]}
        fixed = {radar_settings_key('config', workspace=self.scope)['pk'], scan_key('LAST', workspace=self.scope)['pk'],
                 radar_owned_pk(self.scope)}
        if not self.scope.owns(named):
            return Page([], {**after, 'partition': None, 'start': None}, {RADAR_OUTSIDE: 1})
        return Page([], {**after, 'partition': None if named in fixed else named, 'start': None})

    def _radar_rows(self, radar: WorkspaceTable, partition: str, here: dict[str, Any], row_start: object,
                    done: dict[str, Any] | None) -> Page:
        """One page of ``partition``'s rows (the scan's lock left out), then ``done``."""
        page = radar.query('pk', partition, **start(row_start))
        rows = []
        for item in items(page):
            if item.get('sk') == RADAR_LOCK_SK and partition == scan_key('LAST', workspace=self.scope)['pk']:
                continue
            row, refused = row_scrubbed(item)
            rows.append(Row(row, {**here, 'start': key(item, TABLE_KEY)}, {SETTINGS_REFUSED: refused} if refused else {}))
        last = last_key(page)
        return Page(rows, {**here, 'start': last} if last else done)

    def _pins_page(self, cursor: Mapping[str, Any]) -> Page:
        """The pins of the workspace's prototype pin forms (3h-S7): its pin forms one at a time from its forms
        partition (their ``FORM#pf_…`` rows, which feedback_forms exports), each one's pins from its own partition
        (``WS#{ws}#PINS#{form}``), a page of them at a time; then (``_prototype_pins_page``) those of each form a
        project's prototype row names that the forms partition no longer holds. The cursor names the form reached
        (``form``, None between forms), where the forms' walk resumes (``forms_start``), the pin after the last
        (``start``) and, once the forms are done, its ``stage``: (8.00.00, G77) the registry's (``_registry_pins_page``),
        then the prototypes'."""
        if cursor.get('stage') == PINS_FROM_PROTOTYPES:
            return self._prototype_pins_page(cursor)
        if cursor.get('stage') == PINS_FROM_REGISTRY:
            return self._registry_pins_page(cursor)
        form, forms_start = cursor.get('form'), cursor.get('forms_start')
        pin_start = cursor.get('start')
        if not isinstance(form, str):  # None between forms; any other value is refused by check_pins_cursor
            forms = self._aggregates.query('pk', pin_forms_pk(workspace=self.scope),
                                           **sort_key('begins_with(#sk, :pin)', {':pin': PIN_FORM_SK_PREFIX}),
                                           Limit=1, **start(forms_start))
            found = items(forms)
            if not found:
                return Page([], {'stage': PINS_FROM_REGISTRY, 'listed_start': None, 'form': None, 'start': None})
            form = str(found[0]['sk']).removeprefix('FORM#')
            forms_start, pin_start = key(found[0], TABLE_KEY), None
            if not is_pin_form_id(form):
                # A hand-made id that only starts like a pin form's is no pin form: skipped, as the workspace's
                # delete and an erasure skip it (jobs/workspace_delete/sweeps.py, jobs/retention/pins.py).
                return Page([], {'form': None, 'forms_start': forms_start, 'start': None})
        return self._form_pins({'form': form, 'forms_start': forms_start}, pin_start,
                               {'form': None, 'forms_start': forms_start, 'start': None})

    def _form_pins(self, here: dict[str, Any], pin_start: object, done: dict[str, Any]) -> Page:
        """One page of the pins of the form ``here`` names, from ``pin_start``; ``done`` once they are read."""
        page = self._aggregates.query('pk', pins_pk(str(here['form']), workspace=self.scope),
                                      **sort_key('begins_with(#sk, :pin)', {':pin': PIN_SK_PREFIX}),
                                      **start(pin_start))
        rows = [Row(pin_shown(item), {**here, 'start': key(item, TABLE_KEY)}) for item in items(page)]
        last = last_key(page)
        return Page(rows, {**here, 'start': last} if last else done)

    def _registry_pins_page(self, cursor: Mapping[str, Any]) -> Page:
        """(8.00.00, G77) The middle stage: the workspace's pin form registry (``WS#{ws}#PIN_FORM_IDS``) one form at a
        time, each one the forms partition no longer holds having its pins exported (one it holds was, in the first
        stage). The cursor: where the registry resumes (``listed_start``), the form reached and the pin after the
        last; at its end the prototypes' stage, told the registry was walked (``registry_done``)."""
        listed_start = cursor.get('listed_start')
        here = {'stage': PINS_FROM_REGISTRY, 'listed_start': listed_start}
        reached = self._reached_form(here, cursor)
        if reached is not None:
            return reached
        page = self._aggregates.query('pk', pin_form_ids_pk(workspace=self.scope), Limit=1, **start(listed_start))
        found = items(page)
        if not found:
            return Page([], {'stage': PINS_FROM_PROTOTYPES, 'walk': {}, 'forms': [], 'form': None, 'start': None,
                             'registry_done': True})
        listed = str(found[0]['sk'])
        after = {**here, 'listed_start': key(found[0], TABLE_KEY), 'form': None, 'start': None}
        if not is_pin_form_id(listed) or self._holds(form_key(listed, workspace=self.scope)):
            return Page([], after)
        return Page([], {**after, 'form': listed})

    def _reached_form(self, here: dict[str, Any], cursor: Mapping[str, Any]) -> Page | None:
        """The next page of the pins of the form the cursor reached (its ``form`` and ``start``), None when it reached
        none (either pin stage's)."""
        form = cursor.get('form')
        if not isinstance(form, str):
            return None
        return self._form_pins({**here, 'form': form}, cursor.get('start'), {**here, 'form': None, 'start': None})

    def _holds(self, row_key: Mapping[str, Any]) -> bool:
        """Whether the workspace's voc-aggregates holds the row (one strongly consistent GetItem)."""
        return bool(self._aggregates.get_item(row_key, ConsistentRead=True).get('Item'))

    def _prototype_pins_page(self, cursor: Mapping[str, Any]) -> Page:
        """One step of the second stage (VBF-4): the forms page's delete removes a pin form's row and keeps its pins,
        so a form a live project's prototype row names (``ProjectSource.prototype_forms``) whose row the forms
        partition no longer holds has its pins exported here; one it still holds was exported by the first stage.
        Each page's forms are named once; a form two pages name (not one the code makes: each prototype has its own
        document and so its own form), or one the forms page deletes between the two stages, is exported twice.
        The cursor: the project walk's (``walk``, None once done), the forms still to do of its last step
        (``forms``), the form reached (``form``) and the pin after the last (``start``)."""
        walk, forms = cursor.get('walk'), [str(each) for each in cursor.get('forms') or []]
        registry_done = cursor.get('registry_done') is True
        here = {'stage': PINS_FROM_PROTOTYPES, 'walk': walk, 'forms': forms,
                **({'registry_done': True} if registry_done else {})}
        reached = self._reached_form(here, cursor)
        if reached is not None:
            return reached
        if forms:
            # Exported already: a form the forms partition holds, and (G77) one the registry stage walked.
            done = (self._holds(form_key(forms[0], workspace=self.scope))
                    or (registry_done and self._holds(pin_form_ids_key(forms[0], workspace=self.scope))))
            return Page([], {**here, 'forms': forms[1:], 'form': None if done else forms[0], 'start': None})
        if walk is None:
            return Page([], None)
        named, following = self.projects.prototype_forms(walk)
        return Page([], {**here, 'walk': following, 'forms': sorted(set(named)), 'form': None, 'start': None})

    # ── The counts check ────────────────────────────────────────────────────────────────────────────────────

    def daily_total(self) -> int:
        """The sum of the workspace's ``daily_total`` counters (``WS#{ws}#METRIC#daily_total``, every day): each day's
        ``count`` and its micro-feedback items (``APP_FEEDBACK_SENTINEL_FIELD``, 7.66.00), which the export holds too,
        though no metric counts them."""
        rows = self._aggregates.iter_query('pk', metric_partition(self.scope, DAILY_TOTAL_PK))
        return sum(as_count(row.get('count')) + as_count(row.get(APP_FEEDBACK_SENTINEL_FIELD)) for row in rows)


def _erasure_jobs(scope: WorkspaceScope) -> tuple[str, str | None, dict[str, str]]:
    return erasure_job_pk(scope), 'begins_with(#sk, :prefix)', {':prefix': ERASURE_JOB_PREFIX}


#: An aggregates entity: its partition, and the sort condition and values that keep its own rows (a lock row out).
_AGGREGATE_PARTITIONS: Final = {
    'plugin_configs': lambda scope: (plugin_config_pk(scope), None, {}),
    'plugin_config_history': lambda scope: (plugin_config_history_pk(scope), None, {}),
    'feedback_forms': lambda scope: (scope.key(FEEDBACK_FORM_PK), None, {}),
    # The forms' tagged test responses (7.55.00's AI review: their own partition beside the forms one).
    'feedback_form_tests': lambda scope: (scope.key(TEST_RESPONSES_PK), None, {}),
    'erasure_jobs': _erasure_jobs,
}
#: A control-plane entity: its partition (``control_query``), sort condition and values.
_CONTROL_PARTITIONS: Final = {
    'workspace': ('meta', '#sk = :meta', {':meta': 'META'}),
    'members': ('meta', 'begins_with(#sk, :member)', {':member': 'MEMBER#'}),
    'audit': ('audit', None, {}),
}


def _bytes(value: object) -> str:
    """A binary attribute as base64 text (json cannot carry bytes)."""
    raw = getattr(value, 'value', value)
    if isinstance(raw, bytes | bytearray):
        return base64.b64encode(bytes(raw)).decode('ascii')
    raise TypeError(f'not exportable: {type(value).__name__}')


def encode_row(item: Mapping[str, Any]) -> bytes:
    """One JSONL line: the row as stored (numbers as numbers, sets as sorted lists, binary as base64), keys sorted."""
    return (json.dumps(plain(item), ensure_ascii=False, sort_keys=True, separators=(',', ':'), default=_bytes)
            + '\n').encode('utf-8')


def _conversations_section(people: int | None) -> dict[str, Any]:
    """The manifest's ``conversations``: how many people have any (a finished count: the phase ends only once it is
    done), or that they were not counted (``counted`` False, ``people`` null)."""
    if people is None:
        return {'counted': False, 'people': None, 'note': CONVERSATIONS_NOT_COUNTED}
    return {'counted': True, 'people': people, 'note': CONVERSATIONS_NOTE}


def _named(counts: Mapping[str, int], prefix: str) -> dict[str, int]:
    """The counts named ``{prefix}{name}``, by name."""
    return {name.removeprefix(prefix): int(count) for name, count in sorted(counts.items()) if name.startswith(prefix)}


def _projects_section(counts: Mapping[str, int], *, exported: bool) -> dict[str, Any]:
    """The manifest's ``projects``: the registry's live projects, the deleted and malformed ids skipped, the review
    links skipped because their project is not a live one or their row is gone (removed by its ``ttl``; a link past
    its expiry whose row is still there is exported, its ``expires_at`` saying so), each attribute left out because
    project_fields.py classifies it neither way (``unclassified_fields``: how many rows held it), and where the
    product documents are; or, for a run resumed past the project entities, that they are not in this export."""
    return {'exported': exported, 'note': PROJECTS_NOTE if exported else PROJECTS_NOT_RUN,
            'live': int(counts.get('projects_live', 0)),
            'deleted_skipped': int(counts.get('projects_deleted', 0)),
            'malformed_skipped': int(counts.get('projects_malformed', 0)),
            'review_links_skipped': int(counts.get('review_links_skipped', 0)),
            'review_links_expired': int(counts.get('review_links_expired', 0)),
            'unclassified_fields': _named(counts, UNCLASSIFIED),
            'deleted_during_export': _named(counts, DELETED_DURING),
            'secret_named_fields_refused': int(counts.get(REFUSED, 0)),
            'product_documents': PRODUCT_DOCUMENTS_NOTE}


def _entity_files(entity: str, files: Mapping[str, list[str]], counts: Mapping[str, int]) -> list[str]:
    """An entity's files in the manifest: its JSONL files; for the engineering objects, copied whole and not as rows
    (3g3-c part 4), their folder, ``engineering_objects/``, once any is in the zip."""
    if entity == ENGINEERING_OBJECTS and int(counts.get(entity, 0)):
        return [f'{ENGINEERING_OBJECTS}/']
    return list(files.get(entity, []))


def _plans_section(counts: Mapping[str, int]) -> dict[str, Any]:
    """The manifest's ``plans``: its note and the registry rows naming another workspace's plan or none.
    ``backfill_pending`` stays for the format's readers, always False since 8.00.00 (G113): an export made before the
    plans backfill's mark stops instead (refusals.py ``PLANS_BACKFILL_PENDING``), so a finished one misses no plan."""
    return {'note': PLANS_NOTE, 'not_this_workspaces': int(counts.get(PLANS_NOT_THIS, 0)), 'backfill_pending': False}


def manifest(*, export_id: str, scope: WorkspaceScope, workspace: Mapping[str, Any], created_at: str,
             completed_at: str, files: Mapping[str, list[str]], counts: Mapping[str, int],
             daily_total: int, objects: Mapping[str, Any], memory_left_out: Mapping[str, tuple[int, bool]],
             conversations: int | None, memory_exported: bool = True, projects_exported: bool = True,
             pins_exported: bool = True, engineering: Mapping[str, Any] | None = None,
             settings_exported: bool = True, engagement_exported: bool = True) -> bytes:
    """``manifest.json``: every entity with its files and count, the counts check against the workspace's
    ``daily_total`` counters, what is not per workspace (``not_per_workspace``, empty since every family moved), not
    exported or excluded, the workspace's objects
    (``objects``: jobs/workspace_export/objects.py ``manifest_section``), and the memory left out (``memory_left_out``:
    ``{what: (count, complete)}``, counted by jobs/workspace_export/memory.py; ``complete`` is always true once
    counted, since the phase ends only when its counts are done). ``memory_exported`` False (a run
    resumed from an earlier release's checkpoint past the memory entities) lists ``memory`` as not exported.
    ``conversations``: how many people have any (jobs/workspace_export/conversations.py), None for a run resumed
    from an earlier release's checkpoint past their count (the section then says they were not counted).
    ``projects_exported`` False (a run resumed from a checkpoint of an earlier release past the project entities)
    lists ``projects`` as not exported; the ``projects`` section counts the projects (``_projects_section``).
    ``pins_exported`` False (the same, past the entities: the pins are the last before the engineering ones) lists
    ``prototype_pins`` as not exported, and its section says so. ``engineering``: ``{exported, note}``, and when
    exported its ``objects`` (engineering.py ``EngineeringSource``, ``objects_section``: whether the engineering
    scope's data is in it, and why not); none given,
    it is not (no engineering agents). ``settings_exported`` False (7.614.00: a run resumed past the entities from
    an earlier release's checkpoint) lists ``settings`` as not exported, and its section says so.
    ``engagement_exported`` False (8.00.00, the same) lists ``participants`` and ``prioritization`` as not exported,
    and their sections say so."""
    feedback = int(counts.get('feedback', 0))
    not_exported = dict(NOT_EXPORTED)
    if not memory_exported:
        not_exported['memory'] = MEMORY_NOT_RUN
    if not projects_exported:
        not_exported['projects'] = PROJECTS_NOT_RUN
    if not pins_exported:
        not_exported['prototype_pins'] = PINS_NOT_RUN
    if not settings_exported:
        not_exported['settings'] = not_exported['radar'] = SETTINGS_NOT_RUN
    if not engagement_exported:
        not_exported['participants'] = not_exported['prioritization'] = ENGAGEMENT_NOT_RUN
    document = {
        'format': 'voc-workspace-export',
        'version': 1,
        'export_id': export_id,
        'workspace': {'id': scope.ws, 'name': workspace.get('name'), 'slug': workspace.get('slug')},
        'created_at': created_at,
        'completed_at': completed_at,
        'entities': {entity: {'files': _entity_files(entity, files, counts), 'count': int(counts.get(entity, 0))}
                     for entity in ENTITIES},
        'counts_check': {
            'feedback': feedback, 'daily_total': daily_total, 'matches': feedback == daily_total,
            'note': ('The feedback exported, against the sum of the daily_total counters. A difference means items '
                     'without a date, counters that expired, or items that arrived while the export ran.'),
        },
        'memory': {
            'note': MEMORY_NOTE if memory_exported else MEMORY_NOT_RUN,
            'not_exported': {what: {'count': count, 'complete': complete, 'approximate': True}
                             for what, (count, complete) in memory_left_out.items()},
        },
        'conversations': _conversations_section(conversations),
        'projects': _projects_section(counts, exported=projects_exported),
        'agents': {'note': AGENTS_NOTE, 'registry_rows_skipped': int(counts.get(AGENT_REGISTRY_SKIPPED, 0)),
                   'runs_not_exported': 0},
        'plans': _plans_section(counts),
        'prototype_pins': {'note': PINS_NOTE if pins_exported else PINS_NOT_RUN},
        'settings': {'note': SETTINGS_NOTE if settings_exported else SETTINGS_NOT_RUN,
                     'secret_named_fields_refused': int(counts.get(SETTINGS_REFUSED, 0)),
                     'radar_partitions_outside_skipped': int(counts.get(RADAR_OUTSIDE, 0))},
        'participants': {'note': PARTICIPANTS_NOTE if engagement_exported else ENGAGEMENT_NOT_RUN,
                         'rows_skipped': int(counts.get(PARTICIPANTS_SKIPPED, 0)),
                         'index_rows_skipped': int(counts.get(PARTICIPANTS_NOT_LISTED, 0))},
        'prioritization': {'note': PRIORITIZATION_NOTE if engagement_exported else ENGAGEMENT_NOT_RUN,
                           'rows_skipped': int(counts.get(PRIORITIZATION_SKIPPED, 0))},
        'engineering': dict(engineering) if engineering is not None else {'exported': False,
                                                                           'note': ENGINEERING_NOT_DEPLOYED},
        # (Kept for the format's readers: nothing of a workspace is left to a later phase since 7.614.00.)
        'not_per_workspace': {},
        'not_exported': not_exported,
        'excluded': dict(EXCLUDED),
        'objects': dict(objects),
    }
    return (json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8')

"""Every key family of a workspace the code builds (shared/ws_repo.py's builders; each ``scope.key(<part>, …)`` outside
it, by its first part; each workspace settings kind; each function that calls shared/scoped_keys.py ``scoped_pk``),
and the sweep of jobs/workspace_delete/sweeps.py that deletes it, or why it stays (``KEPT: ``), expires (``TTL: ``),
waits for a reserved entry of sweeps.py (``RESERVED: ``) or is not reached yet (``GAP: ``, a gap written
down, TENETS.md D5's, whose count only shrinks). test_registry.py holds it to the code both ways; test_families.py
seeds one row of each family a sweep or KEPT names and checks the delete removes it, or keeps it."""
from typing import Final

from jobs.workspace_delete.sweeps import WORK_PARTITION, WORKSPACE_SETTINGS_KINDS
from shared.enrichment_pending import REGISTRY_PARTITION as ENRICH_PENDING
from shared.form_test_responses import TEST_RESPONSES_PK
from shared.import_runs import LIST_PK
from shared.manual_import_jobs import MANUAL_IMPORT_JOBS_PK
from shared.onboarding import FEEDBACK_FORM_PK
from shared.ws_repo import SENDER_DIRECTORY, WATERMARK_DIRECTORY

FAMILIES: Final = {
    'feedback_key': 'feedback', 'SOURCE': 'feedback',
    'date_pk': 'feedback', 'category_pk': 'feedback', 'urgency_pk': 'feedback', 'feedback_id_pk': 'feedback',
    'channel_pk': 'feedback',  # index partitions of the feedback items: they go with the items
    'review_date_pk': 'feedback',  # (8.00.00) gsi6's, the day a review was written: it goes with the items too
    'metric_pk': 'counters', 'metric_type': 'counters',
    'COUNTERS': 'counters',  # (7.616.00) the counters index's partition, ws_counter: it goes with the rows
    'source_run_pk': 'source_runs', 'scraper_run_pk': 'scraper_runs',
    # A plugin's scheduled runs in the workspace (8.00.00, WS#{ws}#SCHEDULED_RUN#{plugin}): swept with its run rows.
    'scheduled_run_pk': 'source_runs',
    'FAILURES': 'failures', 'CIRCUIT': 'circuits', 'LOGS': 'logs',
    'erasure_job_pk': 'erasure_jobs', 'reprocess_job_pk': 'reprocess_jobs', 'export_job_pk': 'exports',
    # What the workspace's web_reviews runs learned of each site (WS#{ws}#WEB_REVIEWS#METHODS, 7.44.00).
    'WEB_REVIEWS': 'web_review_methods',
    # The registry of its reviews stored pending on a Bedrock outage (WS#{ws}#ENRICH_PENDING, 8.00.00 G177,
    # shared/enrichment_pending.py): keys, sources, dates and causes, no content.
    ENRICH_PENDING: 'enrichment_pending',
    # The workspace's prioritization board (3h-S3c, WS#{ws}#PRIORITIZATION): its partition's builder in the projects API
    # and the scoring setup's reader and writer (shared/prioritization_axes.py); voc-retention's walk of it for an
    # erasure's ballots (jobs/retention/board_ballots.py, 7.170.00).
    '_board_pk': 'board', 'read_config': 'board', 'write_config': 'board', '_board_page': 'board',
    # (8.00.00) its partition by its one constant (shared/prioritization_keys.py PRIORITIZATION_PK), as the export
    # and the hard delete spell it.
    'PRIORITIZATION': 'board',
    # (8.00.00, G164) its ballots' own partition (WS#{ws}#PRIORITIZATION_BALLOTS): its builder
    # (shared/prioritization_ballots.py ``ballots_pk``), which every reader and writer (the export, the erasure's
    # ballots) calls; the hard delete spells the constant in its sweep table, which the walk does not read as a builder.
    'ballots_pk': 'board',
    # Its room votes (7.301.00, shared/voting_session_close.py): the sessions and the rows' open-vote pointers, and a
    # project's rows read to close their votes.
    'session_key': 'board', 'open_row_session_key': 'board', 'project_row_ids': 'board',
    'memory_company_pk': 'memory', 'memory_status_pk': 'memory', 'memory_cursor_pk': 'memory',
    'memory_import_pk': 'memory', 'memory_event_pk': 'memory',
    # shared/memory_store.py's own spellings of the same partitions (through scoped_pk).
    'company_pk': 'memory', 'scope_pk': 'memory', 'status_partition': 'memory', 'append_event': 'memory',
    'cursor_key': 'memory', 'import_key': 'memory',
    'plugin_config_pk': 'plugin_configs', 'plugin_config_key': 'plugin_configs',
    'plugin_config_history_pk': 'plugin_configs', 'plugin_config_history_key': 'plugin_configs',
    # (the PR #606 review, cdk-08) the Radar brand guard's own partition, swept with the config lists
    'radar_brand_guard_pk': 'plugin_configs',
    FEEDBACK_FORM_PK: 'feedback_forms', TEST_RESPONSES_PK: 'feedback_forms', 'pin_forms_pk': 'feedback_forms',
    'pins_pk': 'prototype_pins', LIST_PK: 'import_runs',
    # (8.00.00, G77) the pin form registry (WS#{ws}#PIN_FORM_IDS, shared/prototype_pins.py ``list_pin_form``): last of
    # the pins' family.
    'pin_form_ids_pk': 'prototype_pins',
    # Its paste parse jobs (WS#{ws}#MANUAL_IMPORT / JOB#{job}, 8.00.00 G7, shared/manual_import_jobs.py): the pasted
    # text, swept rather than left to its hour's ttl.
    MANUAL_IMPORT_JOBS_PK: 'manual_import_jobs',
    'watermark_key': 'watermarks', 'watermark_directory_key': 'watermarks', WATERMARK_DIRECTORY: 'watermarks',
    # (8.00.00, G164) The per-sender counter rows' own listing, apart from every other watermark's: the same sweep.
    'sender_directory_row_key': 'watermarks', SENDER_DIRECTORY: 'watermarks',
    'delete_work_pk': WORK_PARTITION,
    's3_key': 'objects', 's3_prefix': 'objects', 'exports_prefix': 'objects',
    'control_partition': 'control_rows',
    # voc-radar: the workspace's Radar settings (shared/radar_keys.py, config, brands and version).
    'SETTINGS#radar': 'radar',
    # A workspace's settings rows (WS#{ws}#SETTINGS#{kind}, shared/workspace_settings.py), by kind: test_registry.py
    # finds each kind from the settings builders' call sites, and sweeps.py lists the same kinds.
    **{f'SETTINGS#{kind}': 'settings' for kind in WORKSPACE_SETTINGS_KINDS},
    # The workspace's daily cost rows (WS#{ws}#COST, shared/platform_costs.py), swept with its settings.
    'COST': 'settings',
    # The workspace's leadership view rollup items (WS#{ws}#ADOPTION#ROLLUP, shared/adoption.py, 7.70.00), the same.
    'ADOPTION': 'settings',
    # The daily aggregates reconciliation's result rows (WS#{ws}#AGGREGATES_CHECK, 8.00.00, shared/aggregates_check.py),
    # the same.
    'AGGREGATES_CHECK': 'settings',
    # Its members' morning briefs, org layers, subscriber rows and brief preferences (WS#{ws}#BRIEF, 8.00.00,
    # shared/briefing_store.py), swept with its settings.
    'BRIEF': 'settings',
    # Their citation index (WS#{ws}#BRIEFCITE, 8.00.00 W7b, shared/briefing_citations.py), the same.
    'BRIEFCITE': 'settings',
    # Its conversations' and memories' citation index (WS#{ws}#CONVCITE, WS#{ws}#MEMCITE, 8.00.00 W7b item 6,
    # shared/review_citations.py), the same.
    'CONVCITE': 'settings',
    'MEMCITE': 'settings',
    # Its members' agent decision email opt-ins and send guards (WS#{ws}#AGENTMAIL, 8.00.00 G258,
    # shared/agent_decision_mail.py), the same.
    'AGENTMAIL': 'settings',
    # The review-date backfill's mark (WS#{ws}#REVIEW_INDEX / MARK, 8.00.00, shared/review_date_index.py), the same:
    # by its builder's name, since its part's constant name (MARK_PARTITION) is shared/migration_mark.py's too.
    'mark_key': 'settings',
    # A member's category access in the workspace (WS#{ws}#CATEGORY_ACCESS / USER#{sub}, 7.456.00).
    'access_key': 'category_access',
    # A member's own objectives in the workspace (WS#{ws}#USERCTX#{sub}) and the list of who saved some.
    'my_context_key': 'user_contexts', 'user_context_owners_pk': 'user_contexts',
    'workspace_tombstone_key': 'KEPT: a tombstone of each deleted item and memory, for good (TENETS.md D4, D5)',
    'message_idempotency_key': ('TTL: voc-idempotency WS#{ws}#{source}:{id} claims hold no content and expire within '
                                'two days; not listable without a Scan'),
    # voc-conversations' WS#{ws}#CONVERSANTS (7.19.00) and each owner's WS#{ws}#USER#{sub} there (an owner list).
    'conversants_pk': 'conversations', 'USER': 'conversations',
    # (8.00.00, decision #4) an assistant conversation's WS#{ws}#assistant, the partition of the per-scope index
    # gsi2-by-scope-kind-updated-at (shared/conversations.py scope_kind): it goes with the conversation.
    'assistant': 'conversations',
    # A workspace's projects (7.26.00, 7.27.00, shared/project_keys.py): the registry WS#{ws}#PROJECT_IDS, each
    # project's partition and its document versions, and the index partitions of its rows (its META's by-type, its
    # jobs' by-status), which go with the rows.
    'PROJECT_IDS': 'projects', 'project_pk': 'projects', 'version_partition_key': 'projects',
    'project_type_pk': 'projects', 'job_status_pk': 'projects',
    # A project's series' comment partitions (7.37.00, shared/project_keys.py comments_pk: its threads and its review
    # link's pointer), each listed in the project's own partition (comment_series_key), which the projects entry's
    # comments child reads first.
    'comments_pk': 'projects',
    # A workspace's review links (7.37.00): the registry WS#{ws}#DOCSHARE_IDS and each link's own row
    # (review_link_key); their deployment-wide routing rows are the layer's (shared/ws_repo.py route_share_id).
    'DOCSHARE_IDS': 'docshares', 'review_link_key': 'docshares',
    'reviewer_rate_pk': ("TTL: voc-projects WS#{ws}#DCRATE#{share}#{digest} counters hold a count only and expire two "
                         "days after their day (a reviewer's writes on a workspace's link, since 3h-S5)"),
    # A product proposal accept's audit row in a workspace (7.106.00, shared/product_proposals.py audit_pk), written in
    # the accept's own transaction: ids only, kept as the deployment's AUDIT#product_context rows are.
    'audit_pk': ('KEPT: voc-projects WS#{ws}#AUDIT#product_context audit rows of accepted product fields hold ids only '
                 '(the project, the proposal, the field names, the actor, the model id), for good, as the '
                 "deployment's do"),
    # A change of a workspace's default PII policy (7.122.00, api/settings_handler.py _audit_row), written in the save's
    # own transaction: the two policies and the actor's {sub, kind}, never an email.
    '_audit_row': ("KEPT: voc-aggregates WS#{ws}#AUDIT#source_default audit rows of a workspace's default PII policy "
                   "hold the policies, the actor's id and the time only, for good, as the deployment's "
                   'AUDIT#source_default rows do (TENETS.md D4)'),
    # The Product tab's counters in voc-aggregates (7.106.00, 3h-S3b, shared/product_sources.py and
    # shared/product_proposals.py): a count only each, kept two days (shared/aws.py count_once's ttl).
    'link_reads_key': ('TTL: voc-aggregates WS#{ws}#PRODUCTURL#PROJECT#{id}#{day} counters hold a count only and '
                       'expire two days after their day'),
    # (A person's own counters, PRODUCTURL#USER#… and PRODUCTFILE#USER#…, are deployment-wide since 8.00.00, G17: one
    # cap a person across every workspace, no family of a workspace.)
    # The optional daily token cap's counts (8.00.00, G34, shared/workspace_token_cap.py, -c workspaceDailyTokens).
    'token_day_pk': ('TTL: voc-aggregates WS#{ws}#TOKENS / {day} counters hold a token count only and expire three '
                     'days after their day'),
    'extract_counter_keys': ('TTL: voc-aggregates WS#{ws}#PRODUCTX#PROJECT#… counters hold a count or the last extract\'s '
                             'time only and expire two days after they were written (an extract started in a '
                             'workspace counts them there, since 3h-S8)'),
    # A workspace's people and lists in voc-participants (7.31.00, shared/participants_keys.py): every LIST#, PERSON#
    # and EMAIL# partition and the gsi1 LISTS and PEOPLE partitions (participants_partition), found through the
    # workspace's index WS#{ws}#PARTICIPANTS. A project's links to them are in its own partition (projects, above).
    'participants_partition': 'participants', 'PARTICIPANTS': 'participants',
    # Its engagement settings and its boards' audience (7.448.00, working, shared/participants_settings.py): the one
    # partition WS#{ws}#SETTINGS in voc-participants, built from the scope's own key (the trigger bundle imports no
    # workspace module), deleted by its own sweep after the people.
    'SETTINGS': 'participant_settings',
    # The workspace's Documents Library (7.62.00, shared/library_keys.py): its items, slug guards and count, and each
    # item's passages (listed by its item row).
    'library_pk': 'library', 'chunks_pk': 'library',
    # The workspace's agents and workflows in voc-agents (7.80.00, shared/ws_repo.py): each agent's partition (its
    # META, history and runs), each workflow's (its CURRENT row and revisions) and a run's journal, every one listed in
    # the registry WS#{ws}#AGENT_REGISTRY, the registry last. The listing index's partitions (agents_index_pk, the
    # agents, workflows and active runs listings) are no rows of their own: they go with their base rows (an agent's
    # META, a workflow's CURRENT, an active run), as a project's by-type index goes with its META.
    'agent_pk': 'agents', 'workflow_pk': 'agents', 'agent_run_pk': 'agents', 'agents_index_pk': 'agents',
    'agent_registry_pk': 'agents',
    # (8.00.00, review cdk-08 #2) The workspace's assistant plans (shared/plans_store.py ``PlanAt``): each plan's own
    # partition (META, steps, journal), listed in the agents registry with its create; the plans entry deletes them,
    # and a plan approved there before 8.00.00 at PLAN#{id} too. Their listing index partitions (a person's live and
    # hidden plans in the workspace) are no rows of their own: they go with each plan's META.
    'plan_pk': 'plans', 'plans_listing_pk': 'plans',
    # The engineering agents' settings of a workspace (3g3-c, shared/engineering_settings_rows.py): the hard cap's and
    # the setup guide's partitions with their history, each listed in the registry in its save's transaction.
    'engineering_settings_pk': 'agents',
    # (8.00.00, the owner's decision #14) The workspace's engineering audit in voc-agents (WS#{ws}#AUDIT#engineering,
    # shared/engineering_settings_view.py engineering_audit_pk): the Agents API's record of each engineering write (who,
    # what, when, the ids it named, never what was written), in an audit partition the audit-row guard covers.
    'engineering_audit_pk': ("KEPT: voc-agents WS#{ws}#AUDIT#engineering audit rows of the engineering writes hold "
                             "ids, the actor's id, the kind and the time only, for good, as the deployment's "
                             'AUDIT#engineering rows do (TENETS.md D4)'),
    # (8.00.00, stream A3) Its engineering settings' history written since, in an audit partition of its own
    # (WS#{ws}#AUDIT#engineering#settings#{which}, shared/ws_repo.py engineering_settings_history_pk), which the
    # audit-row guard covers and no registry lists; the history written before it goes with the settings partition.
    'engineering_settings_history_pk': ('KEPT: voc-agents WS#{ws}#AUDIT#engineering#settings#{which} history rows of '
                                        'the engineering settings (what changed, who and when), for good, as every '
                                        'audit partition of a workspace (TENETS.md D4)'),
    # (8.00.00, stream A4) Its agents' pause and resume history written since, in an audit partition of each agent's
    # (WS#{ws}#AUDIT#agent#{id}, shared/ws_repo.py agent_history_pk), which the audit-row guard covers and no registry
    # lists; the history written before it goes with the agent's partition.
    'agent_history_pk': ('KEPT: voc-agents WS#{ws}#AUDIT#agent#{id} pause and resume history rows (the event, the '
                         "person's id, when and through what), for good, as every audit partition of a workspace "
                         '(TENETS.md D4)'),
    # A member's assists outside a project in voc-jobs (7.29.00, shared/assist_jobs.py owner_pk; no route writes one
    # yet): their rows hold the assist's input and answer for a day.
    'owner_pk': ('TTL: voc-jobs WS#{ws}#ASSIST#{sub} assist rows expire a day after they start (ASSIST_JOB_TTL); '
                 'no route writes one yet'),
    # voc-radar's rows in a workspace (shared/radar_keys.py, shared/radar_store.py, shared/radar_releases.py): its
    # settings and scan rows, and every per-brand partition its owner list WS#{ws}#RADAR_OWNED names (each writer
    # names its partitions there first), deleted by the radar sweep, the list last.
    'scoped_key': 'radar', 'daily_rows': 'radar', 'item_partitions': 'radar', 'RADAR_OWNED': 'radar',
    'brand_state_key': 'radar', 'release_pk': 'radar', 'scan_key': 'radar',
    # A workspace review's month, marker and counters (shared/radar_store.py, since R1): each named in the owner list
    # before the review is written (`_name_partitions`), so the radar sweep reaches them.
    'radar_item': 'radar', '_scoped_marker': 'radar', '_transaction': 'radar',
    # Its content marker (RADARTEXT#{brand}, 8.00.00 G227, shared/radar_store.py content_key), named in the owner list
    # in the review's own write.
    'content_key': 'radar',
    # The same review's marker as voc-retention deletes it (shared/retention.py, R2).
    'delete_radar_item': 'radar',
    # voc-feature-requests' rows in a workspace (shared/feature_boards_store.py, shared/feature_requests_store.py): each
    # board and its slug's guard, the seed marker, and each request's partition (META, +1s, kept enrichments), found
    # through the boards' and the requests' listings (gsi1 WS#{ws}#BOARDS, WS#{ws}#FRS).
    'board_key': 'feedback_boards', 'slug_key': 'feedback_boards', 'seeded_marker_key': 'feedback_boards',
    'boards_partition': 'feedback_boards', 'request_pk': 'feedback_boards', 'requests_partition': 'feedback_boards',
    'rate_key': ('TTL: voc-feature-requests WS#{ws}#RATE#{board}#{poster}#{day} counters (an anyone board\'s daily '
                 'limits, no content: a hash of the poster\'s address) expire two days after they start '
                 '(feature_boards_limits.py RATE_TTL_SECONDS)'),
}
#: The most ``GAP: `` entries there may be: lower it when a gap closes, never raise it.
MAX_GAPS: Final = 0

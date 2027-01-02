"""
DynamoDB GSI names — Python single source of truth (issue #213).

The indexes themselves are defined in lib/stacks/core-stack.ts; these
constants mirror them so handlers never hardcode index-name literals. A
guard test (lambda/shared/test/test_indexes.py) parses the CDK stack and
asserts SET EQUALITY with every ``*_INDEX`` constant below, so a rename or addition on
either side fails CI instead of the live API — the failure mode behind
issue #140, where a handler queried a never-existing 'feedback-id-index'.

The streaming Lambda has its own TypeScript mirror
(lambda/stream/src/indexes.ts) with the same guard.
"""
from typing import Final

# Key attributes every pk/sk table spells alike (read projections, positions)
#: A keys-only read of a pk/sk table: a Query's or a Scan's projection (``**KEYS_ONLY_READ``).
KEYS_ONLY_READ: Final = {'ProjectionExpression': '#pk, #sk', 'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk'}}
#: The same keys-only read under the aliases ``#rk`` / ``#rs``, for a read whose own expressions name ``#pk``.
REGISTRY_KEYS_READ: Final = {'ProjectionExpression': '#rk, #rs', 'ExpressionAttributeNames': {'#rk': 'pk', '#rs': 'sk'}}
#: A pk/sk table's key attributes.
TABLE_KEY: Final = ('pk', 'sk')
#: A pk/sk table's key and its gsi1's, in that order (a gsi1 row's position, a listing's keys-only projection).
GSI1_ROW_KEYS: Final = ('pk', 'sk', 'gsi1pk', 'gsi1sk')

# voc-feedback table
FEEDBACK_BY_DATE_INDEX = 'gsi1-by-date'
# A review's position in gsi1-by-date: the table's key and the index's, what a Query's ExclusiveStartKey names
# (the reprocess day walk's cursor, shared/reprocess_slices.py; the workspace export's, jobs/workspace_export).
FEEDBACK_BY_DATE_POSITION = GSI1_ROW_KEYS
# A gsi1 Query's LastEvaluatedKey on a pk/sk table, as a set (the memories' company page, shared/memory_store.py; the
# asks' listing at erasure, jobs/retention/participants.py).
GSI1_PAGE_KEYS = frozenset({'pk', 'sk', 'gsi1pk', 'gsi1sk'})
FEEDBACK_BY_CATEGORY_INDEX = 'gsi2-by-category'
FEEDBACK_BY_URGENCY_INDEX = 'gsi3-by-urgency'
# gsi4pk (FEEDBACK#{id}, or WS#{ws}#FEEDBACK#{id} in a workspace)
FEEDBACK_BY_ID_INDEX = 'gsi4-by-feedback-id'
# A review's position in gsi4-by-feedback-id (no sort key): the table's key and the index's (a workspace erasure's
# keys-only read by source id, jobs/retention/item_walk.py).
FEEDBACK_BY_ID_POSITION = ('pk', 'sk', 'gsi4pk')
# gsi5pk (CHANNEL#{channel}, or WS#{ws}#CHANNEL#{channel}) + gsi1sk, slim projection (shared/channel_index.py)
FEEDBACK_BY_CHANNEL_INDEX = 'gsi5-by-channel'
# (8.00.00) gsi6pk (RDATE#{day the review was written}, or WS#{ws}#RDATE#{day}) + gsi6sk, keys only: a review-date
# window's keys (shared/review_date_index.py)
FEEDBACK_BY_REVIEW_DATE_INDEX = 'gsi6-by-review-date'
#: Every index key a feedback item can carry (the six indexes above): a re-keyed original keeps none
#: (shared/feedback_rekey.py), a Radar review drops them (voc-radar has no index, shared/radar_store.py).
FEEDBACK_INDEX_KEYS: Final = ('gsi1pk', 'gsi1sk', 'gsi2pk', 'gsi2sk', 'gsi3pk', 'gsi3sk', 'gsi4pk', 'gsi5pk', 'gsi6pk',
                              'gsi6sk')

# voc-aggregates table
AGGREGATES_BY_METRIC_TYPE_INDEX = 'gsi1-by-metric-type'
# (7.616.00, P3-3) A workspace's every counter row, keys only: ``ws_counter`` = ``WS#{ws}#COUNTERS``, sorted by ``pk``
# (shared/metric_keys.py ``WORKSPACE_COUNTER_ATTRIBUTE``), the workspace's delete's one complete listing of them.
AGGREGATES_BY_WORKSPACE_COUNTER_INDEX = 'gsi2-by-workspace-counter'

# voc-workspaces table: (8.00.00, W7b) the platform's listing (``WORKSPACES``) sorted by ``workspace_id``, keys and
# ``created_at`` (jobs/retention/workspaces.py: a walk a rename cannot move a workspace across)
WORKSPACES_LISTING_BY_ID_INDEX = 'gsi1-listing-by-id'

# voc-projects table
PROJECTS_BY_TYPE_INDEX = 'gsi1-by-type'

# voc-memory table (gsi1pk MEMSTATUS#{scope}#{status}, gsi1sk last touched)
MEMORY_BY_STATUS_INDEX = 'gsi1-by-memory-status'

# voc-agents table (gsi1pk AGENTS | WORKFLOWS | RUNS_ACTIVE)
AGENTS_LISTING_INDEX = 'gsi1-by-agents-listing'

# voc-participants table (gsi1pk PEOPLE | LISTS | ASKS; one index serves every listing)
PARTICIPANTS_LISTING_INDEX = 'gsi1'

# voc-feature-requests table (gsi1pk FRS, gsi1sk {created_at}#{request_id})
FEATURE_REQUESTS_LISTING_INDEX = 'gsi1'

# voc-conversations table (kind + updated_at, both written by every conversation writer;
# the memory scanner's window read, memory/scanner/handler.py)
CONVERSATIONS_BY_KIND_INDEX = 'gsi1-by-kind-updated-at'
# (8.00.00, decision #4) scope_kind (``assistant`` / ``WS#{ws}#assistant``, shared/conversations.py) + updated_at, keys
# only: one scope's assistant conversations, the leadership view's daily count (jobs/adoption_rollup/handler.py)
CONVERSATIONS_BY_SCOPE_KIND_INDEX = 'gsi2-by-scope-kind-updated-at'

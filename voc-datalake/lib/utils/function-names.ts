/**
 * Base physical names of the Lambdas one stack addresses in ANOTHER stack by
 * deterministic name rather than by construct reference.
 *
 * VocProcessingStack deploys before VocApiStack, yet its agent conductor and
 * persona panel call the Projects and Memory APIs (synthetic API Gateway
 * events acting as the agent principal). A construct reference would make
 * Processing depend on Api — a cycle — so both stacks build the same name from
 * these constants through their own prefix-aware `uniqueName()` instead. Same
 * pattern as CATEGORY_REPROCESS_FUNCTION_BASE_NAME in the other direction.
 */
export const PROJECTS_API_FUNCTION_BASE_NAME = 'voc-projects-api';
export const MEMORY_API_FUNCTION_BASE_NAME = 'voc-memory-api';
/** aggregate_reviews reads in-scope feedback through GET /feedback (metrics_handler). */
export const METRICS_API_FUNCTION_BASE_NAME = 'voc-metrics-api';
/**
 * The retention / erasure worker (VocProcessingStack). The settings API in
 * VocApiStack starts erasure jobs by async invoke of this name (RETENTION_FUNCTION).
 */
export const RETENTION_FUNCTION_BASE_NAME = 'voc-retention';
/** Every plugin ingestor's one Powertools service (ingestion-stack.ts); alerting's plugin-secrets alarm reads it. */
export const INGESTOR_SERVICE_NAME = 'voc-ingestion';
/** The REST API's base name (api-gateway.ts, its `uniqueName`): alerting's 4XX alarm reads its metrics by it. */
export const REST_API_BASE_NAME = 'voc-analytics-api';
/**
 * The aggregates reconciliation (VocProcessingStack, lib/stacks/aggregates-check-worker.ts, 8.00.00): its daily run
 * prints `AggregatesMismatch` under this service name (the alarm's dimension, OPS_ALERTS_AGGREGATES_CHECK_SERVICE).
 */
export const AGGREGATES_CHECK_FUNCTION_BASE_NAME = 'voc-aggregates-check';
/**
 * The rebuild of a scope's counters (VocProcessingStack, the same file). The settings API in VocApiStack starts it by
 * async invoke of this name (AGGREGATES_REBUILD_FUNCTION).
 */
export const AGGREGATES_REBUILD_FUNCTION_BASE_NAME = 'voc-aggregates-rebuild';
/**
 * A workspace's export job (VocProcessingStack, lib/stacks/workspace-export-worker.ts). The workspaces API in
 * VocApiStack starts it by async invoke of this name (EXPORT_FUNCTION).
 */
export const WORKSPACE_EXPORT_FUNCTION_BASE_NAME = 'voc-workspace-export';
/**
 * A workspace's hard delete (VocProcessingStack, lib/stacks/workspace-delete-worker.ts). The workspaces API in
 * VocApiStack starts and resumes it by async invoke of this name (DELETE_FUNCTION).
 */
export const WORKSPACE_DELETE_FUNCTION_BASE_NAME = 'voc-workspace-delete';
/**
 * The Radar release scan (VocProcessingStack, docs/radar.md). The Radar API in VocApiStack
 * starts "Scan now" by async invoke of this name (RADAR_SCAN_FUNCTION).
 */
export const RADAR_SCAN_FUNCTION_BASE_NAME = 'voc-radar-scan';
/**
 * The live-website design capture (VocIngestionStack, docs/company-context.md). The settings API in
 * VocApiStack starts it for a `website` design reference by async invoke of this name
 * (DESIGN_CAPTURE_FUNCTION).
 */
export const DESIGN_CAPTURE_FUNCTION_BASE_NAME = 'voc-design-capture';
/**
 * The engineering board's function (VocProcessingStack, lib/stacks/engineering-bus.ts; with
 * the engineering agents). The Agents API in VocApiStack invokes it directly for a person's go on a run
 * (ENGINEERING_BOARD_FUNCTION): the board's own role writes it, the API's role writes no board row.
 */
export const ENGINEERING_BOARD_FUNCTION_BASE_NAME = 'voc-engineering-board';
/**
 * The engineering inbox router (VocProcessingStack, lib/stacks/engineering-bus.ts; with the engineering agents).
 * (8.00.00) The runtime invokes it by name when a Kiro models listing ended (engineering-kiro.ts; lambda/engineering/
 * runtime/handler.py ROUTER_BASE_NAME, the same name), and it tells the listing's starter (bus/notices.py).
 */
export const ENGINEERING_ROUTER_FUNCTION_BASE_NAME = 'voc-engineering-router';
/**
 * The engineering runs' start function (VocProcessingStack, lib/stacks/engineering-runtime.ts; with
 * the engineering agents): the runtime's code with a role of its own, entered at `start_handler`, which takes
 * `start_run` and refuses every other action. The Agents API in VocApiStack invokes it for
 * `POST /agents/engineering/runs`
 * (ENGINEERING_START_FUNCTION); its role may invoke this function and never voc-engineering-runtime.
 */
export const ENGINEERING_START_FUNCTION_BASE_NAME = 'voc-engineering-start';
/**
 * The GitHub Apps' token function (VocProcessingStack, lib/stacks/engineering-app-tokens.ts; with
 * the engineering agents; 7.45.00): the broker's code with a role of its own that reads the Apps' keys alone,
 * entered where it takes `inspect_installation` and `issues_token` and refuses every other request. The Agents API in
 * VocApiStack invokes it to read an installation (ENGINEERING_APP_TOKENS_FUNCTION), and the github_issues ingestor in
 * VocIngestionStack, which deploys first, for a deployment-wide run's read-only Issues tokens.
 */
export const ENGINEERING_APP_TOKENS_FUNCTION_BASE_NAME = 'voc-engineering-app-tokens';
/**
 * The GitHub Issues settings function (VocProcessingStack, lib/stacks/engineering-issues-config.ts; with
 * the engineering agents and the github_issues plugin; 7.50.02): its own role alone reads and writes the source's
 * settings in the shared API-credentials secret and turns its schedule on. The Agents API in VocApiStack invokes it
 * for the connections' follow (ENGINEERING_ISSUES_CONFIG_FUNCTION).
 */
export const ENGINEERING_ISSUES_CONFIG_FUNCTION_BASE_NAME = 'voc-engineering-issues-config';
/** The Radar API (VocApiStack): /radar, /radar/{proxy+}; the assistant's `get_radar` reads it. */
export const RADAR_API_FUNCTION_BASE_NAME = 'voc-radar-api';
/**
 * The engagement API (VocApiStack, api-participants-lambda.ts): participants and the feedback boards; also its
 * POWERTOOLS_SERVICE_NAME. A plan think step's `list_participant_lists` reads it (8.00.00).
 */
export const ENGAGEMENT_API_FUNCTION_BASE_NAME = 'voc-engagement-api';
/**
 * Plan mode (docs/assistant-plan-mode.md). `voc-plan-step` (VocProcessingStack) runs one step of an
 * approved assistant plan AS ITS APPROVER: it reads through the same domain APIs as the streaming
 * assistant and executes a plan's writes through the same REST routes the SPA's approval cards call.
 * It reaches each of these VocApiStack Lambdas by deterministic name (Processing deploys first).
 */
export const PLAN_STEP_FUNCTION_BASE_NAME = 'voc-plan-step';
export const FEEDBACK_FORM_API_FUNCTION_BASE_NAME = 'voc-feedback-form-api';
export const SETTINGS_API_FUNCTION_BASE_NAME = 'voc-settings-api';
export const SCRAPERS_API_FUNCTION_BASE_NAME = 'voc-scrapers-api';
export const AGENTS_API_FUNCTION_BASE_NAME = 'voc-agents-api';
export const USERS_API_FUNCTION_BASE_NAME = 'voc-users-api';
/** `create_app_connector` (POST /integrations/{source}/apps) and `run_source` (POST /sources/{source}/run). */
export const INTEGRATIONS_API_FUNCTION_BASE_NAME = 'voc-integrations-api';
/** `set_feedback_category` (PUT /feedback/{id}/category). */
export const FEEDBACK_EDIT_API_FUNCTION_BASE_NAME = 'voc-feedback-edit-api';
/**
 * The global MCP endpoint (VocApiStack, global-mcp.ts). Also its Powertools `service`, the dimension
 * of its `VoC-MCP-Global` metrics, which the runtime MCP alarms filter on (dlq-alarms.ts → ops_alerts.py).
 */
export const GLOBAL_MCP_SERVICE_NAME = 'voc-mcp-global-api';

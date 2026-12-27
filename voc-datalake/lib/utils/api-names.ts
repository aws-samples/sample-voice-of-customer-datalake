/**
 * The REST API's names, in one leaf module: lib/stacks/api-gateway.ts builds the API from them, and the opt-in
 * runtime alerts (lib/stacks/dlq-alarms.ts `opsAlertsWiring`) name the same API and stage in their gateway alarm
 * (G235), without importing the gateway's builder.
 */

/** The REST API's name and its access-log group's, before `uniqueName`. */
export const API_NAME_BASE = 'voc-analytics-api';

/** The one deployment stage, named once so a URL can be built from the RestApi id
 *  alone (a Lambda env var naming the Stage would depend on every Method). */
export const API_STAGE_NAME = 'v1';

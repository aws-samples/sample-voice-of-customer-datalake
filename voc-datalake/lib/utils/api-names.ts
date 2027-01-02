/**
 * The REST API's stage name, in one leaf module (lib/stacks/api-gateway.ts builds the stage from it). The API's own
 * name, which the opt-in runtime alerts' 4XX share alarm reads too, is `REST_API_BASE_NAME`
 * (lib/utils/function-names.ts).
 */

/** The one deployment stage, named once so a URL can be built from the RestApi id
 *  alone (a Lambda env var naming the Stage would depend on every Method). */
export const API_STAGE_NAME = 'v1';

/**
 * `VOC_DEPLOYMENT` on every Powertools function that names no voc-aggregates (8.00.00).
 *
 * The Python functions' metrics carry a `Deployment` dimension beside their `service` (lambda/shared/logging.py, the
 * Powertools default dimension; lambda/shared/model_pick.py `deployment_of`), and alerting's alarms read both
 * (lambda/shared/ops_alerts.py): the service names are the same in every deployment, so until 8.00.00 two
 * deployments in one account and region (a `deploymentPrefix` beside another) wrote one series and fired each other's
 * alarms. The deployment's name is the aggregates table's physical name, which a function naming the table already
 * carries in `AGGREGATES_TABLE`; this aspect gives the same name to each Powertools function (one that names
 * `POWERTOOLS_SERVICE_NAME`) without it, as `VOC_DEPLOYMENT` (the chat API, the MCP endpoint and its tokens API, the
 * engineering board, reports and runtime among them). A function that names the table, or no Powertools service, is
 * left as it is, so those templates do not move.
 */
import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type { IConstruct } from 'constructs';

import { variableNames } from './app-version-env';
import { VocStack } from './voc-stack';

/** lambda/shared/model_pick.py `DEPLOYMENT_ENV`. */
export const DEPLOYMENT_ENV = 'VOC_DEPLOYMENT';

/** Whether a function with these variables counts by a Powertools service and names its deployment nowhere yet. */
function lacksDeploymentName(names: readonly string[]): boolean {
  return names.includes('POWERTOOLS_SERVICE_NAME') && !names.includes('AGGREGATES_TABLE') && !names.includes(DEPLOYMENT_ENV);
}

class DeploymentMetricEnvAspect implements cdk.IAspect {
  visit(node: IConstruct): void {
    if (!(node instanceof lambda.Function) || !lacksDeploymentName(variableNames(node))) return;
    // A function outside the app's stacks (a fixture's plain cdk.Stack) has no deployment name to give.
    const stack = cdk.Stack.of(node);
    if (stack instanceof VocStack) node.addEnvironment(DEPLOYMENT_ENV, stack.metricsDeploymentName);
  }
}

/** Set `VOC_DEPLOYMENT` on every Powertools function under `scope` that names no voc-aggregates (see above). */
export function applyDeploymentMetricEnv(scope: IConstruct): void {
  cdk.Aspects.of(scope).add(new DeploymentMetricEnvAspect());
}

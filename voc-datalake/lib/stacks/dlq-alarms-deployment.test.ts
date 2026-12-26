/**
 * (8.00.00) What the logs API is told for the three alarms 8.00.00 adds (lambda/shared/ops_alerts.py), and the
 * deployment name every Powertools function counts under (lib/utils/deployment-metric-env.ts).
 *
 * - `OPS_ALERTS_ENGINEERING_BROKER_SERVICE`, with the engineering agents: the broker's unrecorded pull requests;
 * - `OPS_ALERTS_INGESTION_SERVICE`, with any enabled ingestor: the ingestors' refused plugin secrets;
 * - `OPS_ALERTS_API_NAME`: the REST API's 4XX share, by the API's own deployment-unique name.
 *
 * Each value must be the name the functions really use, so a renamed service cannot leave an alarm reading nothing.
 */
import * as path from 'node:path';

import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { loadPlugins } from '../plugin-loader';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { SYNTH_ACCOUNT, SYNTH_REGION } from '../test-support/synth-app';
import { applyDeploymentMetricEnv, DEPLOYMENT_ENV } from '../utils/deployment-metric-env';
import { INGESTOR_SERVICE_NAME, REST_API_BASE_NAME } from '../utils/function-names';
import { AGGREGATES_TABLE_BASE_NAME, VocStack } from '../utils/voc-stack';
import { ENGINEERING_BROKER_SERVICE, opsAlertsWiring } from './dlq-alarms';

const PLUGINS = loadPlugins(path.join(__dirname, '../../plugins'));

function wiringWith(context: Record<string, unknown>, withPlugins: boolean): Record<string, string> {
  const stack = new cdk.Stack(new cdk.App({ context }), 'Probe');
  return opsAlertsWiring({ stack, uniqueName: (base) => base, enabledPlugins: withPlugins ? PLUGINS : [] }).environment;
}

describe('the logs API is told the targets of the alarms 8.00.00 adds', () => {
  it("names the broker's service only with the engineering agents", () => {
    expect(wiringWith({}, false).OPS_ALERTS_ENGINEERING_BROKER_SERVICE).toBe(ENGINEERING_BROKER_SERVICE);
    expect(wiringWith(ENGINEERING_OFF, false).OPS_ALERTS_ENGINEERING_BROKER_SERVICE).toBeUndefined();
    expect(ENGINEERING_BROKER_SERVICE).toBe('voc-engineering-broker');
  });

  it("names the ingestors' service only when an ingestor is enabled", () => {
    expect(PLUGINS.some((plugin) => plugin.infrastructure.ingestor?.enabled)).toBe(true);
    expect(wiringWith({}, true).OPS_ALERTS_INGESTION_SERVICE).toBe(INGESTOR_SERVICE_NAME);
    expect(wiringWith({}, false).OPS_ALERTS_INGESTION_SERVICE).toBeUndefined();
  });

  it("names the REST API by the stack's own uniqueName", () => {
    expect(wiringWith({}, false).OPS_ALERTS_API_NAME).toBe(REST_API_BASE_NAME);
  });
});

class Probe extends VocStack {}

const FunctionEnvironmentSchema = z.object({
  Properties: z.object({ Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional() }),
});

/** The environment one function synthesizes with once the aspect ran (each value as JSON, tokens rendered), built
 *  with `variables` in a VocStack with `prefix`. */
function environmentOf(variables: Record<string, string>, prefix?: string): Record<string, string> {
  const app = new cdk.App();
  const stack = new Probe(app, 'Probe', { env: { account: SYNTH_ACCOUNT, region: SYNTH_REGION }, deploymentPrefix: prefix });
  new lambda.Function(stack, 'Fn', {
    runtime: lambda.Runtime.PYTHON_3_13, handler: 'index.handler', code: lambda.Code.fromInline('x = 1'),
    environment: variables,
  });
  applyDeploymentMetricEnv(app);
  const [fn] = Object.values(Template.fromStack(stack).findResources('AWS::Lambda::Function'));
  const found = FunctionEnvironmentSchema.parse(fn).Properties.Environment?.Variables ?? {};
  return Object.fromEntries(Object.entries(found).map(([key, value]) => [key, JSON.stringify(value)]));
}

describe('VOC_DEPLOYMENT on a Powertools function that names no aggregates table (deployment-metric-env.ts)', () => {
  it("gives it the aggregates table's physical name, with the deployment's prefix", () => {
    const variables = environmentOf({ POWERTOOLS_SERVICE_NAME: 'voc-chat-api' }, 'b');
    expect(variables[DEPLOYMENT_ENV]).toContain(`b-${AGGREGATES_TABLE_BASE_NAME}-`);
    expect(variables[DEPLOYMENT_ENV]).toContain('AWS::AccountId');
    expect(environmentOf({ POWERTOOLS_SERVICE_NAME: 'voc-chat-api' })[DEPLOYMENT_ENV])
      .toContain(`"${AGGREGATES_TABLE_BASE_NAME}-`);
  });

  it('leaves a function that names the table, or no Powertools service, as it is', () => {
    expect(environmentOf({ POWERTOOLS_SERVICE_NAME: 'voc-x', AGGREGATES_TABLE: 't' })[DEPLOYMENT_ENV]).toBeUndefined();
    expect(environmentOf({ OTHER: 'y' })[DEPLOYMENT_ENV]).toBeUndefined();
  });
});

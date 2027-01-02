/**
 * (8.00.00) What the logs API is told for the three alarms 8.00.00 adds (lambda/shared/ops_alerts.py), and the
 * name that tells a function's deployment when it names no aggregates table (lambda/shared/model_pick.py).
 *
 * - `OPS_ALERTS_ENGINEERING_BROKER_SERVICE`, with the engineering agents: the broker's unrecorded pull requests;
 * - `OPS_ALERTS_INGESTION_SERVICE`, with any enabled ingestor: the ingestors' refused plugin secrets;
 * - `OPS_ALERTS_API_NAME`: the REST API's 4XX share, by the API's own deployment-unique name.
 *
 * Each value must be the name the functions really use, so a renamed service cannot leave an alarm reading nothing.
 */
import * as path from 'node:path';

import * as cdk from 'aws-cdk-lib';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { loadPlugins } from '../plugin-loader';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS, type SynthResult } from '../test-support/synth-app';
import { INGESTOR_SERVICE_NAME, REST_API_BASE_NAME } from '../utils/function-names';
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

const ResourceSchema = z.object({ Type: z.string() }).loose();
const FunctionSchema = z.object({
  Properties: z.object({
    FunctionName: z.unknown().optional(),
    Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional(),
  }).loose(),
});
const JoinSchema = z.object({ 'Fn::Join': z.tuple([z.literal(''), z.array(z.unknown())]) });

/** A synthesized name as text: a literal, or a Join of literals and references (each reference as `<ref>`). */
function rendered(value: unknown): string {
  if (typeof value === 'string') return value;
  const join = JoinSchema.safeParse(value);
  return join.success ? join.data['Fn::Join'][1].map((part) => (typeof part === 'string' ? part : '<ref>')).join('') : '';
}

/** Every service an alarm reads a count of, as the logs API is told them (the engineering agents on). */
function alarmedServices(): Set<string> {
  const env = wiringWith({ engineeringAgents: true }, true);
  const lists = ['OPS_ALERTS_FREEZE_SERVICES', 'OPS_ALERTS_ENGINEERING_SERVICES'].flatMap((key) => (env[key] ?? '').split(','));
  const single = ['OPS_ALERTS_MCP_SERVICE', 'OPS_ALERTS_RETENTION_SERVICE', 'OPS_ALERTS_WORKSPACE_DELETE_SERVICE',
    'OPS_ALERTS_ENGINEERING_BROKER_SERVICE', 'OPS_ALERTS_INGESTION_SERVICE'].map((key) => env[key] ?? '');
  return new Set([...lists, ...single].filter((service) => service !== ''));
}

/**
 * Every Python function whose counts an alarm reads, and that names no voc-aggregates, tells its deployment by its own
 * name (lambda/shared/model_pick.py `deployment_of`, 8.00.00): its physical name must be `<service>-<account>-<region>`,
 * or its counts would name no deployment and the alarms that read them would miss them.
 */
describe('an alarmed function without AGGREGATES_TABLE is named after its service (its deployment, by name)', () => {
  let synth: SynthResult;
  beforeAll(() => { synth = synthApp({ engineeringAgents: 'true' }); }, SYNTH_TIMEOUT_MS);
  afterAll(() => { cleanupAssemblyDirs(); });

  it('holds for every such function of every stack', () => {
    const alarmed = alarmedServices();
    const found: string[] = [];
    const misnamed: string[] = [];
    for (const stack of synth.stackNames) {
      const resources = z.object({ Resources: z.record(z.string(), ResourceSchema) }).parse(synth.template(stack)).Resources;
      for (const [id, resource] of Object.entries(resources)) {
        if (resource.Type !== 'AWS::Lambda::Function') continue;
        const { Properties } = FunctionSchema.parse(resource);
        const variables = Properties.Environment?.Variables ?? {};
        const service = variables.POWERTOOLS_SERVICE_NAME;
        if (typeof service !== 'string' || !alarmed.has(service) || 'AGGREGATES_TABLE' in variables) continue;
        found.push(service);
        if (rendered(Properties.FunctionName) !== `${service}-<ref>-<ref>`) misnamed.push(`${stack}/${id}`);
      }
    }
    // Not vacuous: the chat API, the MCP endpoint and the engineering board are among them.
    expect(found).toStrictEqual(expect.arrayContaining(['voc-chat-api', 'voc-mcp-global-api', 'voc-engineering-board']));
    expect(misnamed).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);
});

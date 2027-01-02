/**
 * VocProcessingStack's push notices (docs/realtime.md): the Event API is VocCoreStack's (core-realtime.ts), so
 * each publisher (the agent conductor on `runs`, the job workers on `jobs`) gets the host as a stack reference and
 * its role carries exactly its namespace's managed publish policy, with no appsync or ssm statement of its own.
 * (8.00.00) The engineering inbox router tells a run's starter that the run changed, on `runs`
 * (lambda/engineering/bus/notices.py); the engineering runtime's own functions are never told the host (their 4 KB
 * environments). No other Lambda of this stack can publish.
 */
import { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { FIXTURE_REALTIME_HTTP_DNS } from '../test-support/fixture-resources';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { byCodeUnit } from '../utils/compare';
import { REALTIME_HTTP_DNS_ENV, type RealtimeNamespace } from '../utils/realtime';
import { expectPublishesOnlyOn, realtimeNamespacesOfRole } from '../test-support/realtime-assertions';
import { FunctionEnvironmentSchema as FunctionSchema } from '../test-support/template-resources';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

/** Function base name → the logical id (prefix) of its role and the namespace it publishes on. */
const PUBLISHERS: Record<string, [string, RealtimeNamespace]> = {
  'voc-agent-conductor': ['AgentRuntimeAgentConductorRole', 'runs'],
  'voc-research-step': ['ResearchLambdaRole', 'jobs'],
  'voc-category-reprocess': ['CategoryReprocessRole', 'jobs'],
  'voc-retention': ['RetentionWorkerRetentionRole', 'jobs'],
  // A workspace export's end reaches its starter (lambda/jobs/workspace_export/handler.py).
  'voc-workspace-export': ['WorkspaceExportWorkerExportRole', 'jobs'],
  'voc-memory-extractor': ['MemoryWorkersMemoryExtractorRole', 'jobs'],
  'voc-briefing': ['BriefingWorkerBriefingRole', 'jobs'],
  // (8.00.00) The run monitor's push: every message of a run passes the router (engineering-bus.ts).
  'voc-engineering-router': ['EngineeringBusRouterRole', 'runs'],
  // (8.00.00, S4d) A counters rebuild's end reaches the admin who started it (lib/stacks/daily-rollups.ts).
  'voc-aggregates-rebuild': ['AggregatesRebuildWorkerAggregatesRebuildRole', 'jobs'],
};

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

function environmentsWith(key: string): { name: string; value: unknown }[] {
  return Object.values(template.findResources('AWS::Lambda::Function'))
    .map((resource) => FunctionSchema.safeParse(resource).data?.Properties)
    .filter((props) => props !== undefined && key in props.Environment.Variables)
    .map((props) => ({ name: JSON.stringify(props?.FunctionName), value: props?.Environment.Variables[key] }));
}

describe('VocProcessingStack\'s realtime publishers', () => {
  it('only the publishers are told the Event API host, as given by VocCoreStack', () => {
    const named = environmentsWith(REALTIME_HTTP_DNS_ENV);
    const expected = Object.keys(PUBLISHERS).sort(byCodeUnit);
    expect(named).toHaveLength(expected.length);
    expect(expected.filter((name) => !named.some((fn) => fn.name.includes(name)))).toStrictEqual([]);
    expect(new Set(named.map((fn) => JSON.stringify(fn.value)))).toStrictEqual(new Set([JSON.stringify(FIXTURE_REALTIME_HTTP_DNS)]));
  });

  it.each(Object.entries(PUBLISHERS))('%s publishes on exactly its namespace', (_name, [roleId, namespace]) => {
    expectPublishesOnlyOn(template, roleId, namespace, { byIdPrefix: true });
  });

  it('no other role of this stack carries a publish policy, and no statement here names appsync', () => {
    const publisherRoles = Object.values(PUBLISHERS).map(([roleId]) => roleId);
    const others = Object.keys(template.findResources('AWS::IAM::Role'))
      .filter((id) => !publisherRoles.some((roleId) => id.startsWith(roleId)))
      .filter((id) => realtimeNamespacesOfRole(template, id).length > 0);
    expect(others).toStrictEqual([]);
    expect(JSON.stringify(template.toJSON())).not.toContain('appsync:');
  });
});

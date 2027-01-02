/**
 * The deployment's Radar Exa key on VocProcessingStack's delete (8.00.00, radar-exa-key-cleanup.ts, beside the scan
 * worker; VocApiStack holds none, api-engagement-budget.test.ts; the handler is run by
 * lambda/custom_resources/test/test_radar_exa_key_cleanup.py). The resource is in every build, its
 * `DeleteOnStackDelete` the deployment's `protectData` read, and its role may delete exactly the one parameter.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';
import type { Template } from 'aws-cdk-lib/assertions';

import { apiTemplate, policyStatementsOf } from '../test-support/api-stack-template';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { RADAR_EXA_KEY_CLEANUP_TYPE } from './radar-exa-key-cleanup';

const CleanupSchema = z.record(z.string(), z.object({
  Properties: z.object({ ParameterName: z.string(), DeleteOnStackDelete: z.string() }),
}));

let protectedBuild: Template;
let unprotected: Template;
let prefixed: Template;
beforeAll(() => {
  protectedBuild = synthProcessingTemplate({ withIndexes: true });
  unprotected = synthProcessingTemplate({ withIndexes: true, context: { protectData: false } });
  prefixed = synthProcessingTemplate({ withIndexes: true, deploymentPrefix: 'b' });
  apiTemplate();
}, SYNTH_TIMEOUT_MS);

/** The one cleanup resource's properties. */
function cleanup(template: Template): { ParameterName: string; DeleteOnStackDelete: string } {
  const resources = Object.values(CleanupSchema.parse(template.findResources(RADAR_EXA_KEY_CLEANUP_TYPE)));
  expect(resources, 'exactly one Radar Exa key cleanup').toHaveLength(1);
  const [resource] = resources;
  if (resource === undefined) throw new Error('no Radar Exa key cleanup');
  return resource.Properties;
}

describe('the Radar Exa key cleanup', () => {
  it('is in a protected build, keeping the key on the stack delete', () => {
    expect(cleanup(protectedBuild)).toStrictEqual({ ParameterName: '/voc/radar/exa-api-key', DeleteOnStackDelete: 'false' });
  });

  it('deletes the key on the stack delete with -c protectData=false', () => {
    expect(cleanup(unprotected).DeleteOnStackDelete).toBe('true');
  });

  it("names a prefixed deployment's own key", () => {
    expect(cleanup(prefixed).ParameterName).toBe('/b-voc/radar/exa-api-key');
  });

  it('may only delete that one parameter: no read, no put, no KMS', () => {
    const statements = policyStatementsOf(protectedBuild, 'RadarExaKeyCleanupLambda')
      .filter((s) => s.actions.some((action) => action.startsWith('ssm:') || action.startsWith('kms:')));
    expect(statements.map((s) => s.actions)).toStrictEqual([['ssm:DeleteParameter']]);
    expect(statements[0]?.resource).toMatch(/arn:.*:ssm:.*:parameter\/voc\/radar\/exa-api-key"/);
  });

  it('(review cdk-iam-06) describes its own stack only, to delete the key only while that stack is being deleted', () => {
    const statements = policyStatementsOf(protectedBuild, 'RadarExaKeyCleanupLambda')
      .filter((s) => s.actions.some((action) => action.startsWith('cloudformation:')));
    expect(statements.map((s) => [s.actions, s.resource, s.condition]))
      .toStrictEqual([[['cloudformation:DescribeStacks'], JSON.stringify({ Ref: 'AWS::StackId' }), undefined]]);
  });

  it('is not in VocApiStack, whose resource budget it would spend', () => {
    expect(Object.keys(apiTemplate().findResources(RADAR_EXA_KEY_CLEANUP_TYPE))).toStrictEqual([]);
  });
});

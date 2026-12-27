/**
 * The deployment's Radar Exa key on VocApiStack's delete (8.00.00, radar-exa-key-cleanup.ts; the handler is run by
 * lambda/custom_resources/test/test_radar_exa_key_cleanup.py). The resource is in every build, its
 * `DeleteOnStackDelete` the deployment's `protectData` read, and its role may delete exactly the one parameter.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';
import type { Template } from 'aws-cdk-lib/assertions';

import { apiTemplate, apiTemplatePrefixed, policyStatementsOf, synthApiTemplate } from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { RADAR_EXA_KEY_CLEANUP_TYPE } from './radar-exa-key-cleanup';

const CleanupSchema = z.record(z.string(), z.object({
  Properties: z.object({ ParameterName: z.string(), DeleteOnStackDelete: z.string() }),
}));

let unprotected: Template;
beforeAll(() => {
  unprotected = synthApiTemplate({ protectData: false });
  apiTemplate();
  apiTemplatePrefixed();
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
    expect(cleanup(apiTemplate())).toStrictEqual({ ParameterName: '/voc/radar/exa-api-key', DeleteOnStackDelete: 'false' });
  });

  it('deletes the key on the stack delete with -c protectData=false', () => {
    expect(cleanup(unprotected).DeleteOnStackDelete).toBe('true');
  });

  it("names a prefixed deployment's own key", () => {
    expect(cleanup(apiTemplatePrefixed()).ParameterName).toBe('/b-voc/radar/exa-api-key');
  });

  it('may only delete that one parameter: no read, no put, no KMS', () => {
    const statements = policyStatementsOf(apiTemplate(), 'RadarExaKeyCleanupLambda')
      .filter((s) => s.actions.some((action) => action.startsWith('ssm:') || action.startsWith('kms:')));
    expect(statements.map((s) => s.actions)).toStrictEqual([['ssm:DeleteParameter']]);
    expect(statements[0]?.resource).toMatch(/arn:.*:ssm:.*:parameter\/voc\/radar\/exa-api-key"/);
  });
});

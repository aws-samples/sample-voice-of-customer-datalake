/**
 * (8.00.00, W7d) ENGINEERING_AGENT_ROLES (engineering-runtime.ts; lambda/engineering/runtime/launcher.py
 * `agent_role_arns`): the launcher's roles as one ARN prefix and each role's name, so the runtime's, the start's and
 * the delivery's 4 KB environments keep their headroom (engineering-fable-price.test.ts). The prefix and a name give
 * the role's ARN only while every agent role keeps IAM's default path, which this pins.
 */
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { engineeringOnStack, functionEnv, supervisorEnv } from '../test-support/engineering-runtime-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { AGENT_ROLES } from './engineering-runtime';

const JoinSchema = z.object({ 'Fn::Join': z.tuple([z.literal(''), z.array(z.unknown())]) });
const RefSchema = z.object({ Ref: z.string() });

/** The variable's value as the template gives it: its literal text, each Ref written `<Ref:id>`. */
function flattened(value: unknown): string {
  return JoinSchema.parse(value)['Fn::Join'][1].map((part) => {
    if (typeof part === 'string') return part;
    return `<Ref:${RefSchema.parse(part).Ref}>`;
  }).join('');
}

describe('the launcher\'s roles in the runtime\'s environment', { timeout: SYNTH_TIMEOUT_MS }, () => {
  const on = engineeringOnStack();

  it('are one ARN prefix (partition, account) and every agent role\'s name, by its Ref', () => {
    const text = flattened(supervisorEnv(on.template).ENGINEERING_AGENT_ROLES);
    const parsed = z.object({ arn_prefix: z.string(), names: z.record(z.string(), z.string()) }).parse(
      JSON.parse(text.replaceAll(/<Ref:([^>]+)>/g, '$1')));
    const roleIds = Object.keys(on.template.findResources('AWS::IAM::Role'));
    expect([parsed.arn_prefix, Object.keys(parsed.names).sort(byCodeUnit),
      Object.values(parsed.names).every((id) => roleIds.includes(id))])
      .toStrictEqual(['arn:AWS::Partition:iam::AWS::AccountId:role/', [...AGENT_ROLES].sort(byCodeUnit), true]);
  });

  it('are the start\'s and the delivery\'s too, and no agent role sets a Path (the prefix holds)', () => {
    const value = supervisorEnv(on.template).ENGINEERING_AGENT_ROLES;
    const roles = Object.values(on.template.findResources('AWS::IAM::Role'))
      .filter((role) => JSON.stringify(role.Properties?.RoleName ?? '').includes('voc-eng-'));
    expect([functionEnv(on.template, 'voc-engineering-start').ENGINEERING_AGENT_ROLES,
      functionEnv(on.template, 'voc-engineering-delivery').ENGINEERING_AGENT_ROLES,
      roles.length, roles.filter((role) => role.Properties?.Path !== undefined)])
      .toStrictEqual([value, value, AGENT_ROLES.length, []]);
  });
});

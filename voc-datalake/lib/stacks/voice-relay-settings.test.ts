/**
 * The voice relay's citation call (7.627.00, lambda/stream/src/voice/turn-citations.ts → bedrock/answer-text.ts) reads
 * the deployment's model settings as every Bedrock caller does: `BEDROCK_INFERENCE_SCOPE` (the `global.` → `eu.`
 * mapping an EU deployment's grant needs) and `CUSTOM_MODELS` (the deployment's own models' registry, for a utility
 * pick of one; today only its output cap). The relay is an AgentCore runtime, not a Lambda, so the app's environment aspects never reach it: its
 * own environment carries them (the EU scope's whole environment, as a Lambda's), and none when the deployment sets
 * neither.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as kms from 'aws-cdk-lib/aws-kms';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { pkSkTable } from '../test-support/api-stack-fixture';
import { fixtureBucket } from '../test-support/fixture-resources';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { CUSTOM_MODELS_ENV } from '../utils/custom-models';
import { addVoiceRelay } from './voice-relay';

const EnvSchema = z.object({ Properties: z.object({
  AgentRuntimeName: z.string(), EnvironmentVariables: z.record(z.string(), z.unknown()),
  RoleArn: z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) }),
}) });
const PolicyRolesSchema = z.object({ Properties: z.object({ Roles: z.array(z.unknown()).optional() }) });
const CAPABILITIES = { tools: false, documents: true, json: true, temperature: true };
const REGISTRY = [{ key: 'novaeu', id: 'eu.amazon.nova-pro-v1:0', label: 'Amazon Nova Pro', kind: 'bedrock',
  surfaces: ['utility'], eu: true, capabilities: CAPABILITIES, price: { in: 0.8, out: 3.2 } }];
const GLOBAL_REGISTRY = [{ key: 'novaus', id: 'amazon.nova-pro-v1:0', label: 'Amazon Nova Pro', kind: 'bedrock',
  surfaces: ['utility'], eu: false, capabilities: CAPABILITIES, price: { in: 0.8, out: 3.2 } }];

/** The relay's environment and every policy attached to its role (its inline policy and the stack's shared managed
 *  ones), as text, synthesised in `region` with `context` (the voice flag on). */
function relay(region: string, context: Record<string, unknown>): { env: Record<string, unknown>; granted: string } {
  const app = new cdk.App({ context: { 'aws:cdk:bundling-stacks': [], voicePersonas: 'true', ...context } });
  const stack = new cdk.Stack(app, 'Relay', { env: { account: '111111111111', region } });
  addVoiceRelay(stack, {
    projectsTable: pkSkTable(stack, 'Projects'), aggregatesTable: pkSkTable(stack, 'Aggregates'),
    rawDataBucket: fixtureBucket(stack, 'Raw'), kmsKey: new kms.Key(stack, 'Key'),
  });
  const template = Template.fromStack(stack);
  const runtimes = Object.values(template.findResources('AWS::BedrockAgentCore::Runtime'))
    .map((resource) => EnvSchema.parse(resource)).filter((runtime) => runtime.Properties.AgentRuntimeName.includes('persona_voice'));
  expect(runtimes).toHaveLength(1);
  const role = runtimes[0]?.Properties.RoleArn['Fn::GetAtt'][0] ?? '';
  const attached = [...Object.values(template.findResources('AWS::IAM::ManagedPolicy')),
    ...Object.values(template.findResources('AWS::IAM::Policy'))]
    .filter((policy) => JSON.stringify(PolicyRolesSchema.parse(policy).Properties.Roles ?? []).includes(`"${role}"`));
  return { env: runtimes[0]?.Properties.EnvironmentVariables ?? {}, granted: JSON.stringify(attached) };
}

describe('the voice relay\'s model settings (7.627.00 (2))', () => {
  it('carries the EU scope and the deployment\'s own models when it sets them, its role granted the model', () => {
    const { env, granted } = relay('eu-north-1', { inferenceScope: 'eu', customModels: JSON.stringify(REGISTRY) });
    const raw = env[CUSTOM_MODELS_ENV];
    const registry = typeof raw === 'string'
      ? z.array(z.object({ key: z.string(), id: z.string() })).parse(JSON.parse(raw)) : [];
    expect([env.BEDROCK_INFERENCE_SCOPE, env.AVATARS_ENABLED, registry.map((model) => [model.key, model.id]),
      granted.includes('eu.amazon.nova-pro-v1:0')])
      .toStrictEqual(['eu', 'false', [['novaeu', 'eu.amazon.nova-pro-v1:0']], true]);
  }, SYNTH_TIMEOUT_MS);

  it('carries none of them in a global deployment with no models of its own', () => {
    const { env } = relay('us-east-1', {});
    expect(['BEDROCK_INFERENCE_SCOPE', CUSTOM_MODELS_ENV, 'AVATARS_ENABLED'].filter((key) => key in env)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('carries a global deployment\'s own models with no scope, its role granted the model', () => {
    const { env, granted } = relay('us-east-1', { customModels: JSON.stringify(GLOBAL_REGISTRY) });
    expect([['BEDROCK_INFERENCE_SCOPE', 'AVATARS_ENABLED'].filter((key) => key in env), typeof env[CUSTOM_MODELS_ENV],
      granted.includes('foundation-model/amazon.nova-pro-v1:0')]).toStrictEqual([[], 'string', true]);
  }, SYNTH_TIMEOUT_MS);
});

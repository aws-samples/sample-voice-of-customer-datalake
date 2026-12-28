/**
 * `-c workshop=true` (lib/utils/fresh-workshop.ts): a Workshop Studio deployment is always fresh, so the resources that
 * only carry an earlier deployment across an upgrade are left out of its templates, and only there
 * (docs/deployment.md, "Workshop Studio artifacts"). The default synth keeps every one of them.
 */
import * as cdk from 'aws-cdk-lib';
import type { Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';

import { isFreshWorkshop } from '../utils/fresh-workshop';
import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import { synthIngestionTemplate } from '../test-support/ingestion-stack-fixture';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

const WORKSHOP = { workshop: 'true', protectData: 'false' };
const DEMO = { protectData: 'false' };

const flagOf = (context: Record<string, unknown>): boolean => isFreshWorkshop(new cdk.App({ context }));
const logicalIds = (template: Template, type: string): string[] => Object.keys(template.findResources(type));
const statementsText = (template: Template): string => JSON.stringify(template.findResources('AWS::IAM::Policy'));

describe('isFreshWorkshop', () => {
  it('is off without the flag, and with -c workshop=false', () => {
    expect([flagOf({}), flagOf({ workshop: 'false' })]).toStrictEqual([false, false]);
  });

  it('is on with -c workshop=true beside -c protectData=false', () => {
    expect(flagOf(WORKSHOP)).toBe(true);
  });

  it('refuses a workshop whose data the stacks would keep, and a value that is not a boolean', () => {
    expect(() => flagOf({ workshop: 'true' })).toThrow(/-c protectData=false/);
    expect(() => flagOf({ workshop: 'yes', protectData: 'false' })).toThrow(/Unrecognized workshop context value/);
  });
});

describe('VocCoreStack in a fresh workshop', () => {
  const workshop = (): Template => synthCoreTemplate(WORKSHOP);
  const demo = (): Template => synthCoreTemplate(DEMO);

  it('builds neither retired secret, nor their copy into the parameters, which the default synth keeps', () => {
    const secrets = (template: Template): string[] => logicalIds(template, 'AWS::SecretsManager::Secret')
      .filter((id) => /^(CdnSigningKeySecret|DesignIntegrationsSecret)/.test(id));
    expect(secrets(workshop())).toStrictEqual([]);
    expect(secrets(demo())).toHaveLength(2);
    expect(JSON.stringify(workshop().findResources('Custom::CdnSigningKeys'))).not.toMatch(/Legacy/);
    expect(statementsText(workshop())).not.toContain('secretsmanager:GetSecretValue');
  }, SYNTH_TIMEOUT_MS);

  it('builds no identity pool (kept by the default synth only for a 7.x VocApiStack\'s import)', () => {
    expect(logicalIds(workshop(), 'AWS::Cognito::IdentityPool')).toStrictEqual([]);
    expect(logicalIds(demo(), 'AWS::Cognito::IdentityPool')).toHaveLength(1);
  }, SYNTH_TIMEOUT_MS);

  it('builds no review registries marker reset, and still the seed that writes a new deployment\'s marker', () => {
    expect(logicalIds(workshop(), 'Custom::ReviewRegistriesMarkerReset')).toStrictEqual([]);
    expect(logicalIds(workshop(), 'Custom::ReviewRegistriesMarkerSeed')).toHaveLength(1);
    expect(logicalIds(demo(), 'Custom::ReviewRegistriesMarkerReset')).toHaveLength(1);
  }, SYNTH_TIMEOUT_MS);
});

describe('VocIngestionStack and VocProcessingStack in a fresh workshop', () => {
  it('builds no retired shared secret on workspaces, nor its output', () => {
    const template = synthIngestionTemplate([], { ...WORKSHOP, workspacesNative: 'true' });
    expect(logicalIds(template, 'AWS::SecretsManager::Secret')).toStrictEqual([]);
    expect(Object.keys(template.findOutputs('ApiSecretsArn'))).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('keeps the shared secret off workspaces, where the plugins still read it', () => {
    const template = synthIngestionTemplate([], { ...WORKSHOP, workspacesNative: 'false' });
    expect(logicalIds(template, 'AWS::SecretsManager::Secret')).toHaveLength(1);
  }, SYNTH_TIMEOUT_MS);

  it('builds no schedule group or scheduler role for M3\'s hold alarm, which the default synth keeps', () => {
    const holds = (template: Template): string[] => logicalIds(template, 'AWS::Scheduler::ScheduleGroup')
      .filter((id) => id.includes('MigrationHoldSchedules'));
    expect(holds(synthProcessingTemplate({ context: WORKSHOP }))).toStrictEqual([]);
    expect(holds(synthProcessingTemplate({ context: DEMO }))).toHaveLength(1);
  }, SYNTH_TIMEOUT_MS);
});

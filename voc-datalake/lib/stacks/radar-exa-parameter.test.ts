/**
 * The Radar Exa keys (docs/radar.md → "Exa"): SSM SecureStrings the Radar API writes at runtime, the deployment's and
 * each workspace's own (`/voc/ws/{ws}/credentials/_radar_exa`, under the deployment's customer-managed key). Both Radar
 * Lambdas are told their names and hold exactly the actions they need on exactly those ARNs; no Secrets Manager secret
 * (a fixed monthly cost) and no SSM parameter is created by the stacks.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { apiTemplate, apiTemplatePrefixed, policyStatementsOf, serviceEnvironment } from '../test-support/api-stack-template';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, allowedWithConditions, roleStatements } from '../test-support/iam-statements';
import { byCodeUnit } from '../utils/compare';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction } from '../test-support/worker-function';
import { radarExaParameterName } from '../utils/radar-exa-parameter';
import { RADAR_EXA_PARAMETER } from '../utils/workspace-secrets';
import { sourceStringConstant } from '../test-support/cross-language-invariants';

const PARAMETER_ARN = /arn:.*:ssm:.*:parameter\/voc\/radar\/exa-api-key"/;
/** A workspace's own key: one workspace id segment, that one name (never `credentials/*`). */
const WORKSPACE_ARN = new RegExp(`:parameter/voc/ws/ws_\\?{26}/credentials/_radar_exa"`);
const byName = (a: string, b: string) => a.localeCompare(b);

let processing: Template;
beforeAll(() => {
  processing = synthProcessingTemplate({ withIndexes: true });
  // Warm the two cached API shapes here, under the synth timeout, not inside a 5 s case.
  apiTemplate();
  apiTemplatePrefixed();
}, SYNTH_TIMEOUT_MS);

const ssmStatements = (statements: readonly { actions: string[]; resource: string }[]) =>
  statements.filter((s) => s.actions.some((action) => action.startsWith('ssm:')));

describe('the parameter name', () => {
  it('is per deployment, the prefix on the voc segment', () => {
    expect([radarExaParameterName(undefined), radarExaParameterName('b')])
      .toStrictEqual(['/voc/radar/exa-api-key', '/b-voc/radar/exa-api-key']);
  });
});

describe('voc-radar-api', () => {
  it('is told the parameter name', () => {
    expect(serviceEnvironment(apiTemplate(), 'voc-radar-api').RADAR_EXA_PARAMETER).toBe('/voc/radar/exa-api-key');
    expect(serviceEnvironment(apiTemplatePrefixed(), 'voc-radar-api').RADAR_EXA_PARAMETER).toBe('/b-voc/radar/exa-api-key');
  });

  it("may put, delete and read exactly the deployment's parameter and a workspace's own, nothing else", () => {
    const statements = ssmStatements(policyStatementsOf(apiTemplate(), 'RadarLambdaRole'));
    expect(statements.map((s) => [...s.actions].sort(byName))).toStrictEqual([
      ['ssm:DeleteParameter', 'ssm:GetParameter', 'ssm:PutParameter'],
      ['ssm:DeleteParameter', 'ssm:GetParameter', 'ssm:PutParameter']]);
    expect(statements[0]?.resource).toMatch(PARAMETER_ARN);
    expect(statements[1]?.resource).toMatch(WORKSPACE_ARN);
    expect(statements[1]?.resource).not.toContain('credentials/*');
  });

  it("encrypts a workspace's key through SSM for that name only, and never decrypts it", () => {
    const kms = policyStatementsOf(apiTemplate(), 'RadarLambdaRole')
      .filter((s) => JSON.stringify(s.condition ?? {}).includes('_radar_exa'));
    expect(kms.map((s) => s.actions)).toStrictEqual([['kms:Encrypt']]);
    expect(JSON.stringify(kms[0]?.condition)).toContain('kms:ViaService');
    expect(JSON.stringify(kms[0]?.condition)).toMatch(/kms:EncryptionContext:PARAMETER_ARN.*credentials\/_radar_exa/);
  });

  it("is told the workspaces' prefix and the key it encrypts with", () => {
    const environment = serviceEnvironment(apiTemplate(), 'voc-radar-api');
    expect(environment.WORKSPACE_PARAMETER_PREFIX).toBe('/voc/ws');
    expect(environment.WORKSPACE_PARAMETER_KEY_ARN).toBeDefined();
    expect(serviceEnvironment(apiTemplatePrefixed(), 'voc-radar-api').WORKSPACE_PARAMETER_PREFIX).toBe('/b-voc/ws');
  });

  it('names the workspace key as the code builds it', () => {
    expect(RADAR_EXA_PARAMETER).toBe(sourceStringConstant('RADAR_EXA_NAME', 'lambda', 'shared', 'workspace_ids.py'));
  });

  it('is the only API-stack policy that reads or writes the parameter', () => {
    const policies = Object.entries(apiTemplate().findResources('AWS::IAM::Policy'))
      .filter(([, policy]) => JSON.stringify(policy).includes('voc/radar/exa-api-key'));
    expect(policies.map(([id]) => id.replace(/[0-9A-F]{8}$/, ''))).toStrictEqual(['RadarLambdaRoleDefaultPolicy']);
  });
});

describe('the processing stack', () => {
  it("names the parameter in the scan worker's and the teardown cleanup's policies only; the cleanup may only delete it", () => {
    const policies = Object.entries(processing.findResources('AWS::IAM::Policy'))
      .filter(([, policy]) => JSON.stringify(policy).includes('voc/radar/exa-api-key'));
    // (8.00.00) Beside the scan worker's, the cleanup custom resource's role (radar-exa-key-cleanup.ts, moved here from
    // VocApiStack): the one parameter's DeleteParameter alone, run only on the stack's delete with -c protectData=false.
    expect(policies.map(([id]) => id.replace(/[0-9A-F]{8}$/, '')).sort(byCodeUnit)).toStrictEqual([
      'RadarExaKeyCleanupLambdaServiceRoleDefaultPolicy', 'RadarScanWorkerRadarScanRoleDefaultPolicy']);
    const cleanup = policies.find(([id]) => id.startsWith('RadarExaKeyCleanup'))?.[1];
    const named = IamPolicySchema.parse(cleanup).Properties.PolicyDocument.Statement
      .filter((statement) => JSON.stringify(statement.Resource).includes('voc/radar/exa-api-key'));
    expect(named.map((statement) => statement.Action)).toStrictEqual(['ssm:DeleteParameter']);
  });
});

describe('voc-radar-scan', () => {
  const scanner = () => findWorkerFunction(processing, 'voc-radar-scan-');

  it('is told the parameter name', () => {
    expect(scanner().Environment.Variables.RADAR_EXA_PARAMETER).toBe('/voc/radar/exa-api-key');
  });

  it("may only read exactly the deployment's parameter and a workspace's own", () => {
    const statements = ssmStatements(roleStatements(processing, scanner().Role['Fn::GetAtt'][0]));
    expect(statements.map((s) => s.actions)).toStrictEqual([['ssm:GetParameter'], ['ssm:GetParameter']]);
    expect(statements[0]?.resource).toMatch(PARAMETER_ARN);
    expect(statements[1]?.resource).toMatch(WORKSPACE_ARN);
  });

  it("is told the workspaces' prefix, and decrypts a workspace's key through SSM for that name only", () => {
    expect(scanner().Environment.Variables.WORKSPACE_PARAMETER_PREFIX).toBe('/voc/ws');
    const kms = allowedWithConditions(processing, scanner().Role['Fn::GetAtt'][0])
      .filter((s) => JSON.stringify(s).includes('_radar_exa') && s.actions.some((a) => a.startsWith('kms:')));
    expect(kms.map((s) => s.actions)).toStrictEqual([['kms:Decrypt']]);
    expect(JSON.stringify(kms[0])).toContain('kms:ViaService');
  });
});

describe('pay per use', () => {
  it.each([['api', () => apiTemplate()], ['processing', () => processing]])(
    'the %s stack creates no Secrets Manager secret and no SSM parameter for it', (_name, template) => {
      // (the engineering agents' Fable records, standard-tier String parameters at no charge, are not Radar's)
      expect(Object.keys(template().findResources('AWS::SSM::Parameter'))
        .filter((id) => !/^EngineeringRuntimeFable(Retention|Price)Record/.test(id))).toStrictEqual([]);
      expect(Object.keys(template().findResources('AWS::SecretsManager::Secret')).filter((id) => /radar|exa/i.test(id)))
        .toStrictEqual([]);
    },
  );
});

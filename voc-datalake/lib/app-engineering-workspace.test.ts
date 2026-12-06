/**
 * `-c engineeringWorkspace=<the default workspace's id>` across the WHOLE app (docs/multi-workspace.md "3g3-c",
 * lib/utils/engineering-workspace.ts): the engineering module's scope moves from the literal `default` to the id.
 * Every Lambda of every stack gets `ENGINEERING_WORKSPACE` (lambda/shared/engineering_scope.py, the one reader); every
 * Allow names the id and none still spells the old scope in a key pattern (`WS#default#…`, `ws/default/…`,
 * `ISSUE_RUN#default`, `ISSUE_TRIAGE#default`, `CONNECTIONS#default`); every Deny that names a scope names both (the
 * rows M2 leaves under `default` stay write-denied); with the id spelled `default` again, every template is the
 * unflagged synth's but VocCoreStack's deployed record; and every policy stays under IAM's size quotas. VocCoreStack
 * writes the deployed record, which bin/ reads back as the CDK CLI runs it (a fake read, synth-app.ts `deployedRead`):
 * once an id is recorded, a synth without it or with another stops. A value that is not a workspace id fails the
 * synth. Without the flag nothing changes: app-baseline.test.ts pins the default synth byte for byte.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { ALL_FEATURES_CONTEXT } from './test-support/all-features-context';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS, type FakeDeployedRead } from './test-support/synth-app';

/** A well-formed workspace id (`ws_` + 26 Crockford base32 characters, the first 0-7), made up. */
const WORKSPACE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';
const OTHER_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB';
/** The variable, the deployed record and the record's resource, written out rather than imported: the oracle. */
const ENV = 'ENGINEERING_WORKSPACE';
const PARAMETER = '/voc/migration/engineering-workspace';
/** The old scope, and the id, as every key spells them. */
const OLD_SCOPE = /WS#default#|ws\/default\/|ISSUE_RUN#default|ISSUE_TRIAGE#default|CONNECTIONS#default/;
const NEW_SCOPE = new RegExp(`WS#${WORKSPACE_ID}#|ws/${WORKSPACE_ID}/|ISSUE_RUN#${WORKSPACE_ID}`);

const ResourcesSchema = z.object({ Resources: z.record(z.string(), z.looseObject({
  Type: z.string(),
  Properties: z.record(z.string(), z.unknown()).optional(),
})) });
const EnvSchema = z.looseObject({
  Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional(),
// jscpd:ignore-start: the oracle is written out rather than imported (this file's rule), so these helpers repeat another test's
});
const StatementSchema = z.looseObject({ Effect: z.string(), Sid: z.string().optional() });
const DocumentSchema = z.looseObject({ Statement: z.array(StatementSchema) });
/** CDK's own handlers, raw `CfnResource`s of the function type an aspect does not visit, which run none of this repo's
 *  code (app-workspaces-native.test.ts names the same). */
const CDK_HANDLERS = /^(CustomS3AutoDeleteObjectsCustomResourceProviderHandler|BucketNotificationsHandler|CustomCrossRegionExport)/;
// jscpd:ignore-end of the accepted pair
/** The resource types whose `PolicyDocument` is a policy (a role's inline ones are its `Policies`). */
const DOCUMENT_TYPES = new Set(['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy', 'AWS::S3::BucketPolicy',
  'AWS::SQS::QueuePolicy', 'AWS::SNS::TopicPolicy']);
/** A role's own policies: where CDK splits its statements (its default policy and the overflow ones). */
const POLICY_TYPES = new Set(['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy']);
const DependsOnSchema = z.looseObject({ DependsOn: z.unknown().optional() });
const TemplateSchema = z.record(z.string(), z.unknown());

type Synth = ReturnType<typeof synthApp>;
const resources = (synth: Synth) => synth.stackNames.flatMap((stack) =>
  Object.entries(ResourcesSchema.parse(synth.template(stack)).Resources).map(([id, resource]) =>
    ({ stack, id: `${stack}/${id}`, logicalId: id, ...resource })));
const functionEnv = (synth: Synth) => resources(synth)
  .filter((resource) => resource.Type === 'AWS::Lambda::Function' && !CDK_HANDLERS.test(resource.logicalId))
  .map((resource) => ({ id: resource.id, value: EnvSchema.parse(resource.Properties ?? {}).Environment?.Variables[ENV] }));
/** Every policy document of the app, by resource id. */
const documents = (synth: Synth) => resources(synth).flatMap(({ id, Type, Properties }) => {
  if (DOCUMENT_TYPES.has(Type)) return [{ id, Type, document: DocumentSchema.parse(Properties?.PolicyDocument) }];
  if (Type === 'AWS::IAM::Role') {
    return z.array(z.looseObject({ PolicyDocument: DocumentSchema })).parse(Properties?.Policies ?? [])
      .map((policy) => ({ id, Type, document: policy.PolicyDocument }));
  }
  if (Type === 'AWS::KMS::Key') return [{ id, Type, document: DocumentSchema.parse(Properties?.KeyPolicy) }];
  return [];
});
const statements = (synth: Synth) => documents(synth)
  .flatMap(({ id, document }) => document.Statement.map((statement) => ({ id, statement })));
const named = ({ id, statement }: { id: string; statement: z.infer<typeof StatementSchema> }) =>
  // jscpd:ignore-start: the oracle is written out rather than imported (this file's rule), so these helpers repeat another test's
  `${id}/${statement.Sid ?? '?'}`;

/** `value` with the id spelled `default` again, `ENGINEERING_WORKSPACE` dropped and each array's repeats removed (a
 *  Deny's two scopes become one), so a flagged template compares with the unflagged one. */
function mappedBack(value: unknown): unknown {
  if (typeof value === 'string') return value.replaceAll(WORKSPACE_ID, 'default');
  if (Array.isArray(value)) {
    const seen = new Set<string>();
    return value.map(mappedBack).filter((entry) => {
      const key = JSON.stringify(entry);
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }
  if (typeof value === 'object' && value !== null) {
    // A function whose one variable was the flag's has no environment in the unflagged synth: an `Environment` left
    // with no `Variables` goes too.
    return Object.fromEntries(Object.entries(value).filter(([key]) => key !== ENV)
      .map(([key, entry]): [string, unknown] => [key, mappedBack(entry)])
  // jscpd:ignore-end of the accepted pair
      .filter(([key, entry]) => !((key === 'Variables' || key === 'Environment') && isEmptyRecord(entry))));
  }
  return value;
}

const isEmptyRecord = (value: unknown): boolean =>
  typeof value === 'object' && value !== null && !Array.isArray(value) && Object.keys(value).length === 0;

/** A stack's resources split for the comparison: its policy documents' statements, all of them in one sorted list (the
 *  id's longer spelling may move where CDK splits a role's statements between its default and overflow policies, by
 *  design), and every other resource by id, with its `DependsOn` on those policies left out for the same reason. */
function comparedParts(resources: Record<string, { Type: string; Properties?: Record<string, unknown> }>) {
  const policyIds = new Set(Object.entries(resources).filter(([, r]) => POLICY_TYPES.has(r.Type)).map(([id]) => id));
  const statements = Object.entries(resources).filter(([id]) => policyIds.has(id))
    .flatMap(([, r]) => DocumentSchema.parse(r.Properties?.PolicyDocument).Statement)
    .map((statement) => JSON.stringify(statement)).sort((a, b) => a.localeCompare(b));
  const others = Object.fromEntries(Object.entries(resources).filter(([id]) => !policyIds.has(id))
    .map(([id, r]) => {
      const dependsOn = DependsOnSchema.parse(r).DependsOn;
      if (!Array.isArray(dependsOn)) return [id, r];
      return [id, { ...r, DependsOn: dependsOn.filter((name) => typeof name !== 'string' || !policyIds.has(name)) }];
    }));
  return { statements, others };
}

/** A template without its deployed records (the flag's own, VocCoreStack's `EngineeringWorkspaceRecord`). */
function withoutRecord(template: Record<string, unknown>): unknown {
  const parsed = ResourcesSchema.parse(template);
  return { ...template, Resources: Object.fromEntries(Object.entries(parsed.Resources)
    // jscpd:ignore-start: the oracle is written out rather than imported (this file's rule), so these helpers repeat another test's
    .filter(([id]) => !id.startsWith('EngineeringWorkspaceRecord'))) };
}

/** A policy document's size as IAM counts it (no whitespace), each token as a resolved ARN of 90 characters
 *  (processing-stack-retention.test.ts's measure). */
const resolvedSize = (document: unknown): number => JSON.stringify(document, (_key, value: unknown) =>
  value !== null && typeof value === 'object' && !Array.isArray(value)
    && Object.keys(value).some((key) => key.startsWith('Fn::') || key === 'Ref') ? 'a'.repeat(90) : value)
  .replace(/\s/g, '').length;

const scoped = synthApp({ ...ALL_FEATURES_CONTEXT, engineeringWorkspace: WORKSPACE_ID });
    // jscpd:ignore-end of the accepted pair
const unscoped = synthApp({ ...ALL_FEATURES_CONTEXT });
afterAll(cleanupAssemblyDirs);

describe('engineeringWorkspace=<id>', () => {
  it('sets ENGINEERING_WORKSPACE to the id on every Lambda of every stack', () => {
    const functions = functionEnv(scoped);
    expect(functions.length).toBeGreaterThan(20);
    expect(functions.filter((fn) => fn.value !== WORKSPACE_ID).map((fn) => fn.id)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('leaves no Allow spelling the default scope', () => {
    expect(statements(scoped).filter(({ statement }) => statement.Effect === 'Allow'
      && OLD_SCOPE.test(JSON.stringify(statement))).map(named)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it("names both scopes in every Deny that names either, so the old scope's rows stay write-denied", () => {
    const denies = statements(scoped).filter(({ statement }) => statement.Effect === 'Deny');
    const naming = denies.filter(({ statement }) => OLD_SCOPE.test(JSON.stringify(statement))
      || NEW_SCOPE.test(JSON.stringify(statement)));
    expect(naming.map(({ statement }) => statement.Sid)).toContain('DenyCostRowWrites');
    expect(naming.filter(({ statement }) => !(OLD_SCOPE.test(JSON.stringify(statement))
      && NEW_SCOPE.test(JSON.stringify(statement)))).map(named)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it("names the id in the engineering grants' keys and partitions", () => {
    const text = JSON.stringify(statements(scoped).filter(({ statement }) => statement.Effect === 'Allow'));
    expect([`ws/${WORKSPACE_ID}/runs/`, `WS#${WORKSPACE_ID}#REPO#*`, `ISSUE_RUN#${WORKSPACE_ID}`,
      `ws/${WORKSPACE_ID}/reports/`, `ws/${WORKSPACE_ID}/_readiness/`].filter((name) => !text.includes(name)))
      .toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('is the unflagged synth, stack by stack, once the id is spelled default again (but the deployed record)', () => {
    expect(scoped.stackNames).toStrictEqual(unscoped.stackNames);
    // The canonical form (asset and code hashes masked, as the baseline compares), and a Lambda version's config hash
    // too: its logical id is `<fn>CurrentVersion<8 HEX of the function's config>…`, and the flag adds an environment
    // variable to that config, so the 8 HEX move with it by design.
    const comparable = (synth: Synth, stack: string): unknown => {
      const parsed: unknown = JSON.parse(synth.canonicalTemplate(stack)
        .replace(/(CurrentVersion)[0-9A-F]{8}/g, '$1<CONFIG_HASH>'));
      return parsed;
    };
    const differing = scoped.stackNames.flatMap((stack) => {
      const flagged = comparedParts(ResourcesSchema.parse(mappedBack(withoutRecord(
        TemplateSchema.parse(comparable(scoped, stack))))).Resources);
      const plain = comparedParts(ResourcesSchema.parse(mappedBack(comparable(unscoped, stack))).Resources);
      const ids = [...new Set([...Object.keys(flagged.others), ...Object.keys(plain.others)])];
      const policies = JSON.stringify(flagged.statements) === JSON.stringify(plain.statements) ? []
        : [`${stack}/(its policies' statements)`];
      return [...policies, ...ids.filter((id) => JSON.stringify(flagged.others[id]) !== JSON.stringify(plain.others[id]))
        .map((id) => `${stack}/${id}`)];
    });
    expect(differing).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it("keeps every role's inline policies under 10,240 characters and every managed policy under 6,144", () => {
    // jscpd:ignore-start: the oracle is written out rather than imported (this file's rule), so these helpers repeat another test's
    const byRole = new Map<string, number>();
    const add = (role: string, size: number) => byRole.set(role, (byRole.get(role) ?? 0) + size);
    for (const { stack, logicalId, Type, Properties } of resources(scoped)) {
      if (Type === 'AWS::IAM::Role') {
        for (const policy of z.array(z.looseObject({ PolicyDocument: z.unknown() })).parse(Properties?.Policies ?? [])) {
          add(`${stack}/${JSON.stringify({ Ref: logicalId })}`, resolvedSize(policy.PolicyDocument));
        }
      }
      if (Type !== 'AWS::IAM::Policy') continue;
      for (const role of z.array(z.unknown()).parse(Properties?.Roles ?? [])) {
        add(`${stack}/${JSON.stringify(role)}`, resolvedSize(Properties?.PolicyDocument));
      }
    }
    // jscpd:ignore-end of the accepted pair
    expect(byRole.size).toBeGreaterThan(20);
    expect([...byRole].filter(([, size]) => size >= 10240)).toStrictEqual([]);
    expect(documents(scoped).filter(({ Type, document }) => Type === 'AWS::IAM::ManagedPolicy'
      && resolvedSize(document) >= 6144).map(({ id }) => id)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('writes the deployed record in VocCoreStack alone, kept on a stack delete as the tables are', () => {
    const records = resources(scoped).filter(({ Type, Properties }) => Type === 'AWS::SSM::Parameter'
      && Properties?.Name === PARAMETER).map(({ stack, Properties }) => ({ stack, value: Properties?.Value }));
    expect(records).toStrictEqual([{ stack: 'VocCoreStack', value: WORKSPACE_ID }]);
  }, SYNTH_TIMEOUT_MS);
});

describe('the deployed record read back by bin/ as the CDK CLI runs it (a fake read)', () => {
  const holding = (value: string, parameterName = PARAMETER): FakeDeployedRead =>
    ({ parameterName, answer: { kind: 'value', value, account: 'deployment' } });

  it('stops a synth that dropped the flag once a deploy recorded the id', () => {
    expect(() => synthApp({}, undefined, { deployedRead: holding(WORKSPACE_ID) })).toThrow(new RegExp(
      `SSM parameter ${PARAMETER} records the engineering agents' workspace ${WORKSPACE_ID} .*but this synth has none`));
  }, SYNTH_TIMEOUT_MS);

  it("stops a prefixed deployment's synth with another id than its own parameter's", () => {
    const deployedRead = holding(WORKSPACE_ID, '/b-voc/migration/engineering-workspace');
    expect(() => synthApp({ deploymentPrefix: 'b', engineeringWorkspace: OTHER_ID }, undefined, { deployedRead }))
      .toThrow(`but this synth names ${OTHER_ID}`);
  }, SYNTH_TIMEOUT_MS);

  it('goes ahead with the recorded id, given by -c or by the per-prefix record as the context', () => {
    for (const context of [{ engineeringWorkspace: WORKSPACE_ID }, { engineeringWorkspace: { '(no prefix)': WORKSPACE_ID } }]) {
      expect(synthApp(context, undefined, { deployedRead: holding(WORKSPACE_ID) }).stackNames).toContain('VocCoreStack');
    }
  }, SYNTH_TIMEOUT_MS);
});

describe('a malformed engineeringWorkspace', () => {
  it('fails the synth, naming the flag', () => {
    expect(() => synthApp({ engineeringWorkspace: 'default' })).toThrow(/Invalid -c engineeringWorkspace="default"/);
  }, SYNTH_TIMEOUT_MS);
});

describe('no engineeringWorkspace', () => {
  it('sets ENGINEERING_WORKSPACE on no Lambda and writes no record', () => {
    expect(functionEnv(unscoped).filter((fn) => fn.value !== undefined).map((fn) => fn.id)).toStrictEqual([]);
    expect(resources(unscoped).filter(({ Properties }) => Properties?.Name === PARAMETER)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);
});

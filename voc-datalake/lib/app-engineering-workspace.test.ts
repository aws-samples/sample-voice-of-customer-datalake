/**
 * `-c engineeringWorkspace=<the default workspace's id>` across the WHOLE app (docs/multi-workspace.md "3g3-c",
 * lib/utils/engineering-workspace.ts): the engineering module's scope moves from the literal `default` to the id.
 * Every Lambda of every stack gets `ENGINEERING_WORKSPACE` (lambda/shared/engineering_scope.py, the one reader); every
 * Allow names the id and none still spells the old scope in a key pattern (`WS#default#…`, `ws/default/…`,
 * `ISSUE_RUN#default`, `ISSUE_TRIAGE#default`, `CONNECTIONS#default`) but voc-retention's erasure, which names both
 * (D5: the rows M2 leaves under `default`); every Deny that names a scope names both (the
 * rows M2 leaves under `default` stay write-denied); with the id spelled `default` again, every template is the
 * unflagged synth's but VocCoreStack's deployed record and the scope's workspace export's engineering reach (3g3-c
 * part 3); and every policy stays under IAM's size quotas. VocCoreStack
 * writes the deployed record, which bin/ reads back as the CDK CLI runs it (a fake read, synth-app.ts `deployedRead`):
 * once an id is recorded, a synth without it or with another stops. A value that is not a workspace id fails the
 * synth. Without the flag nothing changes: app-baseline.test.ts pins the default synth byte for byte.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { ALL_FEATURES_CONTEXT } from './test-support/all-features-context';
import {
  ANY_WORKSPACE_ID as ONE, CDK_HANDLERS, DocumentSchema, ENGINEERING_WORKSPACE_VARIABLE as ENV, inlinePolicySizesByRole,
  mappedBack, withoutDefaultTwins,
  type StatementSchema,
} from './test-support/engineering-scope-oracle';
import { resolvedPolicySize as resolvedSize } from './test-support/policy-size';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS, type FakeDeployedRead } from './test-support/synth-app';

/** A well-formed workspace id (`ws_` + 26 Crockford base32 characters, the first 0-7), made up. */
const WORKSPACE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';
const OTHER_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB';
/** The deployed record and the record's resource, written out rather than imported: the oracle (the variable's name,
 *  test-support/engineering-scope-oracle.ts). */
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
});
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
  `${id}/${statement.Sid ?? '?'}`;

/** A flagged template mapped back to `default` (a function whose one variable was the flag's has no environment in the
 *  unflagged synth: an `Environment` left with no `Variables` goes too). */
const toDefault = (value: unknown): unknown => mappedBack(value, WORKSPACE_ID, { dropEmptyEnvironment: true });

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
    .filter(([id]) => !id.startsWith('EngineeringWorkspaceRecord'))) };
}

// Without the hard delete (on by default): with -c engineeringWorkspace it gains grants of its own for the scope's
// delete, which workspace-delete-worker.test.ts pins; here every difference must be the scope's id alone.
const scoped = synthApp({ ...ALL_FEATURES_CONTEXT, workspaceHardDelete: false, engineeringWorkspace: WORKSPACE_ID });
const unscoped = synthApp({ ...ALL_FEATURES_CONTEXT, workspaceHardDelete: false });
afterAll(cleanupAssemblyDirs);

describe('engineeringWorkspace=<id>', () => {
  it('sets ENGINEERING_WORKSPACE to the id on every Lambda of every stack', () => {
    const functions = functionEnv(scoped);
    expect(functions.length).toBeGreaterThan(20);
    expect(functions.filter((fn) => fn.value !== WORKSPACE_ID).map((fn) => fn.id)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it("leaves no Allow spelling the default scope but voc-retention's erasure, which names default and any one id", () => {
    // D5 (3g3-c part 3): M2 leaves the engineering rows it copied under `default` until its cleanup, so an erasure
    // walks `default`'s partitions too, and (8.00.00 per workspace) every workspace's: any one workspace id's exact
    // shape (migration-default.ts `engineeringErasurePartitionsOf`); every other Allow names that shape alone (every
    // workspace's own engineering agents, the id's among them).
    const one = ONE.replaceAll('?', '\\?');
    const anyId = new RegExp(`WS#${one}#|ws/${one}/|ISSUE_RUN#${one}`);
    const spelling = statements(scoped).filter(({ statement }) => statement.Effect === 'Allow'
      && OLD_SCOPE.test(JSON.stringify(statement)));
    const erasure = (id: string) => id.startsWith('VocProcessingStack/RetentionWorkerRetention');
    // (8.00.00) The token function's read of an App's `removed` mark also in the deployment's `default` connections
    // (W3a: an App made before the cut-over), projected to that mark alone (engineering-run-scopes.ts).
    const appMark = (sid: string | undefined) => sid === 'GitHubAppRemovedMarks';
    expect(spelling.filter(({ id, statement }) => !(erasure(id) && anyId.test(JSON.stringify(statement)))
      && !appMark(statement.Sid)).map(named)).toStrictEqual([]);
    expect(spelling.filter(({ id }) => erasure(id)).length).toBeGreaterThan(0);
    // The erasure never spells the id: the pattern matches it.
    expect(statements(scoped).filter(({ id, statement }) => erasure(id) && NEW_SCOPE.test(JSON.stringify(statement)))
      .map(named)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it("names default and any one workspace id in every engineering Deny, so the old scope's rows stay write-denied", () => {
    const anyId = new RegExp(`WS#${ONE.replaceAll('?', '\\?')}#|ws/${ONE.replaceAll('?', '\\?')}/`);
    const denies = statements(scoped).filter(({ statement }) => statement.Effect === 'Deny');
    const naming = denies.filter(({ statement }) => OLD_SCOPE.test(JSON.stringify(statement))
      || NEW_SCOPE.test(JSON.stringify(statement)));
    expect(naming.map(({ statement }) => statement.Sid)).toContain('DenyCostRowWrites');
    expect(naming.filter(({ statement }) => !(OLD_SCOPE.test(JSON.stringify(statement))
      && anyId.test(JSON.stringify(statement)))).map(named)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it("names any one workspace id's exact shape in the engineering grants' keys and partitions", () => {
    const text = JSON.stringify(statements(scoped).filter(({ statement }) => statement.Effect === 'Allow'));
    expect([`ws/${ONE}/runs/`, `WS#${ONE}#REPO#*`, `ISSUE_RUN#${ONE}`,
      `ws/${ONE}/reports/`, `ws/${ONE}/_readiness/`].filter((name) => !text.includes(name)))
      .toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it("is the unflagged synth by stack, the id spelled default again and default's any-id twins dropped, but the record", () => {
    // (8.00.00: unflagged, an engineering grant names `default` and any one workspace id's shape; flagged, the shape
    // alone; the workspace export reaches every workspace either way)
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
      const flagged = comparedParts(ResourcesSchema.parse(withoutDefaultTwins(toDefault(
        withoutRecord(TemplateSchema.parse(comparable(scoped, stack)))))).Resources);
      const plain = comparedParts(ResourcesSchema.parse(withoutDefaultTwins(toDefault(comparable(unscoped, stack))))
        .Resources);
      const ids = [...new Set([...Object.keys(flagged.others), ...Object.keys(plain.others)])];
      const policies = JSON.stringify(flagged.statements) === JSON.stringify(plain.statements) ? []
        : [`${stack}/(its policies' statements)`];
      return [...policies, ...ids.filter((id) => JSON.stringify(flagged.others[id]) !== JSON.stringify(plain.others[id]))
        .map((id) => `${stack}/${id}`)];
    });
    expect(differing).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it("keeps every role's inline policies under 10,240 characters and every managed policy under 6,144", () => {
    const byRole = inlinePolicySizesByRole(resources(scoped));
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

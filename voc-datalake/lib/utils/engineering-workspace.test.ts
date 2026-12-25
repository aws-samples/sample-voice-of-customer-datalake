/**
 * lib/utils/engineering-workspace.ts: `-c engineeringWorkspace` parsed and recorded per deployment prefix, the
 * deployment's own scope (`engineeringScopeOf`), and the processing stack (the engineering bus, runtime, broker and
 * retention worker, with every whole-app rewrite) synthesized with the flag: every function gets
 * `ENGINEERING_WORKSPACE`, every engineering Allow names any one workspace id's exact shape (8.00.00) and no `default`
 * key but the erasure's, every engineering Deny names `default` and the shape, the template is the unflagged one once
 * the id is mapped back to `default` and `default`'s twins of the any-id keys are dropped, and every policy stays
 * under IAM's size quotas. The whole
 * app's synth with the flag is lib/app-engineering-workspace.test.ts; the deployed record's check,
 * engineering-workspace-record.test.ts.
 */
import * as cdk from 'aws-cdk-lib';
import type { Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { contextRecordReads } from '../test-support/deployed-record-specs';
import { processingSynths } from '../test-support/engineering-template';
import {
  ANY_WORKSPACE_ID as ONE, CDK_HANDLERS, DocumentSchema, ENGINEERING_WORKSPACE_VARIABLE as ENV, inlinePolicySizesByRole,
  mappedBack, withoutDefaultTwins,
} from '../test-support/engineering-scope-oracle';
import { resolvedPolicySize as resolvedSize } from '../test-support/policy-size';
import {
  engineeringScopeOf, engineeringWorkspaceOf, engineeringWorkspaceSwitch,
  parseEngineeringWorkspace, recordedEngineeringWorkspace, unrecordedEngineeringNote,
} from './engineering-workspace';

const WORKSPACE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';
const OTHER_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB';
/** The old scope as every key spells it. */
const OLD_SCOPE = /WS#default#|ws\/default\/|ISSUE_RUN#default|ISSUE_TRIAGE#default|CONNECTIONS#default/;
/** The id as every key spells it. */
const NEW_SCOPE = new RegExp(`WS#${WORKSPACE_ID}#|ws/${WORKSPACE_ID}/|ISSUE_RUN#${WORKSPACE_ID}`);

describe('parseEngineeringWorkspace', () => {
  it('reads an absent or empty flag as the scope default', () => {
    expect([undefined, null, ''].map(parseEngineeringWorkspace)).toStrictEqual([undefined, undefined, undefined]);
  });

  it('takes a workspace id as it is', () => {
    expect(parseEngineeringWorkspace(WORKSPACE_ID)).toBe(WORKSPACE_ID);
  });

  it.each(['default', 'ws_01jd8x6v3kq0z5r7t9w2m4n6pa', 'ws_81JD8X6V3KQ0Z5R7T9W2M4N6PA', `${WORKSPACE_ID} `, true, 7])(
    'refuses %j, naming the flag', (raw) => {
      expect(() => parseEngineeringWorkspace(raw)).toThrow(/^Invalid -c engineeringWorkspace=/);
    });
});

describe('the scope recorded per deployment prefix (as workspacesNative)', () => {
  const RECORD = { b: WORKSPACE_ID };

  it('refuses a -c that drops or changes the id cdk.context.json records for this prefix, naming the key', () => {
    expect(() => engineeringWorkspaceSwitch(OTHER_ID, RECORD, 'b')).toThrow(new RegExp(`^-c engineeringWorkspace=` +
      `${OTHER_ID} contradicts voc-datalake/cdk.context.json, which records "engineeringWorkspace": \\{"b": ` +
      `"${WORKSPACE_ID}"\\} for the deployment with prefix b\\..*edit or remove that key and deploy without the -c\\.$`));
    expect(() => engineeringWorkspaceSwitch('', RECORD, 'b')).toThrow(/contradicts/);
  });

  it("keeps the recorded id for its prefix on a deploy with no -c, and never another prefix's", () => {
    expect(engineeringWorkspaceSwitch(RECORD, RECORD, 'b')).toStrictEqual({ id: WORKSPACE_ID, unrecorded: false });
    expect(engineeringWorkspaceSwitch(RECORD, RECORD, undefined)).toStrictEqual({ id: undefined, unrecorded: false });
    expect(engineeringWorkspaceSwitch({ '(no prefix)': WORKSPACE_ID }, undefined, undefined))
      .toStrictEqual({ id: WORKSPACE_ID, unrecorded: false });
  });

  it('says so when the id comes from -c alone, and nothing without one', () => {
    expect(engineeringWorkspaceSwitch(WORKSPACE_ID, undefined, 'b')).toStrictEqual({ id: WORKSPACE_ID, unrecorded: true });
    expect(engineeringWorkspaceSwitch(WORKSPACE_ID, RECORD, 'b')).toStrictEqual({ id: WORKSPACE_ID, unrecorded: false });
    expect(engineeringWorkspaceSwitch(undefined, undefined, 'b')).toStrictEqual({ id: undefined, unrecorded: false });
    expect(unrecordedEngineeringNote('b', WORKSPACE_ID)).toContain(`record "engineeringWorkspace": {"b": ` +
      `"${WORKSPACE_ID}"} in voc-datalake/cdk.context.json for this prefix, or a later CLI deploy without the -c is ` +
      'refused');
  });

  it('names cdk.context.json for a record not keyed by prefix or a value not a workspace id', () => {
    expect(() => engineeringWorkspaceSwitch(WORKSPACE_ID, WORKSPACE_ID, 'b'))
      .toThrow(/^Invalid "engineeringWorkspace" in voc-datalake\/cdk\.context\.json/);
    expect(() => engineeringWorkspaceSwitch({ b: 'default' }, undefined, 'b'))
      .toThrow(/^Invalid "engineeringWorkspace": \{"b": "default"\} in voc-datalake\/cdk\.context\.json/);
  });

  it("reads cdk.context.json's own record, and none without the key or the file", () => {
    expect(contextRecordReads('engineeringWorkspace', RECORD, recordedEngineeringWorkspace))
      .toStrictEqual([RECORD, undefined, undefined]);
  });
});

describe("a construct's scope, from its app's context", () => {
  const scopeIn = (context: Record<string, unknown>) => new cdk.Stack(new cdk.App({ context }), 'S');

  it('is default without the flag, and the id with it, a -c or the per-prefix record alike', () => {
    expect([engineeringScopeOf(scopeIn({})), engineeringScopeOf(scopeIn({ engineeringWorkspace: WORKSPACE_ID })),
      engineeringScopeOf(scopeIn({ deploymentPrefix: 'b', engineeringWorkspace: { b: WORKSPACE_ID } })),
      engineeringScopeOf(scopeIn({ engineeringWorkspace: { b: WORKSPACE_ID } }))])
      .toStrictEqual(['default', WORKSPACE_ID, WORKSPACE_ID, 'default']);
    expect(engineeringWorkspaceOf(scopeIn({}))).toBeUndefined();
  });

  it('fails a malformed flag where the first grant reads it', () => {
    expect(() => engineeringScopeOf(scopeIn({ engineeringWorkspace: 'default' })))
      .toThrow(/^Invalid -c engineeringWorkspace="default"/);
  });
});

// ── The processing stack with the flag ───────────────────────────────────────────────────────────────────────────

const ResourceSchema = z.looseObject({ Type: z.string(), Properties: z.record(z.string(), z.unknown()).optional() });

// Without the hard delete (on by default), whose own grants for the scope's delete workspace-delete-worker.test.ts
// pins: every difference here must be the scope's id alone.
const template = processingSynths({
  unscoped: { engineeringAgents: true, workspaceHardDelete: false },
  scoped: { engineeringAgents: true, workspaceHardDelete: false, engineeringWorkspace: WORKSPACE_ID },
});
const resourcesOf = (synthesized: Template) => Object.entries(synthesized.toJSON().Resources ?? {})
  .map(([id, resource]) => ({ id, ...ResourceSchema.parse(resource) }));

/** Every policy document of the template, by resource id: identity policies, roles' inline ones, bucket policies. */
function documents(synthesized: Template): { id: string; document: z.infer<typeof DocumentSchema> }[] {
  return resourcesOf(synthesized).flatMap(({ id, Type, Properties }) => {
    if (['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy', 'AWS::S3::BucketPolicy'].includes(Type)) {
      return [{ id, document: DocumentSchema.parse(Properties?.PolicyDocument) }];
    }
    if (Type === 'AWS::IAM::Role') {
      return z.array(z.looseObject({ PolicyDocument: DocumentSchema })).optional().parse(Properties?.Policies ?? [])
        ?.map((policy) => ({ id, document: policy.PolicyDocument })) ?? [];
    }
    return [];
  });
}
const statementsOf = (synthesized: Template) => documents(synthesized)
  .flatMap(({ id, document }) => document.Statement.map((statement) => ({ id, statement })));

/** (7.614.00) The Bedrock data retention resource's handler, and (7.617.00) the Fable price resource's: the one
 *  variable of each is the flag's `ENGINEERING_WORKSPACE`. */
const RETENTION_HANDLER = /^EngineeringRuntimeFable(?:Retention|Price)Lambda[0-9A-F]{8}$/;
const HandlerSchema = z.looseObject({ Properties: z.looseObject({
  Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional(),
}) });

/** The retention (and the price) handler without the `Environment` that held `ENGINEERING_WORKSPACE` alone (the
 *  unflagged template writes none for it); every other resource as it is. */
function withoutRetentionEnvironment(id: string, resource: unknown): unknown {
  if (!RETENTION_HANDLER.test(id)) return resource;
  const handler = HandlerSchema.parse(resource);
  const { Environment, ...properties } = handler.Properties;
  const only = Environment !== undefined && Object.keys(Environment.Variables).every((name) => name === ENV);
  return only ? { ...handler, Properties: properties } : resource;
}

/** A flagged template mapped back to `default` (test-support/engineering-scope-oracle.ts `mappedBack`). */
const toDefault = (value: unknown): unknown => mappedBack(value, WORKSPACE_ID);

/** The policy resources CDK may split a role's statements across: its default policy and its overflow policies. */
const SPLIT_POLICIES = new Set(['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy']);
const SplitPolicySchema = z.looseObject({
  Type: z.string(),
  Properties: z.looseObject({ PolicyDocument: z.looseObject({ Statement: z.array(z.unknown()) }), Roles: z.array(z.unknown()) }),
});

/**
 * `value` (a template) with each role's attached policies as one sorted list of statements under `RoleStatements`, and
 * those policies' own statements emptied. CDK splits a role's statements into overflow policies by size, so with the
 * id, longer than `default`, a statement may sit in another of the same role's policies (7.608.00: the supervisor's
 * LearnReadsTranscripts): what the role may do is the same, and this compares that, role by role.
 */
function byRole(value: unknown): unknown {
  const template = z.looseObject({ Resources: z.record(z.string(), z.unknown()) }).parse(value);
  const roleStatements = new Map<string, string[]>();
  const Resources = Object.fromEntries(Object.entries(template.Resources).map(([id, resource]) => {
    const policy = SplitPolicySchema.safeParse(resource);
    if (!policy.success || !SPLIT_POLICIES.has(policy.data.Type)) return [id, resource];
    const roles = JSON.stringify(policy.data.Properties.Roles);
    const held = roleStatements.get(roles) ?? [];
    held.push(...policy.data.Properties.PolicyDocument.Statement.map((statement) => JSON.stringify(statement)));
    roleStatements.set(roles, held);
    const { PolicyDocument, ...properties } = policy.data.Properties;
    return [id, { ...policy.data, Properties: { ...properties, PolicyDocument: { ...PolicyDocument, Statement: [] } } }];
  }));
  const byText = (a: string, b: string) => a.localeCompare(b);
  const RoleStatements = Object.fromEntries([...roleStatements].sort(([a], [b]) => byText(a, b))
    .map(([roles, statements]) => [roles, [...statements].sort(byText)]));
  // The overflow policies' names and descriptions follow the split, so only the roles' own documents are compared.
  const kept = Object.fromEntries(Object.entries(Resources).filter(([id]) => !/OverflowPolicy\d+[0-9A-F]{8}$/.test(id)));
  return { ...template, Resources: kept, RoleStatements };
}

describe('the processing stack with -c engineeringWorkspace=<id>', () => {
  it('sets ENGINEERING_WORKSPACE to the id on every function, and on none without the flag', () => {
    const values = (key: 'scoped' | 'unscoped') => resourcesOf(template(key))
      .filter(({ id, Type }) => Type === 'AWS::Lambda::Function' && !CDK_HANDLERS.test(id))
      .map(({ Properties }) => z.looseObject({ Environment: z.object({ Variables: z.record(z.string(), z.unknown()) })
        .optional() }).parse(Properties ?? {}).Environment?.Variables[ENV]);
    expect(values('scoped').length).toBeGreaterThan(10);
    expect(values('scoped').filter((value) => value !== WORKSPACE_ID)).toStrictEqual([]);
    expect(values('unscoped').filter((value) => value !== undefined)).toStrictEqual([]);
  });

  it("leaves no Allow spelling the default scope but voc-retention's erasure's, and names any one id in the grants", () => {
    const statements = statementsOf(template('scoped'));
    const allows = statements.filter(({ statement }) => statement.Effect === 'Allow');
    // D5 (3g3-c part 3): M2 leaves the engineering rows it copied under `default` until its cleanup, so an erasure
    // walks `default`'s too, beside (8.00.00 per workspace) any one workspace id's (migration-default.ts
    // `engineeringErasurePartitionsOf`: every workspace's engineering data); every other Allow names any one workspace
    // id's shape alone (every workspace's own engineering agents, the id's among them).
    const one = ONE.replaceAll('?', '\\?');
    const anyId = new RegExp(`WS#${one}#|ws/${one}/|ISSUE_RUN#${one}`);
    const spelling = allows.filter(({ statement }) => OLD_SCOPE.test(JSON.stringify(statement)));
    const erasure = (id: string) => id.startsWith('RetentionWorkerRetention');
    // (8.00.00) The token function's read of an App's `removed` mark also in the deployment's `default` connections
    // (W3a: an App made before the cut-over), projected to that mark alone (engineering-run-scopes.ts).
    const appMark = (sid: string | undefined) => sid === 'GitHubAppRemovedMarks';
    expect(spelling.filter(({ id, statement }) => !(erasure(id) && anyId.test(JSON.stringify(statement)))
      && !appMark(statement.Sid))
      .map(({ id, statement }) => `${id}/${statement.Sid ?? '?'}`)).toStrictEqual([]);
    expect(spelling.filter(({ id }) => erasure(id)).length).toBeGreaterThan(0);
    const text = JSON.stringify(allows);
    expect([`/ws/${ONE}/runs/`, `WS#${ONE}#RUNLIST#`, `WS#${ONE}#REPO#*`, `ISSUE_RUN#${ONE}`, `WS#${ONE}#AMEM#*`]
      .filter((name) => !text.includes(name))).toStrictEqual([]);
    expect(allows.filter(({ id, statement }) => erasure(id) && NEW_SCOPE.test(JSON.stringify(statement)))
      .map(({ id, statement }) => `${id}/${statement.Sid ?? '?'}`)).toStrictEqual([]);   // (never the id spelled)
  });

  it("names default and any one workspace id in every engineering Deny, so the old scope's rows stay write-denied (S1)", () => {
    const anyId = new RegExp(`WS#${ONE.replaceAll('?', '\\?')}#|ws/${ONE.replaceAll('?', '\\?')}/`);
    const denies = statementsOf(template('scoped')).filter(({ statement }) => statement.Effect === 'Deny'
      && (OLD_SCOPE.test(JSON.stringify(statement)) || NEW_SCOPE.test(JSON.stringify(statement))));
    expect(denies.filter(({ statement }) => !(OLD_SCOPE.test(JSON.stringify(statement))
      && anyId.test(JSON.stringify(statement)))).map(({ id, statement }) => `${id}/${statement.Sid ?? '?'}`))
      .toStrictEqual([]);
    expect(denies.length).toBeGreaterThan(3);
    // The bus's three roles (reports, router, board) each deny every scope's cost rows (the id's among them).
    const costRows = denies.filter(({ statement }) => statement.Sid === 'DenyCostRowWrites')
      .map(({ statement }) => statement.Condition);
    const everyScope = { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [
      'WS#default#SPEND#20??-??', `WS#${ONE}#SPEND#20??-??`, 'WS#default#BUDGET#20??-??', `WS#${ONE}#BUDGET#20??-??`] } };
    expect(costRows).toStrictEqual([everyScope, everyScope, everyScope]);
    const transcripts = JSON.stringify(denies.filter(({ statement }) => statement.Sid === 'NoTranscriptsOrCheckpoints'));
    expect(['/ws/default/runs/*/*/commits/*/_transcripts/*', `/ws/${ONE}/runs/*/*/commits/*/_checkpoints/*`]
      .filter((key) => !transcripts.includes(key))).toStrictEqual([]);
  });

  it("is the unflagged template once the id is spelled default again and default's twins of the any-id keys are dropped", () => {
    // (8.00.00: unflagged, an engineering grant names `default` and any one workspace id's shape; flagged, the shape
    // alone, the id among the ids it matches; the workspace export and delete reach every workspace either way)
    const flagged = z.looseObject({ Resources: z.record(z.string(), z.unknown()) }).parse(template('scoped').toJSON());
    const Resources = Object.fromEntries(Object.entries(flagged.Resources).map(([id, resource]) =>
      [id, withoutRetentionEnvironment(id, resource)]));
    expect(byRole(withoutDefaultTwins(toDefault({ ...flagged, Resources }))))
      .toStrictEqual(byRole(withoutDefaultTwins(toDefault(template('unscoped').toJSON()))));
  });

  it("keeps every role's inline policies under 10,240 characters and every managed policy under 6,144", () => {
    const sizes = documents(template('scoped')).map(({ id, document }) => ({ id, size: resolvedSize(document) }));
    // A role's inline policies count together: its own `Policies` and every AWS::IAM::Policy attached to it.
    const roles = inlinePolicySizesByRole(resourcesOf(template('scoped'))
      .map(({ id, Type, Properties }) => ({ logicalId: id, Type, Properties })));
    expect(roles.size).toBeGreaterThan(10);
    expect([...roles].filter(([, size]) => size >= 10240)).toStrictEqual([]);
    const managed = new Set(resourcesOf(template('scoped')).filter(({ Type }) => Type === 'AWS::IAM::ManagedPolicy')
      .map(({ id }) => id));
    expect(sizes.filter(({ id, size }) => managed.has(id) && size >= 6144)).toStrictEqual([]);
  });
});

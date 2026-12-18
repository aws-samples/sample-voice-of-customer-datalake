/**
 * lib/utils/engineering-workspace.ts: `-c engineeringWorkspace` parsed and recorded per deployment prefix, the scope a
 * grant names (`engineeringScopeOf`) and a Deny names (`engineeringDenyScopesOf`), and the processing stack (the
 * engineering bus, runtime, broker and retention worker, with every whole-app rewrite) synthesized with the flag: every
 * function gets `ENGINEERING_WORKSPACE`, every Allow names the id, every Deny names both scopes, the template is the
 * unflagged one once the id is mapped back to `default` (but the scope's workspace export's engineering reach,
 * 3g3-c part 3), and every policy stays under IAM's size quotas. The whole
 * app's synth with the flag is lib/app-engineering-workspace.test.ts; the deployed record's check,
 * engineering-workspace-record.test.ts.
 */
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import * as cdk from 'aws-cdk-lib';
import type { Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { processingSynths } from '../test-support/engineering-template';
import {
  engineeringDenyScopesOf, engineeringScopeOf, engineeringWorkspaceOf, engineeringWorkspaceSwitch,
  parseEngineeringWorkspace, recordedEngineeringWorkspace, unrecordedEngineeringNote,
} from './engineering-workspace';

const WORKSPACE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';
const OTHER_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PB';
/** Written out rather than imported: the oracle (lambda/shared/engineering_scope.py `ENGINEERING_WORKSPACE_ENV`). */
const ENV = 'ENGINEERING_WORKSPACE';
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

  // jscpd:ignore-start: this case's cleanup repeats workspaces-native.test.ts's case for its own record (written out: this file's rule)
  it("reads cdk.context.json's own record, and none without the key or the file", () => {
    const dir = mkdtempSync(join(tmpdir(), 'voc-eng-scope-'));
    try {
      const file = join(dir, 'cdk.context.json');
      writeFileSync(file, JSON.stringify({ engineeringWorkspace: RECORD }));
      expect(recordedEngineeringWorkspace(file)).toStrictEqual(RECORD);
      writeFileSync(file, JSON.stringify({ protectData: true }));
      expect(recordedEngineeringWorkspace(file)).toBeUndefined();
      expect(recordedEngineeringWorkspace(join(dir, 'absent.json'))).toBeUndefined();
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });
  // jscpd:ignore-end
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

  it('names both scopes in a Deny with the flag, default first, and default alone without it', () => {
    expect([engineeringDenyScopesOf(scopeIn({})), engineeringDenyScopesOf(scopeIn({ engineeringWorkspace: WORKSPACE_ID }))])
      .toStrictEqual([['default'], ['default', WORKSPACE_ID]]);
  });

  it('fails a malformed flag where the first grant reads it', () => {
    expect(() => engineeringScopeOf(scopeIn({ engineeringWorkspace: 'default' })))
      .toThrow(/^Invalid -c engineeringWorkspace="default"/);
  });
});

// ── The processing stack with the flag ───────────────────────────────────────────────────────────────────────────

const StatementSchema = z.looseObject({ Effect: z.string(), Sid: z.string().optional() });
const DocumentSchema = z.looseObject({ Statement: z.array(StatementSchema) });
const ResourceSchema = z.looseObject({ Type: z.string(), Properties: z.record(z.string(), z.unknown()).optional() });
/** CDK's own handlers, which run none of this repo's code (app-workspaces-native.test.ts names the same). */
const CDK_HANDLERS = /^(CustomS3AutoDeleteObjectsCustomResourceProviderHandler|BucketNotificationsHandler|CustomCrossRegionExport)/;

const template = processingSynths({
  unscoped: { engineeringAgents: true },
  scoped: { engineeringAgents: true, engineeringWorkspace: WORKSPACE_ID },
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

/** (7.614.00) The Bedrock data retention resource's handler: its one variable is the flag's `ENGINEERING_WORKSPACE`. */
const RETENTION_HANDLER = /^EngineeringRuntimeFableRetentionLambda[0-9A-F]{8}$/;
const HandlerSchema = z.looseObject({ Properties: z.looseObject({
  Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional(),
}) });

/** The retention handler without the `Environment` that held `ENGINEERING_WORKSPACE` alone (the unflagged template
 *  writes none for it); every other resource as it is. */
function withoutRetentionEnvironment(id: string, resource: unknown): unknown {
  if (!RETENTION_HANDLER.test(id)) return resource;
  const handler = HandlerSchema.parse(resource);
  const { Environment, ...properties } = handler.Properties;
  const only = Environment !== undefined && Object.keys(Environment.Variables).every((name) => name === ENV);
  return only ? { ...handler, Properties: properties } : resource;
}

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
    return Object.fromEntries(Object.entries(value).filter(([key]) => key !== ENV)
      .map(([key, entry]) => [key, mappedBack(entry)]));
  }
  return value;
}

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

/** What the flag alone adds to the scope's workspace export (3g3-c part 3, workspace-export-worker.ts
 *  `grantEngineeringReads`): its reach into the engineering rows and objects, which no workspace has unflagged; since
 *  3g3-c part 4 the objects' bytes too (`s3:GetObject` under `ws/<id>/*`, `kms:Decrypt` through S3). Four statements by
 *  Sid, two variables by name. */
const EXPORT_REACH = new Set(['ScanEngineeringScope', 'ListEngineeringScopeObjects', 'ReadEngineeringScopeObjects',
  'DecryptEngineeringScopeObjects', 'ENGINEERING_TABLE', 'ENGINEERING_WORKSPACE_BUCKET']);
const EXPORT_WORKER = /^WorkspaceExportWorker/;
/** The heartbeat's flag-only reach (3g3-r2b): its read of default's workspace's members. */
const HEARTBEAT_REACH = new Set(['ReadDefaultsMembers']);
const HEARTBEAT_ROLE = /^AgentRuntimeAgentHeartbeatRole/;
const SidSchema = z.looseObject({ Sid: z.string() });

/** The resource `id` without the flag's own reach: the export worker's (`EXPORT_REACH`), the heartbeat role's
 *  (`HEARTBEAT_REACH`); any other resource as it is. */
function withoutFlagReach(id: string, resource: unknown, found: string[]): unknown {
  if (EXPORT_WORKER.test(id)) return withoutExportReach(resource, found);
  return HEARTBEAT_ROLE.test(id) ? withoutReach(resource, HEARTBEAT_REACH, found) : resource;
}

/** `value` without the export's engineering reach (`EXPORT_REACH`), each part it took out pushed to `found`. */
function withoutExportReach(value: unknown, found: string[]): unknown {
  return withoutReach(value, EXPORT_REACH, found);
}

/** `value` without `reach` (statements by Sid, variables by name), each part it took out pushed to `found`. */
function withoutReach(value: unknown, reach: ReadonlySet<string>, found: string[]): unknown {
  if (Array.isArray(value)) {
    return value.filter((entry) => {
      const sid = SidSchema.safeParse(entry);
      if (!sid.success || !reach.has(sid.data.Sid)) return true;
      found.push(sid.data.Sid);
      return false;
    }).map((entry) => withoutReach(entry, reach, found));
  }
  if (typeof value === 'object' && value !== null) {
    return Object.fromEntries(Object.entries(value).filter(([key]) => {
      if (!reach.has(key)) return true;
      found.push(key);
      return false;
    }).map(([key, entry]) => [key, withoutReach(entry, reach, found)]));
  }
  return value;
}

/** A policy document's size as IAM counts it (no whitespace), each token as a resolved ARN of 90 characters
 *  (processing-stack-retention.test.ts's measure). */
// jscpd:ignore-start: processing-stack-retention.test.ts's measure, written out rather than imported (this file's rule)
const resolvedSize = (document: unknown): number => JSON.stringify(document, (_key, value: unknown) =>
  value !== null && typeof value === 'object' && !Array.isArray(value)
    && Object.keys(value).some((key) => key.startsWith('Fn::') || key === 'Ref') ? 'a'.repeat(90) : value)
  .replace(/\s/g, '').length;
// jscpd:ignore-end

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

  it("leaves no Allow spelling the default scope but voc-retention's erasure's, and names the id in the grants", () => {
    const statements = statementsOf(template('scoped'));
    const allows = statements.filter(({ statement }) => statement.Effect === 'Allow');
    // D5 (3g3-c part 3): M2 leaves the engineering rows it copied under `default` until its cleanup, so an erasure
    // walks both scopes (migration-default.ts `engineeringErasurePartitionsOf`); every other Allow names the id alone.
    const spelling = allows.filter(({ statement }) => OLD_SCOPE.test(JSON.stringify(statement)));
    const erasure = (id: string) => id.startsWith('RetentionWorkerRetention');
    expect(spelling.filter(({ id, statement }) => !(erasure(id) && NEW_SCOPE.test(JSON.stringify(statement))))
      .map(({ id, statement }) => `${id}/${statement.Sid ?? '?'}`)).toStrictEqual([]);
    expect(spelling.filter(({ id }) => erasure(id)).length).toBeGreaterThan(0);
    const text = JSON.stringify(allows);
    expect([`/ws/${WORKSPACE_ID}/runs/`, `WS#${WORKSPACE_ID}#RUNLIST#`, `WS#${WORKSPACE_ID}#REPO#*`,
      `ISSUE_RUN#${WORKSPACE_ID}`, `WS#${WORKSPACE_ID}#AMEM#*`].filter((name) => !text.includes(name))).toStrictEqual([]);
  });

  it("names both scopes in every Deny that names either, so the old scope's rows stay write-denied (S1)", () => {
    const denies = statementsOf(template('scoped')).filter(({ statement }) => statement.Effect === 'Deny'
      && (OLD_SCOPE.test(JSON.stringify(statement)) || NEW_SCOPE.test(JSON.stringify(statement))));
    expect(denies.filter(({ statement }) => !(OLD_SCOPE.test(JSON.stringify(statement))
      && NEW_SCOPE.test(JSON.stringify(statement)))).map(({ id, statement }) => `${id}/${statement.Sid ?? '?'}`))
      .toStrictEqual([]);
    // The bus's three roles (reports, router, board) each deny both scopes' cost rows.
    const costRows = denies.filter(({ statement }) => statement.Sid === 'DenyCostRowWrites')
      .map(({ statement }) => statement.Condition);
    const bothScopes = { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [
      'WS#default#SPEND#20??-??', `WS#${WORKSPACE_ID}#SPEND#20??-??`,
      'WS#default#BUDGET#20??-??', `WS#${WORKSPACE_ID}#BUDGET#20??-??`] } };
    expect(costRows).toStrictEqual([bothScopes, bothScopes, bothScopes]);
    const transcripts = JSON.stringify(denies.filter(({ statement }) => statement.Sid === 'NoTranscriptsOrCheckpoints'));
    expect(['/ws/default/runs/*/*/commits/*/_transcripts/*', `/ws/${WORKSPACE_ID}/runs/*/*/commits/*/_checkpoints/*`]
      .filter((key) => !transcripts.includes(key))).toStrictEqual([]);
  });

  it("is the unflagged template once the id is spelled default again (but the export's engineering reach)", () => {
    const found: string[] = [];
    const flagged = z.looseObject({ Resources: z.record(z.string(), z.unknown()) }).parse(template('scoped').toJSON());
    const Resources = Object.fromEntries(Object.entries(flagged.Resources).map(([id, resource]) =>
      [id, withoutRetentionEnvironment(id, withoutFlagReach(id, resource, found))]));
    expect(byRole(mappedBack({ ...flagged, Resources }))).toStrictEqual(byRole(mappedBack(template('unscoped').toJSON())));
    // The export's engineering reach is there, all of it, and is all that was left out.
    const byText = (a: string, b: string) => a.localeCompare(b);
    found.sort(byText);
    expect(found).toStrictEqual([...EXPORT_REACH, ...HEARTBEAT_REACH].sort(byText));
  });

  it("keeps every role's inline policies under 10,240 characters and every managed policy under 6,144", () => {
    const sizes = documents(template('scoped')).map(({ id, document }) => ({ id, size: resolvedSize(document) }));
    // A role's inline policies count together: its own `Policies` and every AWS::IAM::Policy attached to it.
    const byRole = new Map<string, number>();
    const add = (role: string, size: number) => byRole.set(role, (byRole.get(role) ?? 0) + size);
    for (const { id, Type, Properties } of resourcesOf(template('scoped'))) {
      if (Type === 'AWS::IAM::Role') {
        for (const policy of z.array(z.looseObject({ PolicyDocument: z.unknown() })).parse(Properties?.Policies ?? [])) {
          add(JSON.stringify({ Ref: id }), resolvedSize(policy.PolicyDocument));
        }
      }
      if (Type !== 'AWS::IAM::Policy') continue;
      for (const role of z.array(z.unknown()).parse(Properties?.Roles ?? [])) {
        add(JSON.stringify(role), resolvedSize(Properties?.PolicyDocument));
      }
    }
    expect(byRole.size).toBeGreaterThan(10);
    expect([...byRole].filter(([, size]) => size >= 10240)).toStrictEqual([]);
    const managed = new Set(resourcesOf(template('scoped')).filter(({ Type }) => Type === 'AWS::IAM::ManagedPolicy')
      .map(({ id }) => id));
    expect(sizes.filter(({ id, size }) => managed.has(id) && size >= 6144)).toStrictEqual([]);
  });
});

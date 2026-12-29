/**
 * lib/utils/exact-grants.ts over the WHOLE app (bin/voc-datalake.ts, default synth): no identity-policy `Allow`
 * carries a CDK grant wildcard or a `<table>/index/*` resource, every index ARN names an index of the table it
 * is built from (cross-stack: through the producer's export), and the grants the platform's riskiest roles
 * hold are pinned exactly.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { cmkTableReadWriteKms, grantActions, GrantStatementSchema, kmsGrants, type GrantStatement } from './test-support/exact-grant-statements';
import { cleanupAssemblyDirs, synthApp, SYNTH_REGION } from './test-support/synth-app';
import { TemplateResourcesSchema } from './test-support/template-resources';
import { byCodeUnit } from './utils/compare';
import { EXACT_ACTIONS } from './utils/exact-grants';

// One synth for the file, at module level like lib/app-template-gates.test.ts (~10 s, out of process).
const RESULT = synthApp();
afterAll(cleanupAssemblyDirs);

type Statement = GrantStatement;
const DocumentSchema = z.object({ Statement: z.array(GrantStatementSchema) });
const OutputsSchema = z.record(z.string(), z.object({ Value: z.unknown(), Export: z.object({ Name: z.string() }).optional() }));
const GetAttSchema = z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) });
const IndexesSchema = z.array(z.object({ IndexName: z.string() })).optional();
const ImportedIndexSchema = z.object({
  'Fn::Join': z.tuple([z.literal(''), z.tuple([z.object({ 'Fn::ImportValue': z.string() }), z.string()])]),
});

interface Located { readonly stack: string; readonly id: string; readonly statement: Statement }

const resourcesOf = (stack: string) => TemplateResourcesSchema.parse(RESULT.template(stack).Resources ?? {});
const actionsOf = grantActions;
const listOf = (resource: unknown): unknown[] => (Array.isArray(resource) ? resource : [resource]);

// Every identity policy: a role's inline ones, and the customer-managed ones (CDK moves the statements past IAM's
// inline size limit into `<role>OverflowPolicy<n>`, an AWS::IAM::ManagedPolicy).
const STATEMENTS: Located[] = RESULT.stackNames.flatMap((stack) => Object.entries(resourcesOf(stack))
  .filter(([, resource]) => resource.Type === 'AWS::IAM::Policy' || resource.Type === 'AWS::IAM::ManagedPolicy')
  .flatMap(([id, resource]) => DocumentSchema.parse(resource.Properties.PolicyDocument).Statement
    .map((statement) => ({ stack, id, statement }))));

/** The statements of the one policy whose logical id starts with `prefix` in `stack`. */
function policy(stack: string, prefix: string): Statement[] {
  const ids = new Set(STATEMENTS.filter((s) => s.stack === stack && s.id.startsWith(prefix)).map((s) => s.id));
  expect([...ids]).toHaveLength(1);
  return STATEMENTS.filter((s) => ids.has(s.id)).map((s) => s.statement);
}

/** The statements of `role`'s default policy, of those CDK split off it when it grew past IAM's size limit
 * (`<role>OverflowPolicy<n>`), of its Denies' own policy when it names one (`<role>DeniesPolicy`,
 * lib/utils/audit-row-guard.ts `guardDeniesIn`) and (8.00.00) of a second inline policy of its own
 * (`<role>ObjectWritesPolicy`, lib/stacks/retention-object-writes.ts). */
function roleStatements(stack: string, role: string): Statement[] {
  const own = new RegExp(`^${role}(?:DefaultPolicy|OverflowPolicy\\d+|DeniesPolicy|ObjectWritesPolicy)[0-9A-F]{8}$`);
  return STATEMENTS.filter((s) => s.stack === stack && own.test(s.id)).map((s) => s.statement);
}

/** Export name → the index names of the VocCoreStack table it exports. */
function exportedTableIndexes(): Map<string, string[]> {
  const resources = resourcesOf('VocCoreStack');
  const outputs = OutputsSchema.parse(RESULT.template('VocCoreStack').Outputs ?? {});
  const map = new Map<string, string[]>();
  for (const output of Object.values(outputs)) {
    const att = GetAttSchema.safeParse(output.Value);
    const table = att.success ? resources[att.data['Fn::GetAtt'][0]] : undefined;
    if (output.Export === undefined || table?.Type !== 'AWS::DynamoDB::Table') continue;
    const names = [table.Properties.GlobalSecondaryIndexes, table.Properties.LocalSecondaryIndexes]
      .flatMap((list) => IndexesSchema.parse(list) ?? []).map((index) => index.IndexName);
    map.set(output.Export.Name, names);
  }
  return map;
}

describe('exact grants over the app', () => {
  it('no Allow carries a CDK grant wildcard or a <table>/index/* resource', () => {
    const wildcards = new Set(Object.keys(EXACT_ACTIONS));
    const offending = STATEMENTS.filter(({ statement }) => statement.Effect === 'Allow' && (
      actionsOf(statement).some((action) => wildcards.has(action))
      || JSON.stringify(statement.Resource).includes('/index/*')));
    expect(offending.map(({ stack, id }) => `${stack}/${id}`)).toStrictEqual([]);
  });

  it('no identity policy grants a version\'s tagging, by name or by wildcard (D1, 7.594.00)', () => {
    // A raw/ version tagged with the export or the voice scratch tag would expire by that tag's rule, and no code tags
    // a version: so no role's policy, a role's inline policies included, may allow s3:PutObjectVersionTagging.
    const inline = RESULT.stackNames.flatMap((stack) => Object.entries(resourcesOf(stack))
      .filter(([, resource]) => resource.Type === 'AWS::IAM::Role')
      .flatMap(([id, resource]) => z.array(z.object({ PolicyDocument: DocumentSchema })).optional()
        .parse(resource.Properties['Policies'])?.flatMap((document) => document.PolicyDocument.Statement
          .map((statement) => ({ stack, id, statement }))) ?? []));
    // Each action read as IAM reads it (`*` any run, `?` one character), so any wildcard that covers it counts.
    const grants = (action: string): boolean => new RegExp(`^${action.replace(/[.+^${}()|[\]\\]/g, '\\$&')
      .replace(/\*/g, '.*').replace(/\?/g, '.')}$`, 'i').test('s3:PutObjectVersionTagging');
    const offending = [...STATEMENTS, ...inline].filter(({ statement }) => statement.Effect === 'Allow'
      && actionsOf(statement).some(grants));
    expect(offending.map(({ stack, id }) => `${stack}/${id}`)).toStrictEqual([]);
  });

  it('every cross-stack index ARN names an index of the table behind its export', () => {
    const indexes = exportedTableIndexes();
    const seen = STATEMENTS.flatMap(({ stack, statement }) => listOf(statement.Resource).flatMap((resource) => {
      const parsed = ImportedIndexSchema.safeParse(resource);
      if (!parsed.success) return [];
      const [, [imported, suffix]] = parsed.data['Fn::Join'];
      if (!suffix.startsWith('/index/')) return [];
      return [{ stack, exportName: imported['Fn::ImportValue'], index: suffix.slice('/index/'.length) }];
    }));
    expect(seen.length).toBeGreaterThan(50);
    expect(seen.filter(({ exportName, index }) => !(indexes.get(exportName) ?? []).includes(index))).toStrictEqual([]);
    // The feedback table, granted in the API stack, is reached through every one of its indexes there.
    const feedbackExport = [...indexes.keys()].find((name) => name.includes('FeedbackTable')) ?? '';
    const feedbackIndexes = indexes.get(feedbackExport) ?? [];
    expect(feedbackIndexes.length).toBeGreaterThan(1);
    const apiIndexes = seen.filter((s) => s.stack === 'VocApiStack' && s.exportName === feedbackExport);
    expect(new Set(apiIndexes.map((s) => s.index))).toStrictEqual(new Set(feedbackIndexes));
  });

  it('a CMK-encrypted table read/write grant: exact KMS actions, the DynamoDB-only ones through DynamoDB', () => {
    // (8.00.00, G148) The role's table grant is exact (grantExactReads, no CDK read/write convenience grant left in the
    // app), so its key use is the key's own encrypt and decrypt grant, rewritten: no kms:DescribeKey, which only CDK's
    // table grants added (lib/utils/exact-grants.test.ts keeps that case on a CDK grant).
    const [unconditioned, ...throughDynamoDb] = cmkTableReadWriteKms(SYNTH_REGION);
    expect(kmsGrants(policy('VocApiStack', 'ManualImportProcessorRoleDefaultPolicy'))).toStrictEqual([
      [['kms:Decrypt', 'kms:Encrypt', 'kms:GenerateDataKey'], unconditioned?.[1] ?? null], ...throughDynamoDb]);
  });

  it('a raw-bucket read grant: s3:GetObject and s3:ListBucket only', () => {
    const s3 = policy('VocProcessingStack', 'MemoryWorkersMemoryExtractorRoleDefaultPolicy')
      .filter((statement) => actionsOf(statement).some((action) => action.startsWith('s3:')));
    expect(s3.map(actionsOf)).toStrictEqual([['s3:GetObject', 's3:ListBucket']]);
  });

  it('the retention Lambda: explicit version deletes and listing and a Deny on workspace import originals, in its own policy', () => {
    // (7.582.00) Its S3 listings, reads only, are in a policy of their own (RetentionListingsPolicy), so its own policy,
    // which keeps every delete, keeps its margin under CDK's split.
    const s3 = [...roleStatements('VocProcessingStack', 'RetentionWorkerRetentionRole'),
      ...policy('VocProcessingStack', 'RetentionWorkerRetentionListingsPolicy')]
      .filter((statement) => actionsOf(statement).some((action) => action.startsWith('s3:')))
      .map((statement) => [statement.Effect, [...actionsOf(statement)].sort(byCodeUnit)]);
    // (in any order: CDK packs a role's statements into its policy and an overflow policy by size)
    const byStatement = (a: unknown, b: unknown) => byCodeUnit(JSON.stringify(a), JSON.stringify(b));
    // Its read of the product documents (7.43.00, 7.48.00, 7.62.00) is in the erasure walks' own managed policy since
    // 7.72.00 (processing-stack-retention.test.ts); every delete stays in the role's own policy.
    // (2026-12-29) The raw archive's and Silver's deletes carry no sid since, so the synth joins them with the
    // quarantine's and the voice scratch's (one statement below), and the Silver versions' put with the whole files'.
    expect([...s3].sort(byStatement)).toStrictEqual([
      ['Deny', ['s3:DeleteObject', 's3:DeleteObjectVersion']],
      ['Allow', ['s3:ListBucketVersions']],
      // A workspace's open export upload, which an erasure that reaches the workspace aborts (a derived copy, D5).
      ['Allow', ['s3:AbortMultipartUpload']],
      ['Allow', ['s3:ListBucketMultipartUploads']],
      // With the engineering agents (on by default): an erased run's objects in voc-eng-workspace, listed by version
      // and deleted (retention-engineering-objects.ts).
      ['Allow', ['s3:ListBucketVersions']],
      ['Allow', ['s3:DeleteObjectVersion']],
      // With the voice personas (on by default in the synth's Region): the voice sessions' scratch, listed, each
      // session's evidence read, and a session citing what an erasure erased deleted (retention-voice-scratch.ts).
      ['Allow', ['s3:ListBucket', 's3:ListBucketVersions']],
      ['Allow', ['s3:GetObject']],
      // (8.00.00, G210) The quarantine, in every build: its versions listed, its messages read, and each one a run
      // reaches deleted (retention-quarantine.ts). Its delete and the voice scratch's are one statement: the same two
      // actions, no condition, so the synth's minimizePolicies merges their resources.
      ['Allow', ['s3:ListBucketVersions']],
      ['Allow', ['s3:GetObject', 's3:GetObjectVersion']],
      ['Allow', ['s3:DeleteObject', 's3:DeleteObjectVersion']],
      // (8.00.00, G91, G92) The whole-file originals, read (listings) and rewritten (retention-whole-files.ts); (the
      // owner's decision of 2026-12-27) a pending window's redacted Silver versions, put (retention-silver-redaction.test.ts).
      ['Allow', ['s3:GetObject']],
      ['Allow', ['s3:PutObject']],
    ].sort(byStatement));
  });

  /** A workspace deleter's one version-delete statement: delete, version delete and listing on exactly `prefixes`. */
  function expectVersionDeletesOn(role: string, prefixes: readonly string[]): void {
    const s3 = policy('VocApiStack', `${role}DefaultPolicy`);
    const versionDeletes = s3.filter((statement) => actionsOf(statement).includes('s3:DeleteObjectVersion'));
    expect(versionDeletes).toHaveLength(1);
    expect(versionDeletes.flatMap(actionsOf)).toStrictEqual(expect.arrayContaining(
      ['s3:DeleteObject', 's3:DeleteObjectVersion', 's3:ListBucketVersions']));
    const objectPaths = [...JSON.stringify(versionDeletes[0]?.Resource).matchAll(/"\/([^"]*)"/g)]
      .flatMap((match) => match[1] ?? []);
    expect([...objectPaths].sort(byCodeUnit)).toStrictEqual([...prefixes].sort(byCodeUnit));
  }

  // Its own literal title. With the Documents Library's (7.62.00): the deployment's library/ and one workspace id's
  // ws/{id}/library/; (7.106.00, 3h-S3b) one workspace id's projects' product documents, as the deployment's
  // projects/*/product_docs/*; (3h-S6) one workspace id's persona avatars, as the deployment's avatars/*; and (3h-S7,
  // 7.355.00) one workspace id's prototypes, as the deployment's prototypes/*; and with the voice personas (on by default
  // in the synth's Region) a voice session's scratch, the deployment's and one workspace id's (api-voice-sessions.ts).
  it('the workspace deleter ProjectsLambdaRole: version deletes and listing on exactly its prefixes, never raw/', () => {
    expectVersionDeletesOn('ProjectsLambdaRole', ['avatars/*', 'library/*', 'projects/*/product_docs/*', 'prototypes/*',
      'scratch/voice/*', 'ws/ws_??????????????????????????/avatars/*', 'ws/ws_??????????????????????????/library/*',
      'ws/ws_??????????????????????????/projects/*/product_docs/*', 'ws/ws_??????????????????????????/prototypes/*',
      'ws/ws_??????????????????????????/scratch/voice/*']);
  });

  it.each([
    ['PersonaGeneratorRole', ['avatars/*', 'ws/ws_??????????????????????????/avatars/*']],
    ['SettingsLambdaRole', ['company-context/design/logo_preview_*', 'company-context/design/icons_*',
      'ws/ws_??????????????????????????/company-context/design/logo_preview_*',
      'ws/ws_??????????????????????????/company-context/design/icons_*']],
  ])('the workspace deleter %s: version deletes and listing on exactly its prefixes, never raw/', (role, prefixes) => {
    expectVersionDeletesOn(role, prefixes);
  });
});

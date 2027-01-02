import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import * as cdk from 'aws-cdk-lib';
import { describe, it, expect, beforeAll } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';
import {
  ABORT_MULTIPART_DAYS,
  ACCESS_LOGS_NONCURRENT_VERSION_DAYS,
  EXPORT_EXPIRATION_DAYS,
  EXPORT_NONCURRENT_VERSION_DAYS,
  EXPORT_TAG_KEY,
  RAW_BUCKET_WORKSPACE_PREFIXES,
  APPEND_ONLY_PREFIXES,
  ENGINEERING_CACHE_EXPIRATION_DAYS,
  engineeringDenyKeysOf,
  engineeringGrantScopesOf,
  engineeringKeys,
  engineeringKeysOf,
  RAW_LAYER_PREFIX,
  SILVER_HISTORY_PREFIX,
  SCRATCH_EXPIRATION_DAYS,
  WEBSITE_NONCURRENT_VERSION_DAYS,
  WORKSPACE_DATA_PREFIX,
  WORKSPACE_DESIGN_PREFIX,
  WORKSPACE_EXPORTS_PREFIX,
  WORKSPACE_ID_PATTERN,
  WORKSPACE_RAW_LAYER_PREFIX,
  WORKSPACE_SILVER_HISTORY_PREFIX,
  WORKSPACE_MEMORY_IMPORTS_PREFIX,
  VOICE_SCRATCH_TAG_KEY,
  VOICE_SCRATCH_TAG_VALUE,
  WORKSPACE_VOICE_SCRATCH_PREFIX,
  QUARANTINE_PREFIX,
  WORKSPACE_QUARANTINE_PREFIX,
} from './core-buckets';
import { DESIGN_ICONS_PREFIX, LOGO_PREVIEW_PREFIX } from './design-capture';
import { WORKSPACE_RAW_EMAIL_PREFIX } from './email-intake';
import { DEFAULT_ENGINEERING_SCOPE } from '../utils/engineering-workspace';
import { bucketByLogicalIdPrefix, synthCoreTemplate } from '../test-support/core-stack-fixture';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { itemAt } from '../test-support/guards';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_ACCOUNT, SYNTH_REGION, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { VOICE_SCRATCH_PREFIX } from '../utils/voice-personas';

/** The pseudo-parameters as the fixtures deploy them (core-stack-fixture.ts, processing-stack-fixture.ts). */
const PSEUDO: Readonly<Record<string, string>> = {
  'AWS::AccountId': SYNTH_ACCOUNT, 'AWS::Region': SYNTH_REGION, 'AWS::Partition': 'aws',
};

/** A template value of literals, pseudo-parameter Refs and Fn::Joins, as the string it deploys as. */
function resolved(value: unknown): string {
  if (typeof value === 'string') return value;
  const ref = z.object({ Ref: z.string() }).safeParse(value);
  if (ref.success) {
    const pseudo = PSEUDO[ref.data.Ref];
    if (pseudo === undefined) throw new Error(`not a pseudo-parameter: ${ref.data.Ref}`);
    return pseudo;
  }
  const [separator, parts] = z.object({ 'Fn::Join': z.tuple([z.string(), z.array(z.unknown())]) }).parse(value)['Fn::Join'];
  return parts.map(resolved).join(separator);
}

/** The one cache deny of the raw bucket's policy, with `protectData` as `protect` and the deployment `prefix`. */
function cacheDeny(protect: 'true' | 'false', prefix?: string): Record<string, unknown> {
  const statements = rawBucketStatements(synthCoreTemplate({ engineeringAgents: 'true', protectData: protect }, prefix))
    .filter((statement) => statement['Sid'] === 'DenyEngineeringCacheWritesButTheWriters');
  expect(statements).toHaveLength(1);
  return itemAt(statements, 0);
}

/** The principals the cache deny exempts (its `ArnNotEquals` on `aws:PrincipalArn`). */
function exempted(statement: Record<string, unknown>): unknown[] {
  return z.object({ ArnNotEquals: z.object({ 'aws:PrincipalArn': z.array(z.unknown()) }) })
    .parse(statement['Condition']).ArnNotEquals['aws:PrincipalArn'];
}

/** The ARN of the checkout cache writer's role as VocProcessingStack, with the deployment `prefix`, creates it. */
function writerRoleArn(prefix: string | undefined): string {
  const roles = Object.values(synthProcessingTemplate({ context: { engineeringAgents: 'true' }, deploymentPrefix: prefix })
    .findResources('AWS::IAM::Role'))
    .map((role) => role.Properties?.RoleName)
    .filter((name) => JSON.stringify(name ?? '').includes('voc-engineering-cache'));
  expect(roles).toHaveLength(1);
  return `arn:aws:iam::${SYNTH_ACCOUNT}:role/${resolved(roles[0])}`;
}

/**
 * The deny's exemption is the role the writer runs as, exactly: both stacks take its name from
 * core-buckets.ts engineeringCacheWriterRoleName, with the deployment's prefix or without one.
 */
describe.each([undefined, 'stg'])('the raw bucket\'s cache deny, deployment prefix %s', (prefix) => {
  it('exempts exactly the ARN of the writer\'s role VocProcessingStack creates (protectData on: nothing else)', () => {
    const expected = writerRoleArn(prefix);
    expect(exempted(cacheDeny('true', prefix)).map(resolved)).toStrictEqual([expected]);
    expect(expected).toMatch(prefix === undefined ? /:role\/voc-engineering-cache-/ : /:role\/stg-voc-engineering-cache-/);
  }, SYNTH_TIMEOUT_MS);
});

/** The raw data bucket's bucket-policy statements in `template`. */
function rawBucketStatements(template: Template): Record<string, unknown>[] {
  const policies = Object.values(template.findResources('AWS::S3::BucketPolicy'))
    .filter((policy) => JSON.stringify(policy.Properties?.Bucket).includes('RawDataBucket'));
  expect(policies).toHaveLength(1);
  return z.array(z.record(z.string(), z.unknown())).parse(itemAt(policies, 0).Properties?.PolicyDocument?.Statement);
}

/** One workspace id in an IAM pattern, spelt out: `ws_` and 26 `?` (29 characters, lambda/shared/workspace_ids.py). */
const ONE_WORKSPACE = 'ws_??????????????????????????';

describe('the workspace id in an IAM pattern', () => {
  it('is exactly one id: ws_ and one ? per ULID character, never *', () => {
    expect(WORKSPACE_ID_PATTERN).toBe(ONE_WORKSPACE);
    expect(ONE_WORKSPACE).toHaveLength(29);
    // IAM's `?` is one character of any kind: the pattern matches a real id, and nothing longer or shorter.
    const asRegExp = new RegExp(`^${WORKSPACE_ID_PATTERN.replaceAll('?', '.')}$`);
    const ids = ['ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/x'];
    expect(ids.map((id) => asRegExp.test(id))).toStrictEqual([true, false, false]);
  });
});

/**
 * Every core bucket is versioned (recover from an accidental overwrite/delete —
 * AWS S3 security best practice), and versioning is bounded: dropping the
 * lifecycle half silently turns it into unbounded storage growth, dropping the
 * versioning half makes a delete unrecoverable again. Same contract as the
 * S3-import bucket in ingestion-stack.test.ts.
 */
describe('VocCoreStack bucket versioning', () => {
  const VersionedBucketSchema = z.object({
    Properties: z.object({
      VersioningConfiguration: z.object({ Status: z.string() }),
      LifecycleConfiguration: z.object({ Rules: z.array(z.record(z.string(), z.unknown())) }),
    }),
  });

  let template: Template;
  beforeAll(() => {
    template = synthCoreTemplate();
  }, SYNTH_TIMEOUT_MS);

  function versionedBucket(prefix: string): z.infer<typeof VersionedBucketSchema> {
    return VersionedBucketSchema.parse(bucketByLogicalIdPrefix(template, prefix)[1]);
  }

  it.each(['AccessLogsBucket', 'RawDataBucket', 'WebsiteBucket'])('%s has versioning enabled', (prefix) => {
    expect(versionedBucket(prefix).Properties.VersioningConfiguration).toStrictEqual({ Status: 'Enabled' });
  });

  it('pins the noncurrent-version retention windows', () => {
    expect({
      website: WEBSITE_NONCURRENT_VERSION_DAYS,
      accessLogs: ACCESS_LOGS_NONCURRENT_VERSION_DAYS,
      abortMultipart: ABORT_MULTIPART_DAYS,
      scratch: SCRATCH_EXPIRATION_DAYS,
    }).toStrictEqual({ website: 30, accessLogs: 30, abortMultipart: 7, scratch: 2 });
  });

  it('WebsiteBucket expires noncurrent versions, aborts stale uploads and clears delete markers', () => {
    expect(versionedBucket('WebsiteBucket').Properties.LifecycleConfiguration.Rules).toStrictEqual([
      {
        Id: 'version-hygiene',
        Status: 'Enabled',
        NoncurrentVersionExpiration: { NoncurrentDays: WEBSITE_NONCURRENT_VERSION_DAYS },
        AbortIncompleteMultipartUpload: { DaysAfterInitiation: ABORT_MULTIPART_DAYS },
      },
      { Id: 'remove-expired-delete-markers', Status: 'Enabled', ExpiredObjectDeleteMarker: true },
    ]);
  });

  const SCRATCH_RULE = {
    Id: 'scratch-expiry', Status: 'Enabled', Prefix: 'scratch/', ExpirationInDays: SCRATCH_EXPIRATION_DAYS,
    NoncurrentVersionExpiration: { NoncurrentDays: SCRATCH_EXPIRATION_DAYS },
  };
  // A workspace export's objects (docs/multi-workspace.md "Export and delete"), matched by their tag alone: the
  // bucket policy refuses that tag outside `ws/{ws}/exports/` (DenyExportTagOutsideExports, below), so the rule
  // never reaches raw/ or silver/ (D1). A deliberate change of this suite: until phase 4 only scratch/ expired.
  const EXPORT_RULE = {
    Id: 'export-expiry', Status: 'Enabled', TagFilters: [{ Key: EXPORT_TAG_KEY, Value: 'true' }],
    ExpirationInDays: EXPORT_EXPIRATION_DAYS, NoncurrentVersionExpiration: { NoncurrentDays: EXPORT_NONCURRENT_VERSION_DAYS },
  };

  // A voice session's scratch, the deployment's or a workspace's (the owner's "Fix it first", 12-13), matched by its
  // tag alone: the bucket policy refuses that tag outside the two voice scratch prefixes (DenyVoiceScratchTagOutsideIt,
  // below), so the rule never reaches raw/ or silver/ (D1); the writers tag every object, and since 7.594.00 the
  // bucket refuses a write there without the tag (DenyVoiceScratchWithoutItsTag, below).
  const VOICE_SCRATCH_RULE = {
    Id: 'voice-scratch-expiry', Status: 'Enabled', TagFilters: [{ Key: VOICE_SCRATCH_TAG_KEY, Value: 'voice' }],
    ExpirationInDays: SCRATCH_EXPIRATION_DAYS, NoncurrentVersionExpiration: { NoncurrentDays: SCRATCH_EXPIRATION_DAYS },
  };
  const TAG_RULE_IDS = [EXPORT_RULE.Id, VOICE_SCRATCH_RULE.Id];
  // The engineering agents' repository caches (on by default; the next describe pins the rule and what it may reach).
  const ENGINEERING_CACHE_RULE = {
    Id: 'engineering-cache-expiry', Status: 'Enabled', Prefix: 'engineering/cache/',
    ExpirationInDays: ENGINEERING_CACHE_EXPIRATION_DAYS, NoncurrentVersionExpiration: { NoncurrentDays: 1 },
  };

  it('pins the voice scratch window: 2 days, scratch/\'s, under the deployment\'s place and a workspace\'s', () => {
    expect([VOICE_SCRATCH_TAG_KEY, VOICE_SCRATCH_TAG_VALUE, SCRATCH_EXPIRATION_DAYS]).toStrictEqual(['voc-scratch', 'voice', 2]);
    expect(WORKSPACE_VOICE_SCRATCH_PREFIX).toBe(`ws/${ONE_WORKSPACE}/scratch/voice/`);
  });

  it('pins the export windows: 10 days for an export (its link window is 7), 1 day for its old version', () => {
    expect([EXPORT_TAG_KEY, EXPORT_EXPIRATION_DAYS, EXPORT_NONCURRENT_VERSION_DAYS]).toStrictEqual(['voc-export', 10, 1]);
    expect(WORKSPACE_EXPORTS_PREFIX).toBe(`ws/${ONE_WORKSPACE}/exports/`);
  });

  it('RawDataBucket keeps every version outside scratch/, the tagged exports and the engineering caches: no workspace noncurrent rule (deletes remove their versions)', () => {
    expect(versionedBucket('RawDataBucket').Properties.LifecycleConfiguration.Rules).toStrictEqual([
      { Id: 'abort-incomplete-uploads', Status: 'Enabled',
        AbortIncompleteMultipartUpload: { DaysAfterInitiation: ABORT_MULTIPART_DAYS } },
      { Id: 'remove-expired-delete-markers', Status: 'Enabled', ExpiredObjectDeleteMarker: true },
      SCRATCH_RULE,
      EXPORT_RULE,
      VOICE_SCRATCH_RULE,
      ENGINEERING_CACHE_RULE,
    ]);
    expect(RAW_BUCKET_WORKSPACE_PREFIXES).toStrictEqual(
      ['avatars/', 'company-context/', 'engineering/', 'library/', 'memory-imports/', 'projects/', 'prototypes/',
        'scratch/']);
  });

  it('every expiring rule is a prefix rule, the export tag rule or the voice scratch tag rule, never a tag rule of any other tag', () => {
    const rules = versionedBucket('RawDataBucket').Properties.LifecycleConfiguration.Rules;
    const tagged = rules.filter((rule) => 'TagFilters' in rule);
    expect(tagged).toStrictEqual([EXPORT_RULE, VOICE_SCRATCH_RULE]);
    expect(tagged.every((rule) => !('Prefix' in rule))).toBe(true);
  });

  it.each(APPEND_ONLY_PREFIXES)('no raw-bucket lifecycle rule can expire anything under %s (kept forever)', (layer) => {
    const rules = versionedBucket('RawDataBucket').Properties.LifecycleConfiguration.Rules;
    const expiring = rules.filter((rule) => 'NoncurrentVersionExpiration' in rule || 'ExpirationInDays' in rule
      || 'ExpirationDate' in rule || 'Transitions' in rule || 'NoncurrentVersionTransitions' in rule);
    // A lifecycle prefix is literal: a workspace layer (`ws/{ws}/raw/`) is reached by any rule on `ws/` or below it.
    // The two tag rules have no prefix: the bucket policy keeps their tags off every append-only layer (below).
    const literal = layer.split('*')[0] ?? layer;
    for (const rule of expiring.filter((candidate) => !TAG_RULE_IDS.includes(String(candidate['Id'])))) {
      const prefix = z.string().parse(rule['Prefix']);
      expect(prefix.startsWith(literal) || literal.startsWith(prefix), String(rule['Id'])).toBe(false);
    }
  });

  it('no raw-bucket lifecycle rule reaches the workspaces\' root ws/ (their raw/ and silver/ are kept forever)', () => {
    const rules = versionedBucket('RawDataBucket').Properties.LifecycleConfiguration.Rules;
    const prefixed = rules.filter((rule) => typeof rule['Prefix'] === 'string')
      .map((rule) => z.string().parse(rule['Prefix']));
    expect(prefixed.filter((prefix) => prefix.startsWith(WORKSPACE_DATA_PREFIX) || WORKSPACE_DATA_PREFIX.startsWith(prefix)))
      .toStrictEqual([]);
    expect(prefixed).toStrictEqual(['scratch/', 'engineering/cache/']);
  });

  it('never expires current raw-data versions outside scratch/, the tagged exports and the engineering caches (raw customer data is kept forever)', () => {
    const rules = versionedBucket('RawDataBucket').Properties.LifecycleConfiguration.Rules;
    expect(rules.filter((rule) => 'ExpirationInDays' in rule || 'ExpirationDate' in rule))
      .toStrictEqual([SCRATCH_RULE, EXPORT_RULE, VOICE_SCRATCH_RULE, ENGINEERING_CACHE_RULE]);
  });
});

/**
 * With the engineering agents (on by default) only the repository caches expire; the runs' objects are kept until an expiry that
 * writes its AUDIT#delete row exists (TENETS.md D5); nothing else about the raw bucket changes.
 */
describe('VocCoreStack raw bucket with the engineering agents', () => {
  const RulesSchema = z.object({
    Properties: z.object({ LifecycleConfiguration: z.object({ Rules: z.array(z.record(z.string(), z.unknown())) }) }),
  });
  let rules: Record<string, unknown>[];
  beforeAll(() => {
    const found = Object.entries(synthCoreTemplate({ engineeringAgents: 'true' }).findResources('AWS::S3::Bucket'))
      .filter(([logicalId]) => logicalId.startsWith('RawDataBucket'));
    rules = RulesSchema.parse(itemAt(found, 0)[1]).Properties.LifecycleConfiguration.Rules;
  }, SYNTH_TIMEOUT_MS);

  it('expires only the caches, at 30 days with their noncurrent versions a day later; never the runs\' objects', () => {
    expect(ENGINEERING_CACHE_EXPIRATION_DAYS).toBe(30);
    expect(rules.filter((rule) => String(rule['Id']).startsWith('engineering-'))).toStrictEqual([
      { Id: 'engineering-cache-expiry', Status: 'Enabled', Prefix: 'engineering/cache/', ExpirationInDays: 30,
        NoncurrentVersionExpiration: { NoncurrentDays: 1 } },
    ]);
    const prefixes = rules.map((rule) => rule['Prefix']).filter((prefix) => typeof prefix === 'string');
    // Where the runtime wrote its runs' objects before voc-eng-workspace: no rule may expire them either.
    const oldRuns = 'engineering/runs/';
    expect(prefixes.filter((prefix) => oldRuns.startsWith(prefix) || prefix.startsWith(oldRuns)))
      .toStrictEqual([]);
  });

  it('lets no principal put or delete under engineering/cache/ but those its condition exempts', () => {
    const statement = cacheDeny('false');
    expect({ ...statement, Resource: undefined, Condition: undefined }).toStrictEqual({
      Sid: 'DenyEngineeringCacheWritesButTheWriters', Effect: 'Deny', Principal: { AWS: '*' },
      Action: ['s3:DeleteObject*', 's3:PutObject*'], Resource: undefined, Condition: undefined,
    });
    expect(JSON.stringify(statement['Resource'])).toContain('"/engineering/cache/*"');
    expect(Object.keys(z.record(z.string(), z.unknown()).parse(statement['Condition']))).toStrictEqual(['ArnNotEquals']);
  });

  it('exempts, without protectData, the writer\'s role VocProcessingStack creates and the stack\'s auto-delete provider', () => {
    const [writer, autoDelete, ...others] = exempted(cacheDeny('false'));
    expect(resolved(writer)).toBe(writerRoleArn(undefined));
    expect(autoDelete).toStrictEqual({
      'Fn::GetAtt': [expect.stringMatching(/^CustomS3AutoDeleteObjectsCustomResourceProviderRole/), 'Arn'],
    });
    expect(others).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);

  it('has no such deny without the engineering agents', () => {
    expect(rawBucketStatements(synthCoreTemplate(ENGINEERING_OFF))
      .filter((statement) => statement['Sid'] === 'DenyEngineeringCacheWritesButTheWriters')).toStrictEqual([]);
  });

  it.each(APPEND_ONLY_PREFIXES)('still expires nothing under %s', (layer) => {
    const prefixes = rules.map((rule) => rule['Prefix']).filter((prefix) => typeof prefix === 'string');
    expect(prefixes.filter((prefix) => prefix.startsWith(layer) || layer.startsWith(prefix))).toStrictEqual([]);
  });
});

/**
 * The engineering workspace bucket (lambda/engineering/workspace/): only with the engineering agents; private,
 * KMS-encrypted, versioned and access-logged like the raw bucket; no lifecycle rule expires anything in it (TENETS.md
 * D5: the transcripts' expiry is voc-retention's, each delete recorded first, 8.00.00).
 */
describe('VocCoreStack engineering workspace bucket', () => {
  const workspaceBuckets = (template: Template) => Object.entries(template.findResources('AWS::S3::Bucket'))
    .filter(([logicalId]) => logicalId.startsWith('EngineeringWorkspaceBucket'));

  it('is absent with the engineering agents off', () => {
    expect(workspaceBuckets(synthCoreTemplate(ENGINEERING_OFF))).toStrictEqual([]);
  });

  it('is private, on the stack key, versioned and logged; expires nothing, current or noncurrent', () => {
    const found = workspaceBuckets(synthCoreTemplate({ engineeringAgents: 'true' }));
    expect(found).toHaveLength(1);
    const props = z.looseObject({ Properties: z.record(z.string(), z.unknown()) }).parse(itemAt(found, 0)[1]).Properties;
    expect(props).toMatchObject({
      BucketEncryption: { ServerSideEncryptionConfiguration: [{ ServerSideEncryptionByDefault: { SSEAlgorithm: 'aws:kms' } }] },
      PublicAccessBlockConfiguration: {
        BlockPublicAcls: true, BlockPublicPolicy: true, IgnorePublicAcls: true, RestrictPublicBuckets: true,
      },
      VersioningConfiguration: { Status: 'Enabled' },
      LoggingConfiguration: { LogFilePrefix: 'engineering-workspace-bucket/' },
    });
    const rules = z.object({ Rules: z.array(z.record(z.string(), z.unknown())) })
      .parse(props['LifecycleConfiguration']).Rules;
    // Only the no-data hygiene: abandoned multipart uploads and expired delete markers.
    expect(rules).toStrictEqual([
      { Id: 'abort-incomplete-uploads', Status: 'Enabled', AbortIncompleteMultipartUpload: { DaysAfterInitiation: 7 } },
      { Id: 'remove-expired-delete-markers', Status: 'Enabled', ExpiredObjectDeleteMarker: true },
    ]);
  });

  it('refuses, for every principal, any write that could overwrite an object (no If-None-Match)', () => {
    const template = synthCoreTemplate({ engineeringAgents: 'true' });
    const policies = Object.values(template.findResources('AWS::S3::BucketPolicy'))
      .filter((policy) => JSON.stringify(policy.Properties?.Bucket).includes('EngineeringWorkspaceBucket'));
    const denies = z.array(z.looseObject({ Sid: z.string().optional() }))
      .parse(itemAt(policies, 0).Properties?.PolicyDocument?.Statement)
      .filter((statement) => statement.Sid === 'DenyWorkspaceWritesWithoutIfNoneMatch');
    expect(denies).toMatchObject([{
      Effect: 'Deny', Principal: { AWS: '*' }, Action: 's3:PutObject',
      Condition: { Null: { 's3:if-none-match': 'true' }, Bool: { 's3:ObjectCreationOperation': 'true' } },
    }]);
    expect(JSON.stringify(denies[0]?.['Resource'])).toContain('"/*"');
  });

  it('pins the repositories\' partitions to the workspace, never the agent memory\'s repository partitions (7.58.00)', () => {
    // IAM's StringLike: `*` any run of characters, `?` one. 'WS#*#REPO#*' matched 'WS#default#AMEM#REPO#<connection>'
    // too, so the Agents API's KnowledgeDecisions and the runtime's TenetsDrafts could write repository memory.
    const { repoPartitions } = engineeringKeys(DEFAULT_ENGINEERING_SCOPE);
    const like = new RegExp(`^${repoPartitions.replace(/[.+^${}()|[\]\\]/g, '\\$&')
      .replaceAll('*', '.*').replaceAll('?', '.')}$`);
    expect([repoPartitions, engineeringKeys('ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA').repoPartitions])
      .toStrictEqual(['WS#default#REPO#*', 'WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#REPO#*']);
    expect(like.test('WS#default#REPO#conn-1')).toBe(true);
    for (const memory of ['WS#default#AMEM#REPO#conn-1', 'WS#default#AMEM#ROLE#conn-1#fixer', 'WS#other#REPO#conn-1']) {
      expect(like.test(memory)).toBe(false);
    }
    const model = readFileSync(join(__dirname, '../../lambda/engineering/agent_memory/model.py'), 'utf8');
    expect(model).toContain("return f'WS#{ws}#AMEM#REPO#{self.connection}'");   // (the key the pattern must miss)
  });

  it('keeps the workspace key layout of lambda/engineering/workspace/layout.py', () => {
    expect(DEFAULT_ENGINEERING_SCOPE).toBe('default');
    const layout = readFileSync(join(__dirname, '../../lambda/engineering/workspace/layout.py'), 'utf8');
    expect(layout).toContain("f'ws/{_check(_WS, ws, \"workspace\")}/reports/");
    expect(layout).toContain("(parts[0], parts[2], parts[5]) != ('ws', 'runs', 'commits')");
  });

  it('reads the workspace of identity.py from shared/engineering_scope.py at use time, default `default`', () => {
    const identity = readFileSync(join(__dirname, '../../lambda/engineering/connectors/identity.py'), 'utf8');
    // (8.00.00: identity.py reads the request's or run's scope at use time, `current_scope`: `default`, a workspace
    // id, or with -c engineeringWorkspace the default workspace's id; the grants name `default` and any one workspace
    // id's shape, engineeringGrantScopesOf)
    expect(identity).toMatch(/^def current_ws\(\) -> str:$/m);
    expect(identity).toMatch(/^ {4}return current_scope\(\)$/m);
    const scope = readFileSync(join(__dirname, '../../lambda/shared/engineering_scope.py'), 'utf8');
    expect(scope).toMatch(new RegExp(`^DEFAULT_ENGINEERING_SCOPE: Final = '${DEFAULT_ENGINEERING_SCOPE}'$`, 'm'));
    expect(scope).toMatch(/^ENGINEERING_SCOPE: Final = engineering_workspace\(\)$/m);
  });

  it('names `default` and one workspace id\'s exact shape in every grant, and the id\'s alone with the flag (8.00.00)', () => {
    const app = (context: Record<string, string>) => new cdk.App({ context });
    const one = WORKSPACE_ID_PATTERN;
    expect(engineeringGrantScopesOf(app({}))).toStrictEqual(['default', one]);
    expect(engineeringGrantScopesOf(app({ engineeringWorkspace: 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA' }))).toStrictEqual([one]);
    expect(engineeringKeysOf(app({}), (keys) => keys.reports)).toStrictEqual(['ws/default/reports/*', `ws/${one}/reports/*`]);
    // A Deny names every scope, the flag's id among them and M2's `default` originals.
    expect(engineeringDenyKeysOf((keys) => keys.transcripts)).toStrictEqual(
      ['ws/default/runs/*/*/commits/*/_transcripts/*', `ws/${one}/runs/*/*/commits/*/_transcripts/*`]);
  });
});

/**
 * The bronze layer is write-once at the bucket, not only in our code: a PutObject (or
 * CompleteMultipartUpload) under raw/ without If-None-Match is denied for every principal,
 * multipart parts exempted as AWS documents
 * (https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes-enforce.html).
 */
describe('VocCoreStack raw bucket policy', () => {
  const StatementSchema = z.looseObject({ Sid: z.string().optional() });
  const PolicySchema = z.object({
    Properties: z.object({
      Bucket: z.object({ Ref: z.string() }),
      PolicyDocument: z.object({ Statement: z.array(StatementSchema) }),
    }),
  });

  it('denies a raw/ write without If-None-Match to everyone', () => {
    const template = synthCoreTemplate();
    const policies = Object.values(template.findResources('AWS::S3::BucketPolicy'))
      .map((resource) => PolicySchema.parse(resource).Properties)
      .filter((policy) => policy.Bucket.Ref.startsWith('RawDataBucket'));
    expect(policies).toHaveLength(1);
    const statements = itemAt(policies, 0).PolicyDocument.Statement
      .filter((statement) => statement.Sid === 'DenyRawWritesWithoutIfNoneMatch');
    expect(statements).toHaveLength(1);
    const statement = itemAt(statements, 0);
    expect({ ...statement, Resource: undefined }).toStrictEqual({
      Sid: 'DenyRawWritesWithoutIfNoneMatch',
      Effect: 'Deny',
      Principal: { AWS: '*' },
      Action: 's3:PutObject',
      Condition: { Null: { 's3:if-none-match': 'true' }, Bool: { 's3:ObjectCreationOperation': 'true' } },
      Resource: undefined,
    });
    const resources = JSON.stringify(statement['Resource']);
    // Each workspace's layers by name too: the plugin ingestors write ws/{ws}/raw/ (D1 holds per workspace).
    const covered = [...APPEND_ONLY_PREFIXES.map((prefix) => `/${prefix}*`), `/ws/${ONE_WORKSPACE}/raw/*`, `/ws/${ONE_WORKSPACE}/silver/*`];
    expect(covered.filter((resource) => !resources.includes(resource))).toStrictEqual([]);
  });

  /** The raw bucket policy's statement `sid`, exactly one. */
  function rawStatement(sid: string): z.infer<typeof StatementSchema> {
    const policies = Object.values(synthCoreTemplate().findResources('AWS::S3::BucketPolicy'))
      .map((resource) => PolicySchema.parse(resource).Properties)
      .filter((policy) => policy.Bucket.Ref.startsWith('RawDataBucket'));
    const statements = itemAt(policies, 0).PolicyDocument.Statement.filter((statement) => statement.Sid === sid);
    expect(statements).toHaveLength(1);
    return itemAt(statements, 0);
  }

  /** The raw bucket policy's one DenyExportTagOutsideExports statement. */
  const exportTagDeny = (): z.infer<typeof StatementSchema> => rawStatement('DenyExportTagOutsideExports');

  it('denies the export tag on any key outside a workspace\'s exports, to everyone', () => {
    const statement = exportTagDeny();
    expect({ ...statement, NotResource: undefined }).toStrictEqual({
      Sid: 'DenyExportTagOutsideExports',
      Effect: 'Deny',
      Principal: { AWS: '*' },
      Action: ['s3:PutObject', 's3:PutObjectTagging'],
      Condition: { 'ForAnyValue:StringEquals': { 's3:RequestObjectTagKeys': EXPORT_TAG_KEY } },
      NotResource: undefined,
    });
  });

  it('denies a copy of any workspace\'s export object to a key outside one workspace\'s exports (it would carry the tag)', () => {
    const statement = rawStatement('DenyExportCopiesOutsideExports');
    expect({ ...statement, NotResource: undefined }).toStrictEqual({
      Sid: 'DenyExportCopiesOutsideExports', Effect: 'Deny', Principal: { AWS: '*' }, Action: 's3:PutObject',
      Condition: { StringLike: { 's3:x-amz-copy-source': [
        `*ws/${ONE_WORKSPACE}/exports/*`, `*ws%2F${ONE_WORKSPACE}%2Fexports%2F*`, `*ws%2f${ONE_WORKSPACE}%2fexports%2f*`,
      ] } }, NotResource: undefined,
    });
    expect(JSON.stringify(statement['NotResource'])).toContain(`/ws/${ONE_WORKSPACE}/exports/*`);
  });

  it('excepts exactly one workspace id\'s exports from that Deny, never ws/*/exports/*', () => {
    const statement = exportTagDeny();
    // One workspace id in the exception, never `ws/*/exports/*` (IAM's `*` would also match ws/{ws}/raw/exports/…).
    const notResource = JSON.stringify(statement['NotResource']);
    expect(notResource).toContain(`/ws/${ONE_WORKSPACE}/exports/*`);
    expect(notResource).not.toContain('/ws/*/');
    expect(statement).not.toHaveProperty('Resource');
  });

  /** A workspace id of the shape WORKSPACE_ID_PATTERN matches (made up). */
  const A_WORKSPACE = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';

  /** The key patterns of a statement's exceptions: each NotResource entry's literal tail after the bucket's ARN. */
  const exceptionPatterns = (notResource: unknown): string[] => [notResource].flat().map((entry) => {
    const parts = z.object({ 'Fn::Join': z.tuple([z.string(), z.array(z.unknown())]) }).parse(entry)['Fn::Join'][1];
    return z.string().parse(parts.at(-1)).replace(/^\//, '');
  });

  /** Whether IAM's resource glob `pattern` (`*` any run, `?` one character) matches `key`. */
  const iamMatches = (pattern: string, key: string): boolean => new RegExp(`^${pattern
    .replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.')}$`).test(key);

  const VOICE_PLACES = ['/scratch/voice/*', `/ws/${ONE_WORKSPACE}/scratch/voice/*`];
  const placesOf = (resources: unknown): string[] => VOICE_PLACES.filter((place) => JSON.stringify(resources).includes(`"${place}"`));

  it('denies the voice scratch tag on any key outside the two voice scratch prefixes, to everyone', () => {
    const statement = rawStatement('DenyVoiceScratchTagOutsideIt');
    expect({ ...statement, NotResource: undefined }).toStrictEqual({
      Sid: 'DenyVoiceScratchTagOutsideIt', Effect: 'Deny', Principal: { AWS: '*' },
      Action: ['s3:PutObject', 's3:PutObjectTagging'],
      Condition: { 'ForAnyValue:StringEquals': { 's3:RequestObjectTagKeys': VOICE_SCRATCH_TAG_KEY } },
      NotResource: undefined,
    });
    expect(placesOf(statement['NotResource'])).toStrictEqual(VOICE_PLACES);
    expect(JSON.stringify(statement['NotResource'])).not.toContain('/ws/*/');
  });

  it('refuses tagging a raw/ version with the voice scratch tag or the export tag, to everyone (D1)', () => {
    // (7.594.00, found by its review and fixed; its deploy fix) Each tag's expiry rule matches the tag alone, so a raw/
    // object or version tagged either way would expire. An object's tagging: both tag-outside denies refuse it, and
    // raw/ is outside both exceptions. A version's: nothing in the app tags or untags one (exact-grants.ts drops
    // grantPut's PutObjectVersionTagging), so both are denied in the whole bucket, to everyone, with no condition (the
    // tag-outside denies' request-tag condition stays on the object actions, which S3 accepts it on).
    const statements = rawBucketStatements(synthCoreTemplate());
    // Each key matched as IAM matches it against the statement's exceptions (NotResource): none of the append-only
    // layers, at the root or in a workspace, is excepted; each exception's own place is (so the match is not vacuous).
    const LAYERS = ['raw/x.json', 'silver/x.json', `ws/${A_WORKSPACE}/raw/x.json`, `ws/${A_WORKSPACE}/silver/x.json`];
    const OWN = new Map([['DenyExportTagOutsideExports', `ws/${A_WORKSPACE}/exports/x.zip`],
      ['DenyVoiceScratchTagOutsideIt', 'scratch/voice/s/evidence.json']]);
    expect(statements.filter((candidate) => OWN.has(String(candidate['Sid']))).map((statement) => {
      const excepted = (key: string): boolean => exceptionPatterns(statement['NotResource']).some((pattern) => iamMatches(pattern, key));
      return [statement['Sid'], statement['Effect'], JSON.stringify(statement['Principal']), LAYERS.filter(excepted),
        excepted(OWN.get(String(statement['Sid'])) ?? '')];
    })).toStrictEqual([
      ['DenyExportTagOutsideExports', 'Deny', '{"AWS":"*"}', [], true],
      ['DenyVoiceScratchTagOutsideIt', 'Deny', '{"AWS":"*"}', [], true],
    ]);
    // The version deny: every key in the bucket (the object ARN's tail is `/*` alone), no condition.
    expect(statements.filter((candidate) => candidate['Sid'] === 'DenyVersionTagging').map((statement) => [
      statement['Effect'], JSON.stringify(statement['Principal']), statement['Action'], statement['Condition'],
      exceptionPatterns(statement['Resource'])])).toStrictEqual([
      ['Deny', '{"AWS":"*"}', ['s3:DeleteObjectVersionTagging', 's3:PutObjectVersionTagging'], undefined, ['*']],
    ]);
  });

  it('denies every write in the two voice scratch prefixes without the voice scratch tag, to everyone', () => {
    // (7.594.00, train 60; its deploy fix) The relay and the projects API tag every voice object since train 59's
    // deploy, so a write there without `voc-scratch=voice` (absent or another value: StringNotEquals matches both) is
    // refused, whoever asks; removing an object's tags there (which would take it out of the expiry rule) is refused in
    // a statement of its own, with no condition (S3 refuses a request-tag condition on an action that takes none); a
    // version's tagging is denied everywhere (the D1 test). Both name the two places alone.
    const statements = rawBucketStatements(synthCoreTemplate())
      .filter((candidate) => ['DenyVoiceScratchWithoutItsTag', 'DenyVoiceScratchTagRemoval'].includes(String(candidate['Sid'])));
    expect(statements.map((statement) => ({ ...statement, Resource: undefined }))).toStrictEqual([{
      Sid: 'DenyVoiceScratchWithoutItsTag', Effect: 'Deny', Principal: { AWS: '*' },
      Action: ['s3:PutObject', 's3:PutObjectTagging'],
      Condition: { StringNotEquals: { [`s3:RequestObjectTag/${VOICE_SCRATCH_TAG_KEY}`]: VOICE_SCRATCH_TAG_VALUE } },
      Resource: undefined,
    }, {
      Sid: 'DenyVoiceScratchTagRemoval', Effect: 'Deny', Principal: { AWS: '*' }, Action: 's3:DeleteObjectTagging',
      Resource: undefined,
    }]);
    for (const statement of statements) {
      const resources: unknown[] = [statement['Resource']].flat();
      expect([placesOf(resources), resources.length, JSON.stringify(resources).includes('/ws/*/')])
        .toStrictEqual([VOICE_PLACES, 2, false]);
    }
  });

  it('puts a request-tag condition only on PutObject and PutObjectTagging, in every VocCoreStack bucket policy (S3 refused one on tag removal)', () => {
    // (7.594.00's deploy fix) S3 refused 7.594.00's raw bucket policy at deploy ("Conditions do not apply to
    // combination of actions and resources in statement"): a request-tag condition key on DeleteObjectTagging and
    // DeleteObjectVersionTagging, which take none. Synth and the pins passed, so this holds every statement of the core
    // stack's bucket policies (the raw bucket's among them) that names s3:RequestObjectTag/<key> or s3:RequestObjectTagKeys to the two actions this repo has
    // deployed such a condition on (train 59 on b-). It is stricter than S3 (which also takes the keys on
    // PutObjectVersionTagging): a new action under such a condition is shown on a deploy first, then added here.
    const DEPLOYED_UNDER_A_REQUEST_TAG = new Set(['s3:PutObject', 's3:PutObjectTagging']);
    const template = synthCoreTemplate();
    const wrong = Object.values(template.findResources('AWS::S3::BucketPolicy'))
      .flatMap((policy) => z.array(z.record(z.string(), z.unknown())).parse(policy.Properties?.PolicyDocument?.Statement))
      .filter((statement) => /s3:RequestObjectTag/.test(JSON.stringify(statement['Condition'] ?? {})))
      .flatMap((statement) => [statement['Action']].flat().filter((action) => !DEPLOYED_UNDER_A_REQUEST_TAG.has(String(action)))
        .map((action) => `${String(statement['Sid'])}: ${String(action)}`));
    expect(wrong).toStrictEqual([]);
  });

  it('denies a copy of a voice scratch object to a key outside the voice scratch (it would carry the tag)', () => {
    const statement = rawStatement('DenyVoiceScratchCopiesOutsideIt');
    expect({ ...statement, NotResource: undefined }).toStrictEqual({
      Sid: 'DenyVoiceScratchCopiesOutsideIt', Effect: 'Deny', Principal: { AWS: '*' }, Action: 's3:PutObject',
      Condition: { StringLike: { 's3:x-amz-copy-source': ['*scratch/voice/*', '*scratch%2Fvoice%2F*', '*scratch%2fvoice%2f*'] } },
      NotResource: undefined,
    });
    expect(placesOf(statement['NotResource'])).toStrictEqual(VOICE_PLACES);
  });

  it('covers exactly the append-only layers: raw/ (bronze), silver/ (Silver history) and quarantine/, at the root and per workspace', () => {
    // (8.00.00, G210) and the quarantine, at the root and per workspace: write-once, never expired.
    expect(APPEND_ONLY_PREFIXES).toStrictEqual(['raw/', 'silver/', `ws/${ONE_WORKSPACE}/raw/`, `ws/${ONE_WORKSPACE}/silver/`,
      'quarantine/', `ws/${ONE_WORKSPACE}/quarantine/`]);
    expect([QUARANTINE_PREFIX, WORKSPACE_QUARANTINE_PREFIX])
      .toStrictEqual(['quarantine/', `${WORKSPACE_DATA_PREFIX}${WORKSPACE_ID_PATTERN}/quarantine/`]);
    expect([WORKSPACE_RAW_LAYER_PREFIX, WORKSPACE_SILVER_HISTORY_PREFIX])
      .toStrictEqual([`${WORKSPACE_DATA_PREFIX}${WORKSPACE_ID_PATTERN}/${RAW_LAYER_PREFIX}`, `${WORKSPACE_DATA_PREFIX}${WORKSPACE_ID_PATTERN}/${SILVER_HISTORY_PREFIX}`]);
  });
});

/**
 * Every prefix a stack grants on the raw data bucket is either raw/ (no expiry) or a known workspace
 * prefix (RAW_BUCKET_WORKSPACE_PREFIXES). Read from the stack SOURCES (every
 * `rawDataBucket.grant*(…)` / `rawDataBucket.arnForObjects(…)` argument, string constants
 * resolved), so a new prefix is a deliberate addition to that list.
 */
describe('raw bucket prefixes in lib/stacks', () => {
  const stacksDir = __dirname;
  const sources = readdirSync(stacksDir)
    .filter((file) => file.endsWith('.ts') && !file.endsWith('.test.ts'))
    .map((file) => readFileSync(join(stacksDir, file), 'utf-8'));
  // Built from WORKSPACE_ID_PATTERN (a template, which the literal scan below cannot read): its value as imported.
  const constants = new Map<string, string>([
    ['WORKSPACE_RAW_LAYER_PREFIX', WORKSPACE_RAW_LAYER_PREFIX],
    ['WORKSPACE_SILVER_HISTORY_PREFIX', WORKSPACE_SILVER_HISTORY_PREFIX],
    ['WORKSPACE_MEMORY_IMPORTS_PREFIX', WORKSPACE_MEMORY_IMPORTS_PREFIX],
    ['WORKSPACE_EXPORTS_PREFIX', WORKSPACE_EXPORTS_PREFIX],
    ['WORKSPACE_DESIGN_PREFIX', WORKSPACE_DESIGN_PREFIX],
    // Built from their names in a design prefix (design-capture.ts, part 2b).
    ['LOGO_PREVIEW_PREFIX', LOGO_PREVIEW_PREFIX],
    ['DESIGN_ICONS_PREFIX', DESIGN_ICONS_PREFIX],
    // A utils/ constant the stacks import (7.69.00, voice-relay.ts), which the scan of lib/stacks cannot see.
    ['VOICE_SCRATCH_PREFIX', VOICE_SCRATCH_PREFIX],
    // A workspace's voice scratch (the owner's "Fix it first", 12-13): voice-relay.ts, built from WORKSPACE_ID_PATTERN.
    ['WORKSPACE_VOICE_SCRATCH_PREFIX', WORKSPACE_VOICE_SCRATCH_PREFIX],
    // A workspace's quarantine (8.00.00, G210), built from WORKSPACE_ID_PATTERN.
    ['WORKSPACE_QUARANTINE_PREFIX', WORKSPACE_QUARANTINE_PREFIX],
    // (8.00.00) A workspace's inbound email's raw copies (email-intake.ts), built from WORKSPACE_RAW_LAYER_PREFIX.
    ['WORKSPACE_RAW_EMAIL_PREFIX', WORKSPACE_RAW_EMAIL_PREFIX],
  ]);
  for (const source of sources) {
    for (const match of source.matchAll(/const ([A-Z][A-Z0-9_]*) = '([^']*)'/g)) {
      const [, name, value] = match;
      if (name !== undefined && value !== undefined) constants.set(name, value);
    }
  }
  /** Loop variables over raw/ whole-upload prefixes (retention-worker.ts `WHOLE_UPLOAD_PREFIXES`). */
  const RAW_ONLY_IDENTIFIERS = new Set(['prefix']);

  function grantedPrefixes(): string[] {
    const prefixes: string[] = [];
    for (const source of sources) {
      for (const call of source.matchAll(/rawDataBucket\.(?:grant\w*|arnForObjects)\(([^)]*)\)/g)) {
        const args = call[1] ?? '';
        const literal = /['`]([a-z][^'`$]*)/.exec(args)?.[1];
        const constant = /`\$\{(\w+)\}/.exec(args)?.[1];
        if (literal !== undefined) prefixes.push(literal);
        else if (constant !== undefined && RAW_ONLY_IDENTIFIERS.has(constant)) prefixes.push(RAW_LAYER_PREFIX);
        else if (constant !== undefined) prefixes.push(z.string().parse(constants.get(constant)));
      }
    }
    return prefixes;
  }

  it('finds the grants it checks', () => {
    expect(grantedPrefixes().length).toBeGreaterThan(10);
  });

  it('names only raw/ or a known workspace prefix', () => {
    const known: readonly string[] = [
      RAW_LAYER_PREFIX, SILVER_HISTORY_PREFIX, QUARANTINE_PREFIX, WORKSPACE_DATA_PREFIX, ...RAW_BUCKET_WORKSPACE_PREFIXES,
    ];
    const tops = [...new Set(grantedPrefixes().map((prefix) => `${prefix.split('/')[0] ?? ''}/`))];
    expect(tops.filter((top) => !known.includes(top))).toStrictEqual([]);
  });
});

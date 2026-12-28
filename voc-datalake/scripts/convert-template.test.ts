/**
 * scripts/convert-template.mjs turns the synthesized templates into Workshop Studio templates, rewriting the
 * synth's region and account into `${AWS::Region}` / `${AWS::AccountId}`. CloudFormation accepts only a literal
 * string as a template's `Description` ("Every Description member must be a string"), so that rewrite must leave
 * the Description alone: a VocWebSearchStack Description naming its region once came out as an `Fn::Sub` and
 * failed the Workshop Studio build. The script runs `main()` on import, so it runs here in a child process, on a
 * scratch `cdk.out`.
 */
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { defined } from '../lib/test-support/guards';

const SCRIPT = path.resolve(__dirname, 'convert-template.mjs');
const SectionSchema = z.record(z.string(), z.object({ Description: z.unknown().optional() })).optional();
const ConvertedSchema = z.object({
  Description: z.unknown().optional(),
  Parameters: SectionSchema,
  Outputs: SectionSchema,
  Resources: z.record(z.string(), z.object({ Properties: z.record(z.string(), z.unknown()) })),
});

let dir = '';

beforeEach(() => {
  dir = mkdtempSync(path.join(tmpdir(), 'convert-template-'));
  mkdirSync(path.join(dir, 'cdk.out'));
});

afterEach(() => {
  rmSync(dir, { recursive: true, force: true });
});

/** Convert one scratch stack: the script's exit status, its output, and the written file's text (null when none). */
function convertRaw(template: Record<string, unknown>): { status: number; output: string; text: string | null } {
  writeFileSync(path.join(dir, 'cdk.out', 'Stack.template.json'), JSON.stringify(template));
  writeFileSync(path.join(dir, 'cdk.out', 'Stack.assets.json'), JSON.stringify({ files: {} }));
  const run = spawnSync(process.execPath, [SCRIPT, 'Stack'], { cwd: dir, encoding: 'utf8', timeout: 30_000 });
  const out = path.join(dir, 'Workshop', 'static', 'cfn', 'Stack.json');
  return { status: run.status ?? -1, output: `${run.stdout}${run.stderr}`, text: existsSync(out) ? readFileSync(out, 'utf8') : null };
}

/** Convert one scratch stack and return its Workshop template. */
function convert(template: Record<string, unknown>): z.infer<typeof ConvertedSchema> {
  const { status, output, text } = convertRaw(template);
  expect(status, output).toBe(0);
  const json: unknown = JSON.parse(text ?? '');
  return ConvertedSchema.parse(json);
}

const QUEUE_ARN = 'arn:aws:sqs:us-east-1:123456789012:queue';
/** A one-resource template, with the given top-level fields. */
const stack = (fields: Record<string, unknown> = {}): Record<string, unknown> => ({
  ...fields,
  Parameters: {},
  Resources: { Topic: { Type: 'AWS::SNS::Topic', Properties: { Arn: QUEUE_ARN } } },
});

describe('convert-template.mjs', () => {
  it('keeps a Description that names the synth region as a literal string', () => {
    const description = 'VoC Data Lake - AI Enablement and us-east-1 resources';
    const converted = convert(stack({ Description: description }));
    expect(converted.Description).toBe(description);
  });

  it('still makes the region and account of resource properties portable', () => {
    const converted = convert(stack({ Description: 'plain' }));
    expect(converted.Resources.Topic?.Properties.Arn).toStrictEqual({ 'Fn::Sub': 'arn:aws:sqs:${AWS::Region}:${AWS::AccountId}:queue' });
  });

  it('never reads twelve digits inside a longer token as the account: an export name hash keeps its digits', () => {
    // A CDK cross-stack export's name ends in a hash that can hold a 12-digit run (`…4AC3508647701744`). Read as the
    // account, its imports became Fn::Sub strings that no longer named the exporting stack's export.
    const exportName = 'VocCoreStack:ExportsOutputRefWorkspacesTable4AC3508647701744';
    const { status, output, text } = convertRaw({
      Parameters: {},
      Resources: {
        Topic: { Type: 'AWS::SNS::Topic', Properties: { Arn: QUEUE_ARN, Table: { 'Fn::ImportValue': exportName } } },
        Other: { Type: 'AWS::SNS::Topic', Properties: { Table: { 'Fn::ImportValue': exportName } } },
      },
      Outputs: { ExportsOutputRefWorkspacesTable4AC3508647701744: { Value: 'table', Export: { Name: exportName } } },
    });
    expect(status, output).toBe(0);
    const short = text?.match(/VocCoreStack:x[A-Za-z0-9]{10}/g) ?? [];
    // Both imports and the export carry the same short name, and no account rewrite touched any of them.
    expect([short.length, new Set(short).size]).toStrictEqual([3, 1]);
    expect(text).not.toContain('4AC${AWS::AccountId}');
    expect(ConvertedSchema.parse(JSON.parse(text ?? '')).Resources.Topic?.Properties.Arn)
      .toStrictEqual({ 'Fn::Sub': 'arn:aws:sqs:${AWS::Region}:${AWS::AccountId}:queue' });
  });

  it('leaves a template without a Description without one', () => {
    const converted = convert(stack());
    expect(converted.Description).toBeUndefined();
  });

  it('keeps Parameter and Output Descriptions that name the synth region as literal strings', () => {
    const description = 'Endpoint in us-east-1';
    const converted = convert({
      ...stack(),
      Parameters: { Region: { Type: 'String', Description: description } },
      Outputs: { Url: { Description: description, Value: QUEUE_ARN } },
    });
    expect(converted.Parameters?.Region?.Description).toBe(description);
    expect(converted.Outputs?.Url?.Description).toBe(description);
  });

  it('writes the template compact: one line, the same content as the indented form', () => {
    const { text } = convertRaw(stack({ Description: 'plain' }));
    expect(text).not.toBeNull();
    expect(text).not.toContain('\n');
    const parsed: unknown = JSON.parse(text ?? '');
    expect(JSON.stringify(parsed)).toBe(text);
    expect(ConvertedSchema.parse(parsed).Resources.Topic?.Properties.Arn).toStrictEqual({ 'Fn::Sub': 'arn:aws:sqs:${AWS::Region}:${AWS::AccountId}:queue' });
  });

  /** A template of about `bytes` bytes: one resource whose property is a long literal string. */
  const sized = (bytes: number): Record<string, unknown> => ({
    Parameters: {},
    Resources: { Topic: { Type: 'AWS::SNS::Topic', Properties: { DisplayName: 'x'.repeat(bytes) } } },
  });

  it('refuses a template past CloudFormation\'s 1,000,000-byte limit, writing nothing and exiting non-zero', () => {
    const { status, output, text } = convertRaw(sized(1_000_001));
    expect(status).toBe(1);
    expect(output).toMatch(/Stack: .* of 1,000,000 bytes, past CloudFormation's template limit/);
    expect(text).toBeNull();
  });

  it('converts a template at 90% of the limit with a warning', () => {
    const { status, output, text } = convertRaw(sized(950_000));
    expect(status, output).toBe(0);
    expect(output).toMatch(/Stack: .* of 1,000,000 bytes, near CloudFormation's template limit/);
    expect(text).not.toBeNull();
  });

  it('converts a small template without a warning', () => {
    const { status, output } = convertRaw(stack({ Description: 'plain' }));
    expect(status, output).toBe(0);
    expect(output).not.toMatch(/near CloudFormation's template limit/);
  });

  it('fails the conversion when an import names no converted stack\'s export', () => {
    const { status, output } = convertRaw({
      Parameters: {},
      Resources: { Topic: { Type: 'AWS::SNS::Topic', Properties: { Table: { 'Fn::ImportValue': 'Stack:Missing' } } } },
    });
    expect(status).toBe(1);
    expect(output).toContain('imports no converted stack exports (the deploy would fail): Stack:Missing');
  });
});

// The lossless compaction (scripts/compact-template.mjs), run by the converter on every workshop template.
const LooseResource = z.looseObject({ Type: z.string(), Properties: z.record(z.string(), z.unknown()).optional() });
const CompactedSchema = z.object({
  Metadata: z.unknown().optional(),
  Resources: z.record(z.string(), LooseResource),
  Outputs: z.record(z.string(), z.looseObject({ Value: z.unknown(), Export: z.object({ Name: z.unknown() }).optional() })).optional(),
});

/** Convert the named stacks of `stacks` together (one converter run), each template as the converter writes it. */
function convertStacks(stacks: Record<string, Record<string, unknown>>): Record<string, z.infer<typeof CompactedSchema>> {
  for (const [name, template] of Object.entries(stacks)) {
    writeFileSync(path.join(dir, 'cdk.out', `${name}.template.json`), JSON.stringify({ Parameters: {}, ...template }));
    writeFileSync(path.join(dir, 'cdk.out', `${name}.assets.json`), JSON.stringify({ files: {} }));
  }
  const run = spawnSync(process.execPath, [SCRIPT, ...Object.keys(stacks)], { cwd: dir, encoding: 'utf8', timeout: 30_000 });
  expect(run.status, `${run.stdout}${run.stderr}`).toBe(0);
  return Object.fromEntries(Object.keys(stacks).map((name) => {
    const json: unknown = JSON.parse(readFileSync(path.join(dir, 'Workshop', 'static', 'cfn', `${name}.json`), 'utf8'));
    return [name, CompactedSchema.parse(json)];
  }));
}

/** One stack's resources, converted; `Properties.Value` of each is the fragment under test. */
function convertValues(values: Record<string, unknown>, extra: Record<string, unknown> = {}): z.infer<typeof CompactedSchema> {
  const resources = Object.fromEntries(Object.entries(values).map(([id, value]) =>
    [id, { Type: 'AWS::SSM::Parameter', Properties: { Type: 'String', Value: value } }]));
  return convertStack({ Resources: { ...resources, ...extra } });
}

/** One template, converted alone as the stack `Stack`. */
const convertStack = (template: Record<string, unknown>): z.infer<typeof CompactedSchema> =>
  defined(convertStacks({ Stack: template }).Stack, 'the converted Stack');

const valueOf = (template: z.infer<typeof CompactedSchema>, id: string): unknown => template.Resources[id]?.Properties?.Value;
const join = (parts: unknown[], delimiter = ''): Record<string, unknown> => ({ 'Fn::Join': [delimiter, parts] });
const PARTITION = { Ref: 'AWS::Partition' };
const BUCKET = { Type: 'AWS::S3::Bucket', Properties: {} };

describe('convert-template.mjs compaction: Fn::Join as Fn::Sub', () => {
  it('writes an IAM ARN of literals and pseudo parameters as one Fn::Sub string', () => {
    const converted = convertValues({
      Arn: join(['arn:', PARTITION, ':dynamodb:', { Ref: 'AWS::Region' }, ':', { Ref: 'AWS::AccountId' }, ':table/voc-', { Ref: 'AWS::URLSuffix' }]),
    });
    expect(valueOf(converted, 'Arn')).toStrictEqual({ 'Fn::Sub': 'arn:${AWS::Partition}:dynamodb:${AWS::Region}:${AWS::AccountId}:table/voc-${AWS::URLSuffix}' });
  });

  it('names a resource Ref and a GetAtt inline, with the delimiter between the parts', () => {
    const converted = convertValues({
      Both: join([{ 'Fn::GetAtt': ['Bucket', 'Arn'] }, { Ref: 'Bucket' }, 'tail'], '/'),
    }, { Bucket: BUCKET });
    expect(valueOf(converted, 'Both')).toStrictEqual({ 'Fn::Sub': '${Bucket.Arn}/${Bucket}/tail' });
  });

  it('keeps an Fn::ImportValue as a variable of the Sub, never inline', () => {
    const converted = convertValues({ Mixed: join(['arn:', PARTITION, ':s3:::', { 'Fn::ImportValue': 'Other:BucketName' }, '/*']) });
    expect(valueOf(converted, 'Mixed')).toStrictEqual({
      'Fn::Sub': ['arn:${AWS::Partition}:s3:::${v0}/*', { v0: { 'Fn::ImportValue': 'Other:BucketName' } }],
    });
  });

  it('escapes a literal ${ (an IAM policy variable) as ${!', () => {
    const converted = convertValues({ Tagged: join(['arn:', PARTITION, ':s3:::bucket/ws/${aws:PrincipalTag/ws}/*']) });
    expect(valueOf(converted, 'Tagged')).toStrictEqual({ 'Fn::Sub': 'arn:${AWS::Partition}:s3:::bucket/ws/${!aws:PrincipalTag/ws}/*' });
  });

  it('writes a Join of literals as the literal it makes', () => {
    expect(valueOf(convertValues({ Text: join(['a', 'b', 'c'], ',') }), 'Text')).toBe('a,b,c');
  });

  it('leaves a Join it cannot write exactly: an Fn::If part, AWS::NoValue, a dotted attribute, a list', () => {
    const fragments = {
      If: join(['x', { 'Fn::If': ['Cond', 'a', 'b'] }, PARTITION]),
      NoValue: join(['x', { Ref: 'AWS::NoValue' }]),
      Dotted: join(['x', { 'Fn::GetAtt': ['Bucket', 'Endpoint.Address'] }]),
      List: { 'Fn::Join': [',', { 'Fn::GetAZs': '' }] },
    };
    const converted = convertValues(fragments, { Bucket: BUCKET });
    for (const [id, fragment] of Object.entries(fragments)) expect(valueOf(converted, id), id).toStrictEqual(fragment);
  });

  it('leaves a container-image Lambda\'s code alone: no S3 bucket or key beside its ImageUri (cfn-lint W2533)', () => {
    const code = { ImageUri: 'example.dkr.ecr.example.amazonaws.com/repo:tag' };
    const converted = convertStack({
      Resources: { Fn: { Type: 'AWS::Lambda::Function', Properties: { PackageType: 'Image', Code: code } } },
    });
    expect(converted.Resources.Fn?.Properties?.Code).toStrictEqual(code);
  });

  it('names the asset prefix inline in a Lambda code key', () => {
    const converted = convertStack({ Resources: { Fn: { Type: 'AWS::Lambda::Function', Properties: { Code: { S3Bucket: 'cdk-assets', S3Key: 'abc.zip' } } } } });
    expect(converted.Resources.Fn?.Properties?.Code).toStrictEqual({ S3Bucket: { Ref: 'AssetBucket' }, S3Key: { 'Fn::Sub': '${AssetPrefix}abc.zip' } });
  });

  it('never rewrites a resource property Description', () => {
    const description = join(['Made in ', { Ref: 'AWS::Region' }]);
    const converted = convertStack({ Resources: { Fn: { Type: 'AWS::SSM::Parameter', Properties: { Type: 'String', Value: 'v', Description: description } } } });
    expect(converted.Resources.Fn?.Properties?.Description).toStrictEqual(description);
  });

  it('writes an Output value as a Sub too', () => {
    const converted = convertStack({ Resources: { Bucket: BUCKET }, Outputs: { Url: { Value: join(['https://', { Ref: 'Bucket' }, '.s3.', { Ref: 'AWS::URLSuffix' }]) } } });
    expect(converted.Outputs?.Url?.Value).toStrictEqual({ 'Fn::Sub': 'https://${Bucket}.s3.${AWS::URLSuffix}' });
  });
});

describe('convert-template.mjs compaction: dependencies, policies, exports, metadata', () => {
  const role = { Type: 'AWS::IAM::Role', Properties: { AssumeRolePolicyDocument: {} } };
  const fn = (dependsOn: unknown, properties: Record<string, unknown>): Record<string, unknown> =>
    ({ Type: 'AWS::SQS::Queue', DependsOn: dependsOn, Properties: properties });

  it('drops a DependsOn the properties already reference, and a repeated one, and keeps the rest', () => {
    const converted = convertStack({
      Resources: {
        Role: role, Other: role, Third: role,
        ByGetAtt: fn(['Role', 'Other', 'Other'], { Role: { 'Fn::GetAtt': ['Role', 'Arn'] } }),
        BySub: fn('Role', { Name: { 'Fn::Sub': 'x-${Role}' } }),
        InIf: fn('Third', { Role: { 'Fn::If': ['Cond', { Ref: 'Third' }, 'none'] } }),
      },
    });
    expect(converted.Resources.ByGetAtt?.DependsOn).toBe('Other');
    expect(converted.Resources.BySub).not.toHaveProperty('DependsOn');
    expect(converted.Resources.InIf?.DependsOn).toBe('Third');
  });

  it('drops a Delete/Delete pair (CloudFormation\'s default) and keeps every other policy', () => {
    const withPolicies = (type: string, deletion: string, replace: string): Record<string, unknown> =>
      ({ Type: type, DeletionPolicy: deletion, UpdateReplacePolicy: replace, Properties: {} });
    const converted = convertStack({
      Resources: {
        Default: withPolicies('AWS::S3::Bucket', 'Delete', 'Delete'),
        Retained: withPolicies('AWS::S3::Bucket', 'Retain', 'Retain'),
        Mixed: withPolicies('AWS::S3::Bucket', 'Retain', 'Delete'),
        Database: withPolicies('AWS::RDS::DBCluster', 'Delete', 'Delete'),
      },
    });
    const policies = (id: string): unknown[] => [converted.Resources[id]?.DeletionPolicy, converted.Resources[id]?.UpdateReplacePolicy];
    expect(policies('Default')).toStrictEqual([undefined, undefined]);
    expect(policies('Retained')).toStrictEqual(['Retain', 'Retain']);
    expect(policies('Mixed')).toStrictEqual(['Retain', 'Delete']);
    expect(policies('Database')).toStrictEqual(['Delete', 'Delete']);
  });

  it('gives a CDK cross-stack export a short name, a hash of the old one, that the importing stack matches', () => {
    const exportName = 'Core:ExportsOutputFnGetAttTableArn0123ABCD';
    const converted = convertStacks({
      Core: { Resources: { Table: BUCKET }, Outputs: {
        ExportsOutputFnGetAttTableArn0123ABCD: { Value: { 'Fn::GetAtt': ['Table', 'Arn'] }, Export: { Name: exportName } },
        Named: { Value: 'kept', Export: { Name: 'VocFrontendDomainName' } },
      } },
      Api: { Resources: { Param: { Type: 'AWS::SSM::Parameter', Properties: { Type: 'String', Value: { 'Fn::ImportValue': exportName } } } } },
    });
    const outputs = Object.entries(defined(converted.Core?.Outputs, 'the Core outputs'));
    const [shortId, shortOutput] = defined(outputs.find(([id]) => id !== 'Named'), 'the renamed export');
    const shortName = String(shortOutput.Export?.Name);
    expect(shortName).toMatch(/^Core:x[A-Za-z0-9]{10}$/);
    expect(converted.Api?.Resources.Param?.Properties?.Value).toStrictEqual({ 'Fn::ImportValue': shortName });
    expect({ shortId, value: shortOutput.Value }).toStrictEqual({ shortId: shortName.split(':')[1], value: { 'Fn::GetAtt': ['Table', 'Arn'] } });
    expect(Object.fromEntries(outputs).Named?.Export?.Name).toBe('VocFrontendDomainName');
  });

  it('strips every non-functional annotation and leaves the properties as they were', () => {
    const properties = { Type: 'String', Value: 'v', Description: 'kept' };
    const converted = convertStack({
      Metadata: { 'AWS::CloudFormation::Interface': { ParameterGroups: [] }, 'cdk_nag': { rules_to_suppress: [] } },
      Resources: {
        Param: { Type: 'AWS::SSM::Parameter', Metadata: { 'aws:cdk:path': 'Stack/Param/Resource', 'aws:asset:path': 'asset.x', cdk_nag: {} }, Properties: properties },
        CDKMetadata: { Type: 'AWS::CDK::Metadata', Properties: { Analytics: 'v2:deflate64:x' } },
      },
      });
    expect(converted.Metadata).toStrictEqual({ 'AWS::CloudFormation::Interface': { ParameterGroups: [] } });
    expect(converted.Resources.Param).toStrictEqual({ Type: 'AWS::SSM::Parameter', Properties: properties });
    expect(converted.Resources).not.toHaveProperty('CDKMetadata');
  });
});

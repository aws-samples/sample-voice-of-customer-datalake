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
});

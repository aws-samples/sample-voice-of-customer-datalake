/**
 * The scrapers API's read of when each connector and scraper last imported (lambda/shared/connector_last_import.py):
 * its role may BatchGetItem voc-watermarks' `_last_run` keys only (the deployment's and a workspace's), in
 * one statement, and the Lambda is handed the table's name.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';
import { apiTemplate } from '../test-support/api-stack-template';
import { IamPolicySchema, roleStatements } from '../test-support/iam-statements';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { LAST_RUN_WATERMARK_KEYS } from './api-data-lambdas';

beforeAll(() => {
  apiTemplate();
}, SYNTH_TIMEOUT_MS);

const ROLE = 'ScrapersLambdaRole';
const FunctionSchema = z.object({ Properties: z.object({
  Handler: z.string().optional(), Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional(),
}) });

/** The scrapers role's statements as written (with their Sid and Condition). */
function rawStatements() {
  return Object.entries(apiTemplate().findResources('AWS::IAM::Policy'))
    .filter(([id]) => id.startsWith(ROLE))
    .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement);
}

describe('the scrapers API reads the last-run watermarks', () => {
  it('may BatchGetItem voc-watermarks by name, held to the _last_run keys', () => {
    const grant = rawStatements().find((s) => s.Sid === 'ScrapersLastImports');
    expect(grant).toMatchObject({
      Action: 'dynamodb:BatchGetItem',
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...LAST_RUN_WATERMARK_KEYS] }, Null: { 'dynamodb:LeadingKeys': 'false' } },
    });
    expect(JSON.stringify(grant?.Resource)).toContain('table/voc-watermarks-');
    expect(LAST_RUN_WATERMARK_KEYS.every((key) => key.endsWith('_last_run'))).toBe(true);
    // (8.00.00) a workspace's keys under one workspace id, never `WS#*#`, whose `*` also matches `#`
    expect(LAST_RUN_WATERMARK_KEYS.filter((key) => key.startsWith('WS#'))
      .every((key) => key.startsWith(`WS#ws_${'?'.repeat(26)}#`))).toBe(true);
  });

  it('touches voc-watermarks in no other statement', () => {
    const others = roleStatements(apiTemplate(), ROLE, { byIdPrefix: true })
      .filter((s) => s.resource.includes('voc-watermarks'));
    expect(others.map((s) => s.actions)).toStrictEqual([['dynamodb:BatchGetItem']]);
  });

  it('is handed WATERMARKS_TABLE', () => {
    const scrapers = Object.values(apiTemplate().findResources('AWS::Lambda::Function'))
      .map((resource) => FunctionSchema.safeParse(resource))
      .flatMap((parsed) => (parsed.success ? [parsed.data.Properties] : []))
      .find((p) => p.Handler === 'scrapers_handler.lambda_handler');
    expect(JSON.stringify(scrapers?.Environment?.Variables.WATERMARKS_TABLE)).toContain('voc-watermarks-');
  });
});

/**
 * voc-retention and the email inbox's per-sender counter rows (the fix of TENETS.md D5's row of 7.447.00;
 * lambda/jobs/retention/email_senders.py): the worker is handed voc-watermarks and may only delete there, by key, the
 * inbox's sender rows (the deployment's and one workspace id's), and in voc-aggregates one workspace id's watermark
 * directory beside the test responses' and the boards' partitions. No GetItem, Query, Scan or write of voc-watermarks.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { roleStatements } from '../test-support/iam-statements';
import { findWorkerFunction } from '../test-support/worker-function';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

const worker = () => findWorkerFunction(template, 'voc-retention-');
const statements = () => roleStatements(template, worker().Role['Fn::GetAtt'][0]);
const ONE_WORKSPACE = `WS#ws_${'?'.repeat(26)}`;

describe('voc-retention reaches the email inbox\'s sender rows', () => {
  it('is handed voc-watermarks (EMAIL_SENDERS_TABLE)', () => {
    expect(JSON.stringify(worker().Environment.Variables.EMAIL_SENDERS_TABLE)).toMatch(/Watermarks/);
  });

  it('holds two statements on voc-watermarks: DeleteItem on the sender, content and copies rows, BatchGetItem on the copies rows (8.00.00)', () => {
    const onWatermarks = statements().filter((s) => /Watermarks/.test(s.resource)
      && s.actions.some((a) => a.startsWith('dynamodb:')));
    expect(onWatermarks.map((s) => [s.effect, s.actions[0]]).sort((a, b) => byCodeUnit(a.join(), b.join()))).toStrictEqual([
      ['Allow', 'dynamodb:BatchGetItem'], ['Allow', 'dynamodb:DeleteItem']]);
    expect(onWatermarks.every((s) => s.actions.length === 1)).toBe(true);
    const kinds = (names: string[]) => names.flatMap((kind) => [`email_intake#${kind}#*`,
      `${ONE_WORKSPACE}#email_intake#${kind}#*`]);
    expect(JSON.stringify(template.toJSON())).toContain(JSON.stringify({
      Action: 'dynamodb:DeleteItem',
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...kinds(['sender']),
        ...kinds(['content', 'copies', 'rawcopies'])] } },
    }).slice(0, -1));
    expect(JSON.stringify(template.toJSON())).toContain(JSON.stringify({
      Action: 'dynamodb:BatchGetItem',
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': kinds(['copies', 'rawcopies']) } },
    }).slice(0, -1));
  });

  it('deletes in a workspace\'s senders\' listing (8.00.00) and, for the rows of before it, its watermark directory, with the aggregates\' one key-pinned delete', () => {
    const json = JSON.stringify(template.toJSON());
    expect(json).toContain(JSON.stringify({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
      'BRIEFCITE', `${ONE_WORKSPACE}#BRIEFCITE`,
      'FEEDBACK_FORM_TEST', `${ONE_WORKSPACE}#FEEDBACK_FORM_TEST`, `${ONE_WORKSPACE}#EMAIL_SENDER_KEYS`,
      `${ONE_WORKSPACE}#WATERMARK_KEYS`, 'PRIORITIZATION', `${ONE_WORKSPACE}#PRIORITIZATION`, 'PRIORITIZATION_BALLOTS',
      `${ONE_WORKSPACE}#PRIORITIZATION_BALLOTS`, 'IDENTITY#*', 'USERFLAGS#*', 'ENRICH_PENDING',
      `${ONE_WORKSPACE}#ENRICH_PENDING`] } }));
  });
});

/**
 * The engineering agents' transcripts' expiry (8.01.00, G124; lib/stacks/retention-engineering-transcripts.ts;
 * lambda/jobs/retention/engineering_transcripts.py): with the engineering agents, one daily rule invokes voc-retention
 * with `{mode: 'engineering_transcripts'}` and the worker is told the lifetime, 365 days unless
 * `-c engineeringTranscriptDays` says otherwise; anything but a whole number of days from 1 to 36,500 fails the synth.
 */
import * as cdk from 'aws-cdk-lib';
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import {
  DEFAULT_ENGINEERING_TRANSCRIPT_DAYS,
  ENGINEERING_TRANSCRIPT_DAYS_CONTEXT,
  engineeringTranscriptDays,
} from './retention-engineering-transcripts';

let engineering: Template;
beforeAll(() => {
  engineering = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: true } });
}, SYNTH_TIMEOUT_MS);

/** A construct whose app holds `value` as the context key, when given. */
function scopeWith(value?: unknown): cdk.Stack {
  const app = new cdk.App(value === undefined ? {} : { context: { [ENGINEERING_TRANSCRIPT_DAYS_CONTEXT]: value } });
  return new cdk.Stack(app, 'Transcripts');
}

describe('the engineering transcripts\' lifetime (8.01.00)', () => {
  it('is 365 days unless set', () => {
    expect(engineeringTranscriptDays(scopeWith())).toBe(DEFAULT_ENGINEERING_TRANSCRIPT_DAYS);
    expect(DEFAULT_ENGINEERING_TRANSCRIPT_DAYS).toBe(365);
  });

  it.each([['30', 30], [90, 90], ['36500', 36_500]])('takes %s as %s days', (value, days) => {
    expect(engineeringTranscriptDays(scopeWith(value))).toBe(days);
  });

  it.each(['0', '-1', '1.5', 'a year', '36501', true])('refuses %s', (value) => {
    expect(() => engineeringTranscriptDays(scopeWith(value))).toThrow(/whole number of days/);
  });

  it('starts once a day, with the mode, and tells the worker the lifetime', () => {
    const rules = Object.values(engineering.findResources('AWS::Events::Rule'))
      .filter((rule) => JSON.stringify(rule).includes('engineering_transcripts'));
    expect(rules).toHaveLength(1);
    const text = JSON.stringify(rules[0]);
    expect(text).toContain('cron(45 5 * * ? *)');
    const workers = Object.values(engineering.findResources('AWS::Lambda::Function'))
      .filter((fn) => JSON.stringify(fn).includes('ENGINEERING_TRANSCRIPT_DAYS'));
    expect(workers).toHaveLength(1);
    expect(JSON.stringify(workers[0])).toContain('"ENGINEERING_TRANSCRIPT_DAYS":"365"');
  });
});

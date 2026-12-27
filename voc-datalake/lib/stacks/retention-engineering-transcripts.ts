/**
 * The engineering agents' transcripts expire (8.01.00, G124; the owner's answer of 2026-12-27; TENETS.md D1, D5, tenet
 * 7): once a day voc-retention deletes, in voc-eng-workspace, every version of an ended run's transcripts
 * (`ws/<scope>/runs/<run>/<agent>/commits/<sha>/_transcripts/…`) older than their lifetime, each page's `AUDIT#delete`
 * row in voc-engineering first (lambda/jobs/retention/engineering_transcripts.py). Never S3's lifecycle: a lifecycle
 * expiry records nothing.
 *
 * The lifetime is 365 days; `-c engineeringTranscriptDays=<n>` sets another whole number of days (1 to 36,500), and
 * synth refuses anything else. With the engineering agents and their bucket only. No fixed cost: one EventBridge rule
 * (free) invoking the worker once a day, and the requests the walk makes. No new grant: the erasure's own
 * (retention-engineering-objects.ts' listing and version delete under `ws/<scope>/runs/*`, the actors walk's runs list
 * and META reads, retention-worker.ts' PutItem of voc-engineering's `AUDIT#delete`, voc-aggregates' GetItem and
 * PutItem for each scope's `JOB#retention` / `TRANSCRIPTS#<scope>` row).
 */
import * as events from 'aws-cdk-lib/aws-events';
import type * as lambda from 'aws-cdk-lib/aws-lambda';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import type { Construct } from 'constructs';

import { scheduleWorker } from '../utils/worker-lambda';

/** The context key, the default and the bounds (engineering_transcripts.py `DEFAULT_DAYS`, `MAX_DAYS`). */
export const ENGINEERING_TRANSCRIPT_DAYS_CONTEXT = 'engineeringTranscriptDays';
export const DEFAULT_ENGINEERING_TRANSCRIPT_DAYS = 365;
const MAX_ENGINEERING_TRANSCRIPT_DAYS = 36_500;
/** The worker's variable (engineering_transcripts.py `DAYS_ENV`) and the mode its daily event names (`MODE`). */
const DAYS_ENV = 'ENGINEERING_TRANSCRIPT_DAYS';
const MODE = 'engineering_transcripts';

/** A context value as text: a number's digits, a string trimmed, anything else empty. */
function contextText(raw: unknown): string {
  if (typeof raw === 'number') return String(raw);
  return typeof raw === 'string' ? raw.trim() : '';
}

/** The lifetime in days `-c engineeringTranscriptDays` sets (365 when unset); a value that is not a whole number of
 *  days from 1 to 36,500 fails the synth. */
export function engineeringTranscriptDays(scope: Construct): number {
  const raw: unknown = scope.node.tryGetContext(ENGINEERING_TRANSCRIPT_DAYS_CONTEXT);
  if (raw === undefined || raw === null || raw === '') return DEFAULT_ENGINEERING_TRANSCRIPT_DAYS;
  const text = contextText(raw);
  const days = /^\d{1,6}$/.test(text) ? Number(text) : 0;
  if (days < 1 || days > MAX_ENGINEERING_TRANSCRIPT_DAYS) {
    throw new Error(`-c ${ENGINEERING_TRANSCRIPT_DAYS_CONTEXT} must be a whole number of days from 1 to `
      + `${MAX_ENGINEERING_TRANSCRIPT_DAYS} (default ${DEFAULT_ENGINEERING_TRANSCRIPT_DAYS})`);
  }
  return days;
}

/** The worker's variable naming the lifetime, with the engineering agents' bucket only. */
export function engineeringTranscriptEnvironment(scope: Construct,
  bucket: s3.IBucket | undefined): Record<string, string> {
  return bucket ? { [DAYS_ENV]: String(engineeringTranscriptDays(scope)) } : {};
}

/** The daily rule that starts the expiry (05:45 UTC, after the retention window's 04:15), with the bucket only. */
export function scheduleEngineeringTranscripts(scope: Construct, fn: lambda.IFunction,
  uniqueName: (baseName: string) => string, bucket: s3.IBucket | undefined): void {
  if (!bucket) return;
  scheduleWorker(scope, 'EngineeringTranscriptsSchedule', fn, uniqueName('voc-engineering-transcripts-schedule'),
    events.Schedule.cron({ hour: '5', minute: '45' }), events.RuleTargetInput.fromObject({ mode: MODE }));
}

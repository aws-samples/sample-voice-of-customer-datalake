/**
 * voc-retention's async invoke settings (8.01.00, G80): no event older than 40 minutes is run (the export worker's
 * figure and reason: with the 15-minute timeout a chain stays inside the erasure locks' hour, STALE_AFTER in
 * lambda/shared/source_erasure.py) and no hidden retry. Its own file, so the other retention tests' registered digests
 * stay.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { RETENTION_MAX_EVENT_AGE_MINUTES } from './retention-worker';
import { WORKSPACE_EXPORT_MAX_EVENT_AGE_MINUTES } from './workspace-export-worker';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { workerSettings } from '../test-support/worker-function';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

describe('voc-retention\'s invoke settings', () => {
  it('drops an event older than 40 minutes and never retries one (G80)', () => {
    const { sizing, invokeConfigs } = workerSettings(template, 'RetentionWorkerRetention');
    const [, timeoutSeconds] = sizing;
    expect(timeoutSeconds).toBe(900);
    expect(invokeConfigs).toStrictEqual([[0, RETENTION_MAX_EVENT_AGE_MINUTES * 60]]);
    // 40 minutes of throttling retries plus the 15-minute timeout stay inside the locks' hour, as the export's do.
    expect([RETENTION_MAX_EVENT_AGE_MINUTES, WORKSPACE_EXPORT_MAX_EVENT_AGE_MINUTES]).toStrictEqual([40, 40]);
    expect(RETENTION_MAX_EVENT_AGE_MINUTES * 60 + timeoutSeconds).toBeLessThan(60 * 60);
  });
});

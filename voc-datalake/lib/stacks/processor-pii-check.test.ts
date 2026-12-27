/**
 * (8.01.00, G121) A live record whose name and address check Comprehend owed it is marked `pii_check: pending`, and
 * the processor runs that check again (lambda/shared/pii_check.py): it reads the record with Comprehend
 * DetectPiiEntities and queues the stored item's recheck on its own processing queue. Without either the check could
 * never run, and the record would stay pattern-only, as before 8.01.00.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { recordAt } from '../test-support/guards';
import { roleStatements } from '../test-support/iam-statements';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { PII_REDACTION_ENV } from '../utils/pii-redaction';

const state: { template: Template | undefined } = { template: undefined };
beforeAll(() => {
  state.template = synthProcessingTemplate();
}, SYNTH_TIMEOUT_MS);
const template = (): Template => {
  if (!state.template) throw new Error('template not synthesized');
  return state.template;
};

describe('the processor can run a record\'s owed name and address check', () => {
  const statements = () => roleStatements(template(), 'ProcessingLambdaRole', { byIdPrefix: true });
  const environment = () => Object.values(template().findResources('AWS::Lambda::Function'))
    .map((fn) => recordAt(fn, 'Properties', 'Environment', 'Variables'))
    .find((vars) => vars?.POWERTOOLS_SERVICE_NAME === 'voc-processor');

  it('may call DetectPiiEntities', () => {
    expect(statements().flatMap((s) => s.actions)).toContain('comprehend:DetectPiiEntities');
  });

  it('may send to the queue it consumes, and to no other queue', () => {
    const resourcesOf = (action: string) => statements().filter((s) => s.actions.includes(action)).map((s) => s.resource);
    expect(resourcesOf('sqs:SendMessage')).toHaveLength(1);
    expect(resourcesOf('sqs:SendMessage')).toStrictEqual(resourcesOf('sqs:ReceiveMessage'));
  });

  it('is told the queue and turns the entity pass on', () => {
    const vars = environment();
    expect(vars?.PII_COMPREHEND).toBe(PII_REDACTION_ENV.PII_COMPREHEND);
    expect(vars?.PROCESSING_QUEUE_URL).toBeDefined();
  });
});

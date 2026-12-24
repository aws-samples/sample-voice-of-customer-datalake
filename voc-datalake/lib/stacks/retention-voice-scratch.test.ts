/**
 * The retention worker's grants for an erasure's reach into the voice sessions' scratch (the owner's "Fix it first",
 * 12-13; TENETS.md D5; lambda/jobs/retention/voice_scratch.py; lib/stacks/retention-voice-scratch.ts), with
 * -c voicePersonas=true: the listings and the evidence read in the listings policy, held to the two places; the deletes
 * in the role's own inline policy, there only; the switch named to the worker alone; nothing without the flag.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { VOICE_SCRATCH_PLACES } from './retention-voice-scratch';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

const WORKSPACE_PLACE = `ws/ws_${'?'.repeat(26)}/scratch/voice/`;

let on: Template;
let off: Template;
beforeAll(() => {
  on = synthProcessingTemplate({ withIndexes: true, context: { voicePersonas: 'true' } });
  off = synthProcessingTemplate({ withIndexes: true, context: { voicePersonas: 'false' } });
}, SYNTH_TIMEOUT_MS);

/** Every statement of the worker's policies, by the policy's kind (its role's inline one, its managed ones). */
function workerStatements(template: Template, type: 'AWS::IAM::Policy' | 'AWS::IAM::ManagedPolicy'): IamStatement[] {
  return Object.entries(template.findResources(type)).filter(([id]) => id.startsWith('RetentionWorker'))
    .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement);
}

const voiceOf = (statements: IamStatement[]) => statements.filter((statement) =>
  JSON.stringify(statement).includes('scratch/voice/'));
/** The key part of each resource, after the bucket's ARN. */
const keysOf = (statement: IamStatement) => [statement.Resource].flat()
  .map((resource) => /"(\/[^"]*)"\]\]\}$/.exec(JSON.stringify(resource))?.[1] ?? JSON.stringify(resource));

describe('the voice scratch erasure\'s grants, with -c voicePersonas=true', () => {
  it('names the two places the Python lists', () => {
    expect(VOICE_SCRATCH_PLACES).toStrictEqual(['scratch/voice/', WORKSPACE_PLACE]);
  });

  it('lists only under the two places and reads only a session\'s evidence there, in the listings policy', () => {
    const managed = voiceOf(workerStatements(on, 'AWS::IAM::ManagedPolicy'));
    expect(managed.map((statement) => [statement.Sid, statementActions(statement)])).toStrictEqual([
      ['ListVoiceScratch', ['s3:ListBucket', 's3:ListBucketVersions']],
      ['ReadVoiceScratchEvidence', ['s3:GetObject']],
    ]);
    expect(managed[0]?.Condition).toStrictEqual({ StringLike: { 's3:prefix': ['scratch/voice/*', `${WORKSPACE_PLACE}*`] } });
    expect(managed[1] && keysOf(managed[1])).toStrictEqual(['/scratch/voice/*/evidence.json', `/${WORKSPACE_PLACE}*/evidence.json`]);
  });

  it('deletes only in the two places, in the role\'s own inline policy, and writes nothing there', () => {
    const inline = voiceOf(workerStatements(on, 'AWS::IAM::Policy'));
    expect(inline.map((statement) => [statementActions(statement), keysOf(statement)])).toStrictEqual([
      [['s3:DeleteObject', 's3:DeleteObjectVersion'], ['/scratch/voice/*', `/${WORKSPACE_PLACE}*`]],
    ]);
    const every = JSON.stringify([...workerStatements(on, 'AWS::IAM::Policy'), ...workerStatements(on, 'AWS::IAM::ManagedPolicy')]
      .filter((statement) => JSON.stringify(statement).includes('scratch/voice/')));
    expect(every).not.toMatch(/s3:PutObject|s3:CopyObject|ws\/\*\//);
  });

  it('turns the worker\'s voice scratch step on', () => {
    expect(JSON.stringify(on.findResources('AWS::Lambda::Function'))).toContain('"VOICE_SCRATCH_ERASURE":"1"');
  });
});

describe('with -c voicePersonas=false', () => {
  it('grants nothing on the voice scratch and leaves the step off', () => {
    expect(voiceOf([...workerStatements(off, 'AWS::IAM::Policy'), ...workerStatements(off, 'AWS::IAM::ManagedPolicy')]))
      .toStrictEqual([]);
    expect(JSON.stringify(off.findResources('AWS::Lambda::Function'))).not.toContain('VOICE_SCRATCH_ERASURE');
  });
});

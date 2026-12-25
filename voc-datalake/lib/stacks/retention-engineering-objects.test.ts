/**
 * The retention worker's grants for an erasure by email's deletion of the engineering runs' objects (7.582.00,
 * TENETS.md D5; lambda/jobs/retention/engineering_objects.py; lib/stacks/retention-engineering-objects.ts), with
 * -c engineeringAgents=true: in the worker role's own inline policy (where every delete of the worker's is),
 * ListBucketVersions of voc-eng-workspace only with a prefix under `default`'s or (8.00.00 per workspace) any one
 * workspace id's runs or reports, DeleteObjectVersion of objects there; the bucket named to the worker alone; nothing
 * without the engineering agents.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { Match } from 'aws-cdk-lib/assertions';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { ONE_WORKSPACE } from '../test-support/iam-conditions';
import { byCodeUnit } from '../utils/compare';
import { engineeringObjectPrefixes } from './retention-engineering-objects';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

/** The prefixes, written out (the oracle): `default`'s, then any one workspace id's (26 characters, never `*`). */
const PREFIXES = ['ws/default/runs/*', 'ws/default/reports/*', `ws/${ONE_WORKSPACE}/runs/*`,
  `ws/${ONE_WORKSPACE}/reports/*`];
const DEFAULTS_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';

let engineering: Template;
let migrating: Template;
let without: Template;
beforeAll(() => {
  engineering = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: true } });
  migrating = synthProcessingTemplate({ withIndexes: true,
    context: { engineeringAgents: true, migrationDefault: DEFAULTS_ID } });
  without = synthProcessingTemplate({ withIndexes: true, context: ENGINEERING_OFF });
}, SYNTH_TIMEOUT_MS);

/** Every statement of the worker's policies in `template`: its role's inline ones and its managed ones. */
function workerStatements(template: Template): IamStatement[] {
  return ['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy'].flatMap((type) => Object.entries(template.findResources(type))
    .filter(([id]) => id.startsWith('RetentionWorker'))
    .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement));
}

/** The worker's statements on voc-eng-workspace (the fixture's `EngineeringWorkspace` bucket). */
function objectStatements(template: Template): IamStatement[] {
  return workerStatements(template).filter((statement) => JSON.stringify(statement.Resource).includes(
    'EngineeringWorkspace'));
}

/** How many of `template`'s functions are the worker with the bucket named. */
function workersNamingTheBucket(template: Template): number {
  return Object.keys(template.findResources('AWS::Lambda::Function', {
    Properties: { Environment: { Variables: {
      POWERTOOLS_SERVICE_NAME: 'voc-retention', ENGINEERING_WORKSPACE_BUCKET: Match.anyValue() } } },
  })).length;
}

describe('the engineering runs\' objects (7.582.00)', () => {
  it('lists versions only under default\'s or one workspace id\'s runs or reports, and deletes versions only there', () => {
    const statements = objectStatements(engineering);
    const list = statements.filter((statement) => statementActions(statement).includes('s3:ListBucketVersions'));
    const remove = statements.filter((statement) => statementActions(statement).includes('s3:DeleteObjectVersion'));
    expect([list.length, remove.length, statements.length]).toStrictEqual([1, 1, 2]);
    expect(list[0]?.Condition).toStrictEqual({ StringLike: { 's3:prefix': PREFIXES } });
    expect(PREFIXES.filter((prefix) => !JSON.stringify(remove[0]?.Resource).includes(`/${prefix}`))).toStrictEqual([]);
    expect(JSON.stringify(statements)).not.toContain('ws/ws_*');   // (`*` would cross `/`)
  });

  it('names the prefixes engineeringObjectPrefixes builds for default and any one workspace id', () => {
    expect(PREFIXES).toStrictEqual(['default', ONE_WORKSPACE].flatMap(engineeringObjectPrefixes));
  });

  it('names the same prefixes whatever -c migrationDefault says (the id among the ids the pattern matches)', () => {
    const [list] = objectStatements(migrating).filter((statement) => statementActions(statement)
      .includes('s3:ListBucketVersions'));
    expect(list?.Condition).toStrictEqual({ StringLike: { 's3:prefix': PREFIXES } });
    expect(JSON.stringify(objectStatements(migrating))).not.toContain(DEFAULTS_ID);
  });

  it('names the bucket to the worker with the engineering agents only', () => {
    expect([workersNamingTheBucket(engineering), workersNamingTheBucket(without)]).toStrictEqual([1, 0]);
    expect(objectStatements(without)).toStrictEqual([]);
  });

  it('puts and reads nothing there', () => {
    const actions = objectStatements(engineering).flatMap(statementActions);
    expect([...new Set(actions)].sort(byCodeUnit)).toStrictEqual(['s3:DeleteObjectVersion', 's3:ListBucketVersions']);
  });
});

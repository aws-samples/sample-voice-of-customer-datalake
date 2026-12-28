/**
 * The agents' memory refusal lift (8.00.00; api-agent-memory-lift.ts, lambda/shared/erasure_lift.py): with the
 * engineering agents (the default synth) the settings API reads by key, and puts once, only the refusals' two
 * partitions of voc-engineering, and names the table; voc-retention reads the same two by key (its engineering policy),
 * so an erasure after a lift refuses the person again. No Query, update or delete of them anywhere here.
 */
import { afterAll, describe, expect, it } from 'vitest';

import { statementActions, statementsByRole, type IamStatement } from '../test-support/iam-statements';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

afterAll(cleanupAssemblyDirs);

const TOMBSTONES = 'AUDIT#tombstone#agent_memory_person';
const LIFTS = 'AUDIT#tombstone_lift#agent_memory_person';
const onEngineering = (statement: IamStatement): boolean =>
  /EngineeringTable[0-9A-F]{8}/.test(JSON.stringify(statement.Resource));
const allowing = (statements: IamStatement[], action: string): IamStatement[] => statements.filter((statement) =>
  (statement.Effect ?? 'Allow') === 'Allow' && onEngineering(statement) && statementActions(statement).includes(action));

describe("the agents' memory refusal lift", () => {
  const roles = statementsByRole(synthApp({}));
  const settings = roles.get('VocApiStack/SettingsLambdaRole') ?? [];
  // (8.00.00: its engineering policy, the role's alone, is read with the role: iam-statements.ts statementsByRole)
  const retention = roles.get('VocProcessingStack/RetentionWorkerRetentionRole') ?? [];

  it('lets the settings API read the refusals by key on voc-engineering, in one statement', () => {
    const [reads, ...more] = allowing(settings, 'dynamodb:GetItem');
    expect(more).toStrictEqual([]);
    expect(JSON.stringify(reads?.Condition)).toContain(JSON.stringify({ 'dynamodb:LeadingKeys': [TOMBSTONES, LIFTS] }));
  }, SYNTH_TIMEOUT_MS);

  it('lets the settings API put a lift on voc-engineering, in one statement', () => {
    const [puts, ...otherPuts] = allowing(settings, 'dynamodb:PutItem');
    expect(otherPuts).toStrictEqual([]);
    expect(JSON.stringify(puts?.Condition)).toContain(JSON.stringify({ 'dynamodb:LeadingKeys': [LIFTS] }));
  });

  it.each(['dynamodb:Query', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'])(
    'gives the settings API no %s on voc-engineering', (action) => {
      expect(allowing(settings, action)).toStrictEqual([]);
    });

  it("lets voc-retention read the refusals by key, so an erasure after a lift refuses again", () => {
    const reads = allowing(retention, 'dynamodb:GetItem');
    expect(reads.map((statement) => statement.Sid)).toStrictEqual(['GetAgentMemoryRefusals']);
    expect(JSON.stringify(reads[0]?.Condition)).toContain(JSON.stringify({ 'dynamodb:LeadingKeys': [TOMBSTONES, LIFTS] }));
  });
});

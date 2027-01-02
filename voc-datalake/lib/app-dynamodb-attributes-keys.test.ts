/**
 * DynamoDB's own rule for `dynamodb:Attributes` (7.610.00; the Mac VoC's 22:14 on b-: every erasure by email failed at
 * its participants phase): a request's attributes are the ones it names plus every key attribute of the table and, for
 * an index, of that index ("If you use dynamodb:Attributes, you must specify the names of all of the primary key and
 * index key attributes for the table and any secondary indexes that are listed in the policy"). So an Allow whose
 * `dynamodb:Attributes` leaves out one of them never applies, whatever the request names: voc-retention's
 * `QueryParticipantPeopleIndex` listed `pk, gsi1pk, gsi1sk` without the table's `sk`, and IAM refused the Query.
 *
 * Across the WHOLE app with every feature on, every Allow (inline, attached or managed) with a `dynamodb:Attributes`
 * condition lists every key attribute of each table it grants on, and of each index (its own keys and the table's),
 * read from the synthesized tables' key schemas.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { ALL_FEATURES_CONTEXT } from './test-support/all-features-context';
import { renderCfnString } from './test-support/cfn-render';
import { globMatches } from './test-support/iam-statements';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from './test-support/synth-app';
import { tablesOf, type TableKeys } from './test-support/table-keys';

afterAll(() => cleanupAssemblyDirs());

const StatementSchema = z.looseObject({
  Sid: z.string().optional(), Effect: z.string().optional(), Resource: z.unknown().optional(),
  Condition: z.record(z.string(), z.record(z.string(), z.unknown())).optional(),
});
const DocumentSchema = z.looseObject({ Statement: z.array(z.unknown()) });

/** Every statement of every policy of the app: an IAM policy's or managed policy's document, and a role's inline ones. */
function statementsOf(templates: readonly Record<string, unknown>[]): z.infer<typeof StatementSchema>[] {
  const documents = templates.flatMap((template) => Object.values(z.record(z.string(), z.unknown())
    .parse(template.Resources ?? {}))).flatMap((resource) => {
    const parsed = z.looseObject({ Type: z.string(), Properties: z.record(z.string(), z.unknown()).optional() })
      .safeParse(resource);
    if (!parsed.success) return [];
    const { Type, Properties } = parsed.data;
    if (Type === 'AWS::IAM::Policy' || Type === 'AWS::IAM::ManagedPolicy') return [Properties?.PolicyDocument];
    if (Type !== 'AWS::IAM::Role') return [];
    return z.array(z.looseObject({ PolicyDocument: z.unknown() })).parse(Properties?.Policies ?? [])
      .map((policy) => policy.PolicyDocument);
  });
  return documents.flatMap((document) => DocumentSchema.parse(document).Statement)
    .map((statement) => StatementSchema.parse(statement));
}

/** The key attributes a resource element reaches: the table's keys, and for an index (or an index glob) each matching
 *  index's keys too. A table is placed by its logical id or export, else by its name in a `:table/<name>` ARN (a glob
 *  too). None when it names no table at all (another service's resource); `unplaced` for a table ARN, or `*`, that
 *  places no table of the app, and for an index (or index glob) that matches no index of the table it places, so a
 *  grant is never skipped without a word (voc-lead's 00:06 and 01:28). */
function keysReached(element: unknown, tables: ReadonlyMap<string, TableKeys>): { keys: string[][]; unplaced: boolean } {
  const text = JSON.stringify(element);
  const arn = /:table\/([^/]+)/.exec(renderCfnString(element));
  const byId = [...tables].filter(([id]) => new RegExp(`[^A-Za-z0-9]${id}[^A-Za-z0-9]|ExportsOutputFnGetAtt${id}Arn`).test(text));
  const tableName = arn?.[1];
  const placed = byId.length > 0 || tableName === undefined ? byId
    : [...tables].filter(([, table]) => table.name !== undefined && globMatches(tableName, table.name));
  if (placed.length === 0) return { keys: [], unplaced: element === '*' || arn !== null };
  const index = /\/index\/([^"\\]*)"/.exec(text)?.[1];
  const keys = placed.flatMap(([, table]) => (index === undefined ? [[...table.keys]]
    : [...table.indexes].filter(([name]) => globMatches(index, name)).map(([, keys]) => [...table.keys, ...keys])));
  return { keys, unplaced: keys.length === 0 };
}

/** The Allows with `dynamodb:Attributes` on a table of the app (`judged`), and each that leaves out a key it reaches
 *  (`missing`: its Sid and the keys) or grants on a table it cannot place (its Sid and that resource). */
function attributeChecks(templates: readonly Record<string, unknown>[]): { judged: number; missing: string[] } {
  const tables = tablesOf(templates);
  let judged = 0;
  const missing = statementsOf(templates).filter((statement) => (statement.Effect ?? 'Allow') === 'Allow')
    .flatMap((statement) => {
      const listed = Object.values(statement.Condition ?? {}).flatMap((keys) => [keys['dynamodb:Attributes'] ?? []].flat())
        .map(String);
      if (listed.length === 0) return [];
      const elements = [statement.Resource].flat();
      const unplaced = elements.filter((element) => keysReached(element, tables).unplaced);
      const reached = elements.flatMap((element) => keysReached(element, tables).keys).flat();
      if (unplaced.length === 0 && reached.length === 0) return [];
      judged += 1;
      if (unplaced.length > 0) {
        return [`${statement.Sid ?? '(no Sid)'}: places no table or index of the app (${unplaced.map((element) => JSON.stringify(element)).join(', ')})`];
      }
      const left = [...new Set(reached)].filter((key) => !listed.some((pattern) => globMatches(pattern, key)));
      left.sort((one, other) => one.localeCompare(other));
      return left.length === 0 ? [] : [`${statement.Sid ?? '(no Sid)'}: ${left.join(', ')}`];
    });
  return { judged, missing };
}

/** A table as CDK synthesizes one: named `voc-<name>-<account>-<region>`, keys pk/sk, a gsi1 of gsi1pk/gsi1sk. */
const FIXTURE_TABLE = {
  Type: 'AWS::DynamoDB::Table',
  Properties: {
    TableName: { 'Fn::Join': ['', ['voc-fixture-', { Ref: 'AWS::AccountId' }, '-', { Ref: 'AWS::Region' }]] },
    KeySchema: [{ AttributeName: 'pk' }, { AttributeName: 'sk' }],
    GlobalSecondaryIndexes: [{ IndexName: 'gsi1', KeySchema: [{ AttributeName: 'gsi1pk' }, { AttributeName: 'gsi1sk' }] }],
  },
};

/** An app of the fixture table and one policy whose one Allow grants on `resource`, listing `attributes`. */
function fixtureApp(resource: unknown, attributes: readonly string[]): Record<string, unknown>[] {
  return [{ Resources: { FixtureTable0A1B2C3D: FIXTURE_TABLE, FixturePolicy: {
    Type: 'AWS::IAM::Policy',
    Properties: { PolicyDocument: { Statement: [{ Sid: 'Fixture', Effect: 'Allow', Action: 'dynamodb:Query', Resource: resource,
      Condition: { 'ForAllValues:StringEquals': { 'dynamodb:Attributes': attributes } } }] } },
  } } }];
}

/** A table ARN by its name, as the app writes one for a table it names (the name's own Fn::Join parts). */
function arnByName(name: string, index?: string): unknown {
  return { 'Fn::Join': ['', [`arn:aws:dynamodb:us-east-1:111111111111:table/${name}-`, { Ref: 'AWS::AccountId' }, '-',
    { Ref: 'AWS::Region' }, ...(index === undefined ? [] : [`/index/${index}`])]] };
}

describe('the check places a table named by its ARN, never skips one (voc-lead 00:06)', () => {
  it('reads a grant on a table by its name, and an index of it by name', () => {
    expect([
      attributeChecks(fixtureApp(arnByName('voc-fixture'), ['pk'])),
      attributeChecks(fixtureApp(arnByName('voc-fixture', 'gsi1'), ['pk', 'sk', 'gsi1pk'])),
      attributeChecks(fixtureApp(arnByName('voc-fixture', 'gsi1'), ['pk', 'sk', 'gsi1pk', 'gsi1sk'])),
    ]).toStrictEqual([
      { judged: 1, missing: ['Fixture: sk'] },
      { judged: 1, missing: ['Fixture: gsi1sk'] },
      { judged: 1, missing: [] },
    ]);
  });

  it('reads a name glob as every table it matches, and refuses a table ARN it cannot place', () => {
    expect([
      attributeChecks(fixtureApp('arn:aws:dynamodb:us-east-1:111111111111:table/voc-fix*', ['pk'])),
      attributeChecks(fixtureApp(arnByName('voc-elsewhere'), ['pk'])),
      attributeChecks(fixtureApp('*', ['pk'])),
    ]).toStrictEqual([
      { judged: 1, missing: ['Fixture: sk'] },
      { judged: 1, missing: [`Fixture: places no table or index of the app (${JSON.stringify(arnByName('voc-elsewhere'))})`] },
      { judged: 1, missing: ['Fixture: places no table or index of the app ("*")'] },
    ]);
  });

  it('refuses an index a placed table does not have, by its name or its logical id', () => {
    const byId = { 'Fn::Join': ['', [{ 'Fn::GetAtt': ['FixtureTable0A1B2C3D', 'Arn'] }, '/index/gone']] };
    const all = ['pk', 'sk', 'gsi1pk', 'gsi1sk'];
    expect([
      attributeChecks(fixtureApp(arnByName('voc-fixture', 'gone'), all)),
      attributeChecks(fixtureApp(byId, all)),
    ]).toStrictEqual([
      { judged: 1, missing: [`Fixture: places no table or index of the app (${JSON.stringify(arnByName('voc-fixture', 'gone'))})`] },
      { judged: 1, missing: [`Fixture: places no table or index of the app (${JSON.stringify(byId)})`] },
    ]);
  });
});

describe("dynamodb:Attributes, by DynamoDB's own rule", () => {
  it('lists every key attribute of each table and index it grants on, in every Allow of the whole app', () => {
    const result = synthApp(ALL_FEATURES_CONTEXT);
    const templates = result.stackNames.map((name) => result.template(name));
    const { judged, missing } = attributeChecks(templates);
    // The schemas were read and the statements reached (the Mac VoC's sweep: 36 in voc-retention's role alone).
    expect([tablesOf(templates).size > 10, judged >= 36]).toStrictEqual([true, true]);
    expect(missing).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);
});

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
import { globMatches } from './test-support/iam-statements';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from './test-support/synth-app';

afterAll(() => cleanupAssemblyDirs());

const KeySchema = z.array(z.object({ AttributeName: z.string() }));
const TableSchema = z.looseObject({
  Type: z.literal('AWS::DynamoDB::Table'),
  Properties: z.looseObject({
    KeySchema,
    GlobalSecondaryIndexes: z.array(z.looseObject({ IndexName: z.string(), KeySchema })).optional(),
    LocalSecondaryIndexes: z.array(z.looseObject({ IndexName: z.string(), KeySchema })).optional(),
  }),
});
const StatementSchema = z.looseObject({
  Sid: z.string().optional(), Effect: z.string().optional(), Resource: z.unknown().optional(),
  Condition: z.record(z.string(), z.record(z.string(), z.unknown())).optional(),
});
const DocumentSchema = z.looseObject({ Statement: z.array(z.unknown()) });

interface Table { readonly keys: readonly string[]; readonly indexes: ReadonlyMap<string, readonly string[]> }

/** Every table of the app by its logical id: its keys, and each index's. */
function tablesOf(templates: readonly Record<string, unknown>[]): Map<string, Table> {
  const tables = new Map<string, Table>();
  for (const template of templates) {
    for (const [id, resource] of Object.entries(z.record(z.string(), z.unknown()).parse(template.Resources ?? {}))) {
      const table = TableSchema.safeParse(resource);
      if (!table.success) continue;
      const names = (schema: z.infer<typeof KeySchema>) => schema.map((key) => key.AttributeName);
      const indexes = [...(table.data.Properties.GlobalSecondaryIndexes ?? []),
        ...(table.data.Properties.LocalSecondaryIndexes ?? [])];
      tables.set(id, { keys: names(table.data.Properties.KeySchema),
        indexes: new Map(indexes.map((index) => [index.IndexName, names(index.KeySchema)])) });
    }
  }
  return tables;
}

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
 *  index's keys too; none when it names no table of the app (another service's resource). */
function keysReached(element: unknown, tables: ReadonlyMap<string, Table>): string[][] {
  const text = JSON.stringify(element);
  const index = /\/index\/([^"\\]*)"/.exec(text)?.[1];
  return [...tables].filter(([id]) => new RegExp(`[^A-Za-z0-9]${id}[^A-Za-z0-9]|ExportsOutputFnGetAtt${id}Arn`).test(text))
    .flatMap(([, table]) => (index === undefined ? [[...table.keys]]
      : [...table.indexes].filter(([name]) => globMatches(index, name)).map(([, keys]) => [...table.keys, ...keys])));
}

/** The Allows with `dynamodb:Attributes` on a table of the app (`judged`), and each that leaves out a key it reaches
 *  (`missing`: its Sid and the keys). */
function attributeChecks(templates: readonly Record<string, unknown>[]): { judged: number; missing: string[] } {
  const tables = tablesOf(templates);
  let judged = 0;
  const missing = statementsOf(templates).filter((statement) => (statement.Effect ?? 'Allow') === 'Allow')
    .flatMap((statement) => {
      const listed = Object.values(statement.Condition ?? {}).flatMap((keys) => [keys['dynamodb:Attributes'] ?? []].flat())
        .map(String);
      const reached = [statement.Resource].flat().flatMap((element) => keysReached(element, tables)).flat();
      if (listed.length === 0 || reached.length === 0) return [];
      judged += 1;
      const left = [...new Set(reached)].filter((key) => !listed.some((pattern) => globMatches(pattern, key)));
      left.sort((one, other) => one.localeCompare(other));
      return left.length === 0 ? [] : [`${statement.Sid ?? '(no Sid)'}: ${left.join(', ')}`];
    });
  return { judged, missing };
}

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

/**
 * The DynamoDB tables of synthesized templates, by logical id: each one's `TableName` (rendered by `renderCfnString`;
 * none when CDK names the table), its key attributes, and each secondary index's (7.610.00). DynamoDB's rule for
 * `dynamodb:Attributes` counts every one of them in a request, so the grants' tests read them from here.
 */
import { z } from 'zod';

import { renderCfnString } from './cfn-render';

const KeySchema = z.array(z.object({ AttributeName: z.string() }));
const IndexSchema = z.looseObject({ IndexName: z.string(), KeySchema });
const TableSchema = z.looseObject({
  Type: z.literal('AWS::DynamoDB::Table'),
  Properties: z.looseObject({
    TableName: z.unknown().optional(),
    KeySchema,
    GlobalSecondaryIndexes: z.array(IndexSchema).optional(),
    LocalSecondaryIndexes: z.array(IndexSchema).optional(),
  }),
});

export interface TableKeys {
  readonly name: string | undefined;
  readonly keys: readonly string[];
  readonly indexes: ReadonlyMap<string, readonly string[]>;
}

/** Every table of `templates` by its logical id: its name, its keys, and each index's (global and local). */
export function tablesOf(templates: readonly Record<string, unknown>[]): Map<string, TableKeys> {
  const names = (schema: z.infer<typeof KeySchema>) => schema.map((key) => key.AttributeName);
  const tables = new Map<string, TableKeys>();
  for (const template of templates) {
    for (const [id, resource] of Object.entries(z.record(z.string(), z.unknown()).parse(template.Resources ?? {}))) {
      const table = TableSchema.safeParse(resource);
      if (!table.success) continue;
      const { TableName, KeySchema: keys, GlobalSecondaryIndexes = [], LocalSecondaryIndexes = [] } = table.data.Properties;
      tables.set(id, {
        name: TableName === undefined ? undefined : renderCfnString(TableName),
        keys: names(keys),
        indexes: new Map([...GlobalSecondaryIndexes, ...LocalSecondaryIndexes]
          .map((index) => [index.IndexName, names(index.KeySchema)])),
      });
    }
  }
  return tables;
}

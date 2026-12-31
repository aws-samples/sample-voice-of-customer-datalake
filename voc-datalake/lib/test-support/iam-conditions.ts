/**
 * Test support: the IAM condition shapes the DynamoDB grant suites pin, spelled once.
 */
import { z } from 'zod';

/** One workspace id in an IAM pattern: `ws_` and 26 `?` (lib/stacks/core-buckets.ts WORKSPACE_ID_PATTERN). */
export const ONE_WORKSPACE = `ws_${'?'.repeat(26)}`;

/** (8.00.00) The voc-engineering partitions an unflagged engineering grant names for `tail`: `default`'s and one
 *  workspace id's, never `WS#*#<tail>` (lib/utils/engineering-partitions.ts `engineeringPartitionsOf`). */
export function engineeringScoped(tail: string): string[] {
  return [`WS#default#${tail}`, `WS#${ONE_WORKSPACE}#${tail}`];
}

/** A `dynamodb:LeadingKeys` condition (`ForAllValues:StringLike`). */
interface LeadingKeysCondition { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': string[] } }

/** A {@link LeadingKeysCondition} over the partition patterns `partitions`. */
export function leadingKeysLike(partitions: string[]): LeadingKeysCondition {
  return { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } };
}

/**
 * An attribute-limited GetItem's condition (workspace-resolution-grants.ts `workspaceAttributeReadStatement`) less its
 * keys, each part strict: spread it beside the suite's own `ForAllValues:StringLike` schema.
 */
export const ATTRIBUTE_READ_CONDITION_SHAPE = {
  'ForAllValues:StringEquals': z.object({ 'dynamodb:Attributes': z.array(z.string()) }).strict(),
  StringEqualsIfExists: z.object({ 'dynamodb:Select': z.literal('SPECIFIC_ATTRIBUTES') }).strict(),
  Null: z.object({ 'dynamodb:Attributes': z.literal('false') }).strict(),
};

/** The condition of an attribute-limited GetItem (workspace-resolution-grants.ts `workspaceAttributeReadStatement`) of
 *  `attributes` in the partitions `partitions`, as the template holds it. */
export function attributeReadCondition(partitions: string[], attributes: string[]): Record<string, unknown> {
  return {
    ...leadingKeysLike(partitions),
    'ForAllValues:StringEquals': { 'dynamodb:Attributes': attributes },
    StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    Null: { 'dynamodb:Attributes': 'false' },
  };
}

/**
 * A switch recorded per deployment prefix in cdk.context.json, an operator's local edit (`"<key>": {"b": <value>}`,
 * `"(no prefix)"` for the deployment without one): the reads `workspacesNative` (workspaces-native.ts) and
 * `engineeringWorkspace` (engineering-workspace.ts) share. Each module validates its own value.
 */
import { existsSync, readFileSync } from 'node:fs';
import { z } from 'zod';

/** The record's key for the deployment without a prefix (no prefix can take it: a prefix starts with a letter). */
export const UNPREFIXED_KEY = '(no prefix)';
/** The file, as the messages name it. */
export const CONTEXT_FILE = 'voc-datalake/cdk.context.json';

const KeyedRecordSchema = z.record(z.string(), z.unknown());

/** The record's key for `prefix`. */
export function recordKey(prefix: string | undefined): string {
  return prefix ?? UNPREFIXED_KEY;
}

/** `the deployment without a prefix` / `the deployment with prefix <p>`. */
export function deploymentOf(prefix: string | undefined): string {
  return prefix === undefined ? 'the deployment without a prefix' : `the deployment with prefix ${prefix}`;
}

/** cdk.context.json's own `key` (`file`); undefined when the file or the key is absent. */
export function contextFileEntry(file: string, key: string): unknown {
  if (!existsSync(file)) return undefined;
  const raw: unknown = JSON.parse(readFileSync(file, 'utf8'));
  const parsed = KeyedRecordSchema.safeParse(raw);
  return parsed.success ? parsed.data[key] : undefined;
}

/**
 * The raw value `record` (the context's `key`) holds for `prefix`: undefined when there is no record or no entry for
 * it. A record that is not keyed by prefix throws, naming the file: `what` and `example` say what to record
 * (`the switch`, `{"b": true}`).
 */
export function prefixRecordValue(record: unknown, prefix: string | undefined,
  spec: { key: string; what: string; example: string }): unknown {
  if (record === undefined) return undefined;
  const parsed = KeyedRecordSchema.safeParse(record);
  if (!parsed.success) {
    throw new Error(`Invalid "${spec.key}" in ${CONTEXT_FILE}: ${JSON.stringify(record)}. Record ${spec.what} per ` +
      `deployment prefix, e.g. ${spec.example}, with "${UNPREFIXED_KEY}" for the deployment without one.`);
  }
  return parsed.data[recordKey(prefix)];
}

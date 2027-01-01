/**
 * voc-retention's role is the one allowed to delete customer data, and its grants fill eleven policies (its inline
 * policy, its object writes' and nine managed ones, each near its size quota), so statements are moved between them
 * and joined to make room (8.00.00, Q7). What the role may do is pinned here whatever the layout: every (effect,
 * action, resource, condition) its policies hold (lib/test-support/effective-permissions.ts), in the default build and
 * with the engineering agents, against `retention-role-permissions.json` beside this file. A change of that file is a
 * change of what the worker may do: review the entries the failure lists, then rewrite the file with
 * `WRITE_RETENTION_PERMISSIONS=1 npx vitest run lib/stacks/retention-role-permissions.test.ts` and review its diff.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { effectivePermissions } from '../test-support/effective-permissions';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

const ROLE = /^RetentionWorkerRetentionRole[0-9A-F]{8}$/;
const PINNED_FILE = join(__dirname, 'retention-role-permissions.json');
const PinnedSchema = z.object({ default: z.array(z.string()), engineering: z.array(z.string()) });
type Builds = z.infer<typeof PinnedSchema>;

let synthesized: Builds;
beforeAll(() => {
  const defaultBuild = synthProcessingTemplate({ withIndexes: true,
    context: { ...ENGINEERING_OFF, voicePersonas: false } });
  const engineering = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: true } });
  synthesized = { default: effectivePermissions(defaultBuild, ROLE), engineering: effectivePermissions(engineering, ROLE) };
  if (process.env.WRITE_RETENTION_PERMISSIONS === '1') {
    writeFileSync(PINNED_FILE, `${JSON.stringify({ $comment: 'Written by WRITE_RETENTION_PERMISSIONS=1 npx vitest run '
      + 'lib/stacks/retention-role-permissions.test.ts: what voc-retention\'s role may do (effect, action, resource, '
      + 'condition), lib/test-support/effective-permissions.ts. Review every change.', ...synthesized }, null, 2)}\n`);
  }
}, SYNTH_TIMEOUT_MS * 2);

/** The entries the build holds beyond the pinned ones, and the pinned ones it no longer holds. */
function drift(build: keyof Builds): { added: string[]; removed: string[] } {
  const pinned = PinnedSchema.parse(JSON.parse(readFileSync(PINNED_FILE, 'utf-8')))[build];
  const now = synthesized[build];
  const [pinnedSet, nowSet] = [new Set(pinned), new Set(now)];
  return { added: now.filter((entry) => !pinnedSet.has(entry)), removed: pinned.filter((entry) => !nowSet.has(entry)) };
}

describe('what voc-retention\'s role may do, whatever the layout of its policies', () => {
  it('allows and denies exactly the pinned entries in the default build', () => {
    expect(drift('default')).toStrictEqual({ added: [], removed: [] });
  });

  it('allows and denies exactly the pinned entries with the engineering agents', () => {
    expect(drift('engineering')).toStrictEqual({ added: [], removed: [] });
  });

  it('holds at least the role\'s own deletes in the pin, so an empty derivation cannot pass', () => {
    expect(synthesized.engineering.filter((entry) => entry.startsWith('["Allow","dynamodb:DeleteItem"')).length)
      .toBeGreaterThan(5);
  });
});

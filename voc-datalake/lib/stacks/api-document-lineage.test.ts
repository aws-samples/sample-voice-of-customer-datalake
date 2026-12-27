/**
 * A document's lineage (8.00.00, G138; lambda/shared/document_lineage.py): the projects API lists a cited review's
 * Bronze versions (`raw/`, `ws/{one id}/raw/`) and Silver history (`silver/`, `ws/{one id}/silver/`) by key, and reads
 * none of them. No grant was added for it: the role's workspace-object statement already holds `s3:ListBucket` on the
 * raw bucket with no condition (lib/utils/workspace-object-deletes.ts). These cases keep it so: a listing narrowed
 * later must still name the four prefixes, and no object of either tier is readable by the role.
 */
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { apiTemplate, rolePermissionsOf } from '../test-support/api-stack-template';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

const LINEAGE_PREFIXES = ['raw/*', 'silver/*', `ws/${WORKSPACE_ID_PATTERN}/raw/*`, `ws/${WORKSPACE_ID_PATTERN}/silver/*`];

/** A listing held by `s3:prefix` (any other condition does not parse, so it does not count as reaching them). */
const PrefixConditionSchema = z.object({ StringLike: z.object({ 's3:prefix': z.array(z.string()) }) });

const statements = () => rolePermissionsOf(apiTemplate(), 'ProjectsLambdaRole');

function reachesTheLineagePrefixes(condition: unknown): boolean {
  if (condition === undefined) return true;
  const parsed = PrefixConditionSchema.safeParse(condition);
  return parsed.success && LINEAGE_PREFIXES.every((prefix) => parsed.data.StringLike['s3:prefix'].includes(prefix));
}

describe('ProjectsLambdaRole lists a cited review\'s raw and Silver keys, and reads neither', () => {
  it('holds s3:ListBucket on a bucket whose listing reaches the four lineage prefixes', () => {
    const listings = statements().filter((s) => s.actions.includes('s3:ListBucket'));
    expect(listings.some((s) => reachesTheLineagePrefixes(s.condition))).toBe(true);
  });

  it('reads no object of the bronze or Silver tier', () => {
    const readers = statements().filter((s) => s.actions.includes('s3:GetObject'));
    for (const statement of readers) {
      expect(statement.resource).not.toMatch(/"\/(?:ws\/[^"/]+\/)?(?:raw|silver)\//);
    }
  });
});

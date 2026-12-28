/**
 * One statement of a synthesized policy document, read loosely: the fields the policy aspects read (exact-grants.ts,
 * audit-row-guard.ts, one-writer-rows.ts), every other field passed through. A reader that needs a field in a
 * narrower shape extends it.
 */
import { z } from 'zod';

export const PolicyStatementSchema = z.looseObject({
  Effect: z.string().optional(),
  Action: z.union([z.string(), z.array(z.string())]).optional(),
  Resource: z.unknown().optional(),
  Condition: z.unknown().optional(),
});

/** A statement's `Resource` as a policy names it: one ARN, or a list of them (strings or tokens). */
export const StatementResourceSchema = z.union([z.string(), z.array(z.unknown())]).optional();

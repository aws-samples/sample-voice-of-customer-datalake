/**
 * The plan-mode write tools' argument schemas, which the tools and the SPA's approval cards both parse with
 * (plan-write-schemas.ts): the sources each accepts, in order, and build_prototype's text bounds and id rule.
 */
import { describe, expect, it } from 'vitest';
import { z } from 'zod';
import { idSchema } from '../spec.js';
import {
  PROTOTYPE_LIMITS, buildPrototypeArgsSchema, runSourceArgsSchema, setSourceEnabledArgsSchema,
} from './plan-write-schemas.js';
import { RUN_SOURCE_IDS, SCHEDULED_SOURCE_IDS } from './scraper-schemas.js';
import * as manifests from '../../../plugin-capabilities.js';

describe('the plan-mode write schemas', () => {
  it('run_source and set_source_enabled take exactly their sources, in order', () => {
    expect(runSourceArgsSchema.shape.source.options).toStrictEqual([...RUN_SOURCE_IDS]);
    expect(setSourceEnabledArgsSchema.shape.source.options).toStrictEqual([...SCHEDULED_SOURCE_IDS]);
    expect(runSourceArgsSchema.safeParse({ source: 'webscraper' }).success).toBe(false);
    expect(setSourceEnabledArgsSchema.safeParse({ source: 'web_reviews', enabled: true, extra: 1 }).success).toBe(false);
  });

  it('their sources are the manifests\u2019 lists (plugin-capabilities.ts, 8.00.00), never spelled out', () => {
    expect(runSourceArgsSchema.shape.source.options).toStrictEqual([...manifests.RUN_SOURCE_IDS]);
    expect(setSourceEnabledArgsSchema.shape.source.options).toStrictEqual([...manifests.SCHEDULED_SOURCE_IDS]);
  });

  it('build_prototype holds its title and feedback to their bounds', () => {
    const { titleChars, feedbackChars } = PROTOTYPE_LIMITS;
    const schema = buildPrototypeArgsSchema(idSchema);
    const args = (title: string, feedback: string) => schema.safeParse({ project_id: 'proj_1', title, feedback }).success;
    expect(args('t'.repeat(titleChars), 'f'.repeat(feedbackChars))).toBe(true);
    expect(args('t'.repeat(titleChars + 1), 'f')).toBe(false);
    expect(args('t', 'f'.repeat(feedbackChars + 1))).toBe(false);
    expect(args('   ', 'f')).toBe(false);
  });

  it('build_prototype checks every id with the id rule it is given', () => {
    const onlyProj = z.string().regex(/^proj_/u);
    expect(buildPrototypeArgsSchema(onlyProj).safeParse({ project_id: 'proj_1', base_prototype_id: 'proto_1' }).success).toBe(false);
    expect(buildPrototypeArgsSchema(idSchema).safeParse({ project_id: 'proj_1', base_prototype_id: 'proto_1' }).success).toBe(true);
    expect(buildPrototypeArgsSchema(idSchema).safeParse({ project_id: '..' }).success).toBe(false);
  });
});

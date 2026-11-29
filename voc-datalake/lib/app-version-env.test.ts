/**
 * `APP_VERSION` on every Lambda that names voc-aggregates, across the WHOLE app (7.133.00, lib/utils/app-version-env.ts):
 * the retention windows' upgrade step (scripts/retention/move_windows.py) refuses unless every such function reports a
 * release that reads the windows from the platform row, so a function without it would block the step for good.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { appVersion } from './utils/connector-version';
import { cleanupAssemblyDirs, synthApp } from './test-support/synth-app';

const FunctionSchema = z.object({
  Type: z.literal('AWS::Lambda::Function'),
  Properties: z.object({ Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional() }),
});
const TemplateSchema = z.object({ Resources: z.record(z.string(), z.unknown()) });

const app = synthApp({});
afterAll(cleanupAssemblyDirs);

/** Every function of every stack: its stack, logical id and environment. */
const functions = app.stackNames.flatMap((stack) =>
  Object.entries(TemplateSchema.parse(app.template(stack)).Resources).flatMap(([id, resource]) => {
    const fn = FunctionSchema.safeParse(resource);
    return fn.success ? [{ name: `${stack}/${id}`, env: fn.data.Properties.Environment?.Variables ?? {} }] : [];
  }));

describe('APP_VERSION on the readers of voc-aggregates', () => {
  it('the app has readers of voc-aggregates to check', () => {
    expect(functions.filter((fn) => 'AGGREGATES_TABLE' in fn.env).length).toBeGreaterThan(20);
  });

  it('every function naming AGGREGATES_TABLE carries APP_VERSION, the release', () => {
    const missing = functions.filter((fn) => 'AGGREGATES_TABLE' in fn.env && fn.env.APP_VERSION !== appVersion());
    expect(missing.map((fn) => fn.name)).toStrictEqual([]);
  });
});

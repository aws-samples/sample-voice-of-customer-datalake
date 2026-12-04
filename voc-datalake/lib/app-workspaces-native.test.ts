/**
 * `-c workspacesNative=true` across the WHOLE app (3h-S12a-1, lib/utils/workspaces-native.ts): every Lambda of every
 * stack, Python and Node, inline or bundled, gets `PROJECTS_RESOLVE=true`. The default synth (off) is pinned
 * byte-for-byte by app-baseline.test.ts, which is what proves the flag is opt-in.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from './test-support/synth-app';
import { PROJECTS_RESOLVE_ENV, PROJECTS_RESOLVE_ON } from './utils/workspaces-native';

const ResourcesSchema = z.object({ Resources: z.record(z.string(), z.object({
  Type: z.string(),
  Properties: z.object({ Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional() })
    .optional(),
})) });

/** CDK's own handlers, raw `CfnResource`s of the function type the aspect does not visit, which run none of this
 *  repo's code (log-retention.ts names the same kinds): the S3 auto-delete and bucket notifications handlers, and a
 *  cross-region export's reader and writer. */
const CDK_HANDLERS = /^(CustomS3AutoDeleteObjectsCustomResourceProviderHandler|BucketNotificationsHandler|CustomCrossRegionExport)/;

const native = synthApp({ workspacesNative: 'true' });
afterAll(cleanupAssemblyDirs);

describe('workspacesNative=true', () => {
  it('sets PROJECTS_RESOLVE=true on every Lambda of every stack', () => {
    const functions = native.stackNames.flatMap((stack) => Object.entries(ResourcesSchema.parse(native.template(stack))
      .Resources).filter(([id, resource]) => resource.Type === 'AWS::Lambda::Function' && !CDK_HANDLERS.test(id))
      .map(([id, resource]) => ({ id: `${stack}/${id}`, value: resource.Properties?.Environment?.Variables[PROJECTS_RESOLVE_ENV] })));
    expect(functions.length).toBeGreaterThan(20);
    expect(functions.filter((fn) => fn.value !== PROJECTS_RESOLVE_ON).map((fn) => fn.id)).toStrictEqual([]);
  }, SYNTH_TIMEOUT_MS);
});

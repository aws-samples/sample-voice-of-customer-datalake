/**
 * Test support: the model check's counts a spec's run wrote (bedrock/model-fallback.ts `countModelCheck`, EMF lines
 * naming a `Deployment`), read from the spied `console.log`, as `[metric, surface]` each.
 */
import { vi } from 'vitest';
import { z } from 'zod';

const countLineSchema = z.object({
  _aws: z.object({ CloudWatchMetrics: z.array(z.object({ Metrics: z.array(z.object({ Name: z.string() })) })) }),
  Surface: z.unknown(),
});

/** The model check's counts written since `console.log`'s spy was last cleared: [metric, surface] each. */
export function modelCheckCounts(): [string, unknown][] {
  return vi.mocked(console.log).mock.calls.flatMap(([line]): [string, unknown][] => {
    if (typeof line !== 'string' || !line.includes('"Deployment"')) return [];
    const entry = countLineSchema.parse(JSON.parse(line));
    return [[entry._aws.CloudWatchMetrics[0]?.Metrics[0]?.Name ?? '', entry.Surface]];
  });
}

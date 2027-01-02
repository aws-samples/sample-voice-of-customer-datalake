/**
 * 7.608.00's upgrade of a deployment already deployed with `-c engineeringAgents=true` (CHANGELOG 7.608.00, Upgrade
 * notes): two deploys, the first with `-c engineeringBusDrain=true`, because 7.607.00's bus policy and the new one
 * together pass EventBridge's 10,240 characters (lib/stacks/engineering-bus.test.ts measures both steps). Step 1 must
 * keep every run's data and everything step 2 needs: across the WHOLE app, the drain changes only the bus's policy
 * resources, and VocCoreStack's template not at all. The flag off instead (the note as first written) would remove
 * VocCoreStack's engineering table and bucket, and VocProcessingStack's image repositories and log groups, all retained
 * under fixed names, so the next deploy would stop on them.
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS, type SynthResult } from './test-support/synth-app';
import { byCodeUnit } from './utils/compare';

afterAll(() => cleanupAssemblyDirs());

const ResourcesSchema = z.object({ Resources: z.record(z.string(), z.looseObject({ Type: z.string() })) });
/** The bus's policy: one resource per statement (lib/stacks/engineering-bus.ts `addPolicy`). The only type step 1
 *  may add, remove or change. */
const BUS_POLICY = 'AWS::Events::EventBusPolicy';

/** Each stack's resources by logical id, as `Type` plus the rest of the resource's JSON. */
function resourcesOf(result: SynthResult): Map<string, Map<string, string>> {
  return new Map(result.stackNames.map((name) => [name, new Map(Object.entries(ResourcesSchema.parse(result.template(name))
    .Resources).map(([id, resource]) => [id, `${resource.Type} ${JSON.stringify(resource)}`]))]));
}

/** The logical ids, per stack, that `step` adds, removes or changes against `deployed`. */
function changed(deployed: Map<string, Map<string, string>>, step: Map<string, Map<string, string>>): Map<string, string[]> {
  return new Map([...deployed].map(([name, before]) => {
    const after = step.get(name) ?? new Map<string, string>();
    const ids = new Set([...before.keys(), ...after.keys()]);
    return [name, [...ids].filter((id) => before.get(id) !== after.get(id)).sort(byCodeUnit)];
  }));
}

describe("7.608.00's two-deploy upgrade of the engineering bus", () => {
  const deployed = resourcesOf(synthApp({ engineeringAgents: true }));

  it('changes only the bus policy\'s resources in step 1, in every stack, and VocCoreStack not at all', () => {
    const step1 = resourcesOf(synthApp({ engineeringAgents: true, engineeringBusDrain: true }));
    const drained = changed(deployed, step1);
    // Each changed id's type as either synth has it: one step 1 adds is typed by step 1, one it removes by the deployed.
    const typeOf = (name: string, id: string) =>
      (deployed.get(name)?.get(id) ?? step1.get(name)?.get(id) ?? '').split(' ')[0];
    expect([...drained].flatMap(([name, ids]) => ids.filter((id) => typeOf(name, id) !== BUS_POLICY)
      .map((id) => `${name}/${id}`))).toStrictEqual([]);
    expect(drained.get('VocCoreStack')).toStrictEqual([]);
    expect((drained.get('VocProcessingStack') ?? []).length).toBeGreaterThan(0);
  }, SYNTH_TIMEOUT_MS);

  it('would lose the engineering table, bucket, image repositories and log groups with the flag off instead', () => {
    const off = resourcesOf(synthApp({ engineeringAgents: false }));
    // Removed: in the deployed template and not in the flag-off one.
    const removed = (name: string, type: string) => [...(deployed.get(name) ?? new Map<string, string>())]
      .filter(([id, resource]) => resource.startsWith(`${type} `) && !(off.get(name)?.has(id) ?? false));
    expect([removed('VocCoreStack', 'AWS::DynamoDB::Table').length, removed('VocCoreStack', 'AWS::S3::Bucket').length,
      removed('VocProcessingStack', 'AWS::ECR::Repository').length, removed('VocProcessingStack', 'AWS::Logs::LogGroup').length])
      // (7.614.00: 10 -> 12, the Bedrock data retention resource's handler's and provider's log groups; 7.617.00:
      // 12 -> 14, the Fable price resource's; 8.00.00, G246: 14 -> 15, the run reports builder's, voc-engineering-reports)
      .toStrictEqual([1, 1, 4, 15]);
  }, SYNTH_TIMEOUT_MS);
});

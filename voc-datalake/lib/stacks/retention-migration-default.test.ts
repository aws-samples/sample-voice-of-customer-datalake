/**
 * voc-retention with -c migrationDefault=<id> (lib/utils/migration-default.ts; 3g3-c Option A's rest, slice 2b,
 * TENETS.md D5): between M2's engineering copy and M3's step 7 the engineering scope is still `default`, and the
 * erasure also walks the copies M2 writes under default's id. The worker gets `MIGRATION_DEFAULT_WORKSPACE`; its
 * engineering erasure's partitions are `default`'s and (8.00.00 per workspace) any one workspace id's, whatever the flag;
 * no other function changes, and without the engineering agents the flag adds nothing.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { findWorkerFunction } from '../test-support/worker-function';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { ONE_WORKSPACE } from '../test-support/iam-conditions';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

/** A well-formed workspace id, made up, and the variable, written out rather than imported: the oracle. */
const DEFAULT_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';
const ENV = 'MIGRATION_DEFAULT_WORKSPACE';
/** A statement's leading keys, as the template spells them (beside its other condition keys). */
const keys = (partitions: string[]) => `"dynamodb:LeadingKeys":${JSON.stringify(partitions)}`;
const ResourcesSchema = z.object({ Resources: z.record(z.string(), z.unknown()) });

let flagged: Template;
let unflagged: Template;
let withoutEngineering: Template;
beforeAll(() => {
  flagged = synthProcessingTemplate({ withIndexes: true,
    context: { engineeringAgents: true, migrationDefault: DEFAULT_ID } });
  unflagged = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: true } });
  withoutEngineering = synthProcessingTemplate({ withIndexes: true,
    context: { ...ENGINEERING_OFF, migrationDefault: DEFAULT_ID } });
}, SYNTH_TIMEOUT_MS);
const worker = (template: Template) => findWorkerFunction(template, 'voc-retention-');

describe('voc-retention with -c migrationDefault', () => {
  it("carries default's id for the erasure, and the engineering scope stays default", () => {
    const variables = worker(flagged).Environment.Variables;
    expect(variables[ENV]).toBe(DEFAULT_ID);
    expect(variables).not.toHaveProperty('ENGINEERING_WORKSPACE');
    expect(worker(unflagged).Environment.Variables).not.toHaveProperty(ENV);
  });

  it("walks each engineering erasure partition under default then any one workspace id, never the id spelled", () => {
    // (8.00.00 per workspace: every workspace's engineering data is the erasure's, so the grants name the pattern,
    // which matches the id; the walk takes the id from MIGRATION_DEFAULT_WORKSPACE.)
    const json = JSON.stringify(flagged.toJSON());
    const any = ONE_WORKSPACE;
    for (const partitions of [
      ['ISSUE_RUN#default', `ISSUE_RUN#${any}`],
      ['WS#default#RUNLIST#*', 'WS#default#RUN#*', `WS#${any}#RUNLIST#*`, `WS#${any}#RUN#*`],
      ['WS#default#RUN#*', `WS#${any}#RUN#*`],
      ['WS#default#AMEM#*', `WS#${any}#AMEM#*`],
    ]) expect(json).toContain(keys(partitions));
    expect(JSON.stringify(unflagged.toJSON())).not.toContain(DEFAULT_ID);
  });

  it("spells the id in voc-retention's own resources only, and splits off no overflow policy", () => {
    // The worker's variable and its role's erasure statements; no other resource names the id.
    const spelled = (template: Template) => Object.entries(ResourcesSchema.parse(template.toJSON()).Resources)
      .filter(([, resource]) => JSON.stringify(resource).includes(DEFAULT_ID)).map(([id]) => id.replace(/[0-9A-F]{8}$/, ''));
    expect([...new Set(spelled(flagged))].filter((id) => !id.startsWith('RetentionWorker'))).toStrictEqual([]);
    expect(Object.keys(flagged.findResources('AWS::IAM::ManagedPolicy'))
      .filter((id) => id.startsWith('RetentionWorkerRetentionRoleOverflow'))).toStrictEqual([]);
  });

  it('adds nothing without the engineering agents (no engineering erasure to point)', () => {
    expect(worker(withoutEngineering).Environment.Variables).not.toHaveProperty(ENV);
    expect(JSON.stringify(withoutEngineering.toJSON())).not.toContain(DEFAULT_ID);
  });

  it('fails the synth on a value that is no workspace id, with the engineering agents or without', () => {
    for (const engineeringAgents of [true, false]) {
      expect(() => synthProcessingTemplate({ context: { engineeringAgents, migrationDefault: 'default' } }))
        .toThrow(/Invalid -c migrationDefault/);
    }
  });
});

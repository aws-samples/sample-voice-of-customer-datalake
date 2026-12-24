/**
 * What the specs of a switch recorded per deployment share (lib/utils/workspaces-native.ts, the projects' switch, and
 * lib/utils/engineering-workspace.ts with engineering-workspace-record.ts, the engineering scope): the local record read
 * from a cdk.context.json, the deployed record's SSM parameter as a stack writes it, and a reader of that parameter that
 * records what it was asked.
 */
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import type { DeployedRecordReader, DeployedRecordRequest } from '../utils/workspaces-native';

/** What `read` makes of a cdk.context.json holding `{[key]: record}`, of one holding no `key`, and of no file. */
export function contextRecordReads(key: string, record: unknown, read: (file: string) => unknown): unknown[] {
  const dir = mkdtempSync(join(tmpdir(), 'voc-record-'));
  try {
    const file = join(dir, 'cdk.context.json');
    writeFileSync(file, JSON.stringify({ [key]: record }));
    const recorded = read(file);
    writeFileSync(file, JSON.stringify({ protectData: true }));
    return [recorded, read(file), read(join(dir, 'absent.json'))];
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

const WrittenParameterSchema = z.object({
  Properties: z.object({ Name: z.string(), Type: z.string(), Value: z.string() }),
  DeletionPolicy: z.string(),
});

/** The SSM parameters `write` puts in a stack `Core` of an app with `context`: name, type, value and deletion policy. */
export function writtenParameters(
  context: Record<string, unknown>, write: (stack: cdk.Stack) => void,
): z.infer<typeof WrittenParameterSchema>[] {
  const stack = new cdk.Stack(new cdk.App({ context }), 'Core');
  write(stack);
  return Object.values(Template.fromStack(stack).findResources('AWS::SSM::Parameter'))
    .map((resource) => WrittenParameterSchema.parse(resource));
}

/** A deployed record's reader answering not found in the deployment's account, and the requests it got, in order. */
export function recordingNotFoundReader(): { asked: DeployedRecordRequest[]; read: DeployedRecordReader } {
  const asked: DeployedRecordRequest[] = [];
  const read: DeployedRecordReader = (request) => {
    asked.push(request);
    return Promise.resolve({ kind: 'not-found', account: 'deployment' });
  };
  return { asked, read };
}

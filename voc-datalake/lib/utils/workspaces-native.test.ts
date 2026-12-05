/**
 * lib/utils/workspaces-native.ts (3h-S12a-1): `-c workspacesNative` parsed strictly, and with it on every Lambda gets
 * `PROJECTS_RESOLVE=true`, the value lambda/shared/project_request_scope.py reads (LOCKSTEP). The whole app's synth:
 * app-workspaces-native.test.ts.
 */
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { applyAppAspects } from './app-aspects';
import {
  PROJECTS_RESOLVE_ENV, PROJECTS_RESOLVE_ON, UNPREFIXED_KEY, parseWorkspacesNative, recordedWorkspacesNative,
  unrecordedNote, workspacesNativeSwitch,
} from './workspaces-native';

const LAMBDA = join(__dirname, '..', '..', 'lambda');
/** A function's `PROJECTS_RESOLVE` alone, where it has an environment. */
const SwitchVariableSchema = z.record(z.string(), z.object({
  Properties: z.object({ Environment: z.object({ Variables: z.object({ [PROJECTS_RESOLVE_ENV]: z.unknown() }) }).optional() }),
}));

/** Each of two functions' `PROJECTS_RESOLVE` (a Python one and a Node one, in an app with `context`, rewritten by
 *  the app's aspects), or undefined where it has none. */
function variables(context: Record<string, unknown>): unknown[] {
  const app = new cdk.App({ context });
  const stack = new cdk.Stack(app, 'Fixture', { env: { account: '111111111111', region: 'us-east-1' } });
  new lambda.Function(stack, 'Py', {
    runtime: lambda.Runtime.PYTHON_3_15, handler: 'h.handler', code: lambda.Code.fromInline('def handler(e, c): pass'),
  });
  new lambda.Function(stack, 'Node', {
    runtime: lambda.Runtime.NODEJS_24_X, handler: 'index.handler', code: lambda.Code.fromInline('exports.handler = 1'),
  });
  applyAppAspects(app, { auditRowTables: {} });
  const functions = SwitchVariableSchema.parse(Template.fromStack(stack).findResources('AWS::Lambda::Function'));
  return Object.values(functions).map((fn) => fn.Properties.Environment?.Variables[PROJECTS_RESOLVE_ENV]);
}

describe('parseWorkspacesNative', () => {
  it.each([undefined, null, '', false, 'false'])('reads %s as off', (raw) => {
    expect(parseWorkspacesNative(raw)).toBe(false);
  });

  it.each([true, 'true'])('reads %s as on', (raw) => {
    expect(parseWorkspacesNative(raw)).toBe(true);
  });

  it.each(['True', 'yes', '1', 1, 'on'])('refuses %s, naming the flag', (raw) => {
    expect(() => parseWorkspacesNative(raw)).toThrow(/-c workspacesNative=/);
  });
});

describe('the projects switch on every Lambda', () => {
  it('sets PROJECTS_RESOLVE=true on every function, Python and Node, with -c workspacesNative=true', () => {
    expect(variables({ workspacesNative: 'true' })).toStrictEqual([PROJECTS_RESOLVE_ON, PROJECTS_RESOLVE_ON]);
  });

  it('sets nothing when off, so a default deployment does not move', () => {
    expect(variables({})).toStrictEqual([undefined, undefined]);
  });

  it('names the variable and its one value as the Python runtime reads them (LOCKSTEP)', () => {
    const python = readFileSync(join(LAMBDA, 'shared', 'project_request_scope.py'), 'utf8');
    expect(python).toMatch(new RegExp(`^RESOLVE_ENV: Final = '${PROJECTS_RESOLVE_ENV}'$`, 'm'));
    expect(python).toMatch(new RegExp(`^RESOLVE_ON: Final = '${PROJECTS_RESOLVE_ON}'$`, 'm'));
  });
});

describe('the switch recorded per deployment prefix (3h-S12a-2a)', () => {
  const RECORD = { b: true };

  it('refuses a -c that turns off the true cdk.context.json records for this prefix, naming the key to edit', () => {
    expect(() => workspacesNativeSwitch('false', RECORD, 'b'))
      .toThrow(/records "workspacesNative": \{"b": true\} for the deployment with prefix b\. To change it, edit/);
  });

  it('refuses a -c that turns on the false cdk.context.json records for this prefix, with no word of stranding', () => {
    expect(() => workspacesNativeSwitch('true', { b: false }, 'b'))
      .toThrow(/^-c workspacesNative=true contradicts .*\{"b": false\}.*and deploy without the -c\.$/);
  });

  it("never turns on, nor holds on, a deployment another prefix's record names", () => {
    expect(workspacesNativeSwitch(RECORD, RECORD, undefined)).toStrictEqual({ on: false, unrecorded: false });
    expect(workspacesNativeSwitch('false', RECORD, undefined)).toStrictEqual({ on: false, unrecorded: false });
  });

  it('keeps the recorded true on for its prefix on a deploy that gives no -c, with nothing to say', () => {
    expect(workspacesNativeSwitch(RECORD, RECORD, 'b')).toStrictEqual({ on: true, unrecorded: false });
    expect(workspacesNativeSwitch({ [UNPREFIXED_KEY]: true }, undefined, undefined))
      .toStrictEqual({ on: true, unrecorded: false });
  });

  it('says for this prefix when the switch is on from -c alone', () => {
    expect(workspacesNativeSwitch('true', RECORD, undefined)).toStrictEqual({ on: true, unrecorded: true });
    expect(unrecordedNote(undefined)).toContain(`for the deployment without a prefix: record "workspacesNative": ` +
      `{"${UNPREFIXED_KEY}": true} in voc-datalake/cdk.context.json for this prefix`);
  });

  it('names cdk.context.json, not the -c, for a record not keyed by prefix or a value not a boolean', () => {
    expect(() => workspacesNativeSwitch('true', true, 'b')).toThrow(/^Invalid "workspacesNative" in voc-datalake\/cdk/);
    expect(() => workspacesNativeSwitch({ b: 'yes' }, { b: 'yes' }, 'b'))
      .toThrow(/^Invalid "workspacesNative": \{"b": "yes"\} in voc-datalake\/cdk\.context\.json/);
  });

  it("reads cdk.context.json's own record, and none without the key or the file", () => {
    const dir = mkdtempSync(join(tmpdir(), 'voc-native-'));
    try {
      const file = join(dir, 'cdk.context.json');
      writeFileSync(file, JSON.stringify({ workspacesNative: RECORD }));
      expect(recordedWorkspacesNative(file)).toStrictEqual(RECORD);
      writeFileSync(file, JSON.stringify({ protectData: true }));
      expect(recordedWorkspacesNative(file)).toBeUndefined();
      expect(recordedWorkspacesNative(join(dir, 'absent.json'))).toBeUndefined();
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });
});

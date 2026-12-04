/**
 * lib/utils/workspaces-native.ts (3h-S12a-1): `-c workspacesNative` parsed strictly, and with it on every Lambda gets
 * `PROJECTS_RESOLVE=true`, the value lambda/shared/project_request_scope.py reads (LOCKSTEP). The whole app's synth:
 * app-workspaces-native.test.ts.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { applyAppAspects } from './app-aspects';
import { PROJECTS_RESOLVE_ENV, PROJECTS_RESOLVE_ON, parseWorkspacesNative } from './workspaces-native';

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

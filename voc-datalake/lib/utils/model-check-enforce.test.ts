/**
 * `-c modelCheckEnforce` (model-check-enforce.ts): off sets `MODEL_CHECK_ENFORCE=false` on every Lambda; on
 * (the default) sets nothing, so a deployment that leaves it alone keeps its templates; any other value fails the synth.
 */
import { describe, expect, it } from 'vitest';
import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { applyModelCheckEnforceEnv, MODEL_CHECK_ENFORCE_ENV, parseModelCheckEnforce } from './model-check-enforce';

const FunctionSchema = z.object({
  Properties: z.object({ Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }) }),
});

function functionsEnv(context: Record<string, unknown>): Record<string, unknown>[] {
  const app = new cdk.App({ context });
  const stack = new cdk.Stack(app, 'Host');
  for (const id of ['One', 'Two']) {
    new lambda.Function(stack, id, {
      runtime: lambda.Runtime.PYTHON_3_15, handler: 'index.handler', code: lambda.Code.fromInline('x'),
      environment: { KEEP: 'yes' },
    });
  }
  applyModelCheckEnforceEnv(app);
  const functions = Template.fromStack(stack).findResources('AWS::Lambda::Function');
  return Object.values(functions).map((fn) => FunctionSchema.parse(fn).Properties.Environment.Variables);
}

describe('-c modelCheckEnforce', () => {
  it.each(['false', false, 'FALSE'])('off (%s): every Lambda reads MODEL_CHECK_ENFORCE=false, its other env kept', (value) => {
    expect(functionsEnv({ modelCheckEnforce: value })).toStrictEqual([
      { KEEP: 'yes', [MODEL_CHECK_ENFORCE_ENV]: 'false' }, { KEEP: 'yes', [MODEL_CHECK_ENFORCE_ENV]: 'false' }]);
  });

  it.each([undefined, 'true', true])('on (%s): nothing set, so the templates do not move', (value) => {
    expect(functionsEnv(value === undefined ? {} : { modelCheckEnforce: value }))
      .toStrictEqual([{ KEEP: 'yes' }, { KEEP: 'yes' }]);
  });

  it('a value that is not a boolean fails the synth by name', () => {
    expect(() => parseModelCheckEnforce('off')).toThrow('Unrecognized modelCheckEnforce context value: "off"');
  });
});

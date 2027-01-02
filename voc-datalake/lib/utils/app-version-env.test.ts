/**
 * The `APP_VERSION` aspect on one function (lib/utils/app-version-env.ts): set on a function that names voc-aggregates,
 * left off one that does not, and a synth error (never a silent "no function") when aws-cdk-lib no longer keeps the
 * function's variables where the aspect reads them. The whole-app check: lib/app-version-env.test.ts.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { describe, expect, it } from 'vitest';

import { applyAppVersionEnv } from './app-version-env';
import { appVersion } from './connector-version';

function stackWith(environment: Record<string, string>): { stack: cdk.Stack; fn: lambda.Function } {
  const stack = new cdk.Stack(new cdk.App(), 'Versioned');
  const fn = new lambda.Function(stack, 'Reader', {
    runtime: lambda.Runtime.PYTHON_3_15, handler: 'index.handler', code: lambda.Code.fromInline('def handler(e, c): pass'),
    environment,
  });
  applyAppVersionEnv(stack);
  return { stack, fn };
}

describe('the APP_VERSION aspect', () => {
  it('sets the release on a function naming AGGREGATES_TABLE, and nothing on one that does not', () => {
    const variables = (environment: Record<string, string>): string =>
      Object.values(Template.fromStack(stackWith(environment).stack).findResources('AWS::Lambda::Function'))
        .map((resource) => JSON.stringify(resource)).join('');
    expect(variables({ AGGREGATES_TABLE: 'voc-aggregates' })).toContain(`"APP_VERSION":"${appVersion()}"`);
    expect(variables({ OTHER_TABLE: 'voc-other' })).not.toContain('APP_VERSION');
  });

  it('fails the synth when the function keeps no readable variables, instead of setting APP_VERSION nowhere', () => {
    const { stack, fn } = stackWith({ AGGREGATES_TABLE: 'voc-aggregates' });
    Reflect.set(fn, 'environment', {});
    expect(() => Template.fromStack(stack)).toThrow(/cannot read the environment of Versioned\/Reader/);
  });
});

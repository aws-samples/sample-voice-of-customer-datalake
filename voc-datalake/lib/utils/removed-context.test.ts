/**
 * lib/utils/removed-context.ts: a context key a release removed fails the synth with its release and what to do,
 * through the app's aspects (applyAppAspects), whatever value it carries. The whole app's synth:
 * app-inference-scope.test.ts ("refuses -c customModels at synth").
 */
import * as cdk from 'aws-cdk-lib';
import { describe, expect, it } from 'vitest';

import { applyAppAspects } from './app-aspects';
import { refuseRemovedContext } from './removed-context';

describe('refuseRemovedContext', () => {
  it.each([
    ['a registry', JSON.stringify([{ key: 'nova', id: 'amazon.nova-pro-v1:0' }])],
    ['an empty list', '[]'],
    ['a parsed list', []],
  ])('refuses -c customModels with %s (8.00.00)', (_, value) => {
    const app = new cdk.App({ context: { customModels: value } });
    expect(() => refuseRemovedContext(app)).toThrow(/^-c customModels was removed in 8\.00\.00: .*Upgrade notes\)\.$/);
  });

  it('refuses it in the app\'s aspects, before any rewrite', () => {
    const app = new cdk.App({ context: { customModels: '[]' } });
    new cdk.Stack(app, 'S');
    expect(() => applyAppAspects(app, { auditRowTables: {} })).toThrow(/-c customModels was removed in 8\.00\.00/);
  });

  it('passes an app without a removed key', () => {
    const app = new cdk.App({ context: { inferenceScope: 'global' } });
    expect(() => refuseRemovedContext(app)).not.toThrow();
  });
});

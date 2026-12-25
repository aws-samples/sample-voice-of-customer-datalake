/**
 * The web app's projects switch (config.json `features.projectsPerWorkspace`, docs/multi-workspace.md "3h, the
 * switch"): the same decision as every Lambda's PROJECTS_RESOLVE (lib/utils/workspaces-native.ts), so a workspace's
 * pages offer its own projects only once the Lambdas read them there. deploy.sh writes it from the output.
 */
import { describe, expect, it } from 'vitest';
import { Template } from 'aws-cdk-lib/assertions';

import { apiTemplate, buildApiStack } from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import type { VocApiStack } from './api-stack';

const projectsFeature = (stack: VocApiStack): unknown => {
  const features: unknown = stack.runtimeConfig['features'];
  return typeof features === 'object' && features !== null ? Object.entries(features)
    .find(([key]) => key === 'projectsPerWorkspace')?.[1] : undefined;
};

describe('the web app\'s projects switch', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('is off, with no output, by default', () => {
    expect(projectsFeature(buildApiStack())).toBe(false);
    expect(Object.keys(apiTemplate().findOutputs('ProjectsPerWorkspace'))).toStrictEqual([]);
  });

  it('leaves the hard delete\'s WorkspaceDeleteAvailable output as it was: on by default, none with -c workspaceHardDelete=false', () => {
    expect(Object.values(apiTemplate().findOutputs('WorkspaceDeleteAvailable')).map((output) => output.Value))
      .toStrictEqual(['true']);
    expect(Object.keys(Template.fromStack(buildApiStack({ workspaceHardDelete: false }))
      .findOutputs('WorkspaceDeleteAvailable'))).toStrictEqual([]);
  });

  it('is on, with the ProjectsPerWorkspace output deploy.sh reads, with -c workspacesNative=true', () => {
    const stack = buildApiStack({ workspacesNative: true });
    expect(projectsFeature(stack)).toBe(true);
    expect(Object.values(Template.fromStack(stack).findOutputs('ProjectsPerWorkspace'))
      .map((output) => output.Value)).toStrictEqual(['true']);
  });
});

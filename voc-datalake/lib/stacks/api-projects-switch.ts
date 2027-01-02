/**
 * The web app's projects switch (config.json `features.projectsPerWorkspace`, docs/multi-workspace.md "3h, the
 * switch"): the same decision as every Lambda's PROJECTS_RESOLVE (lib/utils/workspaces-native.ts), so a workspace's
 * pages offer its own projects only once the Lambdas read them there.
 */
import * as cdk from 'aws-cdk-lib';

import { workspacesNativeOf } from '../utils/workspaces-native';

/**
 * config.json's `projectsPerWorkspace` for `stack`, always written. It is `workspacesNativeOf` the stack's app, the
 * one decision bin/ takes too: bin/ sets the app's `workspacesNative` context to the switch as resolved (given, or
 * detected: lib/utils/workspaces-native-detect.ts) before it builds any stack. When on it also adds the
 * `ProjectsPerWorkspace` output that frontend/scripts/deploy.sh writes the flag from (it reads a missing one as false).
 */
export function projectsSwitchFeature(stack: cdk.Stack): { projectsPerWorkspace: boolean } {
  const on = workspacesNativeOf(stack);
  if (on) {
    new cdk.CfnOutput(stack, 'ProjectsPerWorkspace', {
      value: 'true',
      description: 'Projects are per workspace (drives the frontend features.projectsPerWorkspace flag)',
    });
  }
  return { projectsPerWorkspace: on };
}

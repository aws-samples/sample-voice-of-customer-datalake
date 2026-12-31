/**
 * The deployment's Radar Exa key goes with VocProcessingStack when the deployment deletes its data with the stacks
 * (`-c protectData=false`, 8.00.00; lambda/custom_resources/radar_exa_key_cleanup.py, docs/radar.md "Exa"). It sits
 * beside `voc-radar-scan`, which reads the key (radar-scan-worker.ts), and off VocApiStack's resource budget
 * (api-engagement-budget.test.ts). VocProcessingStack is deleted after VocApiStack, whose Radar API writes the key, so
 * no save can follow the delete.
 *
 * The key (`/[<prefix>-]voc/radar/exa-api-key`, lib/utils/radar-exa-parameter.ts) is written by the Radar API on an
 * admin's save, so CloudFormation never owns it and a teardown used to leave it behind. The resource is in every
 * build, with `DeleteOnStackDelete` the deployment's `protectData` read (`'true'` when it is off): its handler
 * deletes the parameter on the resource's Delete only, and only when that says `'true'`, so switching `protectData`
 * moves a property and never deletes the key. It deletes only while its own stack is `DELETE_IN_PROGRESS` (8.00.00
 * review, cdk-iam-06: CloudFormation also sends Delete on the rollback of a failed update that added the resource, or
 * when a later release drops it, and the stack stays), so its role also describes that one stack
 * (`cloudformation:DescribeStacks` on `AWS::StackId`, as the creation seeds). Its role may delete exactly that one
 * parameter (no read, no KMS: a delete needs neither). A workspace's own key (`…/ws/{ws}/credentials/_radar_exa`) goes with the workspace's hard
 * delete, as its other credentials do.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';

import { dataProtectionOf } from '../utils/data-protection';
import { radarExaParameterName, radarExaParameterStatement } from '../utils/radar-exa-parameter';
import { createInlineSeed } from './core-auth';

/** Its own custom-resource type, so it is never counted as another `Custom::AWS` call. */
export const RADAR_EXA_KEY_CLEANUP_TYPE = 'Custom::RadarExaKeyCleanup';

export function cleanUpRadarExaKeyOnStackDelete(
  stack: cdk.Stack, deploymentPrefix: string | undefined, uniqueName: (baseName: string) => string,
): cdk.CustomResource {
  const deletesData = dataProtectionOf(stack).removalPolicy === cdk.RemovalPolicy.DESTROY;
  return createInlineSeed({ stack, uniqueName }, 'RadarExaKeyCleanup', {
    baseName: 'voc-radar-exa-key-cleanup',
    sourceFile: 'radar_exa_key_cleanup.py',
    description: "Deletes the deployment's Radar Exa key parameter on the stack's delete, with -c protectData=false",
    resourceType: RADAR_EXA_KEY_CLEANUP_TYPE,
    properties: {
      ParameterName: radarExaParameterName(deploymentPrefix),
      DeleteOnStackDelete: String(deletesData),
    },
    grant: (handler) => {
      handler.addToRolePolicy(radarExaParameterStatement(stack, deploymentPrefix, ['ssm:DeleteParameter']));
      handler.addToRolePolicy(new iam.PolicyStatement({
        actions: ['cloudformation:DescribeStacks'], resources: [cdk.Aws.STACK_ID],
      }));
    },
  });
}

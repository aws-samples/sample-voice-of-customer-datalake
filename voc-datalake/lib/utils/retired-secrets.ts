/**
 * The two Secrets Manager secrets 8.00.00 retires (lib/stacks/core-cdn-signing.ts `keepRetiredSecrets`: the CDN
 * signing key's and the design tools' tokens', about $0.40 a month each) are built ONLY for a deployment that existed
 * before this release, whose deployed VocApiStack imports their ARNs and whose values the upgrade copies into SSM; never
 * for a new one, which has neither (the owner's decision on the PR #606 review, tenet 7).
 *
 *   -c keepRetiredSecrets=true   built (an existing deployment's upgrade).
 *   -c keepRetiredSecrets=false  not built.
 *   (no -c)                      detected by bin/ before any stack is built (deployed-flag-detect.ts, as voc-projects'
 *                                TTL): the deployed record's value, else built when VocCoreStack exists and not when
 *                                it does not. A run the CDK CLI does not run builds them, as every synth did before,
 *                                so the unit tests' and the audit's templates keep the upgrade's shape; a CLI run
 *                                with no account does not (an existing deployment's deploy then fails safe:
 *                                CloudFormation refuses to drop an export its VocApiStack still imports).
 *
 * Deployed, the answer records itself: VocCoreStack writes the SSM parameter `/[<prefix>-]voc/upgrade/retired-secrets`
 * = `"true"` or `"false"` (`writeRetiredSecretsRecord`, deleted with the stack: a stack created again is a new
 * deployment), so a later deploy without the `-c` keeps what the first 8.00.00 deploy built.
 */
import * as cdk from 'aws-cdk-lib';
import * as ssm from 'aws-cdk-lib/aws-ssm';
import type { Node } from 'constructs';

import { deploymentOf } from './context-record';
import { optionalBooleanContext } from './context-flag';
import { resolveDeployedFlag, type DeployedFlagResolution, type ResolvedDeployedFlag } from './deployed-flag-detect';
import type { SwitchReaders } from './workspaces-native-detect';

export const RETIRED_SECRETS_CONTEXT = 'keepRetiredSecrets';

/** A raw context value: absent or empty → undefined (not given); `true` / `'true'` → kept; `false` / `'false'` → not
 *  built; anything else throws. */
export function parseRetiredSecrets(raw: unknown): boolean | undefined {
  return optionalBooleanContext(raw, RETIRED_SECRETS_CONTEXT);
}

/** Whether this synth builds the retired secrets, from its context (bin/ sets it; a stack built without bin/, as a
 *  unit test builds one, keeps the upgrade's shape). */
export function retiredSecretsKept(node: Node): boolean {
  return parseRetiredSecrets(node.tryGetContext(RETIRED_SECRETS_CONTEXT)) ?? true;
}

const PARAMETER_PATH = 'voc/upgrade/retired-secrets';

/** `/voc/upgrade/retired-secrets`, `/<prefix>-voc/upgrade/retired-secrets` on a prefixed deployment. */
export function retiredSecretsParameterName(prefix: string | undefined): string {
  return prefix === undefined ? `/${PARAMETER_PATH}` : `/${prefix}-${PARAMETER_PATH}`;
}

/** The answer as deployed, written in `stack` (bin/: VocCoreStack) for the deployment with `prefix`. */
export function writeRetiredSecretsRecord(stack: cdk.Stack, prefix: string | undefined, on: boolean): void {
  new ssm.StringParameter(stack, 'RetiredSecretsRecord', {
    parameterName: retiredSecretsParameterName(prefix),
    stringValue: String(on),
    description: 'Whether this deployment keeps the two secrets 8.00.00 retires (keepRetiredSecrets) as last ' +
      'deployed: a deploy without -c keepRetiredSecrets keeps it (docs/deployment.md).',
  }).applyRemovalPolicy(cdk.RemovalPolicy.DESTROY);
}

function undetectedNote(prefix: string | undefined): string {
  return `${RETIRED_SECRETS_CONTEXT} is off for this synth of ${deploymentOf(prefix)}: it was not detected, the CDK ` +
    `CLI having found no account (no credentials). Give -c ${RETIRED_SECRETS_CONTEXT}=true|false, or synthesize ` +
    'with credentials.';
}

/** Whether the deployment builds the retired secrets, before any stack is built (the module comment). */
export async function resolveRetiredSecrets(check: DeployedFlagResolution,
  readers: SwitchReaders): Promise<ResolvedDeployedFlag> {
  return resolveDeployedFlag(check, {
    context: RETIRED_SECRETS_CONTEXT,
    parameterName: retiredSecretsParameterName(check.prefix),
    recordMeaning: 'whether the retired secrets were kept as last deployed',
    words: {
      subject: 'whether the retired secrets are kept as deployed',
      reason: `A synth given no -c ${RETIRED_SECRETS_CONTEXT} reads it to build what the last deploy built`,
    },
    purpose: {
      given: `no -c ${RETIRED_SECRETS_CONTEXT} and no deployed record of it`,
      decides: 'to decide whether the secrets 8.00.00 retires are built (an existing deployment keeps them)',
    },
    withoutCli: true, withoutAccount: false, onNew: false, onExisting: true,
    undetectedNote: undetectedNote(check.prefix),
  }, readers);
}

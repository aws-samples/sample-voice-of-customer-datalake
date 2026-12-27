/**
 * The deployment's own SecureStrings (8.00.00, G151): SSM Parameter Store, standard tier (no monthly fee, 4 KB each),
 * encrypted with the deployment's customer-managed key, in place of the Secrets Manager secrets they replace (about
 * $0.40 a month each, TENETS.md tenet 7):
 *
 *   - `/[<prefix>-]voc/cdn/signing-key`: the CloudFront URL-signing key pair, `{publicKeyPem, privateKeyPem}` (was the
 *     secret `voc-cdn-signing-key-<account>-<region>`). Written once by the `CdnSigningKeys` custom resource
 *     (lib/stacks/core-cdn-signing.ts), read by the projects API and the assistant, which sign the private CDN paths.
 *   - `/[<prefix>-]voc/design/integrations`: the deployment's Figma and GitHub tokens, `{figma_token?, github_token?}`
 *     (was the secret `voc/design-integrations-<account>-<region>`). Read and written by the settings API only
 *     (`PUT /settings/design-system/integrations`, write-only through the API); a workspace's are its own
 *     `credentials/_design_tools` parameter (lib/utils/workspace-secrets.ts).
 *   - `/[<prefix>-]voc/digest/key` (8.01.00, G79): the deployment's digest key, 32 random bytes as hex, minted once by
 *     the `CdnSigningKeys` custom resource. Read by the projects API (a review link's reviewer counters), the
 *     engagement API (a public board's counters, a +1's delete record) and voc-retention (a +1 delete record's id it
 *     replaces), each with `ssm:GetParameter` on that name alone.
 *
 * CloudFormation cannot create a SecureString, so neither is a stack resource: the custom resource writes the key pair
 * (and, once, copies each old secret's value: the upgrade step, docs/deployment.md), the settings API the tokens. The
 * name is per deployment, the prefix on the `voc` segment as `DeploymentNaming.prefixed` places it (the convention of
 * lib/utils/radar-exa-parameter.ts); SSM is account- and region-scoped.
 *
 * The grants are exact: `ssm:GetParameter` (and `ssm:PutParameter` for a writer) on the one name, and the key's
 * `kms:Decrypt` (and `kms:Encrypt`) through SSM for that name only (`kms:EncryptionContext:PARAMETER_ARN`: a
 * standard-tier SecureString is encrypted by SSM calling KMS directly with the parameter's ARN as its context).
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';

/** The CDN signing key pair's path, before the deployment prefix and without the leading `/`. */
export const CDN_SIGNING_KEY_PARAMETER_PATH = 'voc/cdn/signing-key';
/** The deployment's design-tool tokens' path, before the deployment prefix and without the leading `/`. */
export const DESIGN_INTEGRATIONS_PARAMETER_PATH = 'voc/design/integrations';
/** (8.01.00, G79) The deployment's digest key's path (32 random bytes, hex: the HMAC key a short-lived row names a
 *  person's address by, lambda/shared/deployment_digest.py), minted once by the `CdnSigningKeys` custom resource. */
export const DIGEST_KEY_PARAMETER_PATH = 'voc/digest/key';
/** The environment variable a holder of the digest key reads its name from (shared/deployment_digest.py). */
export const DIGEST_KEY_PARAMETER_ENV = 'DIGEST_KEY_PARAMETER';

/** The environment variable the signers read the key pair's name from (shared/cloudfront_signing.py,
 *  lambda/stream/src/lib/cloudfront-signing.ts). */
export const CDN_SIGNING_PARAMETER_ENV = 'CDN_SIGNING_PARAMETER';
/** The environment variable the settings API reads the tokens' name from (api/settings_handler.py). */
export const DESIGN_INTEGRATIONS_PARAMETER_ENV = 'DESIGN_INTEGRATIONS_PARAMETER';
/** The environment variable a writer takes the key it encrypts with from (the settings API). */
export const DEPLOYMENT_PARAMETER_KEY_ENV = 'DEPLOYMENT_PARAMETER_KEY_ARN';

/** `/<prefixed path>`: the name from the path `prefixed` gives (`voc/…`, or `<prefix>-voc/…`). */
export function deploymentParameterName(prefixedPath: string): string {
  if (!/^[a-z0-9][a-z0-9-]*\/[a-z0-9/-]+$/.test(prefixedPath)) {
    throw new Error(`a deployment parameter's path is lower-case segments under the prefixed voc root: "${prefixedPath}"`);
  }
  return `/${prefixedPath}`;
}

/** (8.01.00, G79) The digest key's name, from the deployment's `prefixed` (the same in every stack of the app: the
 *  readers in VocApiStack and VocProcessingStack name it without a cross-stack reference). */
export function digestKeyParameterName(prefixed: (name: string) => string): string {
  return deploymentParameterName(prefixed(DIGEST_KEY_PARAMETER_PATH));
}

/** The parameter `name`'s ARN in `stack`'s account and region. */
export function deploymentParameterArn(stack: cdk.Stack, name: string): string {
  return stack.formatArn({
    service: 'ssm', resource: 'parameter', resourceName: name.slice(1), arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME,
  });
}

/** How a role holds one deployment parameter: read it (decrypted), or read and write it. */
export type DeploymentParameterAccess = 'read' | 'readWrite';

/**
 * The statements of `access` on the parameter `name` alone: `ssm:GetParameter` (and `ssm:PutParameter` for a writer)
 * on its ARN, and the deployment key's `kms:Decrypt` (and `kms:Encrypt`) through SSM for that name alone. For a holder
 * that is a customer-managed policy (lib/stacks/api-core-policies.ts); a role takes them with
 * {@link grantDeploymentParameter}.
 */
export function deploymentParameterStatements(stack: cdk.Stack, kmsKey: kms.IKey, name: string,
  access: DeploymentParameterAccess): iam.PolicyStatement[] {
  const arn = deploymentParameterArn(stack, name);
  const write = access === 'readWrite';
  return [
    new iam.PolicyStatement({
      actions: write ? ['ssm:GetParameter', 'ssm:PutParameter'] : ['ssm:GetParameter'], resources: [arn],
    }),
    new iam.PolicyStatement({
      actions: write ? ['kms:Decrypt', 'kms:Encrypt'] : ['kms:Decrypt'],
      resources: [kmsKey.keyArn],
      conditions: {
        StringEquals: {
          'kms:ViaService': `ssm.${stack.region}.amazonaws.com`,
          'kms:EncryptionContext:PARAMETER_ARN': arn,
        },
      },
    }),
  ];
}

/** The environment a holder of `access` on a deployment parameter needs: the key, for a writer; nothing for a reader. */
export function deploymentParameterEnvironment(kmsKey: kms.IKey, access: DeploymentParameterAccess): Record<string, string> {
  return access === 'readWrite' ? { [DEPLOYMENT_PARAMETER_KEY_ENV]: kmsKey.keyArn } : {};
}

/**
 * `access` on the parameter `name` alone, with the deployment key through SSM for that name alone
 * ({@link deploymentParameterStatements}). A writer also gets the environment it encrypts with
 * ({@link DEPLOYMENT_PARAMETER_KEY_ENV}); the caller names the parameter's own variable. Returns the environment the
 * grant implies (the key, for a writer; nothing for a reader).
 */
export function grantDeploymentParameter(stack: cdk.Stack, role: iam.IRole, kmsKey: kms.IKey, name: string,
  access: DeploymentParameterAccess): Record<string, string> {
  for (const statement of deploymentParameterStatements(stack, kmsKey, name, access)) role.addToPrincipalPolicy(statement);
  return deploymentParameterEnvironment(kmsKey, access);
}

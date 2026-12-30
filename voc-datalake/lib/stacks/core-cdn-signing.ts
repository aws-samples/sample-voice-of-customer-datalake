/**
 * VocCoreStack's CloudFront URL-signing trust (issue #229) and the deployment's own SecureStrings (8.00.00, G151):
 * the `CdnSigningKeys` custom resource, its Lambda and provider, and the CloudFront PublicKey and KeyGroup it feeds.
 * Created on the stack itself (not a child construct), so the logical ids are those core-cdn.ts used before.
 *
 * The keypair is generated at DEPLOY time by the custom resource (lambda/custom_resources/cdn_signing_keys.js), which
 * writes it straight to the SSM SecureString `/[<prefix>-]voc/cdn/signing-key` (standard tier, no monthly fee, the
 * deployment's customer-managed key; lib/utils/deployment-parameters.ts) and returns only the public half. Generating
 * at SYNTH time would break the deterministic-synth guarantee core-stack.test.ts asserts, and a KMS asymmetric key
 * cannot stand in: kms:Sign has no SHA-1 option and CloudFront requires RSA-SHA1. CloudFormation still owns the
 * PublicKey and KeyGroup, so their create/update/delete ordering is not hand-rolled.
 *
 * The same resource is the upgrade step from the Secrets Manager secrets (about $0.40 a month each): on the update
 * that brings 8.00.00 it copies the old key pair secret (`voc-cdn-signing-key-<account>-<region>`) and the old
 * design-tool tokens secret (`voc/design-integrations-<account>-<region>`) into their parameters, once, when a
 * parameter does not exist yet. Its role reads those two secrets only (GetSecretValue, the key through Secrets Manager
 * for each alone).
 *
 * The two secrets are RETIRED, not removed, in 8.00.00 ({@link keepRetiredSecrets}): the deployed VocApiStack
 * imports their ARNs, and VocCoreStack deploys first, so CloudFormation would refuse to drop an export still in use
 * (the identity pool's 5.64.00 transition, core-stack.ts). They keep their names and values, no role reads them but
 * the copy, and their ARNs stay exported. The tokens' secret keeps the data's removal policy (`-c protectData`), as
 * before; the key pair's stays Delete, as it was (the PR #606 review): its value is in its SSM parameter by then, so
 * keeping it would only leave a private key behind. The release after 8.00.00 removes them from the stack: under
 * protectData the tokens' secret then stays in the account until an operator deletes it
 * (docs/deployment.md, "Upgrading to 8.00.00: secrets to SSM"). A deployment born on 8.00.00 does not get them (the
 * PR #606 review, tenet 7: lib/utils/retired-secrets.ts detects an existing deployment as bin/ does voc-projects' TTL),
 * nor does a Workshop Studio deployment, always fresh (lib/utils/fresh-workshop.ts leaves them and their copy out).
 *
 * Rotation stays a deliberate, coordinated operation (rotating invalidates every signed URL already delivered):
 * delete the parameter and redeploy, which makes the custom resource mint a fresh keypair and CloudFormation replace
 * the PublicKey. Exposure is bounded by the short signed-URL TTL (CDN_SIGNED_URL_TTL_SECONDS, 1 h by default).
 *
 * With `-c protectData=false` the custom resource's delete removes every parameter (a full cleanup); otherwise they
 * stay with the deployment's other data.
 *
 * (8.00.00, G79) The same resource mints the deployment's digest key once (`/[<prefix>-]voc/digest/key`, 32 random
 * bytes as hex: lambda/shared/deployment_digest.py), never replacing a value that is there.
 */
import * as cdk from 'aws-cdk-lib';
import * as cloudfront from 'aws-cdk-lib/aws-cloudfront';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import * as secretsmanager from 'aws-cdk-lib/aws-secretsmanager';
import * as cr from 'aws-cdk-lib/custom-resources';
import * as path from 'path';

import { deploymentParameterArn, grantDeploymentParameter } from '../utils/deployment-parameters';
import { isFreshWorkshop } from '../utils/fresh-workshop';
import { retiredSecretsKept } from '../utils/retired-secrets';
import { LOG_RETENTION } from '../utils/log-retention';
import { acknowledgeNag, acknowledgeNagOnResource } from '../utils/nag-ack';
import { cdkCustomResourceSuppressions, retiredSecretSuppressions } from '../utils/nag-suppressions';
import type { CoreBuildContext } from './core-cdn';

/** The old secrets' base names (before 8.00.00: core-cdn.ts `CdnSigningKeySecret`, `DesignIntegrationsSecret`). */
const LEGACY_CDN_SIGNING_SECRET_BASE_NAME = 'voc-cdn-signing-key';
const LEGACY_DESIGN_INTEGRATIONS_SECRET_BASE_NAME = 'voc/design-integrations';

/** The deployment's SecureStrings' names (`/voc/…`, or `/<prefix>-voc/…`). */
export interface DeploymentParameterNames {
  cdnSigningKey: string;
  designIntegrations: string;
  /** (8.00.00, G79) The digest key, minted once by the same custom resource. */
  digestKey: string;
}

export interface CdnSigning {
  /** The trusted key group of the private CDN paths. */
  keyGroup: cloudfront.KeyGroup;
  /** The CloudFront public key's id, the `Key-Pair-Id` of every signed URL. */
  keyPairId: string;
}

/** The two retired secrets' ARNs (the custom resource's copy sources). */
interface RetiredSecrets {
  cdnSigningKey: string;
  designIntegrations: string;
}

/**
 * The two secrets 8.00.00 retires, as they were (the same logical ids, names, descriptions, key and seeds, so neither
 * is replaced and neither value is rewritten), with the data's removal policy, and their ARNs exported under the names
 * the deployed VocApiStack imports. Removed from the stack by the release after 8.00.00.
 */
function keepRetiredSecrets(ctx: CoreBuildContext, kmsKey: kms.IKey): RetiredSecrets {
  const { stack } = ctx;
  const cdnSigningSecret = new secretsmanager.Secret(stack, 'CdnSigningKeySecret', {
    secretName: ctx.uniqueName(LEGACY_CDN_SIGNING_SECRET_BASE_NAME),
    description: 'RSA private key that signs CloudFront URLs for /avatars/* and /prototypes/*',
    encryptionKey: kmsKey,
    // Delete, as before 8.00.00: the key pair is in its SSM SecureString, so nothing here is worth keeping.
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  });
  const designIntegrationsSecret = new secretsmanager.Secret(stack, 'DesignIntegrationsSecret', {
    secretName: ctx.uniqueName(LEGACY_DESIGN_INTEGRATIONS_SECRET_BASE_NAME),
    description: 'Figma and GitHub tokens the design system reads designs and tokens with (write-only via the settings API)',
    encryptionKey: kmsKey,
    secretObjectValue: {},
    removalPolicy: ctx.dataProtection.removalPolicy,
  });
  for (const secret of [cdnSigningSecret, designIntegrationsSecret]) {
    acknowledgeNagOnResource(secret, retiredSecretSuppressions);
    // The deployed VocApiStack's imports (`ExportsOutputRef<logical id>…`, the names CDK derived while it read them).
    stack.exportValue(secret.secretArn);
  }
  return { cdnSigningKey: cdnSigningSecret.secretArn, designIntegrations: designIntegrationsSecret.secretArn };
}

/** The custom resource's grants, on the Lambda's own role: the two parameters created (never overwritten; a delete
 *  only when the stack's delete removes the data), the two old secrets read for the one-time copy, each key use
 *  through its own service and for those names alone. */
function grantSigningKeys(ctx: CoreBuildContext, role: iam.IRole, kmsKey: kms.IKey, names: DeploymentParameterNames,
  retired: RetiredSecrets | undefined): void {
  const { stack } = ctx;
  const parameters = [names.cdnSigningKey, names.designIntegrations, names.digestKey];
  for (const name of parameters) {
    grantDeploymentParameter(stack, role, kmsKey, name, 'readWrite');
  }
  if (ctx.dataProtection.removalPolicy === cdk.RemovalPolicy.DESTROY) {
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      actions: ['ssm:DeleteParameter'],
      resources: parameters.map((name) => deploymentParameterArn(stack, name)),
    }));
  }
  if (retired === undefined) return;
  const secretArns = [retired.cdnSigningKey, retired.designIntegrations];
  role.addToPrincipalPolicy(new iam.PolicyStatement({ actions: ['secretsmanager:GetSecretValue'], resources: secretArns }));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['kms:Decrypt'], resources: [kmsKey.keyArn],
    conditions: {
      StringEquals: {
        'kms:ViaService': `secretsmanager.${stack.region}.amazonaws.com`, 'kms:EncryptionContext:SecretARN': secretArns,
      },
    },
  }));
}

export function createCdnSigning(ctx: CoreBuildContext, kmsKey: kms.IKey, names: DeploymentParameterNames): CdnSigning {
  const { stack } = ctx;
  // A fresh Workshop Studio deployment has no old secret to copy (lib/utils/fresh-workshop.ts), and neither has any
  // deployment born on 8.00.00 (lib/utils/retired-secrets.ts: built only for an existing deployment's upgrade).
  const retired = isFreshWorkshop(stack) || !retiredSecretsKept(stack.node) ? undefined : keepRetiredSecrets(ctx, kmsKey);

  const cdnSigningKeysLambda = new lambda.Function(stack, 'CdnSigningKeysLambda', {
    functionName: ctx.uniqueName('voc-cdn-signing-keys'),
    runtime: lambda.Runtime.NODEJS_26_X,
    architecture: lambda.Architecture.ARM_64,
    handler: 'cdn_signing_keys.handler',
    // Node rather than Python: crypto.generateKeyPairSync is stdlib, so this
    // needs no layer. Python would need `cryptography`, i.e. Docker bundling
    // in CoreStack. Real, unit-tested file (lib/stacks/cdn-signing-keys.test.ts). The SSM and Secrets Manager
    // clients are the runtime's own AWS SDK.
    //
    // fromAsset, NOT fromInline: an asset removes the question of the inline `Code.ZipFile` size ceiling, and the
    // trap where adding a comment to the handler breaks a deploy.
    code: lambda.Code.fromAsset(path.join(__dirname, '../../lambda/custom_resources'), {
      // Ship only the Node handler. The directory also holds the Python custom resources and their pytest suite.
      // These patterns match AT ANY DEPTH (IgnoreMode.GLOB has .gitignore semantics).
      exclude: ['*.py', '*.d.ts', 'test', '__pycache__'],
    }),
    timeout: cdk.Duration.minutes(1),
    // 256, not the 128 default: production measured 78.9% of 128 MB and a 4.4 s
    // run of pure CPU (generateKeyPairSync), over the 70% memory/CPU rule.
    memorySize: 256,
    description: 'Generates the CloudFront URL-signing keypair once (SSM), then reuses it; copies the old secrets once',
    logGroup: new logs.LogGroup(stack, 'CdnSigningKeysLambdaLogs', {
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });

  // The function's own role (CDK's, the logical id unchanged), granted exactly what the handler calls.
  const role = cdnSigningKeysLambda.role;
  if (role === undefined) throw new Error('the CDN signing keys function has a role of its own');
  grantSigningKeys(ctx, role, kmsKey, names, retired);

  const cdnSigningKeysProvider = new cr.Provider(stack, 'CdnSigningKeysProvider', {
    onEventHandler: cdnSigningKeysLambda,
    // Same reasoning as AdminBootstrapProvider: at INFO the provider
    // framework logs the whole custom-resource response to CloudWatch. The
    // response carries only the PUBLIC key, but keeping this at FATAL means a
    // future field added to Data cannot leak by default.
    frameworkLambdaLoggingLevel: lambda.ApplicationLogLevel.FATAL,
    logGroup: new logs.LogGroup(stack, 'CdnSigningKeysProviderLogs', {
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });
  acknowledgeNag(cdnSigningKeysProvider.node.findChild('framework-onEvent'), cdkCustomResourceSuppressions);

  const cdnSigningKeys = new cdk.CustomResource(stack, 'CdnSigningKeys', {
    serviceToken: cdnSigningKeysProvider.serviceToken,
    resourceType: 'Custom::CdnSigningKeys',
    properties: {
      ParameterName: names.cdnSigningKey,
      KeyId: kmsKey.keyArn,
      ...(retired ? { LegacySecretName: retired.cdnSigningKey } : {}),
      DesignParameterName: names.designIntegrations,
      ...(retired ? { LegacyDesignSecretName: retired.designIntegrations } : {}),
      DigestParameterName: names.digestKey,
      RemoveOnDelete: ctx.dataProtection.removalPolicy === cdk.RemovalPolicy.DESTROY ? 'true' : 'false',
    },
  });

  // The L2 PublicKey validates the PEM prefix only for resolved strings, so
  // an unresolved custom-resource attribute is accepted here by design.
  const cdnSigningPublicKey = new cloudfront.PublicKey(stack, 'CdnSigningPublicKey', {
    encodedKey: cdnSigningKeys.getAttString('PublicKeyPem'),
    comment: 'Signs /avatars/* and /prototypes/* URLs',
  });
  const keyGroup = new cloudfront.KeyGroup(stack, 'CdnSigningKeyGroup', {
    items: [cdnSigningPublicKey],
    comment: 'Viewers must present a signature for the private CDN paths',
  });
  return { keyGroup, keyPairId: cdnSigningPublicKey.publicKeyId };
}

/**
 * The app user pool's custom-message trigger (lambda/auth/user_messages.py): the invitation names the brand, the
 * inviter and, on a workshop deployment, the AWS workshop, and shows the company's accent colour and logo; it also
 * writes the password-reset and resent-code emails. Built by core-auth.ts on VocCoreStack itself (the logical ids
 * `CustomMessageLambda`, `UserMessagesSigningDepsLayer` are main's 7.03.00 ones).
 *
 * Inside a workspace (8.00.00, TENETS.md D8) the members route passes the workspace in `ClientMetadata`, and the
 * trigger reads that workspace's own brand and design-system rows and signs only its own logo: the grant below admits
 * the deployment's two rows and a workspace's two, by one workspace id per pattern, each for the attributes the
 * trigger projects.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type * as logs from 'aws-cdk-lib/aws-logs';
import { SIGNING_LAYER_DIR, dependencyLayer } from '../utils/dependency-layers';
import { deploymentParameterStatements } from '../utils/deployment-parameters';
import { isFreshWorkshop } from '../utils/fresh-workshop';
import { selfContainedTriggerCode } from '../utils/self-contained-trigger';
import { projectedGetItem } from '../utils/table-write-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/**
 * The files the app pool's message trigger ships, relative to `lambda/` (stdlib + boto3, plus `cryptography`
 * from its signing-deps layer for the logo link):
 * lambda/auth/test/test_user_messages_bundle.py imports it with only these on sys.path.
 */
export const USER_MESSAGES_FILES = ['auth/user_messages.py', 'auth/logo_signing.py'] as const;

/**
 * The message trigger's memory (lib/sizing/policy.ts): at 128 MB a cold start took 2.5 s, too close to Cognito's
 * 5 s budget. Measured before the signing-deps layer; the layer's cryptography is imported only when a logo is signed.
 */
const USER_MESSAGES_MEMORY_MB = 256;

/** How long an invitation's temporary password works; the pool's policy and the email both state it. */
export const TEMPORARY_PASSWORD_DAYS = 7;

/** The brand row's partition key in the aggregates table (api/settings_handler.py SETTINGS_PK). */
export const BRAND_SETTINGS_PK = 'SETTINGS#brand';

/** The design system's partition key (shared/company_context.py DESIGN_SYSTEM_PK): the invitation's accent colour. */
export const DESIGN_SYSTEM_SETTINGS_PK = 'SETTINGS#design_system';

/**
 * Every row the invitation trigger may read: the deployment's two and (8.00.00) a workspace's own two, one workspace
 * id per pattern (never `*`, which crosses `#`).
 */
export const INVITATION_SETTINGS_KEYS = [
  BRAND_SETTINGS_PK, DESIGN_SYSTEM_SETTINGS_PK,
  `WS#${WORKSPACE_ID_PATTERN}#${BRAND_SETTINGS_PK}`, `WS#${WORKSPACE_ID_PATTERN}#${DESIGN_SYSTEM_SETTINGS_PK}`,
] as const;

/** The attributes the trigger may read of those rows: the keys and user_messages.py BRAND_ATTRIBUTES and
 *  DESIGN_SYSTEM_ATTRIBUTES (pinned by lambda/auth/test/test_user_messages.py). */
export const INVITATION_READ_ATTRIBUTES = ['brand_name', 'logo_s3_key', 'pk', 'sk', 'tokens'] as const;

/** The CDN signing key pair the invitation's logo link is signed with (core-cdn-signing.ts, shared with avatars). */
export interface InvitationSigning {
  kmsKey: kms.IKey;
  /** The key pair's SSM SecureString (`/[<prefix>-]voc/cdn/signing-key`). */
  parameterName: string;
  keyPairId: string;
}

/** What the trigger is built from (core-auth.ts): the settings table, the site, the signing key, its log group. */
export interface UserMessagesInputs {
  aggregatesTable: dynamodb.ITable;
  signInUrl: string;
  signing: InvitationSigning;
  logGroup: logs.ILogGroup;
}

/** The trigger, with its reads: the settings rows above (and the table's key through DynamoDB), the signing key. */
export function createUserMessagesTrigger(stack: cdk.Stack, inputs: UserMessagesInputs): lambda.Function {
  const { aggregatesTable, signInUrl, signing } = inputs;
  const trigger = new lambda.Function(stack, 'CustomMessageLambda', {
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'auth/user_messages.handler',
    code: selfContainedTriggerCode(USER_MESSAGES_FILES),
    memorySize: USER_MESSAGES_MEMORY_MB,
    timeout: cdk.Duration.seconds(10),
    description: 'App sign-in emails: the invitation (brand, inviter, workspace, workshop), password reset, resent code',
    environment: {
      AGGREGATES_TABLE: aggregatesTable.tableName,
      SIGN_IN_URL: signInUrl,
      WORKSHOP: String(isFreshWorkshop(stack)),
      TEMP_PASSWORD_DAYS: String(TEMPORARY_PASSWORD_DAYS),
      // The logo link (auth/logo_signing.py): signed with the CDN key pair, for the logo paths of core-cdn.ts.
      CDN_SIGNING_PARAMETER: signing.parameterName,
      CDN_SIGNING_KEY_PAIR_ID: signing.keyPairId,
    },
    // cryptography, for the RSA-SHA1 signature CloudFront requires (lambda/layers/signing-deps).
    layers: [dependencyLayer(stack, 'UserMessagesSigningDepsLayer', SIGNING_LAYER_DIR,
      'CloudFront URL-signing crypto for the invitation email logo link (ARM64/Graviton)')],
    logGroup: inputs.logGroup,
  });
  // The settings rows above, read only, for the projected attributes alone: a read naming no attribute is refused.
  trigger.addToRolePolicy(projectedGetItem('InvitationSettingsRead', aggregatesTable.tableArn,
    INVITATION_SETTINGS_KEYS, INVITATION_READ_ATTRIBUTES, ['dynamodb:LeadingKeys', 'dynamodb:Attributes']));
  // The table's key, only as DynamoDB uses it on this function's behalf (not a key-wide decrypt).
  trigger.addToRolePolicy(new iam.PolicyStatement({
    actions: ['kms:Decrypt'],
    resources: [signing.kmsKey.keyArn],
    conditions: { StringEquals: {
      'kms:ViaService': `dynamodb.${stack.region}.${stack.urlSuffix}`, 'kms:CallerAccount': stack.account,
    } },
  }));
  // The CDN signing key pair, read decrypted to sign the logo link (the key through SSM for that name alone).
  for (const statement of deploymentParameterStatements(stack, signing.kmsKey, signing.parameterName, 'read')) {
    trigger.addToRolePolicy(statement);
  }
  return trigger;
}

/**
 * The feature-request board's OWN Cognito user pool (docs/deployment.md, "Participant email and
 * the feature-request board"). Created on EVERY deployment (5.45.00; before, only with
 * `-c emailFrom`): boards and document review links (docs/document-review.md) sign people in
 * with an emailed code.
 *
 * Two sign-in modes, chosen by the deploy's email sender (runtime config `board.signIn`):
 * - `-c emailFrom` set: Cognito sends through SES, and the sign-in is the EMAIL_OTP first factor
 *   (a code plus a link). The pool, client and their logical ids are exactly as before, so an
 *   existing deployment's pool is updated in place, never replaced.
 * - no `-c emailFrom`: Cognito's own email (`no-reply@verificationemail.com`, limited to 50
 *   messages a day per account; EMAIL_OTP needs SES). A new person confirms their sign-up with
 *   the emailed code; a returning one gets a password-reset code and the SPA sets a fresh random
 *   password it never keeps (account recovery by email is on for exactly this). Setting
 *   `-c emailFrom` later switches the pool to SES and EMAIL_OTP.
 *
 * A separate identity from the app's pool, on purpose: the main API authorizer knows only the app
 * pool, so a board token can reach nothing but the routes whose authorizer lists this pool
 * (/feature-requests, /review, api-gateway.ts) — the fail-closed boundary. The app pool is untouched.
 *
 * Self sign-up is OFF unless `-c boardSelfSignUp=true` (7.09.00, lib/utils/board-self-sign-up.ts): then it is
 * gated by the PreSignUp trigger (lambda/auth/board_triggers.py), which refuses
 * an email no board and no active review link admits. It never auto-confirms: the emailed
 * confirmation code proves the inbox. The CustomMessage trigger renders every emailed code with a
 * `/board/login` link.
 *
 * Resources are created on the stack itself (not a child construct), like core-auth.ts.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as cognito from 'aws-cdk-lib/aws-cognito';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { boardSelfSignUpEnabled } from '../utils/board-self-sign-up';
import { acknowledgeNagOnResource } from '../utils/nag-ack';
import { boardPoolMfaSuppressions, cognitoPlusOffSuppressions } from '../utils/nag-suppressions';
import { cognitoPlusEnabled, userPoolFeaturePlan } from '../utils/cognito-plus';
import { retainOnReplace } from '../utils/retain-on-replace';
import { PY_LAMBDA_ASSET_EXCLUDES, WORKER_TREE_ASSET_EXCLUDES } from '../utils/lambda-asset-excludes';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import { grantWorkspaceSlugGuardRead, grantWorkspaceStatusRead } from '../utils/workspace-resolution-grants';
import type { EmailSender } from '../utils/email-sender';
import type { CoreBuildContext } from './core-cdn';
import { WORKSPACE_ID_PATTERN } from './core-buckets';
import { KEEP_ORIGINAL_EMAIL, USER_POOL_STANDARD_ATTRIBUTES, lambdaLogGroup, selfWritableAttributes } from './core-auth';

/** Base physical names of the two trigger functions (lib/sizing/policy.ts sizes them). */
const BOARD_PRE_SIGN_UP_FUNCTION_BASE_NAME = 'voc-board-pre-sign-up';
const BOARD_CUSTOM_MESSAGE_FUNCTION_BASE_NAME = 'voc-board-custom-message';

/** Trigger memory: one GetItem or a string render; well inside Cognito's 5 s trigger budget. */
// 128 MB peaked at 74.2 % on the PreSignUp trigger (2026-11-09 capacity check): one step up (lib/sizing/policy.ts).
const BOARD_TRIGGER_MEMORY_MB = 256;
const BOARD_TRIGGER_TIMEOUT = cdk.Duration.seconds(5);

/**
 * The SPA signs up with a random password it never keeps (sign-in is the emailed code). It is 32
 * characters with at least one upper-case letter, lower-case letter, digit and Cognito-allowed symbol
 * (frontend services/boardCognito.ts `randomBoardPassword`, pinned by its test), so the pool holds it to
 * the app pool's character classes too (cdk-nag COG1) and 16 characters, twice the app pool's 8.
 * The policy is checked only when a password is SET (sign-up, ConfirmForgotPassword), never at an
 * EMAIL_OTP sign-in, so it cannot lock out an existing board user.
 */
const BOARD_PASSWORD_MIN_LENGTH = 16;

export interface BoardAuthInputs {
  participantsTable: dynamodb.Table;
  /** Review links (`DOCSHARE#{id}`, a workspace's `WS#{ws}#DOCSHARE#{id}`) the PreSignUp trigger reads, one or two
   *  items per sign-up. */
  projectsTable: dynamodb.Table;
  /** A workspace's status (`WS#{ws}` / `META`, its keys and `status` only), read before its link or its settings,
   *  and a slug's guard (`SLUG#{slug}` / `META`, its keys, `workspace_id` and `deleted_at`), the workspace a board
   *  sign-up names (7.513.00). */
  workspacesTable: dynamodb.ITable;
  kmsKey: kms.Key;
  frontendDomainName: string;
  /** `-c emailFrom`: SES + EMAIL_OTP; undefined: Cognito's default email + the code sign-in. */
  sender?: EmailSender;
}

/** How the board pool signs people in (runtime config `board.signIn`, frontend services/boardAuth.ts). */
type BoardSignInMode = 'email_otp' | 'code';

export interface BoardAuth {
  userPool: cognito.UserPool;
  userPoolClient: cognito.UserPoolClient;
  signIn: BoardSignInMode;
  /** Whether a new person may create their own account (`-c boardSelfSignUp`; false: admin-create only). */
  selfSignUp: boolean;
}

/**
 * The files the trigger bundle ships, relative to `lambda/` — and nothing else.
 * `auth/board_triggers.py` imports `shared.participants_settings` and `shared.review_share_audience`;
 * all are stdlib (+ the runtime's boto3) only, and lambda/auth/test/test_board_triggers_bundle.py
 * imports the trigger with ONLY these files on sys.path to keep it that way.
 */
export const BOARD_TRIGGER_FILES = [
  'auth/board_triggers.py',
  'shared/__init__.py',
  'shared/participants_settings.py',
  'shared/review_share_audience.py',
] as const;

/**
 * The voc-projects partitions the PreSignUp trigger may read: a review link's `DOCSHARE#{id}` row (a deployment's
 * link, or a workspace link's routing row, lambda/shared/review_share_audience.py) and, since 3h-S5, a workspace's
 * link row `WS#{ws}#DOCSHARE#{id}`, read only once that workspace's status says active; nothing else. Each pattern
 * names the id prefixes (`shk_` or `shr_`) and a workspace's id exactly (`WORKSPACE_ID_PATTERN`, its 26 characters as
 * `?`: `*` would cross `#`, the PR #606 review), so no other key family that might hold `#DOCSHARE#` falls inside it.
 * Since 8.00.00 (G78) a link is keyed by its id's hash, `shk_…` (lambda/shared/review_share_audience.py
 * `share_key_id`), which the trigger reads first; `shr_…` is a link made before, keyed by its id until it expires.
 */
const BOARD_TRIGGER_PROJECT_KEYS = [
  'DOCSHARE#shk_*', 'DOCSHARE#shr_*',
  `WS#${WORKSPACE_ID_PATTERN}#DOCSHARE#shk_*`, `WS#${WORKSPACE_ID_PATTERN}#DOCSHARE#shr_*`,
] as const;

/** The partitions of voc-participants the PreSignUp trigger reads: the deployment's `SETTINGS` (its engagement settings
 *  and its boards' audience row) and, for a sign-up that names a workspace (7.513.00), that workspace's own
 *  `WS#{ws}#SETTINGS` (lambda/shared/participants_settings.py `settings_partition`; the id's 26 characters as `?`,
 *  so no other key shape matches); never a person's row. */
const BOARD_TRIGGER_SETTINGS_KEYS = ['SETTINGS', `WS#ws_${'?'.repeat(26)}#SETTINGS`] as const;

/** The top-level directories of {@link BOARD_TRIGGER_FILES} (`auth`, `shared`). */
function boardTriggerDirs(): string[] {
  return [...new Set(BOARD_TRIGGER_FILES.map((file) => file.split('/')[0] ?? ''))];
}

/**
 * Staging rules past the shared lists (they shape the asset hash): everything under `lambda/` is
 * excluded except {@link BOARD_TRIGGER_FILES} — exclude all, re-include each file's directory,
 * exclude its other entries, re-include the file — so an edit elsewhere never redeploys the triggers.
 */
export function onlyTheTriggerFiles(): string[] {
  return [
    '*',
    ...boardTriggerDirs().flatMap((dir) => [`!/${dir}/`, `/${dir}/*`]),
    ...BOARD_TRIGGER_FILES.map((file) => `!/${file}`),
  ];
}

/**
 * The bundling copy steps (what ships): one `mkdir` per directory, one `cp` per file, so the
 * zip holds exactly {@link BOARD_TRIGGER_FILES} beside each other as the path-style handler expects.
 */
export function boardTriggerCopySteps(): string[] {
  return [
    ...boardTriggerDirs().map((dir) => `mkdir -p /asset-output/${dir}`),
    ...BOARD_TRIGGER_FILES.map((file) => `cp /asset-input/${file} /asset-output/${file}`),
  ];
}

/** The trigger asset: `lambda/` staged and bundled down to {@link BOARD_TRIGGER_FILES}. */
function boardTriggerCode(): lambda.Code {
  return pythonLambdaAsset('lambda', {
    exclude: [...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES, ...onlyTheTriggerFiles()],
    copy: boardTriggerCopySteps(),
  });
}

/** One board trigger (stdlib + boto3, no layer), Python 3.15 ARM64, 30-day logs. */
function boardTrigger(
  ctx: CoreBuildContext,
  id: string,
  spec: { baseName: string; description: string; environment: Record<string, string> },
): lambda.Function {
  return new lambda.Function(ctx.stack, id, {
    functionName: ctx.uniqueName(spec.baseName),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    // Path-style (the runtime turns `/` into `.`): `auth.board_triggers` beside `shared/`. One entry
    // point for both triggers (it dispatches on the trigger source); each function keeps its own role.
    handler: 'auth/board_triggers.handler',
    code: boardTriggerCode(),
    memorySize: BOARD_TRIGGER_MEMORY_MB,
    timeout: BOARD_TRIGGER_TIMEOUT,
    description: spec.description,
    environment: { ...spec.environment, LOG_LEVEL: 'INFO' },
    logGroup: lambdaLogGroup(ctx.stack, `${id}Logs`),
  });
}

/** The pool's email and first factors: SES + EMAIL_OTP with a sender, Cognito's own email without. */
function signInSettings(sender: EmailSender | undefined): Pick<cognito.UserPoolProps, 'email' | 'signInPolicy' | 'accountRecovery'> {
  if (sender !== undefined) {
    return {
      email: cognito.UserPoolEmail.withSES({ fromEmail: sender.address, sesVerifiedDomain: sender.domain }),
      signInPolicy: { allowedFirstAuthFactors: { password: true, emailOtp: true } },
      // No recovery: there is no password to recover — a new code is the recovery.
      accountRecovery: cognito.AccountRecovery.NONE,
    };
  }
  return {
    // Cognito's default sender (no-reply@verificationemail.com): 50 emails a day per account.
    email: cognito.UserPoolEmail.withCognito(),
    // EMAIL_OTP needs SES, so PASSWORD is the only first factor here — a password the SPA sets from
    // an emailed reset code and never keeps (frontend services/boardAuth.ts).
    signInPolicy: { allowedFirstAuthFactors: { password: true } },
    // The returning person's emailed code IS the password-reset code.
    accountRecovery: cognito.AccountRecovery.EMAIL_ONLY,
  };
}

export function createBoardAuth(ctx: CoreBuildContext, inputs: BoardAuthInputs): BoardAuth {
  const { stack } = ctx;
  const { participantsTable, projectsTable, workspacesTable, kmsKey, frontendDomainName, sender } = inputs;
  // Both functions run the same dispatching entry point, so both carry what it reads; only the
  // pre-sign-up role may use the tables (the custom-message one has no table or key grant at all).
  const environment = {
    PARTICIPANTS_TABLE: participantsTable.tableName,
    PROJECTS_TABLE: projectsTable.tableName,
    WORKSPACES_TABLE: workspacesTable.tableName,
    FRONTEND_URL: `https://${frontendDomainName}`,
  };

  const preSignUp = boardTrigger(ctx, 'BoardPreSignUpLambda', {
    baseName: BOARD_PRE_SIGN_UP_FUNCTION_BASE_NAME,
    description: 'Board sign-up: an address some board or an active review link admits',
    environment,
  });
  // Exactly the item reads it needs and the key — no index, no write: the settings rows of voc-participants, the
  // deployment's and a workspace's (BOARD_TRIGGER_SETTINGS_KEYS), in voc-projects a review link's rows only
  // (BOARD_TRIGGER_PROJECT_KEYS), and in voc-workspaces a slug's guard (the workspace a board sign-up names, 7.513.00)
  // and a workspace's status (its keys and `status`, a writer's status read) before anything of a workspace is read.
  preSignUp.addToRolePolicy(new iam.PolicyStatement({
    actions: ['dynamodb:GetItem'],
    resources: [participantsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...BOARD_TRIGGER_SETTINGS_KEYS] } },
  }));
  preSignUp.addToRolePolicy(new iam.PolicyStatement({
    actions: ['dynamodb:GetItem'],
    resources: [projectsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...BOARD_TRIGGER_PROJECT_KEYS] } },
  }));
  const preSignUpRole = preSignUp.role;
  if (preSignUpRole === undefined) throw new Error('The board pre-sign-up trigger has no role of its own');
  grantWorkspaceStatusRead(preSignUpRole, workspacesTable);
  grantWorkspaceSlugGuardRead(preSignUpRole, workspacesTable);
  kmsKey.grantDecrypt(preSignUp);

  const customMessage = boardTrigger(ctx, 'BoardCustomMessageLambda', {
    baseName: BOARD_CUSTOM_MESSAGE_FUNCTION_BASE_NAME,
    description: 'Board sign-in email: the emailed code and a sign-in link',
    environment,
  });

  const selfSignUp = boardSelfSignUpEnabled(stack);
  const userPool = new cognito.UserPool(stack, 'VocBoardUserPool', {
    userPoolName: ctx.uniqueName('voc-board-user-pool'),
    // Admin-create only unless the deploy opts in (an invited outside audience); the PreSignUp gate stays either way.
    selfSignUpEnabled: selfSignUp,
    signInAliases: { email: true },
    signInCaseSensitive: false,
    autoVerify: { email: true },
    keepOriginal: KEEP_ORIGINAL_EMAIL,
    standardAttributes: USER_POOL_STANDARD_ATTRIBUTES,
    passwordPolicy: {
      minLength: BOARD_PASSWORD_MIN_LENGTH,
      requireLowercase: true,
      requireUppercase: true,
      requireDigits: true,
      requireSymbols: true,
    },
    // Choice-based (USER_AUTH) sign-in, and Email OTP with a sender; both need the Essentials plan
    // (or Plus with `-c cognitoPlus=true` / performanceTier, lib/utils/cognito-plus.ts).
    ...userPoolFeaturePlan(stack),
    mfa: cognito.Mfa.OFF,
    ...signInSettings(sender),
    removalPolicy: ctx.dataProtection.removalPolicy,
    deletionProtection: ctx.dataProtection.deletionProtection,
    lambdaTriggers: { preSignUp, customMessage },
  });
  // Kept if a change ever forces a replacement: a board user's email keys their supports.
  retainOnReplace(userPool);
  acknowledgeNagOnResource(userPool, [
    ...boardPoolMfaSuppressions, ...(cognitoPlusEnabled(stack) ? [] : cognitoPlusOffSuppressions),
  ]);

  const userPoolClient = userPool.addClient('VocBoardWebClient', {
    userPoolClientName: ctx.uniqueName('voc-board-web-client'),
    // ALLOW_USER_AUTH (+ ALLOW_REFRESH_TOKEN_AUTH, which CDK adds with any flow): EMAIL_OTP only.
    authFlows: { user: true },
    // The SPA calls InitiateAuth / RespondToAuthChallenge directly; no hosted UI, no OAuth.
    disableOAuth: true,
    preventUserExistenceErrors: true,
    generateSecret: false,
    // (8.00.00, G64) a board user writes their name and address, the address only once verified (core-auth.ts `selfWritableAttributes`)
    writeAttributes: selfWritableAttributes(),
    authSessionValidity: cdk.Duration.minutes(10),
    accessTokenValidity: cdk.Duration.hours(1),
    idTokenValidity: cdk.Duration.hours(1),
    refreshTokenValidity: cdk.Duration.days(30),
  });

  return {
    userPool, userPoolClient, signIn: sender === undefined ? 'code' : 'email_otp', selfSignUp,
  };
}

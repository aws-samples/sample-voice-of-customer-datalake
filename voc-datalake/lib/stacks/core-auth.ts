/**
 * VocCoreStack's identity layer: the Cognito user pool (custom-message trigger,
 * web client, hosted-UI domain, groups), the greenfield admin bootstrap, the
 * opt-in global model pin, and (transitional, 8.00.00) the identity pool, with no role and unused since 5.64.00,
 * kept one more release only for the export the deployed 7.x VocApiStack imports.
 * Created on the stack itself (not a child construct), so logical ids are unchanged.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as cognito from 'aws-cdk-lib/aws-cognito';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import { LOG_RETENTION } from '../utils/log-retention';
import * as cr from 'aws-cdk-lib/custom-resources';
import * as fs from 'fs';
import * as path from 'path';
import { ALLOWED_MODEL_IDS, MODEL_DEFAULT_PARTITION } from '../utils/model-allowlist';
import { acknowledgeNag, acknowledgeNagOnResource } from '../utils/nag-ack';
import {
  cdkCustomResourceSuppressions,
  cognitoPlusOffSuppressions,
  cognitoSecuritySuppressions,
} from '../utils/nag-suppressions';
import type { CoreBuildContext } from './core-cdn';
import { retainOnReplace } from '../utils/retain-on-replace';
import { isDevDeployment } from '../utils/context';
import { cognitoPlusEnabled, userPoolFeaturePlan } from '../utils/cognito-plus';
import { isFreshWorkshop } from '../utils/fresh-workshop';
import { APP_PASSWORD_POLICY } from '../utils/app-password-policy';
import { appPoolSignIn, requireMfaEnabled } from '../utils/require-mfa';
import { grantKeyScopedWrites } from '../utils/table-write-grants';

/** The Cognito group of platform admins (docs/multi-workspace.md). */
const PLATFORM_ADMIN_GROUP = 'platform-admins';

export interface CoreAuth {
  userPool: cognito.UserPool;
  userPoolClient: cognito.UserPoolClient;
  /** Absent in a fresh Workshop Studio deployment, which no 7.x VocApiStack imports from (fresh-workshop.ts). */
  identityPool?: cognito.CfnIdentityPool;
  /** The hosted-UI domain prefix (a DNS label). */
  domainPrefix: string;
  /** The bootstrap custom resource's generated initial admin password attribute. */
  initialAdminPassword: string;
}

/** Email (required) and name: the attributes both user pools (app, board) carry. */
export const USER_POOL_STANDARD_ATTRIBUTES: cognito.StandardAttributes = {
  email: { required: true, mutable: true },
  fullname: { required: false, mutable: true },
};

/**
 * (8.00.00, G64; TENETS.md D5) What a signed-in person may write of their own account through a client (Cognito's
 * UpdateUserAttributes with their access token): their name and their email. Cognito refuses a client whose write
 * attributes leave out a required attribute ("Invalid write attributes specified while updating a client": `email` is
 * required in both pools), so the address cannot be made read-only here. Both pools keep the ORIGINAL address active
 * until a new one is verified (`keepOriginal`), no screen writes an attribute (the users API sets them as an admin),
 * and an erasure by email finds the rows keyed by a person's `sub` through their address
 * (lambda/jobs/retention/directory.py) or a remembered identity: an address its owner changed through Cognito's own API
 * is the named residual (docs/source-policies.md).
 */
export function selfWritableAttributes(): cognito.ClientAttributes {
  return new cognito.ClientAttributes().withStandardAttributes({ fullname: true, email: true });
}

/** An address change takes effect only once the new address is verified (both pools). */
export const KEEP_ORIGINAL_EMAIL: cognito.KeepOriginalAttrs = { email: true };

/** A trigger's or handler's own log group: `LOG_RETENTION` (30 days), deleted with the stack. */
export function lambdaLogGroup(stack: cdk.Stack, id: string): logs.LogGroup {
  return new logs.LogGroup(stack, id, {
    retention: LOG_RETENTION,
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  });
}

export function createCoreAuth(ctx: CoreBuildContext, aggregatesTable: dynamodb.Table, frontendDomainName: string): CoreAuth {
  const { stack } = ctx;

  // ============================================
  // COGNITO AUTH
  // ============================================

  // OAuth URLs: the deployed site, plus the Vite dev server only for a dev deployment
  // (IAM-8: a production client accepts no redirect to the operator's machine).
  const signInUrl = `https://${frontendDomainName}`;
  const origins = [...(isDevDeployment(stack.node) ? ['http://localhost:5173'] : []), signInUrl];
  const callbackUrls = origins.flatMap((origin) => [origin, `${origin}/callback`]);
  const logoutUrls = origins;

  // Custom Message Lambda Trigger
  const customMessageLambda = new lambda.Function(stack, 'CustomMessageLambda', {
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'index.handler',
    code: lambda.Code.fromInline(customMessageLambdaCode(signInUrl)),
    timeout: cdk.Duration.seconds(10),
    description: 'Customizes Cognito email messages for different scenarios',
    logGroup: lambdaLogGroup(stack, 'CustomMessageLambdaLogs'),
  });

  // Cognito User Pool
  //
  // signInCaseSensitive (#105) maps to UsernameConfiguration, which Cognito
  // treats as CREATE-ONLY: introducing it on a pool deployed before #105
  // fails the whole stack update with "Updates are not allowed for property
  // - UsernameConfiguration" (issue #184). Pre-#105 stacks set the context
  // flag below to keep their pool untouched; greenfield deployments keep
  // case-insensitive sign-in.
  const omitUsernameConfigRaw = stack.node.tryGetContext('omitUserPoolUsernameConfiguration');
  const omitUsernameConfig = omitUsernameConfigRaw === true || omitUsernameConfigRaw === 'true';
  const userPool = new cognito.UserPool(stack, 'VocUserPool', {
    userPoolName: ctx.uniqueName('voc-user-pool'),
    selfSignUpEnabled: false,
    signInAliases: { email: true, username: true },
    ...(omitUsernameConfig ? {} : { signInCaseSensitive: false }),
    autoVerify: { email: true },
    keepOriginal: KEEP_ORIGINAL_EMAIL,
    standardAttributes: USER_POOL_STANDARD_ATTRIBUTES,
    // At least 15 characters, MFA or not (NIST SP 800-63B-4 for a single-factor password; lib/utils/app-password-policy.ts).
    passwordPolicy: APP_PASSWORD_POLICY,
    accountRecovery: cognito.AccountRecovery.EMAIL_ONLY,
    // Opt-in passkeys (docs/deployment.md -> Passkeys): after sign-in the SPA offers to register one
    // (Amplify associateWebAuthnCredential), and Login can then sign in with it (USER_AUTH, WEB_AUTHN). A password
    // stays the other first factor. Passkeys need the Essentials plan (the default for new pools; set here
    // so an older Lite pool moves too), or Plus with `-c cognitoPlus=true` / performanceTier (lib/utils/cognito-plus.ts).
    // The relying party is the site the SPA is served from.
    // With `-c requireMfa=true` (lib/utils/require-mfa.ts) the password alone, then an authenticator-app code.
    ...userPoolFeaturePlan(stack),
    ...appPoolSignIn(stack),
    passkeyRelyingPartyId: frontendDomainName,
    passkeyUserVerification: cognito.PasskeyUserVerification.REQUIRED,
    removalPolicy: ctx.dataProtection.removalPolicy,
    deletionProtection: ctx.dataProtection.deletionProtection,
    userVerification: {
      emailSubject: 'VoC Analytics - Verify your email',
      emailBody: 'Welcome to VoC Analytics!\n\nYour verification code is: {####}\n\nThis code expires in 24 hours.\n\nIf you did not request this, please ignore this email.',
      emailStyle: cognito.VerificationEmailStyle.CODE,
    },
    userInvitation: {
      emailSubject: 'VoC Analytics - Welcome! Set up your account',
      emailBody: `<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto;">
  <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center;">
    <h1 style="margin: 0;">Welcome to VoC Analytics</h1>
  </div>
  <div style="padding: 30px; background: #f9f9f9;">
    <p>You have been invited to join the platform.</p>
    <p><strong>To get started:</strong></p>
    <ol>
      <li>Go to <a href="${signInUrl}" style="color: #667eea;">${signInUrl}</a></li>
      <li>Enter your email address</li>
      <li>Use this temporary password:
        <div style="font-family: monospace; font-size: 18px; font-weight: bold; color: #667eea; margin: 8px 0;">{####}</div>
      </li>
      <li>Set your new password when prompted</li>
    </ol>
    <p style="color: #666; font-size: 13px;">(Your account ID for reference: {username})</p>
    <p style="margin-top: 24px;">Best regards,<br>The VoC Analytics Team</p>
  </div>
</body>
</html>`,
    },
    lambdaTriggers: { customMessage: customMessageLambda },
  });
  // Deleted with the stack (teardown), but KEPT if a change ever forces a replacement:
  // every user's `sub` keys project ownership, conversations, memory and plan approvals.
  retainOnReplace(userPool);
  // COG2 (MFA required) passes with -c requireMfa=true, so its acknowledgement applies only while MFA is off.
  acknowledgeNagOnResource(userPool, [
    ...(requireMfaEnabled(stack) ? [] : cognitoSecuritySuppressions),
    ...(cognitoPlusEnabled(stack) ? [] : cognitoPlusOffSuppressions),
  ]);

  // User Pool Client
  const userPoolClient = userPool.addClient('VocWebClient', {
    userPoolClientName: ctx.uniqueName('voc-web-client'),
    // `userSrp` = the SPA's password sign-in (Amplify's default USER_SRP_AUTH, and the scripts' SRP helper
    // frontend/scripts/cognito-id-token.mjs); `user` = the choice-based USER_AUTH flow, which passkey sign-in uses.
    // No USER_PASSWORD_AUTH (8.00.00): nothing signs in with it, and AWS recommends SRP, which "doesn't send any
    // passwords over the network" (docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-authentication-flow-methods.html).
    // The pool's PASSWORD first factor still admits USER_AUTH's plain PASSWORD challenge: Cognito does not split it.
    authFlows: { userSrp: true, user: true },
    oAuth: {
      flows: {
        authorizationCodeGrant: true,
        // implicitCodeGrant is disabled: it is deprecated in OAuth 2.1, returns
        // tokens in the URL fragment (browser history / Referer leakage), and
        // cannot be protected by PKCE. The app signs in via SRP
        // (Amplify v6, aws-amplify/auth) and never uses the hosted-UI redirect
        // flow, so nothing here depends on it.
        implicitCodeGrant: false,
      },
      scopes: [cognito.OAuthScope.EMAIL, cognito.OAuthScope.OPENID, cognito.OAuthScope.PROFILE],
      callbackUrls,
      logoutUrls,
    },
    preventUserExistenceErrors: true,
    generateSecret: false,
    // (8.00.00, G64) a person writes their name, never their address (`selfWritableAttributes`)
    writeAttributes: selfWritableAttributes(),
    accessTokenValidity: cdk.Duration.hours(1),
    idTokenValidity: cdk.Duration.hours(1),
    refreshTokenValidity: cdk.Duration.days(30),
  });

  // User Pool Domain. A hosted-UI domain prefix is a DNS label, so it is held
  // to 63 characters rather than the 64 most names get.
  const domainPrefix = ctx.uniqueDnsName('voc');
  userPool.addDomain('VocUserPoolDomain', {
    cognitoDomain: { domainPrefix },
  });

  // User groups
  const adminGroup = new cognito.CfnUserPoolGroup(stack, 'AdminGroup', {
    userPoolId: userPool.userPoolId,
    groupName: 'admins',
    description: 'VoC administrators with full access',
  });

  new cognito.CfnUserPoolGroup(stack, 'UsersGroup', {
    userPoolId: userPool.userPoolId,
    groupName: 'users',
    description: 'VoC users with standard access',
  });

  // The production e2e test users (since 5.63.00): every model call the app makes for a
  // member resolves to Haiku 5.5 (lambda/shared/model_profile.py, lambda/stream/src/bedrock/model-profile.ts),
  // but the chat, which runs on the deployment's chat model (the owner, 2026-12-04). The description below is the
  // deployed group's: it changes with the next change to this stack, not on its own.
  // Grants no access by itself; membership is admin-only (`aws cognito-idp admin-add-user-to-group`).
  new cognito.CfnUserPoolGroup(stack, 'E2eGroup', {
    userPoolId: userPool.userPoolId,
    groupName: 'e2e',
    description: 'Production e2e test users: every AI surface runs on Claude Haiku 5.5',
  });

  // ============================================
  // INITIAL ADMIN USER (for greenfield deployments)
  // ============================================
  // Idempotent bootstrap (issue #196). The handler generates the initial
  // password AT RUNTIME, and only when it actually creates the admin:
  //  - first deployment: create admin -> set temporary password -> add to
  //    the admins and platform-admins groups -> the real password surfaces in InitialAdminPassword
  //    (printing it is BY DESIGN: it is how operators find their first
  //    login, and first use forces a change).
  //  - any redeployment / admin already exists: strict no-op — no user
  //    creation, no password reset, no fresh password minted. All resource
  //    properties are deterministic, so the template no longer churns.
  const adminBootstrapLambda = createInlineCustomResourceHandler(ctx, 'AdminBootstrapLambda', {
    baseName: 'voc-admin-bootstrap',
    sourceFile: 'admin_bootstrap.py',
    description: 'Idempotent initial-admin bootstrap (create once, never reset)',
  });
  adminBootstrapLambda.addToRolePolicy(new iam.PolicyStatement({
    actions: [
      'cognito-idp:AdminGetUser',
      'cognito-idp:AdminCreateUser',
      'cognito-idp:AdminSetUserPassword',
      'cognito-idp:AdminAddUserToGroup',
      'cognito-idp:AdminListGroupsForUser',
    ],
    resources: [userPool.userPoolArn],
  }));

  const adminBootstrapProvider = new cr.Provider(stack, 'AdminBootstrapProvider', {
    onEventHandler: adminBootstrapLambda,
    // MUST stay FATAL: at INFO the provider framework logs the full
    // custom resource response — including Data.Password — to CloudWatch.
    // FATAL is the aws-cdk-lib default today; pinning it guards against a
    // default change and against anyone raising it while debugging.
    frameworkLambdaLoggingLevel: lambda.ApplicationLogLevel.FATAL,
    logGroup: new logs.LogGroup(stack, 'AdminBootstrapProviderLogs', {
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });

  // Platform admins (docs/multi-workspace.md): the people who create workspaces and see the platform console.
  const platformAdminGroup = new cognito.CfnUserPoolGroup(stack, 'PlatformAdminGroup', {
    userPoolId: userPool.userPoolId,
    groupName: PLATFORM_ADMIN_GROUP,
    description: 'Platform administrators: create workspaces and enter any of them (audited)',
  });

  // The bootstrapped admin is also the first platform admin, added by the bootstrap itself when it creates (or
  // repairs) the user. A CloudFormation group attachment would fail every later VocCoreStack update of a deployment
  // that deleted or renamed `admin`; the bootstrap answers Update with a no-op, so changing these properties never
  // touches a live deployment's users.
  const adminBootstrap = new cdk.CustomResource(stack, 'AdminBootstrap', {
    serviceToken: adminBootstrapProvider.serviceToken,
    resourceType: 'Custom::AdminBootstrap',
    properties: {
      UserPoolId: userPool.userPoolId,
      Username: 'admin',
      Email: 'admin@local.host',
      GroupNames: ['admins', PLATFORM_ADMIN_GROUP],
    },
  });
  adminBootstrap.node.addDependency(adminGroup);
  adminBootstrap.node.addDependency(platformAdminGroup);

  acknowledgeNag(
    adminBootstrapProvider.node.findChild('framework-onEvent'),
    cdkCustomResourceSuppressions,
  );

  // ============================================
  // THE DEPLOYMENT'S DEFAULT MODEL (opt-in, for accounts that cannot use the newest models)
  // ============================================
  // `-c defaultModelId=<allowlisted id>` seeds SETTINGS#model_default, the
  // deployment's default, which every resolver reads below the admins' picks
  // and above SURFACE_DEFAULTS (shared/model_config.py,
  // lambda/stream/src/bedrock/model-override.ts, the product-doc extractor).
  // One row therefore repoints every AI surface nobody picked for, without
  // touching the built-in defaults, so deployments that CAN use the newer models
  // are unaffected; it is not the picks' row, so the picks can move into each
  // workspace (docs/multi-workspace.md).
  //
  // Motivating case: Workshop Studio events sit behind a Private Marketplace
  // that refuses the model agreements for Sonnet 5 / Opus 5, and they are
  // fully automated — there is no human to pick a model per participant
  // account. Without the flag nothing below is created at all.
  const defaultModelIdRaw = stack.node.tryGetContext('defaultModelId');
  if (defaultModelIdRaw !== undefined && defaultModelIdRaw !== null && defaultModelIdRaw !== '') {
    const defaultModelId = String(defaultModelIdRaw);
    // Fail at synth rather than writing a value the app would ignore:
    // _allowlisted() drops non-allowlisted ids at read time, which would
    // silently fall back to the defaults this flag exists to avoid.
    if (!ALLOWED_MODEL_IDS.includes(defaultModelId)) {
      throw new Error(
        `defaultModelId '${defaultModelId}' is not in the model allowlist. ` +
        `Allowed: ${ALLOWED_MODEL_IDS.join(', ')}`,
      );
    }

    const modelPinLambda = createInlineCustomResourceHandler(ctx, 'ModelPinLambda', {
      baseName: 'voc-model-pin',
      sourceFile: 'model_pin.py',
      description: "Seeds the deployment's default Bedrock model (create once, never reset)",
    });
    // One conditional UpdateItem on the deployment's default-model row (model_pin.py), in that partition only: no
    // read, no put, no delete.
    grantKeyScopedWrites(aggregatesTable, modelPinLambda, ['UpdateItem'], [MODEL_DEFAULT_PARTITION]);

    const modelPinProvider = new cr.Provider(stack, 'ModelPinProvider', {
      onEventHandler: modelPinLambda,
      logGroup: new logs.LogGroup(stack, 'ModelPinProviderLogs', {
        retention: LOG_RETENTION,
        removalPolicy: cdk.RemovalPolicy.DESTROY,
      }),
    });

    new cdk.CustomResource(stack, 'ModelPin', {
      serviceToken: modelPinProvider.serviceToken,
      resourceType: 'Custom::ModelPin',
      properties: {
        TableName: aggregatesTable.tableName,
        ModelId: defaultModelId,
      },
    });

    new cdk.CfnOutput(stack, 'DefaultModelPin', { value: defaultModelId });

    acknowledgeNag(
      modelPinProvider.node.findChild('framework-onEvent'),
      cdkCustomResourceSuppressions,
    );
  }

  // ============================================
  // COGNITO IDENTITY POOL: TRANSITIONAL (8.00.00), kept only for its export (core-stack.ts)
  // ============================================
  // Unused since 5.64.00: nothing exchanges a User Pool session for AWS credentials (chat streams over
  // `POST /chat/stream` behind the Cognito authorizer; private CDN paths use signed URLs the API mints). Since 8.00.00
  // it has no role: its authenticated role and the role attachment are deleted, so the pool hands no credentials to
  // anyone (issue #254), and config.json no longer names it. The pool itself stays one more release only because the
  // deployed 7.x VocApiStack imports its id and VocCoreStack deploys first: CloudFormation refuses to delete an export
  // still in use. It goes, with that export, in the release after 8.00.00. A fresh Workshop Studio deployment, which
  // nothing imports from, builds none (lib/utils/fresh-workshop.ts).
  const identityPool = isFreshWorkshop(stack) ? undefined : new cognito.CfnIdentityPool(stack, 'VocIdentityPool', {
    identityPoolName: ctx.uniqueName('voc-identity-pool'),
    allowUnauthenticatedIdentities: false,
    cognitoIdentityProviders: [{
      clientId: userPoolClient.userPoolClientId,
      providerName: userPool.userPoolProviderName,
    }],
  });

  return {
    userPool, userPoolClient, identityPool, domainPrefix,
    initialAdminPassword: adminBootstrap.getAttString('Password'),
  };
}

/**
 * The on-event handler behind a custom-resource Provider: a real, unit-tested
 * file under lambda/custom_resources (see its test/), inlined so a small
 * handler needs no asset bundling. Its log group is `<id>Logs`, or, with `namedLogGroup`, `/aws/lambda/<function>`:
 * the System logs' `/aws/lambda/[<prefix>-]voc-*` pattern already covers that name, so the logs API's policy needs no
 * statement of its own for it (CORE_LAMBDA_LOG_GROUPS, api-logs-diagnostics.ts). Also the review registries marker's
 * seed's (review-registries-marker.ts).
 */
function createInlineCustomResourceHandler(
  ctx: Pick<CoreBuildContext, 'stack' | 'uniqueName'>,
  id: string,
  handler: { baseName: string; sourceFile: string; description: string; namedLogGroup?: boolean },
): lambda.Function {
  const functionName = ctx.uniqueName(handler.baseName);
  return new lambda.Function(ctx.stack, id, {
    functionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'index.handler',
    code: lambda.Code.fromInline(
      fs.readFileSync(path.join(__dirname, '../../lambda/custom_resources', handler.sourceFile), 'utf8'),
    ),
    timeout: cdk.Duration.minutes(1),
    description: handler.description,
    logGroup: handler.namedLogGroup === true
      ? new logs.LogGroup(ctx.stack, `${id}Logs`, {
        logGroupName: `/aws/lambda/${functionName}`,
        retention: LOG_RETENTION,
        removalPolicy: cdk.RemovalPolicy.DESTROY,
      })
      : lambdaLogGroup(ctx.stack, `${id}Logs`),
  });
}

/**
 * A deploy-time seed: an inline handler with a named log group (createInlineCustomResourceHandler), `grant` given its
 * function for exactly its grants, its own provider (`<id>Provider`, logs `<id>ProviderLogs`) and the custom resource
 * `<id>` of `resourceType` with `properties`. The review registries marker's seed (7.93.00,
 * review-registries-marker.ts) and the default PII policy's (7.122.00, source-policy-default-seed.ts).
 */
export function createInlineSeed(
  ctx: Pick<CoreBuildContext, 'stack' | 'uniqueName'>,
  id: string,
  seed: {
    baseName: string; sourceFile: string; description: string; resourceType: string;
    properties: Record<string, unknown>; grant: (handler: lambda.Function) => void;
  },
): cdk.CustomResource {
  const { stack } = ctx;
  const handler = createInlineCustomResourceHandler(ctx, `${id}Lambda`, {
    baseName: seed.baseName,
    sourceFile: seed.sourceFile,
    description: seed.description,
    // Named, so the System logs reach it through their existing `/aws/lambda/voc-*` grant (the logs API's policy is
    // near its quota: a CloudFormation-named group would add a statement there).
    namedLogGroup: true,
  });
  seed.grant(handler);
  const provider = new cr.Provider(stack, `${id}Provider`, {
    onEventHandler: handler,
    logGroup: lambdaLogGroup(stack, `${id}ProviderLogs`),
  });
  acknowledgeNag(provider.node.findChild('framework-onEvent'), cdkCustomResourceSuppressions);
  return new cdk.CustomResource(stack, id, {
    serviceToken: provider.serviceToken,
    resourceType: seed.resourceType,
    properties: seed.properties,
  });
}

function customMessageLambdaCode(signInUrl: string): string {
  // Note: CustomMessage_AdminCreateUser doesn't work with COGNITO_DEFAULT email sender
  // (known AWS bug). We handle it via userInvitation config instead.
  // This Lambda handles ForgotPassword and ResendCode which DO work.
  return `
import json

def handler(event, context):
    trigger_source = event.get('triggerSource', '')
    request = event.get('request', {})
    code_param = request.get('codeParameter', '{####}')
    sign_in_url = '${signInUrl}'
    
    # ForgotPassword - styled HTML email
    if trigger_source == 'CustomMessage_ForgotPassword':
        event['response']['emailSubject'] = 'VoC Analytics - Reset your password'
        event['response']['emailMessage'] = f"""<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto;">
  <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center;">
    <h1 style="color: white; margin: 0;">Password Reset</h1>
  </div>
  <div style="padding: 30px; background: #f9f9f9;">
    <p>We received a request to reset your password for VoC Analytics.</p>
    <div style="background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 20px; margin: 20px 0; text-align: center;">
      <p style="margin: 0 0 10px 0; color: #666;">Your password reset code:</p>
      <p style="font-family: monospace; font-size: 24px; font-weight: bold; color: #667eea; margin: 0;">{code_param}</p>
    </div>
    <p style="color: #666; font-size: 14px;">If you did not request this, please ignore this email.</p>
    <p style="text-align: center; margin-top: 20px;"><a href="{sign_in_url}" style="color: #667eea;">Go to VoC Analytics</a></p>
  </div>
</body>
</html>"""
    
    # ResendCode - styled HTML email  
    elif trigger_source == 'CustomMessage_ResendCode':
        event['response']['emailSubject'] = 'VoC Analytics - Your verification code'
        event['response']['emailMessage'] = f"""<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto;">
  <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; text-align: center;">
    <h1 style="color: white; margin: 0;">Verification Code</h1>
  </div>
  <div style="padding: 30px; background: #f9f9f9;">
    <p>Here is your verification code for VoC Analytics.</p>
    <div style="background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 20px; margin: 20px 0; text-align: center;">
      <p style="margin: 0 0 10px 0; color: #666;">Your verification code:</p>
      <p style="font-family: monospace; font-size: 24px; font-weight: bold; color: #667eea; margin: 0;">{code_param}</p>
    </div>
    <p style="text-align: center; margin-top: 20px;"><a href="{sign_in_url}" style="color: #667eea;">Go to VoC Analytics</a></p>
  </div>
</body>
</html>"""
    
    return event
`;
}

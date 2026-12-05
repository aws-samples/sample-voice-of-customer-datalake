/**
 * VocCoreStack's CloudFront layer: the SPA distribution with its security
 * headers, the CloudFront URL-signing key pair (issue #229), the private
 * /avatars/*, /prototypes/* and prototype-draft behaviors, the public /widget/*
 * behavior (the feedback widget customers' pages load), and the design-integrations secret.
 * Created on the stack itself (not a child construct), so logical ids are unchanged.
 */
import * as cdk from 'aws-cdk-lib';
import * as cloudfront from 'aws-cdk-lib/aws-cloudfront';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as origins from 'aws-cdk-lib/aws-cloudfront-origins';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import { LOG_RETENTION } from '../utils/log-retention';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import * as secretsmanager from 'aws-cdk-lib/aws-secretsmanager';
import * as cr from 'aws-cdk-lib/custom-resources';
import * as path from 'path';
import { acknowledgeNag, acknowledgeNagOnResource } from '../utils/nag-ack';
import {
  apiSecretsSuppressions,
  cdkCustomResourceSuppressions,
  cdnSigningKeySuppressions,
  cloudFrontWafOffSuppressions,
  cloudfrontDefaultCertSuppressions,
  nodeRuntimePinSuppressions,
} from '../utils/nag-suppressions';
import { PROTOTYPE_BASE_CSP, PROTOTYPE_DRAFT_CSP, prototypeCspFunctionCode } from '../utils/prototype-csp';
import { realtimeConnectSrc } from '../utils/realtime';
import { voiceConnectSrc, voicePersonasEnabled } from '../utils/voice-personas';
import type { DataProtection } from '../utils/data-protection';
import type { Construct } from 'constructs';
import { WORKSPACE_AVATAR_OBJECTS } from './core-buckets';
import { engineeringAgentsEnabled } from './engineering-broker';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** The distribution's path patterns for a workspace's prototypes and their drafts (3h-S7), the raw bucket's
 *  `ws/{ws}/prototypes/…` keys one to one (lambda/shared/prototypes.py `_signed_prototype_path`): exactly one
 *  workspace id (`WORKSPACE_ID_PATTERN`, 26 `?`), never `*`, which also matches `/` and would reach a path such as
 *  `/ws/<ws>/raw/prototypes/…` (decision 1, as the grants do). */
const WORKSPACE_PROTOTYPE_PATH = `/ws/${WORKSPACE_ID_PATTERN}/prototypes/*`;
const WORKSPACE_PROTOTYPE_DRAFT_PATH = `/ws/${WORKSPACE_ID_PATTERN}/prototypes/*/drafts/*`;

/** The CloudFront path of one workspace id's avatars (3h-S6): `/ws/ws_{26 ?}/avatars/*`, the key pattern itself. */
export const WORKSPACE_AVATARS_PATH = `/${WORKSPACE_AVATAR_OBJECTS}`;

/**
 * Where the SPA's forms may post (`form-action`): the app itself and, with the engineering agents on (7.45.00), the one
 * origin `https://github.com`, the target of the GitHub App manifest form (Agents → Connections: the browser posts the
 * server's manifest to github.com's "new App" page; no other form leaves the app). Without them, the app alone.
 */
function spaFormActions(scope: Construct): string {
  return engineeringAgentsEnabled(scope) ? "'self' https://github.com" : "'self'";
}

/** The public feedback widget's behavior (`/widget/feedback-widget.js`, frontend/widgetAssetPlugin.ts). */
export const WIDGET_PATH_PATTERN = '/widget/*';
/** What browsers may keep the widget for before they revalidate it: a stable address, replaced on each deploy. */
export const WIDGET_CACHE_CONTROL = 'public, max-age=300';

/** What a VocCoreStack builder needs from the stack: itself and its prefix-aware names. */
export interface CoreBuildContext {
  stack: cdk.Stack;
  uniqueName: (baseName: string) => string;
  uniqueDnsName: (baseName: string) => string;
  /** How customer data is removed with the stack (`-c protectData`, lib/utils/data-protection.ts). */
  dataProtection: DataProtection;
}

export interface CdnInputs {
  kmsKey: kms.Key;
  rawDataBucket: s3.Bucket;
  websiteBucket: s3.Bucket;
  accessLogsBucket: s3.Bucket;
  /**
   * The CLOUDFRONT-scope web ACL (VocWebSearchStack, us-east-1) the SPA distribution is associated with: only
   * with `-c enableWaf=true` / performanceTier (lib/utils/waf.ts). Absent = no WAF (the default, tenet 7).
   */
  webAclArn?: string;
}

export interface CoreCdn {
  frontendDistribution: cloudfront.Distribution;
  frontendDomainName: string;
  cdnSigningSecretArn: string;
  cdnSigningKeyPairId: string;
  designIntegrationsSecretArn: string;
  avatarsCdnUrl: string;
  prototypesCdnUrl: string;
}

export function createCoreCdn(ctx: CoreBuildContext, inputs: CdnInputs): CoreCdn {
  const { stack } = ctx;
  const { kmsKey, rawDataBucket, websiteBucket, accessLogsBucket, webAclArn } = inputs;

  // ============================================
  // CLOUDFRONT DISTRIBUTIONS
  // ============================================
  
  // The voice personas (-c voicePersonas=true, 7.69.00, docs/voice-personas.md): the SPA connects to the AgentCore
  // Runtime's WebSocket host, named explicitly (CSP3 lets an https: source match wss:, not every older browser does),
  // and may ask for the microphone on its own origin. Without the flag both headers stay exactly as they were.
  const voice = voicePersonasEnabled(stack);
  const voiceConnect = voice ? ` ${voiceConnectSrc(stack.region)}` : '';
  // The SPA's security headers. The public widget's policy (WidgetHeadersPolicy, below) carries them too.
  const spaSecurityHeaders: cloudfront.ResponseSecurityHeadersBehavior = {
    contentSecurityPolicy: {
      // frame-src 'self': required so the SPA can embed generated prototype HTML via
      // <iframe src="https://<this-domain>/prototypes/*"> (PR #131 Finding 3 fix). This is
      // a SEPARATE concern from frame-ancestors below: frame-ancestors governs who may embed
      // THIS page, frame-src governs what THIS page may embed. Without it, frame-src falls
      // back to default-src 'none' and blocks framing of anything, even same-origin content —
      // the /prototypes/* behavior's own PrototypeHeadersPolicy (script-src 'unsafe-inline')
      // still governs script execution inside that framed document; this only permits the
      // cross-document load itself.
      contentSecurityPolicy: `default-src 'none'; font-src 'self' data:; img-src 'self' data:; script-src 'self';manifest-src 'self'; style-src 'unsafe-inline' 'self'; style-src-elem 'unsafe-inline' 'self'; object-src 'none'; frame-src 'self'; connect-src 'self' https://*.amazoncognito.com https://*.amazonaws.com ${realtimeConnectSrc(stack.region)}${voiceConnect}; form-action ${spaFormActions(stack)}; upgrade-insecure-requests; frame-ancestors 'none'; base-uri 'none';`,
      override: true,
    },
    contentTypeOptions: { override: true },
    frameOptions: { frameOption: cloudfront.HeadersFrameOption.DENY, override: true },
    referrerPolicy: { referrerPolicy: cloudfront.HeadersReferrerPolicy.SAME_ORIGIN, override: true },
    strictTransportSecurity: {
      accessControlMaxAge: cdk.Duration.seconds(63072000),
      includeSubdomains: true,
      preload: true,
      override: true,
    },
    // `X-XSS-Protection: 0` (EDGE-6): the legacy filter is gone from current browsers and, where it still
    // runs, could itself leak data; OWASP and MDN advise turning it off and relying on the CSP above.
    xssProtection: { protection: false, override: true },
  };
  // Nothing in the app uses these features (passkeys need only publickey-credentials, left at its
  // same-origin default); denying them limits what an injected script or framed page could ask for.
  const permissions = (microphone: string): cloudfront.ResponseCustomHeader => ({
    header: 'Permissions-Policy',
    value: `camera=(), microphone=${microphone}, geolocation=(), payment=(), usb=(), serial=(), bluetooth=()`,
    override: true,
  });
  // The public widget never asks for the microphone, whatever the flag.
  const permissionsPolicy = permissions('()');
  const securityHeadersPolicy = new cloudfront.ResponseHeadersPolicy(stack, 'SecurityHeadersPolicy', {
    securityHeadersBehavior: spaSecurityHeaders,
    customHeadersBehavior: { customHeaders: [voice ? permissions('(self)') : permissionsPolicy] },
  });

  // The SPA bucket's origin: the app's pages (default behavior) and the public widget file (/widget/*) read through
  // this one origin object, so CloudFront binds it, and its origin access control, once.
  const websiteOrigin = origins.S3BucketOrigin.withOriginAccessControl(websiteBucket);

  // Frontend hosting distribution (created first so we can use its domain for CORS)
  const frontendDistribution = new cloudfront.Distribution(stack, 'FrontendDistribution', {
    defaultBehavior: {
      origin: websiteOrigin,
      viewerProtocolPolicy: cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
      allowedMethods: cloudfront.AllowedMethods.ALLOW_GET_HEAD_OPTIONS,
      cachedMethods: cloudfront.CachedMethods.CACHE_GET_HEAD_OPTIONS,
      compress: true,
      cachePolicy: cloudfront.CachePolicy.CACHING_OPTIMIZED,
      responseHeadersPolicy: securityHeadersPolicy,
    },
    defaultRootObject: 'index.html',
    // SPA deep-link routing: an unknown path is not a real 404, it is a
    // client-side route, so it has to return index.html.
    //
    // 403 IS DELIBERATELY NOT MAPPED HERE (issue #229). Custom error
    // responses are distribution-WIDE — CloudFront gives no way to scope
    // them per behavior — so a 403 rule laundered EVERY denial on this
    // distribution into a 200 carrying index.html. That is precisely why
    // unauthenticated access to /avatars/* and /prototypes/* went unnoticed,
    // and with trustedKeyGroups in place it would be actively harmful: a
    // rejected prototype request would render the entire SPA inside the
    // prototype iframe instead of failing, and no test could tell allow from
    // deny. Deep links keep working through the 404 rule because the
    // s3:ListBucket grant below makes S3 answer 404 (not 403) for a missing
    // key.
    errorResponses: [
      { httpStatus: 404, responseHttpStatus: 200, responsePagePath: '/index.html', ttl: cdk.Duration.minutes(5) },
    ],
    priceClass: cloudfront.PriceClass.PRICE_CLASS_100,
    enableLogging: true,
    logBucket: accessLogsBucket,
    logFilePrefix: 'cloudfront-frontend/',
    webAclId: webAclArn,
  });
  acknowledgeNagOnResource(frontendDistribution, [
    ...cloudfrontDefaultCertSuppressions, ...(webAclArn === undefined ? cloudFrontWafOffSuppressions : []),
  ]);
  const frontendDomainName = frontendDistribution.distributionDomainName;

  // Let CloudFront distinguish "missing object" from "not allowed" on the SPA
  // bucket. Without s3:ListBucket, S3 answers 403 for a key that does not
  // exist (it will not confirm absence to a caller that cannot list), which
  // forced the 403 -> index.html mapping removed above and with it the
  // laundering of every genuine denial into a 200 (issue #229). With the
  // grant, an unknown SPA route is a clean 404 and the 404 rule serves the
  // app shell.
  //
  // Scoped to this distribution and to the SPA bucket ONLY. The raw-data
  // bucket deliberately does NOT get it: there, 403-for-missing-key is the
  // desired answer, since confirming whether a given avatar or prototype key
  // exists is itself information we do not owe an unauthenticated viewer.
  websiteBucket.addToResourcePolicy(new iam.PolicyStatement({
    actions: ['s3:ListBucket'],
    principals: [new iam.ServicePrincipal('cloudfront.amazonaws.com')],
    resources: [websiteBucket.bucketArn],
    conditions: {
      StringEquals: {
        'AWS:SourceArn': cdk.Stack.of(stack).formatArn({
          service: 'cloudfront',
          region: '',
          resource: 'distribution',
          resourceName: frontendDistribution.distributionId,
        }),
      },
    },
  }));

  // ── Signed-URL trust for the private CDN paths (issue #229) ──────────────
  // /avatars/* and /prototypes/* used to be world-readable: Cognito is
  // enforced at API Gateway, never at the CDN, and both were plain cache
  // behaviors on the distribution that must stay public to serve the login
  // page. They are now restricted to a trusted key group, so a viewer needs
  // a signature the already-authenticated API mints per request.
  //
  // The keypair is generated at DEPLOY time by a custom resource which writes
  // the private half straight to Secrets Manager and returns only the public
  // half. Generating at SYNTH time would break the deterministic-synth
  // guarantee that core-stack.test.ts asserts, and a KMS asymmetric key
  // cannot stand in — kms:Sign has no SHA-1 option and CloudFront requires
  // RSA-SHA1. CloudFormation still owns the PublicKey and KeyGroup below, so
  // their create/update/delete ordering is not hand-rolled.
  const cdnSigningSecret = new secretsmanager.Secret(stack, 'CdnSigningKeySecret', {
    secretName: ctx.uniqueName('voc-cdn-signing-key'),
    description: 'RSA private key that signs CloudFront URLs for /avatars/* and /prototypes/*',
    encryptionKey: kmsKey,
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  });

  const cdnSigningKeysLambda = new lambda.Function(stack, 'CdnSigningKeysLambda', {
    functionName: ctx.uniqueName('voc-cdn-signing-keys'),
    runtime: lambda.Runtime.NODEJS_24_X,
    architecture: lambda.Architecture.ARM_64,
    handler: 'cdn_signing_keys.handler',
    // Node rather than Python: crypto.generateKeyPairSync is stdlib, so this
    // needs no layer. Python would need `cryptography`, i.e. Docker bundling
    // in CoreStack. Real, unit-tested file (lib/stacks/cdn-signing-keys.test.ts).
    //
    // fromAsset, NOT fromInline: at ~7KB this handler is comfortably past the
    // widely-cited 4096-character ceiling for an inline `Code.ZipFile`. In
    // practice CloudFormation accepted it and aws-cdk-lib 2.261.0 does not
    // check the limit at all, so the inline version deployed fine — but that
    // is undocumented tolerance, and this is a sample repo other people deploy
    // into their own accounts. An asset removes the question, and removes the
    // trap where adding a comment to the handler breaks a deploy.
    code: lambda.Code.fromAsset(path.join(__dirname, '../../lambda/custom_resources'), {
      // Ship only the Node handler. The directory also holds the Python
      // admin-bootstrap handler and its pytest suite, which would otherwise
      // be packaged into this function's zip.
      //
      // These patterns match AT ANY DEPTH, not just the top level: the default
      // IgnoreMode.GLOB uses .gitignore semantics, where a pattern containing
      // no slash matches by basename anywhere in the tree. Verified by staging
      // a nested `.py` and confirming it was excluded, so `**/*.py` is not
      // needed. The deployed zip contains exactly one file.
      exclude: ['*.py', '*.d.ts', 'test', '__pycache__'],
    }),
    timeout: cdk.Duration.minutes(1),
    // 256, not the 128 default: production measured 78.9% of 128 MB and a 4.4 s
    // run of pure CPU (generateKeyPairSync), over the 70% memory/CPU rule.
    // Lambda CPU scales with memory, so this also halves the keygen time.
    memorySize: 256,
    description: 'Generates the CloudFront URL-signing keypair once, then reuses it',
    logGroup: new logs.LogGroup(stack, 'CdnSigningKeysLambdaLogs', {
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });
  acknowledgeNag(cdnSigningKeysLambda, nodeRuntimePinSuppressions);
  // GetSecretValue is what makes the handler idempotent (reuse over rotate);
  // PutSecretValue writes the generated key.
  // Safe to use the L2 grants here: this Lambda is in THIS stack, so the
  // KMS key-policy statement they add names a same-stack role and creates no
  // cross-stack cycle (unlike the API stack's roles — see cdnSigningSecretArn).
  cdnSigningSecret.grantRead(cdnSigningKeysLambda);
  cdnSigningSecret.grantWrite(cdnSigningKeysLambda);
  const cdnSigningSecretArn = cdnSigningSecret.secretArn;

  // Figma / GitHub tokens for the design system (docs/company-context.md).
  // Starts as `{}`; PUT /settings/design-integrations writes it, and GET only
  // ever reports `{figma: bool, github: bool}`. Deleted with the stack like
  // the rest of the platform's data; an admin re-enters the tokens after a
  // redeploy.
  const designIntegrationsSecret = new secretsmanager.Secret(stack, 'DesignIntegrationsSecret', {
    secretName: ctx.uniqueName('voc/design-integrations'),
    description: 'Figma and GitHub tokens the design system reads designs and tokens with (write-only via the settings API)',
    encryptionKey: kmsKey,
    secretObjectValue: {},
    removalPolicy: ctx.dataProtection.removalPolicy,
  });
  acknowledgeNagOnResource(designIntegrationsSecret, apiSecretsSuppressions);
  const designIntegrationsSecretArn = designIntegrationsSecret.secretArn;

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

  const cdnSigningKeys = new cdk.CustomResource(stack, 'CdnSigningKeys', {
    serviceToken: cdnSigningKeysProvider.serviceToken,
    resourceType: 'Custom::CdnSigningKeys',
    properties: {
      SecretId: cdnSigningSecret.secretArn,
    },
  });

  acknowledgeNagOnResource(cdnSigningSecret, cdnSigningKeySuppressions);
  acknowledgeNag(
    cdnSigningKeysProvider.node.findChild('framework-onEvent'),
    cdkCustomResourceSuppressions,
  );

  // The L2 PublicKey validates the PEM prefix only for resolved strings, so
  // an unresolved custom-resource attribute is accepted here by design.
  const cdnSigningPublicKey = new cloudfront.PublicKey(stack, 'CdnSigningPublicKey', {
    encodedKey: cdnSigningKeys.getAttString('PublicKeyPem'),
    comment: 'Signs /avatars/* and /prototypes/* URLs',
  });
  const cdnSigningKeyGroup = new cloudfront.KeyGroup(stack, 'CdnSigningKeyGroup', {
    items: [cdnSigningPublicKey],
    comment: 'Viewers must present a signature for the private CDN paths',
  });
  const cdnSigningKeyPairId = cdnSigningPublicKey.publicKeyId;

  // Avatars served from the same distribution under /avatars/* path
  // This avoids CSP issues (same-origin) and eliminates the need for a separate distribution
  //
  // Shared by both private paths: GET/HEAD only, compressed, and a cache key
  // that forwards no query strings. CACHING_OPTIMIZED means the signature is
  // NOT part of the cache key — signed URLs stay shareable across viewers at
  // the edge instead of fragmenting the cache per user. The consequence: an
  // object must never be overwritten in place, or the edge keeps the old bytes
  // for the TTL. Avatars therefore get a new content-addressed key per image
  // (`avatars/{persona_id}/{digest}.{ext}`, shared/avatar.py), prototypes a key per
  // document — a stale-image fix belongs in the key, not in this cache policy.
  const signedPathBehavior: cloudfront.AddBehaviorOptions = {
    viewerProtocolPolicy: cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
    allowedMethods: cloudfront.AllowedMethods.ALLOW_GET_HEAD,
    cachedMethods: cloudfront.CachedMethods.CACHE_GET_HEAD,
    compress: true,
    cachePolicy: cloudfront.CachePolicy.CACHING_OPTIMIZED,
    trustedKeyGroups: [cdnSigningKeyGroup],
  };
  const avatarsOrigin = origins.S3BucketOrigin.withOriginAccessControl(rawDataBucket);
  frontendDistribution.addBehavior('/avatars/*', avatarsOrigin, signedPathBehavior);
  // A workspace's avatars (3h-S6, docs/multi-workspace.md): `ws/{ws}/avatars/…` of the same bucket, the path mapping
  // 1:1 to the key, signed exactly as /avatars/*. One workspace id per pattern (the maintainers' 3h decision 1:
  // `ws_` and its 26 `?`, each one character, so no other segment matches), never `/ws/*`, which would put every
  // workspace object behind one behaviour. The signature stays the fence: the API signs only an avatar key of the
  // reader's own workspace (shared/avatar.py `get_avatar_cdn_url`).
  frontendDistribution.addBehavior(WORKSPACE_AVATARS_PATH, avatarsOrigin, signedPathBehavior);
  const avatarsCdnUrl = `https://${frontendDomainName}/avatars`;

  // Prototypes served from the same distribution under /prototypes/* with their
  // OWN response-headers policy that permits inline <script>/<style>. Bedrock
  // (Opus 5) generates self-contained single-file HTML with inline JS for
  // in-prototype navigation; the main SPA's securityHeadersPolicy above
  // (script-src 'self') would block that JS entirely if reused here — hence a
  // dedicated policy scoped ONLY to this path, applied via a second cache
  // behavior (not a second distribution: cheaper, no extra propagation lag,
  // mirrors the /avatars/* pattern). This is same-origin/same-domain as the
  // main app, not a genuinely separate origin — the SCRIPT isolation that
  // matters (the model's JS can't reach the parent app's DOM/storage/cookies)
  // comes from the frontend loading this via a cross-document <iframe src=...>,
  // not from the domain differing.
  //
  // TWO THINGS THIS POLICY IS, WHICH ARE EASY TO CONFLATE (issue #229):
  //  1. It is NOT access control. Script isolation says nothing about who may
  //     fetch the URL; that is the trustedKeyGroups line below.
  //  2. It IS the EGRESS control on model-authored JS. `default-src 'none'`
  //     with no `connect-src` (PROTOTYPE_BASE_CSP) is what stops inline script
  //     in a prototype — running in a document holding PRD/PR-FAQ-derived
  //     content — from making outbound requests. Serving prototypes from
  //     anywhere that cannot set response headers (S3 directly, for instance)
  //     silently drops that, so this policy has to travel with the path.
  //
  // The ONE widening is the viewer-response function below: `connect-src` for
  // exactly the prototype's own pin-form submit URL, so the pin widget works
  // when the prototype is opened standalone (lib/utils/prototype-csp.ts). The
  // policy keeps the base CSP with `override: false`, so a response the
  // function does not run on (origin errors) still gets the strict one.
  const prototypeHeadersPolicy = new cloudfront.ResponseHeadersPolicy(stack, 'PrototypeHeadersPolicy', {
    securityHeadersBehavior: {
      contentSecurityPolicy: {
        contentSecurityPolicy: PROTOTYPE_BASE_CSP,
        override: false,
      },
      contentTypeOptions: { override: true },
    },
  });
  const prototypeCspFunction = new cloudfront.Function(stack, 'PrototypeCspFunction', {
    code: cloudfront.FunctionCode.fromInline(prototypeCspFunctionCode()),
    runtime: cloudfront.FunctionRuntime.JS_2_0,
    comment: 'Prototype CSP: base policy, plus connect-src for its own pin submit URL',
  });
  // Prototype DRAFTS (`prototypes/{project}/drafts/{job}.html`, docs/prototype-builder.md
  // part 2): model HTML no editor has applied yet. Added BEFORE /prototypes/*, because
  // CloudFront takes the first behaviour whose pattern matches and /prototypes/* matches a
  // draft too: a draft must never get the live policy. Same origin, key group and cache as
  // a live prototype (a draft key is write-once too), its own narrower policy
  // (PROTOTYPE_DRAFT_CSP: no allow-popups, no connect-src), and NO viewer-response function,
  // so nothing can widen it; `override: true` because no function owns the header here.
  const prototypeDraftHeadersPolicy = new cloudfront.ResponseHeadersPolicy(stack, 'PrototypeDraftHeadersPolicy', {
    securityHeadersBehavior: {
      contentSecurityPolicy: { contentSecurityPolicy: PROTOTYPE_DRAFT_CSP, override: true },
      contentTypeOptions: { override: true },
    },
  });
  // One origin object for both behaviours: CloudFront binds it once, so a draft is read
  // through exactly the origin (and origin access control) a live prototype is.
  const prototypesOrigin = origins.S3BucketOrigin.withOriginAccessControl(rawDataBucket);
  frontendDistribution.addBehavior(
    '/prototypes/*/drafts/*',
    prototypesOrigin,
    { ...signedPathBehavior, responseHeadersPolicy: prototypeDraftHeadersPolicy },
  );
  frontendDistribution.addBehavior(
    '/prototypes/*',
    prototypesOrigin,
    {
      ...signedPathBehavior, // prototypes are immutable per doc_id, so the same cache policy fits
      responseHeadersPolicy: prototypeHeadersPolicy,
      functionAssociations: [{ function: prototypeCspFunction, eventType: cloudfront.FunctionEventType.VIEWER_RESPONSE }],
    },
  );
  // A workspace's prototypes and drafts (3h-S7): `ws/{ws}/prototypes/…` in the raw bucket, served on the same domain
  // under the same path (lambda/shared/prototypes.py signs `/ws/{ws}/prototypes/…`), with exactly the deployment's
  // options: the signed path (no URL is served unsigned; the projects API signs only its request's own workspace's
  // keys), the same origin, the same two policies and, on the live one, the same CSP function, which opens a
  // connect-src only for the form scoped to the workspace and the document in the path (lib/utils/prototype-csp.ts).
  // The draft's behaviour comes first, as above. One workspace id per pattern, never `/ws/*`.
  frontendDistribution.addBehavior(
    WORKSPACE_PROTOTYPE_DRAFT_PATH,
    prototypesOrigin,
    { ...signedPathBehavior, responseHeadersPolicy: prototypeDraftHeadersPolicy },
  );
  frontendDistribution.addBehavior(
    WORKSPACE_PROTOTYPE_PATH,
    prototypesOrigin,
    {
      ...signedPathBehavior,
      responseHeadersPolicy: prototypeHeadersPolicy,
      functionAssociations: [{ function: prototypeCspFunction, eventType: cloudfront.FunctionEventType.VIEWER_RESPONSE }],
    },
  );
  const prototypesCdnUrl = `https://${frontendDomainName}/prototypes`;

  // ── The public feedback widget (7.55.01; docs/feedback-forms.md, "The script embed") ──
  // `/widget/feedback-widget.js` is the one file of this distribution customers' own pages load
  // (`<script src="https://<this-domain>/widget/feedback-widget.js">`, the Share tab's script embed). It is public
  // BY DESIGN, like the login page: anyone may fetch it anonymously, and no key group or auth goes on it (a gate
  // would lock out the respondents it exists for). It is build output only: frontend/widgetAssetPlugin.ts writes
  // lambda/api/static/feedback-widget.js into frontend/dist/widget/, and it ships with the frontend (BucketDeployment
  // or frontend/scripts/deploy.sh). This behavior reads the SPA bucket through the default behavior's own origin, so
  // it can serve nothing the login page could not already; the raw-data bucket stays signed-only.
  //
  // Its policy is the SPA's security headers plus what a cross-origin script needs:
  //  - CORS for any origin, GET and HEAD, never credentials, so `<script crossorigin>` (and an `integrity` a customer
  //    adds) works from any site; there is no preflight (this behavior answers GET and HEAD alone).
  //  - `Cross-Origin-Resource-Policy: cross-origin`, so a page with `Cross-Origin-Embedder-Policy` can load it too.
  //  - `Cache-Control: public, max-age=300`: the address is stable (a pasted snippet must survive every deploy), so
  //    the file is replaced in place; browsers revalidate it (ETag) after 5 minutes, and every deploy invalidates the
  //    edge. Set here with `override`, so the viewer gets it whatever metadata the deploy path wrote on the object.
  //  - The SPA's own CSP and frame options, unchanged. They mean nothing to a script, but the distribution's 404 rule
  //    answers a missing /widget/* key with index.html (custom error responses cannot be scoped per behavior), and
  //    that page then keeps every protection it has at any other address. `nosniff` makes the browser refuse that
  //    text/html as a script, so a mistyped address fails as an error, never as HTML run as script.
  const widgetHeadersPolicy = new cloudfront.ResponseHeadersPolicy(stack, 'WidgetHeadersPolicy', {
    comment: 'Public feedback widget: CORS GET/HEAD, any origin, no credentials; 5-minute cache; the SPA security headers',
    corsBehavior: {
      accessControlAllowCredentials: false,
      // Only read on a preflight, which a script load never sends and this behavior never answers.
      accessControlAllowHeaders: ['*'],
      accessControlAllowMethods: ['GET', 'HEAD'],
      accessControlAllowOrigins: ['*'],
      originOverride: true,
    },
    securityHeadersBehavior: spaSecurityHeaders,
    customHeadersBehavior: {
      customHeaders: [
        permissionsPolicy,
        { header: 'Cache-Control', value: WIDGET_CACHE_CONTROL, override: true },
        { header: 'Cross-Origin-Resource-Policy', value: 'cross-origin', override: true },
      ],
    },
  });
  frontendDistribution.addBehavior(WIDGET_PATH_PATTERN, websiteOrigin, {
    viewerProtocolPolicy: cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
    allowedMethods: cloudfront.AllowedMethods.ALLOW_GET_HEAD,
    cachedMethods: cloudfront.CachedMethods.CACHE_GET_HEAD,
    compress: true,
    cachePolicy: cloudfront.CachePolicy.CACHING_OPTIMIZED,
    responseHeadersPolicy: widgetHeadersPolicy,
  });

  return {
    frontendDistribution, frontendDomainName, cdnSigningSecretArn, cdnSigningKeyPairId,
    designIntegrationsSecretArn, avatarsCdnUrl, prototypesCdnUrl,
  };
}

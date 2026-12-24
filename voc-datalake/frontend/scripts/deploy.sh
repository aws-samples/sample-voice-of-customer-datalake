#!/bin/bash
# Deploys the frontend to S3 and invalidates CloudFront cache
# All values are fetched dynamically from CloudFormation

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRONTEND_DIR="$(dirname "$SCRIPT_DIR")"

cd "$FRONTEND_DIR"

# Stack names, overridable for a deployment created with -c deploymentPrefix=<p>,
# whose stacks are <p>-VocCoreStack / <p>-VocApiStack. Same seam as
# scripts/update-env.sh: bin/voc-datalake.ts reads the prefix from CDK context,
# which a shell script cannot see, so an env var is the only way to point this at
# the right deployment.
#
# It matters more here than in update-env.sh: with the names hardcoded, running
# this for the second deployment resolves the FIRST deployment's bucket and
# distribution and syncs the wrong build over its live site — silently, because
# every output resolves fine.
#
#   CORE_STACK=b-VocCoreStack API_STACK=b-VocApiStack npm run deploy:frontend
CORE_STACK="${CORE_STACK:-VocCoreStack}"
API_STACK="${API_STACK:-VocApiStack}"

echo "=== VoC Frontend Deployment ==="
echo ""

# Step 1: Fetch all outputs from CloudFormation stacks
echo "Step 1: Fetching configuration from CloudFormation ($CORE_STACK, $API_STACK)..."

CORE_OUTPUTS=$(aws cloudformation describe-stacks \
  --stack-name "$CORE_STACK" \
  --query 'Stacks[0].Outputs' \
  --output json 2>&1)

if [ $? -ne 0 ]; then
  echo "Error: Failed to fetch $CORE_STACK outputs"
  echo "$CORE_OUTPUTS"
  exit 1
fi

API_OUTPUTS=$(aws cloudformation describe-stacks \
  --stack-name "$API_STACK" \
  --query 'Stacks[0].Outputs' \
  --output json 2>&1)

if [ $? -ne 0 ]; then
  echo "Error: Failed to fetch $API_STACK outputs"
  echo "$API_OUTPUTS"
  exit 1
fi

# Extract values from JSON outputs
BUCKET_NAME=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="WebsiteBucketName") | .OutputValue')
DISTRIBUTION_ID=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="DistributionId") | .OutputValue')
COGNITO_USER_POOL_ID=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="UserPoolId") | .OutputValue')
COGNITO_CLIENT_ID=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="UserPoolClientId") | .OutputValue')
COGNITO_REGION=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="CognitoRegion") | .OutputValue // "us-west-2"')
IDENTITY_POOL_ID=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="IdentityPoolId") | .OutputValue')
# The hosted-UI host the MCP OAuth consent page may navigate to (empty: the SPA refuses that redirect).
HOSTED_UI_DOMAIN=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="UserPoolDomain") | .OutputValue // empty')
# The host lib/stacks/api-mcp-oauth.ts cognitoHostedUiHost builds (lib/utils/deploy-scripts.test.ts pins this pattern).
HOSTED_UI_HOST_PATTERN='^[a-z0-9-]+\.auth\.[a-z0-9-]+\.amazoncognito\.com$'
if ! [[ "$HOSTED_UI_DOMAIN" =~ $HOSTED_UI_HOST_PATTERN ]]; then
  echo "" >&2
  echo "WARNING: VocCoreStack output UserPoolDomain is ${HOSTED_UI_DOMAIN:-missing}, not a <prefix>.auth.<region>.amazoncognito.com host." >&2
  echo "WARNING: the MCP OAuth consent page will refuse every approval until VocCoreStack is redeployed (cdk deploy). Deploying the frontend anyway." >&2
  echo "" >&2
fi
API_ENDPOINT=$(echo "$API_OUTPUTS" | jq -r '.[] | select(.OutputKey=="ApiEndpoint") | .OutputValue')
# "true" when the AgentCore web search gateway is deployed (drives the UI toggles)
WEB_SEARCH_AVAILABLE=$(echo "$API_OUTPUTS" | jq -r '.[] | select(.OutputKey=="WebSearchAvailable") | .OutputValue // "false"')
# Only a deployment with -c emailFrom emits EmailAvailable (participant email). The board pool
# (boards and review links) exists on every deployment since 5.45.00; an older stack without it
# leaves the board block out of config.json. BoardSignInMode: email_otp (SES) or code.
EMAIL_AVAILABLE=$(echo "$API_OUTPUTS" | jq -r '.[] | select(.OutputKey=="EmailAvailable") | .OutputValue // "false"')
# "true" when the app user pool allows passkeys (5.65.00); an older stack has no output.
PASSKEY_AVAILABLE=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="PasskeyAvailable") | .OutputValue // "false"')
# "true" on a deployment with the engineering agents (on by default; "false" under -c engineeringAgents=false;
# VocApiStack's EngineeringAvailable).
ENGINEERING_AVAILABLE=$(echo "$API_OUTPUTS" | jq -r '.[] | select(.OutputKey=="EngineeringAvailable") | .OutputValue // "false"')
# "true" on a deployment with the workspace hard delete (on by default; "false" under -c workspaceHardDelete=false;
# VocApiStack's WorkspaceDeleteAvailable).
WORKSPACE_DELETE_AVAILABLE=$(echo "$API_OUTPUTS" | jq -r '.[] | select(.OutputKey=="WorkspaceDeleteAvailable") | .OutputValue // "false"')
# "true" on a deployment with the voice personas (on by default in the voice Regions; "false" elsewhere or under
# -c voicePersonas=false; VocApiStack's VoiceAvailable).
VOICE_AVAILABLE=$(echo "$API_OUTPUTS" | jq -r '.[] | select(.OutputKey=="VoiceAvailable") | .OutputValue // "false"')
# "true" only with the projects' switch on (-c workspacesNative, detected when unset: on for a new deployment, off for
# an existing one; VocApiStack's ProjectsPerWorkspace).
PROJECTS_PER_WORKSPACE=$(echo "$API_OUTPUTS" | jq -r '.[] | select(.OutputKey=="ProjectsPerWorkspace") | .OutputValue // "false"')
# "false" only where review pages cannot be read with Amazon Bedrock web search (-c inferenceScope=eu, or no plugin
# reads with it; VocApiStack's BedrockWebSearchAvailable, declared only then): a missing output is "true".
BEDROCK_WEB_SEARCH_AVAILABLE=$(echo "$API_OUTPUTS" | jq -r '.[] | select(.OutputKey=="BedrockWebSearchAvailable") | .OutputValue // "true"')
BOARD_USER_POOL_ID=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="BoardUserPoolId") | .OutputValue // empty')
BOARD_CLIENT_ID=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="BoardUserPoolClientId") | .OutputValue // empty')
BOARD_SIGN_IN=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="BoardSignInMode") | .OutputValue // "email_otp"')
# "true" only with -c boardSelfSignUp=true (7.09.00); a stack from before has no output and kept self sign-up on.
BOARD_SELF_SIGN_UP=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="BoardSelfSignUp") | .OutputValue // "true"')
# The AppSync Events hosts for push notifications (docs/realtime.md, 6.04.00: VocCoreStack's Event API); an
# older stack has none, and the SPA then polls exactly as before.
REALTIME_HTTP_DNS=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="RealtimeHttpDns") | .OutputValue // empty')
REALTIME_DNS=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="RealtimeDns") | .OutputValue // empty')

# Validate required values
if [ -z "$BUCKET_NAME" ] || [ "$BUCKET_NAME" = "null" ]; then
  echo "Error: Could not fetch bucket name from $CORE_STACK"
  exit 1
fi

if [ -z "$DISTRIBUTION_ID" ] || [ "$DISTRIBUTION_ID" = "null" ]; then
  echo "Error: Could not fetch distribution ID from $CORE_STACK"
  exit 1
fi

if [ -z "$API_ENDPOINT" ] || [ "$API_ENDPOINT" = "null" ]; then
  echo "Error: Could not fetch API endpoint from $API_STACK"
  exit 1
fi

# TRANSITIONAL (5.64.00): an empty value would break a cached pre-5.64 page just like a missing key.
if [ -z "$IDENTITY_POOL_ID" ] || [ "$IDENTITY_POOL_ID" = "null" ]; then
  echo "Error: Could not fetch IdentityPoolId from $CORE_STACK"
  exit 1
fi

echo "  Bucket: $BUCKET_NAME"
echo "  Distribution: $DISTRIBUTION_ID"
echo "  API Endpoint: $API_ENDPOINT"
echo "  Cognito Pool: $COGNITO_USER_POOL_ID"
echo "  Cognito Client: $COGNITO_CLIENT_ID"
echo "  Cognito Region: $COGNITO_REGION"
echo "  Identity Pool: $IDENTITY_POOL_ID"
echo "  Email: $EMAIL_AVAILABLE"
echo "  Engineering: $ENGINEERING_AVAILABLE"
echo "  Workspace delete: $WORKSPACE_DELETE_AVAILABLE"
echo "  Board Pool: ${BOARD_USER_POOL_ID:-none}"
echo "  Realtime: ${REALTIME_DNS:-none}"

# Step 2: Build the frontend
echo ""
echo "Step 2: Building frontend..."
npm run build

# Step 3: Generate runtime config.json
echo ""
echo "Step 3: Generating runtime config.json..."

# cognito.identityPoolId is TRANSITIONAL (5.64.00): the SPA ignores it, but a cached pre-5.64 bundle
# still requires it. It goes with the identity pool (lib/utils/deploy-scripts.test.ts).
# Use jq to properly escape values and generate valid JSON. The same shape the
# CDK deploy writes (VocApiStack runtimeConfig) and RuntimeConfigSchema reads
# (frontend/src/runtimeConfig.ts); lib/utils/deploy-scripts.test.ts pins the three.
jq -n \
  --arg apiEndpoint "$API_ENDPOINT" \
  --arg userPoolId "$COGNITO_USER_POOL_ID" \
  --arg clientId "$COGNITO_CLIENT_ID" \
  --arg region "$COGNITO_REGION" \
  --arg identityPoolId "$IDENTITY_POOL_ID" \
  --arg hostedUiDomain "$HOSTED_UI_DOMAIN" \
  --argjson webSearch "$([ "$WEB_SEARCH_AVAILABLE" = "true" ] && echo true || echo false)" \
  --argjson email "$([ "$EMAIL_AVAILABLE" = "true" ] && echo true || echo false)" \
  --argjson passkey "$([ "$PASSKEY_AVAILABLE" = "true" ] && echo true || echo false)" \
  --argjson engineering "$([ "$ENGINEERING_AVAILABLE" = "true" ] && echo true || echo false)" \
  --argjson workspaceDelete "$([ "$WORKSPACE_DELETE_AVAILABLE" = "true" ] && echo true || echo false)" \
  --argjson voice "$([ "$VOICE_AVAILABLE" = "true" ] && echo true || echo false)" \
  --argjson projectsPerWorkspace "$([ "$PROJECTS_PER_WORKSPACE" = "true" ] && echo true || echo false)" \
  --argjson bedrockWebSearch "$([ "$BEDROCK_WEB_SEARCH_AVAILABLE" = "false" ] && echo false || echo true)" \
  --arg boardUserPoolId "$BOARD_USER_POOL_ID" \
  --arg boardClientId "$BOARD_CLIENT_ID" \
  --arg boardSignIn "$BOARD_SIGN_IN" \
  --argjson boardSelfSignUp "$([ "$BOARD_SELF_SIGN_UP" = "true" ] && echo true || echo false)" \
  --arg realtimeHttpDns "$REALTIME_HTTP_DNS" \
  --arg realtimeDns "$REALTIME_DNS" \
  '{
    apiEndpoint: $apiEndpoint,
    cognito: {
      userPoolId: $userPoolId,
      clientId: $clientId,
      region: $region,
      identityPoolId: $identityPoolId,
      hostedUiDomain: $hostedUiDomain
    },
    features: {
      webSearch: $webSearch,
      email: $email,
      passkey: $passkey,
      engineering: $engineering,
      workspaceDelete: $workspaceDelete,
      voice: $voice,
      projectsPerWorkspace: $projectsPerWorkspace,
      bedrockWebSearch: $bedrockWebSearch
    }
  } + (if $boardUserPoolId != "" and $boardClientId != "" then {
    board: {
      userPoolId: $boardUserPoolId,
      clientId: $boardClientId,
      signIn: $boardSignIn,
      selfSignUp: $boardSelfSignUp
    }
  } else {} end) + (if $realtimeHttpDns != "" and $realtimeDns != "" then {
    realtime: {
      httpDns: $realtimeHttpDns,
      realtimeDns: $realtimeDns
    }
  } else {} end)' > dist/config.json

echo "  ✓ config.json generated with CloudFormation values"

# Step 4: Sync to S3
#
# Cache-Control is split by mutability (issue #188): Vite's /assets/* are
# content-hashed, so they can cache forever — but everything with a STABLE
# name (index.html, config.json, locales/**, manifests) must revalidate on
# every load. Without this, browsers heuristically cache the old locale
# JSONs across deploys and the new JS bundle renders raw i18n keys
# (nav.home, home.title, ...) until a hard refresh. CloudFront invalidation
# can't fix that: the staleness lives in the browser cache.
#
# Metadata note: sync only sets Cache-Control on objects it uploads. That
# is sufficient because `npm run build` regenerates dist/ with fresh
# mtimes, so every file uploads (and gets metadata) on each deploy —
# including the first deploy after this change on buckets that predate it.
# Don't add --size-only: it would skip unchanged-content files and leave
# their old metadata in place.
echo ""
echo "Step 4: Syncing to S3..."
# Hashed, immutable assets: cache for a year. Deliberately NO --delete:
# visitors whose browsers cached the previous index.html (which nothing
# revalidates until they pick up this fix) still reference the previous
# deploy's chunks — deleting them would turn a stale-but-working page into
# 404s. Old hashed chunks are harmless and pennies to keep.
aws s3 sync dist/assets/ "s3://${BUCKET_NAME}/assets" \
  --cache-control 'public,max-age=31536000,immutable'
# Everything else (stable names): always revalidate. ETags make this cheap
# (304s), and no visitor ever holds a stale config/locale/index again.
# --exclude also shields assets/* from this pass's --delete.
# widget/feedback-widget.js (the public script embed customers' pages load,
# docs/feedback-forms.md) goes in this pass: a stable name, replaced in place.
# Its viewers' Cache-Control comes from the /widget/* response headers policy
# (lib/stacks/core-cdn.ts), not from this metadata.
aws s3 sync dist/ "s3://${BUCKET_NAME}" --delete \
  --exclude 'assets/*' \
  --cache-control 'no-cache'

# Step 5: Invalidate CloudFront cache
echo ""
echo "Step 5: Invalidating CloudFront cache..."
aws cloudfront create-invalidation --distribution-id "$DISTRIBUTION_ID" --paths '/*' > /dev/null

echo ""
echo "=== Deployment Complete ==="

# Display the website URL
WEBSITE_URL=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey | contains("WebsiteURL")) | .OutputValue // empty')

if [ -z "$WEBSITE_URL" ]; then
  DOMAIN=$(echo "$CORE_OUTPUTS" | jq -r '.[] | select(.OutputKey=="DistributionDomainName") | .OutputValue')
  WEBSITE_URL="https://${DOMAIN}"
fi

echo "Website URL: $WEBSITE_URL"

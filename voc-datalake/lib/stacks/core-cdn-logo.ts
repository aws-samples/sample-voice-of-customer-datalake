/**
 * The uploaded company logo's signed-only CDN paths (main's 7.02.00, restored in 8.00.00 with a workspace's own), so
 * the invitation email (lambda/auth/user_messages.py) can show it: Cognito's 20,000-character message cap rules out
 * an inline image, and a presigned S3 URL dies with the trigger's session credentials. Built by core-cdn.ts on the
 * SPA distribution, signed like the avatars (the same trusted key group and cache policy).
 */
import type * as cloudfront from 'aws-cdk-lib/aws-cloudfront';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** An uploaded logo's object key after its scope's prefix: `logo_<12 characters>.<any extension>`. */
const LOGO_TAIL = 'company-context/design/logo_????????????.*';

/**
 * The CDN path of the deployment's uploaded company logo. It matches the shape of an upload's key,
 * `company-context/design/logo_<12 characters>.<any extension>` (shared/company_logo.py `_UPLOADED_LOGO_TAIL`), so a
 * design reference's `logo_preview_*` image is never served. The exact rule (12 hex, png/jpg/webp) is the signer's
 * (lambda/auth/logo_signing.py UPLOADED_LOGO_KEY): only such a key is ever signed.
 */
export const COMPANY_LOGO_PATH_PATTERN = `/${LOGO_TAIL}`;

/**
 * A workspace's uploaded logo (`ws/{ws}/company-context/design/logo_…`, the path mapping 1:1 to the key), one
 * workspace id per pattern (`ws_` and its 26 `?`), never `/ws/*`. The signer signs only the invited workspace's own
 * key (TENETS.md D8).
 */
export const WORKSPACE_COMPANY_LOGO_PATH_PATTERN = `/ws/${WORKSPACE_ID_PATTERN}/${LOGO_TAIL}`;

/** Adds both logo paths to `distribution`, from `origin` (the raw data bucket), signed as `signedBehavior`. */
export function addCompanyLogoBehaviors(distribution: cloudfront.Distribution, origin: cloudfront.IOrigin,
  signedBehavior: cloudfront.AddBehaviorOptions): void {
  // Each upload has a new key, so the shared cache policy (no in-place overwrite) holds.
  for (const pattern of [COMPANY_LOGO_PATH_PATTERN, WORKSPACE_COMPANY_LOGO_PATH_PATTERN]) {
    distribution.addBehavior(pattern, origin, signedBehavior);
  }
}

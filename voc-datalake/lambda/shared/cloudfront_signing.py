"""
CloudFront signed-URL minting for the private `/avatars/*` and `/prototypes/*`
cache behaviors (issue #229).

Those two paths live on the SPA's CloudFront distribution, which has to stay
publicly reachable to serve the login page, so they used to be world-readable:
Cognito is enforced at API Gateway, never at the CDN. They are now restricted
by a CloudFront trusted key group, and this module mints the short-lived signed
URLs that the already-authenticated API hands back to the browser.

WHY SIGNED URLS AND NOT SIGNED COOKIES
`<img src>` and `<iframe src>` cannot carry an Authorization header, so the
choice was cookies or URLs. Cookies looked cheaper until the delivery problem:
`cloudfront.net` and `execute-api.<region>.amazonaws.com` are both entries on
the Public Suffix List, so an API Gateway response has NO `Domain=` value that
can set a cookie for the distribution's host. Signed URLs sidestep that
entirely, need no cookie lifecycle in the SPA, and — because the
CachingOptimized policy keeps query strings out of the cache key — do not
fragment the edge cache per viewer.

WHY RSA-SHA1
CloudFront's signature format requires it. That rules out `kms:Sign`, whose RSA
options are SHA-256/384/512 only, hence the local private key plus
`cryptography` rather than a KMS-held key.

FAILS CLOSED. With signing unconfigured or broken, callers get None and the
frontend degrades (avatars fall back to a gradient). Returning an UNSIGNED URL
instead would silently restore the very hole this closes, so it is never done —
including in local/mock development, which has no CloudFront at all.

TWO COUPLINGS WORTH KNOWING
- A signed URL is a bearer credential for its TTL, and the distribution runs with
  `enableLogging: true`, so `Signature`/`Key-Pair-Id` land in the access-logs
  bucket's `cs-uri-query` field. That bucket is private (OAC, all four
  public-access blocks) and the exposure is bounded by the TTL, but anyone with
  read access to those logs can replay a URL until it expires. Shortening
  CDN_SIGNED_URL_TTL_SECONDS shrinks that window.
- The frontend never refreshes a URL on expiry (prototypes aside, which re-sign
  ahead of it, components/usePrototypeLinkRefresh.ts). It does not need to only
  because every query that carries these URLs leaves its cache unused before
  they expire (its family's `gcTime`, frontend/src/api/queryPolicies.ts: avatars
  ride `standard`'s 5 min) and a view kept open refetches on focus, against the
  TTL (1h; a workspace's object 15 min, shared/scoped_keys.py
  WORKSPACE_LINK_SECONDS; each rounded down to a 5-minute window since 8.00.00,
  ``stable_expiry``, so at least 55 and 10 min). If the TTL drops below a carrying family's gcTime, or
  that family stops refetching on focus, stale 403s become reachable, and the
  old 403->200 laundering that used to hide them is deliberately gone.
"""
import json
import os
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from urllib.parse import urlsplit

from botocore.signers import CloudFrontSigner
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from shared.aws import get_ssm_client
from shared.logging import logger
from shared.scoped_keys import link_seconds

# Env is read inside the accessors below, not captured at import time, so tests
# can set it with monkeypatch without reimporting the module (same reason
# shared/avatar.py reads AVATARS_CDN_URL inside get_avatar_cdn_url).

# Matched to the Cognito token lifetime: a signed URL should not outlive the
# session that asked for it. Long enough that a page left open keeps working,
# short enough that a leaked or logged URL stops working soon.
FALLBACK_TTL_SECONDS = 3600

# 8.00.00: signed expiries are rounded down to a multiple of this, so a URL is identical for this long and the
# browser's image cache works (before, every API read signed a new URL: 196 requests, 196 URLs for 18 avatars). It
# stays well under a workspace link's 15 minutes, so such a link still lasts at least 10 minutes, twice the longest
# gcTime of a family that carries one (frontend src/api/queryPolicies.ts).
STABLE_WINDOW_SECONDS = 5 * 60
# Below this TTL the expiry is exact (three windows: a rounded link always keeps two thirds of its TTL).
MIN_ROUNDED_TTL_SECONDS = 3 * STABLE_WINDOW_SECONDS


def _signing_parameter() -> str:
    """The SSM SecureString holding {"privateKeyPem": ..., "publicKeyPem": ...}
    (``/[<prefix>-]voc/cdn/signing-key``, 8.00.00; a Secrets Manager secret
    before), written at deploy time by the cdn_signing_keys custom resource
    (lib/utils/deployment-parameters.ts ``CDN_SIGNING_PARAMETER_ENV``)."""
    return os.environ.get('CDN_SIGNING_PARAMETER', '')


def _signing_key_pair_id() -> str:
    """CloudFront public key id — the `Key-Pair-Id` query parameter, NOT the KMS
    or IAM notion of a key id."""
    return os.environ.get('CDN_SIGNING_KEY_PAIR_ID', '')


def _default_ttl_seconds() -> int:
    try:
        ttl = int(os.environ['CDN_SIGNED_URL_TTL_SECONDS'])
    except (KeyError, ValueError):
        return FALLBACK_TTL_SECONDS
    # A non-positive TTL would mint URLs that are already expired, which looks
    # exactly like a broken key. Treat it as misconfiguration and fall back.
    return ttl if ttl > 0 else FALLBACK_TTL_SECONDS


def stable_expiry(now: datetime, seconds: int) -> datetime:
    """When a URL signed at ``now`` for ``seconds`` expires: ``now + seconds`` rounded DOWN to a multiple of
    ``STABLE_WINDOW_SECONDS`` (8.00.00), so every read inside one window signs the SAME URL and the browser reuses
    its cached image instead of fetching it again under a new query string. Rounding down never lengthens a link
    (a workspace's still lasts at most WORKSPACE_LINK_SECONDS); it lasts between ``seconds - STABLE_WINDOW_SECONDS``
    and ``seconds``. A TTL under ``MIN_ROUNDED_TTL_SECONDS`` keeps its exact expiry (the window would eat most of it).
    """
    exact = now + timedelta(seconds=seconds)
    if seconds < MIN_ROUNDED_TTL_SECONDS:
        return exact
    return exact - timedelta(seconds=exact.timestamp() % STABLE_WINDOW_SECONDS)


def is_configured() -> bool:
    """True when this Lambda has everything it needs to sign."""
    return bool(_signing_parameter() and _signing_key_pair_id())


@lru_cache
def _load_private_key():
    """Parse the signing key once per container.

    Cached because the read is a network call and the parse pure CPU on every
    avatar in a project payload; the key pair never changes for the life of a
    container. A failure raises (not cached: lru_cache keeps no exception), for
    ``sign_url`` to log and answer None; the next URL tries again.
    """
    raw = get_ssm_client().get_parameter(Name=_signing_parameter(), WithDecryption=True)['Parameter']['Value']
    stored = json.loads(raw)
    private_key_pem = stored.get('privateKeyPem') if isinstance(stored, dict) else None
    if not isinstance(private_key_pem, str) or not private_key_pem:
        raise ValueError('signing parameter has no privateKeyPem')
    return serialization.load_pem_private_key(private_key_pem.encode('utf-8'), password=None)


@lru_cache
def _signer() -> CloudFrontSigner:
    private_key = _load_private_key()
    # CloudFront signatures are RSA-SHA1 only (see the module docstring), so a
    # key of any other type can never produce a valid signature.
    if not isinstance(private_key, rsa.RSAPrivateKey):
        raise TypeError(
            f'CloudFront signing key must be RSA, got {type(private_key).__name__}'
        )

    def rsa_signer(message: bytes) -> bytes:
        return private_key.sign(message, padding.PKCS1v15(), hashes.SHA1())

    return CloudFrontSigner(_signing_key_pair_id(), rsa_signer)


def sign_url(url: str, ttl_seconds: int | None = None) -> str | None:
    """Return `url` with a CloudFront signature appended, or None.

    None means "do not hand this URL to a browser": either signing is not
    configured or the key could not be loaded. Callers treat that as "no
    asset", never as "use the bare URL".

    Args:
        url: Absolute https URL on the distribution, e.g.
            https://d111.cloudfront.net/avatars/persona_1.jpeg
        ttl_seconds: Validity window; defaults to CDN_SIGNED_URL_TTL_SECONDS,
            falling back to FALLBACK_TTL_SECONDS. A workspace's object
            (a path under /ws/) gets at most shared/scoped_keys.py
            WORKSPACE_LINK_SECONDS (7.615.00).

    Returns:
        Signed URL, or None if it could not be signed.
    """
    if not url:
        return None
    if not is_configured():
        logger.error(
            'CloudFront URL signing is not configured; refusing to return an '
            'unsigned URL for a private CDN path',
            extra={
                'has_parameter': bool(_signing_parameter()),
                'has_key_pair_id': bool(_signing_key_pair_id()),
            },
        )
        return None

    seconds = ttl_seconds if ttl_seconds is not None else _default_ttl_seconds()
    # A workspace's object (its path ``/ws/{ws}/...``, as its key) is signed for at most WORKSPACE_LINK_SECONDS.
    expires_at = stable_expiry(datetime.now(UTC), link_seconds(urlsplit(url).path.lstrip('/'), seconds))
    try:
        return _signer().generate_presigned_url(url, date_less_than=expires_at)
    except Exception as e:
        # Deliberately broad. The failure modes span botocore errors, a
        # malformed PEM, and crypto backend errors, and the correct response to
        # all of them is identical: log it and return None. Narrowing this risks
        # an uncaught type escaping and failing the whole project request over
        # one unsignable avatar — and the one thing we must never do on the
        # error path is fall through to the unsigned URL.
        logger.exception(f'Failed to sign CloudFront URL: {e}')
        return None

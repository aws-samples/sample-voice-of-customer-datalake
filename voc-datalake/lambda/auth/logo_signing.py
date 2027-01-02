"""A CloudFront-signed URL for the uploaded company logo, for the invitation email (auth/user_messages.py).

The logo is private (signed-only CDN paths ``/company-context/design/logo_<12>.<ext>`` for the deployment's and
``/ws/{ws}/company-context/design/logo_<12>.<ext>`` for a workspace's, lib/stacks/core-cdn.ts
COMPANY_LOGO_PATH_PATTERN and WORKSPACE_COMPANY_LOGO_PATH_PATTERN). An email cannot carry an Authorization header,
Cognito caps the message at 20,000 characters (no inline image), and an S3 presigned URL minted here would die with
this function's session credentials within hours. A CloudFront signature, made with the distribution's own key pair
(the same one shared/cloudfront_signing.py uses for avatars and prototypes), can last as long as the invitation:
``TEMP_PASSWORD_DAYS``.

The signature is a bearer credential for that window: anyone holding the email can fetch the logo, and
nothing else, until it expires.

Only a key of the invitation's own scope is signed (TENETS.md D8): the deployment's for an invitation outside a
workspace, ``ws/{ws}/`` of the invited workspace for one inside it, never another workspace's.

FAILS CLOSED, and never raises: unconfigured signing, an unreadable parameter, a key that is not RSA, or no
``cryptography`` (the signing-deps layer) all mean None, and the email is sent without a logo. An unsigned
URL is never returned: the CDN path refuses it anyway.

The key pair is the SSM SecureString ``CDN_SIGNING_PARAMETER`` (``/[<prefix>-]voc/cdn/signing-key``, 8.00.00;
lib/stacks/core-cdn-signing.ts), read decrypted once per container.

Self-contained (stdlib + boto3 + the layer's cryptography, imported lazily) so the trigger bundle stays
two files; it does not import shared/cloudfront_signing.py, which pulls in Powertools.
"""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlsplit

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from botocore.signers import CloudFrontSigner

logger = logging.getLogger(__name__)

#: Every AWS call of the message trigger (this module and auth/user_messages.py): short enough that the two
#: settings reads and the parameter read stay well inside Cognito's 5 s CustomMessage budget, so a slow dependency
#: costs the brand, colour or logo, never the invitation.
AWS_CONNECT_TIMEOUT_SECONDS = 0.5
AWS_READ_TIMEOUT_SECONDS = 1
AWS_MAX_RETRIES = 1  # botocore `max_attempts`: retries, so 2 attempts in all (its `total_max_attempts`)
AWS_CALL_CONFIG = Config(connect_timeout=AWS_CONNECT_TIMEOUT_SECONDS, read_timeout=AWS_READ_TIMEOUT_SECONDS,
                         retries={'max_attempts': AWS_MAX_RETRIES, 'mode': 'standard'})

#: A workspace id (shared/review_share_audience.py WORKSPACE_ID_RE): `ws_` and a 26-character ULID.
WORKSPACE_ID = re.compile(r'ws_[0-7][0-9A-HJKMNP-TV-Z]{25}')
#: An uploaded logo's key after its scope's prefix (shared/company_logo.py `_UPLOADED_LOGO_TAIL`, the CDN pattern).
_UPLOADED_LOGO_TAIL = r'company-context/design/logo_[0-9a-f]{12}\.(?:png|jpg|webp)'
#: The deployment's uploaded logo key, exactly.
UPLOADED_LOGO_KEY = re.compile(_UPLOADED_LOGO_TAIL)


def is_uploaded_logo_key(value: Any, workspace_id: str | None = None) -> bool:
    """Whether ``value`` is an uploaded logo's key of the scope: the deployment's (``workspace_id`` None) or
    ``ws/{workspace_id}/``'s. Never another scope's key."""
    if not isinstance(value, str):
        return False
    if workspace_id is None:
        return UPLOADED_LOGO_KEY.fullmatch(value) is not None
    if not WORKSPACE_ID.fullmatch(workspace_id):
        return False
    return re.fullmatch(re.escape(f'ws/{workspace_id}/') + _UPLOADED_LOGO_TAIL, value) is not None


_signer_cache: list = []  # the built signer, once: a FAILURE is not cached, so a transient error is retried
_ssm = None


def _ssm_client():
    """One SSM client per container, built on first use (like user_messages._aggregates_table)."""
    global _ssm
    if _ssm is None:
        _ssm = boto3.client('ssm', config=AWS_CALL_CONFIG)
    return _ssm


def _rsa_signer():
    """``message -> RSA-SHA1 signature`` with the CDN signing key, or None when it cannot be built now."""
    if _signer_cache:
        return _signer_cache[0]
    signer = _build_rsa_signer()
    if signer is not None:
        _signer_cache.append(signer)
    return signer


def _private_key_pem(parameter: str) -> str:
    """The key pair parameter's private half (KeyError/TypeError/ValueError when it holds none)."""
    raw = _ssm_client().get_parameter(Name=parameter, WithDecryption=True)['Parameter']['Value']
    stored = json.loads(raw)
    pem = stored['privateKeyPem']
    if not isinstance(pem, str) or not pem:
        raise ValueError('signing parameter has no privateKeyPem')
    return pem


def _build_rsa_signer():
    # Both always set by the stack (core-auth.ts); a missing one fails closed like any other gap.
    parameter = os.environ.get('CDN_SIGNING_PARAMETER', '')
    key_pair_id = os.environ.get('CDN_SIGNING_KEY_PAIR_ID', '')
    if not (parameter and key_pair_id):
        return None
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding, rsa
    except ImportError:
        logger.warning('Logo signing unavailable: cryptography is not installed (signing-deps layer)')
        return None
    try:
        key = serialization.load_pem_private_key(_private_key_pem(parameter).encode('utf-8'), password=None)
    except (BotoCoreError, ClientError, KeyError, TypeError, ValueError) as error:
        logger.warning('Logo signing unavailable: %s', type(error).__name__)
        return None
    if not isinstance(key, rsa.RSAPrivateKey):
        logger.warning('Logo signing unavailable: the CDN signing key is not RSA')
        return None
    return lambda message: key.sign(message, padding.PKCS1v15(), hashes.SHA1())  # noqa: S303 - CloudFront's format


def _plain_https_host(site_url: Any) -> str | None:
    """The host of ``site_url`` when it is a plain https origin (no credentials, no port), else None.

    Never raises: ``.port`` raises ValueError on a port it cannot parse, and urlsplit does on a malformed IPv6
    host; a bad setting costs only the logo.
    """
    try:
        site = urlsplit(site_url)
        if site.scheme != 'https' or not site.hostname or site.username or site.port is not None:
            return None
    except (TypeError, ValueError):
        return None
    return site.hostname


def signed_logo_url(key: Any, site_url: str, valid_days: int, *, workspace_id: str | None = None,
                    now: datetime | None = None) -> str | None:
    """The logo at ``site_url`` + ``/`` + ``key``, signed until ``valid_days`` from ``now``; None when it cannot be,
    or when ``key`` is not an uploaded logo of the scope (``workspace_id``, or the deployment's)."""
    if not is_uploaded_logo_key(key, workspace_id) or valid_days <= 0:
        return None
    host = _plain_https_host(site_url)
    if host is None:
        return None
    signer = _rsa_signer()
    if signer is None:
        return None
    expires = (now or datetime.now(UTC)) + timedelta(days=valid_days)
    url = f'https://{host}/{key}'  # never a path, query or fragment of the setting
    try:
        return CloudFrontSigner(os.environ['CDN_SIGNING_KEY_PAIR_ID'], signer).generate_presigned_url(
            url, date_less_than=expires)
    except Exception as error:  # noqa: BLE001 - any signing failure costs the logo, never the invitation
        logger.warning('Logo signing failed: %s', type(error).__name__)
        return None

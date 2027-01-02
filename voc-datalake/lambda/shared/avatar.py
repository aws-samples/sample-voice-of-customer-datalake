"""
Shared avatar generation utilities for persona avatars.
Uses Claude to generate image prompts, then the Bedrock image model configured
in avatar-generation.json ("image_model") to create the images.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from typing import TYPE_CHECKING, Final, NamedTuple
from urllib.parse import urlsplit

import boto3
from botocore.exceptions import ClientError

from shared.avatar_failure import (
    CONTENT_FILTERED,
    DISABLED,
    ERROR,
    NOT_CONFIGURED,
    AvatarFailure,
    avatar_failure,
    aws_error_message,
    failure_from_exception,
    log_avatar_failure,
)
from shared.avatar_thumbnail import is_thumbnail_of, make_thumbnail, thumbnail_key
from shared.logging import logger, tracer
from shared.prompts import format_prompt, get_avatar_prompt_config
from shared.s3_versions import delete_every_version
from shared.scoped_keys import scoped_object_key
from shared.usage_meter import log_image_usage
from shared.ws_repo import has_plain_segments

if TYPE_CHECKING:
    from mypy_boto3_bedrock_runtime import BedrockRuntimeClient

    from shared.ws_repo import WorkspaceScope

# `shared.cloudfront_signing` (and through it `cryptography`) is imported LAZILY
# inside get_avatar_cdn_url — the only function here that signs. The rest of this
# module is the avatar WRITER path (generate_persona_avatar), used by the
# persona-generator and persona-importer jobs, which never mint a URL. Keeping
# the import here would make those jobs fail at cold start over a dependency they
# do not use. Same reasoning as shared/prototypes.py.


# The image model, its region and aspect ratio live in ONE place: the "image_model"
# block of avatar-generation.json (bundled with this code, so every key is always
# there), kept in lockstep with lib/utils/model-allowlist.ts (which builds the IAM
# grant) by test_avatar_image_model_lockstep.py.
#
# The region is deliberately NOT the platform's us-east-1: no active
# text-to-image model is offered there (Nova Canvas was the only one and went
# legacy), so this calls us-west-2 cross-region. See model-allowlist.ts.
#
# The output format an unsupported configured value is coerced to. JPEG, not PNG: the model emits 1536x1536 and these render at 32-128 CSS px
# (w-8 in chat bubbles, up to max-w-[128px] for the large variant, 80px in the
# PDF export). Measured on the same seed/prompt: PNG 2,677,833 bytes vs JPEG
# 401,603 — 6.7x smaller for photographic content that is downscaled anyway.
# Lossless compression of a photo is the wrong trade here. ('webp' is rejected
# by the model as an invalid output_format.)
DEFAULT_OUTPUT_FORMAT = 'jpeg'

# Stability's seed field is a 32-bit unsigned range, and it treats 0 as "pick a
# random seed" — so a derived seed must never land on 0 or that one hash bucket
# silently loses determinism.
_MAX_SEED = 4294967294

# Formats the model accepts for output_format. 'webp' is rejected by Bedrock
# ("not a valid"), so an unknown value is coerced to the default rather than
# failing generation at invoke time.
_SUPPORTED_OUTPUT_FORMATS = frozenset({'png', 'jpeg'})

# Extensions a persona's avatar may have been written under previously. The key
# embeds the format, so changing output_format would otherwise leave the old
# object orphaned forever.
_HISTORICAL_EXTENSIONS = ('png', 'jpeg', 'jpg', 'webp')

# AI surface (shared/model_config.py) the avatar image-PROMPT writer resolves its
# text model through. 'utility' is the picker's bucket for small helper calls; the
# persona text itself runs on 'documents'.
AVATAR_PROMPT_SURFACE = 'utility'

# S3 user-metadata key recording which project an avatar object belongs to.
#
# The key space `avatars/{persona_id}/{digest}.{ext}` (legacy: the flat
# `avatars/{persona_id}.{ext}`) carries no project component — the only one a
# project owns without one — and persona ids are not globally unique:
# persona generation and the persona importer both mint `persona_{YYYYMMDDHHMMSS}`
# with no project part and no randomness, so two personas created in the same
# second in DIFFERENT projects name one object. Ownership therefore cannot be
# inferred from the key; a project delete that assumed it could would remove a
# live avatar from a project nobody deleted. Recorded at write time instead (the
# only moment the owner is known for certain). boto3 hands user metadata back
# under this exact key, so writer and reader share the constant. Ported from
# PR #407 (perrozzi).
AVATAR_OWNER_METADATA_KEY = 'project-id'

# Region-pinned image-model clients, cached for the life of the execution
# environment (one per region, since the region is config-driven). Building a
# boto3 client costs a botocore session + endpoint resolution, and the persona
# generator used to pay that per persona — with the avatar loop now concurrent,
# several threads would also build clients simultaneously. boto3 clients are
# thread-safe to USE but creating them is not, hence the lock.
_image_model_clients: dict[str, BedrockRuntimeClient] = {}
_image_model_clients_lock = threading.Lock()


# Connection pool for the shared image-model client. Caching the client turned it from
# "one per persona" into "one shared by every avatar thread", and botocore's default pool
# is 10 — exactly the fan-out ceiling, i.e. zero headroom. urllib3 builds that pool with
# block=False, so a connection over the limit is served by a throwaway socket plus a
# "Connection pool is full" warning rather than by queueing: the degradation is silent and
# no test would catch it. Sized above the ceiling so the pool is never the binding limit.
#
# Kept as a literal here rather than importing shared.api because this module keeps a
# deliberately narrow import graph (see the lazy imports below, and the guard test that
# importing it must not pull in `cryptography`). A lockstep test pins it to
# MAX_PERSONAS_PER_GENERATION so the two cannot drift.
IMAGE_CLIENT_POOL_CONNECTIONS = 16

# Retries: botocore's default is the `legacy` mode, which does not back off on
# throttling. A 10-wide fan-out against on-demand image-model quota makes
# ThrottlingException the expected failure, and `standard` is what turns it into a retry
# instead of an avatar that silently comes back empty. The calls in all, the first one included
# (`total_max_attempts`; `max_attempts` counts only the retries: 4 calls, 7.628.00).
IMAGE_CLIENT_MAX_ATTEMPTS = 3
IMAGE_CLIENT_READ_TIMEOUT = 120
IMAGE_CLIENT_CONNECT_TIMEOUT = 10

# The image model's own answers worth another try (7.627.00): its 424 when it failed on the request
# (ModelErrorException) and its 408 (ModelTimeoutException). The client's `standard` mode retries throttling, the 5xx
# and ModelNotReadyException (modeled retryable) itself, IMAGE_CLIENT_MAX_ATTEMPTS in all, but never these two, so one
# bad answer left the persona with only its initial. Each is tried IMAGE_MODEL_TRIES times in all, waiting the backoff
# between; only these, so no call is retried in both layers (7.628.00: up to 12 calls under throttling before).
TRANSIENT_IMAGE_ERRORS: Final = frozenset({'ModelErrorException', 'ModelTimeoutException'})
IMAGE_MODEL_TRIES: Final = 3
IMAGE_MODEL_BACKOFF_SECONDS: Final = (2.0, 4.0)
#: The wait between tries (``time.sleep``; bound here for the tests).
_sleep = time.sleep


def get_image_model_client(region: str) -> BedrockRuntimeClient:
    """Bedrock runtime client pinned to the image model's region, cached.

    Cached per region rather than globally because the region comes from
    avatar-generation.json, so a config change must not keep handing back a
    client for the old region.

    Configured explicitly rather than on botocore defaults: this one client now serves
    every avatar thread, so the connection pool and the retry mode are properties of the
    fan-out, not of a single call. See the constants above for why each value.
    """
    client = _image_model_clients.get(region)
    if client is None:
        with _image_model_clients_lock:
            client = _image_model_clients.get(region)
            if client is None:
                # Imported here, not at module scope, to keep this module's import graph
                # narrow — same reason shared.aws is imported inside the functions below.
                from botocore.config import Config
                logger.info(f"[PERSONA_AVATAR] Creating Bedrock client for {region} (image model region)")
                client = boto3.client(
                    'bedrock-runtime',
                    region_name=region,
                    config=Config(
                        max_pool_connections=IMAGE_CLIENT_POOL_CONNECTIONS,
                        retries={'mode': 'standard', 'total_max_attempts': IMAGE_CLIENT_MAX_ATTEMPTS},
                        read_timeout=IMAGE_CLIENT_READ_TIMEOUT,
                        connect_timeout=IMAGE_CLIENT_CONNECT_TIMEOUT,
                    ),
                )
                _image_model_clients[region] = client
    return client


def get_image_model_config() -> dict:
    """Resolve the avatar image model settings from the prompt config.

    Reads the "image_model" block of avatar-generation.json, the one source of
    these values (it is bundled with this code, so the keys are always there).
    """
    image_model = get_avatar_prompt_config()['image_model']
    output_format = image_model['output_format']
    if output_format not in _SUPPORTED_OUTPUT_FORMATS:
        # Validate here rather than discovering it as a Bedrock ValidationException
        # mid-generation: the format also names the S3 object, so a bad value would
        # produce a misleading key and ContentType before the call even failed.
        logger.warning(
            f"[PERSONA_AVATAR] Unsupported output_format {output_format!r}; "
            f"falling back to {DEFAULT_OUTPUT_FORMAT!r} "
            f"(supported: {sorted(_SUPPORTED_OUTPUT_FORMATS)})"
        )
        output_format = DEFAULT_OUTPUT_FORMAT
    return {
        'model_id': image_model['model_id'],
        'region': image_model['region'],
        'aspect_ratio': image_model['aspect_ratio'],
        'output_format': output_format,
    }


AVATAR_KEY_PREFIX = 'avatars/'
# Every avatar key is new per image (avatar_object_key), so an object never changes once written.
AVATAR_CACHE_CONTROL = 'public, max-age=31536000, immutable'

# Hex characters of the content digest in an avatar key: enough that two images of
# one persona never share a key, short enough to keep the URL readable.
AVATAR_DIGEST_CHARS = 24


def avatar_prefix(*, workspace: WorkspaceScope | None) -> str:
    """Where a scope's avatar objects live: ``avatars/`` for the deployment, ``ws/{ws}/avatars/`` in a workspace
    (shared/scoped_keys.py ``scoped_object_key``; docs/multi-workspace.md, the project plan, 3d and 3e)."""
    return scoped_object_key(workspace, AVATAR_KEY_PREFIX)


def avatar_object_key(persona_id: str, image_data: bytes, image_format: str, *,
                      workspace: WorkspaceScope | None) -> str:
    """The S3 key one generated image is stored under: new per image, never reused.

    Content-addressed (`avatars/{persona_id}/{sha256}.{ext}`; under ``ws/{ws}/`` in a workspace). The key used to be
    `avatars/{persona_id}.{ext}`, overwritten by every regeneration, while the
    object is served `immutable` for a year and the `/avatars/*` CloudFront cache
    key ignores the query string (so the signature does not bust it either): a
    regenerated avatar kept showing the OLD image until the edge copy expired. A
    new key per image makes the new URL a cache miss by construction, and the
    long-lived immutable caching becomes correct rather than harmful.
    """
    digest = hashlib.sha256(image_data).hexdigest()[:AVATAR_DIGEST_CHARS]
    return f'{avatar_prefix(workspace=workspace)}{persona_id}/{digest}.{image_format}'


def avatar_object_keys(persona_id: str, *, workspace: WorkspaceScope | None) -> tuple[str, ...]:
    """Every LEGACY flat key one persona's avatar may occupy (`avatars/{id}.{ext}`).

    The flat key embedded the image format, so a persona regenerated across an
    `output_format` change could have an object under more than one extension.
    Current images live under the persona's prefix instead; see
    ``persona_avatar_keys`` for the complete inventory. A caller deleting on behalf
    of a project must still check ownership (see AVATAR_OWNER_METADATA_KEY).
    A workspace has none: its avatars are all content-addressed (the flat keys predate it).
    """
    if workspace is not None:
        return ()
    return tuple(f'{AVATAR_KEY_PREFIX}{persona_id}.{extension}' for extension in _HISTORICAL_EXTENSIONS)


def persona_avatar_keys(s3_client, bucket: str, persona_id: str, *,
                        workspace: WorkspaceScope | None) -> list[str]:
    """Every key one persona's avatar may occupy: the legacy flat keys + its prefix (the workspace's when given).

    The flat keys are candidates (they may not exist — the owner HEAD answers
    that); the per-persona prefix is listed, so every image ever generated for the
    persona is found, however many regenerations ago. A listing failure raises: a
    sweep that silently saw nothing would leave the objects behind for good.
    """
    keys = list(avatar_object_keys(persona_id, workspace=workspace))
    paginator = s3_client.get_paginator('list_objects_v2')
    for page in paginator.paginate(Bucket=bucket, Prefix=f'{avatar_prefix(workspace=workspace)}{persona_id}/'):
        keys.extend(entry['Key'] for entry in page.get('Contents', []) if isinstance(entry.get('Key'), str))
    return keys


def avatar_key_from_uri(s3_uri: object, bucket: str, *, workspace: WorkspaceScope | None) -> str | None:
    """The key an `s3://{bucket}/avatars/...` URI names (``ws/{ws}/avatars/…`` in a workspace), or None for anything
    else: another bucket's, another scope's avatar, or a key that is not a plain path (``is_plain_key``), which could
    name another place than its prefix says (``ws/A/avatars/../../B/…``)."""
    prefix = f's3://{bucket}/{avatar_prefix(workspace=workspace)}'
    if not isinstance(s3_uri, str) or not s3_uri.startswith(prefix):
        return None
    key = s3_uri.removeprefix(f's3://{bucket}/')
    return key if is_plain_key(key) else None


#: Characters a stored avatar key never holds: an escape (``%2e%2e``), a Windows separator or a query, each of which a
#: reader of the key (S3, CloudFront, a browser) may read as something else.
_NOT_IN_A_KEY: Final = frozenset('%\\?')


def is_plain_key(key: str) -> bool:
    """Whether ``key`` names only what it reads: plain segments (shared/ws_repo.py ``has_plain_segments``: none empty,
    ``.`` or ``..``) and none of ``%``, ``\\`` or ``?``."""
    return has_plain_segments(key) and not _NOT_IN_A_KEY.intersection(key)


class AvatarOwner(NamedTuple):
    """What a HEAD of an avatar object says (``read_avatar_owner``): its stamped ``owner`` (None when it cannot be
    told), and whether the bucket ``refused`` the HEAD (403: the caller's role may not read the object, which is not
    the same as no object, so a deleting caller counts and logs it; since 3h-S4 part 2)."""

    owner: str | None
    refused: bool


#: The codes of a refused HEAD (a HEAD has no body, so S3 answers its status as the code).
_REFUSED_CODES: Final = frozenset({'403', 'AccessDenied', 'Forbidden'})


def _is_refusal(error: ClientError) -> bool:
    response = error.response or {}
    code = str(response.get('Error', {}).get('Code', ''))
    return code in _REFUSED_CODES or response.get('ResponseMetadata', {}).get('HTTPStatusCode') == 403


def read_avatar_owner(s3_client, bucket: str, key: str) -> AvatarOwner:
    """``avatar_object_owner``'s reading, and whether the HEAD was refused (``AvatarOwner``): the owner is None in the
    same three cases, a refusal among them, told apart only so a caller can say so."""
    try:
        response = s3_client.head_object(Bucket=bucket, Key=key)
    except ClientError as error:
        return AvatarOwner(None, _is_refusal(error))
    except Exception:  # noqa: BLE001 - absent or unreadable both mean "cannot tell"
        return AvatarOwner(None, False)
    metadata = response.get('Metadata') if isinstance(response, dict) else None
    if not isinstance(metadata, dict):
        return AvatarOwner(None, False)
    owner = metadata.get(AVATAR_OWNER_METADATA_KEY)
    return AvatarOwner(owner if isinstance(owner, str) and owner else None, False)


def avatar_object_owner(s3_client, bucket: str, key: str) -> str | None:
    """Which project this avatar object belongs to, or None if it cannot be told.

    None covers three cases a deleting caller must treat alike: the object does
    not exist, it predates the owner stamp, or the HEAD itself failed. Deleting on
    None would reintroduce the cross-project deletion this exists to prevent, so
    the safe reading leaves an ambiguous object alone.
    """
    return read_avatar_owner(s3_client, bucket, key).owner


def delete_superseded_avatars(
    s3_client, bucket: str, persona_id: str, *, keep: str, project_id: str | None,
    previous_key: str | None = None, workspace: WorkspaceScope | None,
) -> None:
    """Remove this persona's earlier avatar images once a new one is referenced.

    Called AFTER the persona row points at ``keep``, so a failure between upload
    and update can never leave the row naming a deleted object. Removed:

    * every image under the persona's prefix stamped as this project's;
    * the image the row named before (``previous_key``) unless another project's
      stamp is on it — the row is the evidence it was ours, which covers a legacy
      object written before the owner stamp existed;
    * the legacy flat keys stamped as this project's.

    An object stamped by ANOTHER project is always kept: persona ids are not
    unique across projects. Every version of a removed image goes
    (``shared.s3_versions``). Best-effort: a failure is logged, never raised —
    the new avatar is already live. In a workspace only its own avatars are candidates (``persona_avatar_keys`` of
    the workspace).
    """
    try:
        candidates = persona_avatar_keys(s3_client, bucket, persona_id, workspace=workspace)
    except Exception as e:  # noqa: BLE001 - cleanup must not fail the regeneration
        logger.warning(f"[PERSONA_AVATAR] Could not list superseded avatars of {persona_id}: {e}")
        candidates = []
    if previous_key and previous_key not in candidates:
        candidates.append(previous_key)
    for key in dict.fromkeys(candidates):
        if _same_image(key, keep):
            continue
        owner = avatar_object_owner(s3_client, bucket, key)
        ours = owner == project_id if owner is not None else key == previous_key
        if not ours:
            continue
        try:
            refused = delete_every_version(s3_client, bucket, key, exact=True)
        except Exception as e:  # noqa: BLE001 - cleanup must not fail the regeneration
            logger.warning(f"[PERSONA_AVATAR] Could not remove superseded {key}: {e}")
            continue
        if refused:
            logger.warning(f"[PERSONA_AVATAR] {refused} version(s) of superseded {key} could not be removed")


def _same_image(key: str, keep: str) -> bool:
    """True when ``key`` is the kept image itself, its original (the row names a thumbnail, 8.00.00) or its
    thumbnail: a regeneration's sweep keeps all three."""
    return key == keep or is_thumbnail_of(keep, key) or is_thumbnail_of(key, keep)


def _stable_seed(persona_id: str) -> int:
    """Deterministic seed so regenerating one persona reproduces its avatar.

    Uses sha256 rather than hash(): Python randomises str hashing per process
    unless PYTHONHASHSEED is fixed, so the previous hash(persona_id) gave a
    DIFFERENT seed on every cold start despite the code claiming consistency.
    """
    digest = hashlib.sha256(persona_id.encode('utf-8')).hexdigest()
    # Offset by 1: seed 0 means "choose randomly" to Stability, so a digest that
    # happened to land on 0 would silently lose determinism for that one bucket.
    return 1 + int(digest[:8], 16) % (_MAX_SEED - 1)


def generate_avatar_prompt_with_llm(persona_data: dict) -> str:
    """Use Claude to generate an optimal image prompt from persona data.

    The text model is resolved through the per-surface model picker
    (``AVATAR_PROMPT_SURFACE`` via shared.converse), never a hardcoded id: a
    raw ``BEDROCK_MODEL_ID`` invoke AccessDenied in any deployment where that
    one model was not enabled, and the fallback below then hid it (issue #273).

    Args:
        persona_data: Dict with persona info (name, tagline, identity, etc.)

    Returns:
        Generated image prompt string
    """
    # Lazy, like shared.aws below: keeps this module's import graph narrow.
    from shared.converse import converse, with_thinking_headroom
    from shared.persona_gender import avatar_gender

    name = persona_data.get('name', 'Unknown')
    gender = avatar_gender(persona_data.get('gender'))
    tagline = persona_data.get('tagline', '')
    identity = persona_data.get('identity', {})
    bio = identity.get('bio', '')
    age_range = identity.get('age_range', '')
    occupation = identity.get('occupation', '')
    location = identity.get('location', '')

    # Load prompt config from external file
    config = get_avatar_prompt_config()
    system_prompt = config['system_prompt']
    user_template = config['user_prompt_template']

    user_msg = format_prompt(
        user_template,
        name=name,
        gender=gender,
        tagline=tagline,
        age_range=age_range,
        occupation=occupation,
        location=location,
        bio=bio[:300] if bio else 'N/A'
    )

    fallback_prompt = format_prompt(
        config['fallback_prompt_template'],
        occupation=occupation or 'professional',
    )
    try:
        prompt = converse(
            prompt=user_msg,
            system_prompt=system_prompt,
            max_tokens=with_thinking_headroom(config['max_tokens']),
            # The raw invoke this replaced sent no temperature; keep that rather
            # than imposing converse()'s 0.1 on a creative one-liner.
            temperature=None,
            surface=AVATAR_PROMPT_SURFACE,
            step_name='persona_avatar_prompt',
            # A one-line prompt: continuing a truncated one is not worth a call.
            max_continuations=0,
        ).strip()
    except Exception as e:
        logger.exception(f"[PERSONA_AVATAR] LLM prompt generation failed: {e}, using fallback")
        return fallback_prompt
    if not prompt:
        logger.warning("[PERSONA_AVATAR] LLM returned an empty image prompt, using fallback")
        return fallback_prompt
    return prompt


def avatars_enabled() -> bool:
    """False when the deployment switched avatars off (``AVATARS_ENABLED=false``).

    An EU deployment (``-c inferenceScope=eu``, docs/eu-deployment.md) sets it: the
    image model only runs in us-west-2, so avatars degrade to none rather than
    sending a persona description out of the EU. Anything but ``false`` (any case)
    keeps them on.
    """
    return os.environ.get('AVATARS_ENABLED', '').strip().lower() != 'false'


@tracer.capture_method
def generate_persona_avatar(
    persona_data: dict, s3_bucket: str | None = None, project_id: str | None = None, *,
    workspace: WorkspaceScope | None,
) -> dict:
    """
    Generate an AI avatar image for a persona.

    Uses Claude to create an intelligent image prompt from persona data (name, bio, occupation),
    then the configured image model to generate the actual image.

    Args:
        persona_data: Dict with name, tagline, identity (bio, age_range, occupation, location), persona_id
        s3_bucket: Optional S3 bucket override, defaults to RAW_DATA_BUCKET env var
        project_id: The owning project, stamped on the object as
            AVATAR_OWNER_METADATA_KEY. Without it the object carries no owner and
            a project delete declines to remove it (the safe direction).
        workspace: The project's workspace: the image is stored under ``ws/{ws}/avatars/`` (``avatar_object_key``;
            a workspace's generation, import and regenerate since 3h-S6); None keeps the deployment's ``avatars/``.

    Returns:
        dict with 'avatar_url' (S3 URI or None) and 'avatar_prompt' (the prompt used);
        a failed one also carries 'failure' (``shared.avatar_failure.AvatarFailure``:
        reason, plain-words message, model id, region, AWS error code), and every
        failure writes exactly one ERROR line with the same fields (no persona PII).
    """
    import base64

    persona_id = persona_data.get('persona_id', 'unknown')
    persona_name = persona_data.get('name', 'Unknown')

    if not avatars_enabled():
        # Before the prompt model call too: nothing is spent on an avatar that will not exist.
        # A deliberate switch, not a failure: INFO, but the reason still reaches the caller.
        logger.info("[PERSONA_AVATAR] Avatars disabled for this deployment (AVATARS_ENABLED=false); skipping")
        return _no_avatar(None, avatar_failure(DISABLED))

    logger.info(f"[PERSONA_AVATAR] Starting avatar generation for {persona_name}", extra={
        "persona_id": persona_id
    })

    if not s3_bucket:
        s3_bucket = os.environ.get('RAW_DATA_BUCKET', '')

    if not s3_bucket:
        failure = avatar_failure(NOT_CONFIGURED)
        log_avatar_failure(failure, persona_id=persona_id, stage='config')
        return _no_avatar(None, failure)

    # Use Claude to generate an intelligent image prompt from persona data
    logger.info(f"[PERSONA_AVATAR] Generating image prompt with Claude for {persona_name}")
    avatar_prompt = generate_avatar_prompt_with_llm(persona_data)
    logger.info(f"[PERSONA_AVATAR] Generated prompt: {avatar_prompt}")

    image_model = get_image_model_config()
    model_id = image_model['model_id']
    model_region = image_model['region']

    # Which half failed decides the reason: an S3 AccessDenied on the upload must
    # never read as "the image model is not enabled".
    stage = 'invoke'
    try:
        result = _invoke_with_retries(image_model, avatar_prompt, persona_id)
        images = result.get('images') or []
        if not images:
            return _no_image(result, image_model, persona_id, avatar_prompt)
        logger.info(f"[PERSONA_AVATAR] {model_id} generated {len(images)} image(s)")
        # Extension and content type follow the configured output_format so they
        # cannot disagree with the bytes.
        image_data = base64.b64decode(images[0])
        stage = 'upload'
        avatar_url = _store_avatar_image(
            image_data, image_model['output_format'], persona_id, s3_bucket, project_id, workspace=workspace,
        )
    except Exception as e:  # noqa: BLE001 - every failure degrades to "no avatar", with its reason
        failure = failure_from_exception(e, model_id=model_id, region=model_region, stage=stage)
        log_avatar_failure(failure, persona_id=persona_id, stage=stage,
                           aws_message=aws_error_message(e), exc_info=True)
        return _no_avatar(avatar_prompt, failure)
    logger.info(f"[PERSONA_AVATAR] SUCCESS - Avatar generated for {persona_name}: {avatar_url}")
    return {'avatar_url': avatar_url, 'avatar_prompt': avatar_prompt}


def _no_avatar(avatar_prompt: str | None, failure: AvatarFailure) -> dict:
    """A failed answer: no URL, the prompt used (if any) and WHY (``failure``)."""
    return {'avatar_url': None, 'avatar_prompt': avatar_prompt, 'failure': failure}


def _invoke_image_model(image_model: dict, avatar_prompt: str, persona_id: str) -> dict:
    """One text-to-image call; the decoded JSON answer (``images``, ``finish_reasons``)."""
    model_id = image_model['model_id']
    # The image model is region-pinned; the IAM grant is built from the same
    # values via imageModelArn() in lib/utils/model-allowlist.ts. The client
    # is cached per region for the execution environment, so a batch of
    # personas builds it once instead of once each.
    bedrock_runtime = get_image_model_client(image_model['region'])

    # Stability text-to-image request format (shared by stable-image-core,
    # stable-image-ultra and sd3-5-large). Note this is NOT interchangeable
    # with the Nova Canvas taskType/textToImageParams body it replaced — a
    # model from another vendor needs its own builder here.
    request_body = {
        "prompt": avatar_prompt,
        "mode": "text-to-image",
        "aspect_ratio": image_model['aspect_ratio'],
        "output_format": image_model['output_format'],
        "seed": _stable_seed(persona_id),
    }

    logger.info(f"[PERSONA_AVATAR] Invoking image model: {model_id}")

    response = bedrock_runtime.invoke_model(
        modelId=model_id,
        body=json.dumps(request_body)
    )
    # Counted to the workspace the call is made for (8.00.00, shared/usage_meter.py): an image answers no token count.
    log_image_usage(model_id)
    result = json.loads(response['body'].read())
    return result if isinstance(result, dict) else {}


def _invoke_with_retries(image_model: dict, avatar_prompt: str, persona_id: str) -> dict:
    """``_invoke_image_model``, tried again on a transient error (``TRANSIENT_IMAGE_ERRORS``) after its backoff, at most
    ``IMAGE_MODEL_TRIES`` times in all; the last error, or any other, is raised as it came."""
    for attempt in range(IMAGE_MODEL_TRIES):
        try:
            return _invoke_image_model(image_model, avatar_prompt, persona_id)
        except ClientError as error:
            code = error.response.get('Error', {}).get('Code')
            if code not in TRANSIENT_IMAGE_ERRORS or attempt == IMAGE_MODEL_TRIES - 1:
                raise
            wait = IMAGE_MODEL_BACKOFF_SECONDS[attempt]
            logger.warning(f"[PERSONA_AVATAR] {code} from the image model on try {attempt + 1} of "
                           f"{IMAGE_MODEL_TRIES}; trying again in {wait:g} s")
            _sleep(wait)
    raise AssertionError('unreachable: the last try returns or raises')


def _no_image(result: dict, image_model: dict, persona_id: str, avatar_prompt: str) -> dict:
    """A 200 answer without an image: finish_reasons says why (a content filter, mostly)."""
    finish_reasons = str(result.get('finish_reasons'))
    reason = CONTENT_FILTERED if 'filter' in finish_reasons.lower() else ERROR
    failure = avatar_failure(reason, model_id=image_model['model_id'], region=image_model['region'],
                             error_code='NoImageReturned')
    log_avatar_failure(failure, persona_id=persona_id, stage='invoke',
                       aws_message=f'finish_reasons={finish_reasons}')
    return _no_avatar(avatar_prompt, failure)


def _store_avatar_image(
    image_data: bytes, image_format: str, persona_id: str, s3_bucket: str, project_id: str | None, *,
    workspace: WorkspaceScope | None,
) -> str:
    """Upload one generated image (under the workspace's prefix when given); its ``s3://`` URI."""
    s3_key = avatar_object_key(persona_id, image_data, image_format, workspace=workspace)

    logger.info(f"[PERSONA_AVATAR] Uploading avatar to S3: s3://{s3_bucket}/{s3_key}")

    # The shared accessor, not boto3.client('s3'), for two reasons that both arrived
    # with the concurrent avatar loop:
    #  1. This function now runs on several threads at once. boto3 clients are
    #     thread-safe to USE but building one is not (aws/boto3#1592) — the same
    #     hazard the region-pinned client above is cached to avoid. get_s3_client()
    #     is module-cached, so the construction happens once.
    #  2. It pins signature_version='s3v4', which RAW_DATA_BUCKET needs because it is
    #     KMS-encrypted. Constructing the client here inherited botocore's default
    #     signer instead.
    # Imported inside the function to keep this module's import graph narrow.
    from shared.aws import get_s3_client
    s3_client = get_s3_client()
    # Owner stamped by the same put that writes the bytes, so it cannot be
    # present on a half-failed upload. No key at all without a project (an
    # empty map writes no metadata), so "unowned" never reads as an owner.
    owner_metadata = {AVATAR_OWNER_METADATA_KEY: project_id} if project_id else {}
    # No jpg/jpeg special case needed: get_image_model_config() has already
    # constrained the format to _SUPPORTED_OUTPUT_FORMATS.
    _put_avatar_object(s3_client, s3_bucket, s3_key, image_data, image_format, owner_metadata)
    # Earlier images are NOT removed here: the persona row still names one of
    # them until the caller saves this URL. A regeneration sweeps them after
    # its update (delete_superseded_avatars); a new persona has none.
    thumbnail = store_thumbnail(s3_client, image_data, s3_key, s3_bucket, owner_metadata)
    return f"s3://{s3_bucket}/{thumbnail or s3_key}"


def _put_avatar_object(s3_client, s3_bucket: str, key: str, body: bytes, image_format: str,
                       owner_metadata: dict[str, str]) -> None:
    """One avatar object (an original or its thumbnail): its image type, cached for good (a new key per image) and
    its owner stamp, written by the same put as the bytes."""
    s3_client.put_object(
        Bucket=s3_bucket, Key=key, Body=body, ContentType=f"image/{image_format}",
        CacheControl=AVATAR_CACHE_CONTROL, Metadata=owner_metadata,
    )


def store_thumbnail(s3_client, image_data: bytes, original_key: str, s3_bucket: str,
                     owner_metadata: dict[str, str]) -> str | None:
    """Store the 256 px copy of an avatar beside its original (shared/avatar_thumbnail.py) with the same owner
    stamp; its key, the one the persona row names and the app shows. None (logged) when no thumbnail was made or its
    upload failed: the row names the original, as before 8.00.00. The original is never touched. Also the backfill's
    (scripts/projects/backfill_avatar_thumbnails.py) for avatars made before 8.00.00, so both make the same copy."""
    thumbnail = make_thumbnail(image_data)
    if thumbnail is None:
        logger.info(f"[PERSONA_AVATAR] No thumbnail for {original_key}: the original is shown")
        return None
    key = thumbnail_key(original_key, thumbnail.image_format)
    try:
        _put_avatar_object(s3_client, s3_bucket, key, thumbnail.data, thumbnail.image_format, owner_metadata)
    except Exception as e:  # noqa: BLE001 - the original is stored: the row names it instead
        logger.warning(f"[PERSONA_AVATAR] Could not store the thumbnail of {original_key}: {e}")
        return None
    logger.info(f"[PERSONA_AVATAR] Thumbnail stored: {key} ({len(thumbnail.data)} bytes, "
                f"original {len(image_data)} bytes)")
    return key


#: The deployment's avatars path on the CDN (``AVATARS_CDN_URL`` ends in it): a workspace's avatars are served beside
#: it, from the distribution's root, by the ``/ws/{one id}/avatars/*`` behaviour (lib/stacks/core-cdn.ts
#: ``WORKSPACE_AVATARS_PATH``, 3h-S6).
_AVATARS_PATH: Final = '/avatars'


def _workspace_avatar_url(key: str, avatars_cdn_url: str) -> str | None:
    """A workspace avatar's signed URL, ``key`` already checked to be the reader's own (``ws/{ws}/avatars/…`` of the
    avatars bucket, a plain path): ``https://{cdn}/{key}``, which the ``/ws/{one id}/avatars/*`` behaviour maps 1:1 to
    the key and serves only signed (its trusted key group, as ``/avatars/*``), so the URL names that one object and no
    other (3h-S6). None when the CDN's avatars URL is not exactly the distribution's root and its ``/avatars`` path (no
    root the workspace path sits under), logged."""
    base = urlsplit(avatars_cdn_url.rstrip('/'))
    if base.path != _AVATARS_PATH or not base.scheme or not base.netloc or base.query or base.fragment:
        logger.warning('AVATARS_CDN_URL is not the distribution root and /avatars: a workspace avatar is not signed')
        return None
    # Lazy on purpose — see the note beside the imports at the top.
    from shared.cloudfront_signing import sign_url

    return sign_url(f'{base.scheme}://{base.netloc}/{key}')


#: How every workspace's object key starts (shared/ws_repo.py ``s3_prefix``): the deployment's reader signs none.
_WORKSPACE_OBJECTS: Final = 'ws/'


def get_avatar_cdn_url(s3_uri: str | None, cdn_url: str | None = None, *,
                       workspace: WorkspaceScope | None, bucket: str | None = None) -> str | None:
    """Convert S3 URI to a SIGNED CloudFront CDN URL for avatar images.

    S3 URI format: s3://bucket/avatars/{persona_id}/{digest}.{ext}
    (legacy: s3://bucket/avatars/{persona_id}.{ext})
    CDN URL format: https://{cdn_domain}/avatars/{same path}?Expires=...
    The `/avatars/*` behavior maps 1:1 to the `avatars/` key prefix, so the URL
    path is the key below that prefix.

    The `/avatars/*` cache behavior is restricted by a CloudFront trusted key
    group (issue #229), so the URL is only useful to a browser once signed.
    Signing happens HERE, at read time, rather than where the avatar is
    generated: the stored value stays a plain `s3://` URI, so a URL is never
    persisted with a baked-in expiry.

    Returns None rather than an unsigned URL when signing is unavailable — an
    unsigned URL would 403 anyway, and returning one would mean handing out an
    unauthenticated link the moment the key group were ever removed. Callers
    already treat None as "no avatar" (the SPA renders a gradient fallback).

    Args:
        s3_uri: S3 URI of the avatar image
        cdn_url: Optional CDN URL override, defaults to AVATARS_CDN_URL env var
        workspace: The reader's workspace (3e). A persona's ``avatar_url`` is editable, so only a key of the reader's
            own scope is accepted (a workspace's signed for the ``/ws/{one id}/avatars/*`` behaviour, 3h-S6): in a
            workspace a key under its own
            ``ws/{ws}/avatars/`` of the avatars bucket (``avatar_key_from_uri``: a URI naming another bucket is
            refused), for the deployment never a workspace's ``ws/…`` key; anything else is None.
        bucket: The avatars bucket a workspace's URI must name (default: RAW_DATA_BUCKET, where avatars are
            written); with none known, a workspace's avatar is not signed.

    Returns:
        Signed CloudFront CDN URL, or None if it cannot be produced
    """
    if not s3_uri or not s3_uri.startswith('s3://'):
        return None

    avatars_cdn_url = cdn_url or os.environ.get('AVATARS_CDN_URL', '')
    if not avatars_cdn_url:
        logger.warning("AVATARS_CDN_URL not configured")
        return None

    try:
        # AVATARS_CDN_URL already ends in /avatars (the cache behavior's path
        # prefix maps 1:1 to the S3 key prefix), so the path is the key after
        # `avatars/`: `{persona_id}/{digest}.jpeg`, or a legacy `{persona_id}.jpeg`.
        # A URI outside that prefix keeps the old reading (its last segment).
        key = s3_uri.removeprefix('s3://').partition('/')[2]
        if workspace is not None:
            # A workspace's avatar (3e): only a key under its own `ws/{ws}/avatars/` of the avatars bucket reaches
            # `_workspace_avatar_url`, which signs it for the `/ws/{one id}/avatars/*` behaviour (3h-S6). Another
            # bucket, another workspace's key, the deployment's, or a key that is not a plain path
            # (`avatar_key_from_uri`) is refused before it.
            avatars_bucket = bucket or os.environ.get('RAW_DATA_BUCKET', '')
            own = avatar_key_from_uri(s3_uri, avatars_bucket, workspace=workspace) if avatars_bucket else None
            return _workspace_avatar_url(own, avatars_cdn_url) if own else None
        # The deployment's reader: never a workspace's key, and never a key that is not a plain path (one could climb
        # out of `avatars/`, `avatars/../ws/A/…`, or hide a `ws/` behind an empty segment, `//ws/…`).
        if key.startswith(_WORKSPACE_OBJECTS) or not is_plain_key(key):
            return None
        filename = (key.removeprefix(AVATAR_KEY_PREFIX) if key.startswith(AVATAR_KEY_PREFIX)
                    else s3_uri.split('/')[-1])
        # Lazy on purpose — see the note beside the imports at the top.
        from shared.cloudfront_signing import sign_url

        return sign_url(f"{avatars_cdn_url.rstrip('/')}/{filename}")
    except Exception as e:
        logger.exception(f"Failed to generate CDN URL for {s3_uri}: {e}")
        return None

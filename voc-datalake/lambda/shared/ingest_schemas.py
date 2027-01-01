"""
Pydantic schemas for processing-queue message validation.

These schemas validate every message on the feedback processing queue before
the processor enriches it. This acts as a security boundary between untrusted
producer output (plugins, the public feedback-form submit, manual imports) and
trusted processing.

WHY THIS LIVES IN ``lambda/shared`` (issue #249): the processor's deployed
bundle is ``processor/*`` + ``shared/`` (processing-stack-consolidated.ts). It
used to live in ``plugins/_shared/schemas.py``, which no processor bundle
contains, so the import failed in every deployed function and validation was
silently off. That module is gone (no re-export shim): every producer test and
the processor import ``shared.ingest_schemas``, the one source of truth.

THE CONTRACT IS THE PRODUCERS (issues #412, #249). ``IngestMessage`` forbids
unknown fields, so every field a real producer sends must be declared here —
and every VALUE shape a producer legitimately sends must be accepted, or
switching validation on rejects (and dead-letters) a whole source. Each
producer's shape is pinned by a test in ``plugins/_shared/test/test_schemas.py``
(``TestProducerShapes``). Adding a field to a producer means adding it here.
Since 8.00.00 a field a producer sends that is not declared here is folded into ``metadata`` by the source policy
before it is queued (shared/message_fold.py), so its redaction covers it; one that reaches the processor unfolded
skipped the policy and is refused.
"""

import json
import re
import unicodedata
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, Field, TypeAdapter, ValidationError, field_validator, model_validator

# Imports nothing else from shared/ (workspace_ids imports only the standard library), so the processor bundle's
# import graph stays the same.
from shared.app_feedback_tag import FEEDBACK_FORM_SOURCE, names_app_feedback
from shared.csv_datasets import CSV_INGESTION_METHOD, DATASET_NAME_MAX_LENGTH
from shared.dimension_config import validate_tags
from shared.timestamps import now_iso
from shared.unicode_categories import DISGUISING_CATEGORIES as _URL_FORBIDDEN_CATEGORIES
from shared.workspace_ids import is_workspace_id

# ============================================
# Constants
# ============================================

MAX_TEXT_LENGTH = 50_000  # 50KB max for feedback text
MAX_ID_LENGTH = 256
#: A message's ``alias_ids`` at most: a Web Reviews review names two (the other read method's id, the earlier relayed
#: key's), with room for one more scheme.
MAX_ALIAS_IDS = 4
# The public feedback-form submit bounds `page_url` (sent as `url`) at 4096
# (feedback_form_handler.MAX_PAGE_URL_CHARS), so the schema must admit that much.
MAX_URL_LENGTH = 4096
MAX_INGESTION_METHOD_LENGTH = 64
# Feedback-form submissions use `form_<form_id>` and a form id may be 64
# characters (feedback_form_handler.FORM_ID_MAX_LENGTH), i.e. up to 69.
MAX_SOURCE_CHANNEL_LENGTH = 128
# Display names, not just slugs: app-review ingestors send `<app name>_iOS` /
# `<app name>_Android`, s3_import sends `S3 - <folder>`, the webscraper sends the
# scraper's name (or the page's netloc). See the producer tests.
MAX_SOURCE_PLATFORM_LENGTH = 256
MAX_CATEGORY_LENGTH = 128
MAX_METADATA_VALUE_LENGTH = 1000
# All of a message's metadata, as UTF-8 JSON (7.626.00): above every producer's widest, so an outlier no producer
# sends is refused here, before its model call. The widest: a version 2 form response (30 multi-choice answers of all
# 50 options with 40-character codes, its 20,000 characters of free text and 20 hidden values: ~165 KB in a four-byte
# script) and a CSV import's 30 columns (64-character keys, 1,000-character values: ~128 KB in a four-byte script).
MAX_METADATA_BYTES = 192 * 1024
#: DynamoDB's item limit, and the room the processor's own attributes take beside a message's (8.00.00): a
#: translation of at most ``MAX_SERVICE_TEXT_CHARS`` (5,000) characters (shared/categorization.py), the model's answer
#: of at most ``ENRICHMENT_MAX_TOKENS`` (800) visible tokens plus 20 a dimension, the index keys, the provenance and
#: the scores: under 45 KB together, so 60 KiB stands for them. A message is refused at validation, before its model
#: call, when what the item stores of it (every field but an inline ``raw_data``, which is archived, never stored)
#: passes the rest; the widest a real source sends (a CSV row: text of 50,000 four-byte characters beside 30 full
#: metadata columns, ~330 KB) fits.
DYNAMODB_ITEM_BYTES = 400 * 1024
ENRICHMENT_RESERVE_BYTES = 60 * 1024
MAX_STORED_MESSAGE_BYTES = DYNAMODB_ITEM_BYTES - ENRICHMENT_RESERVE_BYTES
# Feedback-form custom field answers (feedback_form_handler.MAX_CUSTOM_FIELDS etc.).
MAX_CUSTOM_FIELDS = 20
MAX_CUSTOM_FIELD_KEY_LENGTH = 64
# The numeric feedback-form rating renders buttons 1..10 whatever `rating_max`
# says (static/feedback-widget.js), so ratings above 5 are real submissions.
MAX_RATING = 10
# A version 2 feedback-form response (shared/forms_v2_responses.py checked it at submit): at most 30 answers
# (question id -> value), 20 hidden values of 200 characters, an open text of 5000.
MAX_FORM_ANSWERS = 30
MAX_FORM_ANSWER_CHARS = 5000
MAX_FORM_HIDDEN = 20
MAX_FORM_HIDDEN_CHARS = 200
MAX_FORM_ID_CHARS = 44
# Producer-supplied dimensions (shared.dimension_config bounds the configured ones the same way).
MAX_MESSAGE_DIMENSIONS = 10
MAX_DIMENSION_KEY_LENGTH = 32
MAX_DIMENSION_VALUE_LENGTH = 64

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


# What no link may carry inside it: every control (C0 incl. tab/CR/LF, DEL, C1 such as NEL),
# every format character (bidi overrides, zero-width joiners — a link that displays
# differently from where it goes) and the Unicode line/paragraph separators
# (shared/unicode_categories.py DISGUISING_CATEGORIES, imported above as _URL_FORBIDDEN_CATEGORIES).


def _has_forbidden_url_char(value: str) -> bool:
    return any(unicodedata.category(ch) in _URL_FORBIDDEN_CATEGORIES for ch in value)


def _strip_control_chars(value: str) -> str:
    return _CONTROL_CHARS.sub("", value).strip()


def _clean_ids(ids: list[str]) -> list[str]:
    """``ids`` without control characters; a ``ValueError`` unless each is 1-``MAX_ID_LENGTH`` characters."""
    cleaned = [_strip_control_chars(each) for each in ids]
    if any(not each or len(each) > MAX_ID_LENGTH for each in cleaned):
        raise ValueError(f"every id is 1-{MAX_ID_LENGTH} characters")
    return cleaned


# Unicode categories removed from `source_platform`: Cc (every control, incl.
# tab/newline and C1) and Cf (format: zero-width space/joiners, BOM, bidi
# overrides) — invisible characters that would make two keys look identical.
_INVISIBLE_CATEGORIES = frozenset({"Cc", "Cf"})
# The DynamoDB key separator: `SOURCE#a#b` must not be spellable from a platform.
_KEY_SEPARATOR = "#"


def _normalized_source_platform(value: str) -> str:
    """NFKC-normalise, drop Cc/Cf characters, trim; refuse the key separator, a blank or an over-long result.

    NFKC first, so a compatibility form of '#' (fullwidth U+FF03, small U+FE5F)
    is caught by the separator check rather than slipping past it. The length is
    re-checked because NFKC can expand a character (U+FDFA becomes 18).
    """
    normalized = unicodedata.normalize("NFKC", value)
    visible = "".join(ch for ch in normalized if unicodedata.category(ch) not in _INVISIBLE_CATEGORIES).strip()
    if not visible:
        raise ValueError("must not be blank")
    if _KEY_SEPARATOR in visible:
        raise ValueError(f"must not contain '{_KEY_SEPARATOR}'")
    if len(visible) > MAX_SOURCE_PLATFORM_LENGTH:
        raise ValueError(f"must be at most {MAX_SOURCE_PLATFORM_LENGTH} characters once normalised")
    return visible


def stored_source_platform(value: str) -> str:
    """The ``source_platform`` an ``IngestMessage`` stores for *value*: its field's length bound on the raw value, then
    its validators in their order (``sanitize_string``'s control-character strip, then ``_normalized_source_platform``,
    whose own blank check covers ``require_non_blank``). ValueError when the message would be refused.

    For a key computed outside a message: ``shared/source_platforms.py`` answers a saved connector's with it, and
    ``test_source_platforms.py`` pins it to the model itself.
    """
    if len(value) > MAX_SOURCE_PLATFORM_LENGTH:
        raise ValueError(f"must be at most {MAX_SOURCE_PLATFORM_LENGTH} characters")
    return _normalized_source_platform(_strip_control_chars(value))


_DATETIME_ADAPTER = TypeAdapter(datetime)


def _reads_as_zero(value: float | str) -> bool:
    """A number equal to 0, or text that parses as one ("0", " 0.0 ")."""
    if isinstance(value, str):
        try:
            return float(value.strip()) == 0
        except ValueError:
            return False
    return value == 0


def _parses_as_datetime(value: object) -> bool:
    """Whether pydantic would accept ``value`` for a ``datetime`` field (None and blank strings included: it refuses both)."""
    try:
        _DATETIME_ADAPTER.validate_python(value)
    except ValidationError:
        return False
    return True


# ============================================
# Exceptions
# ============================================

class MessageValidationError(Exception):
    """Raised when message validation fails."""
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__(f"Validation failed: {', '.join(errors)}")


# ============================================
# Metadata Schema
# ============================================

# Keys whose values are declared, typed containers below and are therefore
# exempt from the flat-primitive rule.
_STRUCTURED_METADATA_KEYS = frozenset({"custom_fields", "participant", "form_answers", "form_hidden", "form_path"})


class ParticipantRef(BaseModel):
    """Who answered: the participant ask a feedback-form answer came from (docs/participants.md).

    Set only by the feedback-form submit route, from a response token it resolved itself;
    ids only, never an address.
    """
    model_config = {"extra": "forbid"}

    person_id: str = Field(max_length=32)
    ask_id: str = Field(max_length=32)
    project_id: str | None = Field(None, max_length=64)


def _primitive_value_error(key: str, value: object) -> str | None:
    """Why ``value`` is not an acceptable flat metadata value, or None if it is."""
    if value is None or isinstance(value, bool | int | float):
        return None
    if isinstance(value, str):
        if len(value) > MAX_METADATA_VALUE_LENGTH:
            return f"metadata value for '{key}' exceeds max length"
        return None
    return f"metadata value for '{key}' must be primitive (string, number, boolean, null)"


def _bounded_map(field: str, v: dict | None, max_key_chars: int,
                 value_too_long: Callable[[object], bool]) -> dict | None:
    """``v`` unchanged when every key is 1-``max_key_chars`` characters and no value is too long."""
    if v is None:
        return v
    for key, value in v.items():
        if not key or len(key) > max_key_chars:
            raise ValueError(f"{field} keys must be 1-{max_key_chars} characters")
        if value_too_long(value):
            raise ValueError(f"{field} value for '{key[:20]}' exceeds max length")
    return v


def _form_answer_too_long(value: object) -> bool:
    """A form answer (a text, a list of choices, or a per-field dict of either) holding an over-long text."""
    parts = value.values() if isinstance(value, dict) else [value]
    texts = [text for part in parts
             for text in (part if isinstance(part, list) else part.values() if isinstance(part, dict) else [part])]
    return any(isinstance(text, str) and len(text) > MAX_FORM_ANSWER_CHARS for text in texts)


class MessageMetadata(BaseModel):
    """
    Flat metadata with primitive values only.
    No nested objects allowed for security — except the declared, bounded
    ``custom_fields`` mapping the public feedback form sends.
    """
    model_config = {"extra": "allow"}  # Allow additional fields

    # Common metadata fields
    is_verified: bool | None = None
    location_id: str | None = Field(None, max_length=64)
    reference_id: str | None = Field(None, max_length=64)
    reply_count: int | None = Field(None, ge=0)
    like_count: int | None = Field(None, ge=0)
    business_id: str | None = Field(None, max_length=128)
    business_name: str | None = Field(None, max_length=256)
    author_image: str | None = Field(None, max_length=512)
    # Feedback-form answers to the form's custom questions: a small mapping of
    # short keys to scalars, already bounded by the submit route.
    custom_fields: dict[str, str | int | float | bool | None] | None = Field(
        None, max_length=MAX_CUSTOM_FIELDS,
    )
    participant: ParticipantRef | None = None
    # A version 2 form response (docs/feedback-forms.md "Ingest"): its answers by question id (a text, a whole number,
    # a consent, a choice {code} / {other} / {codes, other?}, contact details, a matrix's {rows: {row: column}} since
    # 7.61.00), its hidden values, the questions its logic path showed and the revision it answered.
    form_answers: dict[str, bool | int | str | dict[str, str | list[str] | dict[str, str]]] | None = Field(
        None, max_length=MAX_FORM_ANSWERS)
    form_hidden: dict[str, str] | None = Field(None, max_length=MAX_FORM_HIDDEN)
    form_path: list[str] | None = Field(None, max_length=MAX_FORM_ANSWERS)
    form_revision: int | None = Field(None, ge=1)
    # The widget's random id of the visit (no person's data): the funnel's dedupe of `left` beacons.
    form_session: str | None = Field(None, pattern=r"^[A-Za-z0-9_-]{8,64}$")
    # How the widget that sent it runs (shared/forms_v2_responses.py CHANNELS): the forms list's channels.
    form_channel: Literal['link', 'iframe', 'script'] | None = None

    # Validators take `cls` without `@classmethod`: pydantic wraps a `cls`-first
    # validator in `classmethod` itself (ensure_classmethod_based_on_signature),
    # so the decorator was a no-op the type checker did not need either.
    @model_validator(mode="before")
    def bound_size(cls, values):
        """At most ``MAX_METADATA_BYTES`` of metadata in all, as UTF-8 JSON."""
        if isinstance(values, dict):
            size = len(json.dumps(values, ensure_ascii=False, default=str).encode())
            if size > MAX_METADATA_BYTES:
                raise ValueError(f"metadata is {size} bytes, over the {MAX_METADATA_BYTES} a message may carry")
        return values

    @model_validator(mode="before")
    def validate_all_values_primitive(cls, values):
        """Ensure all values are primitives (no nested objects)."""
        if not isinstance(values, dict):
            return values

        errors = []
        for key, value in values.items():
            # Check key format
            if not isinstance(key, str):
                errors.append(f"metadata key must be string, got {type(key)}")
                continue
            if len(key) > 64:
                errors.append(f"metadata key '{key[:20]}...' exceeds max length")
            if key in _STRUCTURED_METADATA_KEYS:
                continue  # typed and bounded by its field declaration
            error = _primitive_value_error(key, value)
            if error:
                errors.append(error)

        if errors:
            raise ValueError("; ".join(errors))

        return values

    @field_validator("form_answers")
    def bound_form_answers(cls, v: dict | None) -> dict | None:
        return _bounded_map("form_answers", v, MAX_FORM_ID_CHARS, _form_answer_too_long)

    @field_validator("form_hidden")
    def bound_form_hidden(cls, v: dict | None) -> dict | None:
        if v is not None and any(not key or len(key) > MAX_FORM_ID_CHARS or len(value) > MAX_FORM_HIDDEN_CHARS
                                 for key, value in v.items()):
            raise ValueError(f"form_hidden holds ids of 1-{MAX_FORM_ID_CHARS} and values of {MAX_FORM_HIDDEN_CHARS}")
        return v

    @field_validator("form_path")
    def bound_form_path(cls, v: list | None) -> list | None:
        if v is not None and any(not qid or len(qid) > MAX_FORM_ID_CHARS for qid in v):
            raise ValueError(f"form_path entries must be 1-{MAX_FORM_ID_CHARS} characters")
        return v

    @field_validator("custom_fields")
    def bound_custom_fields(cls, v: dict | None) -> dict | None:
        return _bounded_map("custom_fields", v, MAX_CUSTOM_FIELD_KEY_LENGTH,
                            lambda value: isinstance(value, str) and len(value) > MAX_METADATA_VALUE_LENGTH)


# ============================================
# Issue-tracker attributes
# ============================================

MAX_ISSUE_LABELS = 30
MAX_LINKED_PRS = 50


class IssueAttributes(BaseModel):
    """Structured fields a software issue tracker adds to a feedback item.

    A closed, typed model rather than free-form ``metadata``: the metrics API
    groups and filters on these (per-version and per-label trends), so their
    shapes are a contract, and ``metadata`` refuses lists by design. Every value
    is computed deterministically by the plugin (no model call), so duplicates of
    one bug share ``error_signature`` / ``component`` and cluster.
    """
    model_config = {"extra": "forbid"}

    kind: str = Field(..., pattern=r"^(issue|comment)$")
    repo: str = Field(..., min_length=3, max_length=140, pattern=r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
    number: int = Field(..., ge=1)
    parent_id: str | None = Field(None, max_length=MAX_ID_LENGTH)
    state: str | None = Field(None, max_length=16)
    state_reason: str | None = Field(None, max_length=32)
    labels: list[str] = Field(default_factory=list, max_length=MAX_ISSUE_LABELS)
    plus_one: int = Field(0, ge=0)
    reactions_total: int = Field(0, ge=0)
    author_association: str | None = Field(None, max_length=32)
    milestone: str | None = Field(None, max_length=256)
    linked_prs: list[int] = Field(default_factory=list, max_length=MAX_LINKED_PRS)
    comment_count: int = Field(0, ge=0)
    updated_at: str | None = Field(None, max_length=40)
    software_version: str | None = Field(None, max_length=64)
    version_source: str | None = Field(None, pattern=r"^(form|label|body)$")
    component: str | None = Field(None, max_length=100)
    error_signature: str | None = Field(None, max_length=200)
    has_repro: bool = False

    @field_validator("labels")
    def bound_labels(cls, v: list[str]) -> list[str]:
        if any(len(label) > 100 for label in v):
            raise ValueError("a label exceeds 100 characters")
        return v


# ============================================
# Message Schema
# ============================================

class IngestMessage(BaseModel):
    """Schema for messages sent to processing queue."""
    model_config = {"extra": "forbid"}  # Reject unknown fields

    # Required fields
    id: str = Field(..., min_length=1, max_length=MAX_ID_LENGTH)
    # (8.00.00, ingestion-plugins-05) The other ids the same review is known by (a Web Reviews review as the other
    # read method, or an earlier id scheme, names it): the processor's duplicate check takes one stored under any of
    # them as the item. Only looked up, never stored and never a key of a new item.
    alias_ids: list[str] | None = Field(None, max_length=MAX_ALIAS_IDS)
    source_platform: str = Field(..., min_length=1, max_length=MAX_SOURCE_PLATFORM_LENGTH)
    text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)
    created_at: datetime

    # Optional fields
    # The identifier the source's own export carried, when `id` had to be
    # derived instead (a CSV `id` column is unique only within its file, so it
    # cannot key the item — see CSV_ROW_ID_FIELDS in manual_import_handler).
    csv_row_id: str | None = Field(None, max_length=MAX_ID_LENGTH)
    # CSV dataset upload (issue #411, shared/csv_datasets.py): the normalised dataset key of
    # a `csv-row-v2` row, the digest of its updatable content, and `csv_replace` on a row the
    # uploader confirmed as an update of the stored one (the only CSV record that may overwrite).
    csv_dataset: str | None = Field(None, min_length=1, max_length=DATASET_NAME_MAX_LENGTH, pattern=r"^[a-z0-9 ._-]+$")
    csv_content_hash: str | None = Field(None, pattern=r"^[0-9a-f]{32}$")
    csv_replace: bool | None = None
    rating: float | None = Field(None, ge=1, le=MAX_RATING)
    url: str | None = Field(None, max_length=MAX_URL_LENGTH)
    source_url: str | None = Field(None, max_length=MAX_URL_LENGTH)
    source_channel: str | None = Field(None, max_length=MAX_SOURCE_CHANNEL_LENGTH)
    channel: str | None = Field(None, max_length=MAX_SOURCE_CHANNEL_LENGTH)  # Alias for source_channel
    # Manual-import provenance (manual_import_handler: confirm / csv / json paths).
    ingestion_method: str | None = Field(None, max_length=MAX_INGESTION_METHOD_LENGTH)
    source_origin: str | None = Field(None, max_length=MAX_ID_LENGTH)
    manual_import_job_id: str | None = Field(None, max_length=MAX_ID_LENGTH)
    # (8.00.00, G93) An S3 import row's link to its file: the import-history run that read it (shared/import_runs.py
    # ``run_id``) and the raw-lake copy of the file it came from, when one was kept (plugins/_shared/raw_original.py).
    # Never redacted (an id and an archive key, as ``s3_raw_uri`` is not); stored on the item, so an erasure lists
    # that one file for review (jobs/retention/copies.py) and the history traces the item to its run.
    import_run_id: str | None = Field(None, pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
    import_file_uri: str | None = Field(None, max_length=512, pattern=r"^s3://")
    # Feedback-form category routing, read by shared/categorization.run_enrichment.
    # The form sends '' when no category is preset.
    preset_category: str | None = Field(None, max_length=MAX_CATEGORY_LENGTH)
    preset_subcategory: str | None = Field(None, max_length=MAX_CATEGORY_LENGTH)
    author: str | None = Field(None, max_length=256)
    title: str | None = Field(None, max_length=500)
    language: str | None = Field(None, pattern=r"^[a-z]{2}(-[A-Z]{2})?$")
    brand_name: str | None = Field(None, max_length=256)
    brand_handles_matched: list[str] | None = Field(None, max_length=10)
    metadata: MessageMetadata | None = None
    issue_attributes: IssueAttributes | None = None
    # (8.00.00) An issue tracker's copy of an item that left the source's filter (a GitHub issue whose labels no
    # longer match): it refreshes the stored item in place when there is one and is never stored as a new item
    # (processor/handler.py ``_handled_as_existing``). Only with ``issue_attributes``.
    refresh_only: bool | None = None
    # Dimensions and tags the producer already knows (a CSV column, a form's
    # embed option, a scraper's defaults). The processor keeps only what the
    # dimensions config admits (shared.dimension_config.resolve_dimensions).
    dimensions: dict[str, str] | None = Field(None, max_length=MAX_MESSAGE_DIMENSIONS)
    tags: list[str] | None = None
    # The source policy ingestion applied before archiving/queueing (shared.source_profiles).
    pii_policy_applied: str | None = Field(None, pattern=r"^(allow|redact|summary_only)$")
    # (8.00.00, G121) The source policy's own mark: the entity model owed this message's texts a check it could not
    # run (shared/pii_check.py). The processor runs it again, and stores the item marked when it fails again.
    pii_check: str | None = Field(None, pattern=r"^pending$")
    # The Radar brand (shared.radar_brands brand list key) a scraper / web-review target / app
    # connector / CSV upload sends its reviews to. Server-built producers only (the public form and
    # manual paste never set it); the processor routes such a message to voc-radar or refuses it.
    radar_brand_key: str | None = Field(None, pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")
    # The model profile of the authenticated importer (shared/model_profile.py; manual import only):
    # the processor runs this record's model calls under it, then drops the field (never stored).
    model_profile: str | None = Field(None, pattern=r"^e2e$")

    # The workspace the message belongs to (docs/multi-workspace.md): set by the plugin ingestors from their verified
    # scope, after every field of the item (plugins/_shared/base_ingestor.py send_to_queue), so a source payload
    # cannot choose it. The request-facing producers that act in a workspace (a workspace form's submission, its
    # webhooks, and since 7.67.00 the manual import and an imported form's rows) set it only through
    # shared/workspace_routing.py workspace_payload, from a resolved membership or a stored routing row, after the
    # source policy, which drops one their content carries (shared/source_policy.py apply_source_policy). The
    # processor stores the message in that workspace (shared/ws_repo.py message_scope); a message without it is stored
    # deployment-wide.
    workspace_id: str | None = None

    # Internal fields (set by platform)
    ingested_at: datetime | None = None
    s3_raw_uri: str | None = Field(None, max_length=512)
    raw_data: dict | None = None
    is_webhook: bool | None = None
    is_update: bool | None = None
    is_deleted: bool | None = None

    @field_validator(
        "id", "csv_row_id", "source_platform", "source_channel", "channel",
        "ingestion_method", "source_origin", "manual_import_job_id",
        "preset_category", "preset_subcategory", "author", "title",
    )
    def sanitize_string(cls, v: str | None) -> str | None:
        if v is None:
            return v
        # Remove control characters
        return _strip_control_chars(v)

    @field_validator("id", "source_platform")
    def require_non_blank(cls, v: str) -> str:
        # Runs after sanitize_string: an id or platform made only of whitespace
        # and control characters would otherwise pass min_length and then key
        # the item (or the `SOURCE#` partition) on an empty string.
        if not v:
            raise ValueError("must not be blank")
        return v

    @field_validator("source_platform")
    def normalize_source_platform(cls, v: str) -> str:
        # Runs after the two above. Free text (a display name) that becomes part
        # of DynamoDB keys — `SOURCE#…`, `METRIC#daily_source#…`, `LOGS#…#…` —
        # and the `{source_platform}:{id}` idempotency key, so one spelling must
        # mean one key: see _normalized_source_platform.
        return _normalized_source_platform(v)

    @field_validator("rating", mode="before")
    def zero_rating_is_no_rating(cls, v: object) -> object:
        """A rating of 0 (a number, or text that reads as one) is no rating: the field is left out, never stored as a
        0 score below the 1-``MAX_RATING`` scale (8.00.00, G208: a source that writes 0 for "not rated" no longer
        loses the review). A boolean is left for the field's own check; any other value below 1 is still refused."""
        if isinstance(v, bool):
            return v
        if isinstance(v, int | float | str):
            return None if _reads_as_zero(v) else v
        return v

    @field_validator("alias_ids")
    def clean_alias_ids(cls, v: list[str] | None) -> list[str] | None:
        return None if v is None else _clean_ids(v)

    @field_validator("workspace_id")
    def require_workspace_id(cls, v: str | None) -> str | None:
        # A well-formed id or nothing: never cleaned into one (shared/workspace_ids.py).
        if v is not None and not is_workspace_id(v):
            raise ValueError("must be a workspace id")
        return v

    @field_validator("text")
    def sanitize_text(cls, v: str) -> str:
        # Remove control characters except newlines/tabs
        v = _CONTROL_CHARS.sub("", v)
        # Normalize excessive newlines
        v = re.sub(r"\n{3,}", "\n\n", v)
        return v.strip()

    @field_validator("url", "source_url", mode="before")
    def validate_url(cls, v: object) -> object:
        """Trim surrounding whitespace, then refuse a link that still carries a control character.

        Runs before the field's own checks, so the length bound applies to the
        trimmed link and a non-string is left for pydantic to report as a type
        error. An embedded control (CR/LF, tab, NUL, DEL…) is refused rather than
        stripped the way ``_strip_control_chars`` cleans free text: removing it
        would splice two fragments into one link the producer never sent.
        A blank-only value is not a link, so it is refused too.
        """
        if v is None or v == "":
            return None
        if not isinstance(v, str):
            return v
        v = v.strip()
        if _has_forbidden_url_char(v):
            raise ValueError("URL must not contain control characters")
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v

    @field_validator("dimensions")
    def sanitize_dimensions(cls, v: dict[str, str] | None) -> dict[str, str] | None:
        """Control characters stripped from keys and values; an entry with a blank value (an empty CSV cell) dropped."""
        if v is None:
            return v
        cleaned: dict[str, str] = {}
        for raw_key, raw_value in v.items():
            key, value = _strip_control_chars(raw_key), _strip_control_chars(raw_value)
            if not key or len(key) > MAX_DIMENSION_KEY_LENGTH:
                raise ValueError(f"dimension keys must be 1-{MAX_DIMENSION_KEY_LENGTH} characters")
            if len(value) > MAX_DIMENSION_VALUE_LENGTH:
                raise ValueError(f"dimension value for '{key}' exceeds {MAX_DIMENSION_VALUE_LENGTH} characters")
            if value:
                cleaned[key] = value
        return cleaned or None

    @field_validator("tags")
    def normalize_tags(cls, v: list[str] | None) -> list[str] | None:
        # The same rules as the settings rows: shared.dimension_config.validate_tags.
        if v is None:
            return v
        return validate_tags(v) or None

    @model_validator(mode="before")
    def default_unusable_created_at(cls, values):
        """A blank or unparseable ``created_at`` falls back to ingestion time.

        Real producers send both: s3_import sends ``""`` for a file with no date
        column, the CSS webscraper sends the page's date TEXT ("3 days ago"),
        GitHub may send ``None``. Refusing those would dead-letter every item of
        such a source, so the item is kept and dated when it was ingested — the
        same default ``normalized_item_fields`` applies when the key is absent.
        The original value survives in the raw archive. A parseable value is
        never replaced, so the future-date guard below still applies to it.
        """
        if not isinstance(values, dict) or _parses_as_datetime(values.get("created_at")):
            return values
        ingested_at = values.get("ingested_at")
        fallback = ingested_at if _parses_as_datetime(ingested_at) else now_iso()
        return {**values, "created_at": fallback}

    @model_validator(mode="after")
    def radar_brand_only_from_configured_sources(self) -> "IngestMessage":
        """A manual paste is never stamped for Radar: the brand comes from a saved source config or an
        admin's CSV upload (shared.radar_brands), so a stamped paste is a producer bug, refused."""
        if self.radar_brand_key and self.ingestion_method == "manual":
            raise ValueError("radar_brand_key is not accepted on a manual paste import")
        return self

    @model_validator(mode="after")
    def csv_replace_only_from_a_csv_dataset_upload(self) -> "IngestMessage":
        """``csv_replace`` (the one CSV record that may overwrite a stored item) is accepted only on a
        CSV upload's row that names its dataset and carries its content digest (both already
        pattern-checked above); any other producer setting it is refused, never half-applied."""
        if self.csv_replace is not True:
            return self
        if self.ingestion_method != CSV_INGESTION_METHOD:
            raise ValueError("csv_replace is accepted only on a csv_upload message")
        if not self.csv_dataset or not self.csv_content_hash:
            raise ValueError("csv_replace needs csv_dataset and csv_content_hash")
        return self

    @model_validator(mode="after")
    def refresh_only_from_an_issue_tracker(self) -> "IngestMessage":
        """``refresh_only`` comes with an issue tracker's record (``issue_attributes``), whose stored copy it refreshes;
        on any other record it could only mean "store nothing", a producer bug, refused."""
        if self.refresh_only is True and self.issue_attributes is None:
            raise ValueError("refresh_only is accepted only with issue_attributes")
        return self

    @model_validator(mode="after")
    def app_feedback_tag_only_from_a_form(self) -> "IngestMessage":
        """The in-app micro-feedback's reserved tag (``voc_app``, shared/app_feedback_tag.py) comes only with a feedback
        form's response (a form may carry it only when made from its template, feedback_form_handler.py): from any
        other producer (a CSV or pasted import, a plugin, a webhook, an inbox) it is dropped, never refusing the
        review, so no customer's review is ever left out of the dashboards by a tag."""
        if self.tags and self.source_platform != FEEDBACK_FORM_SOURCE and names_app_feedback(self.tags):
            self.tags = [tag for tag in self.tags if not names_app_feedback([tag])] or None
        return self

    @model_validator(mode="after")
    def validate_created_at_not_future(self) -> "IngestMessage":
        """Ensure created_at is not too far in the future."""
        if self.created_at.tzinfo is None:
            # Assume UTC if no timezone
            self.created_at = self.created_at.replace(tzinfo=UTC)

        now = datetime.now(UTC)
        if self.created_at > now + timedelta(days=1):
            raise ValueError("created_at cannot be more than 1 day in the future")
        return self

    @model_validator(mode="after")
    def fits_one_item(self) -> "IngestMessage":
        """What the item stores of the message (UTF-8 JSON, an inline ``raw_data`` left out: the processor archives
        it) is at most ``MAX_STORED_MESSAGE_BYTES``, so the item fits DynamoDB's 400 KB with its enrichment. Refused
        here, before any model call, rather than failing its write after one (the record goes to the DLQ)."""
        size = len(self.model_dump_json(exclude={"raw_data"}, exclude_none=True).encode())
        if size > MAX_STORED_MESSAGE_BYTES:
            raise ValueError(f"the message is {size} bytes, over the {MAX_STORED_MESSAGE_BYTES} one item may store")
        return self


#: The most ids one ``csv_links`` message carries (7.183.00, shared/csv_links.py): 100 ids of at most
#: ``MAX_ID_LENGTH`` characters stay far under the processing queue's 1 MiB message limit (7.624.00: its
#: ``maxMessageSizeBytes``, lib/stacks/ingestion-processing-queue.ts ``PROCESSING_QUEUE_MAX_MESSAGE_BYTES``).
MAX_LINK_BATCH_IDS = 100


class CsvLinkBatch(BaseModel):
    """A CSV dataset upload's unchanged rows, for their stored items to link the file archived with them (7.183.00):
    the source (the key's partition, normalised as an ``IngestMessage``'s is), the rows' ids, and that file's URI. It
    carries no key and no text: the processor derives each key itself and only links."""
    model_config = {"extra": "forbid"}

    source_platform: str = Field(..., min_length=1, max_length=MAX_SOURCE_PLATFORM_LENGTH)
    ids: list[str] = Field(..., min_length=1, max_length=MAX_LINK_BATCH_IDS)
    s3_raw_uri: str = Field(..., min_length=1, max_length=512)

    @field_validator("source_platform")
    def normalize_source_platform(cls, v: str) -> str:
        return _normalized_source_platform(_strip_control_chars(v))

    @field_validator("ids")
    def clean_ids(cls, v: list[str]) -> list[str]:
        return _clean_ids(v)


class CsvLinksMessage(BaseModel):
    """A ``csv_links`` queue message: the batch and the workspace the API set (``workspace_payload``), nothing else."""
    model_config = {"extra": "forbid"}

    csv_links: CsvLinkBatch
    workspace_id: str | None = None


def _error_lines(e: ValidationError) -> list[str]:
    return [f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()]


def validate_link_batch(raw: dict) -> CsvLinkBatch:
    """The batch of a ``csv_links`` message; ``MessageValidationError`` for anything else in or around it."""
    try:
        return CsvLinksMessage.model_validate(raw).csv_links
    except ValidationError as e:
        raise MessageValidationError(_error_lines(e)) from e


# ============================================
# Validation Functions
# ============================================

def validate_message(raw: dict) -> IngestMessage:
    """
    Validate and parse a raw message.

    Args:
        raw: Raw message dictionary from plugin

    Returns:
        Validated IngestMessage

    Raises:
        MessageValidationError: If validation fails
    """
    try:
        return IngestMessage.model_validate(raw)
    except ValidationError as e:
        raise MessageValidationError(_error_lines(e)) from e


def safe_validate_message(raw: dict) -> tuple[IngestMessage | None, list[str]]:
    """
    Safely validate a message, returning errors instead of raising.

    Args:
        raw: Raw message dictionary from plugin

    Returns:
        Tuple of (validated message or None, list of errors)
    """
    try:
        msg = validate_message(raw)
    except MessageValidationError as e:
        return None, e.errors
    else:
        return msg, []

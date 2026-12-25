"""The company logo (Company → Design system) as an image a prototype can carry.

The logo an admin uploads is stored privately in the raw bucket
(``company-context/design/logo_<id>.<png|jpg|webp>``, keys on the ``SETTINGS#design_system`` /
``config`` row; ``api/settings_handler.py`` writes them). A workspace's logo is its own, under
``ws/{ws}/company-context/design/`` on its own row (7.313.00), and a reader in that workspace takes only a key
under that prefix (3h-S7): a row naming another workspace's or the deployment's key gives no logo.

A prototype is one offline HTML file whose CSP allows ``img-src data:`` only (``lib/utils/prototype-csp.ts``), so
the logo reaches it as a ``data:`` URL.

The model never sees the image bytes: the prompt names a placeholder (``LOGO_PLACEHOLDER``) and
``inline_logo`` swaps it for the ``data:`` URL in the HTML the model returns. Before a revision
sends the prior prototype back to the model, ``with_logo_placeholder`` turns the inlined image
back into the placeholder, so the prior-HTML budget is spent on markup, not base64.

Reads only, and never raises: a missing, oversized or unreadable logo means no logo — the
prototype is built as before, with a wordmark the model draws.
"""
from __future__ import annotations

import base64
import html
import re
from typing import Any, NamedTuple

from botocore.exceptions import BotoCoreError, ClientError

from shared.design_assets import DESIGN_PREFIX
from shared.design_logo import COMPANY_LOGO_MAX_BYTES, sniff_image_type
from shared.logging import logger
from shared.scoped_keys import scoped_object_key
from shared.ws_repo import WorkspaceScope

#: The row attribute holding the current logo's object key.
LOGO_KEY_ATTR = 'logo_s3_key'
#: A new upload's key until GET /settings/design-system sees its object and promotes it.
LOGO_PENDING_KEY_ATTR = 'logo_pending_s3_key'
#: Every logo object key starts with this after its scope's prefix (none for the deployment, ``ws/{ws}/`` for a
#: workspace; company_context.new_id('logo') → logo_…); a key that only starts with it is not yet a logo (a
#: reference's ``logo_preview_…``): ``uploaded_logo_key`` is the rule.
LOGO_KEY_PREFIX = DESIGN_PREFIX + 'logo_'
#: An uploaded logo's exact key after its scope's prefix (``logo_<12 hex>.<ext>``): never a reference's
#: ``logo_preview_*``. The IAM grant has the same shape (``logo_????????????.*``, lib/stacks/core-stack.ts).
_UPLOADED_LOGO_TAIL = r'[0-9a-f]{12}\.(?:png|jpg|webp)'
#: The largest logo inlined into a prototype: the company-logo cap every write path enforces (an object written
#: before that cap, up to 5 MB, is left out and logged; a prototype carrying that much base64 would be slow to open).
MAX_INLINE_LOGO_BYTES = COMPANY_LOGO_MAX_BYTES
#: How many placeholder ``<img>`` tags get the image: each use carries the whole base64 again, so a model that
#: writes it more often than asked cannot make the prototype many MB (the rest become the wordmark as text). A
#: placeholder anywhere else (a comment, a CSS ``url()``, a script) never takes a use.
MAX_LOGO_USES = 2
#: What the prompt tells the model to write as the logo's ``src``.
LOGO_PLACEHOLDER = '__COMPANY_LOGO__'
#: The 1x1 transparent GIF a leftover placeholder outside an ``<img>`` (a CSS ``url()``) becomes without a logo.
BLANK_IMAGE = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'
#: The media-type parameter that marks OUR inlined logo (RFC 2397 allows parameters; browsers ignore them), so a
#: revision turns back exactly the logo and never another inline image the model drew.
LOGO_MARKER = 'voc=company-logo'
_MARKED_LOGO_RE = re.compile(r'data:image/(?:png|jpeg|webp);' + re.escape(LOGO_MARKER) + r';base64,[A-Za-z0-9+/]*={0,2}')
#: The placeholder in any case (the prompt spells it in capitals; a model may not).
_PLACEHOLDER_RE = re.compile(re.escape(LOGO_PLACEHOLDER), re.IGNORECASE)

LOGO_INSTRUCTION = (
    f'COMPANY LOGO: the company has its own logo. Wherever the prototype shows the company logo or '
    f'wordmark, use exactly <img src="{LOGO_PLACEHOLDER}" alt="Company logo"> in at most TWO places (the '
    'header, and a splash or sign-in screen if there is one; each use adds the image to the file again), sized '
    'by height only (24-40px in a header, larger on a splash), never stretched. Elsewhere use the wordmark as '
    'text. Do not draw, recreate or replace the logo, and do not use the placeholder for anything else. This '
    'replaces the inline-SVG wordmark rule for the company logo only.'
)
#: For a revision whose base prototype shows the uploaded logo when there is none to use any more.
LOGO_REMOVED_INSTRUCTION = (
    f'COMPANY LOGO: no company logo image is available for this revision. Replace every '
    f'<img src="{LOGO_PLACEHOLDER}"> in the existing prototype with the wordmark (inline SVG or styled text), '
    'and do not write the placeholder.'
)


def uploaded_logo_key(value: object, workspace: WorkspaceScope | None) -> str | None:
    """``value`` when it is an uploaded logo's key under ``workspace``'s own prefix (the deployment's bare
    ``company-context/design/``, or ``ws/{ws}/`` before it), else None: never another scope's key, nor one that only
    starts with the prefix (a reference's ``logo_preview_*``). The settings API signs, promotes, keeps and drafts by
    it too (api/settings_handler.py), so a row it shows a logo for is one a prototype carries."""
    prefix = re.escape(scoped_object_key(workspace, LOGO_KEY_PREFIX))
    return value if isinstance(value, str) and re.fullmatch(prefix + _UPLOADED_LOGO_TAIL, value) else None


def logo_keys(row: dict | None, *, workspace: WorkspaceScope | None) -> list[str]:
    """The keys to try, newest first: a pending upload (it may have landed), then the current logo. Only keys of
    ``workspace``'s own logo objects: a row naming another workspace's or the deployment's key names none."""
    row = row or {}
    keys = [uploaded_logo_key(row.get(LOGO_PENDING_KEY_ATTR), workspace),
            uploaded_logo_key(row.get(LOGO_KEY_ATTR), workspace)]
    return list(dict.fromkeys(key for key in keys if key))


def _read_logo(s3: Any, bucket: str, key: str) -> bytes | None:
    """The object's bytes when it exists and fits ``MAX_INLINE_LOGO_BYTES``, else None."""
    try:
        response = s3.get_object(Bucket=bucket, Key=key, Range=f'bytes=0-{MAX_INLINE_LOGO_BYTES}')
        data = response['Body'].read(MAX_INLINE_LOGO_BYTES + 1)
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') not in {'NoSuchKey', '404'}:
            logger.warning('Company logo not readable', extra={'error_type': type(error).__name__})
        return None
    except BotoCoreError as error:
        logger.warning('Company logo not readable', extra={'error_type': type(error).__name__})
        return None
    if len(data) > MAX_INLINE_LOGO_BYTES:
        logger.info('Company logo too large to inline in a prototype',
                    extra={'max_bytes': MAX_INLINE_LOGO_BYTES})
        return None
    return data


def company_logo_data_url(row: dict | None, s3: Any, bucket: str, *, workspace: WorkspaceScope | None) -> str | None:
    """The company logo as a ``data:`` URL, or None when there is none to use.

    ``row`` is ``workspace``'s design-system ``config`` row (the deployment's when None); only a key under its own
    prefix is read (``logo_keys``), so no other scope's object is ever fetched. The type comes from the bytes (PNG, JPEG or
    WebP), never from the key's extension. The first key whose object exists decides: a pending
    upload that landed wins, like it does on the next GET.
    """
    if not bucket:
        return None
    for key in logo_keys(row, workspace=workspace):
        data = _read_logo(s3, bucket, key)
        if data is None:
            continue
        content_type = sniff_image_type(data)
        if content_type is None:
            logger.warning('Company logo is not a PNG, JPEG or WebP image; left out of the prototype')
            return None
        return f'data:{content_type};{LOGO_MARKER};base64,{base64.b64encode(data).decode("ascii")}'
    return None


class InlinedLogo(NamedTuple):
    """``inline_logo``'s answer: the document, and how many ``<img>`` uses carry the logo."""
    document: str
    uses: int


def _placeholder_img_tags(document: str) -> list[tuple[int, int]]:
    """``(start, end)`` of every ``<img …>`` tag naming the placeholder, in order, whatever the tag's length.

    Found from each placeholder outwards (the nearest ``<img`` before it with no ``>`` in between, the first ``>``
    after it), not by one regex over the document, so a model output full of ``<img`` without ``>`` costs one pass
    per placeholder and no tag is too long to match.
    """
    lower = document.lower()
    tags: list[tuple[int, int]] = []
    for match in _PLACEHOLDER_RE.finditer(document):
        if tags and match.start() < tags[-1][1]:
            continue  # a second placeholder in the tag already found
        start = lower.rfind('<img', 0, match.start())
        after = document[start + 4:start + 5]
        if start == -1 or document.find('>', start, match.start()) != -1 or not (after.isspace() or after in '/>'):
            continue  # not inside an <img …> tag
        end = document.find('>', match.end())
        if end == -1:
            break  # no `>` after this point: no later placeholder can sit in a closed tag either
        tags.append((start, end + 1))
    return tags


def inline_logo(document: str, data_url: str | None, wordmark: str) -> InlinedLogo:
    """``document`` with the first ``MAX_LOGO_USES`` placeholder ``<img>`` tags showing the logo.

    Only an ``<img>`` tag naming the placeholder (in any case) counts as a use. Any further one, and every one
    without a logo (none uploaded, unreadable, or the build left the design system out), becomes ``wordmark`` as
    bold text with no attributes and no quotes (``<b>…</b>``, escaped), so the prototype never shows an empty logo
    and a placeholder inside a quoted JS string stays valid script. A placeholder anywhere else (a comment, a CSS
    ``url()``, a script) becomes a transparent image and never takes a use.
    """
    uses = 0
    # No quotes, and no backtick or `$`, so the wordmark is safe in an attribute, a quoted script string and a
    # template literal alike (as character references the browser shows the same text).
    safe = html.escape(' '.join(wordmark.split()))  # one line: a newline would end a quoted script string
    text = '<b>' + safe.replace('\\', '&#92;').replace('`', '&#96;').replace('$', '&#36;') + '</b>'

    image = data_url or ''

    # Each occurrence that gets the image is a use (an `src` and a `srcset` naming it in one tag are two), so the
    # file never carries the base64 more than MAX_LOGO_USES times. A tag gets the image in every occurrence or not
    # at all (a half-blank `srcset` would show nothing on a high-density screen): one that does not fit the uses
    # left becomes the wordmark.
    pieces: list[str] = []
    done = 0
    for start, end in _placeholder_img_tags(document):
        tag = document[start:end]
        needed = len(_PLACEHOLDER_RE.findall(tag))
        if image and uses + needed <= MAX_LOGO_USES:
            uses += needed
            tag = _PLACEHOLDER_RE.sub(lambda _m: image, tag)
        else:
            tag = text
        pieces += [document[done:start], tag]
        done = end
    pieces.append(document[done:])
    return InlinedLogo(_PLACEHOLDER_RE.sub(BLANK_IMAGE, ''.join(pieces)), uses)


def logo_record(uploaded: bool, uses: int) -> bool | None:
    """The derivation's ``company_logo_included``: True when at least one use was inlined, False when a logo is
    uploaded but none was (left out: over the cap or unreadable, or the model placed none), None when none is
    uploaded or the design system was not read (``uploaded`` False)."""
    return uses > 0 if uploaded else None


def with_logo_placeholder(document: str) -> str:
    """``document`` with the logo WE inlined (``LOGO_MARKER``) turned back into the placeholder."""
    return _MARKED_LOGO_RE.sub(LOGO_PLACEHOLDER, document)


def has_company_logo(row: dict | None, *, workspace: WorkspaceScope | None) -> bool:
    """Whether ``workspace``'s design-system ``config`` row names an uploaded logo of its own (whether or not it can
    be inlined)."""
    return bool(logo_keys(row, workspace=workspace))


def has_logo_placeholder(document: str) -> bool:
    return _PLACEHOLDER_RE.search(document) is not None

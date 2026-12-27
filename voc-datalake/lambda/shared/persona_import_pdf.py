"""A persona import's PDF, read at the boundary (8.00.00, G187; docs/project-workspace.md → Import a persona).

``POST /projects/{id}/personas/import`` (and the company library's ``POST /company-personas/import``) with
``input_type: 'pdf'`` sends the file base64-encoded, as an image import does. The projects API reads its text here
with the Documents Library's own extraction (shared/library_extract.py: pypdf, from the API's signing-deps layer),
before any job row exists, and the job receives that text, never the file: an async invoke's payload and the job row
could not carry a document's bytes, and the importer reads text it can show the model as data.

No model reads a PDF on this path (no model call sits on a 29 s REST path): a PDF without a text layer (scanned
pages) is refused in words that say what works instead, never guessed at. The text is cut at ``MAX_PDF_TEXT_CHARS``,
far above a persona document's length, so a long report does not fill the job's row.
"""
from __future__ import annotations

import base64
import binascii
from typing import Final

from shared.exceptions import ValidationError
from shared.library_extract import (
    FORMATS,
    MAX_NATIVE_DOCUMENT_BYTES,
    PAGE_BREAK,
    ExtractionError,
    Reading,
    extract,
)
from shared.persona_import import PDF_MEDIA_TYPE

#: The largest PDF an import reads (the Library's limit for a document a model may be sent, 4.5 MB): its base64 fits
#: the API's request body with room to spare.
MAX_PDF_BYTES: Final = MAX_NATIVE_DOCUMENT_BYTES
#: The text handed to the job, at most (its row and the async invoke's payload carry it).
MAX_PDF_TEXT_CHARS: Final = 60_000

NOT_BASE64_MESSAGE: Final = 'That PDF could not be read. Upload the file again.'
TOO_LARGE_MESSAGE: Final = (f'That PDF is larger than {MAX_PDF_BYTES / 1_000_000:g} MB. Upload a smaller copy, or '
                             'paste its text.')
SCANNED_MESSAGE: Final = ('This PDF has no text to read (scanned pages). Upload an image of the persona, or paste '
                          'its text.')


def _no_model(_fmt: str, _data: bytes, _kind: str) -> Reading:
    """The Library asks a model to read a PDF without a text layer; an import on the request path never does."""
    raise ExtractionError(SCANNED_MESSAGE)


def pdf_text(content: str) -> str:
    """The text of the base64 PDF ``content`` (its pages one after another), or a ValidationError in the person's
    words: not base64, over ``MAX_PDF_BYTES``, broken, locked, scanned or empty."""
    try:
        data = base64.b64decode(content, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ValidationError(NOT_BASE64_MESSAGE) from error
    if len(data) > MAX_PDF_BYTES:
        raise ValidationError(TOO_LARGE_MESSAGE)
    try:
        extraction = extract(FORMATS[PDF_MEDIA_TYPE], data, _no_model)
    except ExtractionError as error:
        raise ValidationError(str(error)) from error
    return extraction.text.replace(PAGE_BREAK, '\n\n')[:MAX_PDF_TEXT_CHARS]

"""
Persona-import input contract: the single source of what can actually be read.

Both layers that have to agree import this. The API boundary
(``api/projects_handler.py``) refuses before a job row exists, so a bad request
costs nothing; the job (``jobs/persona_importer/handler.py``) validates again
because it cannot assume the boundary ran — a replayed async invoke, or a job row
queued before that boundary shipped, arrives at the job directly. Two
independently maintained copies of this list would drift, and the drift that
matters is the API accepting something the job refuses.

Nothing here is substituted or guessed. The importer used to fall back to a
placeholder sentence for input it could not read and let the model invent a
persona from it; every branch below exists so that no input reaches the model
without its own content behind it.

Imports only sibling constants and exception classes, so both Lambdas can take it
without pulling in a new dependency.
"""

from shared.exceptions import ValidationError
from shared.image_limits import CONVERSE_IMAGE_FORMATS, converse_image_format

# The three things the importer can turn into prompt content: text the user pasted, an image sent as a Converse
# image block, and (8.01.00, G187) a PDF's text, read at the boundary with the Documents Library's extraction
# (shared/persona_import_pdf.py: pypdf, never a model on the request path) and handed to the job as text.
SUPPORTED_INPUT_TYPES = ('text', 'image', 'pdf')

#: The one media type a PDF import names.
PDF_MEDIA_TYPE = 'application/pdf'
#: The job config's mark that a PDF import's ``content`` is the text the boundary read, never the file itself.
PDF_TEXT_FLAG = 'pdf_text'

# Absent or blank keeps this endpoint's long-standing default, so no caller that
# worked before starts failing.
DEFAULT_INPUT_TYPE = 'text'

_ACCEPTS = 'Persona import accepts pasted text, an image or a PDF.'

# Derived, so adding a format in shared/image_limits.py cannot leave the message
# naming a set it no longer describes. Names CONTENT TYPES, not prose formats,
# because media_type is the field the caller got wrong — echoing "PNG, JPG" back
# at an API client that sent 'application/pdf' says less than listing what the
# field will accept. The modal's translated hint is the prose version.
_ACCEPTED_MEDIA_TYPES_LABEL = ', '.join(sorted(CONVERSE_IMAGE_FORMATS))

UNSUPPORTED_TYPE_MESSAGE = f'Unsupported import type. {_ACCEPTS}'

EMPTY_CONTENT_MESSAGE = (
    'There was nothing to read. Paste the persona description, or upload an '
    'image or a PDF, and try again.'
)

UNSUPPORTED_IMAGE_MESSAGE = (
    f'That image could not be read. Accepted: {_ACCEPTED_MEDIA_TYPES_LABEL}.'
)

NOT_A_PDF_MESSAGE = f'That file is not a PDF. Accepted: {PDF_MEDIA_TYPE}.'

#: The job's refusal of a PDF config whose text the boundary did not read (a hand-rolled event naming the file
#: itself): its bytes are never handed to the model as if they were text.
PDF_NOT_READ_MESSAGE = 'That PDF was not read. Upload it again.'


def normalise_input_type(raw: object) -> str:
    """Trimmed, lowercased input type; `''` for anything that is not a string.

    A non-string is deliberately NOT coerced. ``str(123)`` would be answered as
    if the caller had asked for a type called "123", and ``raw in
    SUPPORTED_INPUT_TYPES`` would answer an unhashable body value (a list, an object) only by accident. `''` falls
    through to the unsupported branch, which is the right answer for both.
    """
    if raw is None:
        return DEFAULT_INPUT_TYPE
    if not isinstance(raw, str):
        return ''
    return raw.strip().lower() or DEFAULT_INPUT_TYPE


def validate_import_config(raw_input_type: object, content: object,
                           media_type: object) -> str:
    """The normalised input type, or ValidationError naming what IS accepted.

    Type is checked before content, so an unknown type is told so rather than
    being told it is empty. A PDF must say it is one (``media_type``); its text is read by the boundary
    (shared/persona_import_pdf.py), not here, so the job can share this check.
    """
    input_type = normalise_input_type(raw_input_type)

    if input_type not in SUPPORTED_INPUT_TYPES:
        raise ValidationError(UNSUPPORTED_TYPE_MESSAGE)

    # Empty content is the same fabrication by a second route: the model invents
    # from nothing. There is no input for which it is valid.
    if not (content if isinstance(content, str) else '').strip():
        raise ValidationError(EMPTY_CONTENT_MESSAGE)

    # An image's Converse `format` is derived from media_type, so an unreadable one
    # cannot be waved through: 'application/pdf' here would otherwise pass the type
    # allowlist and reach Converse as an image block claiming format 'pdf'. Blank
    # is refused rather than assumed to be PNG — guessing is a silent wrong answer.
    #
    # Checked against CONVERSE_IMAGE_FORMATS, the "can the model read it?" set, and
    # deliberately NOT against the S3 extension map: widening that map to store a
    # new type would otherwise widen this allowlist too.
    if input_type == 'image' and converse_image_format(media_type) is None:
        raise ValidationError(UNSUPPORTED_IMAGE_MESSAGE)
    if input_type == 'pdf' and (media_type.strip().lower() if isinstance(media_type, str) else '') != PDF_MEDIA_TYPE:
        raise ValidationError(NOT_A_PDF_MESSAGE)

    return input_type

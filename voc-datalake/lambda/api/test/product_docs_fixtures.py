"""The stored product-doc record, as the product-context tests build it.

`test_product_context_injection.py` and `test_visual_brief.py` both seed the
projects table with product docs and read the prompt that comes out; one builder
here is what keeps the two from drifting on what a record looks like, and one
reader of the fence (7.112.00: its markers carry a code drawn for each block) on
what a fenced body looks like.
"""
import re

import pytest

from shared.product_sources import UNTRUSTED_DOC_NOTICE

#: The END marker as a document may spell it, with no code (7.104.00 to 7.109.01 wrote the fence so).
SPELLED_END = '<<<END UNTRUSTED UPLOADED DOCUMENT>>>'
#: One fenced body: its BEGIN line, the body and the END line of the same code (32 hex digits).
FENCED_BODY = re.compile(r'<<<BEGIN UNTRUSTED UPLOADED DOCUMENT ([0-9a-f]{32})>>>\n(.*?)\n'
                         r'<<<END UNTRUSTED UPLOADED DOCUMENT \1>>>', re.DOTALL)


def fence_lines(block: str) -> tuple[str, str]:
    """The BEGIN and END lines of ``block``'s fence, its code read from its first fenced body."""
    found = FENCED_BODY.search(block)
    if found is None:
        pytest.fail(f'no fenced body in {block!r}')
    code = found.group(1)
    return f'<<<BEGIN UNTRUSTED UPLOADED DOCUMENT {code}>>>', f'<<<END UNTRUSTED UPLOADED DOCUMENT {code}>>>'


def end_markers(block: str) -> int:
    """How many END markers ``block`` holds outside its notice (which names the marker's shape)."""
    return block.replace(UNTRUSTED_DOC_NOTICE, '').count('END UNTRUSTED UPLOADED DOCUMENT')


def product_doc(doc_id: str, content_type: str, *, status: str = 'ready',
                key: str | None = 'set', created_at: str = '2026-08-13T10:00:00+00:00') -> dict:
    """A product-doc item as DynamoDB stores it. `key=None` leaves it unextracted."""
    ext = {'text/markdown': 'md', 'text/plain': 'txt', 'image/png': 'png',
           'image/jpeg': 'jpg', 'image/gif': 'gif', 'image/webp': 'webp'}[content_type]
    return {
        'doc_id': doc_id,
        'filename': f'{doc_id}.{ext}',
        'content_type': content_type,
        'size_bytes': 2048,
        'status': status,
        'error': None,
        'extracted_chars': 100,
        's3_extracted_key': (
            f'projects/proj-1/product_docs/extracted/{doc_id}.txt' if key else None
        ),
        'created_at': created_at,
    }

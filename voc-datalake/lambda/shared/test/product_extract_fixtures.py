"""A project with product sources and a product context in a moto voc-projects, for the product extract's and the
proposals' tests (7.104.00, shared/product_extract.py, shared/product_proposals.py)."""
from __future__ import annotations

import io
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any
from unittest.mock import patch

import moto
import pytest
from botocore.exceptions import ClientError

from shared.product_sources import UNTRUSTED_DOC_NOTICE
from shared.test.moto_tables import create_pk_sk_table

PROJECT = 'p1'
TABLE = 'test-projects'
#: The fence's notice, and its markers as a source may spell them, with no code (7.104.00 to 7.109.01 wrote them so).
NOTICE = UNTRUSTED_DOC_NOTICE
BEGIN, END = '<<<BEGIN UNTRUSTED UPLOADED DOCUMENT>>>', '<<<END UNTRUSTED UPLOADED DOCUMENT>>>'
#: A source's block as its prompt writes it (shared/product_sources.py ``source_block``, the PRD / PR-FAQ block's too):
#: both markers carry the prompt's fence, a code of 32 hex digits (7.112.00).
_BLOCK = re.compile(r'<<<BEGIN UNTRUSTED UPLOADED DOCUMENT ([0-9a-f]{32})>>>\n(.*)\n'
                    r'<<<END UNTRUSTED UPLOADED DOCUMENT \1>>>', re.DOTALL)
FOLDER = f'projects/{PROJECT}/product_docs'


def fenced_block(text: str) -> tuple[str, str]:
    """The fence's code and the body of ``text``, one source block and nothing else (the test fails on anything else,
    an open block or one closed by another code among them)."""
    found = _BLOCK.fullmatch(text)
    if found is None:
        pytest.fail(f'not one source block: {text!r}')
    return found.group(1), found.group(2)


class FakeS3:
    """``get_object`` over a dict of key → bytes (a missing key raises KeyError: no test reads one by mistake). A key
    in ``gone`` answers as S3 answers the document generator's role (no ``s3:ListBucket``) for a deleted object: 403
    ``AccessDenied``."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.reads: list[str] = []
        self.gone: set[str] = set()

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, Any]:
        if Bucket != 'raw-bucket':
            raise KeyError(Bucket)
        self.reads.append(Key)
        if Key in self.gone:
            raise ClientError({'Error': {'Code': 'AccessDenied', 'Message': 'Access Denied'}}, 'GetObject')
        return {'Body': io.BytesIO(self.objects[Key])}


@dataclass
class World:
    """The moto table, the fake bucket and the rows put so far."""

    table: Any
    s3: FakeS3
    docs: list[dict[str, Any]] = field(default_factory=list)

    def source(self, doc_id: str, *, kind: str = 'file', text: str | None = 'Text', content_type: str = 'text/markdown',
               status: str = 'ready', created_at: str = '2026-11-01T00:00:00+00:00', image: bytes | None = None,
               **extra: Any) -> dict[str, Any]:
        row = {'pk': f'PROJECT#{PROJECT}', 'sk': f'PRODUCT_DOC#{doc_id}', 'doc_id': doc_id, 'status': status,
               'source_kind': kind, 'content_type': content_type, 'filename': f'{doc_id}.md',
               'created_at': created_at, **extra}
        if text is not None:
            row['s3_extracted_key'] = f'{FOLDER}/extracted/{doc_id}.txt'
            self.s3.objects[row['s3_extracted_key']] = text.encode('utf-8')
        if image is not None:
            row['s3_raw_key'] = f'{FOLDER}/raw/{doc_id}.png'
            self.s3.objects[row['s3_raw_key']] = image
        self.table.put_item(Item=row)
        self.docs.append(row)
        return row

    def context(self, **values: Any) -> None:
        self.table.put_item(Item={'pk': f'PROJECT#{PROJECT}', 'sk': 'PRODUCT_CONTEXT', **values})


@pytest.fixture
def world() -> Iterator[World]:
    with moto.mock_aws():
        table = create_pk_sk_table(TABLE)
        table.put_item(Item={'pk': f'PROJECT#{PROJECT}', 'sk': 'META', 'project_id': PROJECT, 'name': 'Orbit'})
        with patch('shared.model_config._load_settings', return_value={}):
            yield World(table, FakeS3())

"""
Fixtures for the product-doc extractor.

AWS is mocked at the IMPORT BOUNDARY: the handler resolves every client through
its `_clients` cache, so a test injects fakes into that dict and no real boto3
client is ever constructed. Nothing here patches boto3 itself.

Environment is set at import time, before the handler module is imported, because
the handler reads its table names and model configuration into module-level
constants (house style for this repo's Lambdas).
"""
import io
import json
import logging
import os
import re
import struct
from pathlib import Path

import pytest

# Must precede the handler import. The allowlist and the documents-surface
# default are taken from shared/model_config.py rather than retyped, so a test
# that "passes" cannot be doing so against ids the platform does not actually
# allow. (The stack injects the same values from lib/utils/model-allowlist.ts;
# test_default_model_lockstep.py pins that side.)
from shared.model_config import ALLOWED_MODEL_IDS, SURFACE_DEFAULTS

TEST_BUCKET = 'test-raw-data-bucket'
TEST_PROJECTS_TABLE = 'test-projects'
TEST_AGGREGATES_TABLE = 'test-aggregates'
TEST_WORKSPACES_TABLE = 'test-workspaces'

DOCUMENTS_DEFAULT_MODEL = SURFACE_DEFAULTS['documents']
OTHER_ALLOWED_MODEL = next(m for m in sorted(ALLOWED_MODEL_IDS) if m != DOCUMENTS_DEFAULT_MODEL)

os.environ['RAW_DATA_BUCKET'] = TEST_BUCKET
os.environ['PROJECTS_TABLE'] = TEST_PROJECTS_TABLE
os.environ['AGGREGATES_TABLE'] = TEST_AGGREGATES_TABLE
os.environ['WORKSPACES_TABLE'] = TEST_WORKSPACES_TABLE
os.environ['MODEL_ALLOWLIST'] = json.dumps(sorted(ALLOWED_MODEL_IDS))
os.environ['DEFAULT_MODEL_ID'] = DOCUMENTS_DEFAULT_MODEL
os.environ['MAX_IMAGE_BYTES'] = '3750000'
os.environ['MAX_IMAGE_DIMENSION_PX'] = '8000'

#: voc-datalake/schemas/project-keys-cases.json: the keys this function spells, which shared/'s tests read too.
PROJECT_KEYS_SPEC: dict = json.loads(
    (Path(__file__).resolve().parents[3] / 'schemas' / 'project-keys-cases.json').read_text(encoding='utf-8'))

MAX_IMAGE_BYTES = int(os.environ['MAX_IMAGE_BYTES'])
MAX_IMAGE_DIMENSION_PX = int(os.environ['MAX_IMAGE_DIMENSION_PX'])


# ── Fakes ────────────────────────────────────────────────────────────────────

class FakeS3:
    """Records every call, and honours `Range` so the ranged header GETs are
    exercised rather than silently handed the whole object."""

    def __init__(self, body: bytes = b''):
        self.body = body
        self.gets: list[tuple[str, str | None]] = []
        self.puts: list[dict] = []

    # Capitalised parameter names because these are boto3's own kwargs.
    def get_object(self, Key: str, Range: str | None = None, **_kwargs):
        self.gets.append((Key, Range))
        data = self.body
        if Range:
            start, _, end = Range.removeprefix('bytes=').partition('-')
            data = self.body[int(start):int(end) + 1]
        return {'Body': io.BytesIO(data)}

    def put_object(self, **kwargs):
        self.puts.append(kwargs)
        return {}


class FakeTable:
    """A single-item DynamoDB table stand-in; ``by_pk`` answers some partition keys with their own item, or an
    exception to raise (the model picks and the deployment default are two rows)."""

    def __init__(self, item: dict | None = None, get_error: Exception | None = None,
                 update_error: Exception | None = None, by_pk: dict | None = None):
        self.item = item
        self.get_error = get_error
        self.update_error = update_error
        self.by_pk = by_pk or {}
        self.updates: list[dict] = []

    def get_item(self, **kwargs):
        if self.get_error is not None:
            raise self.get_error
        pk = kwargs.get('Key', {}).get('pk')
        if pk in self.by_pk:
            answer = self.by_pk[pk]
            if isinstance(answer, Exception):
                raise answer
            return {'Item': answer} if answer is not None else {}
        return {'Item': self.item} if self.item is not None else {}

    def update_item(self, **kwargs):
        # Recorded BEFORE raising: an assertion about a refused write needs to see
        # what was attempted, which is the whole point of a conditional write.
        self.updates.append(kwargs)
        if self.update_error is not None:
            raise self.update_error
        return {}


def conditional_check_failed(*, by: str = 'code') -> Exception:
    """A stand-in for DynamoDB's ConditionalCheckFailedException.

    Two shapes, because the handler recognises two signals and each can appear
    alone. `by='code'` is what boto3 actually raises: a dynamically-built
    ClientError subclass carrying the error code in `response` — the class name is
    a botocore implementation detail, so the code is the dependable half.
    `by='name'` is the shape a test double or a future botocore produces: the
    right class name and no response payload.
    """
    if by == 'code':
        response = {'Error': {'Code': 'ConditionalCheckFailedException',
                              'Message': 'The conditional request failed'}}
        return type('ClientError', (Exception,), {'response': response})('An error occurred')
    return type('ConditionalCheckFailedException', (Exception,), {})(
        'The conditional request failed'
    )


#: The handler's SET aliases, `#k0`, `#k1`, ... paired with `:v0`, `:v1`, ...
_SET_ALIAS = re.compile(r'^#k(\d+)$')


def written_attributes(table: FakeTable) -> list[dict]:
    """Un-alias each update_item call back into {attribute: value}.

    The handler must alias `status`/`error` (both DynamoDB reserved words), so
    the assertions have to read through the aliases rather than grep the
    expression string — which would also pass if the alias mapping were wrong.

    Only the SET aliases are un-aliased. The same names map also carries the
    aliases the CONDITION needs (`#doc_status`), which pair with `:s0`/`:s1`
    rather than with a `:v<i>` and are not attributes being written. Matching the
    `#k<i>` shape explicitly, instead of slicing two characters off every alias,
    means a future condition alias cannot make this helper raise a KeyError that
    reads like a handler bug.
    """
    out = []
    for call in table.updates:
        names = call['ExpressionAttributeNames']
        values = call['ExpressionAttributeValues']
        written = {}
        for alias, name in names.items():
            match = _SET_ALIAS.match(alias)
            if match:
                written[name] = values[f':v{match.group(1)}']
        out.append(written)
    return out


# ── Header builders (minimal but REAL headers, per format spec) ──────────────

def png_header(width: int, height: int) -> bytes:
    """8-byte signature, IHDR chunk length, 'IHDR', then big-endian w/h."""
    return (
        b'\x89PNG\r\n\x1a\n'
        + struct.pack('>I', 13) + b'IHDR'
        + struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    )


def gif_header(width: int, height: int) -> bytes:
    """Signature + logical screen descriptor (little-endian uint16 w/h)."""
    return b'GIF89a' + struct.pack('<HH', width, height) + b'\xf7\x00\x00'


def webp_lossy_header(width: int, height: int) -> bytes:
    """RIFF/WEBP + 'VP8 ' chunk: frame tag, sync code, then 14-bit w/h."""
    return (
        b'RIFF' + struct.pack('<I', 1000) + b'WEBP'
        + b'VP8 ' + struct.pack('<I', 900)
        + b'\x00\x00\x00' + b'\x9d\x01\x2a'
        + struct.pack('<HH', width, height)
    )


def webp_lossless_header(width: int, height: int) -> bytes:
    """'VP8L' chunk: 0x2F signature, then 14 bits each of (w-1) and (h-1)."""
    packed = (width - 1) | ((height - 1) << 14)
    return (
        b'RIFF' + struct.pack('<I', 1000) + b'WEBP'
        + b'VP8L' + struct.pack('<I', 900)
        + b'\x2f' + struct.pack('<I', packed)
    )


def webp_extended_header(width: int, height: int) -> bytes:
    """'VP8X' chunk: flags + reserved, then 24-bit (canvas-1) dimensions."""
    return (
        b'RIFF' + struct.pack('<I', 1000) + b'WEBP'
        + b'VP8X' + struct.pack('<I', 10)
        + b'\x00' + b'\x00\x00\x00'
        + (width - 1).to_bytes(3, 'little')
        + (height - 1).to_bytes(3, 'little')
    )


def jpeg_header(width: int, height: int) -> bytes:
    """SOI, a JFIF APP0 segment, then SOF0 — so the marker walk has to skip a
    segment to reach the dimensions, which is the part that can go wrong."""
    app0 = (
        b'\xff\xe0' + struct.pack('>H', 16)
        + b'JFIF\x00' + b'\x01\x01\x00\x00\x01\x00\x01\x00\x00'
    )
    sof0 = (
        b'\xff\xc0' + struct.pack('>H', 17)
        + b'\x08' + struct.pack('>HH', height, width)
        + b'\x03' + b'\x01\x22\x00\x02\x11\x01\x03\x11\x01'
    )
    return b'\xff\xd8' + app0 + sof0


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def extractor():
    """The handler module with an empty client cache.

    Cleared on both sides so an injected fake can never leak into another test.
    """
    from product_doc_extractor import handler
    handler._clients.clear()
    handler._last_check.clear()
    yield handler
    handler._clients.clear()
    handler._last_check.clear()


@pytest.fixture(autouse=True)
def _extractor_lines_reach_caplog(caplog):
    """Route the handler's log records into `caplog`.

    The handler logs through a NAMED logger with `propagate = False` — that is
    what keeps its lines off the root logger, where the Lambda runtime's
    plain-text handler would emit a second copy of each one, and what keeps an
    import from reconfiguring whatever process is hosting it (see
    handler._configure_logging). pytest attaches its capture handler to ROOT, so
    without this every `caplog` assertion in this package would silently see zero
    records — a test that cannot fail. Powertools' own testing guidance prescribes
    the same adjustment for the same reason.

    AUTOUSE on purpose: the next caplog test written here has to work without
    anyone remembering this, because the failure mode is a green test that pins
    nothing.

    THE LEVEL IS LOWERED HERE TOO, and that is the same trap one layer down.
    `caplog.set_level()` and `caplog.at_level()` act on the ROOT logger, so
    against a named non-propagating logger they do not move this one's threshold
    at all. A future `caplog.at_level(logging.DEBUG)` assertion in this package
    would therefore capture nothing and pass — precisely the vacuous green this
    fixture exists to prevent, arriving through the fixture itself. Setting the
    logger to DEBUG for the duration means pytest's own level filtering (on the
    capture handler) is what decides, which is what a caller expects.
    """
    from product_doc_extractor import handler

    # A bare `import handler` elsewhere would create a SECOND module object with
    # its own logger, and this fixture would then be routing records from a logger
    # no test uses — silently empty caplog again. Asserted rather than commented,
    # because the failure mode looks identical to "the code logged nothing".
    assert handler.logger.name == handler.__name__, (
        'the fixture and the module under test must share one logger; '
        f'fixture has {handler.logger.name!r} for module {handler.__name__!r}'
    )

    previous_level = handler.logger.level
    handler.logger.setLevel(logging.DEBUG)
    handler.logger.addHandler(caplog.handler)
    try:
        yield
    finally:
        handler.logger.removeHandler(caplog.handler)
        handler.logger.setLevel(previous_level)


@pytest.fixture
def json_logs(extractor):
    """Capture what the handler's OWN formatter writes, one dict per line.

    Attached to the same logger the handler uses, with the module's formatter, so
    this exercises the real thing rather than a re-implementation of it. The level
    is forced to INFO belt-and-braces: the module sets it at import, but a reload
    under a monkeypatched LOG_LEVEL could leave it somewhere else. (Formatted at
    emit time, not afterwards: the context fields are merged from a dict that is
    cleared when the record finishes.)
    """
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(extractor.JsonFormatter())
    logger = extractor.logger
    previous_level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    def _lines() -> list[dict]:
        handler.flush()
        return [json.loads(line) for line in stream.getvalue().splitlines() if line.strip()]

    try:
        yield _lines
    finally:
        logger.removeHandler(handler)
        logger.setLevel(previous_level)
        # The handler clears this itself; belt and braces, so one failing test
        # cannot leak a doc_id into the next.
        extractor._log_context.clear()


@pytest.fixture
def wire(extractor):
    """Inject fakes for S3, DynamoDB and Bedrock; return them for assertions."""
    from unittest.mock import MagicMock

    def _wire(*, body: bytes = b'', doc: dict | None = None,
              model_text: str = 'description', settings: dict | None = None,
              settings_error: Exception | None = None,
              update_error: Exception | None = None, deployment_default: object = None):
        s3 = FakeS3(body)
        projects = FakeTable(doc, update_error=update_error)
        # The picks are `settings`; the deployment default (SETTINGS#model_default) is its own row, absent unless given.
        aggregates = FakeTable(settings, get_error=settings_error,
                               by_pk={'SETTINGS#model_default': deployment_default})
        bedrock = MagicMock()
        bedrock.converse.return_value = {
            'output': {'message': {'content': [{'text': model_text}]}}
        }
        # voc-workspaces with no freeze row and no mark: the deployment has not moved (7.585.00), so its uploads are
        # extracted as before.
        workspaces = FakeTable()
        extractor._clients.update({
            's3': s3,
            'bedrock': bedrock,
            f'table:{TEST_PROJECTS_TABLE}': projects,
            f'table:{TEST_AGGREGATES_TABLE}': aggregates,
            f'table:{TEST_WORKSPACES_TABLE}': workspaces,
        })
        return {'s3': s3, 'projects': projects, 'aggregates': aggregates, 'bedrock': bedrock,
                'workspaces': workspaces}

    return _wire


@pytest.fixture
def pending_doc():
    """A product-doc record as create_upload_url writes it."""
    def _doc(content_type: str, *, doc_id: str = 'abc123', size_bytes: int = 1024,
             project_id: str = 'proj_1', status: str = 'pending') -> dict:
        ext = {'text/markdown': 'md', 'text/plain': 'txt', 'image/png': 'png',
               'image/jpeg': 'jpg', 'image/gif': 'gif', 'image/webp': 'webp'}[content_type]
        return {
            'pk': f'PROJECT#{project_id}',
            'sk': f'PRODUCT_DOC#{doc_id}',
            'doc_id': doc_id,
            'filename': f'upload.{ext}',
            'content_type': content_type,
            'size_bytes': size_bytes,
            's3_raw_key': f'projects/{project_id}/product_docs/raw/{doc_id}.{ext}',
            's3_extracted_key': None,
            'status': status,
            'error': None,
            'extracted_chars': 0,
            'created_at': '2026-08-13T10:00:00+00:00',
        }
    return _doc


@pytest.fixture
def s3_event():
    """An S3 OBJECT_CREATED notification for one object."""
    def _event(key: str, size: int = 1024, bucket: str = TEST_BUCKET) -> dict:
        return {'Records': [{
            'eventName': 'ObjectCreated:Put',
            's3': {'bucket': {'name': bucket}, 'object': {'key': key, 'size': size}},
        }]}
    return _event

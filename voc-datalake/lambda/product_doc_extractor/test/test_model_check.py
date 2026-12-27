"""The extractor reads the model check before the image call (8.00.00, G178).

Its bundle cannot import shared/model_config.py (powertools), so it reads the check's one row itself
(``SETTINGS#model_check`` / ``current``) and judges it with shared/model_pick.py's own rules: the resolved model
while the check lets it run, else the `documents` default, else a refusal in the check's words (``NO_MODEL``), with
no model call. Another release's row, ``-c modelCheckEnforce=false`` or a failed first read is no check (as before);
a failed later read keeps the verdicts last read (ruling A).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from shared import model_pick

from .conftest import (
    DOCUMENTS_DEFAULT_MODEL,
    OTHER_ALLOWED_MODEL,
    TEST_AGGREGATES_TABLE,
    png_header,
    written_attributes,
)

RAW_KEY = 'projects/proj_1/product_docs/raw/abc123'
RELEASE = '8.0.0'
CHECK_PK = model_pick.CHECK_KEY['pk']
GRANTS = Path(__file__).resolve().parents[3] / 'lib' / 'stacks' / 'core-product-doc-extractor.ts'


@pytest.fixture(autouse=True)
def _this_release(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('APP_VERSION', RELEASE)
    monkeypatch.delenv('MODEL_CHECK_ENFORCE', raising=False)


def _row(*pairs: tuple[str, str], release: str = RELEASE) -> dict:
    return {'pk': CHECK_PK, 'sk': 'current', 'release': release,
            'models': {model_id: {'status': status} for model_id, status in pairs}}


def _describe(extractor, wire, pending_doc, s3_event, check: object, **wired):
    """One PNG upload described with the check's row ``check`` (an exception: its read fails)."""
    image = png_header(400, 300)
    mocks = wire(body=image, doc=pending_doc('image/png'), **wired)
    extractor._clients[f'table:{TEST_AGGREGATES_TABLE}'].by_pk[CHECK_PK] = check
    extractor.lambda_handler(s3_event(f'{RAW_KEY}.png', size=len(image)))
    return mocks


def _counts(capsys) -> list[tuple[str, str]]:
    found = []
    for line in capsys.readouterr().out.splitlines():
        if '"CloudWatchMetrics"' in line and '"Surface"' in line:
            document = json.loads(line)
            metric = document['_aws']['CloudWatchMetrics'][0]['Metrics'][0]['Name']
            found.append((metric, document['Surface']))
    return found


def test_nothing_usable_fails_the_document_in_the_checks_words_with_no_model_call(
        extractor, wire, pending_doc, s3_event, capsys):
    check = _row((DOCUMENTS_DEFAULT_MODEL, 'no_access'))
    mocks = _describe(extractor, wire, pending_doc, s3_event, check)
    assert [w.get('status') for w in written_attributes(mocks['projects'])] == ['extracting', 'failed']
    assert written_attributes(mocks['projects'])[-1]['error'] == model_pick.NO_MODEL
    mocks['bedrock'].converse.assert_not_called()
    assert _counts(capsys) == [('ModelRefused', 'documents')]


def test_a_pick_that_stopped_passing_falls_to_the_documents_default_counted(
        extractor, wire, pending_doc, s3_event, capsys):
    check = _row((OTHER_ALLOWED_MODEL, 'no_quota'), (DOCUMENTS_DEFAULT_MODEL, 'available'))
    mocks = _describe(extractor, wire, pending_doc, s3_event, check,
                      settings={'surfaces': {'documents': OTHER_ALLOWED_MODEL}})
    assert mocks['bedrock'].converse.call_args.kwargs['modelId'] == DOCUMENTS_DEFAULT_MODEL
    assert written_attributes(mocks['projects'])[-1]['status'] == 'ready'
    assert _counts(capsys) == [('ModelCheckFall', 'documents')]


def test_a_passing_or_transient_model_is_sent_as_resolved_uncounted(extractor, wire, pending_doc, s3_event, capsys):
    check = _row((DOCUMENTS_DEFAULT_MODEL, 'quota_unknown'))
    mocks = _describe(extractor, wire, pending_doc, s3_event, check)
    assert mocks['bedrock'].converse.call_args.kwargs['modelId'] == DOCUMENTS_DEFAULT_MODEL
    assert _counts(capsys) == []


@pytest.mark.parametrize('check', [
    _row((DOCUMENTS_DEFAULT_MODEL, 'no_access'), release='7.999.0'),  # (another release's row: no check yet)
    None,  # (no row)
    RuntimeError('Throttled'),  # (a cold container's failed read: every model usable)
])
def test_no_check_sends_the_resolved_model_as_before(extractor, wire, pending_doc, s3_event, check):
    mocks = _describe(extractor, wire, pending_doc, s3_event, check)
    assert mocks['bedrock'].converse.call_args.kwargs['modelId'] == DOCUMENTS_DEFAULT_MODEL


def test_enforcement_off_reads_no_check(extractor, wire, pending_doc, s3_event, monkeypatch):
    monkeypatch.setenv('MODEL_CHECK_ENFORCE', 'false')
    mocks = _describe(extractor, wire, pending_doc, s3_event, _row((DOCUMENTS_DEFAULT_MODEL, 'no_access')))
    assert mocks['bedrock'].converse.call_args.kwargs['modelId'] == DOCUMENTS_DEFAULT_MODEL


def test_a_failed_later_read_keeps_the_verdicts_last_read(extractor, wire):
    wire()
    table = extractor._clients[f'table:{TEST_AGGREGATES_TABLE}']
    table.by_pk[CHECK_PK] = _row((DOCUMENTS_DEFAULT_MODEL, 'no_access'))
    assert extractor._check_verdicts() == {DOCUMENTS_DEFAULT_MODEL: False}
    table.by_pk[CHECK_PK] = RuntimeError('Throttled')
    assert extractor._check_verdicts() == {DOCUMENTS_DEFAULT_MODEL: False}


def test_the_read_is_the_check_rows_key_projected_to_what_the_grant_allows(extractor, wire):
    wire()
    table = extractor._clients[f'table:{TEST_AGGREGATES_TABLE}']
    asked: list[dict] = []
    original = table.get_item

    def recording(**kwargs):
        asked.append(kwargs)
        return original(**kwargs)
    table.get_item = recording
    extractor._check_verdicts()
    assert [call['Key'] for call in asked] == [model_pick.CHECK_KEY]
    projected = set(asked[0]['ExpressionAttributeNames'].values())
    granted = re.search(r"PRODUCT_DOC_CHECK_ATTRIBUTES = \[(.*?)\] as const", GRANTS.read_text('utf-8'), re.DOTALL)
    assert granted, 'PRODUCT_DOC_CHECK_ATTRIBUTES not found in core-product-doc-extractor.ts'
    assert projected == set(extractor._CHECK_READ_ATTRIBUTES) == {'release', 'models'}
    assert projected <= set(re.findall(r"'([^']+)'", granted.group(1)))


def test_the_refusal_and_its_env_are_shared_model_pick_s_and_model_config_s():
    from product_doc_extractor import handler
    from shared import model_config
    assert handler.NO_MODEL is model_pick.NO_MODEL
    assert handler.MODEL_CHECK_ENFORCE_ENV == model_config.MODEL_CHECK_ENFORCE_ENV
    assert (handler.MODEL_REFUSED_METRIC, handler.MODEL_CHECK_FALL_METRIC) == (
        model_config.MODEL_REFUSED_METRIC, model_config.MODEL_CHECK_FALL_METRIC)
    assert handler.METRICS_NAMESPACE == model_config.MODEL_CHECK_METRICS_NAMESPACE

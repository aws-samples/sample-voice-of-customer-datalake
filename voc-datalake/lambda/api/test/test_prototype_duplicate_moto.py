"""G234: a duplicated prototype gets its own pin form, widget and ``pin-submit-url``, as a new version does.

Against moto (real conditional puts and transactions), through ``projects.duplicate_document``, the function the
duplicate route (and the agent's duplicate step) calls: before 8.00.00 the copy was the source's object byte for byte,
so pins left on the copy went to the source's form, and the copy opened standalone got no ``connect-src`` (its object
carried no ``pin-submit-url``). The source's object and form are left as they were.
"""
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws
from moto_helpers import object_text, pk_sk_table

from shared.document_versions import persist_versioned_document, versioned_document_id
from shared.prototype_pins import (
    PIN_SUBMIT_URL_METADATA_KEY,
    WIDGET_START,
    inject_pin_widget,
    pin_form_id,
    pin_submit_url,
)
from shared.prototypes import prototype_s3_key

SOURCE = 'proj-src'
TARGET = 'proj-dst'
BUCKET = 'raw-data'
API_BASE = 'https://abcdefghij.execute-api.us-east-1.amazonaws.com/v1'


class World:
    def __init__(self, table: Any, pins: Any, s3: Any) -> None:
        self.table, self.pins, self.s3 = table, pins, s3

    def prototype(self) -> dict:
        """One built version of SOURCE: its row and its object, the widget naming its own form."""
        doc_id = versioned_document_id(SOURCE, 'prototype', 'job_1')
        html = inject_pin_widget('<!DOCTYPE html><html><body><h1>Checkout</h1></body></html>', pin_form_id(doc_id),
                                 pin_submit_url(pin_form_id(doc_id), API_BASE))
        self.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(SOURCE, doc_id, workspace=None), Body=html.encode())
        return persist_versioned_document(self.table, SOURCE, 'prototype', 'Checkout', 'job_1', {
            'content': '', 'prototype_format': 'html', 'created_at': '2026-05-01T00:00:00+00:00', 'job_id': 'job_1',
        }, workspace=None)

    def html(self, project_id: str, doc_id: str) -> str:
        return object_text(self.s3, BUCKET, prototype_s3_key(project_id, doc_id, workspace=None))

    def metadata(self, project_id: str, doc_id: str) -> dict:
        return self.s3.head_object(Bucket=BUCKET, Key=prototype_s3_key(project_id, doc_id, workspace=None))['Metadata']

    def form(self, form_id: str) -> dict | None:
        return self.pins.get_item(Key={'pk': 'FEEDBACK_FORM', 'sk': f'FORM#{form_id}'}).get('Item')

    def duplicate(self, document_id: str) -> str:
        from projects import duplicate_document

        return str(duplicate_document(SOURCE, document_id, TARGET, workspace=None)['document']['document_id'])


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> Iterator[World]:
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)
    monkeypatch.setenv('PIN_SUBMIT_API_BASE', API_BASE)
    with mock_aws():
        table = pk_sk_table('duplicate-projects')
        for project in (SOURCE, TARGET):
            table.put_item(Item={'pk': f'PROJECT#{project}', 'sk': 'META', 'project_id': project, 'document_count': 0})
        pins = pk_sk_table('duplicate-aggregates')
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        with patch('projects.projects_table', table), patch('projects.get_s3_client', return_value=s3), \
                patch('projects.get_aggregates_table', return_value=pins):
            yield World(table, pins, s3)


class TestADuplicatedPrototype:
    def test_its_widget_names_its_own_form_which_exists_never_the_sources(self, world):
        source = world.prototype()
        copy_id = world.duplicate(source['document_id'])

        html = world.html(TARGET, copy_id)
        assert ('<h1>Checkout</h1>' in html, html.count(WIDGET_START)) == (True, 1)
        assert f"formId: '{pin_form_id(copy_id)}'" in html
        assert pin_form_id(source['document_id']) not in html
        assert world.form(pin_form_id(copy_id)) is not None

    def test_its_object_names_its_own_submit_url_for_the_prototype_csp(self, world):
        copy_id = world.duplicate(world.prototype()['document_id'])

        assert world.metadata(TARGET, copy_id)[PIN_SUBMIT_URL_METADATA_KEY] == pin_submit_url(pin_form_id(copy_id),
                                                                                              API_BASE)

    def test_the_source_is_left_as_it_was_and_a_retry_is_the_same_copy(self, world):
        source = world.prototype()
        before = world.html(SOURCE, source['document_id'])

        first = world.duplicate(source['document_id'])
        assert world.duplicate(source['document_id']) == first
        assert world.html(SOURCE, source['document_id']) == before

"""The product extract's answer when the schema is not there to hold it (7.112.00): the request asked again without its
schema on Bedrock's own refusal of it only (shared/product_extract_model.py ``_FORMAT_WORDS``), that answer read in the
shape the prompt alone gets back (shared/product_extract.py ``validated``), and ``current_state`` read in any case,
since the schema leaves it a string."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from shared import model_fallback
from shared.product_extract import Source, validated
from shared.product_extract_model import ExtractCall, stream_answer
from shared.product_proposals import FIELD_ORDER, ContextState

SONNET55 = 'global.anthropic.claude-sonnet-5-5'
SCHEMA = {'type': 'object', 'properties': {}, 'additionalProperties': False}
CALL = ExtractCall(system='Rules', content=({'text': 'Sources'},), effort='max', schema=SCHEMA)
DECK = Source('S1', 'doc_deck', 'deck.pdf', 'file', 'PDF', text='Orbit plans team trips for remote companies.')
#: An entry as the answer gives it, citing the deck word for word.
CITED = {'status': 'proposed', 'confidence': 'high', 'note': '',
         'citations': [{'source_id': 'S1', 'quote': 'Orbit plans team trips', 'page': None}]}


@pytest.fixture(autouse=True)
def _no_cooldowns():
    model_fallback.cooldown_until.clear()
    yield
    model_fallback.cooldown_until.clear()


class Bedrock:
    """``converse_stream``: raises ``refusal`` on the first call, then answers an empty JSON object's stream."""

    def __init__(self, refusal: ClientError) -> None:
        self.refusal, self.calls = refusal, []

    def converse_stream(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        if len(self.calls) == 1:
            raise self.refusal
        return {'stream': [{'contentBlockDelta': {'delta': {'text': '{}'}}},
                           {'messageStop': {'stopReason': 'end_turn'}}]}


def _refused(message: str) -> Bedrock:
    """Bedrock refusing the first request with a ValidationException saying ``message``."""
    return Bedrock(ClientError({'Error': {'Code': 'ValidationException', 'Message': message}}, 'ConverseStream'))


def _ask(client: Bedrock) -> None:
    with patch('shared.product_extract_model.usage_meter.log_stream_usage'):
        stream_answer(client, CALL, (SONNET55,), deadline=1_000.0, on_beat=lambda _fraction: None, clock=lambda: 0.0)


def _state() -> ContextState:
    return ContextState(values=dict.fromkeys(FIELD_ORDER, ''), stored={}, meta={}, exists=False, has_meta=False,
                        updated_at=None)


class TestTheSchemasRefusal:
    @pytest.mark.parametrize('message', [
        ('Malformed input request: #/messages/0/content/1: expected type: JSONObject, found: JSONArray, please reformat '
         'your input and try again.'),
        'The format of the value at messages.0.content.1.document.format is invalid.',
        'Unsupported image format: image/bmp',
        'The tool schema of a tool named in toolConfig is not valid JSON.',
    ], ids=['reformat-your-input', 'a-documents-format', 'an-images-format', 'a-tool-schema'])
    def test_a_validation_error_that_only_names_a_format_or_a_tool_schema_is_not_asked_again(self, message):
        # Review N1 (7.109.01 gate, commit): `format` and `tool schema` were matched anywhere in the message, so any
        # ValidationException naming a format (Bedrock's "please reformat your input" among them) was taken for the
        # schema's refusal and asked again without it.
        client = _refused(message)
        with pytest.raises(ClientError):
            _ask(client)
        assert len(client.calls) == 1

    @pytest.mark.parametrize('message', [
        'output_config.format: Extra inputs are not permitted',
        ('Malformed input request: #: extraneous key [output_config] is not permitted, please reformat your input and '
         'try again.'),
        'output_config.format.type: Input should be json_schema',
        ('The model returned the following errors: The compiled grammar is too large, which would cause performance '
         'issues. Simplify your tool schemas or reduce the number of strict tools.'),
    ], ids=['the-format-field', 'the-output-config-key', 'the-formats-type', 'the-compiled-grammar'])
    def test_bedrocks_refusal_of_the_schema_is_asked_again_without_it_once(self, message):
        client = _refused(message)
        _ask(client)
        assert [call['additionalModelRequestFields']['output_config'] for call in client.calls] == [
            {'effort': 'max', 'format': {'type': 'json_schema', 'schema': SCHEMA}}, {'effort': 'max'}]


class TestTheKeyedFields:
    def test_an_answer_the_schema_did_not_hold_may_key_its_fields_by_field(self):
        # Review Q1 (7.105.01 gate): on the schema-less fallback the model may answer 7.104.00's shape, the current
        # form's, `fields` keyed by field, and every field read as a gap.
        raw = {'fields': {'product_name': {**CITED, 'value': 'Orbit'}, 'pricing': {**CITED, 'value': '9 dollars'},
                          'one_liner': 'Orbit plans team trips'}}
        fields, _questions = validated(raw, (DECK,), _state(), structured=False)
        assert (fields['product_name']['status'], fields['product_name']['value']) == ('proposed', 'Orbit')
        assert {fields[name]['status'] for name in FIELD_ORDER if name != 'product_name'} == {'gap'}

    def test_the_array_is_read_on_the_fallback_too(self):
        raw = {'fields': [{'field': 'product_name', **CITED, 'value': 'Orbit'}]}
        fields, _questions = validated(raw, (DECK,), _state(), structured=False)
        assert fields['product_name']['value'] == 'Orbit'

    def test_an_answer_the_schema_held_is_read_as_the_schemas_array_only(self):
        fields, _questions = validated({'fields': {'product_name': {**CITED, 'value': 'Orbit'}}}, (DECK,), _state())
        assert {entry['status'] for entry in fields.values()} == {'gap'}


class TestTheStateInAnyCase:
    @pytest.mark.parametrize(('value', 'state'), [('GA', 'ga'), (' Beta ', 'beta'), ('MVP', 'mvp'), ('Mature', 'mature')],
                             ids=['upper-case', 'spaces-around', 'upper-case-mvp', 'title-case'])
    def test_a_lifecycle_state_in_another_case_or_with_spaces_is_that_state(self, value, state):
        # Review Q2 (7.105.01 gate): the schema leaves current_state a string (7.109.01), and a cited "GA" was read as
        # a gap, so the Questions card asked the team for a state its source gave.
        fields, _questions = validated({'fields': [{'field': 'current_state', **CITED, 'value': value}]}, (DECK,),
                                       _state())
        assert (fields['current_state']['status'], fields['current_state']['value']) == ('proposed', state)

    @pytest.mark.parametrize('value', ['launched', 'G A', 'general availability', ''],
                             ids=['another-word', 'split', 'spelled-out', 'empty'])
    def test_any_other_value_is_still_a_gap(self, value):
        fields, _questions = validated({'fields': [{'field': 'current_state', **CITED, 'value': value}]}, (DECK,),
                                       _state())
        assert fields['current_state']['status'] == 'gap'

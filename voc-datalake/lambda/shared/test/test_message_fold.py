"""G208 (8.00.00): a producer's unknown queue-message fields are folded into ``metadata`` BEFORE the source policy
redacts (shared/message_fold.py, shared/source_policy.py ``quiet_policy``), within bounds; and a rating of 0 is no
rating (shared/ingest_schemas.py ``zero_rating_is_no_rating``)."""
from __future__ import annotations

import pytest

from shared.ingest_schemas import MAX_METADATA_VALUE_LENGTH, MessageValidationError, validate_message
from shared.message_fold import MAX_FOLDED_BYTES, MAX_FOLDED_FIELDS, MAX_FOLDED_KEY_LENGTH, fold_unknown_fields
from shared.source_policy import apply_source_policy
from shared.source_profiles import profile_for

NOW = '2026-01-15T10:00:00+00:00'


def _profile(pii: str) -> dict:
    return {**profile_for([], 'support_tickets', default_pii=None), 'pii': pii}


def _message(**extra: object) -> dict:
    return {'id': 'm1', 'source_platform': 'support_tickets', 'created_at': NOW, 'text': 'The parcel was late.',
            'metadata': {'plan': 'pro'}, **extra}


class TestFoldedBeforeTheRedaction:
    @pytest.mark.parametrize('pii', ['redact', 'summary_only'])
    def test_a_folded_field_is_redacted_like_every_metadata_value(self, pii):
        """On the old code the field stayed top-level, unredacted, and the processor refused the whole message."""
        out = apply_source_policy(_message(reviewer_note='write to jane@example.com'), _profile(pii))

        assert out is not None
        assert 'reviewer_note' not in out
        assert out['metadata']['reviewer_note'] == 'write to [EMAIL]'
        assert out['metadata']['plan'] == 'pro'
        assert 'jane@example.com' not in str(out)

    def test_a_folded_author_key_is_dropped_by_the_redaction(self):
        out = apply_source_policy(_message(author_name='Jane Doe'), _profile('redact'))

        assert out is not None
        assert 'author_name' not in out
        assert 'author_name' not in out['metadata']

    def test_a_folded_email_is_lower_cased_so_an_erasure_by_email_matches_it(self):
        out = apply_source_policy(_message(email='Jane@Example.com'), _profile('allow'))

        assert out is not None
        assert out['metadata']['email'] == 'jane@example.com'

    @pytest.mark.parametrize('pii', ['allow', 'redact', 'summary_only'])
    def test_the_policys_message_then_passes_the_queues_schema(self, pii):
        out = apply_source_policy(_message(store='Berlin', visits=3, verified=True, extra_note=None), _profile(pii))

        assert out is not None
        stored = validate_message(out).model_dump(exclude_none=True)
        assert stored['metadata']['store'] == 'Berlin'
        assert stored['metadata']['visits'] == 3

    def test_a_message_with_only_declared_fields_is_unchanged(self):
        message = _message()
        assert fold_unknown_fields(message) == message

    def test_the_input_is_never_mutated(self):
        message = _message(store='Berlin')
        fold_unknown_fields(message)
        assert message == _message(store='Berlin')

    def test_a_message_without_metadata_gets_one(self):
        message = {key: value for key, value in _message(store='Berlin').items() if key != 'metadata'}
        assert fold_unknown_fields(message)['metadata'] == {'store': 'Berlin'}


class TestTheBound:
    def test_at_most_twenty_fields_are_folded(self):
        extra = {f'field_{n:02d}': n for n in range(MAX_FOLDED_FIELDS + 5)}
        out = fold_unknown_fields(_message(**extra))

        folded = {key for key in out['metadata'] if key.startswith('field_')}
        assert len(folded) == MAX_FOLDED_FIELDS
        assert not any(key.startswith('field_') for key in out)

    def test_a_long_string_is_cut_to_the_metadata_value_bound(self):
        out = fold_unknown_fields(_message(note='x' * (MAX_METADATA_VALUE_LENGTH + 50)))
        assert out['metadata']['note'] == 'x' * MAX_METADATA_VALUE_LENGTH

    def test_the_folded_bytes_stop_at_their_bound(self):
        extra = {f'note_{n:02d}': 'y' * MAX_METADATA_VALUE_LENGTH for n in range(MAX_FOLDED_FIELDS)}
        out = fold_unknown_fields(_message(**extra))

        folded = {key: value for key, value in out['metadata'].items() if key.startswith('note_')}
        assert 0 < len(folded) < MAX_FOLDED_FIELDS
        assert sum(len(key) + len(value) for key, value in folded.items()) <= MAX_FOLDED_BYTES

    @pytest.mark.parametrize('value', [{'nested': 'map'}, ['a', 'list'], {'deep': {'er': 1}}])
    def test_a_nested_value_is_left_out(self, value):
        out = fold_unknown_fields(_message(shape=value))
        assert 'shape' not in out
        assert 'shape' not in out['metadata']

    def test_a_name_over_the_key_bound_is_left_out(self):
        name = 'k' * (MAX_FOLDED_KEY_LENGTH + 1)
        out = fold_unknown_fields(_message(**{name: 'v'}))
        assert name not in out
        assert name not in out['metadata']

    @pytest.mark.parametrize('name', ['plan', 'custom_fields', 'form_answers', 'participant'])
    def test_a_field_never_overwrites_a_metadata_key_or_takes_a_declared_one(self, name):
        out = fold_unknown_fields(_message(**{name: 'forged'}))
        assert out['metadata'].get(name) != 'forged'
        assert name not in out

    def test_a_metadata_that_is_not_a_map_leaves_the_message_as_it_is(self):
        message = _message(metadata='not a map', store='Berlin')
        assert fold_unknown_fields(message) == message


class TestARatingOfZero:
    @pytest.mark.parametrize('rating', [0, 0.0, '0', ' 0.0 '])
    def test_zero_is_no_rating_and_the_review_is_kept(self, rating):
        """On the old code ``ge=1`` refused the whole message."""
        message = validate_message(_message(rating=rating))
        assert message.rating is None
        assert 'rating' not in message.model_dump(exclude_none=True)

    @pytest.mark.parametrize('rating', [-1, 0.5, '0.5'])
    def test_any_other_value_below_the_scale_is_still_refused(self, rating):
        with pytest.raises(MessageValidationError, match='rating'):
            validate_message(_message(rating=rating))

    @pytest.mark.parametrize('rating', [1, 4.5, '3'])
    def test_a_rating_on_the_scale_is_kept(self, rating):
        assert validate_message(_message(rating=rating)).rating == float(rating)

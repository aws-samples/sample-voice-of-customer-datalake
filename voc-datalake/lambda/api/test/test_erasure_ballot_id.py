"""``POST /settings/erasure`` takes a room vote's ballot id (8.01.00, G85; api/settings_handler.py ``_erasure_target``).

The vote page shows the voter their ballot's id; an admin erases that anonymous ballot by it (``field: 'ballot_id'``,
jobs/retention/room_ballots.py). Only the id's own shape is taken (32 hex characters, as the vote page shows it, any
case), never with a source.
"""
from __future__ import annotations

import pytest

import settings_handler
from shared.exceptions import ValidationError

BALLOT = '0123456789abcdef0123456789abcdef'


def test_a_ballot_id_is_taken_as_the_vote_page_shows_it():
    assert settings_handler._erasure_target({'field': 'ballot_id', 'value': f' {BALLOT.upper()} '}, None) == (
        'ballot_id', BALLOT, None)


@pytest.mark.parametrize('body', [
    {'field': 'ballot_id', 'value': BALLOT[:-1]},
    {'field': 'ballot_id', 'value': f'{BALLOT}#x'},
    {'field': 'ballot_id', 'value': BALLOT, 'source': 'web'},
])
def test_anything_else_is_refused(body):
    with pytest.raises(ValidationError, match='ballot_id must be'):
        settings_handler._erasure_target(body, None)


def test_the_fields_list_names_it():
    with pytest.raises(ValidationError, match='ballot_id'):
        settings_handler._erasure_target({'field': 'name', 'value': 'x'}, None)

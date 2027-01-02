"""The `source_platform` an app connector's reviews are stored under, as the save route answers it.

A plan's `create_app_connector` step outputs it (`{{s1.source_platform}}`), so a later step scopes a persona or
document job to the source that will hold the connector's reviews, not to a guess. The plugins write the same value
(`source_platform_override`); each plugin's own test pins that against `app_source_platform`.
"""
import pytest

from shared.ingest_schemas import stored_source_platform
from shared.source_platforms import app_source_platform
from shared.test.stored_key_fixtures import stored_key


@pytest.mark.parametrize(('source', 'expected'), [
    ('app_reviews_ios', 'Example Air_iOS'),
    ('app_reviews_android', 'Example Air_Android'),
])
def test_an_app_review_connector_is_its_name_and_platform(source, expected):
    assert app_source_platform(source, {'app_name': '  Example Air '}) == expected


def test_a_web_reviews_target_is_its_minted_source_id():
    target = {'app_name': 'Example Air', 'url': 'https://www.trustpilot.com/review/example.com',
              'source_id': 'web_trustpilot_example_air'}
    assert app_source_platform('web_reviews', target) == 'web_trustpilot_example_air'


@pytest.mark.parametrize(('source', 'config'), [
    ('app_reviews_ios', {'app_name': '   '}),
    ('app_reviews_android', {}),
    ('app_reviews_ios', {'app_name': 7}),
    ('web_reviews', {'app_name': 'Example Air'}),
    ('web_reviews', {'source_id': 'not a source id'}),
    ('s3_import', {'app_name': 'Example Air'}),
])
def test_none_when_the_config_names_no_source(source, config):
    assert app_source_platform(source, config) is None


def test_the_name_is_the_key_the_ingest_schema_stores():
    """Full-width letters fold and a zero-width space goes, as in the stored `source_platform`."""
    assert app_source_platform('app_reviews_ios', {'app_name': '\uff25xample\u200b Air'}) == 'Example Air_iOS'


def test_a_control_character_goes_before_the_name_is_normalised():
    """The ingest schema strips controls first, so an accent after one composes: e + U+0301 becomes U+00E9."""
    assert app_source_platform('app_reviews_ios', {'app_name': 'Caf' + 'e\x01\u0301'}) == 'Caf\u00e9_iOS'


@pytest.mark.parametrize('name', ['\x01', '\u200b', ' \x01\u200b '])
def test_none_for_a_name_of_invisible_characters_only(name):
    """`str.strip` keeps them, but the stored key drops them: the reviews would land under a bare `_iOS`."""
    assert app_source_platform('app_reviews_ios', {'app_name': name}) is None


@pytest.mark.parametrize('name', ['Example #1', 'x' * 300])
def test_none_for_a_name_its_reviews_could_never_be_stored_under(name):
    assert app_source_platform('app_reviews_android', {'app_name': name}) is None


# Names the schema changes or refuses: controls before a combining mark, full-width, zero-width, NFKC expansion,
# the key separator (plain and full-width), padding, blank once cleaned, and the length bound either side.
TRICKY = ['Caf' + 'e\x01\u0301', '\uff25xample\u200b Air', 'a\uff03b', 'a#b', '  pad  ', '\x01\x02', '\u200b',
          '\ufdfa' * 15, 'x' * 256, 'x' * 257, 'ok\x7f', 'tab\tname',
          'x' * 256 + '\x01', ' ' + 'x' * 256]  # the length bound is the raw value's, before the strip


@pytest.mark.parametrize('raw', TRICKY)
def test_the_key_is_the_one_an_ingest_message_stores(raw):
    """`stored_source_platform` is IngestMessage's own chain: the same key, or refused by both."""
    try:
        answered = stored_source_platform(raw)
    except ValueError:
        answered = None
    assert answered == stored_key(raw)

"""An app-review connector's optional review locale (8.00.00): ``lang`` and ``country`` stored in one shape."""
import pytest

from shared.app_review_locale import with_review_locale

APP = {'id': 'a1', 'app_name': 'Example Air', 'package_name': 'com.exampleair.app'}


def test_a_connector_that_names_no_locale_is_unchanged():
    assert with_review_locale(APP) == APP


@pytest.mark.parametrize(('lang', 'country', 'stored'), [
    ('ko', 'kr', {'lang': 'ko', 'country': 'kr'}),
    ('  KO ', 'KR', {'lang': 'ko', 'country': 'kr'}),
    ('pt_BR', 'br', {'lang': 'pt-br', 'country': 'br'}),
    ('ko', '', {'lang': 'ko'}),
    ('', 'kr', {'country': 'kr'}),
    ('  ', None, {}),
])
def test_a_locale_is_trimmed_lower_cased_and_a_blank_half_dropped(lang, country, stored):
    assert with_review_locale({**APP, 'lang': lang, 'country': country}) == {**APP, **stored}


@pytest.mark.parametrize(('field', 'value', 'says'), [
    ('lang', 'korean', 'lang must be a language code'),
    ('lang', 'k', 'lang must be a language code'),
    ('lang', 'ko kr', 'lang must be a language code'),
    ('country', 'kor', 'country must be a two-letter country code'),
    ('country', 'k1', 'country must be a two-letter country code'),
    ('country', 7, 'country must be text'),
])
def test_anything_else_is_refused_naming_the_field(field, value, says):
    with pytest.raises(ValueError, match=says):
        with_review_locale({**APP, field: value})

"""A source named outside the id format binds to its key, the same way everywhere (8.00.00, G216).

A scraper writes its NAME as ``source_platform`` (``Shop Reviews``), which no profile id can spell. Before 8.00.00 it
could have no profile until renamed, and a profile, the restricted-source rule and an access list each compared the
raw name. Now all three match through ``shared.source_keys.source_key``: an item is never hidden under one form of
its name and shown under the other.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import ClassVar

import pytest

from shared.category_access import CategoryScope, admits_item, admits_source, resolve_scope
from shared.project_access import Caller
from shared.source_keys import SOURCE_ID_RE, source_key, source_key_or_name
from shared.source_profiles import (
    ID_FORMAT_MESSAGE,
    PII_REDACT,
    PII_SUMMARY_ONLY,
    profile_for,
    validate_source_profiles,
)

#: The cases the assistant and the web app pin too (schemas/source-key-cases.json): one rule, three places.
CASES = json.loads((Path(__file__).resolve().parents[3] / 'schemas' / 'source-key-cases.json').read_text())['cases']

#: The two forms of one scraper's name, as its items may carry them.
FORMS = ('Shop Reviews', 'shop_reviews')


@pytest.mark.parametrize('case', CASES, ids=[repr(case['input']) for case in CASES])
def test_the_shared_cases(case):
    assert source_key(case['input']) == case['output']


def test_an_id_saved_before_is_its_own_key():
    # (the widening is additive: every id in the format matches exactly what it matched)
    for source_id in ('webscraper', 'feedback_form', 'a--b_', 'x' * 48):
        assert SOURCE_ID_RE.match(source_id)
        assert source_key(source_id) == source_id


def test_a_name_without_a_key_matches_only_itself():
    assert (source_key_or_name('日本語'), source_key_or_name(None), source_key_or_name(3)) == ('日本語', '', '')


class TestTheProfile:
    PROFILES: ClassVar = [{'id': 'shop_reviews', 'label': 'Shop', 'pii': PII_SUMMARY_ONLY, 'restricted': True}]

    @pytest.mark.parametrize('name', FORMS)
    def test_either_form_of_the_name_takes_the_profile_of_its_key(self, name):
        profile = profile_for(self.PROFILES, name, default_pii=None)
        assert (profile['id'], profile['pii'], profile['restricted']) == ('shop_reviews', PII_SUMMARY_ONLY, True)

    def test_a_profile_of_exactly_the_name_wins_over_one_of_its_key(self):
        # (only an id in the format can be saved, so the exact one is the name itself in the format)
        profiles = [*self.PROFILES, {'id': 'shop', 'pii': PII_REDACT}]
        assert profile_for(profiles, 'shop', default_pii=None)['pii'] == PII_REDACT

    def test_a_name_whose_key_has_no_profile_takes_the_defaults(self):
        assert profile_for(self.PROFILES, 'Other Shop', default_pii=PII_REDACT)['id'] == 'Other Shop'

    def test_a_save_of_a_name_outside_the_format_says_which_id_it_binds_through(self):
        with pytest.raises(ValueError, match=r'.') as refused:
            validate_source_profiles([{'id': 'Shop Reviews'}], [])
        assert str(refused.value) == (f'{ID_FORMAT_MESSAGE}; a source named "Shop Reviews" takes the profile id '
                                      f'"shop_reviews"')

    def test_a_save_of_a_name_with_no_key_says_only_the_format(self):
        with pytest.raises(ValueError, match=r'.') as refused:
            validate_source_profiles([{'id': '!!!'}], [])
        assert str(refused.value) == ID_FORMAT_MESSAGE


class TestTheAccessRules:
    """The restricted-source filter and an access list's grants, both forms of one name."""

    CALLER = Caller(subject='viewer-1')

    @pytest.mark.parametrize('name', FORMS)
    def test_a_restricted_source_is_hidden_under_either_form(self, name):
        scope = resolve_scope(self.CALLER, None, (), frozenset({'shop_reviews'}))
        assert admits_item(scope, {'category': 'delivery', 'source_platform': name}) is False

    @pytest.mark.parametrize('name', FORMS)
    def test_a_granted_source_is_shown_under_either_form(self, name):
        scope = resolve_scope(self.CALLER, {'sources': ['shop_reviews']}, ())
        assert admits_item(scope, {'category': 'delivery', 'source_platform': name}) is True

    @pytest.mark.parametrize('scope', [
        CategoryScope(all=True, source_allow=frozenset({'shop_reviews'})),
        CategoryScope(all=True, source_deny=frozenset({'shop_reviews'})),
        CategoryScope(all=True, source_allow=frozenset({'web'})),
        CategoryScope(all=True, source_deny=frozenset({'web'})),
    ], ids=['granted', 'restricted', 'another-granted', 'another-restricted'])
    def test_both_forms_always_fall_on_the_same_side(self, scope):
        assert admits_source(scope, FORMS[0]) == admits_source(scope, FORMS[1])

    def test_another_source_is_untouched(self):
        scope = CategoryScope(all=True, source_deny=frozenset({'shop_reviews'}))
        assert (admits_source(scope, 'web'), admits_source(scope, 'Web Shop')) == (True, True)

"""`shared/usefulness.py`: the deterministic usefulness band (docs/data-quality.md)."""
from pathlib import Path

import pytest

from shared.feedback_types import feedback_type_dimension
from shared.usefulness import (
    BAND_RANK,
    CJK_CHARS_PER_WORD,
    CONCRETE_TYPES,
    CUE_ANYWHERE_LANGUAGES,
    CUE_FALLBACK_LANGUAGE,
    DETAILED_WORDS,
    HIGH_POINTS,
    LONG_WORDS,
    MEDIUM_POINTS,
    MIN_CHARS,
    MIN_WORDS,
    PRODUCT_CUE_WORDS,
    SPECIFIC_TERMS,
    USEFULNESS_BANDS,
    USEFULNESS_UNRATED,
    cue_language,
    has_product_cue,
    item_usefulness,
    stored_band,
    usefulness_band,
)

DETAILED = ' '.join(['word'] * DETAILED_WORDS)
LONG = ' '.join(['word'] * LONG_WORDS)
SPECIFIC_BUG = 'Since version 4.2 the app crashes every time I open settings, lost two bookings already'

# (text, problem_summary, feedback_type, expected band)
CASES = [
    # Near-empty or boilerplate: low whatever the enrichment says.
    ('', None, None, 'low'),
    ('   ', 'A summary', 'bug', 'low'),
    ('Great!', None, 'praise', 'low'),
    ('ok', 'Customer says ok', None, 'low'),
    ('N/A', None, None, 'low'),
    ('Love it!!!', None, None, 'low'),
    ('Thank you.', None, None, 'low'),
    ('Very   bad', 'Unhappy', 'bug', 'low'),
    ('it is bad', 'Unhappy', 'bug', 'low'),  # under MIN_CHARS
    # Long enough but nothing concrete: still low.
    ('Really friendly people all round', None, 'praise', 'low'),
    # One signal: medium.
    ('The checkout keeps spinning forever', None, 'praise', 'medium'),
    ('I paid 40 euros for nothing at all', None, 'other', 'medium'),
    ('Please make it better for me', None, 'feature_request', 'medium'),
    ('Please make it better for me', 'Asks for improvements', None, 'medium'),
    (DETAILED, None, None, 'medium'),
    # Two signals: medium.
    ('The app crashes all the time now', None, 'bug', 'medium'),
    # Three or more: high.
    (SPECIFIC_BUG, 'Crash on settings', 'bug', 'high'),
    (LONG, None, 'question', 'high'),
    ('Flight EX123 was delayed 5 hours and nobody told us anything', None, 'service_failure', 'high'),
]


class TestBand:
    @pytest.mark.parametrize(('text', 'summary', 'feedback_type', 'expected'), CASES)
    def test_each_review_lands_in_its_band(self, text, summary, feedback_type, expected):
        assert usefulness_band(text, problem_summary=summary, feedback_type=feedback_type) == expected

    @pytest.mark.parametrize('text', [None, 42, ['a list'], {'text': 'x'}])
    def test_a_text_that_is_not_a_string_is_low(self, text):
        assert usefulness_band(text) == 'low'

    def test_it_is_deterministic(self):
        assert {usefulness_band(SPECIFIC_BUG, feedback_type='bug') for _ in range(5)} == {'high'}

    def test_praise_and_other_are_not_concrete_even_with_a_summary(self):
        text = 'Really friendly people all round'
        assert usefulness_band(text, problem_summary='Something', feedback_type='praise') == 'low'
        assert usefulness_band(text, problem_summary='Something', feedback_type=None) == 'medium'

    def test_every_problem_request_or_question_type_is_concrete(self):
        values = {value['name'] for value in feedback_type_dimension()['values']}
        assert values - CONCRETE_TYPES == {'praise', 'other'}
        assert values >= CONCRETE_TYPES

    def test_the_thresholds_are_ordered(self):
        assert MIN_WORDS < DETAILED_WORDS < LONG_WORDS
        assert 0 < MEDIUM_POINTS < HIGH_POINTS
        assert MIN_CHARS > 0


class TestUnspacedScripts:
    """Untranslated text in a script without spaces between words is not near-empty by default."""

    JAPANESE = 'アプリを開くたびにクラッシュします。バージョン4.2から設定画面が使えません。'

    def test_a_detailed_japanese_review_is_not_low(self):
        assert usefulness_band(self.JAPANESE) == 'medium'
        assert usefulness_band(self.JAPANESE, feedback_type='bug') == 'high'

    def test_a_short_chinese_review_naming_an_issue_passes_the_floor(self):
        # 9 ideographs: one "word" under the old \w+ count, now 5 words and 18 weighted chars.
        assert usefulness_band('登录后应用一直崩溃', feedback_type='bug') == 'medium'
        assert usefulness_band('登录后应用一直崩溃') == 'low'

    def test_a_two_character_review_stays_near_empty(self):
        assert usefulness_band('很好', feedback_type='bug') == 'low'

    def test_each_word_of_unspaced_text_counts_toward_the_length_points(self):
        detailed = '字' * (DETAILED_WORDS * CJK_CHARS_PER_WORD)
        just_short = '字' * (DETAILED_WORDS * CJK_CHARS_PER_WORD - CJK_CHARS_PER_WORD)
        assert usefulness_band(detailed) == 'medium'
        assert usefulness_band(just_short) == 'low'

    def test_latin_word_counting_is_unchanged_next_to_ideographs(self):
        # Mixed text: the Latin words and the ideographs both count.
        assert usefulness_band('ok 好') == 'low'
        assert usefulness_band('Login 登录失败了', feedback_type='bug') == 'medium'


# The SPA's UI languages: one locale folder each (voc-datalake/frontend/public/locales/).
LOCALES = Path(__file__).resolve().parents[3] / 'frontend' / 'public' / 'locales'
UI_LANGUAGES = ('de', 'en', 'es', 'fr', 'ja', 'ko', 'pl', 'pt', 'zh')

# (language, a short review naming a product term in that language and nothing else that scores: no number, under
# DETAILED_WORDS words, no type). Read in its own language it earns the product-term point (medium); read with the
# English words, which none of these holds, it earns nothing (low).
CUE_REVIEWS = [
    ('de', 'Die App stürzt beim Bezahlen ständig ab'),
    ('es', 'No me llega el reembolso desde hace semanas'),
    ('fr', 'Impossible de récupérer mon remboursement auprès du service client'),
    ('pt', 'O aplicativo trava sempre que abro o carrinho'),
    ('pl', 'Aplikacja wywala błąd przy każdej płatności kartą'),
    ('ja', 'アプリを開くと毎回エラーが出て困っています'),
    ('zh', '每次付款都失败\uff0c客服也不回复'),   # (a fullwidth comma, as Chinese writes it)
    ('ko', '결제 오류 때문에 주문을 못 하고 있어요'),
]
# The same kind of review with no product term in its language: low either way.
PLAIN_REVIEWS = [
    ('de', 'Die Leute sind immer sehr freundlich gewesen'),
    ('es', 'La gente siempre fue muy amable conmigo'),
    ('fr', 'Les gens ont toujours été très aimables'),
    ('pt', 'As pessoas sempre foram muito simpáticas comigo'),
    ('pl', 'Ludzie zawsze byli bardzo mili i uprzejmi'),
    ('ja', '皆さんいつもとても親切で嬉しいです'),
    ('zh', '大家一直都非常友好热情'),
    ('ko', '사람들이 항상 정말 친절했어요'),
]


class TestCueWordsPerLanguage:
    """(8.00.00, G230) The product-term point reads a fixed table of cue words per UI language."""

    def test_the_table_has_exactly_the_ui_languages(self):
        assert set(PRODUCT_CUE_WORDS) == set(UI_LANGUAGES)
        assert CUE_FALLBACK_LANGUAGE == 'en'
        assert PRODUCT_CUE_WORDS['en'] == SPECIFIC_TERMS

    def test_the_table_follows_the_spa_locale_folders(self):
        if not LOCALES.is_dir():
            pytest.skip('the frontend is not next to this checkout')
        assert {entry.name for entry in LOCALES.iterdir() if entry.is_dir()} == set(PRODUCT_CUE_WORDS)

    @pytest.mark.parametrize('language', sorted(set(UI_LANGUAGES) - {'en'}))
    def test_each_language_has_its_own_words_not_the_english_ones(self, language):
        words = PRODUCT_CUE_WORDS[language]
        assert len(words) >= 40
        assert len(set(words)) == len(words)
        assert all(word == word.lower() and word.strip() == word and word for word in words)
        shared = set(words) & set(SPECIFIC_TERMS)
        assert len(shared) <= len(words) // 10, shared

    @pytest.mark.parametrize(('language', 'text'), CUE_REVIEWS)
    def test_a_review_naming_a_product_term_in_its_language_earns_the_point(self, language, text):
        assert has_product_cue(text, language)
        assert usefulness_band(text, language=language) == 'medium'

    @pytest.mark.parametrize('text', [text for _language, text in CUE_REVIEWS])
    def test_the_same_review_read_with_the_english_words_does_not(self, text):
        assert not has_product_cue(text, 'en')
        assert usefulness_band(text) == 'low'
        assert usefulness_band(text, language='en') == 'low'

    @pytest.mark.parametrize(('language', 'text'), PLAIN_REVIEWS)
    def test_a_review_with_no_product_term_in_its_language_stays_low(self, language, text):
        assert not has_product_cue(text, language)
        assert usefulness_band(text, language=language) == 'low'

    @pytest.mark.parametrize(('language', 'text'), CUE_REVIEWS)
    def test_a_type_and_the_cue_together_are_two_points(self, language, text):
        assert usefulness_band(text, language=language, feedback_type='bug') == 'medium'
        assert usefulness_band(f'{text} 42', language=language, feedback_type='bug') == 'high'

    @pytest.mark.parametrize(('raw', 'expected'), [
        ('es', 'es'), ('ES', 'es'), ('pt-BR', 'pt'), ('pt_PT', 'pt'), ('zh-TW', 'zh'), (' de ', 'de'),
        ('it', 'en'), ('', 'en'), (None, 'en'), (42, 'en'), ('und', 'en'),
    ])
    def test_the_language_is_its_primary_subtag_with_english_as_the_fallback(self, raw, expected):
        assert cue_language(raw) == expected

    def test_a_language_without_a_table_is_read_with_the_english_words(self):
        assert usefulness_band('Il refund non arriva mai', language='it') == 'medium'
        assert usefulness_band('Il rimborso non arriva mai', language='it') == 'low'

    def test_traditional_chinese_is_read_with_the_chinese_table(self):
        assert usefulness_band('退款一直都沒有收到', language='zh-TW') == 'medium'

    def test_a_cue_starts_a_word_in_a_spaced_language(self):
        # `pago` (a payment) starts `pagos`; inside `apago` (I switch off) it is not a cue.
        assert has_product_cue('Mis pagos nunca llegan', 'es')
        assert not has_product_cue('Siempre apago el teléfono', 'es')

    @pytest.mark.parametrize('language', sorted(CUE_ANYWHERE_LANGUAGES))
    def test_a_cue_matches_inside_running_text_where_words_run_together(self, language):
        cue = PRODUCT_CUE_WORDS[language][0]
        assert has_product_cue(f'前後{cue}前後', language)

    def test_case_is_ignored(self):
        assert has_product_cue('ZAHLUNG fehlgeschlagen', 'de')
        assert has_product_cue('BŁĄD przy logowaniu', 'pl')

    @pytest.mark.parametrize('text', [None, '', 42])
    def test_no_text_has_no_cue(self, text):
        assert not has_product_cue(text, 'es')


class TestItem:
    def test_the_translation_is_read_when_there_is_one(self):
        item = {
            'original_text': 'ok',
            'normalized_text': 'The app crashes after the 3.1 update on every login',
            'dimensions': {'feedback_type': 'bug'},
        }
        assert item_usefulness(item) == 'high'

    def test_the_original_text_and_summary_are_read_without_a_translation(self):
        item = {'original_text': 'Please make it better for me', 'problem_summary': 'Wants changes'}
        assert item_usefulness(item) == 'medium'

    def test_an_untranslated_review_is_read_in_its_detected_language(self):
        # (8.00.00, G230) Before, only the English words were read: this review earned no product-term point.
        item = {'original_text': 'No me llega el reembolso desde hace semanas', 'original_language': 'es'}
        assert item_usefulness(item) == 'medium'
        assert item_usefulness({**item, 'original_language': 'en'}) == 'low'
        assert item_usefulness({**item, 'original_language': None}) == 'low'

    def test_the_original_in_its_language_and_the_translation_in_english_both_count(self):
        original = 'La gente siempre fue muy amable conmigo'
        translation = 'People were always very kind to me'
        item = {'original_text': original, 'original_language': 'es', 'normalized_text': translation}
        assert item_usefulness(item) == 'low'
        # The cue in the original only (a translation that lost it), or in the translation only.
        assert item_usefulness({**item, 'original_text': 'Mi reembolso nunca llegó a mi cuenta'}) == 'medium'
        assert item_usefulness({**item, 'normalized_text': 'My refund never reached my account'}) == 'medium'

    def test_an_untranslated_review_keeps_the_english_words_it_mixes_in(self):
        # (docs-04) Before 8.00.00 an untranslated original was read with the English words: "Update" and "Login" in a
        # German review earned the point. The German table has neither, so the English one still reads the original.
        item = {'original_text': 'Seit dem Update geht der Login nicht mehr', 'original_language': 'de'}
        assert item_usefulness(item) == item_usefulness({**item, 'original_language': 'en'})
        assert item_usefulness(item) != 'low'

    def test_a_translation_is_never_read_with_the_original_language_words(self):
        # A Spanish cue word in the (English) translation earns nothing: the translation reads the English words.
        item = {'original_text': 'La gente siempre fue muy amable conmigo', 'original_language': 'es',
                'normalized_text': 'People said pago and reembolso to me'}
        assert item_usefulness(item) == 'low'

    def test_an_item_with_no_text_is_low(self):
        assert item_usefulness({}) == 'low'
        assert item_usefulness({'dimensions': 'not a map', 'original_text': 'Great!'}) == 'low'


class TestStoredBand:
    @pytest.mark.parametrize('band', USEFULNESS_BANDS)
    def test_a_stored_band_is_read_back(self, band):
        assert stored_band({'usefulness': band}) == band

    @pytest.mark.parametrize('item', [{}, {'usefulness': None}, {'usefulness': 'HIGH'}, {'usefulness': 3}])
    def test_a_missing_or_unknown_value_is_unrated(self, item):
        assert stored_band(item) == USEFULNESS_UNRATED

    def test_the_rank_puts_high_first_and_unrated_last(self):
        assert sorted(BAND_RANK, key=BAND_RANK.__getitem__) == ['high', 'medium', 'low', 'unrated']

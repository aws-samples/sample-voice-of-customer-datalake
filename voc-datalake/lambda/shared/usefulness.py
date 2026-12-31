"""The ``usefulness`` band of a review: how much a reader (or a model) can learn from it.

A deterministic HEURISTIC, computed by the processor from the text and the enrichment it
already has (no extra model call), and stored as the top-level ``usefulness`` attribute:
``low`` | ``medium`` | ``high``. An ordinal band on purpose, not a score: the inputs are
rough, and a number such as 0.73 would claim a precision the heuristic does not have.

What raises a review's band (each signal is one point):

* length: at least ``DETAILED_WORDS`` words, and one more point at ``LONG_WORDS``;
* a number (a date, a version, an amount, an order or flight number);
* a concrete product term, from a fixed table of cue words per UI language (``PRODUCT_CUE_WORDS``: the nine
  languages of the SPA's locale folders; English ``SPECIFIC_TERMS``: crash, refund, login, checkout, ...);
* a concrete issue or request: the built-in ``feedback_type`` is a problem, request or
  question, or (no type yet) the enrichment wrote a ``problem_summary``.

A review is ``low`` whatever its points when it is near-empty (under ``MIN_WORDS`` words or
``MIN_CHARS`` characters) or boilerplate (``BOILERPLATE``: "Great!", "ok", "n/a", ...).
Otherwise ``HIGH_POINTS`` or more points is ``high``, ``MEDIUM_POINTS`` or more ``medium``.

The cue words are read in the review's own language: ``original_text`` against the table of its detected
``original_language`` (the primary subtag: ``pt-BR`` reads ``pt``, ``zh-TW`` ``zh``), English when the table has no
such language or none was detected (``CUE_FALLBACK_LANGUAGE``); the text read before 8.00.00 (the translation,
``normalized_text``, else the original) is read against the English words too, as before, so an untranslated review
that mixes in English product words ("Update", "Login") keeps its point. Length, the number and the boilerplate check read the translation when the
review has one, else the original.
Length is script-aware: in scripts written without spaces between words (Chinese, Japanese
kana, Thai, ...) every ``CJK_CHARS_PER_WORD`` characters count as one word and each such
character as ``CJK_CHARS_PER_WORD`` characters, so an untranslated review in those scripts
is not near-empty just because it has no spaces.
A review stored without the attribute (written before this existed) is ``unrated``
everywhere (``stored_band``); a category reprocess fills it in (docs/data-quality.md).

Imports only ``shared.feedback_types`` (which imports nothing): the processor, the aggregator,
the reprocess worker and the metrics Lambda all bundle it.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from types import MappingProxyType
from typing import Any, Final

from shared.feedback_types import FEEDBACK_TYPE_KEY

__all__ = [
    'BAND_RANK',
    'USEFULNESS_BANDS',
    'USEFULNESS_FIELD',
    'USEFULNESS_UNRATED',
    'item_usefulness',
    'stored_band',
]

USEFULNESS_FIELD: Final = 'usefulness'
LOW: Final = 'low'
MEDIUM: Final = 'medium'
HIGH: Final = 'high'
#: The stored values, lowest first.
USEFULNESS_BANDS: Final = (LOW, MEDIUM, HIGH)
#: What a review without a (valid) stored band counts as. Never stored.
USEFULNESS_UNRATED: Final = 'unrated'
#: Sort rank, best first (lower = better): the LLM-context tiebreaker's order.
BAND_RANK: Final = {HIGH: 0, MEDIUM: 1, LOW: 2, USEFULNESS_UNRATED: 3}

# Below either of these a review is near-empty: always low.
MIN_WORDS: Final = 3
MIN_CHARS: Final = 12
# Length points.
DETAILED_WORDS: Final = 15
LONG_WORDS: Final = 50
# Band thresholds on the points.
MEDIUM_POINTS: Final = 1
HIGH_POINTS: Final = 3

#: Whole texts (lower-cased, letters and spaces only) that say nothing to act on.
BOILERPLATE: Final = frozenset({
    'great', 'good', 'ok', 'okay', 'fine', 'nice', 'cool', 'bad', 'awful', 'terrible', 'excellent',
    'awesome', 'perfect', 'amazing', 'love it', 'i love it', 'love this app', 'thanks', 'thank you',
    'na', 'n a', 'none', 'nothing', 'no comment', 'no comments', 'test', 'testing', 'asdf', 'good app',
    'great app', 'nice app', 'bad app', 'very good', 'very bad', 'good service', 'great service',
    'all good', 'works fine', 'works great', 'five stars', 'one star',
})

#: Concrete product / service terms (prefixes: ``crash`` matches crashes, crashed, ...).
SPECIFIC_TERMS: Final = (
    'crash', 'error', 'bug', 'freez', 'button', 'screen', 'page', 'login', 'log in', 'sign in',
    'password', 'account', 'order', 'payment', 'charge', 'refund', 'invoice', 'receipt',
    'deliver', 'shipping', 'checkout', 'cart', 'subscription', 'notification', 'update', 'version',
    'setting', 'feature', 'search', 'upload', 'download', 'sync', 'booking', 'flight', 'seat',
    'baggage', 'luggage', 'ticket', 'support', 'agent', 'wait', 'delay', 'cancel',
)

# (8.00.00, G230) The same kinds of concrete product and service terms in each UI language other than English: real
# words of that language, written by hand (a fixed table, no model call). Prefixes, like the English ones: each
# matches the word it starts (``reembols`` matches reembolso, reembolsaron, ...). A noun that is short or means
# something else on its own (French ``vol``, Polish ``lot``: a flight, and a theft or ``lot`` in other words) is
# listed only in the forms that are unambiguous.
_GERMAN: Final = (
    'absturz', 'abgestürzt', 'stürzt', 'fehler', 'hängt', 'einfrier', 'eingefroren', 'schaltfläche', 'knopf',
    'bildschirm', 'seite', 'anmeld', 'einlogg', 'passwort', 'kennwort', 'konto', 'bestell', 'zahlung', 'bezahl',
    'abbuchung', 'rückerstatt', 'erstattung', 'rechnung', 'quittung', 'beleg', 'liefer', 'geliefert', 'versand',
    'warenkorb', 'abonnement', 'benachrichtigung', 'aktualisier', 'einstellung', 'funktion', 'suche', 'hochlad',
    'herunterlad', 'synchronisier', 'buchung', 'gebucht', 'flug', 'sitzplatz', 'gepäck', 'koffer', 'fahrkarte',
    'kundendienst', 'kundenservice', 'mitarbeiter', 'warte', 'verspät', 'storn', 'kündig',
)
_SPANISH: Final = (
    'se cierra', 'cierre inesperado', 'fallo', 'falla', 'se congel', 'se cuelga', 'botón', 'pantalla', 'página',
    'iniciar sesión', 'inicio de sesión', 'contraseña', 'cuenta', 'pedido', 'pago', 'cobr', 'reembols', 'devoluci',
    'factura', 'recibo', 'entrega', 'envío', 'carrito', 'suscripci', 'notificaci', 'actualizaci', 'versión',
    'configuraci', 'ajuste', 'función', 'búsqueda', 'buscar', 'subir', 'descarg', 'sincroniz', 'reserva', 'vuelo',
    'asiento', 'equipaje', 'maleta', 'billete', 'boleto', 'soporte', 'atención al cliente', 'agente', 'esperando',
    'tiempo de espera', 'retraso', 'demora', 'cancel',
)
_FRENCH: Final = (
    'plantage', 'plante', 'erreur', 'bogue', 'beug', 'bloqu', 'se fige', 'figé', 'bouton', 'écran', 'connexion',
    'se connecter', 'mot de passe', 'compte', 'commande', 'paiement', 'prélèvement', 'débit', 'rembours', 'facture',
    'reçu', 'livraison', 'livré', 'expédition', 'panier', 'abonnement', 'mise à jour', 'paramètre', 'réglage',
    'fonctionnalité', 'recherche', 'télécharg', 'synchronis', 'réserv', 'mon vol', 'le vol', 'du vol', 'notre vol',
    'siège', 'bagage', 'valise', 'billet', 'assistance', 'service client', 'conseiller', 'attente', 'attendre',
    'retard', 'annul',
)
_PORTUGUESE: Final = (
    'trava', 'travou', 'fecha sozinho', 'erro', 'falha', 'congel', 'botão', 'tela', 'ecrã', 'página',
    'entrar na conta', 'iniciar sessão', 'senha', 'palavra-passe', 'conta', 'pedido', 'encomenda', 'pagamento',
    'cobran', 'cobrad', 'reembols', 'estorno', 'fatura', 'recibo', 'entrega', 'envio', 'frete', 'carrinho',
    'assinatura', 'notifica', 'atualiza', 'versão', 'configura', 'definiç', 'função', 'funcionalidade', 'pesquisa',
    'busca', 'carregar', 'baixar', 'sincroniz', 'reserva', 'voo', 'assento', 'bagagem', 'mala', 'bilhete',
    'passagem', 'suporte', 'atendimento', 'atendente', 'esperando', 'atraso', 'atrasad', 'cancel',
)
_POLISH: Final = (
    'zawiesza', 'zawiesił', 'wywala', 'awari', 'błąd', 'błęd', 'zacina', 'przycisk', 'ekran', 'stron', 'logowa',
    'zalogowa', 'hasł', 'konto', 'konta', 'koncie', 'zamówieni', 'płatnoś', 'opłat', 'obciąż', 'zwrot', 'faktur',
    'paragon', 'dostaw', 'wysyłk', 'koszyk', 'subskrypcj', 'abonament', 'powiadomieni', 'aktualizacj', 'wersj',
    'ustawieni', 'funkcj', 'wyszukiw', 'przesyła', 'pobiera', 'pobrani', 'synchroniz', 'rezerwacj', 'lotu', 'lotem',
    'lotów', 'lotnisk', 'miejsce', 'bagaż', 'walizk', 'bilet', 'wsparci', 'obsług', 'konsultant', 'czeka',
    'opóźnieni', 'anulowa', 'odwoła',
)
_JAPANESE: Final = (
    'クラッシュ', '落ちる', '落ちます', '強制終了', 'エラー', 'バグ', '不具合', 'フリーズ', '固まる', 'ボタン', '画面',
    'ページ', 'ログイン', 'パスワード', 'アカウント', '注文', '支払', '決済', '請求', '返金', '領収書', '配送', '配達',
    '発送', 'カート', 'サブスク', '定期購入', '通知', 'アップデート', '更新', 'バージョン', '設定', '機能', '検索',
    'アップロード', 'ダウンロード', '同期', '予約', 'フライト', '座席', '荷物', 'チケット', '航空券', 'サポート',
    '問い合わせ', '問合せ', '待た', '待ち', '遅延', '遅れ', 'キャンセル',
)
# Simplified and traditional forms side by side (``zh`` and ``zh-TW`` read the same table).
_CHINESE: Final = (
    '崩溃', '崩潰', '闪退', '閃退', '错误', '錯誤', '报错', '報錯', '故障', '卡顿', '卡頓', '卡死', '按钮', '按鈕',
    '屏幕', '螢幕', '页面', '頁面', '登录', '登錄', '登入', '密码', '密碼', '账号', '账户', '帳號', '帳戶', '订单',
    '訂單', '付款', '支付', '扣款', '退款', '发票', '發票', '收据', '收據', '配送', '快递', '快遞', '物流', '送货',
    '送貨', '购物车', '購物車', '结账', '結帳', '订阅', '訂閱', '通知', '更新', '版本', '设置', '設定', '功能', '搜索',
    '搜尋', '上传', '上傳', '下载', '下載', '同步', '预订', '預訂', '订票', '訂票', '航班', '座位', '行李', '机票',
    '機票', '客服', '等待', '延误', '延誤', '晚点', '晚點', '取消',
)
_KOREAN: Final = (
    '튕김', '튕겨', '강제 종료', '꺼짐', '꺼져', '오류', '에러', '버그', '멈춤', '멈춰', '먹통', '버튼', '화면',
    '페이지', '로그인', '비밀번호', '계정', '주문', '결제', '청구', '환불', '영수증', '배송', '택배', '장바구니', '구독',
    '알림', '업데이트', '버전', '설정', '기능', '검색', '업로드', '다운로드', '동기화', '예약', '항공편', '비행기',
    '좌석', '수하물', '티켓', '항공권', '고객센터', '상담', '기다리', '대기 시간', '지연', '연착', '취소',
)
#: The language a review without a table of its own (or with no detected language) is read in.
CUE_FALLBACK_LANGUAGE: Final = 'en'
#: Product cue words per UI language (the SPA's locale folders, ``frontend/public/locales/``), by primary subtag.
PRODUCT_CUE_WORDS: Final[Mapping[str, tuple[str, ...]]] = MappingProxyType({
    'de': _GERMAN,
    'en': SPECIFIC_TERMS,
    'es': _SPANISH,
    'fr': _FRENCH,
    'ja': _JAPANESE,
    'ko': _KOREAN,
    'pl': _POLISH,
    'pt': _PORTUGUESE,
    'zh': _CHINESE,
})
#: Languages whose words run together or take their particles attached (``ログインできない``, ``결제오류``):
#: a cue matches anywhere in the text. Elsewhere it must start a word.
CUE_ANYWHERE_LANGUAGES: Final = frozenset({'ja', 'ko', 'zh'})


def _cue_pattern(language: str, terms: tuple[str, ...]) -> re.Pattern[str]:
    alternatives = '|'.join(re.escape(term) for term in terms)
    return re.compile(f'(?:{alternatives})' if language in CUE_ANYWHERE_LANGUAGES else rf'\b(?:{alternatives})')


_CUE_RES: Final = MappingProxyType({
    language: _cue_pattern(language, terms) for language, terms in PRODUCT_CUE_WORDS.items()
})
# Scripts written without spaces between words: Thai, Lao, Khmer, kana, CJK ideographs.
_UNSPACED_CLASS: Final = (
    '\u0e00-\u0eff\u1780-\u17ff\u3040-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff'
)
_UNSPACED_RE: Final = re.compile(f'[{_UNSPACED_CLASS}]')
# A word: a run of word characters outside those scripts.
_WORD_RE: Final = re.compile(f'(?:(?![{_UNSPACED_CLASS}])\\w)+')
#: In an unspaced script, this many characters count as one word (roughly a word's length).
CJK_CHARS_PER_WORD: Final = 2
_NUMBER_RE: Final = re.compile(r'\d')
_NOT_LETTER_RE: Final = re.compile(r'[^a-z ]+')

#: Built-in ``feedback_type`` values that name a concrete issue, request or question.
CONCRETE_TYPES: Final = frozenset({
    'bug', 'service_failure', 'feature_request', 'usability', 'performance',
    'pricing_billing', 'support_experience', 'question',
})


def _boilerplate(text: str) -> bool:
    letters = ' '.join(_NOT_LETTER_RE.sub(' ', text.lower()).split())
    return letters in BOILERPLATE


def _concrete(problem_summary: object, feedback_type: object) -> bool:
    if isinstance(feedback_type, str) and feedback_type:
        return feedback_type in CONCRETE_TYPES
    return isinstance(problem_summary, str) and bool(problem_summary.strip())


def cue_language(language: object) -> str:
    """The table a text in ``language`` is read with: its primary subtag when there is one, else English."""
    if isinstance(language, str):
        primary = language.strip().lower().replace('_', '-').split('-', 1)[0]
        if primary in PRODUCT_CUE_WORDS:
            return primary
    return CUE_FALLBACK_LANGUAGE


def has_product_cue(text: object, language: object = None) -> bool:
    """Whether ``text`` names a concrete product or service term in ``language``'s cue words (English fallback)."""
    if not isinstance(text, str) or not text:
        return False
    return _CUE_RES[cue_language(language)].search(' '.join(text.lower().split())) is not None


def _points(text: str, words: int, concrete: bool, cue: bool) -> int:
    signals = (
        words >= DETAILED_WORDS,
        words >= LONG_WORDS,
        _NUMBER_RE.search(text) is not None,
        cue,
        concrete,
    )
    return sum(1 for signal in signals if signal)


def _length(clean: str) -> tuple[int, int]:
    """``(words, chars)`` of a whitespace-collapsed text, weighting unspaced scripts (see the module)."""
    unspaced = len(_UNSPACED_RE.findall(clean))
    words = len(_WORD_RE.findall(clean)) + (unspaced + CJK_CHARS_PER_WORD - 1) // CJK_CHARS_PER_WORD
    return words, len(clean) + unspaced * (CJK_CHARS_PER_WORD - 1)


def usefulness_band(
    text: object, *, problem_summary: object = None, feedback_type: object = None, language: object = None,
    cue_texts: Iterable[tuple[object, object]] | None = None,
) -> str:
    """``low`` | ``medium`` | ``high`` for one review's text and its enrichment (see the module).

    ``language`` is the text's language (its cue words; English when absent or without a table). ``cue_texts``, when
    given, are the ``(text, language)`` pairs the product-term point reads instead: the point is earned when any of
    them names a cue (``item_usefulness`` passes the original in its own language and the translation in English).
    """
    clean = ' '.join(text.split()) if isinstance(text, str) else ''
    words, chars = _length(clean)
    if words < MIN_WORDS or chars < MIN_CHARS or _boilerplate(clean):
        return LOW
    pairs = ((clean, language),) if cue_texts is None else tuple(cue_texts)
    cue = any(has_product_cue(cue_text, cue_language_of) for cue_text, cue_language_of in pairs)
    points = _points(clean, words, _concrete(problem_summary, feedback_type), cue)
    if points >= HIGH_POINTS:
        return HIGH
    return MEDIUM if points >= MEDIUM_POINTS else LOW


def item_usefulness(item: Mapping[str, Any]) -> str:
    """The band of a feedback item as built or stored: its (translated) text, summary and type.

    The product-term point reads the original text in its detected language and, as before 8.00.00, the translation
    (else the original) in English (see the module), so no review rates lower than it did before the table.
    """
    dimensions = item.get('dimensions')
    feedback_type = dimensions.get(FEEDBACK_TYPE_KEY) if isinstance(dimensions, Mapping) else None
    original, translation = item.get('original_text'), item.get('normalized_text')
    cue_texts = ((original, item.get('original_language')), (translation or original, CUE_FALLBACK_LANGUAGE))
    return usefulness_band(translation or original, problem_summary=item.get('problem_summary'),
                           feedback_type=feedback_type, cue_texts=cue_texts)


def stored_band(item: Mapping[str, Any]) -> str:
    """The item's stored band, or ``unrated`` when it has none (or a value that is not a band)."""
    value = item.get(USEFULNESS_FIELD)
    return value if isinstance(value, str) and value in USEFULNESS_BANDS else USEFULNESS_UNRATED

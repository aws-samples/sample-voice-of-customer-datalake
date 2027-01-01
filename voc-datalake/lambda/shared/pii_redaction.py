"""PII redaction for feedback text before it is archived or queued.

``redact_text`` replaces personal data with fixed placeholders::

    [EMAIL] [PHONE] [IBAN] [CARD] [IP] [NAME] [ADDRESS]

Pattern detection always runs: e-mail addresses, IBANs (mod-97 checked),
payment card numbers (13-19 digits, Luhn checked, with an issuer prefix
that issues that length, so a 13-digit timestamp or order id survives), IPv4 and IPv6 addresses
(``ipaddress`` checked) and phone numbers in E.164 and the common national
formats (DE, FR, ES, UK, US). The phone rule is deliberately conservative so
dates, version numbers and bare order ids survive: a run of digits counts as a
phone number only when it starts with ``+``, a trunk ``0`` or a ``(`` area
code, or matches the grouped US (``555-123-4567``) or Spanish mobile
(``612 345 678``) shape.

Names and postal addresses need a model: Amazon Comprehend ``DetectPiiEntities``
runs on top of the patterns only when the env var ``PII_COMPREHEND`` is ``1``
and the text's language is one Comprehend supports for PII (``en``, ``es``:
``comprehend_language``). An unknown language skips it. ``redact_text`` never
raises: when Comprehend fails, the pattern result stands, the
``PiiComprehendFailures`` metric counts it and the result says so
(``RedactionResult.pending``: the check the model owed is still to come, 8.00.00, G121; the live paths mark their
record ``pii_check: pending`` and run it again later, shared/pii_check.py). A caller that must not keep a
pattern-only result of a text the model should have read asks for
``strict=True`` and gets ``EntityModelFailed`` instead (every redacting upload
refuses that row, shared/ingest_archive.py).

One Comprehend client, with adaptive retries (a throttle backs off instead of
failing at once): a caller that redacts on several threads builds it first,
``prepare_comprehend``, so the threads share it (boto3 does not build clients
safely from several threads at once).
"""

from __future__ import annotations

import ipaddress
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final

import boto3
from botocore.config import Config

from shared.logging import logger, metrics
from shared.usage_meter import meter_service_client

#: What stands in for a text no policy lets be kept.
WITHHELD_TEXT: Final = '[withheld]'

__all__ = [
    'EntityModelFailed',
    'comprehend_language',
    'email_addresses',
    'has_pattern_pii',
    'is_payment_card',
    'mask_emails',
    'prepare_comprehend',
    'redact_text',
    'without_emails',
]

PLACEHOLDERS: Final = {
    'EMAIL': '[EMAIL]', 'PHONE': '[PHONE]', 'IBAN': '[IBAN]', 'CARD': '[CARD]',
    'IP': '[IP]', 'NAME': '[NAME]', 'ADDRESS': '[ADDRESS]',
}
#: The user ``without_emails`` leaves of a user at a host in a URL or an SSH remote (the host kept).
_USER_AT_HOST: Final = '[USER]'

COMPREHEND_PII_LANGUAGES: Final = frozenset({'en', 'es'})
# DetectPiiEntities accepts at most 100 KB of UTF-8; feedback text is capped at
# 50,000 characters, which can exceed that in multi-byte scripts. Text past the
# limit keeps the pattern-only result.
_COMPREHEND_MAX_BYTES: Final = 100_000
_COMPREHEND_TYPES: Final = {'NAME': 'NAME', 'ADDRESS': 'ADDRESS'}
_COMPREHEND_MIN_SCORE: Final = 0.5
#: Adaptive retries: the client paces itself after a throttle, so the redacting workers of one import back off together
#: (botocore's default is 3 legacy attempts).
_COMPREHEND_ATTEMPTS: Final = 5


class EntityModelFailed(Exception):
    """Comprehend could not read a text a strict redaction needed it for (``redact_text(..., strict=True)``)."""

#: An email address (REVIEW-3 retention-01, stream R3D): its local part is RFC 5322's ``atext`` and the dot, less the
#: characters of a URL's syntax that ``atext`` holds (``/ ? # & =``), so ``o'brien@x.com`` is one address, whole, and
#: an address in a URL (``https://user@host/…``, ``?a=b&user=bo@x.org``) is read without the URL around it; it starts
#: with a letter, a digit or ``_%+-`` (never a quote or a dot: ``'bo@x.org'`` keeps its quotes), after none of those or a
#: dot. The domain: labels, then a top-level one of letters. (engineering/codekb/text.py holds a copy, character for
#: character, and shared/erased_addresses.py reads addresses through ``email_addresses``.)
_EMAIL_RE: Final = re.compile(r"(?<![\w.%+-])[A-Za-z0-9_%+-][A-Za-z0-9.!$%'*+^_`{|}~-]*"
                              r'@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}\b')
# Country code, check digits, then 4-character groups (optionally space separated)
# and a short tail; the checksum decides.
_IBAN_RE: Final = re.compile(r'\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?\b')
_CARD_RE: Final = re.compile(r'(?<![\d.-])\d(?:[ -]?\d){12,18}(?![\d.-]?\d)')
_IPV4_OCTET: Final = r'(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)'
_IPV4_RE: Final = re.compile(rf'(?<![\w.]){_IPV4_OCTET}(?:\.{_IPV4_OCTET}){{3}}(?!\.?\d|\w)')
# Hex groups, optionally ending in an embedded IPv4 (``::ffff:10.0.0.1``).
_IPV6_RE: Final = re.compile(
    r'(?<![\w:])(?:[0-9A-Fa-f]{0,4}:){2,7}(?:\d{1,3}(?:\.\d{1,3}){3}|[0-9A-Fa-f]{0,4})(?![\w:])')
# A phone candidate: optional "+", an optional "(" group, then digits and the
# separators people type (space, dot, dash, parentheses). Classified below.
_PHONE_CANDIDATE_RE: Final = re.compile(r'(?<![\w+.:/-])(?:\+|\()?\d[\d \t.()-]{5,}\d(?![\w.:/-]?\d)(?!\w)')
_US_GROUPED_RE: Final = re.compile(r'\A\d{3}[-. ]\d{3}[-. ]\d{4}\Z')
_ES_MOBILE_RE: Final = re.compile(r'\A[6-9]\d{2} \d{3} \d{3}\Z')
_MIN_PHONE_DIGITS: Final = 8
_MAX_PHONE_DIGITS: Final = 15
_MIN_TRUNK_PHONE_DIGITS: Final = 9
_MIN_IPV6_HEX_DIGITS: Final = 4
_IBAN_MIN_CHARS: Final = 15
_IBAN_MAX_CHARS: Final = 34
_IBAN_MODULUS: Final = 97


@dataclass(frozen=True)
class RedactionResult:
    """The redacted text, how many of each placeholder were inserted, and whether the entity model should have read
    the text and could not (``pending``: the patterns alone stand for now; never with ``strict``, which raises)."""

    text: str
    counts: dict[str, int]
    pending: bool = False


def _iban_valid(candidate: str) -> bool:
    compact = candidate.replace(' ', '')
    if not _IBAN_MIN_CHARS <= len(compact) <= _IBAN_MAX_CHARS:
        return False
    rearranged = compact[4:] + compact[:4]
    digits = ''.join(str(int(ch, 36)) for ch in rearranged)
    return int(digits) % _IBAN_MODULUS == 1


def _luhn_valid(candidate: str) -> bool:
    digits = (int(ch) for ch in reversed(candidate) if ch.isdigit())
    weighted = (digit * 2 if index % 2 else digit for index, digit in enumerate(digits))
    return sum(value - 9 if value > 9 else value for value in weighted) % 10 == 0


# Issuer prefixes (IIN ranges, inclusive) and the lengths each network issues.
# One in ten random digit runs passes Luhn, so a 13-digit millisecond timestamp
# or an order id must also start like a real card of that length.
_CARD_NETWORKS: Final[tuple[tuple[int, int, frozenset[int]], ...]] = (
    (4, 4, frozenset({13, 16, 19})),                      # Visa
    (34, 34, frozenset({15})), (37, 37, frozenset({15})),  # American Express
    (51, 55, frozenset({16})), (2221, 2720, frozenset({16})),  # Mastercard
    (300, 305, frozenset(range(14, 20))), (36, 36, frozenset(range(14, 20))),  # Diners Club
    (38, 39, frozenset(range(14, 20))),
    (3528, 3589, frozenset(range(16, 20))),               # JCB
    # Maestro 50 and 56-69; the 56-69 row also covers Discover (6011, 644-649, 65)
    # and UnionPay (62), whose 16-19 digit lengths fall inside its 13-19.
    (50, 50, frozenset(range(13, 20))), (56, 69, frozenset(range(13, 20))),
)


def _issuer_plausible(digits: str) -> bool:
    for low, high, lengths in _CARD_NETWORKS:
        prefix = int(digits[:len(str(low))])
        if low <= prefix <= high and len(digits) in lengths:
            return True
    return False


def is_payment_card(candidate: str) -> bool:
    """True when ``candidate`` (digits, spaces, dashes) reads as a real payment card number.

    It must pass Luhn AND start with an issuer prefix that issues cards of its length.
    """
    digits = ''.join(ch for ch in candidate if ch.isdigit())
    return _issuer_plausible(digits) and _luhn_valid(digits)


def _ipv6_valid(candidate: str) -> bool:
    if sum(ch.isalnum() for ch in candidate) < _MIN_IPV6_HEX_DIGITS:
        return False
    try:
        ipaddress.IPv6Address(candidate)
    except ValueError:
        return False
    return True


def _phone_valid(candidate: str) -> bool:
    """True when a digits-and-separators run reads as a phone number, not a date or id."""
    digits = sum(ch.isdigit() for ch in candidate)
    if not _MIN_PHONE_DIGITS <= digits <= _MAX_PHONE_DIGITS:
        return False
    if candidate.startswith('+'):
        return True
    if candidate.startswith('('):
        return digits >= _MIN_TRUNK_PHONE_DIGITS
    if candidate.startswith('0'):
        return digits >= _MIN_TRUNK_PHONE_DIGITS and not candidate.isdigit()
    return bool(_US_GROUPED_RE.match(candidate) or _ES_MOBILE_RE.match(candidate))


# (kind, pattern, validator) in application order: the specific, checksummed
# shapes first, so a phone rule never sees the digits of an IBAN or a card.
_RULES: Final[tuple[tuple[str, re.Pattern[str], Callable[[str], bool]], ...]] = (
    ('EMAIL', _EMAIL_RE, lambda _candidate: True),
    ('IBAN', _IBAN_RE, _iban_valid),
    ('CARD', _CARD_RE, is_payment_card),
    ('IP', _IPV6_RE, _ipv6_valid),
    ('IP', _IPV4_RE, lambda _candidate: True),
    ('PHONE', _PHONE_CANDIDATE_RE, _phone_valid),
)


def _apply_rule(
    text: str, kind: str, pattern: re.Pattern[str], valid: Callable[[str], bool], counts: dict[str, int],
) -> str:
    def replace(match: re.Match[str]) -> str:
        candidate = match.group(0)
        if not valid(candidate):
            return candidate
        counts[kind] = counts.get(kind, 0) + 1
        return PLACEHOLDERS[kind]
    return pattern.sub(replace, text)


def _redact_patterns(text: str, counts: dict[str, int]) -> str:
    for kind, pattern, valid in _RULES:
        text = _apply_rule(text, kind, pattern, valid, counts)
    return text


def email_addresses(text: str) -> list[str]:
    """Every email address in ``text``, as the email rule reads one (``_EMAIL_RE``), in order."""
    return _EMAIL_RE.findall(text)


def mask_emails(text: str, placeholder: str) -> str:
    """``text`` with every email address the email rule reads (``_EMAIL_RE``) replaced by ``placeholder``: the one rule
    for every module that masks addresses its own way (memory text, a prototype pin's note), so ``o'brien@x.com`` goes
    whole everywhere (8.00.00, REVIEW-3)."""
    return _EMAIL_RE.sub(placeholder, text)


def without_emails(text: str) -> str:
    """``text`` with every email address replaced by ``[EMAIL]`` (the email rule alone, never Comprehend): for platform
    text kept for good that a host may have echoed an address into (8.00.00, Q7: an engineering run's decision point's
    ``detail``, a checkout's stderr, on its create-only audit row, engineering/runtime/runs.py ``needs_human``), where
    the rest (hosts, addresses of machines, exit codes) is what a person reads to fix it. A user at a host that the
    rule matches inside a URL (``https://user@host/…``) or an SSH remote (``git@host:org/repo``) keeps its host: only
    the user goes (``[USER]@host``; REVIEW-3 ingestion-plugins-01)."""
    # (not named ``replace``: scripts/audit/py_stored_attrs.py follows write helpers by name, and this one calls
    # ``match.start``/``end``, names the run store's writers share, so every ``str.replace`` would read as a write)
    def masked(match: re.Match[str]) -> str:
        at_host = text.startswith('://', max(match.start() - 3, 0)) or text.startswith(':', match.end())
        return f'{_USER_AT_HOST}@{match.group(0).rpartition("@")[2]}' if at_host else PLACEHOLDERS['EMAIL']
    return _EMAIL_RE.sub(masked, text)


def has_pattern_pii(text: str) -> bool:
    """True when the pattern pass finds personal data in ``text`` (an email, phone number, card, IBAN or IP).

    Patterns only, never Comprehend: for short admin-typed text that must not identify anyone (a legal basis,
    shared/legal_basis.py), where a network call per check is not wanted.
    """
    counts: dict[str, int] = {}
    _redact_patterns(text, counts)
    return bool(counts)


_comprehend_client: list[Any] = []


def _comprehend() -> Any:
    if not _comprehend_client:
        # A Config of its own: botocore rewrites a Config's retries when it builds a client from it.
        _comprehend_client.append(meter_service_client(boto3.client('comprehend', config=Config(
            retries={'mode': 'adaptive', 'max_attempts': _COMPREHEND_ATTEMPTS}))))
    return _comprehend_client[0]


def entity_pass_on() -> bool:
    """Whether Comprehend's name and address pass is on (``PII_COMPREHEND=1``)."""
    return os.environ.get('PII_COMPREHEND') == '1'


def prepare_comprehend() -> None:
    """Build the Comprehend client now when the entity pass is on (``PII_COMPREHEND=1``): before a pool of redacting
    threads, so they share one client instead of building it at once."""
    if entity_pass_on():
        _comprehend()


def comprehend_language(language: str | None) -> str | None:
    """The Comprehend PII language code for ``language`` ('en-US' -> 'en'), or None when no text in it reaches
    Comprehend (the entity pass off, or a language it does not take for PII)."""
    if not entity_pass_on() or not language:
        return None
    code = language.partition('-')[0].lower()
    return code if code in COMPREHEND_PII_LANGUAGES else None


def _entity_spans(entities: list[dict[str, Any]], length: int) -> list[tuple[int, int, str]]:
    """Non-overlapping (begin, end, kind) spans of the NAME/ADDRESS entities, in order."""
    spans: list[tuple[int, int, str]] = []
    for entity in entities:
        kind = _COMPREHEND_TYPES.get(str(entity.get('Type')))
        begin, end = entity.get('BeginOffset'), entity.get('EndOffset')
        if kind is None or not isinstance(begin, int) or not isinstance(end, int):
            continue
        if float(entity.get('Score') or 0) < _COMPREHEND_MIN_SCORE or not 0 <= begin < end <= length:
            continue
        spans.append((begin, end, kind))
    spans.sort(key=lambda span: span[0])
    kept: list[tuple[int, int, str]] = []
    for span in spans:
        if not kept or span[0] >= kept[-1][1]:
            kept.append(span)
    return kept


def _redact_entities(text: str, language: str, counts: dict[str, int]) -> str:
    response = _comprehend().detect_pii_entities(Text=text, LanguageCode=language)
    pieces: list[str] = []
    cursor = 0  # pragma: no mutate  `cursor = None` slices text[None:begin] == text[:begin]: identical
    for begin, end, kind in _entity_spans(response.get('Entities') or [], len(text)):
        pieces.extend((text[cursor:begin], PLACEHOLDERS[kind]))
        counts[kind] = counts.get(kind, 0) + 1
        cursor = end
    pieces.append(text[cursor:])
    return ''.join(pieces)


def _with_entities(text: str, language: str | None, counts: dict[str, int], *, strict: bool) -> tuple[str, bool]:
    """The text through the entity pass, and whether that pass was owed and failed (the pattern result kept)."""
    code = comprehend_language(language)
    if code is None or not text.strip() or len(text.encode('utf-8')) > _COMPREHEND_MAX_BYTES:
        return text, False
    entity_counts: dict[str, int] = {}
    try:
        redacted = _redact_entities(text, code, entity_counts)
    except Exception as exc:
        metrics.add_metric(name='PiiComprehendFailures', unit='Count', value=1)
        if strict:
            logger.warning(f'Comprehend PII detection failed ({type(exc).__name__}); the text is not kept')
            raise EntityModelFailed from exc
        logger.exception('Comprehend PII detection failed; keeping the pattern redaction, its check pending')
        return text, True
    for kind, count in entity_counts.items():
        counts[kind] = counts.get(kind, 0) + count
    return redacted, False


def redact_text(text: str | None, language: str | None = None, *, strict: bool = False) -> RedactionResult:
    """``text`` with personal data replaced by placeholders; never raises, but with ``strict``, where Comprehend
    should have read it and failed: ``EntityModelFailed`` (see the module docstring).

    ``None`` or an empty string comes back as ``''`` with no counts.
    """
    if not text:
        return RedactionResult('', {})
    counts: dict[str, int] = {}
    try:
        redacted = _redact_patterns(text, counts)
    except Exception:
        # Defensive: a pattern bug must not let the unredacted text through.
        logger.exception('Pattern PII redaction failed; withholding the text')
        return RedactionResult('[withheld]', {'WITHHELD': 1})
    entities, pending = _with_entities(redacted, language, counts, strict=strict)
    return RedactionResult(entities, counts, pending)

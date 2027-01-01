"""`shared/pii_redaction.py`: pattern + optional Comprehend redaction of feedback text."""
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from shared import pii_redaction
from shared.pii_redaction import RedactionResult, redact_text


@pytest.fixture(autouse=True)
def _fresh_client():
    pii_redaction._comprehend_client.clear()
    yield
    pii_redaction._comprehend_client.clear()


@pytest.mark.parametrize(('text', 'expected'), [
    ('mail me at jane.doe+x@example.co.uk now', 'mail me at [EMAIL] now'),
    ('Contact: Max.Mustermann@firma.de.', 'Contact: [EMAIL].'),
])
def test_emails_are_replaced(text, expected):
    assert redact_text(text).text == expected


@pytest.mark.parametrize('phone', [
    '+49 30 12345678', '030 12345678', '0171 1234567', '+49 (0)30 1234567',  # DE
    '01 23 45 67 89', '06.12.34.56.78', '+33 1 23 45 67 89',  # FR
    '612 345 678', '+34 912 345 678', '+34912345678',  # ES
    '(555) 123-4567', '555-123-4567', '555.123.4567', '+1 555 123 4567',  # US
    '+44 20 7946 0958', '020 7946 0958',  # UK
])
def test_phone_formats_are_replaced(phone):
    result = redact_text(f'Call me on {phone} please')
    assert result.text == 'Call me on [PHONE] please'
    assert result.counts == {'PHONE': 1}


@pytest.mark.parametrize('iban', [
    'DE89 3704 0044 0532 0130 00', 'DE89370400440532013000',
    'FR14 2004 1010 0505 0001 3M02 606', 'ES91 2100 0418 4502 0005 1332',
    'GB29 NWBK 6016 1331 9268 19',
])
def test_valid_ibans_are_replaced(iban):
    result = redact_text(f'IBAN {iban} thanks')
    assert result.text == 'IBAN [IBAN] thanks'
    assert result.counts == {'IBAN': 1}


def test_an_iban_with_a_wrong_checksum_is_kept():
    assert redact_text('ref DE00 3704 0044 0532 0130 00').counts.get('IBAN') is None


@pytest.mark.parametrize('card', ['4111 1111 1111 1111', '4111-1111-1111-1111', '5500005555555559', '378282246310005'])
def test_luhn_valid_card_numbers_are_replaced(card):
    result = redact_text(f'my card {card}.')
    assert result.text == 'my card [CARD].'
    assert result.counts == {'CARD': 1}


@pytest.mark.parametrize('address', ['192.168.1.20', '10.0.0.1', '2001:db8::8a2e:370:7334', '::ffff:10.0.0.1'])
def test_ip_addresses_are_replaced(address):
    assert redact_text(f'from {address} today').text == 'from [IP] today'


@pytest.mark.parametrize('text', [
    'on 2024-01-15 at 10:30:00', '15.01.2024', '01/15/2024', '2024-01-15T10:30:00Z',
    'version 1.2.3', 'v2.10.0', 'release 3.03.00', 'build 20240115',
    'order 12345678', 'order #123456789012', 'ORD-2024-000123', 'ticket 4111111111111112',
    'id 1234567890', 'std::vector', 'rated 4.5 out of 5', 'costs 1,299.00 EUR', '300.000 users',
])
def test_dates_versions_and_ids_survive(text):
    result = redact_text(text)
    assert result == RedactionResult(text, {})


def test_counts_every_kind():
    result = redact_text('a@b.io, b@c.io, +49 30 12345678, 4111 1111 1111 1111, 10.0.0.1')
    assert result.counts == {'EMAIL': 2, 'PHONE': 1, 'CARD': 1, 'IP': 1}


@pytest.mark.parametrize('text', [None, ''])
def test_empty_input_gives_empty_text(text):
    assert redact_text(text) == RedactionResult('', {})


def test_a_pattern_failure_withholds_the_text():
    with patch.object(pii_redaction, '_redact_patterns', side_effect=RuntimeError('boom')):
        assert redact_text('secret a@b.io') == RedactionResult('[withheld]', {'WITHHELD': 1})


def _client(entities):
    client = MagicMock()
    client.detect_pii_entities.return_value = {'Entities': entities}
    return client


def test_comprehend_is_off_without_the_flag(monkeypatch):
    monkeypatch.delenv('PII_COMPREHEND', raising=False)
    with patch.object(pii_redaction.boto3, 'client') as factory:
        assert redact_text('Jane Doe wrote', 'en').text == 'Jane Doe wrote'
    factory.assert_not_called()


@pytest.mark.parametrize('language', [None, 'de', 'fr', 'pt-BR'])
def test_comprehend_skips_unsupported_or_unknown_languages(monkeypatch, language):
    monkeypatch.setenv('PII_COMPREHEND', '1')
    with patch.object(pii_redaction.boto3, 'client') as factory:
        assert redact_text('Jane Doe wrote', language).text == 'Jane Doe wrote'
    factory.assert_not_called()


def test_comprehend_names_and_addresses_replace_after_patterns(monkeypatch):
    monkeypatch.setenv('PII_COMPREHEND', '1')
    text = 'Jane Doe at 1 Main St, a@b.io'
    # Offsets refer to the pattern-redacted text: 'Jane Doe at 1 Main St, [EMAIL]'.
    client = _client([
        {'Type': 'NAME', 'BeginOffset': 0, 'EndOffset': 8, 'Score': 0.99},
        {'Type': 'ADDRESS', 'BeginOffset': 12, 'EndOffset': 21, 'Score': 0.9},
        {'Type': 'NAME', 'BeginOffset': 2, 'EndOffset': 6, 'Score': 0.99},  # overlaps, dropped
        {'Type': 'AGE', 'BeginOffset': 0, 'EndOffset': 4, 'Score': 0.99},  # not redacted here
        {'Type': 'NAME', 'BeginOffset': 23, 'EndOffset': 30, 'Score': 0.2},  # low score
    ])
    with patch.object(pii_redaction.boto3, 'client', return_value=client):
        result = redact_text(text, 'en-US')
    assert result.text == '[NAME] at [ADDRESS], [EMAIL]'
    assert result.counts == {'EMAIL': 1, 'NAME': 1, 'ADDRESS': 1}
    client.detect_pii_entities.assert_called_once_with(Text='Jane Doe at 1 Main St, [EMAIL]', LanguageCode='en')


def test_comprehend_failure_keeps_the_pattern_result_says_it_is_pending_and_counts_a_metric(monkeypatch):
    # (8.00.00, G121) The result says the check the model owed is still to come, so the live paths mark it.
    monkeypatch.setenv('PII_COMPREHEND', '1')
    client = MagicMock()
    client.detect_pii_entities.side_effect = RuntimeError('throttled')
    with patch.object(pii_redaction.boto3, 'client', return_value=client), \
            patch.object(pii_redaction.metrics, 'add_metric') as add_metric, \
            patch.object(pii_redaction.logger, 'exception') as log:
        result = redact_text('Juan Pérez, juan@example.es', 'es')
    assert result == RedactionResult('Juan Pérez, [EMAIL]', {'EMAIL': 1}, pending=True)
    add_metric.assert_called_once_with(name='PiiComprehendFailures', unit='Count', value=1)
    log.assert_called_once_with('Comprehend PII detection failed; keeping the pattern redaction, its check pending')


def test_a_text_comprehend_does_not_read_is_never_pending(monkeypatch):
    monkeypatch.setenv('PII_COMPREHEND', '1')
    with patch.object(pii_redaction.boto3, 'client') as factory:
        result = redact_text('Jan Kowalski, jan@example.pl', 'pl')
    assert result == RedactionResult('Jan Kowalski, [EMAIL]', {'EMAIL': 1}, pending=False)
    factory.assert_not_called()


def test_comprehend_is_skipped_for_text_over_its_byte_limit(monkeypatch):
    monkeypatch.setenv('PII_COMPREHEND', '1')
    with patch.object(pii_redaction.boto3, 'client') as factory:
        assert redact_text('é' * 60_000, 'es').text == 'é' * 60_000
    factory.assert_not_called()


def test_comprehend_client_is_built_once_with_adaptive_retries(monkeypatch):
    """S7 (7.71.01): a throttle backs off (adaptive retries, five attempts) before a text counts as unreadable."""
    monkeypatch.setenv('PII_COMPREHEND', '1')
    with patch.object(pii_redaction.boto3, 'client', return_value=_client([])) as factory:
        redact_text('one', 'en')
        redact_text('two', 'en')
    factory.assert_called_once()
    assert factory.call_args.args == ('comprehend',)
    assert factory.call_args.kwargs['config'].retries == {'mode': 'adaptive', 'max_attempts': 5}


def test_prepare_comprehend_builds_the_client_only_with_the_flag(monkeypatch):
    with patch.object(pii_redaction.boto3, 'client', return_value=_client([])) as factory:
        monkeypatch.delenv('PII_COMPREHEND', raising=False)
        pii_redaction.prepare_comprehend()
        factory.assert_not_called()
        monkeypatch.setenv('PII_COMPREHEND', '1')
        pii_redaction.prepare_comprehend()
        redact_text('one', 'en')
    factory.assert_called_once()


def test_a_strict_redaction_raises_where_comprehend_failed_and_keeps_no_pattern_result(monkeypatch):
    """S7: a throttle that outlasted the retries (or any failure) is ``EntityModelFailed`` under ``strict``; a text
    Comprehend never reads (another language) is redacted by the patterns as before, strict or not."""
    monkeypatch.setenv('PII_COMPREHEND', '1')
    client = MagicMock()
    client.detect_pii_entities.side_effect = ClientError(
        {'Error': {'Code': 'ThrottlingException', 'Message': 'Rate exceeded'}}, 'DetectPiiEntities')
    with patch.object(pii_redaction.boto3, 'client', return_value=client), \
            patch.object(pii_redaction.metrics, 'add_metric') as add_metric, \
            pytest.raises(pii_redaction.EntityModelFailed):
        redact_text('Juan Pérez, juan@example.es', 'es', strict=True)
    add_metric.assert_called_once_with(name='PiiComprehendFailures', unit='Count', value=1)
    with patch.object(pii_redaction.boto3, 'client', return_value=client):
        assert redact_text('Jana Nowak, jana@example.de', 'de', strict=True).text == 'Jana Nowak, [EMAIL]'


@pytest.mark.parametrize(('language', 'code'), [('en', 'en'), ('es-MX', 'es'), ('de', None), (None, None)])
def test_comprehend_language_names_what_reaches_comprehend(monkeypatch, language, code):
    monkeypatch.setenv('PII_COMPREHEND', '1')
    assert pii_redaction.comprehend_language(language) == code
    monkeypatch.delenv('PII_COMPREHEND')
    assert pii_redaction.comprehend_language(language) is None



@pytest.mark.parametrize('text', [
    'event at 1729856000008 ms',  # 13-digit millisecond timestamp, Luhn-valid, prefix 1 issues no card
    'order 9900000000002',        # 13 digits, Luhn-valid, prefix 99 issues no card
    'id 40000000000002',          # Luhn-valid Visa prefix, but Visa issues 13, 16 and 19 digits only
    'ref 4000000000005',          # Visa prefix and length, but fails Luhn
])
def test_a_number_that_is_not_a_plausible_card_survives(text):
    assert redact_text(text) == RedactionResult(text, {})


@pytest.mark.parametrize('card', [
    '4000000000006', '4222222222222', '340000000000009', '6011111111111117', '3530111333300000',
    '30569309025904',
])
def test_card_numbers_of_every_network_length_are_replaced(card):
    assert redact_text(f'card {card} ok').text == 'card [CARD] ok'


@pytest.mark.parametrize(('stderr', 'kept'), [
    ('git@github.com: Permission denied (publickey).', '[USER]@github.com: Permission denied (publickey).'),
    ("fatal: unable to access 'https://dev.one@gitlab.example.com/org/repo.git/'",
     "fatal: unable to access 'https://[USER]@gitlab.example.com/org/repo.git/'"),
    ('ssh://git@gitlab.example.com/org/repo: refused', 'ssh://[USER]@gitlab.example.com/org/repo: refused'),
    ('remote: access denied for dev.one@example.com on 10.0.0.7',
     'remote: access denied for [EMAIL] on 10.0.0.7'),
], ids=['ssh-remote', 'url-userinfo', 'ssh-url', 'an-address'])
def test_without_emails_keeps_the_host_of_a_user_at_a_host(stderr, kept):
    """(REVIEW-3 ingestion-plugins-01) A checkout's stderr names the host it failed on as ``user@host``; the email rule
    hid it as ``[EMAIL]``, though the docstring keeps hosts. The user still goes."""
    assert pii_redaction.without_emails(stderr) == kept


@pytest.mark.parametrize(('text', 'redacted'), [
    ("mail O'Brien@X.com today", 'mail [EMAIL] today'),
    ("write to o'brien.smith+vip@example.com.", 'write to [EMAIL].'),
    ("'rhea@example.com' said", "'[EMAIL]' said"),
    ('see https://x.example.com/p?a=b&user=bo@x.org#top now', 'see https://x.example.com/p?a=b&user=[EMAIL]#top now'),
    ('https://x.example.com/u/bo@x.org', 'https://x.example.com/u/[EMAIL]'),
    ('mailto:jo.ann@example.com', 'mailto:[EMAIL]'),
    ("it's bo@x.org", "it's [EMAIL]"),
], ids=['apostrophe', 'apostrophe-dots-plus', 'between-quotes', 'url-query', 'url-path', 'mailto', 'word-before'])
def test_an_address_is_replaced_whole_and_nothing_around_it(text, redacted):
    """(REVIEW-3 retention-01, stream R3D) ``o'brien@x.com`` came out ``o'[EMAIL]``: the rule's local part stopped at
    the apostrophe RFC 5322 allows. It takes the whole local part now, and still leaves a URL's path, query and
    fragment, and a quote or a word before an address, as they are."""
    assert redact_text(text).text == redacted
    assert pii_redaction.without_emails(text) == redacted


def test_email_addresses_reads_them_as_the_rule_does():
    assert pii_redaction.email_addresses("to O'Brien@X.com and https://x.example.com/?u=bo@x.org") == [
        "O'Brien@X.com", 'bo@x.org']


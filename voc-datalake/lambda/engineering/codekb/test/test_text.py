"""What the KB keeps of a repository's text: no credential, no e-mail address, no control character, bounded."""
from engineering.codekb.text import EMAIL, EMAIL_RE, kb_text


def test_email_masked():
    assert kb_text('Ask maintainer@example.com or ops.team+kb@mail.example.org.', 200) == \
        f'Ask {EMAIL} or {EMAIL}.'


def test_the_email_mask_is_pii_redactions_own_pattern():
    from shared.pii_redaction import _EMAIL_RE
    assert EMAIL_RE.pattern == _EMAIL_RE.pattern
    assert EMAIL_RE.flags == _EMAIL_RE.flags


def test_a_fake_access_key_is_masked():
    assert 'AKIAIOSFODNN7EXAMPLE' not in kb_text('key AKIAIOSFODNN7EXAMPLE here', 200)


def test_a_cut_comes_after_the_mask_so_no_half_secret_is_left():
    text = kb_text('x' * 10 + ' AKIAIOSFODNN7EXAMPLE', 20)
    assert 'AKIA' not in text
    assert len(text) <= 20


def test_control_characters_are_dropped_and_newlines_kept():
    assert kb_text('a\x00b\x1bc\nd\x7f', 50) == 'abc\nd'

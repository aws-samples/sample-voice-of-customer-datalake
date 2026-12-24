"""The credential redaction's patterns stay linear, and their bounds mask exactly what they say.

The gate's redaction took time that grew with the square of a long run of name characters, because a name part next
to a secret keyword was unbounded (``[\\w.-]*``) and was tried from every position. The regression test pins the
patterns' shape, not a clock: every name part (any character class holding ``\\w``, however it is spelled) and the
private-key block's body is bounded. The timing test in codekb/test/test_round2.py stays as an unregistered guard.
"""
import re

import pytest

from engineering.quality_gate.text import _SECRET_PATTERNS, REDACTED, redact

# A name part (any character class holding \w) or the key block's body ([\s\S]), with the quantifier after it.
_RUN = re.compile(r'(\[[^\]]*\\w[^\]]*\]|\[\\s\\S\])(\{\d*,?\d*\}\+?|\*\+?|\+\+?|\?)')
_BOUNDED = re.compile(r'\{\d*,\d+\}\+?|\{\d+\}\+?')
# A value no scanner takes for a credential where it is written: it is joined into the texts below at run time.
_VALUE = 'abcdefgh' + '1234'


def _runs(pattern: re.Pattern[str]) -> list[tuple[str, str]]:
    return _RUN.findall(pattern.pattern)


def test_every_name_part_and_key_body_in_the_redaction_is_bounded():
    unbounded = [(p.pattern[:60], cls, q) for p in _SECRET_PATTERNS for cls, q in _runs(p) if not _BOUNDED.fullmatch(q)]
    assert unbounded == []
    # the check reads something: the keyword patterns and the key block each have runs to judge
    assert sum(len(_runs(p)) for p in _SECRET_PATTERNS) >= 5


def test_the_shape_check_sees_a_name_part_however_it_is_spelled():
    for spelling in (r'[\w.-]*', r'[\w.\-]*', r'[-\w.]+', r'[\w]*'):
        assert [q for _cls, q in _RUN.findall(spelling) if not _BOUNDED.fullmatch(q)], spelling


def _quoted(name: str) -> str:
    return name + ' = "' + _VALUE + '"'


@pytest.mark.parametrize(('text', 'masked'), [
    (_quoted('x' * 64 + 'token'), True),          # 64 name characters before the keyword: masked
    (_quoted('x' * 65 + 'token'), False),         # 65: not
    (_quoted('token' + 'x' * 155), True),         # a 160-character name
    (_quoted('token' + 'x' * 156), False),        # a 161-character name
], ids=['keyword-after-64', 'keyword-after-65', 'name-160', 'name-161'])
def test_a_quoted_value_is_masked_within_the_name_bounds_only(text, masked):
    assert (_VALUE not in redact(text)) is masked


@pytest.mark.parametrize(('name', 'masked'), [
    ('x' * 64 + 'PASSWORD', True),
    ('x' * 65 + 'PASSWORD', False),
    ('PASSWORD' + 'x' * 64, True),
    ('PASSWORD' + 'x' * 65, False),
], ids=['prefix-64', 'prefix-65', 'suffix-64', 'suffix-65'])
def test_a_bare_config_value_is_masked_within_64_name_characters_either_side(name, masked):
    assert (_VALUE not in redact(name + '=' + _VALUE)) is masked


@pytest.mark.parametrize(('body', 'masked'), [(10_000, True), (10_001, False)], ids=['body-10000', 'body-10001'])
def test_a_private_key_block_is_masked_up_to_10000_characters_between_its_lines(body, masked):
    block = '-----BEGIN RSA PRIVATE KEY-----' + 'A' * body + '-----END RSA PRIVATE KEY-----'
    assert (redact(block) == REDACTED) is masked

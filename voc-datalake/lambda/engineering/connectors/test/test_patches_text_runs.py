"""A binary file's text is read by the write rules too (8.00.00 review, engineering-08; connectors/patches.py
``text_runs``): git's probe looks for a NUL byte in the first 8000 bytes only, so text behind one NUL byte, or UTF-16
text with one control character, passed as binary and was pushed unread. Now its printable runs join the added
lines the broker checks for quoted reviews and personal data."""
from __future__ import annotations

from typing import Any

import pytest

from engineering.connectors.patches import MIN_TEXT_RUN, text_runs
from engineering.connectors.test.test_patches import PNG, binary_section, reader, s3, submission

__all__ = ['s3']   # (the fixture of test_patches.py's moto bucket)

QUOTE = 'The refund took three weeks and nobody answered my emails, really'


@pytest.mark.parametrize('content', [
    b'\x00' + QUOTE.encode() * 400,                               # (one NUL byte, then text past the probe)
    b'\x00\x01' + QUOTE.encode('utf-16-le') + b'\x01\x00' * 3,    # (UTF-16 with a control character)
    b'\x00\x01' + QUOTE.encode('utf-16-be'),
], ids=['nul-then-text', 'utf-16-le-with-a-control-character', 'utf-16-be'])
def test_a_binary_files_text_is_among_the_lines_the_write_rules_read(s3: Any, content: bytes) -> None:
    patches_, _ = reader(s3, binary_section('literal', content, len(content),
                                            b'new file mode 100644\nindex 0000000..2222222'))
    contents = patches_.contents(submission())
    assert any(QUOTE in line for line in contents.added_lines)


def test_an_images_stray_bytes_are_no_text() -> None:
    assert text_runs(PNG + b'\x00\xff\x89\x10' * 512) == []
    assert text_runs(b'\x00' + b'x' * (MIN_TEXT_RUN - 1)) == []
    assert text_runs(b'\x00' + b'x' * MIN_TEXT_RUN) == ['x' * MIN_TEXT_RUN]

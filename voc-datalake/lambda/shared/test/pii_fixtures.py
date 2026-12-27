"""A stand-in Comprehend client for the PII tests (shared/pii_redaction.py ``_comprehend``): one that fails as a
throttled call does, or one that finds every occurrence of a name (8.01.00, G121)."""
from __future__ import annotations

from typing import Any
from unittest.mock import Mock


def comprehend_client(*, fails: bool, name: str = 'Jane Doe') -> Mock:
    """A Comprehend client whose ``detect_pii_entities`` raises (``fails``) or answers ``name``'s first occurrence as a
    NAME entity (none when the text does not hold it)."""
    client = Mock()
    if fails:
        client.detect_pii_entities.side_effect = RuntimeError('throttled')
        return client

    def detect(Text: str, LanguageCode: str) -> dict[str, Any]:  # noqa: N803 - boto3's argument names
        start = Text.find(name)
        if start < 0:
            return {'Entities': []}
        return {'Entities': [{'Type': 'NAME', 'BeginOffset': start, 'EndOffset': start + len(name), 'Score': 0.99}]}

    client.detect_pii_entities.side_effect = detect
    return client

"""Run ``processor.handler.process_feedback`` with no AWS call: the enrichment model answers ``llm``."""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from typing import Any
from unittest.mock import MagicMock, patch

from processor import handler


@contextmanager
def stubbed_enrichment(llm: dict, categories: list[dict]) -> Generator[MagicMock]:
    """Language detection (English), Translate (a no-op), Comprehend sentiment (neutral) and the
    categories config stubbed; Bedrock answers ``llm``. Yields the model double."""
    with patch.object(handler, 'detect_language', return_value='en'), \
         patch.object(handler, 'translate_text', side_effect=lambda text, *_: text), \
         patch.object(handler, 'get_comprehend_sentiment', return_value={'label': 'neutral', 'score': 0.0}), \
         patch.object(handler, 'invoke_bedrock_llm', return_value=llm) as model, \
         patch.object(handler, 'get_categories_config', return_value=categories):
        yield model


def process_with_model(record: dict, llm: dict, categories: list[dict]) -> Any:
    """``process_feedback(record)`` with Comprehend, Translate, the duplicate check and Bedrock stubbed."""
    with patch.object(handler, 'check_duplicate', return_value=False), stubbed_enrichment(llm, categories):
        return handler.process_feedback(record)

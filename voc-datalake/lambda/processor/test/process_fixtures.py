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


def processor_context() -> MagicMock:
    """The processor's Lambda context, five minutes left (the idempotency config reads the time left)."""
    context = MagicMock(function_name='voc-processor', memory_limit_in_mb=1024, aws_request_id='req-1',
                        invoked_function_arn='arn:aws:lambda:us-east-1:123456789012:function:voc-processor')
    context.get_remaining_time_in_millis.return_value = 300_000
    return context


@contextmanager
def offline_enrichment_steps() -> Generator[None]:
    """Every step of ``process_feedback`` around the model stubbed: no idempotency store, no duplicate, English text,
    Translate a no-op, Comprehend negative (-0.6), no categories instruction and no dimensions. A test patches the
    model, the write and what else it drives itself."""
    with patch.object(handler, 'persistence_layer', None), patch.object(handler, 'idempotency_config', None), \
         patch.object(handler, 'check_duplicate', return_value=False), \
         patch.object(handler, 'detect_language', return_value='en'), \
         patch.object(handler, 'translate_text', side_effect=lambda text, *_: text), \
         patch.object(handler, 'get_comprehend_sentiment', return_value={'label': 'negative', 'score': -0.6}), \
         patch.object(handler, 'build_categories_instruction', return_value=''), \
         patch.object(handler, 'get_dimensions_config', return_value=[]):
        yield

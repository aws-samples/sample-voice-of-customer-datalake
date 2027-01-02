"""Test support for manual_import_processor.py's parse jobs."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock


def empty_parse_answer() -> dict[str, Any]:
    """Bedrock's ``invoke_model`` answer to a parse that found no review and left nothing unparsed."""
    return {'body': MagicMock(read=lambda: json.dumps({
        'content': [{'type': 'text', 'text': '{"reviews": [], "unparsed_sections": []}'}]}).encode())}

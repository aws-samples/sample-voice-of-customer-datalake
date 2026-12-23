"""The extractor bundle is self-contained (lib/stacks/core-stack.ts PRODUCT_DOC_EXTRACTOR_FILES).

The CDK asset ships ONLY the handler and the standard-library-only shared modules it imports; the runtime
adds boto3 and there is no layer. Imported from a copy of exactly those files (shared/test/bundle_import.py),
the handler must load, and every app module it loads must be one of the copies. The list is read from the
stack source, so the two cannot drift.
"""
from __future__ import annotations

import re

from shared.test.bundle_import import LAMBDA_ROOT, imported_from_bundle

CORE_STACK = LAMBDA_ROOT.parent / 'lib' / 'stacks' / 'core-stack.ts'


def _bundle_files() -> tuple[str, ...]:
    block = re.search(r'PRODUCT_DOC_EXTRACTOR_FILES = \[(.*?)\] as const', CORE_STACK.read_text('utf-8'), re.DOTALL)
    assert block, 'PRODUCT_DOC_EXTRACTOR_FILES not found in core-stack.ts'
    return tuple(re.findall(r"'([^']+)'", block.group(1)))


def test_the_stack_lists_the_handler_and_shared_modules_only():
    files = _bundle_files()
    assert files[0] == 'product_doc_extractor/handler.py'
    assert all(file.startswith('shared/') for file in files[1:])


def test_the_handler_imports_with_only_the_bundled_files(tmp_path, monkeypatch):
    files = _bundle_files()
    with imported_from_bundle(files, 'product_doc_extractor.handler', tmp_path, monkeypatch) as (handler, loaded):
        assert callable(handler.lambda_handler)
        assert loaded == sorted(files)

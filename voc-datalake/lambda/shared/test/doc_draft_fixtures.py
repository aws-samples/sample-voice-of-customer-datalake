"""Test doubles shared by the document generator's and the migration scripts' S3 tests."""
from typing import Any


class S3Passthrough:
    """A boto3 S3 client that answers every call as the real one does: a test subclasses it and overrides only the
    calls whose answer it changes (a refusal, a denial, a write slipped in)."""

    def __init__(self, s3: Any) -> None:
        self._s3 = s3

    def __getattr__(self, name: str) -> Any:
        return getattr(self._s3, name)

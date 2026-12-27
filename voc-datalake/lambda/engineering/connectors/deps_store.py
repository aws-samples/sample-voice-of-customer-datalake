"""The dependency caches' S3 keys as their filler writes them, and its hand-on to itself (docs/autonomous-engineering.md,
"The dependency caches").

Every object of an entry is written create-only (``If-None-Match: *``): the stashed lock file, each artifact (with its
sha256, which S3 checks against the bytes it received), the derived index files, ``REFUSED`` and ``READY`` last. An
object of an entry is fixed by its key (the lock file's bytes, an artifact's pinned hash, the index lines of locked
versions), so a put that finds its key taken (412) finds the same bytes there, and a fill that resumes keeps what an
earlier one stored. A key's read answers 403 to this role for a missing object (it has no ListBucket), as 404 does:
both are "not there".

A fill hands itself on with an asynchronous invoke of its own function (``LambdaHandOn``: by its name, which Lambda
sets as ``AWS_LAMBDA_FUNCTION_NAME``); lib/stacks/engineering-cache.ts grants that one invoke.
"""
from __future__ import annotations

import base64
import hashlib
import json
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Final, Protocol

from botocore.exceptions import BotoCoreError, ClientError

from engineering.connectors.cache import CacheFailed
from engineering.connectors.cache_layout import EntryFile, EntryRefused
from engineering.workspace.store import WRITE_BACKOFF_S, WRITE_TRIES, read_refusal

#: The event of a dependency fill (``cache.lambda_handler`` routes it on its ``mode``).
DEPS_MODE: Final = 'deps'
#: The function a fill hands itself on to: its own (Lambda's own variable).
FUNCTION_NAME_ENV: Final = 'AWS_LAMBDA_FUNCTION_NAME'
WRITE_FAILED: Final = 'the dependency cache could not be written'
READ_FAILED: Final = 'the dependency cache could not be read'


class DepsStore(Protocol):
    def stat(self, key: str) -> EntryFile | None:
        """The object at ``key`` (``path`` is the key) with its size and the sha256 S3 holds of it, None when absent."""
        ...

    def read(self, key: str, limit: int) -> bytes | None:
        """The object at ``key``, None when absent; ``EntryRefused`` past ``limit`` bytes."""
        ...

    def put_file(self, key: str, path: str, sha256: str) -> bool:
        """``path`` written to ``key`` create-only with its sha256 (hex); False when the key was taken."""
        ...

    def put_bytes(self, key: str, body: bytes, content_type: str = 'application/octet-stream') -> bool:
        """``body`` written to ``key`` create-only with its sha256; False when the key was taken."""
        ...


def _checksum(sha256: str) -> str:
    return base64.b64encode(bytes.fromhex(sha256)).decode('ascii')


@dataclass(frozen=True)
class S3DepsStore:
    """The raw bucket's dependency-cache keys (``engineering/cache/<connection>/deps/…``)."""

    s3: Any
    bucket: str
    #: The wait between tries when another conditional write of a key is in flight (a test's records it).
    sleep: Callable[[float], None] = field(default=time.sleep)

    def stat(self, key: str) -> EntryFile | None:
        try:
            head = self.s3.head_object(Bucket=self.bucket, Key=key, ChecksumMode='ENABLED')
        except ClientError as error:
            if read_refusal(error) is None:
                raise CacheFailed(READ_FAILED) from None
            return None
        except BotoCoreError:
            raise CacheFailed(READ_FAILED) from None
        checksum = str(head.get('ChecksumSHA256') or '')
        try:
            sha256 = base64.b64decode(checksum, validate=True).hex() if checksum else ''
        except ValueError:
            sha256 = ''
        return EntryFile(path=key, size=int(head.get('ContentLength') or 0), sha256=sha256)

    def read(self, key: str, limit: int) -> bytes | None:
        try:
            answer = self.s3.get_object(Bucket=self.bucket, Key=key)
            body = answer['Body'].read(limit + 1)
        except ClientError as error:
            if read_refusal(error) is None:
                raise CacheFailed(READ_FAILED) from None
            return None
        except BotoCoreError:
            raise CacheFailed(READ_FAILED) from None
        if len(body) > limit:
            raise EntryRefused(f'the stashed lock file is over {limit // (1024 * 1024)} MB')
        return bytes(body)

    def put_file(self, key: str, path: str, sha256: str) -> bool:
        def put() -> None:
            with open(path, 'rb') as body:
                self.s3.put_object(Bucket=self.bucket, Key=key, Body=body, IfNoneMatch='*',
                                   ChecksumAlgorithm='SHA256', ChecksumSHA256=_checksum(sha256))
        return self._created(put)

    def put_bytes(self, key: str, body: bytes, content_type: str = 'application/octet-stream') -> bool:
        checksum = _checksum(hashlib.sha256(body).hexdigest())
        return self._created(lambda: self.s3.put_object(
            Bucket=self.bucket, Key=key, Body=body, IfNoneMatch='*', ContentType=content_type,
            ChecksumAlgorithm='SHA256', ChecksumSHA256=checksum))

    def _created(self, put: Callable[[], object]) -> bool:
        """``put`` once it lands: False on 412 (the key was taken), tried again after a short wait on S3's 409 (another
        conditional write of it still in flight), at most ``WRITE_TRIES`` times, as the checkout cache's READY is."""
        for attempt in range(1, WRITE_TRIES + 1):
            try:
                put()
            except ClientError as error:
                code = str(error.response.get('Error', {}).get('Code'))
                if code in {'PreconditionFailed', '412'}:
                    return False
                if code in {'ConditionalRequestConflict', '409'} and attempt < WRITE_TRIES:
                    self.sleep(WRITE_BACKOFF_S * attempt)
                    continue
                raise CacheFailed(WRITE_FAILED) from None
            except (BotoCoreError, OSError):
                raise CacheFailed(WRITE_FAILED) from None
            return True
        raise CacheFailed(WRITE_FAILED)   # (not reached: the loop answers)


def deps_event(connection: str, lockfile_hash: str, generation: int, kind: str, hand_overs: int = 0) -> dict[str, Any]:
    """The event of a dependency fill of one entry, ``hand_overs`` the fills of it handed on before this one."""
    return {'mode': DEPS_MODE, 'connection': connection, 'lockfile': lockfile_hash, 'generation': generation,
            'kind': kind, 'hand_overs': hand_overs}


@dataclass(frozen=True)
class LambdaHandOn:
    """A dependency fill started on this function, asynchronously (nothing waits for it)."""

    client: Any
    function_name: str

    def __call__(self, event: Mapping[str, Any]) -> None:
        try:
            self.client.invoke(FunctionName=self.function_name, InvocationType='Event',
                               Payload=json.dumps(dict(event)).encode())
        except (ClientError, BotoCoreError):
            raise CacheFailed('the dependency fill could not be handed on') from None

"""A moto world's DynamoDB tables and S3 buckets, kept and put back: a world seeded once per test process is
restored into each later ``mock_aws()`` instead of being seeded again through the API.

Call both inside an active ``mock_aws()`` context, on moto's default account. A restore puts back a copy, so a test
that writes never changes what the next world starts from. DynamoDB tables are deep-copied (moto's items copy
themselves); S3 buckets go through pickle, because moto's keys keep their bytes in a temporary file that only their
pickle state carries.
"""
from __future__ import annotations

import copy
import pickle
from dataclasses import dataclass
from typing import Any

from moto.core.models import DEFAULT_ACCOUNT_ID
from moto.dynamodb.models import dynamodb_backends
from moto.s3.models import s3_backends

#: The region every moto world here seeds in.
REGION = 'us-east-1'
#: moto's S3 backend is per partition, not per region.
_S3_PARTITION = 'aws'


@dataclass(frozen=True)
class MotoState:
    """The tables (moto's own objects, never handed out) and the buckets (pickled) of one world."""

    tables: dict[str, Any]
    buckets: bytes


def capture() -> MotoState:
    """The current mock's tables and buckets, as they are now."""
    return MotoState(tables=copy.deepcopy(dynamodb_backends[DEFAULT_ACCOUNT_ID][REGION].tables),
                     buckets=pickle.dumps(s3_backends[DEFAULT_ACCOUNT_ID][_S3_PARTITION].buckets))


def restore(state: MotoState) -> None:
    """Put a copy of ``state`` into the current mock, replacing its tables and buckets."""
    dynamodb_backends[DEFAULT_ACCOUNT_ID][REGION].tables = copy.deepcopy(state.tables)
    s3_backends[DEFAULT_ACCOUNT_ID][_S3_PARTITION].buckets = pickle.loads(state.buckets)  # noqa: S301 - our own bytes

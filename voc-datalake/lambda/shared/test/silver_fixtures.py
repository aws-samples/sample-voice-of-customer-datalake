"""Read back the kept Silver versions (``shared/silver_provenance.py``) a test wrote to a moto bucket."""
import json
import os

import boto3


def ensure_raw_bucket(bucket: str | None = None) -> str:
    """The raw bucket a Silver version is kept in (``bucket``, else ``RAW_DATA_BUCKET``), made in the active moto world
    (idempotent in us-east-1): since 8.00.00 an in-place change of a review is not made without its version, so a world
    that changes one needs the bucket. Call inside ``mock_aws``; returns the bucket's name."""
    name = bucket or os.environ.get('RAW_DATA_BUCKET', '')
    if name:
        boto3.client('s3', region_name='us-east-1').create_bucket(Bucket=name)
    return name


def kept_versions(bucket: str) -> list[dict]:
    """Every current object under ``silver/`` in ``bucket``, decoded, with its ``key``; call inside ``mock_aws``."""
    s3 = boto3.client('s3', region_name='us-east-1')
    listed = s3.list_objects_v2(Bucket=bucket, Prefix='silver/').get('Contents', [])
    keys = [entry.get('Key', '') for entry in listed]
    return [{'key': key, **json.loads(s3.get_object(Bucket=bucket, Key=key)['Body'].read())} for key in keys]

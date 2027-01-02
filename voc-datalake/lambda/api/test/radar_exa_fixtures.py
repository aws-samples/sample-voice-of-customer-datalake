"""The Exa key's SSM parameter as the Radar key route tests read it back (moto SSM)."""
from __future__ import annotations

from typing import Any

import boto3
import pytest

#: A save's answer: the key stored and configured.
SAVED = (200, {'success': True, 'exa_configured': True})


def stored_parameter(name: str) -> dict[str, Any] | None:
    """The SecureString ``name``, decrypted, or None when there is none."""
    ssm = boto3.client('ssm')
    try:
        return ssm.get_parameter(Name=name, WithDecryption=True)['Parameter']
    except ssm.exceptions.ParameterNotFound:
        return None


def saved_parameter(status: int, body: Any, name: str) -> dict[str, Any]:
    """A save answered ``SAVED`` and ``name`` was stored: the parameter (the test fails otherwise)."""
    if (status, body) != SAVED:
        pytest.fail(f'the save answered {(status, body)!r}, not {SAVED!r}')
    stored = stored_parameter(name)
    if stored is None:
        pytest.fail(f'{name} was not stored')
    return stored

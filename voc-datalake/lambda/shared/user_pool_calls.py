"""One directory call on the deployment's app user pool (``USER_POOL_ID``), for the readers that look a person up:
the morning brief's reader lookup (briefing/identity.py) and the decision mail's recipients
(agents/decision_mail/recipients.py)."""
from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from shared.briefing_store import USER_POOL_ENV
from shared.logging import logger


def user_pool_call(client: Any, operation: str, unavailable: Callable[[str], Exception], *, failure_log: str = '',
                   **kwargs: Any) -> dict | None:
    """Cognito's answer to ``operation`` (a ``cognito-idp`` client method, ``kwargs`` its arguments) on the pool
    ``USER_POOL_ID`` names; None for an account that is gone (``UserNotFoundException``). ``unavailable(reason)`` is
    raised when no pool is configured or Cognito could not answer (``failure_log``, when given, logged first for a
    refusal of Cognito's own)."""
    pool = os.environ.get(USER_POOL_ENV, '')
    if not pool:
        raise unavailable('USER_POOL_ID is not configured')
    try:
        return getattr(client, operation)(UserPoolId=pool, **kwargs)
    except ClientError as exc:
        if exc.response.get('Error', {}).get('Code') == 'UserNotFoundException':
            return None
        if failure_log:
            logger.exception(failure_log, extra={'operation': operation})
        raise unavailable(operation) from exc
    except BotoCoreError as exc:
        raise unavailable(operation) from exc

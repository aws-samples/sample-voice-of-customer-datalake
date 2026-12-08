"""The erasure by email's calls on voc-participants for a workspace person who holds an ask and tokens (7.480.00, the
round-1 review's blocking finding): since 7.454.00 such a person's ask recipient row is stripped in the workspace
(``WS#{ws}#ASK#{id}``), and since 7.480.00 each of their tokens (``TOKEN#{sha}``, deployment-wide by design) is
released by a conditional DeleteItem. Every call the job sends is held to the worker's grants
(lib/stacks/retention-participants.ts ``PARTICIPANT_ACCESS``), as test_participant_erasure.py's recording test holds
the deployment person's."""
from __future__ import annotations

from typing import Any

import pytest

from jobs.retention.test.test_participant_erasure import (
    PARTICIPANTS_TABLE,
    A,
    _all_granted,
    _erase,
    _seed,
    people,  # noqa: F401 (the fixture, registered here and read through `request`)
    recorded_calls,
)
from jobs.retention.test.test_workspace_erasure import WS
from shared.participants_asks import (
    RESPONSE_SK,
    UNSUBSCRIBE_SK,
    create_ask,
    mint_response_token,
    mint_unsubscribe_token,
    resolve_token,
)


def test_a_workspace_person_with_an_ask_and_tokens_is_erased_by_granted_calls_only(aws, request: pytest.FixtureRequest,
                                                                                      worker_context):
    participants: Any = request.getfixturevalue('people')
    ids = _seed(aws, participants)
    person_id = ids[WS]
    ask = create_ask(participants, {'subject': 'How did it go?'}, [person_id], 'sub-ada', workspace=A)
    response = mint_response_token(participants, ask, person_id, workspace=A)
    unsubscribe = mint_unsubscribe_token(participants, person_id, workspace=A)

    with recorded_calls(aws) as calls:
        assert _erase(aws, worker_context)['status'] == 'completed'

    actions = _all_granted(calls)
    assert {'DeleteItem', 'UpdateItem'} <= actions
    assert any(action == 'DeleteItem' and table == PARTICIPANTS_TABLE and any(key.startswith('TOKEN#') for key in keys)
               for action, table, keys in calls)
    assert resolve_token(participants, unsubscribe, UNSUBSCRIBE_SK) is None
    assert resolve_token(participants, response, RESPONSE_SK) is None

"""The run's coach saying its proposal on the engineering bus (8.00.00): ``skill.proposed`` from the coach's own source.

The learning loop (``learning/loop.py``) runs in voc-engineering-runtime, whose role speaks on the bus only as the
supervisor: the bus's policy denies it any other source. The coach's source, ``voc.engineering/coach/<ws>/<run>``
(bus/senders.py: run-scoped, so the router holds it to the run and its refs), is the coach agent role's
(lib/stacks/engineering-bus-source.ts), which the runtime may assume as it assumes every agent role
(lib/stacks/engineering-runtime.ts ``createAgentRole``). So the announcement the proposer built
(``coach/proposer.py`` ``Proposal``: a checked message, its id made from the change) is put on the bus with that
role's session, tagged with the run (``ws``, ``run``, the coach's agent ``coach-0``, the run's connection), and narrowed
by its session policy to ``events:PutEvents`` alone (``launcher.VOICE_SESSION_POLICY``): the coach's other grants are an
agent session's, of which this needs none.

Best effort, never raised: the proposal is in the skills store's history whatever comes of this, and the outcome
names what came of the announcement (``published``, or why not). The message's id is the change's, so a second
publish of it (a retried retrospective) is a redelivery the router dedupes.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final, Protocol

from botocore.exceptions import BotoCoreError, ClientError

from engineering.bus.publish import EventBridgePublisher, PublishError
from engineering.bus.schema import parse
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.launcher import RoleSession
from shared.logging import logger

COACH_ROLE: Final = 'coach'
#: The coach's one agent of a run, as a session names it (``<role>-<index>``: ``interface.agent_index``).
COACH_AGENT: Final = 'coach-0'
NOTHING_PROPOSED: Final = 'nothing was proposed'


class VoiceLauncher(Protocol):
    """What gives the coach its voice: ``launcher.Launcher``."""

    def voice_for(self, *, role: str, connection: str, run_id: str, agent_id: str) -> RoleSession: ...


def _events_client(session: RoleSession, region: str) -> Any:
    import boto3
    return boto3.client('events', region_name=region, aws_access_key_id=session.access_key_id,
                        aws_secret_access_key=session.secret_access_key, aws_session_token=session.session_token)


def say_proposal(announcement: Mapping[str, Any] | None, *, launcher: VoiceLauncher, bus_name: str, region: str,
                 run_id: str, connection: str,
                 client_for: Callable[[RoleSession, str], Any] | None = None) -> dict[str, Any]:
    """Publish the coach's ``announcement`` (``{source, message}``, ``learning.loop.Learned.announcement``) as the
    run's coach; what came of it, ``{published, event_id}`` or ``{published: false, reason}`` (never raised).
    ``client_for(session, region)``: the EventBridge client on that session (boto3's by default)."""
    if not announcement:
        return {'published': False, 'reason': NOTHING_PROPOSED}
    if not bus_name:
        return {'published': False, 'reason': 'this deployment names no engineering bus'}
    try:
        message = parse(announcement.get('message'))
        source = str(announcement.get('source', ''))
        session = launcher.voice_for(role=COACH_ROLE, connection=connection, run_id=run_id, agent_id=COACH_AGENT)
        client = (client_for or _events_client)(session, region)
        EventBridgePublisher(client, bus_name, source).publish(message)
    # (RuntimeRefused is a ValueError, so it is caught before the schema's: a refused role session is the bus not
    # reached as the coach, never an announcement off the schema)
    except (RuntimeRefused, PublishError, ClientError, BotoCoreError):
        logger.warning('engineering learn: the coach\'s announcement was not said on the bus', extra={'run_id': run_id},
                       exc_info=True)
        return {'published': False, 'reason': 'the bus could not be reached as the coach'}
    except ValueError:   # (a MessageError: the announcement is off voc-msg/1)
        logger.exception('engineering learn: the coach\'s announcement is off the message schema',
                         extra={'run_id': run_id})
        return {'published': False, 'reason': 'the announcement is off the message schema'}
    return {'published': True, 'event_id': message.event_id}

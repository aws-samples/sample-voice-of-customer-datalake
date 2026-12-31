"""An administrator's skill decision said on the engineering bus (8.00.00): ``skill.accepted`` and ``skill.rolled_back``.

The skills store makes each change in its own transaction and writes the change's announcement on the action's log
row (``SkillStore._log``: its id, type and line). Once that transaction is in, the Agents API says it on the bus from
its own source (``voc.engineering/api``, as a person: bus/senders.py ``API_TYPES``), in the conversation of the run
the changed version came from, so the run that proposed a version (its coach) shows what became of it (D4):

- an acceptance: the accepted version's run (``Reason.run_id``: a coach's proposal names the run it learned from);
- a rollback: the run of the version the rollback replaced (the announcement's ``from_version``), whose proposal it
  undoes.

A change no run made (a person's own version, a template's adoption or seed, the replaced version a person's) has no
run conversation to go to: its announcement stays on its log row only (``published: false``, ``reason`` says why).
Publishing is after the change, best effort: a bus that cannot be reached leaves the change made and says so
(``published: false``); the message's id is made from the change (``bus.publish.change_event_id``), so a second
publish of it is a redelivery the router dedupes.

The coach's ``skill.proposed`` is the coach's own to say (runtime/coach_voice.py), never this module's.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final, Protocol

from botocore.exceptions import BotoCoreError, ClientError

from engineering.bus.publish import PublishError, change_event_id
from engineering.bus.schema import ID, Message, Party, fit_summary, parse
from engineering.quality_gate.text import redact
from engineering.skills.store import Announcement, SkillVersion
from shared.logging import logger
from shared.timestamps import utc_micro_stamp

#: The types an administrator's decision announces here (``skills/store.py`` ``ANNOUNCED``); a proposal is not one.
DECISIONS: Final = frozenset({'skill.accepted', 'skill.rolled_back'})
#: Why an announcement was not said on the bus.
NO_RUN: Final = 'the change came from no run: kept on its log row only'
NO_BUS: Final = 'this deployment names no engineering bus: kept on its log row only'
NOT_REACHED: Final = 'the bus could not be reached: kept on its log row only'
NOT_A_PARTY: Final = 'the person is not a bus party id: kept on its log row only'
UNREAD_RUN: Final = 'the replaced version could not be read: kept on its log row only'


class Publisher(Protocol):
    """What it publishes through: bus.publish.EventBridgePublisher, with the API's source."""

    def publish(self, message: Message) -> None: ...


@dataclass(frozen=True)
class Said:
    """What came of one announcement: ``published``, and the run and the message id, or why not."""

    published: bool
    run_id: str = ''
    event_id: str = ''
    reason: str = ''

    def view(self) -> dict[str, Any]:
        out: dict[str, Any] = {'published': self.published}
        if self.published:
            out |= {'run_id': self.run_id, 'event_id': self.event_id}
        else:
            out['reason'] = self.reason
        return out


def decision_message(announcement: Announcement, *, run_id: str, by: str, at: datetime) -> Message:
    """The decision as a checked ``voc-msg/1`` message from the person ``by`` to the run ``run_id``: its id made from
    the change, its summary the announcement's line (credential-shaped text redacted, cut to a summary's bytes)."""
    message = Message(
        event_id=change_event_id(at, announcement.id), ws=announcement.ws, run_id=run_id, thread_id='skills',
        attempt=0, sender=Party('human', by), to=Party('run', run_id), type=announcement.type,
        summary=fit_summary(redact(announcement.summary)), at=utc_micro_stamp(at))
    return parse(message.to_dict())


def announced_run(announcement: Announcement, changed: SkillVersion,
                  version_of: Callable[[str, int], SkillVersion]) -> str:
    """The run whose conversation hears the decision ('' for none): an acceptance's version's own run; a rollback's,
    the run of the version it replaced (``version_of(connection, version)``, read only for a rollback)."""
    if announcement.type == 'skill.accepted':
        return changed.reason.run_id
    replaced = announcement.from_version
    if announcement.type != 'skill.rolled_back' or replaced is None:
        return ''
    return version_of(replaced.connection, replaced.version).reason.run_id


def say_decision(publisher: Publisher | None, announcement: Announcement, changed: SkillVersion, *, by: str,
                 version_of: Callable[[str, int], SkillVersion]) -> Said:
    """Say an administrator's decision on the bus, after its transaction (module doc); never raises for the bus: the
    change is made whatever comes of this."""
    # (8.00.00 review: the replaced version's read, a rollback's, is inside the promise too: a throttle or a row that
    # does not parse never answers a committed rollback as a failure)
    try:
        run_id = announced_run(announcement, changed, version_of) if announcement.type in DECISIONS else ''
    except (ValueError, ClientError, BotoCoreError):   # (a SkillError is a ValueError)
        logger.warning('engineering skills: the replaced version could not be read for an announcement',
                       extra={'type': announcement.type}, exc_info=True)
        return Said(False, reason=UNREAD_RUN)
    if not run_id:
        return Said(False, reason=NO_RUN)
    if publisher is None:
        return Said(False, reason=NO_BUS)
    if not ID.match(by):
        return Said(False, reason=NOT_A_PARTY)
    try:
        at = datetime.fromisoformat(changed.accepted_at or changed.created_at)
        message = decision_message(announcement, run_id=run_id, by=by, at=at)
        publisher.publish(message)
    except ValueError:   # (a MessageError, or a time off its shape)
        logger.exception('engineering skills: an announcement is off voc-msg/1', extra={'run_id': run_id})
        return Said(False, reason='the announcement is off the message schema: kept on its log row only')
    except (PublishError, ClientError, BotoCoreError):
        logger.warning('engineering skills: an announcement was not said on the bus',
                       extra={'run_id': run_id, 'type': announcement.type}, exc_info=True)
        return Said(False, reason=NOT_REACHED)
    logger.info('engineering skills: a decision said on the bus',
                extra={'run_id': run_id, 'type': announcement.type, 'event_id': message.event_id})
    return Said(True, run_id=run_id, event_id=message.event_id)

"""What an administrator reads of the agents' skills and their scorecards (agents_handler.py's ``GET
/agents/engineering/skills…`` and ``GET /agents/engineering/scorecards/<role>``; docs/autonomous-engineering.md,
"Getting better").

Read only, and every read bounded: a GetItem, or one Query of one partition with a page cap, never a whole-table
read. The routes check the caller (an administrator acting for themselves); this module checks every input it is
handed (a role from the agent catalog, a connection id in the stored connections' shape or ``''`` for the shared
skill, a version number from 1 to ``MAX_VERSION``, a page token it made itself) and builds every key from those
checked parts alone.

- **The roles** of a scope (``roles``): each role with a version in it, its current version, the version numbers
  handed out and its newest version's summary line. A ``HEAD`` GetItem per role (13) and, for a role that has one,
  one Query of its newest version.
- **A role's history** (``history``): a page of ``PAGE`` versions, newest first, each read without its record and
  its diff; with each, its log events (accepted, rejected, rolled back, benchmarked: never a promoted version's
  source, which ``SkillStore.events`` leaves out before DynamoDB answers) and its benchmark: the rates the proposer
  claimed, apart from the benchmark an administrator recorded (measured: what readers trust). The next page's token
  is opaque to the caller and checked here: it names the scope it was made for and a checksum, so a token from
  another scope or a changed one is refused (400), and only its version number is used, formatted into the key.
- **A version** (``version``): its line, its whole record and its diff from its base (``skills/diff.py``).
- **The scorecards** (``scorecards``): ``version_card`` per version (``learning/scorecard.py``), at most
  ``MAX_COMPARED`` (``compare``); a connection's own, since a scorecard row is a connection's. Since 8.00.00 a number
  is a version of the skill the connection runs in the store (``SkillStore.resolved``: its own skill, else the shared
  one; launches resolve these, ``skills/resolve.py``), each card labelled with that scope (``CONNECTION_SOURCE`` or
  ``SHARED_SOURCE``) and read on that version's label; by default the version it runs and the ones before it, at most
  ``DEFAULT_COMPARED``. ``scope_known`` is whether every run the cards read recorded where its skill came from
  (``skill_scope``, since 8.00.00): a shared version's label is a shipped skill's before 7.50.00.

``promoted_from`` is never read here: the shared version names no connection, and its source stays in the log row
only ``SkillStore.promotion_source`` reads.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Final

from engineering.connectors.connections import CONNECTION_ID
from engineering.connectors.identity import AGENT_ROLES, current_ws
from engineering.learning.scorecard import MAX_COMPARED, ScorecardStore, VersionCard
from engineering.runtime.harness.skills import skill_label
from engineering.skills.diff import diff, to_json
from engineering.skills.model import Skill, SkillContent, SkillError
from engineering.skills.store import (
    MAX_PAGE,
    MAX_VERSION,
    SHARED,
    LogEvent,
    RecordedBenchmark,
    SkillNotFound,
    SkillStore,
    SkillVersion,
    VersionLine,
)
from engineering.skills.templates import bundled
from shared.workflow_engineering import ENGINEERING_ROLES

#: Versions a history page holds.
PAGE: Final = 20
#: The versions a comparison shows when none are asked for.
DEFAULT_COMPARED: Final = 5
#: A version number as a path or a list gives it: 1 to ``MAX_VERSION``, no leading zero.
VERSION_NUMBER: Final = re.compile(r'[1-9][0-9]{0,5}\Z')
_PAGE_SHAPE: Final = re.compile(r'[A-Za-z0-9_-]{1,400}\Z')
#: What a page's checksum is made for (a change of the page's shape is a new one).
_PAGE_SCHEMA: Final = 'voc-skill-page/1'
#: (8.00.00) Where a scorecard's version comes from: the store's version of the connection's own skill, or of the
#: shared skill the connection runs (a launch resolves one of them: skills/resolve.py), never a shipped skill's.
CONNECTION_SOURCE: Final = 'connection'
SHARED_SOURCE: Final = 'shared'


def store_label(role: str, connection: str, number: int) -> str:
    """The label a session records for ``role``'s store version ``number`` of ``connection``'s own skill (``''``: the
    shared skill's), as ``SkillVersion.label`` builds it."""
    return f'{role}@{connection}/{number}' if connection else skill_label(role, number)


def store_versions(current: int) -> list[int]:
    """The version a scope runs (``current``) and the ones before it, newest first, at most ``DEFAULT_COMPARED``
    (none for a scope with none accepted)."""
    return list(range(current, max(0, current - DEFAULT_COMPARED), -1))


def check_connection(connection: str) -> str:
    """``''`` (the shared skill) or a stored connection's id shape; 400 otherwise."""
    if connection and not CONNECTION_ID.fullmatch(connection):
        raise SkillError('connection is a connection id (1 to 63 lower-case letters, digits or "-"), or empty for '
                         'the shared skills')
    return connection


def check_role(role: str) -> str:
    if role not in AGENT_ROLES:
        raise SkillError(f'role is one of the agent roles: {", ".join(ENGINEERING_ROLES)}')
    return role


def check_version(version: str) -> int:
    if not VERSION_NUMBER.match(version):
        raise SkillError(f'a version is a whole number from 1 to {MAX_VERSION}')
    return int(version)


def _checksum(connection: str, role: str, before: int) -> str:
    return hashlib.sha256(f'{_PAGE_SCHEMA}#{connection}#{role}#{before}'.encode()).hexdigest()[:16]


def page_token(connection: str, role: str, before: int) -> str:
    """The next page's token: opaque to the caller, readable only for the same scope (``read_page_token``)."""
    text = f'{connection}#{role}#{before}#{_checksum(connection, role, before)}'
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip('=')


def read_page_token(token: str, connection: str, role: str) -> int:
    """The version a page starts below, from a token ``page_token`` made for this scope; 400 for anything else."""
    refused = SkillError('page is not a page of this history: start again from its first page')
    if not _PAGE_SHAPE.match(token):
        raise refused
    try:
        text = base64.b64decode(token + '=' * (-len(token) % 4), altchars=b'-_', validate=True).decode('ascii')
    except (binascii.Error, UnicodeDecodeError):
        raise refused from None
    parts = text.split('#')
    if len(parts) != 4 or parts[:2] != [connection, role] or not VERSION_NUMBER.match(parts[2]):
        raise refused
    before = int(parts[2])
    # (the checksum is unkeyed: it catches a corrupted or hand-edited token only, never a forged one; the scope is
    # re-checked above and the number is only ever formatted into this scope's key, so a forged one reads no more)
    if parts[3] != _checksum(connection, role, before):
        raise refused
    return before


def _rates(before: float | None, after: float | None) -> dict[str, float | None] | None:
    return None if before is None and after is None else {'before': before, 'after': after}


def _measured(recorded: RecordedBenchmark | None) -> dict[str, Any] | None:
    if recorded is None:
        return None
    run = recorded.run
    return {'before': run.before, 'after': run.after, 'passed': run.passed, 'gained': run.gained,
            'failure_case': run.failure_case, 'cases': len(run.cases), 'reasons': list(run.reasons),
            'run_ref': run.run_ref, 'by': recorded.by, 'at': recorded.at}


def _event(event: LogEvent) -> dict[str, str]:
    return {'event': event.event, 'by': event.by, 'at': event.at, 'comment': event.comment}


def line_view(line: VersionLine, events: Sequence[LogEvent]) -> dict[str, Any]:
    """A version as the history answers it."""
    base = line.base
    return {
        'version': line.version, 'status': line.status, 'summary': line.summary,
        'why': {'run_id': line.reason_run, 'failure': line.reason_failure, 'comment': line.reason_comment},
        'proposed_by': line.proposed_by, 'proposed_by_kind': line.proposed_by_kind, 'proposed_at': line.created_at,
        'accepted_by': line.accepted_by, 'accepted_at': line.accepted_at, 'rejected_by': line.rejected_by,
        'rejected_at': line.rejected_at, 'restores': line.restores,
        # (a base is the scope's own version or the shared skill's: never another connection's)
        'base': None if base is None else {'shared': base.connection == SHARED, 'version': base.version},
        'benchmark': {'claimed': _rates(line.claimed.before, line.claimed.after), 'measured': _measured(line.measured)},
        'expected_case': line.expected_case,
        'events': [_event(event) for event in events if event.version == line.version],
    }


def _record_view(found: SkillVersion) -> dict[str, Any]:
    return content_view(found.skill.content)


def content_view(content: SkillContent) -> dict[str, Any]:
    """A skill's record as the screens show it: its instructions, examples, tools, model and harness."""
    return {'instructions': content.instructions,
            'examples': [{'situation': example.situation, 'action': example.action} for example in content.examples],
            'tool_policy': list(content.tool_policy), 'model': content.model, 'harness': content.harness}


def event_spans(numbers: Sequence[int]) -> list[tuple[int, int]]:
    """A page's version numbers as ranges of at most ``MAX_PAGE`` numbers each, one events Query a range: a page
    whose versions sit far apart (numbers taken by refused proposals, another page's) is read in a few ranges
    instead of refused, at most one a version, so still bounded by the page."""
    spans: list[tuple[int, int]] = []
    for number in sorted(numbers):
        if spans and number - spans[-1][0] < MAX_PAGE:
            spans[-1] = (spans[-1][0], number)
        else:
            spans.append((number, number))
    return spans


def bundled_content(role: str) -> SkillContent:
    """The role's bundled template's content (``SkillNotFound`` for a role with none)."""
    template = bundled().skill(role)
    if template is None:
        raise SkillNotFound(f'the {role} role has no bundled template')
    return Skill.from_record(template.record).content


def template_view(role: str, lines: Sequence[VersionLine]) -> dict[str, Any] | None:
    """The role's bundled template (7.50.00): its version and label, and ``newer`` when the scope has versions and
    none of the page's was seeded from a template this recent ("Template updated": a person adopts it as a proposal,
    which an administrator accepts; never automatic). None for a role with no template."""
    template = bundled().skill(role)
    if template is None:
        return None
    seeded = max((line.template_version for line in lines if line.provenance == 'template'), default=0)
    return {'version': template.version, 'label': template.label, 'newer': bool(lines) and template.version > seeded}


def card_view(number: int, card: VersionCard, source: str) -> dict[str, Any]:
    return {'version': number, 'source': source, 'label': card.version, 'runs': card.runs,
            'pass_rate': card.pass_rate,
            'tasks_done': card.tasks_done, 'tasks_failed': card.tasks_failed, 'needs_human': card.needs_human,
            'reposts': card.reposts, 'review_rounds': card.review_rounds, 'attempts': card.attempts,
            'cost_usd': float(card.cost_usd), 'seconds': card.seconds, 'more': card.more, 'since': card.since,
            'until': card.until,
            # (7.10.00: what people's reactions on the host say a person had to do, learning/scorecard.py)
            'human_edits': {'runs': card.runs_with_human_edits, 'changes_requested': card.changes_requested,
                            'people_commits_after_merge': card.people_commits_after_merge, 'reverts': card.reverts,
                            'more': card.human_more}}


def check_versions(raw: str | None) -> list[int] | None:
    """``versions=<n,n,…>``: 1 to ``MAX_COMPARED`` version numbers, each once (None: the default)."""
    if raw is None or raw == '':
        return None
    parts = raw.split(',')
    if len(parts) > MAX_COMPARED or len(set(parts)) != len(parts):
        raise SkillError(f'versions names 1 to {MAX_COMPARED} versions, each once, separated by commas')
    return [check_version(part) for part in parts]


@dataclass(frozen=True)
class SkillViews:
    #: A low-level DynamoDB client on ``voc-engineering``.
    client: Any
    table: str

    @property
    def _skills(self) -> SkillStore:
        return SkillStore(self.client, self.table)

    def roles(self, connection: str) -> dict[str, Any]:
        """The scope's roles that have a version, in the catalog's order."""
        scope = check_connection(connection)
        skills = self._skills
        roles: list[dict[str, Any]] = []
        for role in ENGINEERING_ROLES:   # (the catalog's order of work, the coach last)
            head = skills.head(current_ws(), scope, role)
            if head is None:
                continue
            newest = skills.lines(current_ws(), scope, role, limit=1).lines
            latest = newest[0] if newest else None
            roles.append({'role': role, 'current_version': head.current_version, 'versions': head.versions,
                          'latest': None if latest is None else {
                              'version': latest.version, 'status': latest.status, 'summary': latest.summary,
                              'proposed_at': latest.created_at}})
        return {'connection': scope, 'roles': roles}

    def history(self, connection: str, role: str, token: str) -> dict[str, Any]:
        """A page of the role's history in the scope, newest first, with each version's events."""
        scope, role = check_connection(connection), check_role(role)
        before = read_page_token(token, scope, role) if token else 0
        skills = self._skills
        page = skills.lines(current_ws(), scope, role, before=before, limit=PAGE)
        events = [event for low, high in event_spans([line.version for line in page.lines])
                  for event in skills.events(current_ws(), scope, role, low, high)]
        head = skills.head(current_ws(), scope, role)
        return {'connection': scope, 'role': role, 'current_version': head.current_version if head else 0,
                'versions': [line_view(line, events) for line in page.lines],
                'next_page': None if page.next_before is None else page_token(scope, role, page.next_before),
                'template': template_view(role, page.lines)}

    def template(self, connection: str, role: str) -> dict[str, Any]:
        """The role's bundled template against the version the scope runs (7.50.00, "Template updated"): the
        template as the history names it, the scope's own current version (0 for none), the template's record and
        its diff from the version the scope runs (its own current one, else the shared skill's; ``first`` when it
        runs none). Read only: adopting it is a person's proposal (``SkillActions.adopt_template``)."""
        scope, role = check_connection(connection), check_role(role)
        if bundled().skill(role) is None:
            raise SkillNotFound(f'the {role} role has no bundled template')
        skills = self._skills
        head = skills.head(current_ws(), scope, role)
        runs = skills.current(current_ws(), scope, role)
        content = bundled_content(role)
        return {'connection': scope, 'role': role,
                'template': template_view(role, skills.lines(current_ws(), scope, role, limit=PAGE).lines),
                'current_version': head.current_version if head else 0, 'record': content_view(content),
                'diff': to_json(diff(None if runs is None else runs.skill.content, content))}

    def version(self, connection: str, role: str, version: str) -> dict[str, Any]:
        """One version: its line, its record and its diff from its base."""
        scope, role, number = check_connection(connection), check_role(role), check_version(version)
        skills = self._skills
        found, line = skills.detail(current_ws(), scope, role, number)
        made = found.made_with
        return {'connection': scope, 'role': role, 'version': {
            **line_view(line, skills.events(current_ws(), scope, role, number, number)),
            'record': _record_view(found), 'diff': to_json(found.diff),
            'made_with': None if made is None else {'model': made.model, 'prompt': made.prompt}}}

    def scorecards(self, connection: str, role: str, versions: str | None) -> dict[str, Any]:
        """``version_card`` per version of the role, on the connection's own scorecards (module doc): a number is a
        store version of the skill the connection runs (its own, else the shared one), by default the version it runs
        and the ones before it; ``scope_known`` when every run read recorded its skill's scope."""
        scope, role = check_connection(connection), check_role(role)
        if not scope:
            raise SkillError("scorecards are a connection's: name the connection whose runs to compare")
        runs = self._skills.resolved(current_ws(), scope, role)
        own = runs is not None and runs.connection == scope
        source = CONNECTION_SOURCE if own else SHARED_SOURCE
        numbers = check_versions(versions) or store_versions(runs.version if runs else 0)
        answer: dict[str, Any] = {'connection': scope, 'role': role, 'source': source, 'scope_known': True,
                                  'versions': numbers, 'cards': []}
        if numbers:
            labels = [store_label(role, scope if own else SHARED, number) for number in numbers]
            cards = ScorecardStore(self.client, self.table).compare(current_ws(), scope, role, labels)
            answer['cards'] = [card_view(number, card, source) for number, card in zip(numbers, cards, strict=True)]
            answer['scope_known'] = all(card.scoped_runs == card.runs for card in cards)
        return answer

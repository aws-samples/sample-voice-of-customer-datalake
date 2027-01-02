"""What an administrator does to a skill version (agents_handler.py's ``POST /agents/engineering/skills/<role>/
versions/<n>/accept|reject|rollback|benchmark``, and since 7.52.00 ``POST …/skills/<role>/versions``: a person's own
version, proposed; docs/autonomous-engineering.md, "The administrators' actions").

Each action is the store's own (``SkillStore.accept_version``, ``reject_version``, ``roll_back_to``,
``record_benchmark``): its checks and its transaction are the store's, never re-implemented here. This module adds
what a screen needs before the store runs: the body checked (400), the state the screen showed checked against the
stored one (409 "it changed since you opened it": the scope's current version, the version's status), and the
person's optional reason with its credential-shaped strings redacted. Each answers the version as it is now, the
action's log event and the announcement the store made (``skill.accepted``, ``skill.rolled_back``), which is kept on
the log row and (8.00.00) said on the engineering bus after the store's transaction, to the run the changed version
came from (``skills/announce.py``; ``published`` and the run, or why it was not said). A proposal's announcement is
the coach's to say: a person's own is kept on its log row only.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any, Final

from engineering.connectors.identity import current_ws
from engineering.knowledge.store import Actor
from engineering.quality_gate.text import redact
from engineering.skills.announce import Publisher, Said, say_decision
from engineering.skills.model import (
    BENCHMARK_FIELDS,
    MAX_COMMENT,
    BenchmarkRun,
    Example,
    Reason,
    SkillError,
)
from engineering.skills.store import (
    ACCEPTED,
    BENCHMARKED,
    CHANGED,
    PROPOSED,
    REJECTED,
    ROLLED_BACK,
    SHARED,
    Announcement,
    Change,
    SkillConflict,
    SkillNotFound,
    SkillRef,
    SkillStore,
)
from engineering.skills.views import (
    PAGE,
    bundled_content,
    check_connection,
    check_role,
    check_version,
    line_view,
    template_view,
)

#: A person's one-line summary of the version they propose.
MAX_SUMMARY: Final = 200


def _redacted(value: Any) -> Any:
    """A text with its credential-shaped strings redacted (anything else as it is, for the model to refuse)."""
    return redact(value.strip()) if isinstance(value, str) else value


def _benchmark(body: Mapping[str, Any]) -> BenchmarkRun:
    """An administrator's record of a benchmark run, as they enter it, read as the store's ``BenchmarkRun`` (whose
    own rules refuse a passed verdict whose rate fell, and count a gain only when the rate rose): its reasons and its
    optional reference to the run redacted and bounded as a reason is."""
    data = {name: body[name] for name in BENCHMARK_FIELDS}
    reasons = data['reasons']
    if isinstance(reasons, list):
        data['reasons'] = [_redacted(reason) for reason in reasons]
    if body.get('run_ref', '') != '':
        data['run_ref'] = _redacted(body['run_ref'])
    return BenchmarkRun.from_json(data)


def _reason(body: Mapping[str, Any]) -> str:
    """The person's optional reason: text of at most ``MAX_COMMENT`` characters, credential-shaped strings
    redacted (``''``: none given)."""
    raw = body.get('reason', '')
    if not isinstance(raw, str) or len(raw) > MAX_COMMENT or '\x00' in raw:
        raise SkillError(f'reason is text of at most {MAX_COMMENT} characters')
    return redact(raw.strip())


def _text(raw: object, name: str) -> str:
    """A person's text as they wrote it (the skill's own rules bound it: ``SkillContent``)."""
    if not isinstance(raw, str) or '\x00' in raw:
        raise SkillError(f'{name} is text')
    return raw


def _examples(raw: object) -> tuple[Example, ...]:
    """A person's worked examples: ``[{situation, action}]``, each text (the skill's own rules bound them)."""
    if not isinstance(raw, list) or not all(isinstance(item, Mapping) and set(item) == {'situation', 'action'}
                                            for item in raw):
        raise SkillError('examples is a list of {situation, action}')
    return tuple(Example(_text(item['situation'], "an example's situation"),
                         _text(item['action'], "an example's action")) for item in raw)


def _fields(body: Mapping[str, Any], allowed: frozenset[str], shape: str) -> None:
    if not set(body) <= allowed | {'reason'}:
        raise SkillError(f'the body is {shape}')


def _expected_current(body: Mapping[str, Any]) -> int:
    value = body.get('expected_current')
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise SkillError('expected_current is the current version the screen showed (0 for none)')
    return value


def _expected_status(body: Mapping[str, Any]) -> str:
    """The status the screen showed, which is ``proposed``: only a proposed version is accepted, rejected or
    benchmarked (another one is 400, never sent by the screen)."""
    if body.get('expected_status') != PROPOSED:
        raise SkillError('expected_status is proposed: only a proposed version is accepted, rejected or benchmarked')
    return PROPOSED


def _announcement(announcement: Announcement | None, said: Said | None = None) -> dict[str, Any] | None:
    """The announcement as answered: kept on the action's log row always; ``said`` what came of saying it on the bus
    (an acceptance's and a rollback's, 8.00.00), None for a proposal (never said from here)."""
    if announcement is None:
        return None
    return {'id': announcement.id, 'type': announcement.type, 'summary': announcement.summary,
            **(said.view() if said else {'published': False})}


@dataclass(frozen=True)
class SkillActions:
    #: The skills store on ``voc-engineering``, whose functions every action runs.
    skills: SkillStore
    actor: Actor
    #: The engineering bus with the API's source (8.00.00): an acceptance and a rollback are said there after the
    #: store's transaction (``skills/announce.py``); None: a deployment that names no bus, kept on the log row only.
    publisher: Publisher | None = None

    def seed_template(self, role: str) -> dict[str, Any] | None:
        """The shared skill's first version from the role's bundled template, at an administrator's Skills visit
        (7.50.00: ``SkillStore.seed_from_template``), so the coach has a version to propose on; None when the role
        has no template or its shared skill has a history already (a seed never writes over one)."""
        from engineering.skills.templates import bundled
        template = bundled().skill(check_role(role))
        if template is None:
            return None
        seeded = self.skills.seed_from_template(current_ws(), template.role, template, by=self.actor)
        return None if seeded is None else {'role': template.role, 'version': seeded.version.version,
                                            'template': template.label}

    def adopt_template(self, connection: str, role: str, body: Mapping[str, Any]) -> dict[str, Any]:
        """``{expected_current, template_version, reason?}`` (7.50.00, "Template updated" → Adopt): the role's bundled
        template as the scope's next version, PROPOSED by this administrator on the version the scope runs (its
        provenance ``template``); never applied here: an administrator accepts it as any other proposal. 409 when
        the scope's current version or the bundled template changed since the screen read them, or when no newer
        template is waiting (one of this version is proposed or accepted already)."""
        from engineering.skills.templates import bundled
        scope, role = check_connection(connection), check_role(role)
        _fields(body, frozenset({'expected_current', 'template_version'}),
                '{expected_current, template_version, reason?}')
        current, reason = _expected_current(body), _reason(body)
        shown = body.get('template_version')
        if isinstance(shown, bool) or not isinstance(shown, int) or shown < 1:
            raise SkillError('template_version is the template version the screen showed')
        template = bundled().skill(role)
        if template is None:
            raise SkillNotFound(f'the {role} role has no bundled template')
        if template.version != shown:
            raise SkillConflict(f'{CHANGED}: the template was v{shown} and is v{template.version} now; read it again')
        self._check_current(scope, role, current)
        waiting = template_view(role, self.skills.lines(current_ws(), scope, role, limit=PAGE).lines)
        if not (waiting and waiting['newer']):
            raise SkillConflict(f'{CHANGED}: {template.label} is proposed or accepted already; read it again')
        proposed = self.skills.propose_version(
            current_ws(), scope, role, bundled_content(role), proposer=self.actor,
            reason=Reason(comment=reason or f'Adopted the template {template.label}.'),
            base=self.skills.resolved(current_ws(), scope, role), template_version=template.version)
        return self._answer(scope, role, proposed.version.version, PROPOSED, proposed.announcement)

    def propose(self, connection: str, role: str, body: Mapping[str, Any]) -> dict[str, Any]:
        """``{base_version, instructions, examples, summary, reason?}`` (7.52.00): a person's own version of the scope's
        skill, PROPOSED on the version the scope runs (``base_version``: its number as the screen showed it, 0 for
        none), with that version's tools, model and harness: a person's edit here is its text, the instructions and
        the examples. Never applied here: an administrator accepts it as any other proposal. Its record is the
        version row (who proposed it and when, its provenance ``person``, its base and why: ``summary``, then the
        ``reason``). 409 when the scope runs another version now, 400 for a version that changes nothing."""
        scope, role = check_connection(connection), check_role(role)
        _fields(body, frozenset({'base_version', 'instructions', 'examples', 'summary'}),
                '{base_version, instructions, examples, summary, reason?}')
        shown = body.get('base_version')
        if isinstance(shown, bool) or not isinstance(shown, int) or shown < 0:
            raise SkillError('base_version is the version the scope runs, as the screen showed it (0 for none)')
        why = self._why(body)
        base = self.skills.resolved(current_ws(), scope, role)
        if (base.version if base else 0) != shown:
            now = f'v{base.version}' if base else 'none'
            raise SkillConflict(f'{CHANGED}: the version the scope runs was {f"v{shown}" if shown else "none"} and '
                                f'is {now} now; read it again')
        base_content = (self.skills.version(current_ws(), base.connection, role, base.version).skill.content
                        if base else bundled_content(role))
        # (the base's every field but the text: its tools, model, harness and, 7.607.00, its effort, as the coach's)
        content = replace(base_content, instructions=_text(body.get('instructions'), 'instructions'),
                          examples=_examples(body.get('examples')))
        if content == base_content:
            raise SkillError('the version changes nothing: edit its instructions or its examples')
        proposed = self.skills.propose_version(current_ws(), scope, role, content, proposer=self.actor,
                                               reason=Reason(comment=why), base=base)
        return self._answer(scope, role, proposed.version.version, PROPOSED, proposed.announcement)

    def _scope(self, connection: str, role: str, version: str) -> tuple[str, str, int]:
        return check_connection(connection), check_role(role), check_version(version)

    def _current(self, scope: str, role: str) -> int:
        head = self.skills.head(current_ws(), scope, role)
        return head.current_version if head else 0

    def _check_current(self, scope: str, role: str, expected: int) -> None:
        current = self._current(scope, role)
        if current != expected:
            shown = f'v{expected}' if expected else 'none'
            now = f'v{current}' if current else 'none'
            raise SkillConflict(f'{CHANGED}: the current version was {shown} and is {now} now; read it again')

    def _check_status(self, scope: str, role: str, number: int, expected: str) -> None:
        _, line = self.skills.detail(current_ws(), scope, role, number)
        if line.status != expected:
            raise SkillConflict(f'{CHANGED}: version {number} was {expected} and is {line.status} now; read it again')

    def _answer(self, scope: str, role: str, number: int, event: str,
                announcement: Announcement | None = None, said: Said | None = None) -> dict[str, Any]:
        """The version as it is now, the action's log event and the announcement."""
        skills = self.skills
        _, line = skills.detail(current_ws(), scope, role, number)
        events = skills.events(current_ws(), scope, role, number, number)
        done = next(({'event': e.event, 'by': e.by, 'at': e.at, 'comment': e.comment}
                     for e in events if e.event == event), None)
        return {'connection': scope, 'role': role, 'version': line_view(line, events), 'event': done,
                'announcement': _announcement(announcement, said)}

    def _say(self, role: str, change: Change) -> Said | None:
        """Say the change's announcement on the bus, after its transaction (``skills/announce.py``; None: no
        announcement, nothing changed)."""
        if change.announcement is None:
            return None
        ws = current_ws()
        return say_decision(self.publisher, change.announcement, change.version, by=self.actor.id,
                            version_of=lambda connection, number: self.skills.version(ws, connection, role, number))

    def accept(self, connection: str, role: str, version: str, body: Mapping[str, Any]) -> dict[str, Any]:
        """``{expected_status, expected_current, reason?}``: the proposed version becomes the scope's current one."""
        scope, role, number = self._scope(connection, role, version)
        _fields(body, frozenset({'expected_status', 'expected_current'}),
                '{expected_status, expected_current, reason?}')
        status, current, reason = _expected_status(body), _expected_current(body), _reason(body)
        self._check_status(scope, role, number, status)
        self._check_current(scope, role, current)
        change = self.skills.accept_version(current_ws(), scope, role, number, self.actor, reason)
        return self._answer(scope, role, number, ACCEPTED, change.announcement, self._say(role, change))

    def reject(self, connection: str, role: str, version: str, body: Mapping[str, Any]) -> dict[str, Any]:
        """``{expected_status, reason?}``: the proposed version is marked rejected (it stays)."""
        scope, role, number = self._scope(connection, role, version)
        _fields(body, frozenset({'expected_status'}), '{expected_status, reason?}')
        status, reason = _expected_status(body), _reason(body)
        self._check_status(scope, role, number, status)
        self.skills.reject_version(current_ws(), scope, role, number, self.actor, reason)
        return self._answer(scope, role, number, REJECTED)

    def roll_back(self, connection: str, role: str, version: str, body: Mapping[str, Any]) -> dict[str, Any]:
        """``{expected_current, reason?}``: a new version of the scope restoring version ``version``, current at
        once; answered as that new version."""
        scope, role, number = self._scope(connection, role, version)
        _fields(body, frozenset({'expected_current'}), '{expected_current, reason?}')
        current, reason = _expected_current(body), _reason(body)
        # (the store compares what the screen showed with what it reads, and holds that one in its transaction)
        change = self.skills.roll_back_to(current_ws(), scope, role, number, self.actor, reason, expected_current=current)
        return self._answer(scope, role, change.version.version, ROLLED_BACK, change.announcement,
                            self._say(role, change))

    def benchmark(self, connection: str, role: str, version: str, body: Mapping[str, Any]) -> dict[str, Any]:
        """``{expected_status, before, after, cases, passed, reasons, failure_case, run_ref?, reason?}``: an
        administrator's record of a benchmark run on the proposed version (its rates, cases and verdict as they enter
        them), recorded once (the store's case rules: a coach's version names its expected case)."""
        scope, role, number = self._scope(connection, role, version)
        shape = '{expected_status, before, after, cases, passed, reasons, failure_case, run_ref?, reason?}'
        _fields(body, BENCHMARK_FIELDS | {'expected_status', 'run_ref'}, shape)
        if not set(body) >= BENCHMARK_FIELDS:
            raise SkillError(f'the body is {shape}')
        status, reason = _expected_status(body), _reason(body)
        run = _benchmark(body)
        self._check_status(scope, role, number, status)
        self.skills.record_benchmark(current_ws(), scope, role, number, run, self.actor, reason)
        return self._answer(scope, role, number, BENCHMARKED)

    def promote(self, connection: str, role: str, version: str, body: Mapping[str, Any]) -> dict[str, Any]:
        """``{expected_shared, instructions, examples, summary, reason?}`` (8.00.00, G204): a connection's accepted
        version written again as the shared skill's next version, PROPOSED on the shared version the screen showed
        (``expected_shared``, 0 for none) and never applied here: an administrator accepts it as any other proposal
        (the precedent: a person accepts every skill version). The source's tools, model and harness with the
        administrator's own text, which the store refuses when it copies the connection's own lines
        (``SkillStore.promote_version``: the shared skill names no repository); the source is kept on the version's
        ``promoted_from`` log row only. 409 when the shared version moved or the source is not accepted."""
        source, role, number = self._scope(connection, role, version)
        if not source:
            raise SkillError("a promotion is written from a connection's version: name the connection")
        _fields(body, frozenset({'expected_shared', 'instructions', 'examples', 'summary'}),
                '{expected_shared, instructions, examples, summary, reason?}')
        shown = body.get('expected_shared')
        if isinstance(shown, bool) or not isinstance(shown, int) or shown < 0:
            raise SkillError('expected_shared is the shared version the screen showed (0 for none)')
        why = self._why(body)
        self._check_current(SHARED, role, shown)
        found = self.skills.version(current_ws(), source, role, number)
        content = replace(found.skill.content, instructions=_text(body.get('instructions'), 'instructions'),
                          examples=_examples(body.get('examples')))
        base = SkillRef(SHARED, shown) if shown else None
        proposed = self.skills.promote_version(current_ws(), role, SkillRef(source, number), content, by=self.actor,
                                               reason=Reason(comment=why), base=base)
        return self._answer(SHARED, role, proposed.version.version, PROPOSED, proposed.announcement)

    def _why(self, body: Mapping[str, Any]) -> str:
        """A person's version's why: its one-line ``summary`` (required), then the optional ``reason``."""
        summary_line, reason = body.get('summary'), _reason(body)
        if not isinstance(summary_line, str) or not 0 < len(summary_line.strip()) <= MAX_SUMMARY \
                or '\n' in summary_line.strip():
            raise SkillError(f'summary is one line of 1-{MAX_SUMMARY} characters: what the version changes')
        why = redact(summary_line.strip()) + (f'\n\n{reason}' if reason else '')
        if len(why) > MAX_COMMENT:
            raise SkillError(f'the summary and the reason are at most {MAX_COMMENT} characters together')
        return why

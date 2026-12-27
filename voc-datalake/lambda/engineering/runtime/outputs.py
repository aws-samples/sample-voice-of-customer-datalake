"""The shapes of an agent's outputs, in one home the harness and the readers share.

The harness ships alone in the agents' images (templates/orchestration/images: no reader's module goes with it), and its
``role_tools`` write these outputs; the readers take the same values from here: a ``voc-finding/1`` line
(workspace/findings.py), a ``voc-note/1`` line (knowledge/notes.py), a ``voc-gate-record/1`` record and its verdicts
and severities (quality_gate/record.py, review.py), a package path as one workspace key segment
(workspace/layout.py), the agents' branch prefix and (7.71.03) a run's own branch (connectors/write_policy.py), a
submitted patch's key and the broker's size bound for it (connectors/patches.py: the gate judges only a patch the
broker would read), a triage record and, since 7.52.00, a ``voc-tenets/1`` record and the rule that holds a triage to
the accepted tenets. Pure: the standard library and the engineering scope (connectors/identity.py WORKSPACE, shipped
beside it) only.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from typing import Any, Final

from engineering.connectors.identity import current_ws

FINDING_SCHEMA: Final = 'voc-finding/1'
NOTE_SCHEMA: Final = 'voc-note/1'
GATE_SCHEMA: Final = 'voc-gate-record/1'
#: A gate record's object name under its ``_gate/attempt-<n>/`` (the harness writes it, the GO ledger reads it).
GATE_RECORD_FILE: Final = 'record.json'
SEVERITIES: Final = ('blocking', 'should_fix', 'nit')
#: The seven documents of a knowledge pack, in the order they are rendered (docs/autonomous-engineering.md's table).
NOTE_KINDS: Final = ('architecture', 'convention', 'review-guide', 'test-strategy', 'ci', 'glossary', 'how-we-work')
#: A note's subject: a few lower-case words (the harness's write_notes refuses a note without one, the knowledge store
#: drops one off it; an agent memory's too, engineering/agent_memory/model.py).
NOTE_SUBJECT: Final = re.compile(r'[a-z0-9][a-z0-9 ._-]{0,79}\Z')
GATE_VERDICTS: Final = frozenset({'GO', 'NO-GO', 'STOPPED'})
#: A finding's file: a repository path of path characters only (no spaces, no ``@`` of an e-mail address), so a
#: ``file`` cannot carry text.
FINDING_FILE: Final = re.compile(r'[A-Za-z0-9_./+-]{1,300}\Z')
#: The agents' branches' prefix; a run's own branch is one level under it (``run_branch``).
AGENT_BRANCH_PREFIX: Final = 'voc-agent/'


def run_branch(run_id: str) -> str:
    """The run's own branch, ``voc-agent/<run id>-fix`` (7.71.03): the one the harness has the committer push to and
    the PR author open from (the model never types it), and the only one the broker lets the run push to
    (connectors/write_policy.py). One level under ``voc-agent/``, because the setup guide's GitHub ruleset that leaves
    ``refs/heads/voc-agent/*`` unprotected matches one level only (its ``*`` does not cross a ``/``): 7.71.02's
    ``voc-agent/<run id>/fix`` got that ruleset's rules on a repository set up as the guide says, and the broker
    refuses a push to a protected agent branch (the first live Bug fixer rerun's 409)."""
    return f'{AGENT_BRANCH_PREFIX}{run_id}-fix'
#: How the run's pull request opens (7.50.00, META's ``pull_request``): ready for review unless its flow says
#: ``pr: draft`` (the flow's settings, its start step's ``data.params``); the broker reads it at the open
#: (connectors/records.py ``RunRecord.draft_pr``), and since 7.71.02 the PR author's opening says it.
PULL_REQUEST_READY: Final = 'ready'
PULL_REQUEST_DRAFT: Final = 'draft'
#: A gate record's plain names (a gate pack's, a reviewer's) and a STOPPED record's reason, as the harness writes
#: them and quality_gate/record.py reads them back.
PLAIN_NAME: Final = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')
STOP_REASON: Final = re.compile(r'[a-z_]{0,40}\Z')


#: A patch a fixer or builder submitted (``submit_work``): the one the gate judges and the committer pushes. Never a
#: checkpoint's snapshot (connectors/patches.py takes the same keys for the committer's push).
def submitted_patch() -> re.Pattern[str]:
    """In the current engineering scope (engineering/connectors/identity.py ``current_ws``)."""
    return re.compile('ws/' + re.escape(current_ws()) + r'/runs/(?P<run>[A-Za-z0-9_-]{1,64})/(?:fixer|builder)-[0-9]{1,3}/'
                      r'commits/(?P<commit>[0-9a-f]{40}|[0-9a-f]{64})/_patches/attempt-[1-9][0-9]{0,3}/'
                      r'(?P<name>[A-Za-z0-9][A-Za-z0-9_.-]{0,122}\.diff)\Z')


#: The roles whose task names a submitted patch: the gate's (which judge it), the reviewers (7.54.00: which review it)
#: and the committer (which pushes it); a child run never seeds one of their tasks (runtime/restart.py: they are posted
#: again on the child's own patch).
PATCH_ROLES: Final = frozenset({'gate-runner', 'final-go', 'committer', 'commit-reviewer', 'pr-reviewer'})
#: The roles that judge a submitted patch without running code (7.54.00): the harness's ``read_patch`` answers them its
#: text, and the reviewers' checkout has it applied (harness/review_tools.py; the final go's is the gate's tree).
PATCH_READERS: Final = frozenset({'commit-reviewer', 'pr-reviewer', 'final-go'})
#: The largest submitted patch the broker reads, and so the largest the gate judges.
MAX_SUBMITTED_PATCH_BYTES: Final = 6 * 1024 * 1024

#: A reviewer's verdict (7.54.00, ``write_review``): ``voc-review/1``, under its own keys
#: (``ws/<ws>/runs/<run>/<agent>/commits/<sha>/_review/attempt-<n>/review.json``), which a board's ``review.no_blocking``
#: reads (orchestration/assertions.py): a reviewer that recorded none, or could not review, is never a pass.
REVIEW_SCHEMA: Final = 'voc-review/1'
REVIEW_FILE: Final = 'review.json'
#: (7.608.00) The role whose review judges a plan (read_plan), never a patch: a plan check's rounds.
PLAN_REVIEWER: Final = 'plan-reviewer'
REVIEW_ROLES: Final = frozenset({'commit-reviewer', 'pr-reviewer', PLAN_REVIEWER})
#: (7.608.00) The largest review record a reader takes (a plan check's round: the board's and the runtime's).
MAX_REVIEW_RECORD_BYTES: Final = 64 * 1024
APPROVE, REQUEST_CHANGES, COULD_NOT_REVIEW = 'approve', 'request_changes', 'could_not_review'
REVIEW_VERDICTS: Final = (APPROVE, REQUEST_CHANGES, COULD_NOT_REVIEW)
MAX_REVIEW_REASONS: Final = 10
MAX_REVIEW_REASON: Final = 400
_PLAIN: Final = re.compile(rb'[A-Za-z0-9_-]')


def is_submitted_patch(key: str, run_id: str, commit: str) -> bool:
    """Whether ``key`` is a patch a fixer or builder of run ``run_id`` submitted at ``commit``: the one the gate
    judges (harness/role_tools.py) and the broker pushes for the committer (connectors/patches.py)."""
    match = submitted_patch().fullmatch(key)
    return (match is not None and match.group('run') == run_id and match.group('commit') == commit
            and not match.group('name').startswith('checkpoint-'))


def review_verdict(record: object) -> tuple[str, str]:
    """A ``voc-review/1`` record's verdict and its first reason (``('', '')`` for anything off its shape): what the
    finish and a board's ``review.no_blocking`` read of it."""
    if not isinstance(record, dict) or record.get('schema') != REVIEW_SCHEMA or record.get('verdict') not in REVIEW_VERDICTS:
        return '', ''
    reasons = record.get('reasons')
    first = reasons[0] if isinstance(reasons, list) and reasons and isinstance(reasons[0], str) else ''
    return str(record['verdict']), first[:MAX_REVIEW_REASON]


#: A CamelCase boundary (a lower-case letter then a capital), which marks a token as a code name: the reduce's value
#: cues (knowledge/reduce.py) and the notes' citation check (harness/role_tools.py) share it. It lives here because the
#: agent images ship this module and not the knowledge package's reduce.
CAMEL: Final = re.compile(r'[a-z][A-Z]')


def lines_of(text: str) -> list[str]:
    """``text``'s lines as git and editors number them (a note's ``path:line`` names one of them, counted from 1):
    split at ``\\n`` only (a form feed, a lone ``\\r`` or a Unicode line separator stays inside its line;
    ``str.splitlines`` would split there), a CRLF's ``\\r`` dropped, and no empty line after a final newline. The one
    rule of the harness's numbered read (``read_file``), its notes' citation check (``write_notes``) and the run end's
    citation check of a mapper's listing (runtime/listing.py, knowledge/understand.py)."""
    lines = text.split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    return [line.removesuffix('\r') for line in lines]


#: A note's cited path (``path:line``) as the run's end keeps it (knowledge/notes.py ``CitationRules``) and the
#: harness's ``write_notes`` checks it: path characters only, relative, no empty or ``..`` segment.
CITED_PATH: Final = re.compile(r'[A-Za-z0-9_./@+-]{1,300}\Z')


def is_cited_path(path: str) -> bool:
    """Whether ``path`` has the shape a note's citation keeps (``CITED_PATH``, no empty or ``..`` segment)."""
    parts = path.split('/')
    return CITED_PATH.fullmatch(path) is not None and '..' not in parts and '' not in parts


def is_repository_level(path: str) -> bool:
    """(the Mac's b- checks of 7.223.00 and 7.229.00) ``path`` is the repository's, not a package's: a top-level file
    (``pyproject.toml``, ``requirements-dev.txt``) or a path under a top-level dot-folder other than ``.git``
    (``.github/workflows/test.yml``, ``.gitlab/``, ``.circleci/``, ``.devcontainer/``): where a package's tooling, CI
    and build live. A plain top-level folder (``ci/``, ``scripts/``) is not: it may be a package of its own. The run's
    end takes such a path, cited by a package's mapper, as that package's evidence, never as where a note goes
    (runtime/understand_end.py); the harness lists them for a mapper (harness/role_tools.py ``mapper_parts``)."""
    first, slash, _rest = path.partition('/')
    if first in ('', '.', '..') or first.lower() == '.git':
        return False
    return not slash or first.startswith('.')


_SPAN: Final = re.compile(r'([0-9]{1,9})(?:-([0-9]{1,9}))?')


def cited_span(citation: str) -> tuple[str, int, int] | None:
    """(the Mac's b- check of 7.223.00, where `tests/test_ops.py:18-20` and `:1-20` were dropped) A ``path:line`` or
    ``path:first-last`` citation as its path and its first and last line (one line: both the same); None for any
    other shape, a span that runs backwards among them. Line 0 is returned: the readers say it names no line. The one
    reading of a cited line for the harness's check (``write_notes``), the run's end (knowledge/notes.py
    ``CitationRules``) and the refresh's (knowledge/understand.py ``citation_check``)."""
    path, _, lines = citation.rpartition(':')
    match = _SPAN.fullmatch(lines)
    if not path or match is None:
        return None
    first = int(match[1])
    last = int(match[2]) if match[2] is not None else first
    return (path, first, last) if first <= last else None


def numbered(text: str, first: int = 1) -> str:
    """``text`` with each line shown as ``<n>| <line>``, from ``first``, as a citation names it (``lines_of``)."""
    return '\n'.join(f'{n:>6}| {line}' for n, line in enumerate(lines_of(text), start=first))


def encode_package(package: str) -> str:
    """A package path as one key segment (workspace/layout.py checks and decodes it): every UTF-8 byte outside
    ``[A-Za-z0-9_-]`` as ``=XX``, and a leading ``_`` too (only the artifact kinds begin with one)."""
    return ''.join(chr(byte) if _PLAIN.fullmatch(bytes([byte])) and not (i == 0 and byte == ord('_'))
                   else f'={byte:02X}' for i, byte in enumerate(package.encode()))


#: (8.00.00, G248) A map's page shards, by its ``shard_by``: ``history/<n>``, page ``n`` of the repository's history on
#: its default branch (``HISTORY_PAGE_COMMITS`` commits a page, newest first), and ``pr_pages/<n>``, page ``n`` of its
#: pull requests (``PULL_REQUEST_PAGE`` a page, oldest first), as the broker reads them (connectors/github.py,
#: gitlab.py). The run coordinator lists them (``fan_out``), the conductor holds them to their map
#: (flow/conductor.py ``fan_out_refusal``), a mapper on one reads its page alone (harness/page_tools.py) and writes its
#: notes under the repository's root: a page is the repository's, no package's (``shard_package``; the run's end
#: drafts them into the root's pack, runtime/understand_end.py). (8.00.00) ``pr_files/<n>``, page ``n`` of the changed
#: files of the pull request the run reviews (``PULL_REQUEST_FILES_PAGE`` files a page, with their diff, as the host
#: lists them), the one its start recorded (META's ``review``): a PR reviewer on one reads that group alone.
PAGE_SOURCES: Final = ('history', 'pr_pages', 'pr_files')
HISTORY_PAGE_COMMITS: Final = 50
PULL_REQUEST_PAGE: Final = 20
PULL_REQUEST_FILES_PAGE: Final = 10
#: The most of one changed file's diff a ``pr_files`` page carries (its whole file is read from the checkout, which is
#: the pull request's head): ten files a page stay within a reviewer's context.
MAX_FILE_PATCH: Final = 12_000
#: The roles whose task on a page shard reads its page (harness/page_tools.py), by the map's source: the conductor runs
#: a map by pages only when every step after it is one of its readers'.
PAGE_READERS: Final[Mapping[str, frozenset[str]]] = {
    'history': frozenset({'mapper'}), 'pr_pages': frozenset({'mapper'}), 'pr_files': frozenset({'pr-reviewer'})}
#: (8.00.00) The harness's tool that reads a page of each source (harness/page_tools.py takes its names from here): a
#: page reader's skill needs it for a task on that source's page (``missing_page_tool``).
PAGE_TOOLS: Final[Mapping[str, str]] = {'history': 'read_history_page', 'pr_pages': 'read_pull_requests',
                                        'pr_files': 'read_pull_request_files'}
#: The repository's root as a package path (knowledge/workspaces.py ``ROOT``; this module imports no reader's).
REPOSITORY_ROOT: Final = '.'
_PAGE_SHARD: Final = re.compile(rf'({"|".join(PAGE_SOURCES)})/([1-9][0-9]{{0,2}})\Z')


def page_shard(shard: str) -> tuple[str, int] | None:
    """``shard``'s source and page number when it is a page shard (``history/<n>``, ``pr_pages/<n>`` or
    ``pr_files/<n>``, ``n`` a whole number from 1 to 999 with no leading zero), else None."""
    match = _PAGE_SHARD.fullmatch(shard)
    return None if match is None else (match[1], int(match[2]))


def missing_page_tool(role: str, shard: str, tools: Iterable[str]) -> str:
    """(8.00.00) The page tool a task of ``role`` on ``shard`` reads its page with and its skill's ``tools`` lack (''
    when it has it, or needs none: a shard that is no page, or a role that is not that source's reader). A skill
    version accepted before the tool existed (a store version, which only a person changes) has none of it."""
    page = page_shard(shard)
    if page is None or role not in PAGE_READERS[page[0]]:
        return ''
    tool = PAGE_TOOLS[page[0]]
    return '' if tool in tools else tool


def shard_package(shard: str) -> str:
    """The package a map shard's notes are written under: the repository's root (``REPOSITORY_ROOT``) for a page
    shard, the shard itself (a package's path) for any other."""
    return REPOSITORY_ROOT if page_shard(shard) is not None else shard


#: An issue's triage (7.50.00): the understander's ``write_triage`` record, under its own keys
#: (``ws/<ws>/runs/<run>/<agent>/commits/<sha>/_triage/attempt-<n>/triage.json``), which a triage run's end copies to
#: the issue's trusted row (``ISSUE_TRIAGE#<ws>`` / ``<owner/name>#<n>`` in voc-agents), the row a Bug fixer's or
#: Feature builder's ``requires_triage`` reads. The labels are the broker's ``label_issue`` allowlist, the only labels
#: an agent ever puts on an issue.
TRIAGE_SCHEMA: Final = 'voc-triage/1'
TRIAGE_FILE: Final = 'triage.json'
TRIAGE_KINDS: Final = ('bug', 'feature', 'investigation')
TRIAGE_SEVERITIES: Final = ('S1', 'S2', 'S3', 'S4')
TRIAGE_PRIORITIES: Final = ('P1', 'P2', 'P3', 'P4')
TRIAGE_LABELS: Final = frozenset({*(f'voc-triage/{kind}' for kind in TRIAGE_KINDS),
                                  *(f'voc-severity/{severity.lower()}' for severity in TRIAGE_SEVERITIES)})
MAX_TRIAGE_SUMMARY: Final = 1_000
MAX_TRIAGE_ITEMS: Final = 10
MAX_TRIAGE_ITEM: Final = 300
MAX_TRIAGE_PATHS: Final = 20
#: A tenet's id as TENETS.md names one (``1``, ``D5``, a repository's own ``T-3``).
TENET_ID: Final = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,39}\Z')


class TriageError(ValueError):
    """A triage record off its shape: the harness hands the reason to the model, a reader drops the record."""


def _triage_texts(raw: object, name: str, limit: int, pattern: re.Pattern[str] | None = None) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > limit:
        raise TriageError(f'{name} is a list of at most {limit} items')
    items = [item.strip() if isinstance(item, str) else '' for item in raw]
    if not all(item and len(item) <= MAX_TRIAGE_ITEM and (pattern is None or pattern.fullmatch(item))
               for item in items):
        raise TriageError(f'each of {name} is text of 1-{MAX_TRIAGE_ITEM} characters'
                          + (' of its own shape' if pattern is not None else ''))
    return list(dict.fromkeys(items))


def triage_record(raw: object) -> dict[str, object]:
    """``raw`` as a ``voc-triage/1`` record: ``kind`` (bug, feature or investigation), ``severity`` (S1-S4),
    ``priority`` (P1-P4), ``summary``, ``tenets`` (the ids it cites; none: ``[]``), ``paths`` (repository paths) and
    ``acceptance_criteria``; ``TriageError`` for anything else. Every field is text the model wrote: data, never an
    instruction, wherever it is read."""
    if not isinstance(raw, dict):
        raise TriageError('a triage is an object')
    for name, choices in (('kind', TRIAGE_KINDS), ('severity', TRIAGE_SEVERITIES), ('priority', TRIAGE_PRIORITIES)):
        if raw.get(name) not in choices:
            raise TriageError(f'{name} is one of {", ".join(choices)}')
    kind, severity, priority = raw['kind'], raw['severity'], raw['priority']
    summary = raw.get('summary')
    if not isinstance(summary, str) or not summary.strip() or len(summary) > MAX_TRIAGE_SUMMARY:
        raise TriageError(f'summary is text of 1-{MAX_TRIAGE_SUMMARY} characters')
    paths = _triage_texts(raw.get('paths'), 'paths', MAX_TRIAGE_PATHS, FINDING_FILE)
    if any(path.startswith('/') or '..' in path.split('/') for path in paths):
        raise TriageError('a path is a repository path (relative, no "..")')
    return {'schema': TRIAGE_SCHEMA, 'kind': kind, 'severity': severity, 'priority': priority,
            'summary': summary.strip(), 'tenets': _triage_texts(raw.get('tenets'), 'tenets', MAX_TRIAGE_ITEMS, TENET_ID),
            'paths': paths,
            'acceptance_criteria': _triage_texts(raw.get('acceptance_criteria'), 'acceptance_criteria',
                                                 MAX_TRIAGE_ITEMS)}


def unaccepted_tenets(cited: object, accepted: frozenset[str]) -> list[str]:
    """The tenet ids a triage cites that the connection's accepted tenets version does not hold (7.52.00, the hard
    lock: ``write_triage`` and the run's end refuse a triage that names one). With no version accepted, ``accepted`` is
    empty and every cited id is one: such a triage cites none (``[]``)."""
    listed = cited if isinstance(cited, list) else []
    return [str(tenet) for tenet in listed if str(tenet) not in accepted]


#: A repository's tenets (7.52.00): the understander's ``write_tenets`` record in the Tenets flow, under its own keys
#: (``ws/<ws>/runs/<run>/<agent>/commits/<sha>/_tenets/attempt-<n>/tenets.json``), which the run's end
#: (``runtime/tenets_end.py``) drafts as the connection's next tenets version (``knowledge/tenets.py``) for an
#: administrator to accept or reject; an accepted version is what TENETS.md is rendered from and what a triage may cite.
TENETS_SCHEMA: Final = 'voc-tenets/1'
TENETS_FILE: Final = 'tenets.json'
MAX_TENETS: Final = 30
MAX_TENET_TITLE: Final = 120
MAX_TENET_TEXT: Final = 600
MAX_TENET_CITATIONS: Final = 8
MAX_TENETS_SUMMARY: Final = 1_000
#: A tenet's citation: a repository path, ``path:line`` or a full commit sha (path characters only, no space).
TENET_CITATION: Final = re.compile(r'[A-Za-z0-9_./@+-]{1,300}(?::[1-9][0-9]{0,8})?\Z')


class TenetsError(ValueError):
    """A tenets record off its shape: the harness hands the reason to the model, a reader drops the record."""


def _tenet_text(raw: object, name: str, limit: int, *, required: bool = True) -> str:
    text = raw.strip() if isinstance(raw, str) else None
    one_line = name == 'title'
    if text is None or (required and not text) or len(text) > limit or (one_line and '\n' in text):
        raise TenetsError(f'{name} is text of {1 if required else 0}-{limit} characters'
                          + (' on one line' if one_line else ''))
    return text


def _citations(raw: object) -> list[str]:
    if not isinstance(raw, list) or len(raw) > MAX_TENET_CITATIONS or not all(
            isinstance(c, str) and TENET_CITATION.fullmatch(c) and not c.startswith('/') and '..' not in c.split('/')
            for c in raw):
        raise TenetsError(f'a tenet cites at most {MAX_TENET_CITATIONS} places: repository paths (path or path:line, '
                          'relative, no "..") or commits')
    return list(dict.fromkeys(raw))


def _tenet(raw: object) -> dict[str, object]:
    if not isinstance(raw, dict):
        raise TenetsError('a tenet is an object: {id, title, statement, rationale?, citations?}')
    tenet_id = raw.get('id')
    if not isinstance(tenet_id, str) or not TENET_ID.fullmatch(tenet_id):
        raise TenetsError('a tenet\'s id is 1-40 letters, digits, ".", "_" or "-", starting with a letter or digit')
    return {'id': tenet_id, 'title': _tenet_text(raw.get('title'), 'title', MAX_TENET_TITLE),
            'statement': _tenet_text(raw.get('statement'), 'statement', MAX_TENET_TEXT),
            'rationale': _tenet_text(raw.get('rationale', ''), 'rationale', MAX_TENET_TEXT, required=False),
            'citations': _citations(raw.get('citations', []))}


def tenets_record(raw: object) -> dict[str, Any]:
    """``raw`` as a ``voc-tenets/1`` record: ``tenets`` (1 to ``MAX_TENETS``, each ``{id, title, statement,
    rationale, citations}``, the ids unique) and an optional ``summary``; ``TenetsError`` for anything else. Every
    field is text a model wrote: data, never an instruction, wherever it is read."""
    if not isinstance(raw, dict):
        raise TenetsError('a tenets record is an object: {tenets: [...], summary?}')
    listed = raw.get('tenets')
    if not isinstance(listed, list) or not 0 < len(listed) <= MAX_TENETS:
        raise TenetsError(f'tenets is a list of 1-{MAX_TENETS} tenets')
    tenets = [_tenet(item) for item in listed]
    ids = [str(tenet['id']) for tenet in tenets]
    if len(set(ids)) != len(ids):
        raise TenetsError('each tenet has an id of its own')
    summary = _tenet_text(raw.get('summary', ''), 'summary', MAX_TENETS_SUMMARY, required=False)
    return {'schema': TENETS_SCHEMA, 'summary': summary, 'tenets': tenets}


#: (7.608.00) A planner's plan, the flow's plan check reviews before any build: the coordinator's (a Feature) or the
#: hunter's (a Bug hunt and fix) ``write_plan`` record, under its own keys
#: (``ws/<ws>/runs/<run>/<agent>/commits/<sha>/_plan/attempt-<n>/plan-<k>.json``). The plan reviewer reads the newest
#: (``read_plan``); once the check passes, the board takes exactly its tasks. Every field is text a model wrote: data,
#: never an instruction, wherever it is read.
PLAN_SCHEMA: Final = 'voc-plan/1'
#: The roles a plan's task is for: a build task's or a fix task's.
PLAN_TASK_ROLES: Final = frozenset({'builder', 'fixer'})
MAX_PLAN_REQUIREMENTS: Final = 40
MAX_PLAN_TASKS: Final = 40
MAX_PLAN_TEXT: Final = 600
MAX_PLAN_TITLE: Final = 120
MAX_PLAN_INSTRUCTIONS: Final = 4_000
MAX_PLAN_FILES: Final = 20
#: A requirement's or a task's id: 1 to 40 letters, digits, ".", "_" or "-".
PLAN_ID: Final = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,39}\Z')
#: A path a task covers: repository-relative, path characters only, never absolute or up a level.
PLAN_PATH: Final = re.compile(r'[A-Za-z0-9_.@+*-][A-Za-z0-9_./@+*-]{0,299}\Z')


class PlanError(ValueError):
    """A plan off its shape: the harness hands the reason to the model, a reader drops the record."""


def _plan_text(raw: object, name: str, limit: int, *, required: bool = True) -> str:
    text = raw.strip() if isinstance(raw, str) else None
    if text is None or (required and not text) or len(text) > limit:
        raise PlanError(f'{name} is text of {1 if required else 0}-{limit} characters')
    return text


def _plan_ids(raw: object, name: str, known: set[str], what: str) -> list[str]:
    if not isinstance(raw, list) or not all(isinstance(item, str) and item in known for item in raw):
        raise PlanError(f'{name} lists {what} ids the plan names')
    return list(dict.fromkeys(raw))


def text_list(raw: object, limit: int, accepts: Callable[[str], object]) -> list[str] | None:
    """``raw`` as a list of 1-``limit`` strings, each one ``accepts`` takes; None for anything else (a model's
    argument: the harness's ``run`` argv, a plan task's files)."""
    if not isinstance(raw, list) or not 0 < len(raw) <= limit or not all(
            isinstance(item, str) and accepts(item) for item in raw):
        return None
    return list(raw)


def _plan_files(raw: object) -> list[str]:
    files = text_list(raw, MAX_PLAN_FILES, lambda path: PLAN_PATH.fullmatch(path) and '..' not in path.split('/'))
    if files is None:
        raise PlanError(f'files lists 1-{MAX_PLAN_FILES} repository paths (relative, no "..")')
    return list(dict.fromkeys(files))


def _requirement(raw: object) -> dict[str, str]:
    if not isinstance(raw, dict) or not isinstance(raw.get('id'), str) or not PLAN_ID.fullmatch(raw['id']):
        raise PlanError('a requirement is {id, text}: its id 1-40 letters, digits, ".", "_" or "-"')
    return {'id': raw['id'], 'text': _plan_text(raw.get('text'), 'a requirement\'s text', MAX_PLAN_TEXT)}


def _plan_task(raw: object, requirements: set[str], earlier: set[str]) -> dict[str, Any]:
    if not isinstance(raw, dict) or not isinstance(raw.get('id'), str) or not PLAN_ID.fullmatch(raw['id']):
        raise PlanError('a task is {id, role, title, objective, files, acceptance_test, out_of_bounds, instructions?, '
                        'covers, after?}: its id 1-40 letters, digits, ".", "_" or "-"')
    if raw.get('role') not in PLAN_TASK_ROLES:
        raise PlanError(f'a task is for one of {", ".join(sorted(PLAN_TASK_ROLES))}')
    return {'id': raw['id'], 'role': raw['role'],
            'title': _plan_text(raw.get('title'), 'title', MAX_PLAN_TITLE),
            'objective': _plan_text(raw.get('objective'), 'objective', MAX_PLAN_TEXT),
            'files': _plan_files(raw.get('files')),
            'acceptance_test': _plan_text(raw.get('acceptance_test'), 'acceptance_test', MAX_PLAN_TEXT),
            'out_of_bounds': _plan_text(raw.get('out_of_bounds'), 'out_of_bounds', MAX_PLAN_TEXT),
            'instructions': _plan_text(raw.get('instructions', ''), 'instructions', MAX_PLAN_INSTRUCTIONS, required=False),
            'covers': _plan_ids(raw.get('covers'), 'covers', requirements, 'requirement'),
            # (a task waits only for one before it in the list: a plan has no cycle)
            'after': _plan_ids(raw.get('after', []), 'after', earlier, 'earlier task')}


def plan_record(raw: object) -> dict[str, Any]:
    """``raw`` as a ``voc-plan/1`` record: ``requirements`` (1 to ``MAX_PLAN_REQUIREMENTS``, each ``{id, text}``),
    ``tasks`` (1 to ``MAX_PLAN_TASKS``, each for a builder or a fixer, with its objective, the files it covers, its
    acceptance test, what is out of bounds, the requirements it covers and the earlier tasks it waits for) and an
    optional ``summary``; the ids unique; ``PlanError`` for anything else. Whether every requirement has a task and no
    two unordered tasks edit one file is the plan reviewer's to judge, never refused here."""
    if not isinstance(raw, dict):
        raise PlanError('a plan is an object: {requirements: [...], tasks: [...], summary?}')
    listed = raw.get('requirements')
    if not isinstance(listed, list) or not 0 < len(listed) <= MAX_PLAN_REQUIREMENTS:
        raise PlanError(f'requirements is a list of 1-{MAX_PLAN_REQUIREMENTS} requirements')
    requirements = [_requirement(item) for item in listed]
    names = {item['id'] for item in requirements}
    if len(names) != len(requirements):
        raise PlanError('each requirement has an id of its own')
    tasks_raw = raw.get('tasks')
    if not isinstance(tasks_raw, list) or not 0 < len(tasks_raw) <= MAX_PLAN_TASKS:
        raise PlanError(f'tasks is a list of 1-{MAX_PLAN_TASKS} tasks')
    tasks: list[dict[str, Any]] = []
    for item in tasks_raw:
        task = _plan_task(item, names, {str(done['id']) for done in tasks})
        if any(done['id'] == task['id'] for done in tasks):
            raise PlanError('each task has an id of its own')
        tasks.append(task)
    summary = _plan_text(raw.get('summary', ''), 'summary', MAX_PLAN_TEXT, required=False)
    return {'schema': PLAN_SCHEMA, 'summary': summary, 'requirements': requirements, 'tasks': tasks}

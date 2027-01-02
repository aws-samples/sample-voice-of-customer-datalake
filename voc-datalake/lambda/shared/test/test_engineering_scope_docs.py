"""The docs never describe the engineering agents as the deployment's alone (8.00.00; docs/multi-workspace.md).

Since 8.00.00 every workspace has its own engineering agents, keyed by its id (shared/engineering_scope.py
``scope_of``; the grants under ``default`` and any one workspace id, lib/stacks/core-buckets.ts
``engineeringGrantScopesOf``). A doc line that names one of the engineering keys under the literal ``default`` scope
(``WS#default#…``, ``ws/default/…``, ``CONNECTIONS#default``, ``ISSUE_RUN#default``, ``ISSUE_TRIAGE#default``) as if
it were the only one is stale text. Such a line passes only when it is in a migration section (a ``## `` heading
naming the migration: the copies M2 makes from ``default``'s rows are those literal keys) or names the scope's general
form beside it (``<scope>``, ``{ws}``, ``<ws>``, ``{d}``, ``<id>``, ``{one id}``), as a line saying "`WS#{ws}#RUN#…`
(`WS#default#…` for the deployment's runs)" does.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from shared.test.test_dunder_all_exports import ROOT

#: The repository root (voc-datalake's parent) and the prose read: every doc, the README, the steering and the tenets.
REPOSITORY = ROOT.parent
_PROSE_GLOBS = ('docs/*.md', 'README.md', 'TENETS.md', '.kiro/steering/*.md')

#: An engineering key under the literal ``default`` scope.
_DEFAULT_KEY = re.compile(r'WS#default#|ws/default/|CONNECTIONS#default|ISSUE_RUN#default|ISSUE_TRIAGE#default')
#: The scope's general form, which a line naming ``default``'s key beside it describes correctly.
_GENERAL_FORM = re.compile(r'<scope>|\{ws\}|<ws>|\{d\}|<id>|\{one id\}|<engineering scope>')
#: A level-two heading, and one that opens a migration section.
_SECTION = re.compile(r'^## ')
_MIGRATION_SECTION = re.compile(r'^## .*migration', re.IGNORECASE)


def _prose_files() -> Iterator[Path]:
    for pattern in _PROSE_GLOBS:
        yield from sorted(REPOSITORY.glob(pattern))


def stale_lines(text: str) -> list[int]:
    """The 1-based numbers of the lines of ``text`` that name ``default``'s engineering key alone, outside a migration
    section."""
    found: list[int] = []
    in_migration = False
    for number, line in enumerate(text.split('\n'), start=1):
        if _SECTION.match(line):
            in_migration = _MIGRATION_SECTION.match(line) is not None
        if not in_migration and _DEFAULT_KEY.search(line) and not _GENERAL_FORM.search(line):
            found.append(number)
    return found


def test_the_rule_reads_a_stale_line_and_passes_the_others() -> None:
    # A stale line, the same line naming the general form, and the same line in a migration section.
    text = '\n'.join([
        '## Storage',
        'Runs are `WS#default#RUN#<run>`.',
        'Runs are `WS#<scope>#RUN#<run>` (`WS#default#…` for the deployment\'s).',
        '## The migration into `default`',
        'M2 copies `WS#default#RUN#…` into default\'s id.',
    ])
    assert stale_lines(text) == [2]


def test_no_doc_names_the_engineering_agents_as_the_deployments_alone() -> None:
    found = {str(path.relative_to(REPOSITORY)): lines for path in _prose_files()
             if (lines := stale_lines(path.read_text(encoding='utf-8')))}
    assert found == {}, ('these lines name an engineering key under `default` alone; since 8.00.00 every workspace has '
                         'its own engineering agents: write the scope (`<scope>`: `default` or the workspace\'s id), '
                         f'or keep the literal key in a migration section: {found}')

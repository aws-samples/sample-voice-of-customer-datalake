"""The edges of 7.210.00's citation check and stale marks that its first tests left unpinned (voc-eval/83's notes):
a line number that is not an ASCII number of at least 1 is answered "not known" (never raises); a kept citation the
check does not know is never marked stale; a file's last line counts though it has no final newline."""
from __future__ import annotations

from collections.abc import Callable

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import Origin, reduce_package
from engineering.knowledge.test.fixtures import SHA_A, SHA_B
from engineering.knowledge.understand import ListedFile, Sources, citation_check
from engineering.runtime.outputs import lines_of


def line_count(text: str) -> int:
    """How many lines ``text`` has as a citation of it counts them (``outputs.lines_of``, the one rule)."""
    return len(lines_of(text))

WEB = 'packages/web'
APP = 'packages/web/src/app.ts'


def _answer(check: Callable[[str], bool | None], citation: str) -> object:
    """The check's answer, or 'raised' when it raises (a raise is never an answer)."""
    try:
        return check(citation)
    except ValueError:
        return 'raised'


def test_a_line_number_that_is_not_an_ascii_number_of_at_least_one_is_not_known() -> None:
    check = citation_check(Sources(files=[ListedFile(APP, 4)],
                                   read=lambda _ref: 'a\nb\n'))
    assert [_answer(check, f'{APP}:{line}') for line in ('²', '0', '٣', '1')] == [None, None, None, True]


def test_a_kept_citation_the_check_does_not_know_is_not_marked() -> None:
    v1 = reduce_package(WEB, [
        Note('test-strategy', WEB, 'Tests sit beside the code.', ('packages/web/test/app.test.ts:1',), 'tests'),
        Note('test-strategy', WEB, 'Fixtures are shared.', (SHA_A,), 'fixtures'),
    ])
    refreshed = reduce_package(WEB, [Note('convention', WEB, 'Errors are wrapped once.', (SHA_B,), 'errors')], v1,
                               base=Origin(1, SHA_A), check=lambda citation: True if citation.endswith(':1') else None)
    assert refreshed.kept == {'test-strategy': Origin(1, SHA_A)}
    assert refreshed.stale == ()


def test_a_files_last_line_counts_without_a_final_newline() -> None:
    assert [line_count(''), line_count('a'), line_count('a\nb'), line_count('a\nb\n'), line_count('a\r\nb\r\n')] == [
        0, 1, 2, 2, 2]

"""The refresh's check of the kept citations against the refresh's files (7.210.00, knowledge/understand.py
``citation_check``): a file gone, or a line past its end, is False; a path or line it cannot know is None. Since 8.00.00
its sources are a mapper's listing at an Understand run's end (``lines``, ``complete``): the draft's marks themselves are
runtime/test/test_engineering_understand_listing.py's (the ``understand_package`` path these tests drove is gone)."""
from __future__ import annotations

import pytest

from engineering.knowledge import understand
from engineering.knowledge.shards import Entry
from engineering.knowledge.test.fixtures import MANIFESTS, PATHS, SHA_A
from engineering.knowledge.understand import Sources, citation_check
from engineering.knowledge.workspaces import detect

LAYOUT = detect(PATHS, MANIFESTS)
WEB = next(p for p in LAYOUT.packages if p.path == 'packages/web')
HOME, APP = 'packages/web/src/routes/home.ts', 'packages/web/src/app.ts'


def _sources(texts: dict[str, str | None], reads: list[str]) -> Sources:
    def read(ref: str) -> str | None:
        reads.append(ref)
        return texts.get(ref)
    return Sources(files=[Entry(p, 1) for p in texts], commits_newest_first=[], pull_requests=[], read=read)


def test_the_check_knows_paths_and_lines_only_and_reads_each_file_once() -> None:
    reads: list[str] = []
    check = citation_check(_sources({APP: 'a\nb\n', HOME: None}, reads))
    assert [check(f'{APP}:2'), check(f'{APP}:3'), check(f'{APP}:1'), check('packages/web/gone.ts:1'),
            check(f'{HOME}:1'), check(SHA_A), check('https://github.com/lumen-fixtures/harbor/pull/7#discussion_r42')
            ] == [True, False, True, False, None, None, None]
    assert reads == [APP, HOME]


def test_the_check_reads_at_most_its_cap_of_files(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(understand, 'MAX_CHECKED_FILES', 2)
    reads: list[str] = []
    paths = [f'packages/web/f{n}.ts' for n in range(3)]
    check = understand.citation_check(_sources(dict.fromkeys(paths, 'x\n'), reads))
    assert [check(f'{p}:1') for p in paths] == [True, True, None]
    assert reads == paths[:2]


def test_the_check_answers_only_for_the_packages_own_paths_and_real_line_numbers() -> None:
    reads: list[str] = []
    sources = _sources({APP: 'a\n'}, reads)
    check = citation_check(sources, WEB.path, [p.path for p in LAYOUT.packages])
    assert [check('packages/web/gone.ts:1'), check('services/billing/billing/invoice.py:1'), check(f'{APP}:0'),
            check(f'{APP}:²'), check(f'{APP}:1')] == [False, None, None, None, True]


def test_the_check_counts_lines_as_the_mapper_numbers_them() -> None:
    check = citation_check(_sources({APP: 'a\fb\u2028c\rd\n'}, []))
    assert [check(f'{APP}:1'), check(f'{APP}:2')] == [True, False]   # (one line: split at \\n only)


def test_the_check_never_reads_a_file_past_its_byte_bounds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(understand, 'MAX_CHECKED_FILE_BYTES', 10)
    monkeypatch.setattr(understand, 'MAX_CHECKED_BYTES', 15)
    reads: list[str] = []
    sizes = {APP: 11, HOME: 8, 'packages/web/b.ts': 8}
    sources = Sources(files=[Entry(p, n) for p, n in sizes.items()], commits_newest_first=[], pull_requests=[],
                      read=lambda ref: reads.append(ref) or 'x\n')
    check = understand.citation_check(sources)
    assert [check(f'{APP}:1'), check(f'{HOME}:1'), check('packages/web/b.ts:1')] == [None, True, None]
    assert reads == [HOME]   # (too big alone; then past the bytes in all)


def test_line_counts_a_listing_gives_are_used_and_never_read_again() -> None:
    # (8.00.00) a mapper's listing names each file's line count: the run's end reads no repository file
    reads: list[str] = []
    sources = Sources(files=[Entry(APP, 40), Entry(HOME, 90)], commits_newest_first=[], pull_requests=[],
                      read=lambda ref: reads.append(ref) or None, lines={APP: 2})
    check = citation_check(sources, WEB.path, [p.path for p in LAYOUT.packages])
    assert [check(f'{APP}:2'), check(f'{APP}:1-3'), check(f'{HOME}:1')] == [True, False, None]
    assert reads == [HOME]   # (home.ts had no count: read as before, and unknown when nothing comes back)


def test_a_listing_that_is_not_complete_never_says_a_path_is_gone() -> None:
    whole = Sources(files=[Entry(APP, 40)], commits_newest_first=[], pull_requests=[], read=lambda _ref: None,
                    lines={APP: 2})
    cut = Sources(files=[Entry(APP, 40)], commits_newest_first=[], pull_requests=[], read=lambda _ref: None,
                  lines={APP: 2}, complete=False)
    packages = [p.path for p in LAYOUT.packages]
    assert citation_check(whole, WEB.path, packages)('packages/web/gone.ts:1') is False
    assert citation_check(cut, WEB.path, packages)('packages/web/gone.ts:1') is None
    assert citation_check(cut, WEB.path, packages)(f'{APP}:3') is False   # (a listed file's lines are still known)

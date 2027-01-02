"""Three of the four knowledge findings of the Mac's live run of 7.261.00 on b- (~/reports/voc-7262-live-verdict.txt, "What's new
that's wrong"), each held where it can be:

1. a worked example that the cited code does not give ("7/2 gives 3.0 not 3.5"; divide(7, 2) returns 3): no program can
   check an example's arithmetic, so the mapper's skill says to give one only as the cited lines show it;
2. notes without a subject (8 of 8): write_notes refuses one, so a later refresh can contest a claim by its subject;
3. a tenets summary naming a commit that is not the run's ("the checkout at 90da053", the run's 8d7711207860):
   write_tenets refuses it, naming the run's commit;
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from engineering.knowledge.notes import subject_of
from engineering.runtime.harness.role_tools import kept_subject
from engineering.runtime.harness.tenets_tools import foreign_commits
from engineering.runtime.test.harness_fakes import HARNESS_COMMIT
from engineering.runtime.test.test_engineering_citations import _mapper, _write
from engineering.runtime.test.test_engineering_tenets_tools import ACCEPTED, _understander
from shared import engineering_templates

DATALAKE = Path(__file__).resolve().parents[4]
WORKED_EXAMPLE_RULE = ('- A worked example (an input and what it gives) is written only as the cited lines show it (a '
                       "test's assertion, a docstring): never work one out yourself.")


def _mapper_copies(bundle: dict[str, Any]) -> list[str]:
    """The shipped bundle's two copies of the mapper's skill: the agent's instructions and the skill source's text."""
    agent = next(item for item in bundle['agents'] if item['id'] == 'mapper')
    source = next(item for item in bundle['sources'] if item['kind'] == 'skill' and item['id'] == 'mapper')
    return [agent['skill']['instructions'], source['text']]


def test_1_the_mappers_skill_gives_a_worked_example_only_as_the_cited_lines_show_it() -> None:
    def flat(text: str) -> str:   # (the skill wraps its lines)
        return ' '.join(text.split())

    skill = (DATALAKE / 'templates/orchestration/agents/mapper/SKILL.md').read_text()
    shipped = _mapper_copies(json.loads(engineering_templates.bundle_file().read_text()))   # (what the Lambdas read)
    assert [flat(WORKED_EXAMPLE_RULE) in flat(text) for text in [skill, *shipped]] == [True, True, True]


def test_2_write_notes_refuses_a_note_without_a_subject_and_writes_one_with(tmp_path: Path) -> None:
    bare = {'kind': 'convention', 'claim': 'add(a, b) returns a + b.', 'citations': ['calculator/ops.py:4-5']}
    refused = _write(_mapper(tmp_path / 'a'), bare)
    dropped = _write(_mapper(tmp_path / 'b'), {**bare, 'subject': 'ci: pytest'})   # (notes.py would read it back as none)
    token = _write(_mapper(tmp_path / 'd'), {**bare, 'subject': 'bearer authentication.middleware'})   # (redact takes it)
    w = _mapper(tmp_path / 'c')
    written = _write(w, {**bare, 'subject': '  Error   Handling '})   # (write_notes is called once a shard)
    # (the notes only: since 8.00.00 the package's listing.json is written beside them, runtime/harness/listing_tools.py)
    stored = [json.loads(line)['subject'] for key, body in w.store.objects.items() if key.endswith('.jsonl')
              for line in body.decode().splitlines()]
    assert (refused.error, 'each note needs a subject' in refused.text, dropped.error, token.error, written.error,
            stored) == (True, True, True, True, False, ['error handling'])


def test_2_the_harness_keeps_no_subject_the_knowledge_store_drops() -> None:
    samples = ['error handling', 'Error  Handling', 'ci: pytest', 'api/io', '', '  ', 'a.b_c-d', 'x' * 81, None, 7,
               'release 1.2.3.4', 'call 555 123 4567', 'card 4111111111111111', 'ip 10.0.0.1', 'build 20261204',
               'bearer authentication.middleware', 'glpat-' + 'a' * 24, 'auth bearer ' + 'x' * 30, 'x' * 79 + ' y']
    kept = {repr(value): kept_subject(value) for value in samples}
    assert ({key: value for key, value in kept.items() if value and subject_of(eval(key)) != value},   # noqa: S307
            kept["'error handling'"], kept["'Error  Handling'"]) == ({}, 'error handling', 'error handling')


def test_2_the_harness_keeps_six_digits_and_eighty_characters_and_refuses_seven_digits() -> None:
    # (the store keeps 'build 1234567': the harness is stricter on digits, and says so; over 80 characters:
    # test_2_the_harness_keeps_no_subject_the_knowledge_store_drops's 'x' * 81)
    samples = ['build 123456', 'build 1234567', 'x' * 80]
    assert [kept_subject(value) for value in samples] == ['build 123456', '', 'x' * 80]


def _tenets_with(tmp_path: Path, summary: str) -> Any:
    return _understander(tmp_path).session.tools.call('write_tenets', {'tenets': ACCEPTED['tenets'], 'summary': summary})


def test_3_write_tenets_refuses_a_summary_naming_a_commit_that_is_not_the_runs(tmp_path: Path) -> None:
    other = _tenets_with(tmp_path / 'a', 'Re-checked against the checkout at 90da053.')
    none = _tenets_with(tmp_path / 'c', 'What the code holds to.')
    sibling = HARNESS_COMMIT[:6] + ('0' if HARNESS_COMMIT[6] != '0' else '1') + 'a'
    near = _tenets_with(tmp_path / 'd', f'Re-checked against the checkout at {sibling}.')
    other_ids = _tenets_with(tmp_path / 'e', 'Keys are ed25519; colours stay #ffcc0080; ids look like 123e4567-e89b; a sha256 '
                             'digest is ' + 'ab12' * 16 + '.')
    # (the run's own commit: test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it; this world's 'c' * 40
    # has no digit, so no summary could name it as a commit)
    assert (other.error, HARNESS_COMMIT[:12] in other.text, none.error, near.error, other_ids.error) \
        == (True, True, False, True, False)


def test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it() -> None:
    run = '8d7711207860' + '0' * 28   # (the live run's commit: hex with letters and digits, as the harness's fake is not)
    summaries = ['the checkout at 8d77112', 'The checkout at 8D77112', 'commit: 8d7711207860', 'the checkout at 90da053',
                 'commits 90da053 and 8d77112', 'SHA-1 90da053', 'sha:90da053', 'keys are ed25519', 'a UUID 123e4567-e89b',
                 'stored at 123e4567-e89b']
    assert [foreign_commits(summary, run) for summary in summaries] == [
        [], [], [], ['90da053'], ['90da053'], ['90da053'], ['90da053'], [], [], []]

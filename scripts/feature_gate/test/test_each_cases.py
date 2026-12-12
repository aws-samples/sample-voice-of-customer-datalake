"""A vitest ``.each`` case is named by its filled title (7.572.00), as a pytest parametrized case is by its id: the
gate finds it statically by the one template it fills, and ``register`` refuses the bare template, which vitest never
reports, with the command whose report lists the cases."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import planted
import pytest
from feature_gate import jsscan, registry, resolve
from test_cli import verdict_for

EACH_FILE = 'voc-datalake/frontend/src/cases.test.ts'
EACH_SOURCE = """import { describe, expect, it } from 'vitest'

describe('a refusal', () => {
  it.each(['plain'])('%s', (word) => {
    expect(word).toBeTruthy()
  })
  describe('once moved', () => {
    it.each([['a', 1]])('%s keeps %d rows', (name, rows) => {
      expect(rows).toBe(1)
    })
  })
})

describe('a sentence', () => {
  it.each(['five', 'six'])('is the server own: %s', (word) => {
    expect(word).toBeTruthy()
  })
  it.each([{ kind: 'list' }])('names $kind at %#, 100%% sure', ({ kind }) => {
    expect(kind).toBe('list')
  })
  it('says %s as written', () => {
    expect(1).toBe(1)
  })
})

describe.each(['north', 'south'])('the %s region', (region) => {
  it('counts', () => {
    expect(region).toBeTruthy()
  })
  it('says %s as written', () => {
    expect(region).toBeTruthy()
  })
  it.each([1, 2])('counts %d', (n) => {
    expect(n).toBeTruthy()
  })
})

describe('rows', () => {
  it.each([['a', 1]])('$0 has $1', (a, n) => {
    expect(n).toBe(1)
  })
  it.each([['x']])('keeps $name as written', (x) => {
    expect(x).toBe('x')
  })
  it.each(['y'])('is 100%% sure', (y) => {
    expect(y).toBe('y')
  })
  it.each([''])('reads [%s]', (s) => {
    expect(s).toBe('')
  })
})
"""


def entry(name: str) -> dict[str, Any]:
    return resolve.entry_from_id(f'{EACH_FILE}::{name}')


def problems(repo: Path, name: str) -> list[str]:
    return resolve.resolve(repo, entry(name)).problems


def register(repo: Path, name: str) -> int:
    return planted.run(repo, 'register', '7.76.00', f'{EACH_FILE}::{name}', '--session', 'h2/a')


def units(repo: Path) -> list[dict[str, Any]]:
    return registry.load(repo).by_id['7.76.00']['unit']


@pytest.fixture
def each(repo: Path) -> Path:
    planted.write(repo, EACH_FILE, EACH_SOURCE)
    return repo


@pytest.mark.parametrize('name', [
    'a sentence > is the server own: five',
    'a refusal > once moved > a keeps 1 rows',
    'a sentence > names list at 0, 100% sure',
    'the north region > counts',
    'a refusal > plain',
    'the north region > says %s as written',
    'the south region > counts 2',
    'rows > a has 1',
    'rows > is 100% sure',
    'rows > reads []',
])
def test_a_filled_case_resolves_by_the_one_template_it_fills(each: Path, name: str):
    assert problems(each, name) == []


def test_register_takes_a_filled_case_as_written(each: Path):
    assert register(each, 'a sentence > is the server own: six') == 0
    assert [e['name'] for e in units(each)] == ['a sentence > is the server own: six']


def test_register_refuses_the_bare_template_naming_the_run_that_lists_its_cases(each: Path,
                                                                               capsys: pytest.CaptureFixture[str]):
    assert register(each, 'a sentence > is the server own: %s') == 2
    said = planted.out_of(capsys)
    assert (f'{EACH_FILE}::a sentence > is the server own: %s is an .each template, filled per case: register one '
            f'case by its filled title (list them with `{resolve.each_cases_command(entry("x"))}`, each case its '
            '`name`)') in said
    assert units(each) == []


def test_register_refuses_a_second_case_of_one_template(each: Path, capsys: pytest.CaptureFixture[str]):
    """One entry per test, as for a pytest test's cases: a template's cases are one test."""
    assert register(each, 'a sentence > is the server own: five') == 0
    assert register(each, 'a sentence > is the server own: six') == 2
    assert (f'{EACH_FILE}::a sentence > is the server own: six: names the same test as '
            f'{EACH_FILE}::a sentence > is the server own: five') in planted.out_of(capsys)
    assert resolve.test_key(entry('a sentence > is the server own: six'), each) == (
        EACH_FILE, 'a sentence > is the server own: %s')


def test_check_names_a_second_case_of_one_template_in_an_item(each: Path, capsys: pytest.CaptureFixture[str]):
    """check's own rule, as register's: two cases of one .each test in an item, written straight into the
    registry, are one test named twice."""
    assert register(each, 'a sentence > is the server own: five') == 0
    reg = registry.load(each)
    first = reg.by_id['7.76.00']['unit'][0]
    reg.by_id['7.76.00']['unit'].append({**first, 'name': 'a sentence > is the server own: six'})
    registry.save(each, reg)
    planted.run(each, 'check')
    assert (f'{EACH_FILE}::a sentence > is the server own: six: names the same test as '
            f'{EACH_FILE}::a sentence > is the server own: five') in planted.out_of(capsys)


def test_a_name_only_title_is_taken_as_written_and_never_refused(each: Path):
    """With array rows vitest leaves $name as written: that title may be the one it reports."""
    assert problems(each, 'rows > keeps $name as written') == []
    assert register(each, 'rows > keeps $name as written') == 0


def test_an_each_title_with_only_a_percent_is_filled(each: Path, capsys: pytest.CaptureFixture[str]):
    """vitest reports an each title's %% as %: the title as written is never a name it reports."""
    assert register(each, 'rows > is 100%% sure') == 2
    assert 'is an .each template, filled per case' in planted.out_of(capsys)


def test_a_plain_title_beside_a_template_that_could_fill_it_is_taken_first(repo: Path):
    """As lib/app-exact-grants.test.ts writes one: its own literal title beside an it.each whose table does not hold
    it. Whether a table holds the value is not seen statically; the evaluator's run shows a real collision."""
    planted.write(repo, EACH_FILE, "describe('d', () => {\n  it('the role A: holds', () => {})\n"
                                   "  it.each([['B']])('the role %s: holds', () => {})\n})\n")
    assert problems(repo, 'd > the role A: holds') == []
    found = resolve.resolve(repo, entry('d > the role A: holds'))
    assert "it('the role A: holds'" in found.segment
    assert resolve.test_key(entry('d > the role A: holds'), repo) == (EACH_FILE, 'd > the role A: holds')


def test_accept_refuses_a_template_entry_registered_before(repo: Path, capsys: pytest.CaptureFixture[str]):
    """An entry named by a title that later became an .each template: its -t selects no case."""
    planted.write(repo, EACH_FILE, "describe('d', () => {\n  it('is %s', () => {})\n})\n")
    assert register(repo, 'd > is %s') == 0
    planted.write(repo, EACH_FILE, "describe('d', () => {\n  it.each(['a'])('is %s', () => {})\n})\n")
    test = f'{EACH_FILE}::d > is %s'
    path = verdict_for(repo, '7.76.00', test)
    assert planted.run(repo, 'accept', '7.76.00', test, '--verdict', path, '--session', 'eval-1/a') == 2
    assert f'{test} is not one case: {test} is an .each template' in planted.out_of(capsys)


def test_an_outer_template_never_takes_an_inner_templates_case(each: Path):
    """The outer ``a refusal > %s`` (its whole title a placeholder, as client.test.ts's) cannot reach across
    `` > ``, so the inner case is found once, not twice."""
    found = resolve.resolve(each, entry('a refusal > once moved > a keeps 1 rows'))
    assert found.problems == []
    assert "'%s keeps %d rows'" in found.segment


def test_two_templates_of_one_level_that_fill_a_name_refuse_it(repo: Path):
    """Never wrongly found: a name two templates beside each other both fill is named twice."""
    planted.write(repo, EACH_FILE, "describe('d', () => {\n  it.each(['x'])('%s', () => {})\n"
                                   "  it.each(['y'])('is %s', () => {})\n})\n")
    assert problems(repo, 'd > is y') == [f"'d > is y' is named twice in {EACH_FILE}"]


def test_a_name_no_template_fills_is_no_test(each: Path):
    assert problems(each, 'a sentence > is the server own:') == [
        (f"no test 'a sentence > is the server own:' in {EACH_FILE} (titles are matched from string literals, "
         'joined by " > ")')]
    assert problems(each, 'a sentence > names list at x, 100% sure') != []   # %# is digits only


def test_a_plain_test_whose_title_holds_a_placeholder_is_taken_as_written(each: Path):
    """Not an .each: vitest reports its title as written, so its literal name resolves and registers, and a 'filled'
    one is no test."""
    assert problems(each, 'a sentence > says %s as written') == []
    assert register(each, 'a sentence > says %s as written') == 0
    assert problems(each, 'a sentence > says x as written') != []


def test_the_template_regex_reads_every_placeholder():
    pattern = jsscan.template_regex('row %# of $a.b: %s, %d%%')
    assert pattern == r'row\ \d+\ of\ ' + jsscan.FILLED + r':\ ' + jsscan.FILLED + r',\ ' + jsscan.FILLED + '%'
    assert jsscan.always_filled('100%% sure')   # reported as 100% sure
    assert not jsscan.always_filled('keeps $name')   # left as written for array rows


def test_the_cases_command_lists_the_filled_titles_into_the_repositorys_cache():
    """``vitest list --no-static-parse`` fills each titles and runs no test; ``--json=`` is one word (given a word
    after it, vitest writes there), and the file is the repository's ignored cache, from each suite's vitest root."""
    assert resolve.CASES_REPORT == '.cache/feature-gate/vitest-cases.json'
    assert resolve.each_cases_command(entry('x')) == (
        'bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest list --root voc-datalake/frontend '
        'src/cases.test.ts --no-static-parse --json=../../.cache/feature-gate/vitest-cases.json')
    cdk = resolve.entry_from_id('voc-datalake/lib/stacks/a.test.ts::x')
    assert resolve.each_cases_command(cdk) == (
        'cd voc-datalake && bash ../scripts/pinned.sh npx vitest list lib/stacks/a.test.ts --no-static-parse '
        '--json=../.cache/feature-gate/vitest-cases.json')
    stream = resolve.entry_from_id('voc-datalake/lambda/stream/src/a.test.ts::x')
    assert resolve.each_cases_command(stream).endswith('--json=../../../.cache/feature-gate/vitest-cases.json')


def test_a_filled_cases_command_selects_it_as_written():
    assert resolve.command(entry('a sentence > is the server own: five')) == (
        'bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend '
        "src/cases.test.ts -t '^a sentence > is the server own: five$'")

"""Tests for the MCP CI gate's own enforcement logic (`scripts/mcp_gate.py`).

The gate protects the MCP test surface; this module protects the gate. Without
it, the mechanism that took three commits to build could be disabled by one
token in a file no check reads:

    return 1 if problems else 0    ->    return 0

That edit, plus `pytestmark = pytest.mark.skip(...)` on `test_mcp_tokens.py`,
was verified to produce `858 passed, 46 skipped` with the audit exiting 0 — the
gate reporting success while 46 authorization tests asserted nothing, and nothing
in the repository noticing the edit. `pytest.ini` sets `testpaths = lambda
plugins`, so `scripts/` is never collected by a plain `pytest` run, and
`lint:python` named only `lambda plugins`, so the file was not linted either. The
same change that added this module extended that script to `scripts`. This test
half runs under local `test:backend` and the manually-dispatched MCP workflow;
`lint:python` runs only through explicit local `npm run lint` / `npm run check`
(see `ruff.toml`'s header). Which is why the coverage that matters is here, not
there.

The convention this repo applies to every other check — that it earns its place
by failing when the behaviour regresses — has to apply to the code that decides
whether checks pass. So this module lives under `lambda/shared/test/` (inside
`testpaths`, and inside the gate's own scope via the `test_mcp_*` glob) rather
than beside the script it tests, and the gate therefore audits its own enforcement
whenever local `test:backend` or the manual MCP workflow runs.

Two layers, because two things can be neutered
----------------------------------------------
`TestTheGateAcceptsAHealthyRun` / `TestTheGateRejectsAShrunkenRun` cover the
audit's LOGIC. `TestTheGateScopeIsSelfConsistent` covers its DATA — the floors
themselves — which was the second hole: nothing asserted that a module the gate
runs has a floor, only the converse, so deleting one line from `MODULE_FLOORS`
was silent. Verified: dropping `'test_mcp_protocol_envelope': 285` left `926
passed` and the audit at exit 0, and adding a module-level skip on top gave `641
passed, 285 skipped`, still exit 0 — 285 tests asserting nothing with both CI
steps green, via a two-line diff that never touches the pass/fail logic.

The synthetic reports below are built by hand rather than by invoking pytest:
the point is to exercise `audit()`'s decisions, including report shapes a healthy
run never produces (a module absent entirely, a `<skipped>` child, a malformed
file), which a real run cannot be made to emit on demand.
"""
import os
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from shared.test.repo_paths import load_module_from_path, repo_root


def _load_gate():
    """Import `scripts/mcp_gate.py`, which is not on `sys.path` and not a package.

    Loaded by file location rather than by name because `scripts/` deliberately
    has no `__init__.py` — it is a directory of standalone entry points, not an
    importable package, and adding one to make this test simpler would change how
    the workflow has to invoke it.
    """
    script = repo_root() / 'scripts' / 'mcp_gate.py'
    assert script.exists(), (
        f'the MCP gate script moved: {script}. '
        '.github/workflows/mcp-backend-tests.yml invokes it by this path twice, so a '
        'move breaks CI — update both the workflow and this test.'
    )
    # Registered in sys.modules before exec (by the helper) so the module is
    # importable from within itself if it ever grows a dataclass or an enum that
    # needs its own module by name.
    return load_module_from_path('_mcp_gate_under_test', script)


mcp_gate = _load_gate()


def _report(tmp_path: Path, cases: list[tuple[str, int, int]]) -> Path:
    """A JUnit report where each `(module, ran, skipped)` contributes testcases.

    Mirrors the element shape pytest emits: `classname` is the dotted module path
    plus a `Test`-prefixed class, and a non-executed test is a `<testcase>`
    carrying a `<skipped>` child.

    A `module` may be given as a dotted path (`api.test.test_mcp_delegation`) to
    place it in a specific package, which is what the collision tests need; a bare
    name defaults to `lambda.shared.test`.
    """
    lines = ['<?xml version="1.0" encoding="utf-8"?>', '<testsuites><testsuite name="pytest">']
    for module, ran, skipped in cases:
        prefix = 'lambda.' if '.' in module else 'lambda.shared.test.'
        classname = f'{prefix}{module}.TestThing'
        lines.extend(f'<testcase classname="{classname}" name="test_ran_{index}" />' for index in range(ran))
        lines.extend(
            f'<testcase classname="{classname}" name="test_skipped_{index}">'
            '<skipped type="pytest.skip" message="disabled" /></testcase>'
            for index in range(skipped)
        )
    lines.append('</testsuite></testsuites>')
    report = tmp_path / 'report.xml'
    report.write_text('\n'.join(lines))
    return report


def _report_meeting_every_floor(tmp_path: Path, **overrides: tuple[int, int]) -> Path:
    """A report that satisfies every floor, except where an override says otherwise.

    Built from `MODULE_FLOORS` itself rather than from a hardcoded list, so adding
    a module to the gate does not silently stop these tests from covering it —
    a fixture that enumerated modules by hand would be the same "forgot table six"
    defect the gate exists to catch.
    """
    cases = [
        (module, *overrides.get(module, (floor, 0)))
        for module, floor in mcp_gate.MODULE_FLOORS.items()
    ]
    return _report(tmp_path, cases)


class TestTheGateAcceptsAHealthyRun:
    """The floor must not be reddened by a run that met it, or it gets ignored."""

    def test_a_report_meeting_every_floor_passes(self, tmp_path):
        assert mcp_gate.audit(_report_meeting_every_floor(tmp_path)) == 0

    def test_growth_above_a_floor_passes(self, tmp_path):
        """Adding tests must never require editing the floor.

        Floors are minimums on purpose: if growth reddened the gate, every new
        test would be a two-file change and the floors would be lowered out of
        annoyance rather than argued with.
        """
        report = _report_meeting_every_floor(tmp_path, test_mcp_tokens=(999, 0))
        assert mcp_gate.audit(report) == 0

    def test_an_unfloored_module_that_runs_does_not_redden_the_gate(self, tmp_path):
        """A new `test_mcp_*.py` still runs on the PR that introduces it.

        Requiring a floor before a module could be added would mean the glob could
        not discover anything, which is the whole point of the glob — so `audit()`
        tolerates an unfloored module as long as it RUNS. What is not tolerated is an
        unfloored module that skips (below), because there the missing floor is what
        allowed the skip to pass unremarked.

        Note this tolerance is `audit()`'s alone:
        `test_every_module_the_gate_runs_has_a_floor` separately requires every
        module in the checked-out tree to be floored, so the tolerated case is
        reached only by a report describing a module that is not in the tree this
        test suite sees.
        """
        cases = [(module, floor, 0) for module, floor in mcp_gate.MODULE_FLOORS.items()]
        cases.append(('test_mcp_brand_new', 2, 0))
        assert mcp_gate.audit(_report(tmp_path, cases)) == 0


class TestTheGateRejectsAShrunkenRun:
    """Each case here is a way the surface shrinks while pytest still exits 0."""

    def test_a_glob_and_its_floors_cannot_be_deleted_together(
        self, tmp_path, monkeypatch, capsys
    ):
        """Independent discovery rejects a self-consistent declaration shrink.

        Removing the shared glob also removes this module from the real pytest run,
        so this regression has to exercise the runtime audit rather than relying on
        the structural tests below. The synthetic report intentionally contains only
        the reduced set of floors, matching the formerly green failure mode.
        """
        shared_glob = 'lambda/shared/test/test_mcp_*.py'
        root = Path(__file__).resolve().parents[3]
        shared_paths = tuple(
            path.relative_to(root).as_posix()
            for path in sorted(root.glob(shared_glob))
            if path.is_file()
        )
        shared_modules = {Path(path).stem for path in shared_paths}
        monkeypatch.setattr(
            mcp_gate,
            'TEST_PATH_GLOBS',
            tuple(glob for glob in mcp_gate.TEST_PATH_GLOBS if glob != shared_glob),
        )
        monkeypatch.setattr(
            mcp_gate,
            'MODULE_FLOORS',
            {
                module: floor
                for module, floor in mcp_gate.MODULE_FLOORS.items()
                if module not in shared_modules
            },
        )

        assert mcp_gate.audit(_report_meeting_every_floor(tmp_path)) == 1

        output = capsys.readouterr().out
        for path in shared_paths:
            assert f'MCP gate shrank — {path}:' in output

    def test_an_empty_independent_discovery_fails_the_audit(
        self, tmp_path, monkeypatch, capsys
    ):
        """A missing positive control cannot make scope completeness pass vacuously."""
        monkeypatch.setattr(mcp_gate, '_convention_mcp_test_paths', lambda: ())

        assert mcp_gate.audit(_report_meeting_every_floor(tmp_path)) == 1

        assert (
            '::error::MCP gate shrank — independent first-party MCP discovery found no '
            'tests. This likely means the gate resolved the wrong repository root or is '
            'running from a copied script; without a positive control, the '
            'scope-completeness comparison is vacuous.'
        ) in capsys.readouterr().out.splitlines()

    def test_a_module_below_its_floor_fails(self, tmp_path):
        floor = mcp_gate.MODULE_FLOORS['test_mcp_tokens_handler_mutation']
        report = _report_meeting_every_floor(tmp_path, test_mcp_tokens_handler_mutation=(floor - 1, 0))
        assert mcp_gate.audit(report) == 1

    def test_a_module_absent_entirely_fails(self, tmp_path):
        """The renamed-off-the-prefix case.

        A module that no longer matches the glob contributes no testcases at all,
        so it is absent from the report rather than present with a low count.
        """
        cases = [
            (module, floor, 0)
            for module, floor in mcp_gate.MODULE_FLOORS.items()
            if module != 'test_global_mcp_protocol'
        ]
        assert mcp_gate.audit(_report(tmp_path, cases)) == 1

    def test_a_skipped_test_does_not_count_towards_its_floor(self, tmp_path):
        """The hole a collected-count floor could not see.

        `pytestmark = pytest.mark.skip(...)` at module scope leaves every test
        collected and none of them asserting. pytest emits `<skipped>` for
        `skip`, `skipif` and non-strict `xfail` alike, so this one case covers
        all three — including the worst of them, where a test that starts failing
        is marked `xfail` and reports success indefinitely.
        """
        floor = mcp_gate.MODULE_FLOORS['test_mcp_tokens']
        report = _report_meeting_every_floor(tmp_path, test_mcp_tokens=(0, floor))
        assert mcp_gate.audit(report) == 1

    def test_a_partial_skip_that_drops_below_the_floor_fails(self, tmp_path):
        """Skipping *some* of a module is caught too, not just all of it."""
        floor = mcp_gate.MODULE_FLOORS['test_mcp_tokens']
        report = _report_meeting_every_floor(tmp_path, test_mcp_tokens=(floor - 1, 1))
        assert mcp_gate.audit(report) == 1

    def test_an_unfloored_module_may_not_skip(self, tmp_path):
        """The composite regression: floor deleted, then the module disabled.

        With no floor there is nothing for a ran-count to fall below, so the floor
        loop has no opinion and a skip would otherwise be reported as a warning and
        nothing more. Verified before this check existed: deleting the
        `test_mcp_protocol_envelope` floor and skipping the module gave `641 passed,
        285 skipped` with the audit exiting 0.

        This is what makes the two-line diff fail rather than merely be visible: the
        self-consistency test catches the deleted floor, and this catches the skip
        even if the floor's absence were somehow legitimate.
        """
        cases = [(module, floor, 0) for module, floor in mcp_gate.MODULE_FLOORS.items()]
        cases.append(('test_mcp_not_floored', 0, 40))
        assert mcp_gate.audit(_report(tmp_path, cases)) == 1

    def test_an_unfloored_module_may_not_skip_even_partially(self, tmp_path):
        """One skip is enough: with no floor, there is no threshold to be under."""
        cases = [(module, floor, 0) for module, floor in mcp_gate.MODULE_FLOORS.items()]
        cases.append(('test_mcp_not_floored', 39, 1))
        assert mcp_gate.audit(_report(tmp_path, cases)) == 1

    def test_a_module_cannot_cover_for_its_same_named_twin(
        self, tmp_path, capsys
    ):
        """The collision case: one floor, two modules, counts added.

        `MODULE_FLOORS` is keyed by bare module name, and both gated directories
        are packages (`lambda/api/test/__init__.py` and
        `lambda/shared/test/__init__.py` both exist), so a second
        `test_mcp_delegation.py` can exist in the other tree and land in the same
        bucket. Its tests then satisfy a floor written for the real module.

        Verified before this check existed: 185 passing filler tests in
        `lambda/shared/test/test_mcp_delegation.py` plus `pytestmark =
        pytest.mark.skip(...)` on the real `lambda/api/test/test_mcp_delegation.py`
        gave `931 passed, 185 skipped` with the audit at exit 0 and `total ran: 931`
        — identical to a healthy run. This module passed all of its tests at the
        time (24 tests) with the collision live, because its two self-consistency
        tests build their sets with `path.stem` and perform the same collapse.

        This is `test_one_module_cannot_cover_for_another` one level in: that one is
        about two DIFFERENT floors, this is about two modules sharing ONE.
        """
        cases = [
            (module, floor, 0)
            for module, floor in mcp_gate.MODULE_FLOORS.items()
            if module != 'test_mcp_delegate_mutation'
        ]
        floor = mcp_gate.MODULE_FLOORS['test_mcp_delegate_mutation']
        # The real module, wholly skipped; the twin, passing and holding the count
        # at exactly the floor. Summed, the bucket looks healthy.
        cases.append(('shared.test.test_mcp_delegate_mutation', 0, floor))
        cases.append(('api.test.test_mcp_delegate_mutation', floor, 0))
        assert mcp_gate.audit(_report(tmp_path, cases)) == 1

        output = capsys.readouterr().out
        assert (
            f'test_mcp_delegate_mutation: {floor} ran (COLLISION: count combines multiple '
            f'modules; floor {floor} is not meaningful)' in output
        )
        assert (
            '::error::MCP gate ambiguous — test_mcp_delegate_mutation: two modules share '
            'this name (lambda.api.test.test_mcp_delegate_mutation, '
            'lambda.shared.test.test_mcp_delegate_mutation)' in output
        )
        assert 'ONE floor is being compared against the SUM of both' in output
        assert (
            'Rename one of the two files so each has its own floor. Until the names '
            'are unique, the audit cannot determine whether either contributor also '
            'fell below its own floor.' in output
        )
        assert 'MCP gate shrank — test_mcp_delegate_mutation:' not in output

    def test_two_same_named_modules_fail_even_when_both_run(
        self, tmp_path, capsys
    ):
        """The ambiguity is refused, not merely detected when it happens to hide a skip.

        Both same-named modules run in this fixture, and their combined count is one
        below the floor. That would ordinarily be shrinkage, but once two files share
        a bucket the count cannot be attributed to either module, so the floor
        comparison is intentionally suppressed and the collision is reported as
        ambiguity instead.
        """
        cases = [
            (module, floor, 0)
            for module, floor in mcp_gate.MODULE_FLOORS.items()
            if module != 'test_mcp_tokens_handler_mutation'
        ]
        floor = mcp_gate.MODULE_FLOORS['test_mcp_tokens_handler_mutation']
        cases.append(('api.test.test_mcp_tokens_handler_mutation', floor - 4, 0))
        cases.append(('shared.test.test_mcp_tokens_handler_mutation', 3, 0))
        assert mcp_gate.audit(_report(tmp_path, cases)) == 1

        output = capsys.readouterr().out
        assert (
            '::error::MCP gate ambiguous — test_mcp_tokens_handler_mutation: two modules share this '
            'name (lambda.api.test.test_mcp_tokens_handler_mutation, '
            'lambda.shared.test.test_mcp_tokens_handler_mutation)' in output
        )
        assert 'below its floor' not in output
        assert 'MCP gate shrank — test_mcp_tokens_handler_mutation:' not in output

    def test_one_module_cannot_cover_for_another(self, tmp_path):
        """Why the floors are per-module rather than one total.

        A refactor that deletes one module while another grows by more tests than
        the deleted one had satisfies any aggregate count. This is the case most
        likely to happen by accident.
        """
        cases = [
            (module, floor, 0)
            for module, floor in mcp_gate.MODULE_FLOORS.items()
            if module != 'test_global_mcp_tokens_api'
        ]
        cases.append(('test_mcp_global_tokens_mutation', 10_000, 0))
        assert mcp_gate.audit(_report(tmp_path, cases)) == 1


class TestTheGateRejectsAnUnreadableRun:
    """A gate that cannot measure must fail, not pass.

    These are the cases where the temptation is to treat "no evidence of a
    problem" as "no problem" — which would make the gate silently inert exactly
    when the run it audits went wrong.
    """

    def test_a_missing_report_fails(self, tmp_path):
        """A pytest crash writes no XML.

        If this returned 0, a usage error or an import-time crash would read as a
        satisfied gate — the failure mode is a green check on a suite that never
        ran.
        """
        assert mcp_gate.audit(tmp_path / 'nonexistent.xml') == 1

    def test_a_malformed_report_fails_loudly(self, tmp_path):
        """Truncated XML (a killed run, a full disk) must not be read as empty.

        `ElementTree` raises rather than returning an empty tree, and the
        exception is deliberately not swallowed: a non-zero exit with a parse
        traceback is a better signal than a floor verdict computed from nothing.
        """
        report = tmp_path / 'truncated.xml'
        report.write_text('<testsuites><testsuite name="pytest"><testcase clas')
        with pytest.raises(ET.ParseError):
            mcp_gate.audit(report)

    def test_an_empty_report_fails(self, tmp_path):
        """Well-formed XML with no testcases: collection matched nothing."""
        report = tmp_path / 'empty.xml'
        report.write_text('<testsuites><testsuite name="pytest" /></testsuites>')
        assert mcp_gate.audit(report) == 1


class TestModuleAttribution:
    """`_module_of` decides which floor a testcase counts towards.

    A bug here would not fail loudly — it would silently move tests between
    buckets, which is how a floor starts measuring something other than what it
    names.
    """

    @pytest.mark.parametrize(
        ('classname', 'expected'),
        [
            # The ordinary shape: dotted module path plus a Test-prefixed class.
            ('lambda.api.test.test_global_mcp_protocol.TestTransport', 'test_global_mcp_protocol'),
            # A module-level test function produces no class segment.
            ('lambda.api.test.test_global_mcp_e2e', 'test_global_mcp_e2e'),
            # Nested classes: every Test* segment is dropped, not just the last.
            ('lambda.shared.test.test_mcp_tokens.TestOuter.TestInner', 'test_mcp_tokens'),
            # A module whose own name starts with `Test` would be indistinguishable
            # from a class, so the fallback returns the whole string rather than
            # guessing — it will simply not match a floor, which is visible.
            ('TestOnly', 'TestOnly'),
            # Degenerate input (no classname attribute at all) must not raise.
            ('', ''),
        ],
    )
    def test_the_module_is_read_out_of_the_junit_classname(self, classname, expected):
        assert mcp_gate._module_of(classname) == expected


def _independently_discovered_first_party_mcp_tests(
    root: Path | None = None,
) -> tuple[Path, ...]:
    """Recursively scan first-party MCP tests without production gate declarations.

    This intentionally duplicates the production scanner's contract so a change to
    its helper, globs, explicit paths, or floors cannot make this oracle agree with
    the same regression.
    """
    if root is None:
        root = Path(__file__).resolve().parents[3]
    # A different algorithm from the gate's glob on purpose (a directory walk with a name filter),
    # so a regression in either cannot be copied into the other.
    lambda_dir = root / 'lambda'
    layers = (lambda_dir / 'layers').resolve()
    found: list[Path] = []
    for directory, subdirectories, names in os.walk(lambda_dir):
        if Path(directory) == lambda_dir:   # the layer sources (and their builds) hold no first-party test
            subdirectories[:] = [name for name in subdirectories if (lambda_dir / name).resolve() != layers]
        for name in names:
            if not (name.startswith('test_mcp_') and name.endswith('.py')):
                continue
            path = Path(directory, name)
            if path.is_file() and not path.resolve().is_relative_to(layers):
                found.append(path.resolve())
    return tuple(sorted(found))


def _gated_paths() -> list[Path]:
    """Every module file the gate resolves, as paths — globs expanded.

    Paths rather than stems, because the two membership tests below compare
    against `MODULE_FLOORS`' bare-name keys while
    `test_no_two_gated_modules_share_a_stem` needs the full paths to tell two
    same-named modules apart. Collapsing to stems here was what made that
    collision invisible to both.
    """
    root = Path(__file__).resolve().parents[3]
    return [
        path for glob in mcp_gate.TEST_PATH_GLOBS for path in sorted(root.glob(glob))
    ] + [root / path for path in mcp_gate.EXPLICIT_TEST_PATHS]


class TestTheGateScopeIsSelfConsistent:
    """The declaration in `mcp_gate.py` must describe a surface that exists.

    Every entry here is a fact that can go stale — a path that no longer exists,
    a floor for a module nothing runs — and each one degrades the gate quietly
    rather than loudly.

    The two membership tests here compare bare module names, because that is
    what `MODULE_FLOORS` is keyed on. That collapse is itself a hazard —
    `test_no_two_gated_modules_share_a_stem` is the test that refuses it.
    """

    def test_semantically_required_paths_are_explicit_and_all_explicit_paths_exist(self):
        """Required boundary modules stay gated, and stale explicit paths fail clearly.

        The required path intentionally does not match the `test_mcp_` prefix,
        so recursive convention discovery cannot protect them. Keep this oracle
        independent of EXPLICIT_TEST_PATHS, then separately reject stale entries.
        """
        root = Path(__file__).resolve().parents[3]
        explicit_paths = {(root / path).resolve() for path in mcp_gate.EXPLICIT_TEST_PATHS}
        required_paths = {
            (root / 'lambda/shared/test/test_python_runtime_lockstep.py').resolve(),
        }
        missing_required = sorted(
            path.relative_to(root).as_posix() for path in required_paths - explicit_paths
        )
        assert not missing_required, (
            f'EXPLICIT_TEST_PATHS no longer gates semantically required boundary modules: '
            f'{missing_required}. Their current filenames do not match the test_mcp_* '
            'convention, so keep them explicitly declared. If a legitimate rename moved '
            "one, update this test's independent required_paths oracle as well as "
            'EXPLICIT_TEST_PATHS.'
        )

        stale = sorted(
            path.relative_to(root).as_posix()
            for path in explicit_paths
            if not path.is_file()
        )
        assert not stale, (
            f'EXPLICIT_TEST_PATHS names paths that are not files: {stale}. pytest exits 4 '
            'on an unknown path, so CI fails without saying which entry is wrong.'
        )

    def test_every_glob_matches_at_least_one_module(self):
        """An empty glob means a whole directory quietly left the gate."""
        root = Path(__file__).resolve().parents[3]
        empty = [glob for glob in mcp_gate.TEST_PATH_GLOBS if not list(root.glob(glob))]
        assert not empty, (
            f'these globs match nothing: {empty}. Either the modules were renamed off the '
            'test_mcp_ prefix or the directory moved; a glob matching nothing contributes '
            'no coverage.'
        )

    def test_no_two_gated_modules_share_a_stem(self):
        """Two same-named modules would share one floor, and their counts would add.

        `MODULE_FLOORS` is keyed by bare module name, and the gate globs TWO
        directories that are both Python packages
        (`lambda/api/test/__init__.py` and `lambda/shared/test/__init__.py` both
        exist), so `lambda/api/test/test_mcp_delegation.py` and
        `lambda/shared/test/test_mcp_delegation.py` can coexist. One floor then
        measures their sum, which reopens inside a single module exactly what
        per-module floors were added to close.

        Verified: a `lambda/shared/test/test_mcp_delegation.py` of 185 passing
        filler tests, plus `pytestmark = pytest.mark.skip(...)` on the real
        `lambda/api/test/test_mcp_delegation.py`, gave `931 passed, 185 skipped`
        from pytest and `test_mcp_delegation: 185 ran (floor 185)`, `total ran:
        931`, audit exit 0 — 185 real tests asserting nothing with both CI steps
        green. This module passed all of its tests at the time (24 tests), because
        the two tests around this one build their sets with `path.stem` and so
        perform the same collapse.

        No intent is needed to create it: the second file is an ordinary addition,
        and moving a module between the two trees does it as a side effect. So this
        refuses the ambiguity at the source, before any report exists, while
        `audit()`'s own collision check catches a report that already shows it.
        """
        by_stem: dict[str, list[Path]] = {}
        for path in _gated_paths():
            by_stem.setdefault(path.stem, []).append(path)
        collisions = {
            stem: sorted(str(path) for path in paths)
            for stem, paths in sorted(by_stem.items())
            if len(set(paths)) > 1
        }
        assert not collisions, (
            f'these module names are claimed by more than one gated file: {collisions}. '
            'MODULE_FLOORS is keyed by module name, so both contribute to ONE floor and '
            'their counts add — which lets one of them be skipped in its entirety while '
            'the other holds the bucket at the floor. Rename one of the two files so each '
            'gets its own floor.'
        )

    def test_every_module_the_gate_runs_has_a_floor(self):
        """The converse of the test below, and the one that closes a real hole.

        `MODULE_FLOORS` is the gate's only defence against a shrinking surface, and
        removing a line from it was silent: nothing asserted that a module the gate
        RUNS has a floor, only that a floor names a module the gate runs. Verified
        before this check existed — deleting `'test_mcp_protocol_envelope': 285` (the largest
        module, 285 tests) left `926 passed` with the audit exiting 0, printing only
        a `(not floored)` note that reads like housekeeping; adding
        `pytestmark = pytest.mark.skip(...)` on top gave `641 passed, 285 skipped`,
        still exit 0. Two lines, each locally plausible — a floor "cleanup" and a
        temporary skip — and 31% of the gate asserting nothing.

        That is a strictly easier edit than the `return 0` mutation this module was
        written for, since it never touches the pass/fail logic. It is the same
        defect class one level out: that finding was "the audit's logic is
        unprotected", this is "the audit's DATA is unprotected".

        The recursive discovery below is deliberately independent of the gate's
        own helper and declarations. Otherwise narrowing a glob while deleting
        the floors it reached would leave this test self-consistent too.

        Every checked-out module must have a numeric floor. A report-only module may
        still be tolerated by `audit()` when it actually runs, but checked-out gate
        scope cannot rely on that transient state.
        """
        root = Path(__file__).resolve().parents[3]
        gated_paths = {path.resolve() for path in _gated_paths()}
        discovered_paths = set(_independently_discovered_first_party_mcp_tests())
        assert Path(__file__).resolve() in discovered_paths, (
            'independent MCP discovery did not find this test module; empty or '
            'wrong-root discovery would make the completeness check below pass '
            'vacuously'
        )
        ungated = sorted(
            path.relative_to(root).as_posix() for path in discovered_paths - gated_paths
        )
        assert not ungated, (
            f'convention-discovered MCP modules are outside the gate: {ungated}. A '
            'narrowed glob plus removal of the corresponding MODULE_FLOORS entries is '
            'otherwise self-consistent and would silently shrink the gate. Add every '
            'path to TEST_PATH_GLOBS or EXPLICIT_TEST_PATHS.'
        )

        collected = {path.stem for path in gated_paths}
        unfloored = sorted(collected - set(mcp_gate.MODULE_FLOORS))
        assert not unfloored, (
            f'the gate runs these modules with no floor: {unfloored}. Without a numeric '
            'floor the audit cannot detect a module disappearing from the report or a '
            'lower executed count. Add a MODULE_FLOORS entry with its current test count.'
        )

    def test_first_party_discovery_excludes_layers_without_narrowing_future_directories(
        self, tmp_path, monkeypatch
    ):
        """Vendored layer tests stay out while future first-party trees stay in."""
        root = tmp_path / 'fake-repo'
        script = root / 'scripts' / 'mcp_gate.py'
        vendored = root / 'lambda' / 'layers' / 'python' / 'vendor' / 'test_mcp_vendor.py'
        future = root / 'lambda' / 'jobs' / 'nested' / 'test_mcp_future.py'
        for path in (script, vendored, future):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('')

        monkeypatch.setattr(mcp_gate, '__file__', str(script))
        expected = (future.resolve(),)

        assert mcp_gate._convention_mcp_test_paths() == expected
        assert _independently_discovered_first_party_mcp_tests(root=root) == expected

    def test_every_floored_module_is_actually_reachable_by_the_gate(self):
        """A floor for a module the gate does not run can never be met.

        Such an entry fails the audit permanently with "no tests at all", and the
        diagnosis (a floor naming an unreachable module) is not what that message
        suggests. Failing here says so directly.
        """
        collected = {path.stem for path in _gated_paths()}
        unreachable = sorted(set(mcp_gate.MODULE_FLOORS) - collected)
        assert not unreachable, (
            f'MODULE_FLOORS floors modules the gate never runs: {unreachable}. Either add '
            'them to a glob or EXPLICIT_TEST_PATHS, or drop the floor.'
        )

    def test_this_module_is_inside_the_gate_it_audits(self):
        """The gate must run its own tests, or this file protects nothing.

        `test_mcp_gate_audit` matches `lambda/shared/test/test_mcp_*.py`, so the
        glob picks it up — but that is a property of the name, and a rename would
        remove this module from CI while leaving it passing locally.
        """
        assert 'test_mcp_gate_audit' in mcp_gate.MODULE_FLOORS, (
            'this module is not floored in mcp_gate.py, so a rename that drops it out of '
            'the glob would go unnoticed — which is precisely the regression it exists to '
            'prevent, aimed at itself'
        )

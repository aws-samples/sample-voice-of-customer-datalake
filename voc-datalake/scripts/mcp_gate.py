#!/usr/bin/env python3
"""Owns the definition of the MCP CI gate's scope, and audits that a run met it.

`.github/workflows/mcp-backend-tests.yml` calls this twice: once with
``--print-paths`` to get the pytest arguments, and once with ``--audit`` to check
the JUnit XML that run produced. Both halves therefore read the same definition
below, which is the point of the file — when the two lived as duplicated literals
in two workflow steps, widening the gate meant editing both, and editing one left
the floor measuring a different surface than the one being run.

Why the audit is not "did pytest exit 0"
----------------------------------------
A gate defined by globs can quietly match less than it did, and a gate that only
checks the exit code cannot tell "791 tests passed" from "746 passed and 45 were
skipped". Three distinct regressions all leave a plain ``pytest`` invocation
green:

1. A module renamed off the ``test_mcp_`` prefix leaves the glob matching fewer
   files. (Renaming *every* module does redden it — pytest exits 4 on an
   unmatched path — but renaming one of several does not.)
2. ``pytestmark = pytest.mark.skip(...)`` at module scope. The tests are still
   COLLECTED, so a collected-count floor passes, and the module asserts nothing.
   ``skipif`` on a condition that is false on the runner is the same hole, and
   ``xfail(strict=False)`` is the worst version: a test that starts failing gets
   marked and reports success forever.
3. A module deleted while another grows by more tests than it lost, which an
   aggregate count alone cannot see.

So the audit asserts on tests that actually RAN, per module, against a committed
floor. The count may grow freely; a drop has to be argued for in a diff.

Why JUnit XML rather than parsing pytest's own summary
-----------------------------------------------------
``requirements-dev.txt`` bounds pytest at ``>=8.0.0`` with no upper cap, and a
clean install currently resolves 9.x. Its ``-q`` summary line is presentation
output, not a contract: it already has a second shape when anything is
deselected (``704/791 tests collected (87 deselected)``), and a future major may
restyle it freely. The JUnit XML's ``<testcase>`` / ``<skipped>`` structure is a
de-facto interchange format that predates pytest, so reading it does not couple
this gate to pytest's console formatting.

What audits this file
---------------------
``lambda/shared/test/test_mcp_gate_audit.py``, which runs under local
``test:backend`` and the manually-dispatched workflow via the
``lambda/shared/test/test_mcp_*.py`` glob. It exercises
``audit()`` against synthetic reports — floors met, a module below its floor, a
module absent, a skipped test, a missing report, a malformed report — and checks
that the declarations below describe a surface that actually exists. Without it
this file was the one place in the repo where an edit changed CI's verdict and no
check ran: ``return 1 if problems else 0`` -> ``return 0`` was verified to make
the gate pass a module-level skip on ``test_mcp_tokens.py``.

It covers the audit's DATA as well as its logic, which was a second hole: nothing
asserted that a module the gate runs HAS a floor, only that a floor names a module
the gate runs, so deleting one line from ``MODULE_FLOORS`` was silent and a skip on
the unfloored module then passed. See the comment on ``MODULE_FLOORS``.

Most of this file is scaffolding
-------------------------------
It exists because the gate is SCOPED. A full-tree backend job — ``pytest lambda``
plus ``plugins/`` — needs no floors at all: a deleted or renamed module simply stops
contributing to a count nobody maintains. Measured on this branch, in a clean venv
on the two requirement files the workflow installs, that job is ~17s install + ~52s
run (measured on this commit: ``3697 passed`` for ``pytest lambda``, exit 0),
against this gate's ~4s. A minute of runner time is not what the hand-maintained
facts below are buying.

So when that job lands, these go with it: ``MODULE_FLOORS``,
``EXPLICIT_TEST_PATHS``, ``_module_of``, ``_module_path_of``, ``_collisions``, and
all of ``test_mcp_gate_audit.py``. Do not invest in extending them.

What does NOT retire, because running more of the existing tree would never have
created it: the lockstep module ``test_python_runtime_lockstep.py``
(``.python-version`` against the CDK runtime). Its sibling
``test_mcp_vocabulary_lockstep.py`` (the per-project mint form's scope/reach
vocabulary against ``mcpTokenSchema.ts``) was deleted with that form, when the
project page's Export / MCP tab was removed; the vocabulary itself went with the
per-project MCP server in 3.00.00.

If automatic triggers and branch protection are re-enabled later, keep the job
name ``MCP backend tests`` stable: that string becomes the required-check
identifier, and renaming it then would silently stop enforcement.
"""

from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# The gate's scope, in one place.
#
# Globs rather than a listed set of files, so the next MCP-specific module is
# gated the day it lands instead of the day someone remembers this file. The
# globs DISCOVER; MODULE_FLOORS below is what stops the discovered set shrinking.
TEST_PATH_GLOBS: tuple[str, ...] = (
    'lambda/api/test/test_mcp_*.py',
    'lambda/api/test/test_global_mcp_*.py',
    'lambda/shared/test/test_mcp_*.py',
)

# Modules that are gated but cannot match the `test_mcp_` prefix, so they are
# named. Each is here because it owns a boundary the globbed modules depend on.
# (`test_projects_handler.py` was here for the per-project credential MINT route;
# that route went with the per-project MCP server in 3.00.00, and the global mint
# route is covered by `test_mcp_tokens_handler_mutation.py` and
# `test_global_mcp_tokens_api.py`.)
#
# test_python_runtime_lockstep.py — ties `.python-version`, which chooses THIS
#   job's interpreter, to the `Runtime.PYTHON_3_*` the stacks deploy. Without it
#   a bump to either side leaves CI green while testing an interpreter no Lambda
#   runs.
#
# test_mcp_tokens_sweep.py — (8.00.00, G111) the hard delete's sweep of a workspace's MCP credentials
#   (jobs/workspace_delete/mcp_tokens.py): every credential of the workspace goes, its audit trail stays.
EXPLICIT_TEST_PATHS: tuple[str, ...] = (
    'lambda/shared/test/test_python_runtime_lockstep.py',
    'lambda/jobs/workspace_delete/test/test_mcp_tokens_sweep.py',
)

# `test_mcp_gate_audit.py` covers THIS file and needs no entry above: it matches
# `lambda/shared/test/test_mcp_*.py`, so the glob gates it. That is deliberate
# rather than incidental. `pytest.ini` sets `testpaths = lambda plugins`, so
# nothing collects `scripts/` — this file is only ever *run* as the gate's own
# entry point, and only ever *tested* by that module. (`lint:python` was likewise
# `ruff check lambda plugins` until the same change added `scripts` — but that is a
# LOCAL gate: no workflow invokes `lint:python`, so the lint half runs under
# explicit `npm run lint` / `npm run check`; the test half runs under local
# `test:backend` and the manually-dispatched MCP workflow. See ruff.toml's header.) Neutering
# `audit()` below to `return 0` was verified to let a module-level skip on
# `test_mcp_tokens.py` produce `858 passed, 46 skipped` with the gate reporting
# success. The floors protect the test surface; that module protects the floors.

# Per-module floor of tests that must RUN — not be collected, not be skipped.
#
# Per-module rather than one total: an aggregate floor is satisfied by a module
# that grew covering for one that vanished, which is the case most likely to
# happen by accident during a refactor.
#
# Raising a number when tests are added is optional (growth is free, and pinning
# exact counts would make every new test a two-file change). LOWERING one, or
# removing an entry, is the deliberate act of shrinking the gate and should say
# why in the commit that does it.
#
# EVERY module the gate runs must appear here. That is not a convention but an
# assertion — `test_mcp_gate_audit.py`'s
# `test_every_module_the_gate_runs_has_a_floor` — because a floor is the gate's
# only defence and deleting one line was verified to remove it silently. Dropping
# `'test_mcp_protocol_envelope': 285` and then adding
# `pytestmark = pytest.mark.skip(...)` to that module gave `641 passed, 285
# skipped` with the audit exiting 0: 31% of the surface asserting nothing, both CI
# steps green, and the only trace a log line that read like housekeeping. Both
# halves of that two-line diff now fail independently — the missing floor fails
# that test, and `audit()` refuses to tolerate skips in a module it has no floor
# for — so neither edit alone is enough and neither is silent.
#
# Keyed by BARE MODULE NAME, not by path, so two modules of the same name in the
# two gated directories would share one bucket and their counts would add. Both
# directories are packages, so that is possible — and it let a whole module be
# skipped while its same-named twin held the count at the floor. Rather than
# prefix every key with a package that matters in no other case, the ambiguity is
# refused: `_collisions` fails the audit, and
# `test_no_two_gated_modules_share_a_stem` fails before the report even exists.
MODULE_FLOORS: dict[str, int] = {
    # 3.00.00 retired the per-project MCP server (`api/mcp_handler.py`) and with it
    # test_mcp_security, test_mcp_delegation, test_mcp_protocol_envelope,
    # test_mcp_output_schema_conformance, test_mcp_date_basis and the two
    # test_mcp_handler_mutation_* slices; test_mcp_tokens shrank to the credential
    # format (46 -> 27) and test_projects_handler left the gate with the
    # per-project mint route. The global server's suites joined it.
    # The /mcp/global token authorizer (the global function's `_authorize`).
    'test_global_mcp_authorizer': 7,
    # 22 -> 26 (6.10.00): the review tools with a pinned token, the names renamed in 6.10.00. 26 -> 31 (7.104.00): a
    # pinned token gets none of the forms tools, and reads a form's response and an email to the inbox without the
    # contact fields the pin removes, an address typed into an open answer as stored; an unpinned one reads both whole.
    'test_global_mcp_e2e': 31,
    'test_global_mcp_protocol': 14,
    # 9 -> 5 (b6dbc8fc): the four memory-recall cases for a credential moved to
    # test_memory_handler_mutation.py, which pins the same rule more tightly.
    'test_global_mcp_tokens_api': 5,
    # 5.63.00: MCP prompts and resources end to end, both eras.
    'test_global_mcp_prompts_e2e': 14,
    # Mutation-hardening suites (one per module or slice).
    # 171 -> 194: the 2026-07-28 era (server/discover, mirrored headers, results);
    # test_mcp_protocol unit-tests shared/mcp_protocol.py on its own.
    # 194 -> 197 (6.10.00): a renamed tool name over the 2026-07-28 era; an old name counted and logged. 8.00.00 removed
    # the old names: the same count now pins that one is an unknown tool (a text name and one that is not text).
    'test_mcp_global_handler_mutation': 197,
    # 7.551.00 (M3-2): a domain route's 503 deployment_moving passed through as retryable, with Retry-After.
    'test_mcp_global_deployment_moving': 12,
    # 7.574.00 (the route split, slice D): a token made outside any workspace under M3's hold and after the move.
    'test_mcp_global_deployment_token_moved': 14,
    # 17 -> 23 (5.63.00): Mcp-Name on prompts/get and resources/read.
    'test_mcp_protocol': 23,
    'test_mcp_delegate_mutation': 68,
    # 147 -> 139: the floor outlived its tests. 5.47.04 moved `_parsed_time` to shared.timestamps.parse_iso
    # (its 8 cases left with it; they run in lambda/shared/test/test_timestamps.py, outside this gate's globs);
    # the module has run 139 since, on main too.
    'test_mcp_global_tokens_mutation': 139,
    # 121 -> 137 (5.63.00): feedback_get_metrics github/entities views, the urgent filter.
    # -> 200 (6.10.00): the rename table (RENAMED, resolve_tool), the two review tools' declarations, and
    # docs/mcp.md's and the skill's tables naming exactly the listed tools.
    # -> 208 (6.12.00): the four prototype-draft tools' declarations and flags.
    # -> 210 (6.13.00): documents_list_prototype_feedback's declaration and flags.
    # -> 212 (6.14.00): documents_get_prototype_outline's.
    # -> 218 (6.17.00): the three walkthrough tools' declarations and flags.
    'test_mcp_global_tools_mutation': 218,
    # 1 -> 2 (6.10.00): every name starts with its area, the list grouped by area.
    'test_mcp_global_tools_budget': 2,
    # 7.01.01: property tests of resolve_tool (a listed, renamed or unknown name over generated arguments); since
    # 8.00.00 of tool_named (a listed, removed or unknown name, and the old revise step refused).
    'test_mcp_global_tools_properties': 5,
    # 7.01.03: what the module's surviving mutants changed (slim answers, areas, the board search, the issuer).
    'test_mcp_global_tools_survivors': 16,
    # 5.63.00: the tools' new reach (urgent, github/entities, include_similar), their
    # follow-up reads, the prompts/resources catalogue, and the endpoint's alarms.
    'test_mcp_global_tools_reach': 16,
    'test_mcp_global_follow_ups': 6,
    # 6.01.00: feature_requests_search (the feedback boards' search) and its board-route claims.
    'test_mcp_global_board_tools': 28,
    # 6.04.00: projects_generate / projects_get_job (the methodology block), radar_read and feedback_edit.
    # 20 -> 46 (6.10.00): documents_revise_from_comments, documents_mark_comments_addressed, the old generate revise.
    # 46 -> 87 (6.12.00): the four prototype-draft tools (routes, arguments, flags, no signed URL).
    # -> 94 (6.14.00): documents_get_prototype_outline.
    # -> 98 (6.15.00): the draft tool's pin_ids, the apply answer's incorporation.
    # -> 108 (6.17.00): the three walkthrough tools.
    'test_mcp_global_tools_steps': 108,
    # 6.04.00: feedback_get_catalogue (+ sources), prioritization_get, prioritization_score, feature_requests_write.
    'test_mcp_global_work_tools': 36,
    # 7.63.00: forms_get_results through the real forms handler (the minter's results, access and workspace role).
    'test_mcp_forms_results': 3,
    # 7.104.00: the read-only forms tools (list, definition, responses, report) through the real forms handler: their
    # answers, the access refusals, paging (a page that fits one tool result), no CSV and no write, the report's AI
    # summary only on its own view (another view only said to be one), its days an integer only, and none of the five
    # for a project-pinned token.
    'test_mcp_forms_tools': 54,
    # 7.104.00: the Product tab tools: each action's route, the arguments the tool shapes (every limit the route's,
    # passed through: its refusal reaches the client in its words), and a read and an accept through the real projects
    # handler (a token never replaces a value a person typed, and writes only for people working AI-driven).
    'test_mcp_product_tools': 25,
    # 6.04.00: a feature request or +1 over MCP is recorded under the person (the minter).
    'test_mcp_feature_request_person': 3,
    # 8.00.00 (G193): the reads folded into existing tools to stay under the tools/list budget (the focus-group reads,
    # Refresh evidence and restore), each through its tool's own arguments and route.
    'test_mcp_global_tools_folds': 45,
    # 7.53.00 (MCP for runs): the five engineering tools, their gates, claims, act budget, answers and skill.
    'test_mcp_global_engineering_tools': 53,
    'test_mcp_global_prompts': 35,
    'test_mcp_global_alarms': 14,
    'test_mcp_tokens_handler_mutation': 93,
    # 3h-S9 (7.268.00): a credential's pin in its own workspace, and a workspace credential only while it is active.
    # 7.271.00: the two raised to the tests they run (12 -> 24, 4 -> 5: half could go unseen).
    'test_mcp_credential_pin': 24,
    'test_mcp_credential_pin_routes': 5,
    'test_mcp_global_workspace_open': 18,
    # 7.271.00: a stale claim's pin is the one 404 (S9's review follow-up).
    'test_mcp_credential_pin_stale_claim': 1,
    'test_mcp_tokens_creator_index': 12,
    'test_mcp_tokens': 27,
    'test_mcp_tokens_mutation': 8,
    'test_mcp_tokens_secret_scanning': 4,
    'test_mcp_gate_audit': 29,
    'test_python_runtime_lockstep': 4,
    # 8.00.00 (G111): the hard delete's MCP credentials sweep.
    'test_mcp_tokens_sweep': 6,
    # MCP OAuth sign-in (5.63.00, docs/mcp.md "OAuth sign-in").
    'test_global_mcp_oauth_e2e': 18,
    'test_mcp_oauth_facade': 51,
    'test_mcp_credentials': 25,
    'test_mcp_oauth_config': 39,
    'test_mcp_oauth_jwt': 35,
    'test_mcp_oauth_jwt_parts': 16,
}


def pytest_paths() -> tuple[str, ...]:
    """Every path argument the gate runs, globs unexpanded.

    Returned for the shell to expand rather than expanded here, so that a glob
    matching nothing reaches pytest and is reported as its own error (exit 4)
    instead of silently vanishing from the argument list.
    """
    return TEST_PATH_GLOBS + EXPLICIT_TEST_PATHS


def _module_path_of(classname: str) -> str:
    """`lambda.api.test.test_mcp_security.TestFoo` -> `lambda.api.test.test_mcp_security`.

    The dotted path with the test's class segments removed. Test classes are
    `Test*`-prefixed by `pytest.ini`'s `python_classes`, and a module-level test
    function produces no class segment at all, so the module path is every leading
    segment that does not start with `Test`.

    Kept distinct from `_module_of` because the package prefix is what
    distinguishes two same-named modules in the two gated directories — see
    `_collisions`.
    """
    segments = [segment for segment in classname.split('.') if not segment.startswith('Test')]
    return '.'.join(segments) if segments else classname


def _module_of(classname: str) -> str:
    """`lambda.api.test.test_mcp_security.TestFoo` -> `test_mcp_security`.

    The bare module name, which is what `MODULE_FLOORS` is keyed on. Two modules
    of the same name in `lambda/api/test/` and `lambda/shared/test/` therefore
    reduce to the same key; `_collisions` below refuses that rather than letting
    the two counts add.
    """
    return _module_path_of(classname).rsplit('.', 1)[-1]


def _executed_per_module(
    report: Path,
) -> tuple[dict[str, int], dict[str, int], dict[str, set[str]]]:
    """(ran, skipped-or-xfailed, contributing module paths) keyed by module name.

    A `<testcase>` carrying a `<skipped>` child did not run: pytest emits that
    element for `skip`, `skipif` and non-strict `xfail` alike, which is why one
    check covers all three.

    The third mapping records which dotted module paths contributed to each name,
    so a name reached from two different packages can be detected instead of
    silently summed.
    """
    root = ET.parse(report).getroot()
    executed: dict[str, int] = {}
    inert: dict[str, int] = {}
    origins: dict[str, set[str]] = {}
    for case in root.iter('testcase'):
        classname = case.get('classname', '')
        path = _module_path_of(classname)
        module = _module_of(classname)
        bucket = inert if case.find('skipped') is not None else executed
        bucket[module] = bucket.get(module, 0) + 1
        origins.setdefault(module, set()).add(path)
    return executed, inert, origins


def _collisions(origins: dict[str, set[str]]) -> list[str]:
    """Module names reached from more than one package, which a floor cannot separate.

    `MODULE_FLOORS` is keyed by bare module name, and both gated directories are
    Python packages (`lambda/api/test/__init__.py` and
    `lambda/shared/test/__init__.py` both exist), so
    `lambda/api/test/test_mcp_delegation.py` and
    `lambda/shared/test/test_mcp_delegation.py` can coexist and land in ONE
    bucket whose count is their sum. That reopens, inside a single floor, exactly
    what per-module floors were introduced to close: one module covering for
    another.

    Verified before this check existed — a `lambda/shared/test/test_mcp_delegation.py`
    of 185 passing filler tests, plus `pytestmark = pytest.mark.skip(...)` on the
    real `lambda/api/test/test_mcp_delegation.py`:

        pytest -> 931 passed, 185 skipped     exit 0
        audit  -> test_mcp_delegation: 185 ran (floor 185)
                  total ran: 931              exit 0

    185 real delegation tests asserting nothing, both steps green, and `total ran`
    identical to a healthy run. No intent is required for this: the second file is
    an ordinary addition and the skip is the ordinary "temporarily disabled" line.

    So the ambiguity is REFUSED rather than measured through. Resolving it by
    keying floors on the full dotted path was the alternative, and is rejected
    because it would make every floor entry carry a package prefix that only
    matters in the case this check makes impossible.
    """
    return sorted(name for name, paths in origins.items() if len(paths) > 1)


def _fail(message: str) -> None:
    """A GitHub error annotation on stdout, where workflow commands are read."""
    print(f'::error::{message}')


def _convention_mcp_test_paths() -> tuple[Path, ...]:
    """Recursively find first-party MCP tests, excluding vendored/generated layers.

    Discovery is rooted from this script rather than the current working directory
    and deliberately remains independent of the gate's declarations.
    """
    root = Path(__file__).resolve().parents[1]
    layers = (root / 'lambda' / 'layers').resolve()
    return tuple(
        sorted(
            resolved
            for path in root.glob('lambda/**/test_mcp_*.py')
            if path.is_file()
            and not (resolved := path.resolve()).is_relative_to(layers)
        )
    )


def _scope_problems() -> list[str]:
    """The declared MCP test scope against independent convention discovery."""
    # This oracle deliberately does not derive from TEST_PATH_GLOBS or floors. If a
    # glob and every floor it used to reach are deleted together, all declaration-
    # based checks remain self-consistent while pytest quietly runs less. Compare
    # normalized paths before reducing anything to the bare stems used by floors.
    root = Path(__file__).resolve().parents[1]
    declared_paths = {
        path.resolve()
        for pattern in TEST_PATH_GLOBS
        for path in root.glob(pattern)
        if path.is_file()
    }
    declared_paths.update((root / path).resolve() for path in EXPLICIT_TEST_PATHS)
    convention_paths = set(_convention_mcp_test_paths())
    problems: list[str] = []
    if not convention_paths:
        problems.append(
            'independent first-party MCP discovery found no tests. This likely means the '
            'gate resolved the wrong repository root or is running from a copied script; '
            'without a positive control, the scope-completeness comparison is vacuous.'
        )
    problems.extend(
        f'{path.relative_to(root).as_posix()}: convention-discovered MCP test is '
        'outside TEST_PATH_GLOBS + EXPLICIT_TEST_PATHS. A narrowed glob plus '
        'removal of the corresponding MODULE_FLOORS entries is otherwise '
        'self-consistent and would silently shrink the gate. Add this path to the '
        'declared MCP execution scope.'
        for path in sorted(convention_paths - declared_paths)
    )
    return problems


def _collision_problems(colliding_modules: set[str], origins: dict[str, set[str]]) -> list[str]:
    return [
        f'{name}: two modules share this name ('
        + ', '.join(sorted(origins[name]))
        + '), and MODULE_FLOORS is keyed by module name, so ONE floor is being '
        'compared against the SUM of both. That lets one of them be skipped '
        'entirely while the other keeps the count at the floor. Rename one of the '
        'two files so each has its own floor. Until the names are unique, the '
        'audit cannot determine whether either contributor also fell below its '
        'own floor.'
        for name in sorted(colliding_modules)
    ]


def _floor_problems(
    executed: dict[str, int], inert: dict[str, int], colliding_modules: set[str],
) -> list[str]:
    problems: list[str] = []
    for module, floor in sorted(MODULE_FLOORS.items()):
        if module in colliding_modules:
            continue
        ran = executed.get(module, 0)
        skipped = inert.get(module, 0)
        if ran == 0 and skipped == 0:
            problems.append(
                f'{module}: no tests at all (floor {floor}). The module was renamed off '
                'the test_mcp_ prefix, moved out of a globbed directory, deleted, or '
                'failed to import. Restore it, or change the floor in '
                'voc-datalake/scripts/mcp_gate.py and say why.'
            )
        elif ran < floor:
            detail = f' and {skipped} skipped or xfailed' if skipped else ''
            problems.append(
                f'{module}: {ran} tests ran{detail}, below its floor of {floor}. '
                'A skipped test asserts nothing, so it does not count towards the floor. '
                'Restore the tests, or change the floor in '
                'voc-datalake/scripts/mcp_gate.py and say why.'
            )
    return problems


def _unfloored_skip_problems(inert: dict[str, int]) -> list[str]:
    """A skip in a module with NO floor is a failure, not a warning (see below)."""
    # A skip in a module with NO floor is a failure, not a warning.
    #
    # This is the second half of a regression the floor loop above cannot see.
    # Deleting a module's `MODULE_FLOORS` entry leaves nothing for a ran-count to
    # fall below, so that loop has no opinion and the warning further down would be
    # the entire response — verified: dropping the `test_mcp_protocol_envelope`
    # floor and skipping that module produced `641 passed, 285 skipped` with the
    # audit exiting 0.
    #
    # Kept distinct from the floor loop because the diagnosis differs. A floored
    # module below its floor means "restore the tests"; an unfloored module with
    # skips means "this module has no floor, which is why the skip went unremarked" —
    # and naming the missing floor is the actionable part.
    return [
        f'{module}: {skipped} tests skipped or xfailed and the module has no floor, '
        'so no floor could object. Either its MODULE_FLOORS entry was deleted, or '
        'the report contains a new module that arrived without a floor and was then '
        'disabled. Give it a floor and remove the skip.'
        for module, skipped in sorted(inert.items())
        if module not in MODULE_FLOORS
    ]


def _print_counts(executed: dict[str, int], inert: dict[str, int], colliding_modules: set[str]) -> None:
    # Reported separately from the floors: a skip inside a module that is still
    # above its floor is not yet a shrinkage, but it is how one starts, so it is
    # surfaced rather than tolerated silently.
    #
    # No module in this gate skips by design. The two lockstep modules once
    # carried `skipif` markers for a checkout missing the other language's tree,
    # but that tolerance could never take effect — their unskipped positive
    # controls failed on exactly such a checkout, and these floors would fail the
    # audit on any skip regardless. Both now require a full checkout explicitly
    # and say so in their docstrings, so ANY skip reaching this branch is
    # unexpected.
    if inert:
        summary = ', '.join(f'{module} ({count})' for module, count in sorted(inert.items()))
        print(f'::warning::Tests were skipped or xfailed and did not assert anything: {summary}')

    for module, ran in sorted(executed.items()):
        floor = MODULE_FLOORS.get(module, 0)
        if module in colliding_modules:
            print(
                f'{module}: {ran} ran (COLLISION: count combines multiple modules; '
                f'floor {floor} is not meaningful)'
            )
            continue
        marker = '' if module in MODULE_FLOORS else '  (UNFLOORED — add it to MODULE_FLOORS)'
        print(f'{module}: {ran} ran (floor {floor}){marker}')
    print(f'total ran: {sum(executed.values())}')


def audit(report: Path) -> int:
    """Audit the JUnit report and the current checkout's declared MCP test scope.

    The report and checkout must describe the same commit; an artifact from another
    commit must be audited from that commit's checkout.
    """
    if not report.exists():
        _fail(
            f'No JUnit report at {report}. The test step did not produce one, so the '
            'gate cannot be audited — treat this as a failure of the run, not of the '
            'floor.'
        )
        return 1

    executed, inert, origins = _executed_per_module(report)
    shrinkage_problems = _scope_problems()

    # Checked BEFORE the floors, because a collision makes every count below it
    # untrustworthy. The floor loop skips those names: it would otherwise compare a
    # sum against a floor written for one contributor and prescribe the wrong remedy.
    # Reported as its own diagnosis rather than folded into a floor failure, since the
    # remedy is to rename one of the two files, not to restore tests or move a number.
    colliding_modules = set(_collisions(origins))
    collision_problems = _collision_problems(colliding_modules, origins)
    shrinkage_problems += _floor_problems(executed, inert, colliding_modules)
    shrinkage_problems += _unfloored_skip_problems(inert)
    _print_counts(executed, inert, colliding_modules)

    # Each problem carries its own remedy rather than sharing a generic suffix:
    # "change the floor and say why" is right for a module below its floor and
    # wrong for one that has no floor at all. Collisions are ambiguity, not proof
    # that the gate shrank, so they use a neutral annotation.
    for problem in shrinkage_problems:
        _fail(f'MCP gate shrank — {problem}')
    for problem in collision_problems:
        _fail(f'MCP gate ambiguous — {problem}')
    return 1 if shrinkage_problems or collision_problems else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        '--print-paths',
        action='store_true',
        help="the gate's pytest path arguments, space-separated, globs unexpanded",
    )
    group.add_argument(
        '--audit',
        metavar='JUNIT_XML',
        help='check a run\'s JUnit report against the per-module floors',
    )
    args = parser.parse_args()

    if args.print_paths:
        print(' '.join(pytest_paths()))
        return 0
    return audit(Path(args.audit))


if __name__ == '__main__':
    sys.exit(main())

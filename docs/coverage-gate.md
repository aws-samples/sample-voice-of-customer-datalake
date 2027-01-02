# Per-file coverage gate

Every production file of the three test suites (Python, frontend, stream Lambda) must reach a minimum **line
coverage of 80 %**, except the files a suite's baseline lists, and a baselined file may not lose coverage. The
baselines only ever shrink. `scripts/validate.sh` checks it right after each suite runs, in the same step.
On CI the Python suite runs in two shards at once (lanes `py1` and `py2`, jobs `validate (py1)` and `validate (py2)`,
8.00.00): each keeps its coverage data and checks nothing, and a third job, `validate (pycov)`, combines the two data
files and runs the same reports and the same per-file check on the combined data (`scripts/pytest-suite.sh combine`),
so the gate judges the whole suite's coverage as the one local `pytest` step does. Without both shards' data that job
fails; it never judges one shard alone, nor two shards of different trees: each shard stamps its data with what it
tested (on CI the run's commit, `GITHUB_SHA`, so a re-run of only the failed jobs still combines; locally `HEAD` with a
digest of the uncommitted tracked changes and of the untracked files under `voc-datalake/`), and the combine refuses,
naming it, a shard whose stamp is not the tree's now; `validate.sh --failed` re-runs both shards with a combine that
failed itself, and only the failed shard after a shard failed (Incremental local runs, below). The
shards split the test modules by path
(`voc-datalake/lambda/shared/test/pytest_shard.py`: shard 1 is `lambda/api/` and `lambda/jobs/` but `lambda/jobs/retention/` and
`lambda/jobs/workspace_delete/`, shard 2 every other),
and `test_pytest_shard.py` checks that every test module is in exactly one shard.

## Why

Before this gate, coverage could fall without anyone seeing it: the pytest step ran with `--no-cov`, and the vitest
configs had no thresholds. A total percentage would not help much either: one new, untested file hides behind
thousands of well-tested lines. A per-file floor makes every new file carry its own tests, and the baseline keeps
the handful of files that were under the floor when the gate started from getting worse while they wait for tests.

## What is measured

| Suite | Report | Measured files | Not measured |
|---|---|---|---|
| Python (`voc-datalake/`) | coverage.py JSON, statements | `lambda/`, `plugins/` | tests (`test/`, `tests/`, `test_*.py`, `*_test.py`, `conftest.py`), `plugins/_template/`, `lambda/layers/` (`scripts/coverage/python.coveragerc`) |
| Frontend | vitest v8 `json-summary`, lines | `frontend/src/**/*.{ts,tsx}` | specs, `*-fixtures.*`, `__fixtures__/`, `src/test/`, `*.d.ts`, `*.config.*`, `main.tsx` (the `coverage` block of `frontend/vitest.config.ts`) |
| Stream Lambda | vitest v8 `json-summary`, lines | `lambda/stream/src/**/*.ts` | `*.test.ts`, `*-fixtures.ts`, `__fixtures__/` (the `coverage` block of `lambda/stream/vitest.config.ts`) |

The frontend and stream configs list every source file (`coverage.include`), so a file no test imports reports
0 % instead of disappearing from the report. A file with nothing to measure (types only, an empty `__init__.py`)
is skipped.

## The floor

The floor is set once per suite in `scripts/coverage/suites.json`. Like every gate value
(`eslint-rules/quality-gates.mjs`, max-lines, complexity), it belongs to the maintainers: never lower it to make a
change pass.

It was chosen from the per-file line rates measured when the gate was introduced:

| Suite | Files | Median | p25 | < 50 % | < 60 % | < 70 % | < 80 % |
|---|---|---|---|---|---|---|---|
| Python | 389 | 100 % | 98.3 % | 1 | 1 | 1 | 2 (0.5 %) |
| Frontend | 980 | 100 % | 95.0 % | 19 | 41 | 62 | 88 (9.0 %) |
| Stream | 141 | 100 % | 100 % | 0 | 0 | 1 | 1 (0.7 %) |

The rule was "80 % unless that baselines more than about 40 % of a suite's files". No suite comes close, so all
three use 80 %.

## What fails

`scripts/coverage/check-per-file-coverage.mjs` exits 1 when:

1. **A file not in the baseline is below the floor.** Add tests until it reaches the floor. A new file and a
   renamed file are both new paths to the gate: a renamed file must reach the floor too.
2. **A baselined file fell below the rate recorded for it** (by more than 0.1 point). Restore or add its tests.
   The 0.1 point absorbs the small moves a refactor of a large file makes; rates are recorded truncated to two
   decimals, so no rounding can trip it.
3. **A baseline row is stale**: the file reaches the floor now (it graduated), is gone from the report (deleted,
   renamed, no longer measured), or has nothing to measure. Run the refresh below and commit the shorter file.
   A **local** `scripts/validate.sh` deletes a graduated row itself (`--prune-graduated`), names it and passes, so
   the shorter baseline goes into the commit before the push; on GitHub Actions the step never edits files, and a
   graduated row still fails there. The 80 % floor is unchanged: no file is ever asked for more.

It exits 2 (cannot run) on any malformed input: a missing, unreadable or wrongly shaped report, a report with no
files, a report path outside the repository, a malformed, unsorted or duplicated baseline row. It fails closed.
A failing test run writes no coverage report (vitest's default; the step stops at the failed pytest run), and
each step deletes the previous report first, so the check never reads an old one.

## Branch coverage (reported, not gated)

Since 8.00.00 the same check also prints each file's **branch** coverage, read from the same reports: the
`branches` entry of vitest's json-summary (frontend and stream), and coverage.py's `num_branches` /
`covered_branches`, which the Python report carries because `scripts/coverage/python.coveragerc` sets
`branch = True`. Before the gate's own findings, each step's log shows:

- a per-file table: every file the line gate measures, by path, with its branch rate and counts, `no branches`
  (nothing to branch on) or `no branch data` (the report has no branch figure for it);
- a summary: how many files with branches are under the suite's floor (80 %), listed worst first, and how many have
  no branch data. A report with no branch data at all (coverage.py run without `branch = True`) gets one line
  saying so.

It **does not fail**: branch figures never change the exit code, never rescue a file that is under the line floor,
and nothing writes a branch baseline. The line and statement floor and the baselines are unchanged. A branch floor
will be decided by the maintainers once these numbers are known.

Turning branch data on for Python changes what else the Python step prints, not what it judges: the terminal and
HTML reports gain branch columns and partial-branch marks (`12->14`), so `--skip-covered` skips fewer files, and the
JSON's `percent_covered` becomes statements and branches combined (the gate reads `covered_lines` /
`num_statements`, which do not change). Both CI shards and their combine read the same rcfile, so their data is
always of one kind; coverage.py refuses to combine branch data with statement data. Ad-hoc runs that use
`voc-datalake/.coveragerc` (pytest.ini's defaults) are unchanged.

## Refreshing a baseline (shrink only)

After a suite ran with coverage (the gate step, or the commands in `scripts/coverage/init-baselines.sh`):

```bash
node scripts/coverage/check-per-file-coverage.mjs --suite python --update-baseline     # or frontend, stream
```

It deletes the stale rows and copies every other line verbatim. It can never add a path or rewrite a rate; there
is no way to "accept" a new file under the floor.

## Creating the baselines

The baselines in `scripts/coverage/baselines/` (`python.txt`, `frontend.txt`, `stream.txt`) are created once.
To re-create them (for example after merging several branches that moved coverage), delete the ones to re-create
on purpose, so the decision shows in the diff, then run:

```bash
rm scripts/coverage/baselines/python.txt scripts/coverage/baselines/frontend.txt scripts/coverage/baselines/stream.txt
bash scripts/coverage/init-baselines.sh            # or name suites: init-baselines.sh frontend
```

It runs the suites with coverage one after another (about 14 minutes on 12 cores: pytest about 9, frontend about
4, stream under a minute), then `--init` for each. `--init` refuses when the baseline exists, and nothing is
written when a suite fails.

## Tests that assert a time budget

A test that bounds its own running time (`elapsed < N`) measures the machine as much as the code. Coverage tracing
slows tight Python loops several times over, and on CI the 4-vCPU runner was once shared with the other gate lanes and
the other pytest workers. Such tests went over their bounds there with nothing wrong in the code (for example a
capacity test bounded at 6 s that took 9 s, and a store test bounded at 0.25 s that took 0.33 s).

So a test that bounds its time is marked `@pytest.mark.timing` (on the test, its class or the module's
`pytestmark`), and the gate treats it differently:

- `conftest.py` adds `no_cover` to it, so it runs untraced wherever it runs.
- The `pytest` step of `scripts/validate.sh` leaves it out of the parallel, traced run (`-m "not timing"`) and runs
  every `timing` test afterwards in ONE process, untraced (`-p no:xdist --no-cov -m timing`).
- CI runs each `validate.sh` lane as its own job (`--lane py1`, …), so each pytest shard has its job's runner to
  itself (its lane runs one step at a time) with 4 workers; shard 2 also runs every `timing` test, afterwards, as the
  one `pytest` step does. Locally the lanes run together; `--pytest-first` gives pytest the machine to itself first
  when a local run is loaded.
- `voc-datalake/scripts/check_timing_tests.py` (the `check_timing_tests` step) fails on a test that reads `time.perf_counter`,
  `monotonic` or `process_time` (directly or through a helper in its module) and asserts an ordering, unless it is
  marked.

A bound must still leave room for a slow, shared machine: a few times what a laptop measures, and well inside the
real limit the test protects (the capacity routes: 10 s of CPU against API Gateway's 29 s). A test proving that a slow
call was NOT made gives that call a cost the answer cannot reach by accident (the quota store's stand-in takes 1 s per
call). A timing test's own lines are not traced, so its code must be measured by the suite's other tests; if a file
falls under the floor, add a behaviour test, never a looser bound.

The frontend's equivalent: `findBy*` / `waitFor` wait up to 5 s (`src/test/setup.ts`), not testing-library's 1 s
default, so a dialog that mounts slowly on a loaded runner is not a failure.

## Cost

Measured on 12 cores with other work running, so read the numbers as ratios: pytest (8 xdist workers) 417 s
without coverage and 531 s with it (+27 %, HTML and JSON reports included); frontend 227 s and 253 s (+11 %);
stream 13 s either way. Coverage runs inside the existing test steps, so no suite runs twice. pytest-cov combines
the data of every xdist worker before it writes the report. Recording Python branch data (8.00.00) adds arc
tracing to the traced pytest run; that cost has not been measured yet (the vitest suites already computed branch
figures, so theirs is unchanged).

## Incremental local runs (the gate not judged)

`scripts/validate.sh --failed` and `--incremental` (8.00.00, local only; CONTRIBUTING.md → Incremental mode) re-run a
suite's failed tests first, then only the tests a change since its last green run reaches. Those runs are untraced
(`--no-cov`, and the vitest suites without `--coverage.enabled`), because the per-file gate needs every test's trace:

- the per-file check is **not judged**: the step's line says so (`pytest … — incremental — N of M tests, coverage gate
  not judged`) and the run ends with `validate: incremental: run the full gate (CI does) before merging`;
- a partial run never writes coverage data: `.cache/coverage/python.coverage*`, `python.json`, `python-html/`, the
  shards' data and the frontend / stream reports stay as the last full run wrote them, so neither a later combine
  nor a later full step reads a partial run's figures;
- the shards' combine (`scripts/pytest-suite.sh combine-current` in incremental mode) judges only when both shards'
  data is of the tree now, and otherwise says it did not judge; the full gate's combine still refuses such data.

Under `--failed`, a step whose last failure was the coverage gate itself (no test failed) runs in full, gate
included. The full gate (`validate.sh` without these flags) and CI judge every file as described above.

## Limits

- Lines and statements only. Branch rates are printed beside them (Branch coverage, above) but have no floor yet.
- It judges only what the reports list; what is measured is decided by the include and exclude settings named
  above, so an over-broad exclude would hide a file. Exclude patterns are reviewed like gate values.
- A rate says code ran under a test, not that the test checked it. The mutation programme
  (`scripts/mutation-brief.md`) is the tool for that.

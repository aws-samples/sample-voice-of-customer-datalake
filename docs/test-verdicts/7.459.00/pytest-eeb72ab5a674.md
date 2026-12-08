---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_steps_own_differs_stop_refuses_by_its_own_name
digest: 574a163ffb850ce87041e73a2a4aba7cef42dc64126dde3255a6eaba90a82b3e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3-4, the routes, R1: the deployment's API tokens and MCP grants are routed to default after M3's mark.
- `migration_routes.route_tokens`: each `MCPGTOKEN` / `TOKEN#{id}` row whose `workspace` is absent or null gets
  default's id by a conditional write (the row exists, its `workspace` still absent or null); one of another workspace,
  or holding a value that names none, is left as it is (`elsewhere`). Only the routing fields are read, never a
  secret's hash. A dry run writes nothing; a rerun routes nothing twice.
- The serving record: one page (a fixed count of rows) a record in `WS#{d}` / `MIGRATION#serving#tokens#{page}`, the
  migration key's HMAC of each serving row's routing fields only, and a closing `#end` record (its pages, `done`).
- It stops by name: the run's guard before each page (no write before it), a row changed between its read and its
  write, more pages than the cap; what a stopped page routed is recorded, the closing record left not done.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_steps_own_differs_stop_refuses_by_its_own_name
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A step's refusal is named by its error code only, never its reason. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -391,1 +391,1 @@
-                return {'delta_step': name, 'delta_reason': done.get('reason') or done.get('error_code'),
+                return {'delta_step': name, 'delta_reason': done.get('error_code'),
```

## Red

```
____________ test_a_steps_own_differs_stop_refuses_by_its_own_name _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:264: in test_a_steps_own_differs_stop_refuses_by_its_own_name
    assert (report.get('reason'), report.get('delta_step'), report.get('delta_reason')) == (
E   AssertionError: assert ('delta_refus...bjects', None) == ('delta_refus...ject_differs')
E     
E     At index 2 diff: None != 'object_differs'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_steps_own_differs_stop_refuses_by_its_own_name
============================== 1 failed in 0.73s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_steps_own_differs_stop_refuses_by_its_own_name
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: a step's own `object_differs` stop refuses the delta by that name (`delta_refused`), no change reported.
- **real_path**: the cut-over's own `run_step` and its delta (`scripts/workspaces/migrate_cutover.py`) over its fake store and stand-in M2 steps answering as the test scripts them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_steps_own_differs_stop_refuses_by_its_own_name
digest: 5355bd33911ada703e40ede7820bddb609d03873e4a60bdbd52f3271bed9f5c5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: d07d4817f885818a811b738ce093d46a3d95b4aa
tree: ce091766a6d89fbce1887c5d370395e3648e6927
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

A step's refusal is named by its error code only, never its reason. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -606,7 +606,7 @@
                     changed[name] = families
                 return {'delta_step': name, 'delta_reason': STEP_NOT_RECORDED, 'delta_status': m1.REFUSED}, changed
             if done.get('status') != m1.READY:
-                return {'delta_step': name, 'delta_reason': done.get('reason') or done.get('error_code'),
+                return {'delta_step': name, 'delta_reason': done.get('error_code'),
                         'delta_status': done.get('status')}, changed
             if done.get('outcome') != m2.MORE_PAGES:
                 break
```

## Red

```
____________ test_a_steps_own_differs_stop_refuses_by_its_own_name _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:275: in test_a_steps_own_differs_stop_refuses_by_its_own_name
    assert (report.get('reason'), report.get('delta_step'), report.get('delta_reason')) == (
E   AssertionError: assert ('delta_refus...bjects', None) == ('delta_refus...ject_differs')
E     
E     At index 2 diff: None != 'object_differs'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_steps_own_differs_stop_refuses_by_its_own_name
============================== 1 failed in 1.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_steps_own_differs_stop_refuses_by_its_own_name
============================== 1 passed in 1.59s ===============================
```

```
============================== 1 passed in 1.60s ===============================
```

```
============================== 1 passed in 1.61s ===============================
```

## Reasons

- **tests_item**: a step's own `object_differs` stop refuses the delta by that name (`delta_refused`), no change reported.
- **real_path**: the cut-over's own `run_step` and its delta (`scripts/workspaces/migrate_cutover.py`) over its fake store and stand-in M2 steps answering as the test scripts them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.459.00, for its own evaluator, voc-eval2: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_run.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 00:56 split of d07d4817f's moves.

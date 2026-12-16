---
item: 7.459.01
test: voc-datalake/lambda/shared/test/test_migrate_cutover_order.py::test_delta_gone_runs_last_in_the_delta_whatever_its_place_in_m2s_steps
digest: f3c5e41928b840cb8cc0c017f2647832469dc86e27117172dac741d8160523a3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_order.py::test_delta_gone_runs_last_in_the_delta_whatever_its_place_in_m2s_steps
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

`delta-gone` is kept in its own place in M2's steps as well as added last. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -552,7 +552,7 @@
     writes; and ``delta-gone`` (``DELTA_GONE``) last (when the delta reaches it: a refusal ends the delta before it).
     ``members`` adds the accounts added to the groups since M2's pass and settles default to them (7.603.00, ruling
     B: a member no group lists removed, a role the groups changed set, each named)."""
-    names = [name for name in m2.STEP_RUNS if name not in (m2.CREATE_DEFAULT, m2.OBJECTS, DELTA_GONE)]
+    names = [name for name in m2.STEP_RUNS if name not in (m2.CREATE_DEFAULT, m2.OBJECTS)]
     names.insert(names.index(m2.FEEDBACK_STEP), m2.OBJECTS)
     return [*names, DELTA_GONE]
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_order.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_order.py:26: in test_delta_gone_runs_last_in_the_delta_whatever_its_place_in_m2s_steps
E   AssertionError: assert 2 == 1
E    +  where 2 = <built-in method count of list object at 0xf1596e1a7040>('delta-gone')
E    +    where <built-in method count of list object at 0xf1596e1a7040> = ['delta-gone', 'members', 'runs', 'settings', 'forms', 'objectives', ...].count
E    +    and   'delta-gone' = <module 'migrate_cutover' from 'voc-datalake/scripts/workspaces/migrate_cutover.py'>.DELTA_GONE
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_order.py::test_delta_gone_runs_last_in_the_delta_whatever_its_place_in_m2s_steps
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_order.py .          [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_order.py .          [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_order.py .          [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: with `delta-gone` placed first in M2's steps, the delta runs it once and last, and `objects` stays just before `feedback`.
- **real_path**: the cut-over's own `delta_steps` (`scripts/workspaces/migrate_cutover.py`, loaded as the operator runs it) over M2's own `STEP_RUNS`, with `delta-gone` placed first by the test.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

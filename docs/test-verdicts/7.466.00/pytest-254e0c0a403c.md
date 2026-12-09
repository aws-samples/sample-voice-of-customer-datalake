---
item: 7.466.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-aggregates-key0-delta_not_built]
digest: f2a93ae046e22720f18fa9adb470ac2f55181ad3e932c40531b96541ce52c517
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: a4ac625fb
tree: bdcf3133ce6a8ac673ac29d3506f9afc911289b8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-aggregates-key0-delta_not_built]'
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The apply runs whatever the walk's verdict.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3284,8 +3284,7 @@
             gone[family] = gone.get(family, 0) + count
     read = sum(state['read'] for state in states)
     verdict = gone_verdict(gone)
-    if verdict:
-        return report(m1.REFUSED, workspace_id=ws, read=read, pages=pages, **verdict, **lock.shown())
+
     if not gone:
         return report(m1.READY, outcome=CHECKED, workspace_id=ws, read=read, pages=pages, **lock.shown())
     return _apply_gone(store, ws, holder, report, now, (max_pages, pages, read), lock)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:568: in test_nothing_expires_while_any_gone_source_stops_m3
E   AssertionError: assert None == 'delta_not_built'
E    +  where None = <built-in method get of dict object at 0xf1d20fbca200>('reason')
E    +    where <built-in method get of dict object at 0xf1d20fbca200> = {'status': 'ready', 'step': 'delta-gone', 'applied': True, 'checked_at': '2026-12-09T12:00:00.902699+00:00', ...}.get
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_nothing_expires_while_any_gone_source_stops_m3[voc-aggregates-key0-delta_not_built]
========================= 1 failed, 1 warning in 1.01s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a gone form the apply cannot carry refuses the step (`delta_not_built`) before any delete; the circuit's copy stays.
- **real_path**: the migration copy's own `delta-gone` step and its apply (`scripts/workspaces/migrate_copy.py`, through the script's own wiring and `store_for` on moto) in a delta pass, over default's copies and their sources.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged), taken for voc-eval2 (voc-lead's 12:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 37 (at a4ac625fb) as 7.466.00, for its own evaluator, whose session has ended (voc-lead's split of train 37 gives 7.517.00's moved entries to voc-eval): a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

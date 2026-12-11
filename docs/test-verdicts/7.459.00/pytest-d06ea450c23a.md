---
item: 7.459.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_row_object_removed_since_m2_refuses_the_counts_check_a_recopied_one_does_not
digest: 778755cb5ce7e4845132464935a943b77039a177baba60762c1b937589715f22
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_row_object_removed_since_m2_refuses_the_counts_check_a_recopied_one_does_not
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

No count means a change since M2. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -504,1 +504,1 @@
-CHANGED_COUNTS: Final = ('objects_removed',)
+CHANGED_COUNTS: Final = ()
```

## Red

```
_ test_a_row_object_removed_since_m2_refuses_the_counts_check_a_recopied_one_does_not _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py:292: in test_a_row_object_removed_since_m2_refuses_the_counts_check_a_recopied_one_does_not
    assert report.get('reason', report.get('outcome')) == outcome
E   AssertionError: assert 'delta_unchanged' == 'delta_changed'
E     
E     - delta_changed
E     + delta_unchanged
E     ?       ++
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_row_object_removed_since_m2_refuses_the_counts_check_a_recopied_one_does_not
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_run.py::test_a_row_object_removed_since_m2_refuses_the_counts_check_a_recopied_one_does_not
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **tests_item**: a row object removed since M2 refuses the counts check (`delta_changed`); one put again does not.
- **real_path**: the cut-over's own `run_step` and its delta (`scripts/workspaces/migrate_cutover.py`) over its fake store and stand-in M2 steps answering as the test scripts them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

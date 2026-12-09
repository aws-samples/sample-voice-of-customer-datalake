---
item: 7.466.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_copy_whose_source_goes_by_design_expires[key0]
digest: 38875d57749f1e727cb7d6c4948e60008b3e90d9d74a30eb81d4f45cab51053d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 07e3d7e4e
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_copy_whose_source_goes_by_design_expires[key0]'
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

(Refitted at train 32 by voc-eval2, the same rule's break on today's code: circuits out of `GONE_APPLIED` now refuses the run before its `expired` count, a KeyError in the test's own subscript, so the break counts a gone circuit as deleted instead of expired.)

A closed breaker's copy waits for an apply not built. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3048,1 +3048,1 @@
-    'circuits': GONE_EXPIRE, 'import_runs': GONE_EXPIRE, 'web_review_methods': GONE_EXPIRE,
+    'circuits': GONE_DELETE, 'import_runs': GONE_EXPIRE, 'web_review_methods': GONE_EXPIRE,
```

## Red

```
____________ test_a_copy_whose_source_goes_by_design_expires[key0] _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:311: in test_a_copy_whose_source_goes_by_design_expires
    assert (report['status'], report.get('outcome'), report['expired']) == ('ready', 'applied', {family: 1})
E   AssertionError: assert ('ready', 'applied', {}) == ('ready', 'ap...circuits': 1})
E     
E     At index 2 diff: {} != {'circuits': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_copy_whose_source_goes_by_design_expires[key0]
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_copy_whose_source_goes_by_design_expires[key0]
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

## Reasons

- **tests_item**: a circuit breaker's copy whose source closed is deleted with no tombstone, counted `expired`.
- **real_path**: the migration copy's own `delta-gone` step and its apply (`scripts/workspaces/migrate_copy.py`, through the script's own wiring and `store_for` on moto) in a delta pass, over default's copies and their sources.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 5f4804ab at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

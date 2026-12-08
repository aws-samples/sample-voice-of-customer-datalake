---
item: 7.460.00
test: voc-datalake/lambda/jobs/retention/test/test_form_tests_past_the_mark.py::test_past_the_mark_a_whole_source_erasure_still_reaches_defaults_copy
digest: 55801cd962d9afe4014aacfc0a6df3057723ac2df4452aae294d4e99b316e694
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_form_tests_past_the_mark.py::test_past_the_mark_a_whole_source_erasure_still_reaches_defaults_copy
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Past the mark, default is never the migration's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -225,1 +225,1 @@
-    return ws if marked_workspace(table) == ws and deployment_frozen(table) else None
+    return None
```

## Red

```
____ test_past_the_mark_a_whole_source_erasure_still_reaches_defaults_copy _____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_form_tests_past_the_mark.py:42: in test_past_the_mark_a_whole_source_erasure_still_reaches_defaults_copy
    assert (result['status'], result['form_test_responses_deleted']) == ('completed', 4)
E   AssertionError: assert ('completed', 2) == ('completed', 4)
E     
E     At index 1 diff: 2 != 4
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_form_tests_past_the_mark.py::test_past_the_mark_a_whole_source_erasure_still_reaches_defaults_copy
============================== 1 failed in 0.69s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_form_tests_past_the_mark.py::test_past_the_mark_a_whole_source_erasure_still_reaches_defaults_copy
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

- **tests_item**: past the mark, under the freeze, a whole-source erasure still deletes default's copies.
- **real_path**: the retention worker's own `handle_event` (`lambda/jobs/retention/handler.py`) for an erasure, its tables on moto holding default (active), the mark and the freeze row, as the Lambda runs it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

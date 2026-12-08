---
item: 7.461.00
test: voc-datalake/lambda/jobs/retention/test/test_deployment_moved.py::test_an_erasure_that_started_under_the_freeze_is_refused_when_it_resumes_after_the_opening
digest: 1d19a26cfc1c47e353d44d08b7dfa27be4c492e20a178fed9be7f1f9c66ac4e2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_deployment_moved.py::test_an_erasure_that_started_under_the_freeze_is_refused_when_it_resumes_after_the_opening
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The move is checked on a chain's first invocation only. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -341,1 +341,1 @@
-    if run.get('mode') != MODE_ERASE or not migration_hold.holds(run) or reaches_workspaces(str(run.get('field'))):
+    if run.get('mode') != MODE_ERASE or not migration_hold.holds(run) or reaches_workspaces(str(run.get('field'))) or run.get('generation', 0):
```

## Red

```
_ test_an_erasure_that_started_under_the_freeze_is_refused_when_it_resumes_after_the_opening _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_deployment_moved.py:67: in test_an_erasure_that_started_under_the_freeze_is_refused_when_it_resumes_after_the_opening
    assert result['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_deployment_moved.py::test_an_erasure_that_started_under_the_freeze_is_refused_when_it_resumes_after_the_opening
============================== 1 failed in 0.50s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_deployment_moved.py::test_an_erasure_that_started_under_the_freeze_is_refused_when_it_resumes_after_the_opening
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

## Reasons

- **tests_item**: an erasure begun under the freeze and resumed after the opening fails then, deleting nothing more.
- **real_path**: the retention worker's own `handle_event` (`lambda/jobs/retention/handler.py`) for an erasure or a daily window, its tables on moto holding M3's mark and freeze rows, as the Lambda runs it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

---
item: 7.461.00
test: voc-datalake/lambda/jobs/retention/test/test_deployment_moved.py::test_after_writes_open_an_erasure_by_name_fails_named_deletes_nothing_and_frees_the_lock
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_deployment_moved.py::test_after_writes_open_an_erasure_by_name_fails_named_deletes_nothing_and_frees_the_lock
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A deployment erasure past the move runs. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -345,1 +345,1 @@
-        raise DeploymentMoved
+        return
```

## Red

```
_ test_after_writes_open_an_erasure_by_name_fails_named_deletes_nothing_and_frees_the_lock _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_deployment_moved.py:36: in test_after_writes_open_an_erasure_by_name_fails_named_deletes_nothing_and_frees_the_lock
    assert result['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_deployment_moved.py::test_after_writes_open_an_erasure_by_name_fails_named_deletes_nothing_and_frees_the_lock
============================== 1 failed in 0.66s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_deployment_moved.py::test_after_writes_open_an_erasure_by_name_fails_named_deletes_nothing_and_frees_the_lock
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

## Reasons

- **tests_item**: after writes open, an erasure by name fails as `DeploymentMoved`, deletes nothing and frees the lock.
- **real_path**: the retention worker's own `handle_event` (`lambda/jobs/retention/handler.py`) for an erasure or a daily window, its tables on moto holding M3's mark and freeze rows, as the Lambda runs it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.

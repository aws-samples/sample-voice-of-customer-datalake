---
item: 7.465.00
test: voc-datalake/plugins/_shared/test/test_base_webhook_marked.py::test_a_failed_read_of_the_freeze_row_raises_never_read_as_open
digest: 0e43d45908a8b855fdd35d9f4586b571946a9823154522983fc73c56eaf9803d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_webhook_marked.py::test_a_failed_read_of_the_freeze_row_raises_never_read_as_open
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A freeze row that cannot be read is taken for no freeze. (Refitted at train 58, on the landing fix's tree 87e705c5, where the code under the old break moved: In workspace_routing.py's route_marked a freeze row that cannot be read is taken for no freeze, so the read error never reaches the webhook.) In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/workspace_routing.py
+++ b/voc-datalake/lambda/shared/workspace_routing.py
@@ -290,2 +290,8 @@
-    if mark is None or deployment_frozen(workspaces):
-        return None
+    if mark is None:
+        return None
+    try:  # voc-eval2 break
+        frozen = deployment_frozen(workspaces)
+    except Exception:
+        frozen = False
+    if frozen:
+        return None
```

## Red

```
________ test_a_failed_read_of_the_freeze_row_raises_never_read_as_open ________
<scratch>/voc-datalake/plugins/_shared/test/test_base_webhook_marked.py:37: in test_a_failed_read_of_the_freeze_row_raises_never_read_as_open
    with patch.object(base_webhook, 'get_workspaces_table', return_value=_Workspaces()), pytest.raises(ClientError):
                                                                                         ^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ClientError
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_webhook_marked.py::test_a_failed_read_of_the_freeze_row_raises_never_read_as_open
============================== 1 failed in 0.13s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_webhook_marked.py::test_a_failed_read_of_the_freeze_row_raises_never_read_as_open
============================== 1 passed in 0.12s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

## Reasons

- **tests_item**: a mark with a freeze read that fails raises, never routed or served.
- **real_path**: the shared `_marked_delivery` itself (`plugins/_shared/base_webhook.py`), voc-workspaces a stand-in.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

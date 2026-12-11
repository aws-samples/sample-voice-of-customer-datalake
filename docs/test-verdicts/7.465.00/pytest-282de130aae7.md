---
item: 7.465.00
test: voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_with_no_mark_the_deployments_address_is_the_deployments_as_before
digest: 4e58984a9474530a2f84d17b6b577eeedff4aacefaeb9d8fef756348055e80e2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_with_no_mark_the_deployments_address_is_the_deployments_as_before
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A delivery on the deployment's address never reads M3's mark. In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_webhook.py
+++ b/voc-datalake/plugins/_shared/base_webhook.py
@@ -157,2 +157,2 @@
-    if not on_workspace_path(event):
-        return _marked_delivery()
+    if not on_workspace_path(event):
+        return False, None
```

## Red

```
____ test_with_no_mark_the_deployments_address_is_the_deployments_as_before ____
<scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py:451: in test_with_no_mark_the_deployments_address_is_the_deployments_as_before
    assert {'pk': 'MIGRATION#mark', 'sk': 'mark'} in workspaces.reads
E   AssertionError: assert {'pk': 'MIGRATION#mark', 'sk': 'mark'} in []
E    +  where [] = <test_github_issues_webhook_workspace._Workspaces object at 0xe12e1c634050>.reads
FAILED <scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_with_no_mark_the_deployments_address_is_the_deployments_as_before
============================== 1 failed in 0.35s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_with_no_mark_the_deployments_address_is_the_deployments_as_before
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

## Reasons

- **tests_item**: with no mark, a delivery on the deployment's address is the deployment's as before, and the mark was read.
- **real_path**: the github_issues webhook's own handler (`plugins/github_issues/webhook/handler.py`) over the shared `BaseWebhook` and its `_marked_delivery` (`plugins/_shared/base_webhook.py`), voc-workspaces a stand-in holding M3's mark and freeze rows, as the Lambda reads them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.

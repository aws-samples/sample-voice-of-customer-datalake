---
item: 7.465.00
test: voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_once_writes_open_the_apps_delivery_on_the_old_address_still_checks_the_apps_own_secret
digest: ac1d70c3c375393b838d76c9622f495afcad592347bcc446516e324a514aa6a0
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_once_writes_open_the_apps_delivery_on_the_old_address_still_checks_the_apps_own_secret
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Whether the delivery can be the App's is decided by its routing, not its path. In the scratch tree:

```diff
diff --git a/voc-datalake/plugins/github_issues/webhook/handler.py b/voc-datalake/plugins/github_issues/webhook/handler.py
--- a/voc-datalake/plugins/github_issues/webhook/handler.py
+++ b/voc-datalake/plugins/github_issues/webhook/handler.py
@@ -144,7 +144,7 @@
         are; never on ``/webhooks/github_issues/{ws}``), else None. Only which secret checks it: the signature must
         still match that App's secret."""
         app_id = self.config.github_app_id
-        if on_workspace_path(event) or not app_id:
+        if self.on_workspace_route or not app_id:
             return None
         headers = event.get("headers")
         if (_header(headers, _TARGET_TYPE) or "").strip().lower() != "integration":
```

## Red

```
_ test_once_writes_open_the_apps_delivery_on_the_old_address_still_checks_the_apps_own_secret _
<scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py:551: in test_once_writes_open_the_apps_delivery_on_the_old_address_still_checks_the_apps_own_secret
    assert status == 200
E   assert 401 == 200
FAILED <scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_once_writes_open_the_apps_delivery_on_the_old_address_still_checks_the_apps_own_secret
============================== 1 failed in 0.37s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_once_writes_open_the_apps_delivery_on_the_old_address_still_checks_the_apps_own_secret
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **tests_item**: routed into default by the mark, the App's delivery on the old address is checked against the App's own secret and lands in default.
- **real_path**: the github_issues webhook's own handler (`plugins/github_issues/webhook/handler.py`) over the shared `BaseWebhook` and its `_marked_delivery` (`plugins/_shared/base_webhook.py`), voc-workspaces a stand-in holding M3's mark and freeze rows, as the Lambda reads them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.465.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.

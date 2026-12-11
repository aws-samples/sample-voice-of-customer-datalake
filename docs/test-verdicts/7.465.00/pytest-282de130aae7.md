---
item: 7.465.00
test: voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_with_no_mark_the_deployments_address_is_the_deployments_as_before
digest: 2ae6982c509b8645dd1da061beecd0da011bb29962bc71c2fef97fefdc1b9211
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 724b6aa1f
tree: 7d183828b86a2a0fa07884386bc1ae0c3f499742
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
diff --git a/voc-datalake/plugins/_shared/base_webhook.py b/voc-datalake/plugins/_shared/base_webhook.py
--- a/voc-datalake/plugins/_shared/base_webhook.py
+++ b/voc-datalake/plugins/_shared/base_webhook.py
@@ -157,7 +157,7 @@
     never served deployment-wide, so the answer says nothing of which. A read fault raises, for the plugin's 500: a provider such as GitHub does not redeliver a failed
     delivery by itself, so the scheduled poll picks the item up and the 500 tells the operator."""
     if not on_workspace_path(event):
-        return _marked_delivery()
+        return False, None
     parameters = event["pathParameters"]
     table = get_workspaces_table()
     if table is None:
```

## Red

```
collected 1 item
voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py F [100%]
voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py:451: in test_with_no_mark_the_deployments_address_is_the_deployments_as_before
E   AssertionError: assert {'pk': 'MIGRATION#mark', 'sk': 'mark'} in []
E    +  where [] = <test_github_issues_webhook_workspace._Workspaces object at 0xe7f5d4280830>.reads
FAILED voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_with_no_mark_the_deployments_address_is_the_deployments_as_before
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `base_webhook.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: with no mark, a delivery on the deployment's address is the deployment's as before, and the mark was read.
- **real_path**: the github_issues webhook's own handler (`plugins/github_issues/webhook/handler.py`) over the shared `BaseWebhook` and its `_marked_delivery` (`plugins/_shared/base_webhook.py`), voc-workspaces a stand-in holding M3's mark and freeze rows, as the Lambda reads them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 2ed38228 at 724b6aa1f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.465.00, for its own evaluator, voc-eval2, who is not running, on voc-lead's 23:10 ask: base_webhook.py changed with train 51, which moved its digest. The Break is the earlier verdict's own, applied in a scratch tree equal to 724b6aa1f with voc-lead's landing fix copied in (the `tree` above is voc-mp-work's staged tree), every file under test checked equal to voc-mp-work's. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

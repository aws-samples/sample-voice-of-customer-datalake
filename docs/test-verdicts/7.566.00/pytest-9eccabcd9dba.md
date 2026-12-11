---
item: 7.566.00
test: voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_after_the_close_with_the_route_split_the_old_address_still_lands_in_default
digest: 2ae6982c509b8645dd1da061beecd0da011bb29962bc71c2fef97fefdc1b9211
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

The route split, slice A (7.580.00, landed as 7.566.00; voc-mp-d, M3-2's precondition (e4)): after the cut-over's move,
a moved route naming no workspace answers a non-retryable 409 `workspace_required`, the shared routes stay allowed, and
each route's placement is one table line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_after_the_close_with_the_route_split_the_old_address_still_lands_in_default
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The webhook handler applies the route split's refusal once the freeze cache knows the move, so a delivery on the deployment's address (routed into default) is refused 409 moved_into_default. In the scratch tree:

```diff
diff --git a/voc-datalake/plugins/_shared/base_webhook.py b/voc-datalake/plugins/_shared/base_webhook.py
--- a/voc-datalake/plugins/_shared/base_webhook.py
+++ b/voc-datalake/plugins/_shared/base_webhook.py
@@ -376,6 +376,10 @@
         if self.refused or (on_workspace_path(event) and self.routed is None):
             return {"statusCode": 401, "body": json.dumps({"error": "Invalid signature"})}
         refused = refusal(None if self.routed is None else self.routed.ws)
+        if refused is None:
+            from shared.deployment_freeze import WorkspaceRequired
+            from shared.deployment_freeze import deployment_moved as moved_now
+            refused = WorkspaceRequired('moved_into_default') if moved_now() else None  # type: ignore[assignment]
         if refused is not None:
             return self._deployment_moving(client_ip, refused)
 
```

## Red

```
collected 1 item
voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py F [100%]
voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py:483: in test_after_the_close_with_the_route_split_the_old_address_still_lands_in_default
E   assert (409, None) == (200, 1)
E     
E     At index 0 diff: 409 != 200
E     Use -v to get more diff
FAILED voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_after_the_close_with_the_route_split_the_old_address_still_lands_in_default
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `base_webhook.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: The delivery answers (200, items_processed 1), queued with workspace_id WS_A, archived in WS_A.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.566.00, for its own evaluator, voc-eval2, who is not running, on voc-lead's 23:10 ask: base_webhook.py changed with train 51, which moved its digest. The Break is the earlier verdict's own, applied in a scratch tree equal to 724b6aa1f with voc-lead's landing fix copied in (the `tree` above is voc-mp-work's staged tree), every file under test checked equal to voc-mp-work's. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

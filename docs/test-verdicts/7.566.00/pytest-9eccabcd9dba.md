---
item: 7.566.00
test: voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_after_the_close_with_the_route_split_the_old_address_still_lands_in_default
digest: ac1d70c3c375393b838d76c9622f495afcad592347bcc446516e324a514aa6a0
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The webhook handler applies the route split's refusal once the freeze cache knows the move, so a delivery on the deployment's address (routed into default) is refused 409 moved_into_default. (Refitted at train 58, on the landing fix's tree 87e705c5, where the code under the old break moved: In base_webhook.py the webhook applies the route split's moved_into_default refusal to a delivery on the deployment's address that the mark routed into default, once the move is known, instead of letting it land in default.) In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_webhook.py
+++ b/voc-datalake/plugins/_shared/base_webhook.py
@@ -378,1 +378,4 @@
-        refused = refusal(None if self.routed is None else self.routed.ws)
+        refused = refusal(None if self.routed is None else self.routed.ws)
+        if refused is None and self.routed is not None and not on_workspace_path(event):  # voc-eval2 break
+            from shared.deployment_freeze import MovedIntoDefault, deployment_moved
+            refused = MovedIntoDefault() if deployment_moved() else None  # type: ignore[assignment]
```

## Red

```
_ test_after_the_close_with_the_route_split_the_old_address_still_lands_in_default _
<scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py:483: in test_after_the_close_with_the_route_split_the_old_address_still_lands_in_default
    assert (status, body.get('items_processed')) == (200, 1)
E   assert (409, None) == (200, 1)
E     
E     At index 0 diff: 409 != 200
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_after_the_close_with_the_route_split_the_old_address_still_lands_in_default
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/github_issues/test/test_github_issues_webhook_workspace.py::test_after_the_close_with_the_route_split_the_old_address_still_lands_in_default
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **tests_item**: The delivery answers (200, items_processed 1), queued with workspace_id WS_A, archived in WS_A.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.566.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.

---
item: 7.551.00
test: voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py::test_a_workspaces_delivery_goes_on_unless_its_workspace_is_marked[another-marked]
digest: 9d863933377db8045bc7f32a3cb7c13e497d526dc8ef1fe8aa137b895876af78
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py::test_a_workspaces_delivery_goes_on_unless_its_workspace_is_marked[another-marked]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

a webhook delivery routed to a workspace never asks the freeze, so it cannot tell whether that workspace is the marked one

```diff
diff --git a/voc-datalake/plugins/_shared/base_webhook.py b/voc-datalake/plugins/_shared/base_webhook.py
--- a/voc-datalake/plugins/_shared/base_webhook.py
+++ b/voc-datalake/plugins/_shared/base_webhook.py
@@ -375,7 +375,7 @@
         client_ip = self._extract_client_ip(event)
         if self.refused or (on_workspace_path(event) and self.routed is None):
             return {"statusCode": 401, "body": json.dumps({"error": "Invalid signature"})}
-        refused = refusal(None if self.routed is None else self.routed.ws)
+        refused = refusal(None) if self.routed is None else None  # voc-eval break
         if refused is not None:
             return self._deployment_moving(client_ip, refused)
 
```

## Red

```
_ test_a_workspaces_delivery_goes_on_unless_its_workspace_is_marked[another-marked] _
<scratch>/voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py:79: in test_a_workspaces_delivery_goes_on_unless_its_workspace_is_marked
    assert reads.count == 1     # read with the mark, to know whether the delivery's workspace is the marked one
    ^^^^^^^^^^^^^^^^^^^^^^^
E   assert 0 == 1
E    +  where 0 = <shared.test.freeze_fixtures.Reads object at 0xffe7b3c08ad0>.count
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py::test_a_workspaces_delivery_goes_on_unless_its_workspace_is_marked[another-marked]
============================== 1 failed in 0.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py::test_a_workspaces_delivery_goes_on_unless_its_workspace_is_marked[another-marked]
============================== 1 passed in 0.17s ===============================
```

```
============================== 1 passed in 0.17s ===============================
```

```
============================== 1 passed in 0.16s ===============================
```

## Reasons

- **Tests the item.** A workspaces delivery goes on unless its workspace is marked.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a webhook delivery routed to a workspace never asks the freeze, so it cannot tell whether that workspace is the marked one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 2ed38228 at 724b6aa1f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 51 (at 724b6aa1f) as 7.551.00, taken for voc-eval/248 (voc-eval's 21:53 note, which left 7.566.00's moved entries to voc-eval2): a later carry edited this test's file or its chain, which moved its digest.

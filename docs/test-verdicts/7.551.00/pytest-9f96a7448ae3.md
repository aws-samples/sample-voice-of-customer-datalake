---
item: 7.551.00
test: voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py::test_a_workspaces_delivery_goes_on_unless_its_workspace_is_marked[another-marked]
digest: f8072fac1a3da1c92a82097459c41bfc3ac6bce731ac1989ae64edd103ab4cc5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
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
@@ -373,7 +373,7 @@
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
collected 1 item
voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py F          [100%]
voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py:68: in test_a_workspaces_delivery_goes_on_unless_its_workspace_is_marked
E   assert 0 == 1
E    +  where 0 = <shared.test.freeze_fixtures.Reads object at 0xfb4bd29d8ad0>.count
FAILED voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py::test_a_workspaces_delivery_goes_on_unless_its_workspace_is_marked[another-marked]
========================= 1 failed, 1 warning in 0.22s =========================
```

## Green

After `base_webhook.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py .          [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py .          [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_webhook_freeze.py .          [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspaces delivery goes on unless its workspace is marked.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a webhook delivery routed to a workspace never asks the freeze, so it cannot tell whether that workspace is the marked one), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.

---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_link_seconds_caps_a_workspaces_object_only[workspace-capped]
digest: 2c98bf2d5e76357023f3472847b3a896a7c27f0b09863c838ad654af214f5965
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_link_seconds_caps_a_workspaces_object_only[workspace-capped]'
```



## Break

A workspace's link keeps its full TTL.

```diff
diff --git a/voc-datalake/lambda/shared/scoped_keys.py b/voc-datalake/lambda/shared/scoped_keys.py
--- a/voc-datalake/lambda/shared/scoped_keys.py
+++ b/voc-datalake/lambda/shared/scoped_keys.py
@@ -45,7 +45,7 @@
 def link_seconds(key: str, seconds: int) -> int:
     """How long a signed link to object ``key`` lasts: ``seconds``, at most ``WORKSPACE_LINK_SECONDS`` for a
     workspace's object (a key under ``ws/``); the deployment's keep theirs."""
-    return min(seconds, WORKSPACE_LINK_SECONDS) if key.startswith(_WORKSPACE_OBJECTS) else seconds
+    return seconds  # voc-eval break
 
 
 def named_in(message: dict[str, Any], workspace: WorkspaceScope | None) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py F            [100%]
voc-datalake/lambda/api/test/test_workspace_link_seconds.py:34: in test_link_seconds_caps_a_workspaces_object_only
E   AssertionError: assert 3600 == 900
E    +  where 3600 = link_seconds('ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/app/photo.png', 3600)
FAILED voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_link_seconds_caps_a_workspaces_object_only[workspace-capped]
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `scoped_keys.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** Link seconds caps a workspaces object only.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a workspace's link keeps its full TTL), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's 250992f78, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

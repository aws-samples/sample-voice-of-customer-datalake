---
item: 7.615.00
test: voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_the_last_workspace_link_ends_within_the_dialogs_sixteen_minutes_and_under_the_fence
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_the_last_workspace_link_ends_within_the_dialogs_sixteen_minutes_and_under_the_fence
```



## Break

The cap is an hour, not 15 minutes.

```diff
diff --git a/voc-datalake/lambda/shared/scoped_keys.py b/voc-datalake/lambda/shared/scoped_keys.py
--- a/voc-datalake/lambda/shared/scoped_keys.py
+++ b/voc-datalake/lambda/shared/scoped_keys.py
@@ -23,7 +23,7 @@
 #: ``WORKSPACE_LINK_MINUTES``, LOCKSTEP), under the delete's fence (shared/workspace_deletes.py ``FENCE``), so none
 #: outlives the objects either; tests pin all three. A view that keeps such links in its cache drops them sooner
 #: (frontend src/api/queryPolicies.ts, LOCKSTEP).
-WORKSPACE_LINK_SECONDS: Final = 15 * 60
+WORKSPACE_LINK_SECONDS: Final = 60 * 60  # voc-eval break
 
 
 def scoped_pk(workspace: WorkspaceScope | None, pk: str) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py F            [100%]
voc-datalake/lambda/api/test/test_workspace_link_seconds.py:22: in test_the_last_workspace_link_ends_within_the_dialogs_sixteen_minutes_and_under_the_fence
E   assert (3600, 3630.0) == (900, 930)
E     
E     At index 0 diff: 3600 != 900
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_workspace_link_seconds.py::test_the_last_workspace_link_ends_within_the_dialogs_sixteen_minutes_and_under_the_fence
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `scoped_keys.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspace_link_seconds.py .            [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

## Reasons

- **Tests the item.** The last workspace link ends within the dialogs sixteen minutes and under the fence.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the cap is an hour, not 15 minutes), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.615.00's (voc-mp-d's 250992f78, pre-judged GO) at 2038bc33e with 7.615.00 in the tree. The break is one this test's commit was pre-judged on.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

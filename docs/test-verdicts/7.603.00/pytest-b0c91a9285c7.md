---
item: 7.603.00
test: voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_replacing_another_workspaces_grant_goes_through
digest: cd42b8e66825a6f48c6cb5db508e33b14a35188b046cc9ed82d35bbdd9f1a391
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 46489e50f
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_replacing_another_workspaces_grant_goes_through
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 62's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd2bfd2a0.

## Break

Every replaced grant is read as the deployment's.

```diff
diff --git a/voc-datalake/lambda/shared/mcp_oauth_store.py b/voc-datalake/lambda/shared/mcp_oauth_store.py
--- a/voc-datalake/lambda/shared/mcp_oauth_store.py
+++ b/voc-datalake/lambda/shared/mcp_oauth_store.py
@@ -58,7 +58,7 @@
     if not isinstance(item, dict):
         return False, None
     named = item.get(gt.WORKSPACE_ATTRIBUTE)
-    return True, named if isinstance(named, str) and named else None
+    return True, None  # voc-eval break
 
 
 def _conditional(update: Any) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py F            [100%]
voc-datalake/lambda/api/test/test_freeze_consent_replace.py:95: in test_under_the_freeze_a_consent_replacing_another_workspaces_grant_goes_through
E   AssertionError: {'success': False, 'error': 'This deployment is moving into its workspace; please try again shortly.', 'code': 'deployment_moving', 'retry_after': 60}
E   assert 503 == 200
FAILED voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_replacing_another_workspaces_grant_goes_through
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `mcp_oauth_store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py .            [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py .            [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py .            [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

## Reasons

- **Tests the item.** Under the freeze a consent replacing another workspaces grant goes through.
- **Real path.** Drives the real consent route and its freeze middleware (POST /connect/oauth/consent) on moto, the grant store and the freeze's own state.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (every replaced grant is read as the deployment's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 62 as 7.603.00 (at dd2bfd2a0, tree 25d6973d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

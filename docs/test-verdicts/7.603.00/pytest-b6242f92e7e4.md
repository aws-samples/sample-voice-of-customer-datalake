---
item: 7.603.00
test: voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_that_replaces_nothing_goes_through
digest: acdf87ab5f1d8d0892befeb5ae2227c499cd9162fe3d69e9cc058fa4cf4bc9e3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_that_replaces_nothing_goes_through
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 62's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd2bfd2a0.

## Break

a consent that replaces nothing is refused as if it replaced the deployment grant

```diff
diff --git a/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py b/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
--- a/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
+++ b/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
@@ -130,7 +130,7 @@
     grant's own scope); a consent that replaces nothing, or another workspace's grant, goes through. After the move
     nothing changes (the freeze's refusal only)."""
     exists, named = store.replaced_grant(_projects(), grant_id)
-    if exists:
+    if True:  # voc-eval break
         deployment_freeze.refuse_while_frozen(named)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py F            [100%]
voc-datalake/lambda/api/test/test_freeze_consent_replace.py:85: in test_under_the_freeze_a_consent_that_replaces_nothing_goes_through
E   AssertionError: {'success': False, 'error': 'This deployment is moving into its workspace; please try again shortly.', 'code': 'deployment_moving', 'retry_after': 60}
E   assert 503 == 200
FAILED voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_that_replaces_nothing_goes_through
========================= 1 failed, 1 warning in 0.91s =========================
```

## Green

After `mcp_oauth_consent_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py .            [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py .            [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py .            [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Under the freeze a consent that replaces nothing goes through.
- **Real path.** Drives the real consent route and its freeze middleware (POST /connect/oauth/consent) on moto, the grant store and the freeze's own state.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a consent that replaces nothing is refused as if it replaced the deployment grant), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 62 as 7.603.00 (at dd2bfd2a0, tree 25d6973d), the first record of this test. The Break, Red and Green above are this run's.

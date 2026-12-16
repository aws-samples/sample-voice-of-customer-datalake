---
item: 7.434.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_that_is_not_its_own_brand_key_refuses[RELEASE#Nestl\xe9]
digest: c08d44b3944e3883085c7d2999777ca9caf9469827e9dd5615dcc211bac04775
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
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

A bug in 7.427.00's M2 step radar (found by voc-mp-g's radar-reviews review): a brand keyed in any script but ASCII refused the step for good.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_that_is_not_its_own_brand_key_refuses[RELEASE#Nestl\xe9]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 26's frozen tip (the `tree` above) with its two staged landing-fix files copied in, on Python 3.15.2. The author's tree was not edited. Recorded at 296ec03c9.

## Break

A key is taken when its lower case is its own brand key, so a writer's upper-case key (`Nestlé`) moves.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar.py b/voc-datalake/scripts/workspaces/migration_radar.py
--- a/voc-datalake/scripts/workspaces/migration_radar.py
+++ b/voc-datalake/scripts/workspaces/migration_radar.py
@@ -68,7 +68,7 @@
     good."""
     if not value:
         return False
-    if brand_key(value) == value:
+    if brand_key(value) == value.lower():
         return True
     stem = value.rstrip('-_')
     # the fold makes one '-' of a run of non-word characters, so no two '-' side by side ('_' is a word character)
```

## Red

```
__ test_a_brand_key_that_is_not_its_own_brand_key_refuses[RELEASE#Nestl\xe9] ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:283: in test_a_brand_key_that_is_not_its_own_brand_key_refuses
    assert (report.get('status'), report.get('reason')) == ('refused', 'radar_brand_malformed'), report
E   AssertionError: {'status': 'ready', 'step': 'radar', 'applied': False, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('ready', None) == ('refused', '...nd_malformed')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_that_is_not_its_own_brand_key_refuses[RELEASE#Nestl\xe9]
============================== 1 failed in 1.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_that_is_not_its_own_brand_key_refuses[RELEASE#Nestl\xe9]
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 1.07s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

- **Tests the item.** A brand key that is not its own brand key refuses.
- **Real path.** The real M2 radar step (migrate_copy.py and migration_radar.py) against moto, with the brand keys the real shared/radar_brands.py brand_key makes; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a key is taken when its lower case is its own brand key, so a writer's upper-case key (`Nestlé`) moves), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 26 as 7.434.00 (at 296ec03c9, tree 61b26226), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.434.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.434.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.

---
item: 7.434.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_cut_at_the_cap_after_a_separator_moves_too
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_cut_at_the_cap_after_a_separator_moves_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 26's frozen tip (the `tree` above) with its two staged landing-fix files copied in, on Python 3.15.2. The author's tree was not edited. Recorded at 296ec03c9.

## Break

A key `brand_key` cut at the cap after a separator is refused as malformed.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_radar.py b/voc-datalake/scripts/workspaces/migration_radar.py
--- a/voc-datalake/scripts/workspaces/migration_radar.py
+++ b/voc-datalake/scripts/workspaces/migration_radar.py
@@ -72,7 +72,7 @@
         return True
     stem = value.rstrip('-_')
     # the fold makes one '-' of a run of non-word characters, so no two '-' side by side ('_' is a word character)
-    return len(value) == MAX_BRAND_CHARS and brand_key(value) == stem and '--' not in value[len(stem):]
+    return False  # voc-eval break
 
 
 def radar_item(item: dict[str, Any]) -> dict[str, Any]:
```

## Red

```
_________ test_a_brand_key_cut_at_the_cap_after_a_separator_moves_too __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:269: in test_a_brand_key_cut_at_the_cap_after_a_separator_moves_too
    assert (report.get('status'), report.get('outcome')) == ('ready', 'copied'), report
E   AssertionError: {'status': 'refused', 'step': 'radar', 'applied': True, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('refused', None) == ('ready', 'copied')
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_cut_at_the_cap_after_a_separator_moves_too
============================== 1 failed in 0.86s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_cut_at_the_cap_after_a_separator_moves_too
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

- **Tests the item.** A brand key cut at the cap after a separator moves too.
- **Real path.** The real M2 radar step (migrate_copy.py and migration_radar.py) against moto, with the brand keys the real shared/radar_brands.py brand_key makes; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a key `brand_key` cut at the cap after a separator is refused as malformed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 26 as 7.434.00 (at 296ec03c9, tree 61b26226), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.434.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.434.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.

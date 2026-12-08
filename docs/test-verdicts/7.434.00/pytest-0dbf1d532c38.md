---
item: 7.434.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_that_is_not_its_own_brand_key_refuses[RELEASE#Nestl\xe9]
digest: c82325b6c707230ce9e2e9383d2385b6963b32dca12e9b9b0f59d160057f1f1d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py F             [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:283: in test_a_brand_key_that_is_not_its_own_brand_key_refuses
E   AssertionError: {'status': 'ready', 'step': 'radar', 'applied': False, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('ready', None) == ('refused', '...nd_malformed')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_that_is_not_its_own_brand_key_refuses[RELEASE#Nestl\xe9]
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `migration_radar.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A brand key that is not its own brand key refuses.
- **Real path.** The real M2 radar step (migrate_copy.py and migration_radar.py) against moto, with the brand keys the real shared/radar_brands.py brand_key makes; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a key is taken when its lower case is its own brand key, so a writer's upper-case key (`Nestlé`) moves), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 26 as 7.434.00 (at 296ec03c9, tree 61b26226), the first record of this test. The Break, Red and Green above are this run's.

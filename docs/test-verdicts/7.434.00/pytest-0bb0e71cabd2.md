---
item: 7.434.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_cut_at_the_cap_after_a_separator_moves_too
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py F             [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py:269: in test_a_brand_key_cut_at_the_cap_after_a_separator_moves_too
E   AssertionError: {'status': 'refused', 'step': 'radar', 'applied': True, 'checked_at': '2026-12-07T12:00:00+00:00', ...}
E   assert ('refused', None) == ('ready', 'copied')
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_radar.py::test_a_brand_key_cut_at_the_cap_after_a_separator_moves_too
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `migration_radar.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_radar.py .             [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A brand key cut at the cap after a separator moves too.
- **Real path.** The real M2 radar step (migrate_copy.py and migration_radar.py) against moto, with the brand keys the real shared/radar_brands.py brand_key makes; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a key `brand_key` cut at the cap after a separator is refused as malformed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 26 as 7.434.00 (at 296ec03c9, tree 61b26226), the first record of this test. The Break, Red and Green above are this run's.

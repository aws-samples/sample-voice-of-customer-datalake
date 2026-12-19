---
item: 7.552.00
test: voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py::test_a_ttl_the_sweep_never_takes_is_counted_never_swept
digest: 9c6b3ed01f932e492b347b9b7725bc2f09cb90b08daa5bfae4d1afae45fb9ed1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

voc-projects can expire rows on ttl, behind the core stack's -c enableProjectsTtl=true (option (a), decided on 2026-12-10); the deploy with the flag needs the owner's go

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py::test_a_ttl_the_sweep_never_takes_is_counted_never_swept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

A ttl one second past the five-year sweep window is still counted as one the sweep may take.

```diff
diff --git a/voc-datalake/scripts/projects/scan_projects_ttl.py b/voc-datalake/scripts/projects/scan_projects_ttl.py
--- a/voc-datalake/scripts/projects/scan_projects_ttl.py
+++ b/voc-datalake/scripts/projects/scan_projects_ttl.py
@@ -84,7 +84,7 @@
         count['rows'] += 1
         ttl = item.get('ttl')
         if (isinstance(ttl, bool) or not isinstance(ttl, (int, Decimal)) or ttl <= 0 or ttl != int(ttl)
-                or ttl < now - SWEEP_WINDOW_SECONDS):
+                or ttl < now - SWEEP_WINDOW_SECONDS - 1):  # voc-eval break
             count['never_swept'] += 1
         elif ttl <= now:
             count['passed'] += 1
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py F       [100%]
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py:104: in test_a_ttl_the_sweep_never_takes_is_counted_never_swept
E   AssertionError: assert {'reviewer_ra...er_swept': 2}} == {'reviewer_ra...er_swept': 3}}
E     
E     Differing items:
E     {'reviewer_rate': {'rows': 4, 'passed': 2, 'never_swept': 2}} != {'reviewer_rate': {'rows': 4, 'passed': 1, 'never_swept': 3}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py::test_a_ttl_the_sweep_never_takes_is_counted_never_swept
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `scan_projects_ttl.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py .       [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py .       [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_scan_projects_ttl_script.py .       [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

## Reasons

- **Tests the item.** A ttl the sweep never takes is counted never swept.
- **Real path.** The real scan (scripts/projects/scan_projects_ttl.py) and M3-4's route and M4's undo (scripts/workspaces/migration_routes.py, migration_unroute.py) against moto's tables, or the scan's command line as an operator runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a ttl one second past the five-year sweep window is still counted as one the sweep may take), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.552.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

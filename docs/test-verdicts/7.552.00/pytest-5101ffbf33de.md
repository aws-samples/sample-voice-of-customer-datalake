---
item: 7.552.00
test: voc-datalake/lambda/shared/test/test_migration_routes_links.py::test_a_link_whose_ttl_the_sweep_never_takes_still_stops_when_its_copy_is_gone[more-than-five-years-past]
digest: 0e41429f9cd9c6987754243338b6fe77ffdc257a6ed14f79eae025eacf2216e6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

voc-projects can expire rows on ttl, behind the core stack's -c enableProjectsTtl=true (option (a), decided on 2026-12-10); the deploy with the flag needs the owner's go

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_routes_links.py::test_a_link_whose_ttl_the_sweep_never_takes_still_stops_when_its_copy_is_gone[more-than-five-years-past]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

a ttl more than five years past is taken as swept, so a link with its copy gone is counted missing instead of stopping the route

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_routes.py b/voc-datalake/scripts/workspaces/migration_routes.py
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -649,7 +649,7 @@
     else:
         when = datetime.fromisoformat(at)
         now = (when if when.tzinfo else when.replace(tzinfo=UTC)).timestamp()  # a time with no zone is UTC
-    return now - TTL_SWEEP_WINDOW_SECONDS <= ttl <= now
+    return ttl <= now  # voc-eval break
 
 
 def drop_saved_links(store: Store, ws: str, *, apply: bool, guard: Callable[[], None] = _no_guard,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_links.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_routes_links.py:135: in test_a_link_whose_ttl_the_sweep_never_takes_still_stops_when_its_copy_is_gone
E   AssertionError: {'route': 'review-links', 'status': 'ready', 'outcome': 'routed', 'read': 4, ...}
E   assert ('ready', None) == ('stopped', 'link_not_copied')
E     
E     At index 0 diff: 'ready' != 'stopped'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_routes_links.py::test_a_link_whose_ttl_the_sweep_never_takes_still_stops_when_its_copy_is_gone[more-than-five-years-past]
========================= 1 failed, 1 warning in 1.11s =========================
```

## Green

After `migration_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_links.py .         [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_links.py .         [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_links.py .         [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A link whose ttl the sweep never takes still stops when its copy is gone.
- **Real path.** The real scan (scripts/projects/scan_projects_ttl.py) and M3-4's route and M4's undo (scripts/workspaces/migration_routes.py, migration_unroute.py) against moto's tables, or the scan's command line as an operator runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a ttl more than five years past is taken as swept, so a link with its copy gone is counted missing instead of stopping the route), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.552.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.

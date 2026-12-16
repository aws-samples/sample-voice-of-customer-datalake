---
item: 7.552.00
test: voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_routing_row_past_its_ttl_whose_copy_the_ttl_swept_is_left_to_expire
digest: 2c0547abebc21dc2627b79394135d42ee24b1ae91a372077dad34a1308016a5e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

voc-projects can expire rows on ttl, behind the core stack's -c enableProjectsTtl=true (option (a), decided on 2026-12-10); the deploy with the flag needs the owner's go

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_routing_row_past_its_ttl_whose_copy_the_ttl_swept_is_left_to_expire
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the undo counts a routing row whose copy the TTL swept as unrouted instead of expired

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_unroute.py b/voc-datalake/scripts/workspaces/migration_unroute.py
--- a/voc-datalake/scripts/workspaces/migration_unroute.py
+++ b/voc-datalake/scripts/workspaces/migration_unroute.py
@@ -340,7 +340,7 @@
             _recorded(walk, recorded, routing, routes.LINK_ROUTING_FIELDS)
             if routes.ttl_passed(routing, walk.now()) and walk.store.routes.read_full(
                     routes.PROJECTS_TABLE, workspace_link_key(share, walk.ws)) is None:
-                counts['expired'] += 1  # its copy swept: nothing to put back, left to expire
+                counts['unrouted'] += 1  # voc-eval break
                 continue
             back = restored_link(walk, share)
             counts['unrouted'] += 1
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py:268: in test_a_routing_row_past_its_ttl_whose_copy_the_ttl_swept_is_left_to_expire
E   AssertionError: assert {'unrouted': 1, 'expired': 0} == {'unrouted': 0, 'expired': 1}
E     
E     Differing items:
E     {'unrouted': 1} != {'unrouted': 0}
E     {'expired': 0} != {'expired': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_routes_unroute.py::test_a_routing_row_past_its_ttl_whose_copy_the_ttl_swept_is_left_to_expire
========================= 1 failed, 1 warning in 0.97s =========================
```

## Green

After `migration_unroute.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py .       [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py .       [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_unroute.py .       [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A routing row past its ttl whose copy the ttl swept is left to expire.
- **Real path.** The real scan (scripts/projects/scan_projects_ttl.py) and M3-4's route and M4's undo (scripts/workspaces/migration_routes.py, migration_unroute.py) against moto's tables, or the scan's command line as an operator runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the undo counts a routing row whose copy the TTL swept as unrouted instead of expired), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.552.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

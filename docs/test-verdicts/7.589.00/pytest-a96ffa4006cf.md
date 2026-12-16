---
item: 7.589.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_until_voc_retention_walks_defaults_id_it_is_refused_and_copies_nothing[None-True]
digest: 9638dd11759273d73fce1f5715454716904a5da1f97edf253a1da6aaae928cde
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

The engineering bucket's erasure, part B (the owner's "Build it first"; the Mac's answer Q3 of 2026-12-13: an issue's text and its authors' logins are reached through an erased review id; TENETS.md D…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_until_voc_retention_walks_defaults_id_it_is_refused_and_copies_nothing[None-True]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

M2's engineering-objects step is gated on voc-retention's reach only for a dry run, so --apply copies before voc-retention walks default's id.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3390,7 +3390,7 @@
     bucket = plan.bucket(store)
     if bucket is None:  # nothing walked and no checkpoint written: a deploy that adds the bucket is copied by a rerun
         return report(m1.READY, outcome=BUCKET_NOT_DEPLOYED, workspace_id=found)
-    if plan.step == ENGINEERING_OBJECTS and found not in store.erasure_reach():
+    if not apply and plan.step == ENGINEERING_OBJECTS and found not in store.erasure_reach():  # voc-eval break
         # (7.589.00) as the engineering rows' steps: the copies under default's id reached once voc-retention walks it
         return report(m1.REFUSED, reason=ERASURE_NOT_READY, workspace_id=found)
     if not apply:  # the dry run refuses what --apply would, before it writes
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py F [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py:88: in test_until_voc_retention_walks_defaults_id_it_is_refused_and_copies_nothing
E   AssertionError: assert ('ready', Non...JEK08RVEN2HS') == ('refused', '...JEK08RVEN2HS')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py::test_until_voc_retention_walks_defaults_id_it_is_refused_and_copies_nothing[None-True]
========================= 1 failed, 1 warning in 1.08s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py . [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py . [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering_objects.py . [100%]
========================= 1 passed, 1 warning in 1.02s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Until voc retention walks defaults id it is refused and copies nothing.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (m2's engineering-objects step is gated on voc-retention's reach only for a dry run, so --apply copies before voc-retention walks default's id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.

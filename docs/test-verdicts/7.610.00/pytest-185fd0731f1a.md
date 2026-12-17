---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_dry_run_reads_the_ttl_once
digest: 563faa10aace1ea2f83370a859b477a51fe30425a9526fa010a98affd407c148
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0d356a131
tree: cef37354e41af05cd238c97505969e12e18e2d15
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_dry_run_reads_the_ttl_once
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

The TTL read twice In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -260,6 +260,7 @@
     refused = deploy_refusal(store)   # before anything is written, the dry run's too
     if refused is not None:
         return report(**refused, **shown)
+    undo_warning(store, checked)
     shown.update(undo_warning(store, checked))
     if steps.size is not None and not checked.get(TAIL):   # the tail undoes no route: nothing to size
         steps = replace(steps, scan_pages=steps.size(), size=None)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py F               [100%]
voc-datalake/lambda/shared/test/test_migrate_rollback.py:835: in test_a_dry_run_reads_the_ttl_once
E   assert 2 == 1
E    +  where 2 = <shared.test.test_migrate_rollback.Rollback object at 0xecbeb15906e0>.ttl_reads
FAILED voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_dry_run_reads_the_ttl_once
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `migrate_rollback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the TTL read twice).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert 2 == 1)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 0d356a131, tree cef37354), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
